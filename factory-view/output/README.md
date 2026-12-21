# Factory view outputs (generated, not committed)

> **Not for agent skill discovery.** These files are for **humans** (browser map
> and review notes). **Coding agents must not** load `output/` to learn which
> skills exist or how to run workflows—use each skill’s `SKILL.md` and the repo’s
> normal skill discovery instead.

Regenerate after config changes, then open `factory-map.html`.

Artifacts here are produced by `scripts/generate_factory_view.py`. They reflect
**your** factory config (which skills and paths you document)—not every skill in
a template repo.

**Do not commit** files in this directory. **Do not hand-edit** them; change the
config YAML and regenerate.

## Regenerate (required before use)

From the **skills repository root** (parent of `factory-view/`):

```bash
python3 factory-view/scripts/generate_factory_view.py \
  --config factory-view/configs/engineering-skills.yaml
```

Use your own config when documenting a different factory:

```bash
python3 factory-view/scripts/generate_factory_view.py \
  --config factory-view/factory.yaml \
  --output factory-view/output
```

| Flag | Purpose |
|------|---------|
| `--config` | Factory YAML (`factory.yaml` or `configs/<name>.yaml`) |
| `--output` | Output directory (default: `factory-view/output`) |
| `--repo-root` | Override `meta.repository_root` |

Optional: `pip install -r factory-view/scripts/requirements.txt` (otherwise Ruby `psych` loads YAML).

## Files created

| File | Use |
|------|-----|
| `factory-map.html` | **Start here** — browser map, inspector, example prompts |
| `factory-findings.md` | Human-readable drift / reachability / overlap notes |
| `factory-graph.json` | Optional structured export (tooling); not for agent consumption |

## Maintainers

1. Edit the factory **config** YAML for the skills your team actually uses.
2. Run the generator so `output/` matches the config.
3. Commit **config** only; keep `output/` gitignored.
4. Use PR screenshots under `docs/screenshots/` only when the UI changes materially.