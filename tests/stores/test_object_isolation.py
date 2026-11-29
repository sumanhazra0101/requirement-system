"""Each test database gets its own buckets (REQAGENT_BUCKET_PREFIX), so parallel runs never overwrite each other's
objects. Keys stay the specs' own (s3://reqagent-packages/...); only the physical bucket changes."""
import pytest

from reqagent.stores.objects import ObjectStore, s3_client

pytestmark = pytest.mark.docker


def test_keys_stay_logical_and_objects_land_in_the_prefixed_bucket(pg, monkeypatch):
    monkeypatch.setenv("REQAGENT_BUCKET_PREFIX", "reqagent-isotest-")
    store = ObjectStore(pg)
    key = "s3://reqagent-packages/RC-ISO/pkg-1/manifest.json"
    store.put(key, b"{}", write_once=False)
    assert store.get(key) == b"{}" and store.list("s3://reqagent-packages/RC-ISO/") == [key]
    s3 = s3_client()
    assert s3.get_object(Bucket="reqagent-isotest-packages", Key="RC-ISO/pkg-1/manifest.json")["Body"].read() == b"{}"
    s3.delete_object(Bucket="reqagent-isotest-packages", Key="RC-ISO/pkg-1/manifest.json")


def test_default_prefix_is_the_real_bucket(monkeypatch):
    monkeypatch.delenv("REQAGENT_BUCKET_PREFIX", raising=False)
    assert ObjectStore.physical("reqagent-packages") == "reqagent-packages"
