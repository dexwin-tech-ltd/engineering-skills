#!/usr/bin/env python3
"""Generate factory map HTML, JSON graph, and findings from a factory config YAML."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


def _load_yaml_text(text: str) -> dict:
    try:
        import yaml

        return yaml.safe_load(text) or {}
    except ImportError:
        import subprocess

        proc = subprocess.run(
            [
                "ruby",
                "-ryaml",
                "-rjson",
                "-e",
                "puts JSON.generate(YAML.load($stdin.read))",
            ],
            input=text,
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            print(
                "Need PyYAML or Ruby with psych. "
                "Install: pip install -r factory-view/scripts/requirements.txt",
                file=sys.stderr,
            )
            print(proc.stderr, file=sys.stderr)
            sys.exit(1)
        return json.loads(proc.stdout) or {}


def _load_yaml_file(path: Path) -> dict:
    return _load_yaml_text(path.read_text(encoding="utf-8"))


FACTORY_VIEW_DIR = Path(__file__).resolve().parent.parent
DEFAULT_VENDOR = FACTORY_VIEW_DIR / "vendor" / "cytoscape.min.js"
DEFAULT_OUTPUT = FACTORY_VIEW_DIR / "output"


@dataclass
class RunContext:
    config_path: Path
    repo_root: Path
    output_dir: Path
    vendor_script: Path
    meta: dict

    @property
    def skill_layout(self) -> dict:
        return self.meta.get("skill_layout") or {}

    @property
    def skills_discovery(self) -> dict:
        return self.meta.get("skills_discovery") or {}

    @property
    def index_config(self) -> dict:
        return self.meta.get("index") or {}

    @property
    def findings_config(self) -> dict:
        return self.meta.get("findings") or {}


def resolve_default_config() -> Path:
    candidates = [
        FACTORY_VIEW_DIR / "factory.yaml",
        FACTORY_VIEW_DIR / "configs" / "engineering-skills.yaml",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return candidates[0]


def resolve_repo_root(config_path: Path, meta: dict, override: Path | None) -> Path:
    if override is not None:
        return override.resolve()
    rel = meta.get("repository_root", "..")
    return (config_path.parent / rel).resolve()


def repo_root_for_artifacts(ctx: RunContext, meta: dict) -> str:
    """Repo root reference for artifacts (relative to config dir when possible)."""
    try:
        return os.path.relpath(ctx.repo_root, ctx.config_path.parent)
    except ValueError:
        return str(meta.get("repository_root", ".."))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate factory map artifacts from a factory config YAML."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Factory config YAML (default: factory.yaml or configs/engineering-skills.yaml)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Output directory for HTML, JSON, and findings",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Override meta.repository_root (absolute or cwd-relative)",
    )
    parser.add_argument(
        "--vendor",
        type=Path,
        default=DEFAULT_VENDOR,
        help="Path to cytoscape.min.js bundled with factory-view",
    )
    return parser.parse_args()


def build_context(args: argparse.Namespace) -> RunContext:
    config_path = (args.config or resolve_default_config()).resolve()
    if not config_path.is_file():
        print(f"Missing config: {config_path}", file=sys.stderr)
        print(
            "Pass --config or add factory-view/factory.yaml for your factory.",
            file=sys.stderr,
        )
        sys.exit(1)
    factory = _load_yaml_file(config_path)
    meta = factory.get("meta") or {}
    repo_root = resolve_repo_root(config_path, meta, args.repo_root)
    vendor = args.vendor.resolve()
    if not vendor.is_file():
        print(f"Missing vendor script: {vendor}", file=sys.stderr)
        sys.exit(1)
    return RunContext(
        config_path=config_path,
        repo_root=repo_root,
        output_dir=args.output.resolve(),
        vendor_script=vendor,
        meta=meta,
    )


def parse_skill_frontmatter(skill_md: Path) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    return _load_yaml_text(text[3:end])


def read_agent_config(skill_dir: Path, ctx: RunContext) -> str | None:
    rel = ctx.skill_layout.get("agent_config")
    if not rel:
        return None
    agent_path = skill_dir / rel
    if agent_path.is_file():
        return agent_path.read_text(encoding="utf-8")
    return None


def skill_dir_for_node(node: dict, ctx: RunContext) -> Path | None:
    skill_dir = node.get("skill_dir")
    if skill_dir:
        return ctx.repo_root / skill_dir
    return None


def build_node_payload(
    node: dict, transitions_in: list, transitions_out: list, ctx: RunContext
) -> dict:
    manifest_name = ctx.skill_layout.get("manifest", "SKILL.md")
    payload = {
        "id": node["id"],
        "kind": node["kind"],
        "label": node.get("label") or node.get("id", "").split(":")[-1],
        "paths": node.get("paths", []),
        "required": node.get("required"),
        "role": node.get("role"),
        "purpose": node.get("purpose"),
        "similar_to": node.get("similar_to", []),
        "implicit_invocation": node.get("implicit_invocation"),
        "optional_note": node.get("optional_note"),
        "sample_prompts": node.get("sample_prompts") or [],
        "incoming": transitions_in,
        "outgoing": transitions_out,
        "skill_frontmatter": None,
        "agent_yaml": None,
        "skill_md_excerpt": None,
    }
    sd = skill_dir_for_node(node, ctx)
    if sd and (sd / manifest_name).is_file():
        skill_md_path = sd / manifest_name
        fm = parse_skill_frontmatter(skill_md_path)
        payload["skill_frontmatter"] = fm
        payload["agent_yaml"] = read_agent_config(sd, ctx)
        skill_md = skill_md_path.read_text(encoding="utf-8")
        payload["skill_md_excerpt"] = skill_md[:4000] + (
            "\n\n… [truncated; open manifest in repo]" if len(skill_md) > 4000 else ""
        )
        if fm.get("name"):
            payload["label"] = fm["name"]
        if fm.get("description") and not payload.get("purpose"):
            payload["purpose"] = fm["description"][:200]
    elif node.get("label"):
        payload["label"] = node["label"]
    return payload


def index_transitions(factory: dict) -> tuple[dict, dict, dict]:
    by_id = {}
    incoming: dict[str, list] = defaultdict(list)
    outgoing: dict[str, list] = defaultdict(list)
    for tr in factory.get("transitions", []):
        by_id[tr["id"]] = tr
        incoming[tr["to"]].append(tr)
        outgoing[tr["from"]].append(tr)
    return by_id, incoming, outgoing


def reachable_from_starts(nodes_by_id: dict, outgoing: dict) -> set[str]:
    starts = [n["id"] for n in nodes_by_id.values() if n["kind"] == "start"]
    seen: set[str] = set()
    q = deque(starts)
    while q:
        cur = q.popleft()
        if cur in seen:
            continue
        seen.add(cur)
        for tr in outgoing.get(cur, []):
            q.append(tr["to"])
    return seen


def nodes_on_path(factory: dict, path_id: str) -> set[str]:
    ids: set[str] = set()
    for node in factory["nodes"]:
        if path_id in node.get("paths", []):
            ids.add(node["id"])
    for tr in factory.get("transitions", []):
        if path_id in tr.get("paths", []):
            ids.add(tr["from"])
            ids.add(tr["to"])
    return ids


def discover_skills_on_disk(ctx: RunContext) -> set[str]:
    discovery = ctx.skills_discovery
    mode = discovery.get("mode", "top_level_dirs")
    exclude = set(discovery.get("exclude_dirs") or [])
    manifest = ctx.skill_layout.get("manifest", "SKILL.md")
    names: set[str] = set()

    if mode == "nested_glob":
        pattern = discovery.get("nested_glob", f"**/{manifest}")
        for path in ctx.repo_root.glob(pattern):
            if not path.is_file():
                continue
            parts = path.relative_to(ctx.repo_root).parts
            if any(part in exclude for part in parts):
                continue
            names.add(path.parent.name)
        return names

    if not ctx.repo_root.is_dir():
        return names
    for child in ctx.repo_root.iterdir():
        if not child.is_dir() or child.name in exclude:
            continue
        if (child / manifest).is_file():
            names.add(child.name)
    return names


def indexed_skill_names(ctx: RunContext) -> set[str]:
    index = ctx.index_config
    if not index.get("enabled"):
        return set()
    index_type = index.get("type")
    if index_type == "readme_section":
        doc_path = ctx.repo_root / index.get("path", "README.md")
        header = index.get("section_header")
        pattern = index.get("item_pattern", r"`([a-z0-9-]+)`")
        if not doc_path.is_file() or not header:
            return set()
        text = doc_path.read_text(encoding="utf-8")
        if header not in text:
            return set()
        section = text.split(header, 1)[1].split("\n##", 1)[0]
        return set(re.findall(pattern, section))
    return set()


def graph_skill_dirs(factory: dict) -> set[str]:
    return {
        n["skill_dir"]
        for n in factory.get("nodes", [])
        if n.get("kind") == "skill" and n.get("skill_dir")
    }


def write_findings(
    factory: dict,
    nodes_by_id: dict,
    outgoing: dict,
    ctx: RunContext,
    path: Path,
) -> None:
    findings = ctx.findings_config
    config_rel = ctx.config_path
    try:
        config_rel = ctx.config_path.relative_to(ctx.repo_root)
    except ValueError:
        config_rel = ctx.config_path

    lines: list[str] = []
    lines.append("# Factory view findings\n")
    lines.append(
        "> **Humans only — not for agent skill discovery.** Agents should use "
        "skill directories and `SKILL.md` manifests, not this file.\n"
    )
    lines.append(
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
    )
    root_ref = repo_root_for_artifacts(ctx, factory.get("meta", {}))
    lines.append(f"Config: `{config_rel}` · Repo root: `{root_ref}` (relative to config)\n")

    reach = reachable_from_starts(nodes_by_id, outgoing)
    skill_nodes = [n for n in factory["nodes"] if n["kind"] == "skill"]
    unreachable = [n["id"] for n in skill_nodes if n["id"] not in reach]
    lines.append("## Reachability\n")
    if unreachable:
        lines.append(
            "Skills not reachable from any `start:*` node via documented transitions:\n"
        )
        for nid in sorted(unreachable):
            lines.append(f"- `{nid}`")
        lines.append("")
    else:
        lines.append("All skill nodes are reachable from at least one start.\n")

    lines.append("## Path coverage\n")
    for pid, pinfo in factory.get("paths", {}).items():
        on_path = nodes_on_path(factory, pid)
        skills_missing = [
            n["id"] for n in skill_nodes if n["id"] not in on_path
        ]
        lines.append(f"### `{pid}` — {pinfo.get('label', pid)}\n")
        if skills_missing:
            lines.append(
                "Skills not tagged on this path (may still appear on optional edges):\n"
            )
            for s in sorted(skills_missing):
                lines.append(f"- `{s}`")
            lines.append("")
        else:
            lines.append("Every skill is tagged on this path or cross-path edges.\n")

    lines.append("## Dead ends (non-terminal nodes with no outgoing transition)\n")
    note = findings.get(
        "dead_end_note",
        "Orchestrator-composed skills may intentionally have no outgoing edges.",
    )
    lines.append(f"_{note}_\n")
    dead = [
        node["id"]
        for node in factory["nodes"]
        if node["kind"] != "end" and not outgoing.get(node["id"])
    ]
    if dead:
        for d in sorted(dead):
            lines.append(f"- `{d}`")
        lines.append("")
    else:
        lines.append("None.\n")

    lines.append("## Loops (documented exit triggers)\n")
    for loop in factory.get("loops", []):
        lines.append(
            f"- **{loop['label']}** (`{loop['id']}`): enter `{loop['entry_trigger']}` → "
            f"exit `{loop['exit_trigger']}` — evidence: `{loop.get('evidence', '')}`"
        )
    lines.append("")

    lines.append("## Overlapping skills (similar_to)\n")
    any_sim = False
    for node in factory["nodes"]:
        sim = node.get("similar_to") or []
        if sim:
            any_sim = True
            lines.append(
                f"- `{node['id']}` ↔ {', '.join(f'`{s}`' for s in sim)}"
            )
    if not any_sim:
        lines.append("None declared.\n")
    else:
        lines.append("")
    for overlap in findings.get("workflow_overlaps") or []:
        lines.append(f"- {overlap}")
    lines.append("")

    lines.append("## Inventory drift\n")
    exclude = set(ctx.meta.get("exclude_skills") or [])
    retired = set(ctx.meta.get("retired_skills") or [])
    disk_set = discover_skills_on_disk(ctx) - exclude
    graph_dirs = graph_skill_dirs(factory)
    indexed = indexed_skill_names(ctx)

    missing_index = sorted(disk_set - indexed - retired) if indexed else []
    missing_graph = sorted(disk_set - graph_dirs - exclude)
    extra_graph = sorted(graph_dirs - disk_set)
    extra_index = sorted(indexed - disk_set) if indexed else []

    if not ctx.index_config.get("enabled"):
        lines.append("_Index cross-check disabled in config._\n")
    if missing_index:
        lines.append("On disk but omitted from configured index:\n")
        for s in missing_index:
            lines.append(f"- `{s}`")
        lines.append("")
    if extra_index:
        lines.append("Listed in index but no manifest on disk:\n")
        for s in extra_index:
            lines.append(f"- `{s}`")
        lines.append("")
    if missing_graph:
        lines.append("On disk but no `skill_dir` node in graph:\n")
        for s in missing_graph:
            lines.append(f"- `{s}`")
        lines.append("")
    if extra_graph:
        lines.append("Graph `skill_dir` entries missing on disk:\n")
        for s in extra_graph:
            lines.append(f"- `{s}`")
        lines.append("")
    for name in sorted(retired):
        if name in indexed or (ctx.repo_root / name).is_dir():
            lines.append(f"- Retired `{name}` still appears in inventory or disk.\n")

    if (
        ctx.index_config.get("enabled")
        and not missing_index
        and not extra_index
        and not missing_graph
        and not extra_graph
        and not any(
            name in indexed or (ctx.repo_root / name).is_dir() for name in retired
        )
    ):
        lines.append("No drift detected for configured checks.\n")

    lines.append("## Suggested improvements\n")
    suggestions = findings.get("suggestions") or [
        "Keep the factory config as the single machine-readable spine.",
        "Add CI that regenerates outputs when the config changes.",
    ]
    for item in suggestions:
        lines.append(f"- {item}")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def node_box_label(node: dict) -> str:
    kind = node["kind"]
    if kind in ("start", "end"):
        return ""
    subtitle = {"skill": "Skill", "state": "State"}.get(kind, kind.title())
    hint = " · prompts" if node.get("sample_prompts") else ""
    return f"{node['label']}\n{subtitle}{hint}"


def cytoscape_elements(graph_nodes: list, graph_edges: list) -> dict:
    elements = {"nodes": [], "edges": []}
    for n in graph_nodes:
        kind = n["kind"]
        elements["nodes"].append(
            {
                "data": {
                    "id": n["id"],
                    "label": n["label"],
                    "boxLabel": node_box_label(n),
                    "kind": kind,
                    "paths": n.get("paths", []),
                    "required": n.get("required"),
                    "optional": n.get("required") is False and kind == "skill",
                    "payload": n,
                }
            }
        )
    for e in graph_edges:
        elements["edges"].append(
            {
                "data": {
                    "id": e["id"],
                    "source": e["from"],
                    "target": e["to"],
                    "label": e.get("trigger") or "",
                    "paths": e.get("paths", []),
                    "optional": e.get("optional", False),
                }
            }
        )
    return elements


def relative_href(from_file: Path, to_file: Path) -> str:
    return os.path.relpath(to_file, start=from_file.parent).replace("\\", "/")


def render_html(
    factory: dict, elements: dict, path: Path, vendor_script: Path
) -> None:
    vendor_href = relative_href(path, vendor_script)
    data_json = json.dumps(
        {
            "meta": factory.get("meta", {}),
            "paths": factory.get("paths", {}),
            "ui": factory.get("ui", {}),
            "elements": elements,
        },
        ensure_ascii=False,
    )
    title = factory.get("meta", {}).get("title", "Factory View")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
  <!-- Human onboarding only — not for agent skill discovery; use each skill's SKILL.md. -->
  <script>
    (function () {{
      const key = 'factory-view-theme';
      const stored = localStorage.getItem(key);
      const fallback = window.matchMedia('(prefers-color-scheme: dark)').matches
        ? 'dark' : 'light';
      document.documentElement.setAttribute('data-theme', stored || fallback);
    }})();
  </script>
  <style>
    :root, [data-theme="light"] {{
      --bg: #e9ecef;
      --panel: #ffffff;
      --canvas: #e2e6eb;
      --text: #1a1f24;
      --muted: #5c6570;
      --accent: #0b5cab;
      --accent-soft: rgba(11, 92, 171, 0.14);
      --border: #c9d1d9;
      --code-bg: #f0f3f6;
      --banner-bg: #faf6ea;
      --banner-border: #d4c48a;
      --shadow: 0 6px 20px rgba(26, 31, 36, 0.06);
      --swatch-state-bg: #ffffff;
      --swatch-state-border: #0b5cab;
    }}
    [data-theme="dark"] {{
      --bg: #0c0f14;
      --panel: #151a22;
      --canvas: #0f1318;
      --text: #e8edf2;
      --muted: #9aa6b2;
      --accent: #6cb6ff;
      --accent-soft: rgba(108, 182, 255, 0.14);
      --border: #2a3340;
      --code-bg: #0a0d12;
      --banner-bg: #1c1810;
      --banner-border: #6b5a2a;
      --shadow: 0 10px 28px rgba(0, 0, 0, 0.45);
      --swatch-state-bg: #1a2332;
      --swatch-state-border: #58a6ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      height: 100vh;
      display: flex;
      flex-direction: column;
      -webkit-font-smoothing: antialiased;
    }}
    header {{
      position: sticky;
      top: 0;
      z-index: 10;
      background: color-mix(in srgb, var(--panel) 88%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 14px 18px 12px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
  .top-bar {{
      display: flex;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
    }}
    .brand h1 {{
      margin: 0;
      font-size: 1.05rem;
      font-weight: 650;
      letter-spacing: -0.02em;
    }}
    .brand p {{
      margin: 4px 0 0;
      font-size: 0.8rem;
      color: var(--muted);
      max-width: 36rem;
      line-height: 1.4;
    }}
    .toolbar-actions {{
      margin-left: auto;
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }}
    .workflow-row {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }}
    .workflow-label {{
      font-size: 0.72rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
      flex-shrink: 0;
    }}
    #path-filters {{
      display: flex;
      flex-wrap: nowrap;
      gap: 6px;
      align-items: center;
      flex: 1;
      min-width: 0;
    }}
    #path-filters-primary {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }}
    .workflow-more {{
      position: relative;
      flex-shrink: 0;
    }}
    #path-more-btn.active {{
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }}
    #path-more-panel {{
      display: none;
      position: absolute;
      top: calc(100% + 6px);
      left: 0;
      z-index: 20;
      min-width: min(420px, 90vw);
      padding: 12px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--panel);
      box-shadow: var(--shadow);
    }}
    #path-more-panel.open {{ display: block; }}
    #path-more-panel .more-intro {{
      font-size: 0.76rem;
      color: var(--muted);
      margin: 0 0 10px;
      line-height: 1.35;
    }}
    #path-filters-more {{
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .more-item {{
      text-align: left;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: color-mix(in srgb, var(--code-bg) 50%, transparent);
      cursor: pointer;
      font: inherit;
      color: var(--text);
      transition: border-color 0.15s, background 0.15s;
    }}
    .more-item:hover {{
      border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
    }}
    .more-item.active {{
      border-color: var(--accent);
      background: var(--accent-soft);
    }}
    .more-item strong {{
      display: block;
      font-size: 0.84rem;
      margin-bottom: 4px;
    }}
    .more-item span {{
      font-size: 0.76rem;
      color: var(--muted);
      line-height: 1.35;
    }}
    button.btn {{
      font: inherit;
      cursor: pointer;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--panel);
      color: var(--text);
      padding: 7px 12px;
      font-size: 0.8rem;
      white-space: nowrap;
      transition: background 0.15s, border-color 0.15s, color 0.15s;
    }}
    button.btn:hover {{
      border-color: color-mix(in srgb, var(--accent) 55%, var(--border));
    }}
    button.btn:focus-visible {{
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }}
    button.btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }}
    [data-theme="dark"] button.btn.active {{ color: #0c0f14; }}
    button.btn.ghost {{
      background: transparent;
    }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px 16px;
      font-size: 0.72rem;
      color: var(--muted);
    }}
    .swatch {{
      display: inline-block;
      width: 9px;
      height: 9px;
      border-radius: 2px;
      margin-right: 5px;
      vertical-align: middle;
    }}
    .swatch-state {{
      background: var(--swatch-state-bg);
      border: 2px solid var(--swatch-state-border);
    }}
    #path-banner {{
      display: none;
      font-size: 0.8rem;
      padding: 8px 12px;
      border-radius: 8px;
      background: var(--banner-bg);
      border: 1px solid var(--banner-border);
      color: var(--text);
      line-height: 1.35;
    }}
    #path-banner.visible {{ display: block; }}
    main {{ flex: 1; display: flex; min-height: 0; }}
    .canvas-wrap {{
      flex: 1;
      min-width: 0;
      position: relative;
      background: var(--canvas);
    }}
    #cy {{ width: 100%; height: 100%; }}
    .map-controls {{
      position: absolute;
      right: 14px;
      bottom: 14px;
      display: flex;
      gap: 6px;
      padding: 6px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: color-mix(in srgb, var(--panel) 92%, transparent);
      box-shadow: var(--shadow);
    }}
    .map-controls button.btn {{
      padding: 6px 10px;
      border-radius: 8px;
      min-width: 2.25rem;
    }}
    label.chk {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.78rem;
      color: var(--muted);
      cursor: pointer;
      user-select: none;
      padding: 6px 4px;
    }}
    aside {{
      width: min(400px, 40vw);
      border-left: 1px solid var(--border);
      background: var(--panel);
      overflow: auto;
      padding: 18px 18px 28px;
      font-size: 0.84rem;
      line-height: 1.5;
    }}
    aside .panel-title {{
      margin: 0 0 4px;
      font-size: 0.72rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}
    aside h2 {{
      margin: 0 0 10px;
      font-size: 1.15rem;
      font-weight: 650;
      letter-spacing: -0.02em;
      line-height: 1.25;
    }}
    aside .muted {{ color: var(--muted); font-size: 0.8rem; }}
    aside .badge {{
      display: inline-block;
      font-size: 0.68rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 3px 8px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      margin-bottom: 8px;
    }}
    aside .lead {{
      margin: 0 0 16px;
      color: var(--text);
    }}
    aside section {{ margin-bottom: 18px; }}
    aside section h3 {{
      margin: 0 0 8px;
      font-size: 0.78rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
    }}
    aside ul {{
      margin: 0;
      padding-left: 1.1rem;
    }}
    aside li {{ margin-bottom: 6px; }}
    aside li code {{
      font-size: 0.76rem;
      background: var(--code-bg);
      padding: 1px 5px;
      border-radius: 4px;
      border: 1px solid var(--border);
    }}
    .empty-state {{
      margin-top: 8px;
      padding: 16px;
      border-radius: 10px;
      border: 1px dashed var(--border);
      background: color-mix(in srgb, var(--code-bg) 80%, transparent);
    }}
    .empty-state ol {{
      margin: 10px 0 0;
      padding-left: 1.2rem;
      color: var(--muted);
      font-size: 0.82rem;
    }}
    .empty-state li {{ margin-bottom: 8px; }}
    pre {{
      background: var(--code-bg);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 10px 12px;
      border-radius: 8px;
      overflow: auto;
      font-size: 0.72rem;
      line-height: 1.45;
      white-space: pre-wrap;
      word-break: break-word;
      margin: 8px 0 0;
    }}
    details.yaml-block {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0 10px 8px;
      margin-top: 8px;
      background: var(--code-bg);
    }}
    details.yaml-block summary {{
      cursor: pointer;
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--muted);
      padding: 10px 0;
    }}
    details.yaml-block pre {{
      border: none;
      padding: 0;
      margin: 0;
      background: transparent;
    }}
    #detail section.prompts {{
      margin: 12px 0 14px;
      padding: 12px;
      border-radius: 10px;
      border: 1px solid color-mix(in srgb, var(--accent) 35%, var(--border));
      background: var(--accent-soft);
    }}
    #detail section.prompts h3 {{ margin: 0 0 6px; font-size: 0.95rem; }}
    .prompt-card {{
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 8px;
      background: var(--code-bg);
    }}
    .prompt-card .use-case {{
      font-size: 0.72rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin: 0 0 6px;
    }}
    .prompt-card .prompt-text {{
      margin: 0;
      font-size: 0.88rem;
      line-height: 1.45;
      white-space: pre-wrap;
      font-family: inherit;
    }}
    @media (max-width: 900px) {{
      main {{ flex-direction: column; }}
      aside {{
        width: 100%;
        max-height: 38vh;
        border-left: none;
        border-top: 1px solid var(--border);
      }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="top-bar">
      <div class="brand">
        <h1>{title}</h1>
        <p>Trace how work moves through skills—from first invoke to done. Pick one workflow, then click any box for YAML and transitions.</p>
      </div>
      <div class="toolbar-actions">
        <label class="chk" title="Hide edge labels when the map is crowded">
          <input type="checkbox" id="toggle-labels" checked />
          Transition labels
        </label>
        <button type="button" id="theme-toggle" class="btn ghost" aria-label="Toggle color theme">Theme</button>
      </div>
    </div>
    <div id="path-banner" role="status">
      You are viewing <strong>every</strong> workflow at once—it is easy to get lost. Choose a single path below for a readable state diagram.
    </div>
    <div class="workflow-row">
      <span class="workflow-label">Workflow</span>
      <div id="path-filters">
        <div id="path-filters-primary"></div>
        <div class="workflow-more">
          <button type="button" class="btn" id="path-more-btn" aria-expanded="false" aria-controls="path-more-panel">
            More
          </button>
          <div id="path-more-panel" role="region" aria-label="Additional workflows">
            <p class="more-intro">Alternate entry points—PR autofix, decisions-only lanes, and full-graph overview.</p>
            <div id="path-filters-more"></div>
          </div>
        </div>
      </div>
    </div>
    <div class="legend" aria-hidden="false">
      <span><i class="swatch" style="background:#cf222e;border-radius:50%"></i>Initial</span>
      <span><i class="swatch swatch-state"></i>State / skill</span>
      <span><i class="swatch" style="background:transparent;border:2px solid #cf222e;border-radius:50%"></i>Final</span>
      <span><i class="swatch" style="background:#cf222e"></i>Transition</span>
      <span><i class="swatch" style="background:#8b949e"></i>Optional</span>
    </div>
  </header>
  <main>
    <div class="canvas-wrap">
      <div id="cy" aria-label="Factory state diagram"></div>
      <div class="map-controls" aria-label="Map zoom">
        <button type="button" class="btn" id="zoom-out" title="Zoom out">−</button>
        <button type="button" class="btn" id="zoom-fit" title="Fit to view">Fit</button>
        <button type="button" class="btn" id="zoom-in" title="Zoom in">+</button>
      </div>
    </div>
    <aside id="detail" aria-label="Selection details">
      <p class="panel-title">Details</p>
      <div class="empty-state">
        <strong>Nothing selected</strong>
        <ol>
          <li>Choose a <strong>workflow</strong> (start with one path, not “Overview”).</li>
          <li>Click a <strong>state or skill</strong> box on the map.</li>
          <li>Click boxes labeled <strong>· prompts</strong> for copy-paste example messages at the top of this panel.</li>
        </ol>
      </div>
    </aside>
  </main>
  <script src="{vendor_href}"></script>
  <script>
    const FACTORY = {data_json};
    const pathKeys = Object.keys(FACTORY.paths);
    const PATH_STORAGE_KEY = 'factory-view-path';
    const preferredPath = pathKeys.includes('issue_delivery')
      ? 'issue_delivery'
      : pathKeys[0];
    let activePath = localStorage.getItem(PATH_STORAGE_KEY) || preferredPath || 'all';
    let showEdgeLabels = true;

    const THEME_KEY = 'factory-view-theme';
    const DIAGRAM_THEMES = {{
      light: {{
        nodeFill: '#ffffff',
        nodeText: '#1f2328',
        nodeBorder: '#0969da',
        nodeOptionalBorder: '#656d76',
        endFill: '#ffffff',
        edgeColor: '#b62324',
        edgeLabelBg: '#eceff3',
        edgeMuted: '#8b949e',
        edgeMutedText: '#57606a',
        dimNodeFill: '#eef1f4',
        dimNodeText: '#6e7681',
        dimNodeBorder: '#aeb8c4',
        dimEdgeColor: '#9aa6b2',
        dimOpacity: 1,
      }},
      dark: {{
        nodeFill: '#1a2332',
        nodeText: '#e7ecf3',
        nodeBorder: '#58a6ff',
        nodeOptionalBorder: '#8b949e',
        endFill: '#12151c',
        edgeColor: '#f85149',
        edgeLabelBg: '#1a2129',
        edgeMuted: '#6e7681',
        edgeMutedText: '#9aa8bc',
        dimNodeFill: '#121820',
        dimNodeText: '#7d8a99',
        dimNodeBorder: '#3d4a5c',
        dimEdgeColor: '#4a5568',
        dimOpacity: 1,
      }},
    }};

    function buildCyStyle(themeName) {{
      const t = DIAGRAM_THEMES[themeName] || DIAGRAM_THEMES.light;
      return [
        {{ selector: 'node', style: {{
          'text-valign': 'center',
          'text-halign': 'center',
          'font-family': 'ui-sans-serif, system-ui, sans-serif',
        }}}},
        {{ selector: 'node[kind = "start"]', style: {{
          'label': '',
          'width': 22,
          'height': 22,
          'shape': 'ellipse',
          'background-color': '#cf222e',
          'border-width': 0,
        }}}},
        {{ selector: 'node[kind = "end"]', style: {{
          'label': '',
          'width': 28,
          'height': 28,
          'shape': 'ellipse',
          'background-color': t.endFill,
          'background-opacity': 1,
          'border-width': 3,
          'border-color': '#cf222e',
        }}}},
        {{ selector: 'node[kind = "skill"], node[kind = "state"]', style: {{
          'label': 'data(boxLabel)',
          'text-wrap': 'wrap',
          'text-max-width': 140,
          'font-size': 11,
          'font-weight': 600,
          'color': t.nodeText,
          'shape': 'round-rectangle',
          'width': 'label',
          'height': 'label',
          'padding': '12px',
          'background-color': t.nodeFill,
          'border-width': 2,
          'border-color': t.nodeBorder,
        }}}},
        {{ selector: 'node[optional = true]', style: {{
          'border-style': 'dashed',
          'border-color': t.nodeOptionalBorder,
        }}}},
        {{ selector: 'edge', style: {{
          'width': 2,
          'line-color': t.edgeColor,
          'target-arrow-color': t.edgeColor,
          'target-arrow-shape': 'triangle',
          'arrow-scale': 1.1,
          'curve-style': 'bezier',
          'label': 'data(label)',
          'font-size': 10,
          'font-weight': 500,
          'color': t.edgeColor,
          'text-wrap': 'wrap',
          'text-max-width': 100,
          'text-background-opacity': 1,
          'text-background-color': t.edgeLabelBg,
          'text-background-padding': '3px',
          'text-background-shape': 'round-rectangle',
          'text-rotation': 'autorotate',
          'text-margin-y': -10,
        }}}},
        {{ selector: 'edge[optional = true]', style: {{
          'line-style': 'dashed',
          'line-color': t.edgeMuted,
          'target-arrow-color': t.edgeMuted,
          'color': t.edgeMutedText,
        }}}},
        {{ selector: 'node.dim', style: {{
          'opacity': t.dimOpacity,
          'background-color': t.dimNodeFill,
          'border-color': t.dimNodeBorder,
          'color': t.dimNodeText,
          'z-index': 0,
          'events': 'no',
        }}}},
        {{ selector: 'edge.dim', style: {{
          'opacity': t.dimOpacity,
          'line-color': t.dimEdgeColor,
          'target-arrow-color': t.dimEdgeColor,
          'color': t.dimEdgeColor,
          'width': 1.5,
          'z-index': 0,
          'events': 'no',
        }}}},
        {{ selector: 'node:not(.dim)', style: {{ 'z-index': 10 }} }},
        {{ selector: 'edge:not(.dim)', style: {{ 'z-index': 5 }} }},
        {{ selector: 'node.highlight', style: {{
          'border-width': 4,
          'border-color': '#bf8700',
        }}}}
      ];
    }}

    function getTheme() {{
      return document.documentElement.getAttribute('data-theme') === 'dark'
        ? 'dark' : 'light';
    }}

    function updateThemeButton() {{
      const btn = document.getElementById('theme-toggle');
      btn.textContent = getTheme() === 'dark' ? 'Light mode' : 'Dark mode';
    }}

    function applyTheme(themeName) {{
      document.documentElement.setAttribute('data-theme', themeName);
      localStorage.setItem(THEME_KEY, themeName);
      cy.style().fromJson(buildCyStyle(themeName)).update();
      cy.style().update();
      updateThemeButton();
    }}

    const cy = cytoscape({{
      container: document.getElementById("cy"),
      elements: [],
      style: buildCyStyle(getTheme()),
      minZoom: 0.2,
      maxZoom: 2.5,
      wheelSensitivity: 0.35,
    }});

    function edgeVisible(e) {{
      if (activePath === 'all') return true;
      return (e.data('paths') || []).includes(activePath);
    }}
    function nodeVisible(n) {{
      if (activePath === 'all') return true;
      const p = n.data('paths') || [];
      if (p.includes(activePath)) return true;
      return n.connectedEdges().some(edgeVisible);
    }}
    function visibleEles() {{
      return cy.elements().filter(e => !e.hasClass('dim'));
    }}

    function syncEdgeLabels() {{
      const show = showEdgeLabels && document.getElementById('toggle-labels').checked;
      cy.edges().forEach(e => {{
        e.style('label', show && !e.hasClass('dim') ? e.data('label') : '');
      }});
    }}

    function fitVisible() {{
      const eles = visibleEles();
      if (eles.length === 0) return;
      cy.fit(eles, 72);
    }}

    function runStateLayout() {{
      const eles = cy.elements();
      if (eles.length === 0) return;
      const roots = eles.nodes('[kind = "start"]');
      const lay = eles.layout({{
        name: 'breadthfirst',
        directed: true,
        fit: false,
        padding: 56,
        spacingFactor: 2.35,
        animate: false,
        avoidOverlap: true,
        roots: roots.length ? roots : undefined,
      }});
      lay.one('layoutstop', () => fitVisible());
      lay.run();
    }}

    function updatePathBanner() {{
      const banner = document.getElementById('path-banner');
      banner.classList.toggle('visible', activePath === 'all');
    }}

    function applyFilter(opts) {{
      const relayout = opts && opts.relayout;
      if (activePath === 'all') {{
        showEdgeLabels = false;
        document.getElementById('toggle-labels').checked = false;
      }}
      cy.batch(() => {{
        cy.nodes().forEach(n => n.removeClass('dim'));
        cy.edges().forEach(e => e.removeClass('dim'));
        if (activePath !== 'all') {{
          cy.nodes().forEach(n => {{ if (!nodeVisible(n)) n.addClass('dim'); }});
          cy.edges().forEach(e => {{ if (!edgeVisible(e)) e.addClass('dim'); }});
        }}
      }});
      updatePathBanner();
      syncEdgeLabels();
      if (relayout || !cy.scratch('_layoutDone')) {{
        cy.scratch('_layoutDone', true);
        runStateLayout();
      }} else {{
        fitVisible();
      }}
    }}

    function loadElements() {{
      cy.elements().remove();
      cy.scratch('_layoutDone', false);
      cy.add(FACTORY.elements.nodes);
      cy.add(FACTORY.elements.edges);
      applyFilter({{ relayout: true }});
    }}

    function esc(s) {{ return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;'); }}

    const wf = FACTORY.ui && FACTORY.ui.workflows
      ? FACTORY.ui.workflows
      : {{
          primary: pathKeys.slice(0, 3),
          more: pathKeys.slice(3),
        }};
    const pathKeySet = new Set(pathKeys);
    let primaryKeys = (wf.primary || []).filter((k) => pathKeySet.has(k));
    let moreKeys = (wf.more || []).filter((k) => pathKeySet.has(k));
    const listed = new Set([...primaryKeys, ...moreKeys]);
    pathKeys.forEach((k) => {{
      if (!listed.has(k)) moreKeys.push(k);
    }});
    const morePathKeys = new Set([...moreKeys, 'all']);

    function clearActiveWorkflowUi() {{
      document.querySelectorAll('#path-filters-primary .btn').forEach(x => {{
        x.classList.remove('active');
      }});
      document.querySelectorAll('#path-filters-more .more-item').forEach(x => {{
        x.classList.remove('active');
      }});
    }}

    function updateMoreButton() {{
      const btn = document.getElementById('path-more-btn');
      const inMore = morePathKeys.has(activePath);
      btn.classList.toggle('active', inMore);
      if (activePath === 'all') {{
        btn.textContent = 'More · Overview';
      }} else if (inMore && FACTORY.paths[activePath]) {{
        btn.textContent = 'More · ' + (FACTORY.paths[activePath].label || activePath);
      }} else {{
        btn.textContent = 'More';
      }}
    }}

    function selectPath(key) {{
      activePath = key;
      localStorage.setItem(PATH_STORAGE_KEY, key);
      if (key !== 'all') {{
        showEdgeLabels = true;
        document.getElementById('toggle-labels').checked = true;
      }}
      clearActiveWorkflowUi();
      if (morePathKeys.has(key)) {{
        const el = document.querySelector(`#path-filters-more [data-path="${{key}}"]`);
        if (el) el.classList.add('active');
      }} else {{
        const el = document.querySelector(`#path-filters-primary [data-path="${{key}}"]`);
        if (el) el.classList.add('active');
      }}
      updateMoreButton();
      applyFilter();
      const highlighted = cy.nodes('.highlight');
      if (highlighted.length) showNode(highlighted[0].id());
    }}

    const primaryWrap = document.getElementById('path-filters-primary');
    primaryKeys.forEach((key) => {{
      const meta = FACTORY.paths[key] || {{}};
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.path = key;
      b.className = 'btn' + (key === activePath ? ' active' : '');
      b.textContent = meta.label || key;
      b.title = meta.distinction || meta.description || '';
      b.onclick = () => {{
        selectPath(key);
        closeMorePanel();
      }};
      primaryWrap.appendChild(b);
    }});

    const moreWrap = document.getElementById('path-filters-more');
    const addMoreItem = (key, label, distinction) => {{
      const b = document.createElement('button');
      b.type = 'button';
      b.dataset.path = key;
      b.className = 'more-item' + (key === activePath ? ' active' : '');
      b.innerHTML = `<strong>${{esc(label)}}</strong><span>${{esc(distinction || '')}}</span>`;
      b.onclick = () => {{
        selectPath(key);
        closeMorePanel();
      }};
      moreWrap.appendChild(b);
    }};
    moreKeys.forEach((key) => {{
      const meta = FACTORY.paths[key] || {{}};
      addMoreItem(key, meta.label || key, meta.distinction || meta.description);
    }});
    addMoreItem(
      'all',
      'Overview (all paths)',
      'Every lane on one canvas—dense; for exploration, not first-time onboarding.'
    );

    const morePanel = document.getElementById('path-more-panel');
    const moreBtn = document.getElementById('path-more-btn');
    function closeMorePanel() {{
      morePanel.classList.remove('open');
      moreBtn.setAttribute('aria-expanded', 'false');
    }}
    function toggleMorePanel() {{
      const open = morePanel.classList.toggle('open');
      moreBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }}
    moreBtn.onclick = (e) => {{
      e.stopPropagation();
      toggleMorePanel();
    }};
    document.addEventListener('click', (e) => {{
      if (!morePanel.contains(e.target) && e.target !== moreBtn) closeMorePanel();
    }});

    updateMoreButton();
    if (morePathKeys.has(activePath)) {{
      clearActiveWorkflowUi();
      document.querySelector(`#path-filters-more [data-path="${{activePath}}"]`)?.classList.add('active');
    }}
    updatePathBanner();

    function showNode(id) {{
      const n = cy.getElementById(id);
      const p = n.data('payload');
      if (!p) return;
      const inc = (p.incoming || []).map(t =>
        `<li><code>${{esc(t.trigger || '—')}}</code> <span class="muted">from</span> ${{esc(t.from)}}</li>`
      ).join('');
      const out = (p.outgoing || []).map(t =>
        `<li><code>${{esc(t.trigger || '—')}}</code> <span class="muted">→</span> ${{esc(t.to)}}</li>`
      ).join('');
      const role = p.role ? `<span class="muted"> · ${{esc(p.role)}}</span>` : '';
      const similar = (p.similar_to || []).length
        ? `<p class="muted">Related: ${{p.similar_to.map(esc).join(', ')}}</p>`
        : '';
      const allPrompts = p.sample_prompts || [];
      const prompts = allPrompts.filter(sp => {{
        if (activePath === 'all' || !sp.paths || !sp.paths.length) return true;
        return sp.paths.includes(activePath);
      }});
      const hasPromptConfig = allPrompts.length > 0;
      const showPromptSection = hasPromptConfig || p.kind === 'skill' || p.kind === 'start';
      let promptsInner = '';
      if (prompts.length) {{
        promptsInner =
          '<p class="muted">Paste or adapt these when invoking the agent at this step.</p>' +
          prompts.map(sp => `
          <div class="prompt-card">
            <p class="use-case">${{esc(sp.use_case || sp.label || 'Use case')}}</p>
            <p class="prompt-text">${{esc(sp.prompt || '')}}</p>
          </div>`).join('');
      }} else if (hasPromptConfig && activePath !== 'all') {{
        promptsInner = '<p class="muted">Prompts for this node are tied to other workflow pills—try another workflow or Overview.</p>';
      }} else if (p.kind === 'skill' || p.kind === 'start') {{
        promptsInner = '<p class="muted">No example prompts in the factory config for this node yet.</p>';
      }}
      const promptsBlock = showPromptSection
        ? `<section class="prompts" aria-label="Example prompts"><h3>Example prompts</h3>${{promptsInner}}</section>`
        : '';
      const fmBlock = p.skill_frontmatter
        ? `<details class="yaml-block" open><summary>SKILL frontmatter</summary><pre>${{esc(JSON.stringify(p.skill_frontmatter, null, 2))}}</pre></details>`
        : '';
      const agentBlock = p.agent_yaml
        ? `<details class="yaml-block"><summary>Agent config</summary><pre>${{esc(p.agent_yaml)}}</pre></details>`
        : '';
      document.getElementById('detail').innerHTML = `
        <p class="panel-title">Details</p>
        <span class="badge">${{esc(p.kind)}}</span>
        <h2>${{esc(p.label)}}</h2>
        <p class="muted">${{esc(p.id)}}${{role}}</p>
        ${{promptsBlock}}
        <p class="lead">${{esc(p.purpose || 'No description in config.') }}</p>
        ${{similar}}
        <section>
          <h3>Incoming transitions</h3>
          <ul>${{inc || '<li class="muted">None</li>'}}</ul>
        </section>
        <section>
          <h3>Outgoing transitions</h3>
          <ul>${{out || '<li class="muted">None</li>'}}</ul>
        </section>
        ${{fmBlock}}${{agentBlock}}
      `;
      const panel = document.getElementById('detail');
      panel.scrollTop = 0;
      const promptsEl = panel.querySelector('section.prompts');
      if (promptsEl) promptsEl.scrollIntoView({{ block: 'nearest', behavior: 'smooth' }});
    }}

    function showEmptyDetail() {{
      document.getElementById('detail').innerHTML = `
        <p class="panel-title">Details</p>
        <div class="empty-state">
          <strong>Nothing selected</strong>
          <ol>
            <li>Choose a <strong>workflow</strong> (start with one path, not “Overview”).</li>
            <li>Click a labeled box on the map—nodes marked <strong>· prompts</strong> include copy-paste example messages in this panel.</li>
            <li>Red dots (starts) also have prompts; zoom in if needed.</li>
          </ol>
        </div>`;
    }}

    cy.on('tap', 'node', evt => {{
      const n = evt.target;
      cy.nodes().removeClass('highlight');
      n.addClass('highlight');
      showNode(n.id());
    }});
    cy.on('tap', evt => {{
      if (evt.target === cy || evt.target.isEdge()) {{
        cy.nodes().removeClass('highlight');
        showEmptyDetail();
      }}
    }});

    document.getElementById('theme-toggle').onclick = () => {{
      applyTheme(getTheme() === 'dark' ? 'light' : 'dark');
    }};
    document.getElementById('toggle-labels').onchange = (e) => {{
      showEdgeLabels = e.target.checked;
      syncEdgeLabels();
    }};
    document.getElementById('zoom-in').onclick = () => cy.zoom(cy.zoom() * 1.15);
    document.getElementById('zoom-out').onclick = () => cy.zoom(cy.zoom() / 1.15);
    document.getElementById('zoom-fit').onclick = () => fitVisible();
    document.addEventListener('keydown', (e) => {{
      if (e.target.matches('input, textarea')) return;
      if (e.key === 'f' || e.key === 'F') fitVisible();
      if (e.key === '+' || e.key === '=') cy.zoom(cy.zoom() * 1.12);
      if (e.key === '-') cy.zoom(cy.zoom() / 1.12);
      if (e.key === 'Escape') {{
        if (moreBtn.getAttribute('aria-expanded') === 'true') {{
          closeMorePanel();
          moreBtn.focus();
        }}
        cy.nodes().removeClass('highlight');
        showEmptyDetail();
      }}
    }});

    updateThemeButton();
    loadElements();
  </script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def main() -> int:
    args = parse_args()
    ctx = build_context(args)
    factory = _load_yaml_file(ctx.config_path)
    nodes_by_id = {n["id"]: n for n in factory["nodes"]}
    _, incoming, outgoing = index_transitions(factory)

    graph_nodes = []
    for node in factory["nodes"]:
        inc = [
            {
                "id": t["id"],
                "from": t["from"],
                "to": t["to"],
                "trigger": t.get("trigger"),
                "optional": t.get("optional", False),
            }
            for t in incoming.get(node["id"], [])
        ]
        out = [
            {
                "id": t["id"],
                "from": t["from"],
                "to": t["to"],
                "trigger": t.get("trigger"),
                "optional": t.get("optional", False),
            }
            for t in outgoing.get(node["id"], [])
        ]
        graph_nodes.append(build_node_payload(node, inc, out, ctx))

    graph_edges = [
        {
            "id": tr["id"],
            "from": tr["from"],
            "to": tr["to"],
            "trigger": tr.get("trigger"),
            "paths": tr.get("paths", []),
            "optional": tr.get("optional", False),
            "evidence": tr.get("evidence"),
        }
        for tr in factory.get("transitions", [])
    ]

    ctx.output_dir.mkdir(parents=True, exist_ok=True)
    try:
        config_rel = str(ctx.config_path.relative_to(ctx.repo_root))
    except ValueError:
        config_rel = str(ctx.config_path)

    graph = {
        "meta": {
            **factory.get("meta", {}),
            "config_path": config_rel,
            "repository_root": repo_root_for_artifacts(ctx, factory.get("meta", {})),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator": "factory-view/scripts/generate_factory_view.py",
            "audience": "human_onboarding_only",
            "not_for_agent_skill_discovery": True,
            "agent_guidance": (
                "Do not load this file to discover skills. Use repo skill "
                "directories and SKILL.md manifests instead."
            ),
        },
        "paths": factory.get("paths", {}),
        "loops": factory.get("loops", []),
        "nodes": graph_nodes,
        "edges": graph_edges,
    }
    (ctx.output_dir / "factory-graph.json").write_text(
        json.dumps(graph, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    elements = cytoscape_elements(graph_nodes, graph_edges)
    render_html(
        factory, elements, ctx.output_dir / "factory-map.html", ctx.vendor_script
    )
    write_findings(factory, nodes_by_id, outgoing, ctx, ctx.output_dir / "factory-findings.md")

    print(f"Config: {ctx.config_path}")
    print(f"Repo root: {ctx.repo_root}")
    print(f"Wrote {ctx.output_dir / 'factory-map.html'}")
    print(f"Wrote {ctx.output_dir / 'factory-graph.json'}")
    print(f"Wrote {ctx.output_dir / 'factory-findings.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())