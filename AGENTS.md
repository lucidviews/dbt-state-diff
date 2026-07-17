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
dbt-state-diff --state PREV_MANIFEST --current CURRENT_MANIFEST
               [--select modified|new|removed]  # repeatable; default all
               [--format text|markdown|json]     # default text
```

- `--state` points at the PREVIOUS manifest (mirrors dbt's `--state`). Required.
- `--current` points at the current manifest. Required.
- Both manifests must be passed explicitly; there is no default path. Omitting
  either is a usage error (exit code 2).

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

## Fidelity & versioning reference

**Keep this section current whenever the comparison logic changes.**

### Manifest version this tool was built against

- **dbt manifest schema:** **v12** (dbt-core 1.10 - 1.12+). Best-effort for
  v10/v11 (see `SUPPORTED_SCHEMA_VERSIONS` in `src/dbt_state_diff/loader.py`).
- **dbt comparison logic mirrored:** verified against **dbt-core `1.9.latest`**
  (the `same_*` semantics have been stable across the v12-era lines).
  - Node selection: `core/dbt/graph/selector_methods.py` (`StateSelectorMethod`)
  - Per-node comparison: `core/dbt/contracts/graph/nodes.py`
    (`same_body`, `same_config`, `same_persisted_description`, `same_fqn`,
    `same_database_representation`)
- **When you change the comparison logic, update this block** to state the dbt
  version / manifest schema you re-validated against.

### Where the ignored config keys are defined (fetch dynamically if stale)

`same_config` (`src/dbt_state_diff/compare.py`, constant `_CONFIG_EXCLUDE`)
ignores the config fields dbt marks `CompareBehavior.Exclude`. As currently
reflected in this tool that set is: `database`, `schema`, `alias`, `tags`,
`group` (`database`/`schema`/`alias` are compared instead by the `relation`
dimension).

This set is **defined in dbt, not here**, and can change between dbt versions.
An agent should re-fetch the source of truth rather than trust this list if
parity matters:

- **Field definitions (the Exclude markers):** dbt-core
  `core/dbt/artifacts/resources/v1/config.py` - look for `NodeConfig` (and its
  base config classes) fields whose metadata is `CompareBehavior.Exclude.meta()`
  or `metas(..., CompareBehavior.Exclude)`.
  https://github.com/dbt-labs/dbt-core/blob/main/core/dbt/artifacts/resources/v1/config.py
- **Comparison machinery:** dbt-common
  `dbt_common/contracts/config/base.py` - `BaseConfig.same_contents` iterates
  fields and calls `CompareBehavior.should_include(fld)` to decide what counts.
  https://github.com/dbt-labs/dbt-common/blob/main/dbt_common/contracts/config/base.py

If the Exclude set has changed upstream, update `_CONFIG_EXCLUDE` in
`src/dbt_state_diff/compare.py` (and this section) to match.
