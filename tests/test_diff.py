import json

from dbt_state_diff import diff
from tests.helpers import make_node


def _manifest(nodes_dict, disabled=None, version=12):
    return {
        "metadata": {"dbt_schema_version": f"https://schemas.getdbt.com/dbt/manifest/v{version}.json"},
        "nodes": nodes_dict,
        "disabled": disabled or {},
    }


def test_diff_flags_modified_node_with_reasons():
    prev = _manifest({"model.p.a": make_node(raw_code="select 1")})
    curr = _manifest({"model.p.a": make_node(raw_code="select 2")})
    result = diff.diff_manifests(curr, prev)
    assert len(result.modified) == 1
    nd = result.modified[0]
    assert nd.unique_id == "model.p.a"
    assert set(nd.changed_dimensions) == {"body"}


def test_diff_unchanged_node_not_reported():
    node = make_node(raw_code="select 1")
    result = diff.diff_manifests(_manifest({"model.p.a": node}), _manifest({"model.p.a": node}))
    assert result.modified == []
    assert result.has_changes is False


def test_diff_new_node():
    prev = _manifest({})
    curr = _manifest({"model.p.a": make_node()})
    result = diff.diff_manifests(curr, prev)
    assert result.new == ["model.p.a"]
    assert result.modified == []


def test_diff_removed_node():
    prev = _manifest({"model.p.a": make_node()})
    curr = _manifest({})
    result = diff.diff_manifests(curr, prev)
    assert result.removed == ["model.p.a"]


def test_diff_disabled_node_counts_as_removed():
    # A node moved to the current manifest's `disabled` map is absent from
    # relevant_nodes (which reads only `nodes`), so it is reported as removed.
    prev = _manifest({"model.p.a": make_node()})
    curr = _manifest({}, disabled={"model.p.a": [make_node()]})
    result = diff.diff_manifests(curr, prev)
    assert result.removed == ["model.p.a"]


def test_diff_results_sorted_and_summary():
    prev = _manifest({"model.p.b": make_node(raw_code="1"), "model.p.z": make_node()})
    curr = _manifest({
        "model.p.b": make_node(raw_code="2"),
        "model.p.a": make_node(),  # new
    })
    result = diff.diff_manifests(curr, prev)
    assert result.new == ["model.p.a"]
    assert result.removed == ["model.p.z"]
    assert [n.unique_id for n in result.modified] == ["model.p.b"]
    assert result.summary == {"modified": 1, "new": 1, "removed": 1}
    assert result.current_schema_version == 12
    assert result.previous_schema_version == 12
    assert result.has_changes is True


def test_compare_manifests_reads_files(tmp_path):
    prev_p = tmp_path / "prev.json"
    curr_p = tmp_path / "curr.json"
    prev_p.write_text(json.dumps(_manifest({"model.p.a": make_node(raw_code="1")})))
    curr_p.write_text(json.dumps(_manifest({"model.p.a": make_node(raw_code="2")})))
    result = diff.compare_manifests(str(curr_p), str(prev_p))
    assert [n.unique_id for n in result.modified] == ["model.p.a"]


def test_public_api_exports():
    import dbt_state_diff

    assert hasattr(dbt_state_diff, "compare_manifests")
    assert hasattr(dbt_state_diff, "DiffResult")
    assert hasattr(dbt_state_diff, "NodeDiff")
