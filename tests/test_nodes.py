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
