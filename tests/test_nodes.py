from dbt_state_diff import nodes


def test_relevant_nodes_filters_by_resource_type():
    manifest = {
        "nodes": {
            "model.p.a": {"resource_type": "model"},
            "seed.p.s": {"resource_type": "seed"},
            "snapshot.p.snap": {"resource_type": "snapshot"},
            "test.p.t": {"resource_type": "test"},
            "operation.p.hook": {"resource_type": "operation"},
        }
    }
    result = nodes.relevant_nodes(manifest)
    assert set(result) == {"model.p.a", "seed.p.s", "snapshot.p.snap", "test.p.t"}


def test_relevant_nodes_empty_when_no_nodes():
    assert nodes.relevant_nodes({}) == {}
    assert nodes.relevant_nodes({"nodes": {}}) == {}


def test_disabled_nodes_takes_first_entry_and_filters():
    manifest = {
        "disabled": {
            "model.p.off": [{"resource_type": "model", "name": "off"}],
            "source.p.src": [{"resource_type": "source"}],
        }
    }
    result = nodes.disabled_nodes(manifest)
    assert set(result) == {"model.p.off"}
    assert result["model.p.off"]["name"] == "off"


def test_disabled_nodes_handles_missing_key():
    assert nodes.disabled_nodes({}) == {}
    assert nodes.disabled_nodes({"disabled": None}) == {}
