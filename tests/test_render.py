import json

from dbt_state_diff import diff, render
from tests.helpers import make_node


def _result():
    prev = {"nodes": {"model.p.a": make_node(raw_code="select 1", unrendered_config={"materialized": "view"})}, "disabled": {}}
    curr = {"nodes": {
        "model.p.a": make_node(raw_code="select 2\nfrom t", unrendered_config={"materialized": "table"}),
        "model.p.new": make_node(),
    }, "disabled": {}}
    return diff.diff_manifests(curr, prev)


def test_render_text_lists_buckets_and_reasons():
    out = render.render_text(_result())
    assert "Modified (1)" in out
    assert "model.p.a" in out
    assert "body" in out
    assert "materialized" in out and "view" in out and "table" in out
    assert "New (1)" in out
    assert "model.p.new" in out
    assert "Removed (0)" in out


def test_render_text_body_shows_unified_diff():
    out = render.render_text(_result())
    assert "-select 1" in out
    assert "+select 2" in out


def test_render_text_select_filters_buckets():
    out = render.render_text(_result(), select={"new"})
    assert "New (1)" in out
    assert "Modified" not in out
    assert "Removed" not in out


def test_render_markdown_has_headings():
    out = render.render_markdown(_result())
    assert out.startswith("#") or "##" in out
    assert "model.p.a" in out


def test_to_json_dict_shape():
    d = render.to_json_dict(_result())
    assert d["schema_version"] == 1
    assert d["summary"] == {"modified": 1, "new": 1, "removed": 0}
    node = next(n for n in d["modified"] if n["unique_id"] == "model.p.a")
    assert node["resource_type"] == "model"
    assert node["dimensions"]["body"]["changed"] is True
    assert node["dimensions"]["config"]["changes"]["materialized"] == {"old": "view", "new": "table"}
    assert d["new"] == ["model.p.new"]


def test_render_json_is_valid_json():
    out = render.render_json(_result())
    parsed = json.loads(out)
    assert parsed["schema_version"] == 1


def test_to_json_dict_select_filters_and_summary_consistent():
    d = render.to_json_dict(_result(), select={"new"})
    assert d["modified"] == []
    assert d["new"] == ["model.p.new"]
    assert d["summary"] == {"modified": 0, "new": 1, "removed": 0}


def test_render_markdown_select_filters_buckets():
    out = render.render_markdown(_result(), select={"new"})
    assert "New" in out
    assert "Modified" not in out
    assert "Removed" not in out
