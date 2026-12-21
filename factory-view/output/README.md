# Factory view outputs (generated, not committed)

Artifacts here are produced by `scripts/generate_factory_view.py`. They reflect **your** factory config (which skills and paths you document)—not a generic snapshot of every skill that might exist in a template repo.

**Do not commit** files in this directory. **Do not hand-edit** them; change the config YAML and regenerate.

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
| `factory-map.html` | Interactive diagram (open in browser; serve over HTTP if needed) |
| `factory-graph.json` | Machine-readable graph for agents |
| `factory-findings.md` | Reachability, drift, loops, overlaps |

## Agents

1. Confirm or update the factory **config** YAML for the skills this repo actually uses.
2. **Run the generator** (commands above) so `output/` exists and matches the config.
3. Read `factory-graph.json` and `factory-findings.md` before proposing factory wiring changes.
4. Commit **config** changes only; never commit generated files under `output/`.