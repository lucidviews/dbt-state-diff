from dbt_state_diff import compare
from tests.helpers import make_node


def test_same_body_detects_change():
    old = make_node(raw_code="select 1")
    new = make_node(raw_code="select 2")
    result = compare.same_body(old, new)
    assert result.changed is True
    assert result.detail == {"old": "select 1", "new": "select 2"}


def test_same_body_no_change():
    old = make_node(raw_code="select 1")
    new = make_node(raw_code="select 1")
    assert compare.same_body(old, new).changed is False


def test_same_config_detects_changed_key():
    old = make_node(unrendered_config={"materialized": "view"})
    new = make_node(unrendered_config={"materialized": "table"})
    result = compare.same_config(old, new)
    assert result.changed is True
    assert result.detail["changes"] == {"materialized": {"old": "view", "new": "table"}}


def test_same_config_ignores_equal_config():
    old = make_node(unrendered_config={"materialized": "view"})
    new = make_node(unrendered_config={"materialized": "view"})
    assert compare.same_config(old, new).changed is False


def test_same_fqn_detects_change():
    old = make_node(fqn=["proj", "a"])
    new = make_node(fqn=["proj", "b"])
    result = compare.same_fqn(old, new)
    assert result.changed is True
    assert result.detail == {"old": ["proj", "a"], "new": ["proj", "b"]}


def test_same_database_representation_uses_unrendered_config():
    old = make_node(unrendered_config={"schema": "staging"})
    new = make_node(unrendered_config={"schema": "marts"})
    result = compare.same_database_representation(old, new)
    assert result.changed is True
    assert result.detail["changes"] == {"schema": {"old": "staging", "new": "marts"}}


def test_same_database_representation_ignores_non_relation_keys():
    old = make_node(unrendered_config={"materialized": "view", "schema": "s"})
    new = make_node(unrendered_config={"materialized": "table", "schema": "s"})
    assert compare.same_database_representation(old, new).changed is False


def test_same_persisted_description_changed_when_persist_relation_on():
    cfg = {"persist_docs": {"relation": True}}
    old = make_node(config=cfg, description="old desc")
    new = make_node(config=cfg, description="new desc")
    result = compare.same_persisted_description(old, new)
    assert result.changed is True
    assert result.detail["changes"]["description"] == {"old": "old desc", "new": "new desc"}


def test_same_persisted_description_ignored_when_persist_off():
    old = make_node(config={"persist_docs": {}}, description="old desc")
    new = make_node(config={"persist_docs": {}}, description="new desc")
    assert compare.same_persisted_description(old, new).changed is False


def test_same_persisted_description_column_docs():
    cfg = {"persist_docs": {"columns": True}}
    old = make_node(config=cfg, columns={"id": {"description": "a"}})
    new = make_node(config=cfg, columns={"id": {"description": "b"}})
    result = compare.same_persisted_description(old, new)
    assert result.changed is True
    assert result.detail["changes"]["columns"]["old"] == {"id": "a"}
    assert result.detail["changes"]["columns"]["new"] == {"id": "b"}


def test_compare_node_returns_all_dimensions():
    old = make_node(raw_code="select 1")
    new = make_node(raw_code="select 2")
    dims = compare.compare_node(old, new)
    assert set(dims) == {"body", "config", "persisted_description", "fqn", "relation"}
    assert dims["body"].changed is True
    assert dims["config"].changed is False


def test_same_config_ignores_excluded_fields():
    # tags-only and group-only changes must NOT be reported by same_config
    for field, a, b in [("tags", ["x"], ["y"]), ("group", "g1", "g2")]:
        old = make_node(unrendered_config={"materialized": "view", field: a})
        new = make_node(unrendered_config={"materialized": "view", field: b})
        assert compare.same_config(old, new).changed is False, field


def test_same_config_excludes_relation_keys():
    # database/schema/alias belong to same_database_representation, not same_config
    old = make_node(unrendered_config={"schema": "staging"})
    new = make_node(unrendered_config={"schema": "marts"})
    assert compare.same_config(old, new).changed is False


def test_same_config_detects_added_and_removed_keys():
    old = make_node(unrendered_config={"materialized": "view"})
    new = make_node(unrendered_config={"materialized": "view", "tags_note": "x"})
    result = compare.same_config(old, new)
    assert result.changed is True
    assert result.detail["changes"]["tags_note"] == {"old": None, "new": "x"}
