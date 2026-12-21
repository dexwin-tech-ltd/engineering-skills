---
name: factory-view
description: >-
  Visualize the engineering-skills factory from factory.yaml: interactive map,
  machine-readable graph JSON, and findings report. Use when onboarding to the
  skill family, tracing issue-to-merge flow, or giving agents context to improve
  factory wiring. Regenerate outputs after editing factory.yaml.
---

# Factory View

Read-only map of skills, states, and documented transitions. **Do not hand-edit**
`output/`; regenerate from YAML.

## When to use

- Developer or agent needs a **start-to-end mental model** of issue delivery, PR
  merge, task-level work, grilling, UX, or domain paths.
- After changing skills upstream, **reconcile `factory.yaml`** and regenerate.
- Agents should read `output/factory-graph.json` and `output/factory-findings.md`
  before proposing factory improvements.

## Regenerate

From the repository root:

```bash
python3 factory-view/scripts/generate_factory_view.py
```

Uses PyYAML when installed; otherwise parses YAML via Ruby `psych` (macOS default).
Optional: `pip install -r factory-view/scripts/requirements.txt`

Artifacts (committed):

| File | Purpose |
|------|---------|
| `output/factory-map.html` | Interactive diagram (open in a browser) |
| `output/factory-graph.json` | Nodes, edges, SKILL metadata for agents |
| `output/factory-findings.md` | Reachability, loops, overlaps, drift |

Open the map:

```bash
open factory-view/output/factory-map.html
```

The HTML loads `../vendor/cytoscape.min.js` relative to `output/`.

## Source of truth

- **`factory-view/factory.yaml`** — skills, states, transitions, loops, and
  `evidence` paths. Add or change edges only with a repo citation.
- Skill bodies remain in each skill’s `SKILL.md` and `agents/openai.yaml`; the
  generator embeds current frontmatter and agent YAML into the JSON and click panel.

## Editing the map

1. Update `factory.yaml` (nodes, transitions, `optional`, `similar_to`, paths).
2. Run the generator.
3. Review `factory-findings.md` for unreachable skills or dead ends.
4. Commit `factory.yaml` and `output/` together.

Do **not** modify existing skills when extending the factory view; suggest
improvements in findings or issues instead.

## Diagram UX

- **Path filters** (header): All paths, Issue delivery, Task, PR merge, etc.
- **Legend**: start, skill, state, end, optional (dashed).
- **Click a node**: purpose, transitions, SKILL frontmatter, `openai.yaml`.
- Pan and zoom on the Cytoscape canvas.