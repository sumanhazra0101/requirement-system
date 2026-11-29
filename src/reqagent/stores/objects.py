"""Object store: S3 buckets on LocalStack, with each object's metadata (key, SHA-256, size, type) in Postgres.
Keys are the specs' own (reqagent.core.ids): `s3://<bucket>/...` goes to that bucket, `case/...` to reqagent-cases and
`archive/...` to reqagent-archive, which is always write-once."""
from __future__ import annotations  # the method `list` shadows the builtin inside the class

import hashlib
import mimetypes
import os

import boto3
from botocore.exceptions import ClientError
from psycopg.rows import dict_row

BUCKETS = {f"reqagent-{b}" for b in ("staging", "packages", "quarantine", "security", "cases", "repository", "archive")}
PREFIX_BUCKETS = {"case/": "reqagent-cases", "archive/": "reqagent-archive"}


class AlreadyExists(FileExistsError):
    """A write-once key already holds different bytes."""


def s3_client():
    # LocalStack accepts any credentials; these are its documented dummies, not secrets.
    return boto3.client("s3", endpoint_url=os.environ.get("REQAGENT_S3_URL", "http://localhost:4566"),
                        aws_access_key_id="test", aws_secret_access_key="test", region_name="us-east-1")


class ObjectStore:
    def __init__(self, pool, client=None):
        self.pool = pool
        self.client = client or s3_client()

    @staticmethod
    def split(key: str) -> tuple[str, str]:
        """(bucket, object key) for a spec key."""
        if key.startswith("s3://"):
            bucket, _, rest = key[5:].partition("/")
            if bucket in BUCKETS and rest:
                return bucket, rest
        for prefix, bucket in PREFIX_BUCKETS.items():
            if key.startswith(prefix):
                return bucket, key
        raise ValueError(f"not a store key: {key!r}")

    _made: set = set()

    @staticmethod
    def physical(bucket: str) -> str:
        """The real bucket for a spec bucket. REQAGENT_BUCKET_PREFIX (default `reqagent-`) lets each test database use
        its own buckets, so parallel runs never overwrite each other's objects; the keys themselves never change."""
        return os.environ.get("REQAGENT_BUCKET_PREFIX", "reqagent-") + bucket.removeprefix("reqagent-")

    def _b(self, bucket: str) -> str:
        name = self.physical(bucket)
        if name != bucket and name not in self._made:  # prefixed buckets are made on first use
            try:
                self.client.create_bucket(Bucket=name)
            except ClientError as e:
                if e.response["Error"]["Code"] not in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
                    raise
            self._made.add(name)
        return name

    @staticmethod
    def _join(bucket: str, s3_key: str) -> str:
        return s3_key if bucket in PREFIX_BUCKETS.values() else f"s3://{bucket}/{s3_key}"

    def put(self, key: str, data: bytes, *, write_once: bool = True, content_type: str | None = None) -> str:
        """Write the object and its metadata; returns its SHA-256. Writing the same bytes to a write-once key again is a
        retry and succeeds (it also rewrites an object the store lost); different bytes raise AlreadyExists."""
        bucket, s3_key = self.split(key)
        once = write_once or bucket == "reqagent-archive"
        sha = hashlib.sha256(data).hexdigest()
        ctype = content_type or mimetypes.guess_type(s3_key)[0] or "application/octet-stream"
        with self.pool.connection() as conn:
            if once:
                row = conn.execute(
                    """INSERT INTO app.objects (key, sha256, size_bytes, content_type, area, write_once)
                       VALUES (%s,%s,%s,%s,%s,true) ON CONFLICT (key) DO NOTHING RETURNING key""",
                    (key, sha, len(data), ctype, bucket)).fetchone()
                if row is None:
                    (old,) = conn.execute("SELECT sha256 FROM app.objects WHERE key = %s", (key,)).fetchone()
                    if old != sha:
                        raise AlreadyExists(key)
                    if self.exists(key):
                        return sha
            else:
                conn.execute(
                    """INSERT INTO app.objects (key, sha256, size_bytes, content_type, area, write_once)
                       VALUES (%s,%s,%s,%s,%s,false) ON CONFLICT (key) DO UPDATE
                       SET sha256 = excluded.sha256, size_bytes = excluded.size_bytes, content_type = excluded.content_type""",
                    (key, sha, len(data), ctype, bucket))
        self.client.put_object(Bucket=self._b(bucket), Key=s3_key, Body=data, ContentType=ctype, ServerSideEncryption="AES256")
        return sha

    def get(self, key: str) -> bytes:
        bucket, s3_key = self.split(key)
        return self.client.get_object(Bucket=self._b(bucket), Key=s3_key)["Body"].read()

    def exists(self, key: str) -> bool:
        bucket, s3_key = self.split(key)
        try:
            self.client.head_object(Bucket=self._b(bucket), Key=s3_key)
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] in ("404", "NoSuchKey", "NotFound"):
                return False
            raise

    def list(self, prefix: str) -> list[str]:
        bucket, s3_prefix = self.split(prefix)
        pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self._b(bucket), Prefix=s3_prefix)
        return sorted(self._join(bucket, o["Key"]) for page in pages for o in page.get("Contents", []))

    def meta(self, key: str) -> dict | None:
        with self.pool.connection() as conn:
            return conn.cursor(row_factory=dict_row).execute("SELECT * FROM app.objects WHERE key = %s", (key,)).fetchone()

    def move(self, src: str, dst: str) -> str:
        """Copy, then delete the source (staging to the package store, quarantine or the security store)."""
        sha = self.put(dst, self.get(src))
        bucket, s3_key = self.split(src)
        self.client.delete_object(Bucket=self._b(bucket), Key=s3_key)
        with self.pool.connection() as conn:
            conn.execute("DELETE FROM app.objects WHERE key = %s", (src,))
        return sha

    def check_consistency(self) -> list[str]:
        """Keys Postgres knows but the store has lost (LocalStack 3.0 keeps nothing across restarts). Run at start."""
        with self.pool.connection() as conn:
            rows = conn.execute("SELECT key, area FROM app.objects ORDER BY key").fetchall()
        present: dict[str, set[str]] = {}
        for _, area in rows:
            if area not in present:
                pages = self.client.get_paginator("list_objects_v2").paginate(Bucket=self._b(area))
                present[area] = {o["Key"] for page in pages for o in page.get("Contents", [])}
        return [key for key, area in rows if self.split(key)[1] not in present[area]]
