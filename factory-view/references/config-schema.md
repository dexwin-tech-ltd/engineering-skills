# Factory config schema

A factory is described by one YAML file (passed to the generator via `--config`).
The generator is **factory-agnostic**; this repository ships an example at
`configs/engineering-skills.yaml`.

Factory view output is for **human onboarding** in this phase.

**Agent skill discovery:** unchanged—read skill directories and `SKILL.md` files.
Do **not** use `factory-view/output/*` or this config as an agent skill catalog.

## Top level

| Key | Required | Purpose |
|-----|----------|---------|
| `meta` | yes | Factory identity, repo roots, discovery, findings |
| `paths` | yes | Named lanes for diagram filters (`label`, `description`, optional `distinction`) |
| `ui.workflows` | no | `primary` and `more` lists of path ids for the workflow picker UI |
| `nodes` | yes | Starts, skills, states, ends |
| `transitions` | yes | Directed edges with `trigger`, optional `evidence` |
| `loops` | no | Named cycles with entry/exit triggers |

## `meta`

| Key | Default | Purpose |
|-----|---------|---------|
| `version` | `1` | Config format version |
| `title` | `"Factory View"` | Diagram title |
| `repository_root` | `..` | Path to skills repo root **relative to the config file** |
| `skill_layout.manifest` | `SKILL.md` | Skill definition file inside each skill directory |
| `skill_layout.agent_config` | *(none)* | Optional relative path (e.g. `agents/openai.yaml`) |
| `skills_discovery.mode` | `top_level_dirs` | `top_level_dirs` or `nested_glob` |
| `skills_discovery.exclude_dirs` | `[]` | Directory names skipped during discovery |
| `skills_discovery.nested_glob` | `**/SKILL.md` | Used when `mode: nested_glob` |
| `index.enabled` | `false` | Cross-check graph vs an inventory |
| `index.type` | — | `readme_section` reads a markdown section |
| `index.path` | `README.md` | Relative to `repository_root` |
| `index.section_header` | — | Exact heading line for `readme_section` |
| `index.item_pattern` | `` `([a-z0-9-]+)` `` | Regex to extract skill names from section |
| `exclude_skills` | `[]` | Discovered dirs ignored in drift checks |
| `retired_skills` | `[]` | Names that should not appear in inventory |
| `findings.dead_end_note` | generic | Shown above dead-end list |
| `findings.workflow_overlaps` | `[]` | Free-form overlap notes |
| `findings.suggestions` | `[]` | Suggested improvements |

## `ui.workflows`

- `primary`: path ids shown as main pills (core delivery lanes first).
- `more`: path ids under the **More** menu, plus a built-in **Overview (all paths)** entry (`all` filter).
- Each path may include `distinction`—one line shown in the More menu explaining how it differs from primary lanes.

## Nodes

- `id`: stable id (convention: `skill:<dir>`, `state:…`, `start:…`, `end:…`)
- `kind`: `start` \| `skill` \| `state` \| `end`
- `skill_dir`: directory under `repository_root` (for `kind: skill`)
- `paths`: list of `paths` keys this node belongs to
- `required`, `role`, `purpose`, `similar_to`, `implicit_invocation`: optional metadata
- `sample_prompts`: optional list of `{ use_case, prompt, paths? }`—shown in the map inspector when the node is selected (`paths` limits visibility to the active workflow filter)

## Transitions

- `from` / `to`: node ids
- `trigger`: label on the diagram edge
- `paths`: lane filter membership
- `optional`: `true` for dashed edges
- `evidence`: repo-relative path or citation (not validated by generator)

## Running for another factory

```bash
python3 factory-view/scripts/generate_factory_view.py \\
  --config path/to/my-factory.yaml \\
  --output path/to/my-factory/output \\
  --repo-root /absolute/skills/repo   # optional override
```

Copy the `factory-view/` skill folder, author `factory.yaml` (or `configs/*.yaml`),
and regenerate into `output/` (gitignored). Commit config only. No code changes
required if skill layout matches `skill_layout`.