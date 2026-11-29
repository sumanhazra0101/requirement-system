"""Object store on LocalStack S3, with its metadata in Postgres (plan Task 3.2)."""
import hashlib
import uuid

import pytest

from reqagent.stores.objects import AlreadyExists, ObjectStore

pytestmark = pytest.mark.docker


@pytest.fixture
def store(pg):
    return ObjectStore(pg)


@pytest.fixture
def prefix():
    return f"s3://reqagent-staging/test-{uuid.uuid4().hex[:8]}"


def test_write_once(store, prefix):
    store.put(f"{prefix}/a", b"one")
    with pytest.raises(AlreadyExists):
        store.put(f"{prefix}/a", b"two")
    assert store.get(f"{prefix}/a") == b"one"
    assert store.put(f"{prefix}/a", b"one") == hashlib.sha256(b"one").hexdigest()  # the same bytes again: a retry, not an error
    store.put(f"{prefix}/b", b"x", write_once=False)
    store.put(f"{prefix}/b", b"y", write_once=False)
    assert store.get(f"{prefix}/b") == b"y"


def test_sha256_returned_and_stored(store, prefix, pg):
    sha = store.put(f"{prefix}/c.json", b'{"a": 1}')
    assert sha == hashlib.sha256(b'{"a": 1}').hexdigest()
    row = store.meta(f"{prefix}/c.json")
    assert row["sha256"] == sha and row["size_bytes"] == 8 and row["content_type"] == "application/json"
    assert row["area"] == "reqagent-staging"


def test_case_keys_go_to_cases_bucket(store):
    key = f"case/RC-T-{uuid.uuid4().hex[:6]}/results/task-1.json"
    store.put(key, b"{}")
    assert store.meta(key)["area"] == "reqagent-cases"
    assert store.client.get_object(Bucket=store.physical("reqagent-cases"), Key=key)["Body"].read() == b"{}"
    assert store.list(key.rsplit("/", 1)[0]) == [key]


def test_archive_write_once(store):
    key = f"archive/RC-T-{uuid.uuid4().hex[:6]}/case.json"
    store.put(key, b"1", write_once=False)  # the archive ignores write_once=False
    with pytest.raises(AlreadyExists):
        store.put(key, b"2", write_once=False)
    assert store.meta(key)["area"] == "reqagent-archive"


def test_move_copies_then_deletes(store, prefix):
    store.put(f"{prefix}/m", b"data")
    dst = f"s3://reqagent-quarantine/{prefix.rsplit('/', 1)[1]}/m"
    store.move(f"{prefix}/m", dst)
    assert not store.exists(f"{prefix}/m") and store.meta(f"{prefix}/m") is None
    assert store.get(dst) == b"data"


def test_lost_objects_reported_after_reset(store, prefix):
    store.put(f"{prefix}/kept", b"k")
    store.put(f"{prefix}/lost", b"l")
    bucket, key = store.split(f"{prefix}/lost")
    store.client.delete_object(Bucket=store.physical(bucket), Key=key)  # what a LocalStack restart does to every object
    lost = store.check_consistency()
    assert f"{prefix}/lost" in lost and f"{prefix}/kept" not in lost
    store.put(f"{prefix}/lost", b"l")  # writing the same bytes again heals it
    assert f"{prefix}/lost" not in store.check_consistency()


def test_unknown_bucket_refused(store):
    with pytest.raises(ValueError):
        store.put("s3://somewhere-else/x", b"1")
    with pytest.raises(ValueError):
        store.put("notes/x", b"1")
