import json

import pytest

from dbt_state_diff import loader


def test_load_manifest_reads_valid_file(tmp_path):
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps({"nodes": {}, "metadata": {}}))
    data = loader.load_manifest(str(p))
    assert data["nodes"] == {}


def test_load_manifest_missing_file_raises():
    with pytest.raises(loader.ManifestError) as exc:
        loader.load_manifest("/no/such/file.json")
    assert "not found" in str(exc.value).lower()


def test_load_manifest_invalid_json_raises(tmp_path):
    p = tmp_path / "manifest.json"
    p.write_text("{not valid json")
    with pytest.raises(loader.ManifestError) as exc:
        loader.load_manifest(str(p))
    assert "invalid json" in str(exc.value).lower()


def test_load_manifest_not_a_manifest_raises(tmp_path):
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps({"something": "else"}))
    with pytest.raises(loader.ManifestError):
        loader.load_manifest(str(p))


def test_schema_version_parses_v12():
    manifest = {"metadata": {"dbt_schema_version": "https://schemas.getdbt.com/dbt/manifest/v12.json"}}
    assert loader.schema_version(manifest) == 12


def test_schema_version_missing_returns_none():
    assert loader.schema_version({"metadata": {}}) is None
    assert loader.schema_version({}) is None
