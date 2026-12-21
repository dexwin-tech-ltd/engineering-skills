---
name: factory-view
description: >-
  Factory-agnostic visualizer: read a factory config YAML, regenerate local
  output (not committed), then use the HTML map, JSON graph, and findings report.
  Use when onboarding to a skills-based software factory, tracing workflows, or
  improving factory wiring. Always run the generator before reading artifacts.
---

# Factory View

Read-only map of skills, states, and documented transitions for **any** factory
described in YAML. Each team’s map reflects **their** config (subset of skills,
paths, and prompts)—not every skill listed in a shared template.

**Source of truth:** factory config YAML. **Generated artifacts** under
`output/` are local only (gitignored); regenerate before humans or agents rely on
them.

## When to use

- Onboard to a skills repo with a clear start-to-end mental model.
- After workflow changes, update the factory **config**, regenerate, then review.
- Agents: run the generator, then read `output/factory-graph.json` and
  `output/factory-findings.md` before proposing factory improvements.

## Setup in a new factory

1. Copy the `factory-view/` folder into the skills repository.
2. Author a config (see [config schema](references/config-schema.md)):
   - `factory-view/factory.yaml`, or
   - `factory-view/configs/<your-factory>.yaml`
3. Set `meta.repository_root` relative to the config file so it points at the
   skills repo root.
4. Trim `nodes`, `paths`, and `exclude_skills` to the skills **you** use.
5. **Regenerate** artifacts (below). Commit **config** changes only—not `output/`.

This repo ships an example config: `configs/engineering-skills.yaml`.

## Regenerate (humans and agents)

**Always run this** after cloning, changing config, or before reading JSON/findings.

From the skills repository root:

```bash
python3 factory-view/scripts/generate_factory_view.py \
  --config factory-view/configs/engineering-skills.yaml
```

Replace `--config` with your `factory.yaml` when documenting another factory.
Use a dedicated `--output` directory when maintaining multiple factory configs.

| Flag | Purpose |
|------|---------|
| `--config` | Factory YAML (default: `factory.yaml` or example config) |
| `--output` | Output directory (default: `factory-view/output`) |
| `--repo-root` | Override `meta.repository_root` |
| `--vendor` | Path to bundled `cytoscape.min.js` |

Uses PyYAML when installed; otherwise Ruby `psych`. Optional:
`pip install -r factory-view/scripts/requirements.txt`

Details and agent checklist: [output/README.md](output/README.md).

## Artifacts (local, after regen)

| File | Purpose |
|------|---------|
| `output/factory-map.html` | Interactive diagram |
| `output/factory-graph.json` | Nodes, edges, metadata for agents |
| `output/factory-findings.md` | Reachability, drift, loops, overlaps |

```bash
open factory-view/output/factory-map.html
```

Serve over HTTP if your environment blocks `file://` (e.g.
`python3 -m http.server 8765 --directory factory-view` then open
`/output/factory-map.html`).

The HTML references `cytoscape.min.js` via paths relative to `--output` and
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