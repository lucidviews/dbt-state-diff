# AGENTS.md - dbt-state-diff

A standalone CLI + Python library that emulates dbt's `state:modified` selection
between two `manifest.json` files and reports **what** changed per node (dbt
itself only reports *which* nodes changed).

No dbt install required. Reads raw `manifest.json` as JSON. Standard library only.

## When to use it

- Reviewing what changed between two dbt runs (pre-deploy, PR review).
- Programmatically deciding whether anything relevant changed before triggering
  downstream work.

Prefer the **library** (`compare_manifests`) when you are inside Python and want
the structured result. Prefer the **CLI with `--format json`** when you are
orchestrating from a shell or another language.

## CLI

```
dbt-state-diff --state PREV_MANIFEST [--current target/manifest.json]
               [--select modified|new|removed]  # repeatable; default all
               [--format text|markdown|json]     # default text
```

- `--state` points at the PREVIOUS manifest (mirrors dbt's `--state`).
- `--current` defaults to `target/manifest.json`.

### Exit codes (branch on these; do not parse text)

- `0` - ran successfully, **no** differences.
- `1` - ran successfully, differences found.
- `2` - usage/input error (missing file, invalid JSON, bad args). Message on stderr.

### JSON output schema (`--format json`)

`schema_version` is the OUTPUT contract version (currently `1`), independent of
the dbt manifest version. Pin against it.

```json
{
  "schema_version": 1,
  "summary": {"modified": 1, "new": 0, "removed": 0},
  "manifest_schema_version": {"current": 12, "previous": 12},
  "modified": [
    {
      "unique_id": "model.shop.orders",
      "resource_type": "model",
      "dimensions": {
        "body":   {"changed": true, "old": "select ...", "new": "select ..."},
        "config": {"changed": true, "changes": {"materialized": {"old": "view", "new": "table"}}}
      }
    }
  ],
  "new": [],
  "removed": []
}
```

Dimension detail shapes:
- `body`, `fqn`: `{"changed": true, "old": ..., "new": ...}`
- `config`, `relation`, `persisted_description`: `{"changed": true, "changes": {<key>: {"old": ..., "new": ...}}}`

Only changed dimensions appear under `dimensions`.

## Python API

```python
from dbt_state_diff import compare_manifests

result = compare_manifests("target/manifest.json", "prev/manifest.json")
if result.has_changes:
    for nd in result.modified:
        print(nd.unique_id, list(nd.changed_dimensions))  # e.g. ['body', 'config']
print(result.summary)  # {"modified": ..., "new": ..., "removed": ...}
```

`compare_manifests(current_path, previous_path) -> DiffResult`. `DiffResult` has
`.modified` (list of `NodeDiff`), `.new`/`.removed` (lists of unique_ids),
`.summary`, and `.has_changes`. Each `NodeDiff` has `.unique_id`,
`.resource_type`, and `.changed_dimensions` (name -> `DimensionChange(changed, detail)`).

## Limitations (do NOT treat as a 1:1 dbt replica)

This tool intentionally omits parts of real dbt `state:modified`. When exact
parity with dbt selection matters, use dbt itself.

- **No macro propagation.** dbt flags a model as modified if an upstream macro's
  SQL changed, even when the model's own SQL is unchanged. This tool does not.
- **No `state:modified.contract`.** Contract/constraint changes are not detected.
- **Scope is models, seeds, snapshots, and tests only.** Sources, exposures,
  metrics, semantic models, saved queries, and unit tests are not compared.
- Targets manifest schema **v12**; v10/v11 are best-effort; other versions warn
  and proceed.
