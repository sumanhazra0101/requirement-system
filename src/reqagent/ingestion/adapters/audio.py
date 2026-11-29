"""Audio adapter (ingestion-layer-spec.md §3, §5, §8.3): PyAV decodes the recording, whisper.cpp transcribes it and
sherpa-onnx (pyannote segmentation 3.0 with a 3D-Speaker embedding model) tells the speakers apart. Each speaker turn is
an `audio_clip` block with its time range. Speakers are anonymous (SPEAKER_1, ...); a participant is only proposed, when
a speaker introduces themself by a name from the meeting's participants. Stretches without a transcript are gaps:
`silence` when they are quiet, `music` when there is sound but the speaker segmentation found no speech, otherwise unexplained. Transcripts are cached by the file's SHA-256, and each model is
released after its step. Under model policy `none` no model runs and the recording is kept as one `unparsed` block."""
import gc
import io
import json
import re
import tarfile
import urllib.request
from math import floor
from pathlib import Path

from reqagent.core.settings import Settings
from reqagent.ingestion.schemas import AdapterCoverage, AdapterResult, Block, Gap, Media, SpeakerProposal, TimeLocator

VERSION = "1.0.0"
NAME = f"audio@{VERSION}"
RATE = 16000
SEGMENTATION = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-segmentation-models/"
                "sherpa-onnx-pyannote-segmentation-3-0.tar.bz2")  # 7 MB, MIT
EMBEDDING = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/"
             "3dspeaker_speech_eres2net_base_sv_zh-cn_3dspeaker_16k.onnx")  # 40 MB, Apache-2.0
SILENCE_RMS = 0.01
MIN_GAP_S = 1.0
INTRO = r"\b(?:this is|i am|i'm|my name is|it's)\s+({names})\b"


def stamp(s: float) -> str:
    ms = round(s * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def decode(data: bytes):
    """The first audio stream as 16 kHz mono float32 samples (empty if there is none)."""
    import av
    import numpy as np

    chunks = []
    with av.open(io.BytesIO(data)) as c:
        stream = next((s for s in c.streams if s.type == "audio"), None)
        if stream is not None:
            resampler = av.AudioResampler(format="flt", layout="mono", rate=RATE)
            for frame in c.decode(stream):
                chunks += [f.to_ndarray().reshape(-1) for f in resampler.resample(frame)]
            chunks += [f.to_ndarray().reshape(-1) for f in resampler.resample(None)]
    return np.concatenate(chunks).astype("float32") if chunks else np.zeros(0, dtype="float32")


def _models_dir() -> Path:
    d = Settings(_env_file=None).data_dir / "models"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _fetch_diarization_models() -> tuple[str, str]:
    """Downloaded on first use."""
    d = _models_dir()
    seg = d / "sherpa-onnx-pyannote-segmentation-3-0" / "model.onnx"
    if not seg.exists():
        with urllib.request.urlopen(SEGMENTATION) as r, tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:bz2") as t:
            t.extractall(d, filter="data")
    emb = d / EMBEDDING.rsplit("/", 1)[1]
    if not emb.exists():
        urllib.request.urlretrieve(EMBEDDING, emb)
    return str(seg), str(emb)


def transcribe(samples, model: str) -> list[dict]:
    from pywhispercpp.model import Model

    m = Model(model, redirect_whispercpp_logs_to=None)  # downloads the ggml model on first use
    try:
        segs = m.transcribe(samples, extract_probability=True)
        return [{"start": s.t0 / 100, "end": s.t1 / 100, "text": s.text.strip(),
                 "p": None if s.probability != s.probability else round(float(s.probability), 3)} for s in segs if s.text.strip()]
    finally:
        del m
        gc.collect()


def diarize(samples, speakers: int | None) -> list[dict]:
    import sherpa_onnx

    seg, emb = _fetch_diarization_models()
    config = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=seg)),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=emb),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=speakers or -1, threshold=0.5),
        min_duration_on=0.3, min_duration_off=0.5)
    sd = sherpa_onnx.OfflineSpeakerDiarization(config)
    try:
        return [{"start": r.start, "end": r.end, "speaker": r.speaker} for r in sd.process(samples).sort_by_start_time()]
    finally:
        del sd
        gc.collect()


def _analysed(data: bytes, samples, item, settings) -> dict:
    """Transcript and speaker turns, from the cache when this file was seen before."""
    cfg = settings["transcription"]
    cache = Path(settings.get("cache_dir") or Settings(_env_file=None).data_dir / "transcripts")
    cache.mkdir(parents=True, exist_ok=True)
    key = cache / f"{item.artifact_id.split(':')[1]}-{cfg['model']}.json"
    if key.exists():
        return json.loads(key.read_text())
    meeting = item.hints and item.hints.meeting_id and len(item.hints.participants) or None
    out = {"segments": transcribe(samples, cfg["model"]), "turns": diarize(samples, meeting) if cfg["diarization"] else []}
    key.write_text(json.dumps(out))
    return out


def _speaker(seg: dict, turns: list[dict]) -> int | None:
    best, overlap = None, 0.0
    for t in turns:
        o = min(seg["end"], t["end"]) - max(seg["start"], t["start"])
        if o > overlap:
            best, overlap = t["speaker"], o
    return best


def speech_blocks(data: bytes, samples, item, settings, kind: str) -> tuple[list[Block], AdapterCoverage, dict]:
    import numpy as np

    duration = len(samples) / RATE
    total = max(duration, float(settings.get("_duration") or 0))
    a = _analysed(data, samples, item, settings)
    turns, segs = a["turns"], a["segments"]
    labels: dict[int, str] = {}
    blocks: list[dict] = []
    for s in segs:  # one block per speaker turn
        spk = _speaker(s, turns)
        label = labels.setdefault(spk, f"SPEAKER_{len(labels) + 1}") if spk is not None else None
        if blocks and blocks[-1]["label"] == label and s["start"] - blocks[-1]["end"] < MIN_GAP_S:
            blocks[-1].update(end=s["end"], text=blocks[-1]["text"] + " " + s["text"], ps=blocks[-1]["ps"] + [s["p"]])
        else:
            blocks.append({"start": s["start"], "end": s["end"], "text": s["text"], "label": label, "ps": [s["p"]]})
    # A participant is proposed for a speaker who introduces themself by name.
    people = item.hints.participants if item.hints else []
    proposals = {}
    for p in people:
        names = "|".join(re.escape(n) for n in {p.name, p.name.split()[0]})
        for b in blocks:
            if b["label"] and re.search(INTRO.format(names=names), b["text"], re.I):
                proposals.setdefault(b["label"], p.participant_id)
    out = []
    for n, b in enumerate(blocks, 1):
        ps = [p for p in b["ps"] if p is not None]
        out.append(Block(block_no=n, kind=kind, text=b["text"], locator=TimeLocator(start=stamp(b["start"]), end=stamp(b["end"])),
                         speaker_label=b["label"], confidence=round(sum(ps) / len(ps), 3) if ps else None,
                         speaker_proposal=SpeakerProposal(participant_id=proposals[b["label"]], confidence=0.7)
                         if b["label"] in proposals else None))
    # Gaps: every stretch of a second or more with no transcript. Its edges are left out of the check, since whisper's
    # segment times can be that far off; sound the speaker segmentation found no speech in is music (or other non-speech).
    tol = settings["transcription"]["segment_tolerance_s"]
    gaps, cursor = [], 0.0
    for b in blocks + [{"start": total, "end": total}]:
        if b["start"] - cursor >= MIN_GAP_S:
            lo, hi = cursor + tol, b["start"] - tol
            chunk = samples[int(lo * RATE):int(hi * RATE)] if hi > lo else samples[:0]
            if chunk.size == 0 or float(np.sqrt(np.mean(chunk ** 2))) < SILENCE_RMS:
                reason = "silence"
            elif settings["transcription"]["diarization"] and not any(min(hi, t["end"]) - max(lo, t["start"]) > 0 for t in turns):
                reason = "music"  # ponytail: "no speech found" stands in for a music detector; add a classifier if noise must differ
            else:
                reason = "speech_without_transcript"
            gaps.append(Gap(from_=stamp(cursor), to=stamp(b["start"]), reason=reason))
        cursor = max(cursor, b["end"])
    expected = round(total)
    gap_s = sum(_sec(g.to) - _sec(g.from_) for g in gaps)
    ps = [b.confidence for b in out if b.confidence is not None]
    quality = {"duration_s": round(total, 3), "turns": len(out), "speakers": len(labels)} | ({"confidence": round(sum(ps) / len(ps), 3)} if ps else {})
    return out, AdapterCoverage(unit="seconds", expected=expected, covered=max(0, expected - floor(gap_s)), gaps=gaps), quality


def _sec(t: str) -> float:
    h, m, s = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def not_transcribed(item, total: float, kind: str) -> AdapterResult:
    """Model policy `none`: no model may run, so the recording is kept whole, by reference, and flagged."""
    block = Block(block_no=1, kind="unparsed", text=None, locator=TimeLocator(start=stamp(0), end=stamp(total)),
                  media=Media(ref=f"artifact:{item.artifact_id}", mime=item.detected_type))
    return AdapterResult(artifact_id=item.artifact_id, adapter=f"{kind}@{VERSION}", method="transcription", model=None,
                         quality={"duration_s": round(total, 3)}, blocks=[block],
                         coverage=AdapterCoverage(unit="seconds", expected=round(total), covered=0,
                                                  gaps=[Gap(from_=stamp(0), to=stamp(total), reason="model_policy_none")]))


def run(data: bytes, item, settings) -> AdapterResult:
    samples = decode(data)
    if samples.size == 0:
        raise ValueError("no audio stream")
    if item.model_policy == "none":
        return not_transcribed(item, samples.size / RATE, "audio")
    blocks, coverage, quality = speech_blocks(data, samples, item, settings, "audio_clip")
    return AdapterResult(artifact_id=item.artifact_id, adapter=NAME, method="transcription",
                         model=f"whisper.cpp-{settings['transcription']['model']} (local)", quality=quality, coverage=coverage, blocks=blocks)
