def make_node(**overrides) -> dict:
    """Build a minimal in-scope manifest node dict for tests."""
    node = {
        "resource_type": "model",
        "raw_code": "select 1",
        "fqn": ["proj", "my_model"],
        "unrendered_config": {"materialized": "view"},
        "config": {"persist_docs": {}},
        "description": "",
        "columns": {},
    }
    node.update(overrides)
    return node
