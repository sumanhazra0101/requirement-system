"""The ingestion layer (ingestion-layer-spec.md §2): Gateway -> adapters -> To-buffer -> Guardrails Service buffer check ->
Upload to S3 -> `package.ingested` to the orchestrator, with Reject package beside it. `ingest` joins the steps. Each step
writes a span and a step record. Ingestion never calls the context layer: it hands its event to `emit`, which is the
orchestrator's `Runner.submit`."""
from contextlib import contextmanager, nullcontext

from reqagent.config.loader import Configuration, load_config
from reqagent.guardrails.service import CHECKED_BY, Guardrails
from reqagent.ingestion import adapters, to_buffer
from reqagent.ingestion.gateway import PACKAGE_WIDE, ROOT, Gateway, load_settings
from reqagent.ingestion.package_store import IngestResult, PackageStore
from reqagent.ingestion.schemas import FileRejection, PackageSubmission
from reqagent.observability.tracing import span
from reqagent.stores import records as rec
from reqagent.stores.objects import ObjectStore
from reqagent.stores.vault import Vault


class IngestionLayer:
    def __init__(self, pool, *, emit=None, store: ObjectStore | None = None, vault: Vault | None = None,
                 config: Configuration | None = None, settings: dict | None = None, scanner=None):
        config = config or load_config(ROOT / "config")
        self.settings = (settings or load_settings()) | {"thresholds": config.limits.thresholds.model_dump()}
        self.pool = pool
        self.store = store or ObjectStore(pool)
        vault = vault or Vault(pool)
        self.gateway = Gateway(pool, store=self.store, vault=vault, settings=self.settings, scanner=scanner)
        self.guardrails = Guardrails(vault, config=config, settings=self.settings)
        self.packages = PackageStore(pool, self.store, self.settings)
        self.emit = emit or (lambda envelope: None)

    @contextmanager
    def _package_lock(self, package_id: str | None):
        """One ingestion at a time per package_id, so concurrent resends ingest it once."""
        if not package_id:
            yield
            return
        with self.pool.connection() as conn:
            conn.execute("SELECT pg_advisory_lock(hashtext(%s))", (f"ingest:{package_id}",))
            try:
                yield
            finally:
                conn.execute("SELECT pg_advisory_unlock(hashtext(%s))", (f"ingest:{package_id}",))

    def _step(self, reg, component: str, input_, output, status: str = "ok") -> None:
        rec.record_step(self.pool, reg.package.case_id, None, None, component, input_=input_, output=output, status=status)

    def ingest(self, submission: dict | PackageSubmission, files: dict[str, bytes]) -> IngestResult:
        get = submission.get if isinstance(submission, dict) else lambda k: getattr(submission, k)
        package_id = get("package_id")

        def earlier():
            if package_id and (done := self.packages.finished(package_id)):
                self.gateway.check_case(get("submitted_by"), done.case_id)  # the earlier result only to someone on the case
                return done
            return None

        if done := earlier():
            return done  # a resend is a retry: the earlier result (§3)
        with self._package_lock(package_id):
            return earlier() or self._ingest(submission, files)

    def _ingest(self, submission, files) -> IngestResult:
        reg = self.gateway.register(submission, files)
        case_id, trace = reg.package.case_id, reg.trace_id
        self._step(reg, "ingestion.gateway", {"package_id": reg.package.package_id, "files": sorted(files)},
                   reg.package.model_dump(mode="json"))
        records, queue = [], list(reg.work)
        while queue:
            item = queue.pop(0)
            data = reg.data[item.artifact_id]
            with span(f"ingestion.adapter.{item.adapter}", trace_id=trace, case_id=case_id) as s:
                result = adapters.run(data, item, self.settings | {"depth": reg.depth[item.artifact_id]})
                s.set(count=len(getattr(result, "blocks", [])), reason_code=getattr(result, "reason", None))
            self._step(reg, f"ingestion.adapter.{item.adapter}", item.model_dump(mode="json"), result.model_dump(mode="json", by_alias=True),
                       "failed" if isinstance(result, FileRejection) else "ok")
            if isinstance(result, FileRejection):
                reg.rejections.append(result)
                continue
            for name, body in result.embedded:  # back to the Gateway, as files of their own
                before = len(reg.work)
                self.gateway.add_file(reg, name, body, depth=reg.depth[item.artifact_id] + 1)
                queue += reg.work[before:]
            with span("ingestion.to_buffer", trace_id=trace, case_id=case_id):
                record = to_buffer.build(result, item, self.settings)
            with span("ingestion.guardrails", trace_id=trace, case_id=case_id) as s:
                guarded = self.guardrails.check_buffer(record, case_id=case_id, classification=item.classification,
                                                       size_bytes=len(data), adapter=item.adapter, names=reg.names)
                s.set(count=sum(1 for p in guarded.parts if set(p.flags) & to_buffer.QUARANTINE))
            self._step(reg, "ingestion.guardrails", {"artifact_id": item.artifact_id}, guarded.model_dump(mode="json", by_alias=True))
            if guarded.guardrails.verdict == "reject":
                b = guarded.guardrails.findings.buffer
                reg.rejections.append(FileRejection(artifact_id=item.artifact_id, file_name=item.file_name, reason="invalid_content",
                                                    detail=f"buffer check failed: {b.chars} characters, utf8={b.utf8}, {b.chars_per_kb} per KB",
                                                    raised_by=CHECKED_BY))
                continue
            records.append(guarded)

        if cause := next((r for r in reg.rejections if r.reason in PACKAGE_WIDE), None):  # also found inside an archive
            for r in records:
                reg.rejections.append(FileRejection(artifact_id=r.artifact_id, file_name=r.file_name, reason=cause.reason,
                                                    detail=f"rejected with the package: {cause.file_name} failed the {cause.reason} check",
                                                    raised_by=cause.raised_by))
            records = []
        with span("ingestion.package_store", trace_id=trace, case_id=case_id) as s:
            result = self.packages.finish(reg, records, self.emit)
            s.set(count=len(records), status=None)
        self._step(reg, "ingestion.package_store", {"records": len(records), "rejections": len(reg.rejections)}, result.to_json())
        return result
