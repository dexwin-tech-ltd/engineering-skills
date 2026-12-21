---
name: factory-view
description: >-
  Factory-agnostic visualizer: read a factory config YAML and generate an
  interactive skill/workflow map, JSON graph, and findings report. Use when
  onboarding to any skills-based software factory, tracing end-to-end flow, or
  giving agents context to improve factory wiring. Regenerate after config changes.
---

# Factory View

Read-only map of skills, states, and documented transitions for **any** factory
described in YAML. **Do not hand-edit** generated `output/`; rerun the generator.

## When to use

- Onboard to a skills repo with a clear start-to-end mental model.
- After workflow changes, update the factory **config** and regenerate.
- Agents read `output/factory-graph.json` and `output/factory-findings.md`
  before proposing factory improvements.

## Setup in a new factory

1. Copy the `factory-view/` folder into the skills repository.
2. Author a config (see [config schema](references/config-schema.md)):
   - `factory-view/factory.yaml`, or
   - `factory-view/configs/<your-factory>.yaml`
3. Set `meta.repository_root` relative to the config file so it points at the
   skills repo root.
4. Regenerate and commit config + `output/` (if you check in artifacts).

This repo includes an example: `configs/engineering-skills.yaml`.

## Regenerate

From the skills repository root:

```bash
python3 factory-view/scripts/generate_factory_view.py \
  --config factory-view/configs/engineering-skills.yaml
```

Options:

| Flag | Purpose |
|------|---------|
| `--config` | Factory YAML (default: `factory.yaml` or example config) |
| `--output` | Output directory (default: `factory-view/output`) |
| `--repo-root` | Override `meta.repository_root` |
| `--vendor` | Path to bundled `cytoscape.min.js` |

Uses PyYAML when installed; otherwise Ruby `psych`. Optional:
`pip install -r factory-view/scripts/requirements.txt`

## Artifacts

| File | Purpose |
|------|---------|
| `output/factory-map.html` | Interactive diagram |
| `output/factory-graph.json` | Nodes, edges, manifest metadata for agents |
| `output/factory-findings.md` | Reachability, drift, loops, overlaps |

```bash
open factory-view/output/factory-map.html
```

The HTML references `cytoscape.min.js` via a path relative to `--output` and
`--vendor` (defaults work when both live under `factory-view/`).

The map opens on one workflow (not “Overview”) with fit-to-view, zoom controls,
optional transition labels, and a guided details panel. **Workflow pills** show
`ui.workflows.primary` lanes first; other paths and **Overview (all paths)** live
under **More**, each with a short `distinction` line. Nodes may define
`sample_prompts` (use-case labels + copy-paste example messages) shown in the
details panel when selected. **Dark / light mode** and last workflow choice are
remembered in the browser.

## Source of truth

- **Your factory config YAML** — nodes, transitions, `evidence`, `meta` for
  discovery and drift checks.
- Skill bodies stay in each skill directory; the generator reads
  `meta.skill_layout.manifest` and optional `agent_config` paths.

Do not modify unrelated skills when extending the view; record suggestions in
findings or issues.