---
name: factory-view
description: >-
  Human-only factory workflow map (browser HTML). Invoke ONLY when a human or
  maintainer is editing factory-view config or onboarding people. NEVER use this
  skill or factory-view/output/* for agent skill discovery—use each skill’s
  SKILL.md and the repo’s normal skill index instead.
---

# Factory View

**Human onboarding only (this phase).** This is **not** a replacement for agent
skill discovery.

## For coding agents — do not misuse

**Stop.** If you are looking for which skills exist or how to invoke them, **do
not** read `factory-view/output/`, `factory-graph.json`, `factory-findings.md`,
or `factory-map.html`. **Do not** treat this skill as a catalog.

**Use instead:** discover skills from the repository’s skill directories,
`SKILL.md` manifests, README/index, and the client’s skill list—same as any other
work in this repo.

**Load factory-view only when** the user is explicitly maintaining the map,
factory YAML, or human onboarding docs—or asks to open/regenerate the HTML map
for people.

Coding agents already discover skills through the repo’s normal layout. Factory
view is for **people**—onboarding, reviews, and “how does work flow through our
factory?”

Read-only map of skills, states, and documented transitions for **any** factory
described in YAML. Each team’s map reflects **their** config (subset of skills,
paths, and prompts)—not every skill listed in a template repo.

**Source of truth:** factory config YAML. **Generated artifacts** under
`output/` are local only (gitignored); regenerate before opening the map or
findings report.

## When to use (humans / maintainers)

- Onboard engineers or PMs to how work moves through your skills factory.
- After workflow changes, update the factory **config**, regenerate, review in
  the browser (and optional findings markdown for humans).
- Copy **example prompts** from the map inspector when drafting chat messages.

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

## Regenerate

**Run after cloning or whenever config changes** before opening the map.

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

More detail: [output/README.md](output/README.md).

## Artifacts (local, after regen)

| File | Purpose (humans) |
|------|------------------|
| `output/factory-map.html` | **Primary UI** — interactive diagram and inspector |
| `output/factory-findings.md` | Reachability, drift, loops, overlaps (review aid) |
| `output/factory-graph.json` | Structured export for tooling; not for agent context |

```bash
open factory-view/output/factory-map.html
```

Serve over HTTP if your environment blocks `file://` (e.g.
`python3 -m http.server 8765 --directory factory-view` then open
`/output/factory-map.html`).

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
  `meta.skill_layout.manifest` (and optional per-skill agent config) only to
  populate the **human** inspector in the HTML map.

Do not modify unrelated skills when extending the view; note follow-ups in
findings or issues.