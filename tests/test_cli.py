import json

import pytest

from dbt_state_diff import cli
from tests.helpers import make_node


def _write_manifest(path, nodes_dict, version=12):
    path.write_text(json.dumps({
        "metadata": {"dbt_schema_version": f"https://schemas.getdbt.com/dbt/manifest/v{version}.json"},
        "nodes": nodes_dict,
        "disabled": {},
    }))


def test_cli_reports_changes_exit_1(tmp_path, capsys):
    prev = tmp_path / "prev.json"
    curr = tmp_path / "curr.json"
    _write_manifest(prev, {"model.p.a": make_node(raw_code="select 1")})
    _write_manifest(curr, {"model.p.a": make_node(raw_code="select 2")})
    code = cli.main(["--state", str(prev), "--current", str(curr)])
    out = capsys.readouterr().out
    assert code == 1
    assert "Modified (1)" in out


def test_cli_no_changes_exit_0(tmp_path, capsys):
    node = make_node(raw_code="select 1")
    prev = tmp_path / "prev.json"
    curr = tmp_path / "curr.json"
    _write_manifest(prev, {"model.p.a": node})
    _write_manifest(curr, {"model.p.a": node})
    code = cli.main(["--state", str(prev), "--current", str(curr)])
    assert code == 0


def test_cli_missing_file_exit_2(tmp_path, capsys):
    prev = tmp_path / "prev.json"
    _write_manifest(prev, {})
    code = cli.main(["--state", str(prev), "--current", "/no/such.json"])
    err = capsys.readouterr().err
    assert code == 2
    assert "not found" in err.lower()


def test_cli_requires_current(tmp_path):
    # both manifests are required; omitting --current is a usage error (argparse exits 2)
    prev = tmp_path / "prev.json"
    _write_manifest(prev, {})
    with pytest.raises(SystemExit) as exc:
        cli.main(["--state", str(prev)])
    assert exc.value.code == 2


def test_cli_requires_state(tmp_path):
    curr = tmp_path / "curr.json"
    _write_manifest(curr, {})
    with pytest.raises(SystemExit) as exc:
        cli.main(["--current", str(curr)])
    assert exc.value.code == 2


def test_cli_json_format(tmp_path, capsys):
    prev = tmp_path / "prev.json"
    curr = tmp_path / "curr.json"
    _write_manifest(prev, {"model.p.a": make_node(raw_code="1")})
    _write_manifest(curr, {"model.p.a": make_node(raw_code="2")})
    code = cli.main(["--state", str(prev), "--current", str(curr), "--format", "json"])
    out = capsys.readouterr().out
    assert code == 1
    parsed = json.loads(out)
    assert parsed["summary"]["modified"] == 1


def test_cli_unsupported_version_warns(tmp_path, capsys):
    prev = tmp_path / "prev.json"
    curr = tmp_path / "curr.json"
    _write_manifest(prev, {"model.p.a": make_node(raw_code="1")}, version=99)
    _write_manifest(curr, {"model.p.a": make_node(raw_code="2")}, version=99)
    cli.main(["--state", str(prev), "--current", str(curr)])
    err = capsys.readouterr().err
    assert "schema version" in err.lower()


def test_cli_select_scopes_summary_and_exit(tmp_path, capsys):
    # modified node, no new nodes; --select new => nothing in scope => exit 0, zero summary
    prev = tmp_path / "prev.json"
    curr = tmp_path / "curr.json"
    _write_manifest(prev, {"model.p.a": make_node(raw_code="1")})
    _write_manifest(curr, {"model.p.a": make_node(raw_code="2")})
    code = cli.main(["--state", str(prev), "--current", str(curr), "--select", "new", "--format", "json"])
    out = capsys.readouterr().out
    parsed = json.loads(out)
    assert code == 0
    assert parsed["summary"] == {"modified": 0, "new": 0, "removed": 0}
    assert parsed["modified"] == []
    assert parsed["new"] == []
