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
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
    )
    lines.append(f"Config: `{config_rel}` · Repo root: `{ctx.repo_root}`\n")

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
    return f"{node['label']}\n{subtitle}"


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
      --bg: #f6f8fa;
      --panel: #ffffff;
      --canvas: #f6f8fa;
      --text: #1f2328;
      --muted: #656d76;
      --accent: #0969da;
      --border: #d0d7de;
      --code-bg: #f6f8fa;
      --swatch-state-bg: #ffffff;
      --swatch-state-border: #0969da;
    }}
    [data-theme="dark"] {{
      --bg: #0f1419;
      --panel: #1a2332;
      --canvas: #12151c;
      --text: #e7ecf3;
      --muted: #9aa8bc;
      --accent: #6cb6ff;
      --border: #2d3a4f;
      --code-bg: #0c1018;
      --swatch-state-bg: #1a2332;
      --swatch-state-border: #58a6ff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      height: 100vh;
      display: flex;
      flex-direction: column;
    }}
    header {{
      padding: 12px 16px;
      border-bottom: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
    }}
    h1 {{ font-size: 1rem; font-weight: 600; margin: 0; }}
    #path-filters {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    button.filter {{
      background: var(--panel);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 6px 10px;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.8rem;
    }}
    button.filter.active {{ border-color: var(--accent); color: var(--accent); }}
    main {{ flex: 1; display: flex; min-height: 0; }}
    #cy {{ flex: 1; min-width: 0; background: var(--canvas); }}
    aside {{
      width: min(420px, 42vw);
      border-left: 1px solid var(--border);
      background: var(--panel);
      overflow: auto;
      padding: 14px 16px;
      font-size: 0.82rem;
      line-height: 1.45;
    }}
    aside h2 {{ margin: 0 0 8px; font-size: 0.95rem; }}
    aside .muted {{ color: var(--muted); }}
    pre {{
      background: var(--code-bg);
      border: 1px solid var(--border);
      color: var(--text);
      padding: 10px;
      border-radius: 6px;
      overflow: auto;
      font-size: 0.72rem;
      white-space: pre-wrap;
      word-break: break-word;
    }}
    .legend {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 0.75rem;
      color: var(--muted);
    }}
    .swatch {{
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 2px;
      margin-right: 4px;
      vertical-align: middle;
    }}
    .swatch-state {{
      background: var(--swatch-state-bg);
      border: 2px solid var(--swatch-state-border);
    }}
    .empty {{ color: var(--muted); font-style: italic; }}
    #theme-toggle {{ margin-left: auto; }}
    .header-row {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; width: 100%; }}
  </style>
</head>
<body>
  <header>
    <div class="header-row">
      <h1>{title}</h1>
      <button type="button" id="theme-toggle" class="filter" aria-label="Toggle color theme">Theme</button>
    </div>
    <div id="path-filters"></div>
    <div class="legend">
      <span><i class="swatch" style="background:#cf222e;border-radius:50%"></i>Initial</span>
      <span><i class="swatch swatch-state"></i>State / skill</span>
      <span><i class="swatch" style="background:transparent;border:2px solid #cf222e;border-radius:50%"></i>Final</span>
      <span><i class="swatch" style="background:#cf222e"></i>Transition</span>
      <span><i class="swatch" style="background:#8b949e"></i>Optional</span>
    </div>
  </header>
  <main>
    <div id="cy"></div>
    <aside id="detail">
      <p class="empty">Click a state or skill box to inspect YAML, purpose, and transitions. Use path filters to simplify the diagram.</p>
    </aside>
  </main>
  <script src="{vendor_href}"></script>
  <script>
    const FACTORY = {data_json};
    const pathKeys = Object.keys(FACTORY.paths);
    let activePath = "all";

    const THEME_KEY = 'factory-view-theme';
    const DIAGRAM_THEMES = {{
      light: {{
        nodeFill: '#ffffff',
        nodeText: '#1f2328',
        nodeBorder: '#0969da',
        nodeOptionalBorder: '#656d76',
        endFill: '#ffffff',
        edgeLabelBg: '#f6f8fa',
        edgeMuted: '#8b949e',
        edgeMutedText: '#656d76',
        dimOpacity: 0.08,
      }},
      dark: {{
        nodeFill: '#1a2332',
        nodeText: '#e7ecf3',
        nodeBorder: '#58a6ff',
        nodeOptionalBorder: '#8b949e',
        endFill: '#12151c',
        edgeLabelBg: '#0f1419',
        edgeMuted: '#6e7681',
        edgeMutedText: '#9aa8bc',
        dimOpacity: 0.12,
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
          'width': 16,
          'height': 16,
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
          'line-color': '#cf222e',
          'target-arrow-color': '#cf222e',
          'target-arrow-shape': 'triangle',
          'arrow-scale': 1.1,
          'curve-style': 'bezier',
          'label': 'data(label)',
          'font-size': 10,
          'font-weight': 500,
          'color': '#cf222e',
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
        {{ selector: '.dim', style: {{ 'opacity': t.dimOpacity }} }},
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

    function runStateLayout() {{
      const eles = visibleEles();
      if (eles.length === 0) return;
      const roots = eles.nodes('[kind = "start"]');
      eles.layout({{
        name: 'breadthfirst',
        directed: true,
        fit: true,
        padding: 56,
        spacingFactor: 2.2,
        animate: false,
        avoidOverlap: true,
        roots: roots.length ? roots : undefined,
      }}).run();
    }}

    function applyFilter() {{
      cy.batch(() => {{
        cy.nodes().forEach(n => n.removeClass('dim'));
        cy.edges().forEach(e => e.removeClass('dim'));
        if (activePath !== 'all') {{
          cy.nodes().forEach(n => {{ if (!nodeVisible(n)) n.addClass('dim'); }});
          cy.edges().forEach(e => {{ if (!edgeVisible(e)) e.addClass('dim'); }});
        }}
      }});
      runStateLayout();
    }}

    function loadElements() {{
      cy.elements().remove();
      cy.add(FACTORY.elements.nodes);
      cy.add(FACTORY.elements.edges);
      applyFilter();
    }}

    const filters = document.getElementById('path-filters');
    [['all','All paths'], ...pathKeys.map(k => [k, FACTORY.paths[k].label || k])].forEach(([key, label]) => {{
      const b = document.createElement('button');
      b.className = 'filter' + (key === 'all' ? ' active' : '');
      b.textContent = label;
      b.onclick = () => {{
        activePath = key;
        filters.querySelectorAll('button').forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        applyFilter();
      }};
      filters.appendChild(b);
    }});

    function esc(s) {{ return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;'); }}
    function showNode(id) {{
      const n = cy.getElementById(id);
      const p = n.data('payload');
      if (!p) return;
      const inc = (p.incoming || []).map(t => `<li><code>${{esc(t.trigger)}}</code> from ${{esc(t.from)}}</li>`).join('');
      const out = (p.outgoing || []).map(t => `<li><code>${{esc(t.trigger)}}</code> → ${{esc(t.to)}}</li>`).join('');
      const fm = p.skill_frontmatter ? '<pre>' + esc(JSON.stringify(p.skill_frontmatter, null, 2)) + '</pre>' : '';
      const agentLabel = p.agent_yaml ? '<h2>Agent config</h2><pre>' + esc(p.agent_yaml) + '</pre>' : '';
      document.getElementById('detail').innerHTML = `
        <h2>${{esc(p.label)}}</h2>
        <p class="muted">${{esc(p.id)}} · ${{esc(p.kind)}}${{p.role ? ' · ' + esc(p.role) : ''}}</p>
        <p>${{esc(p.purpose || '')}}</p>
        <p class="muted">Similar: ${{ (p.similar_to||[]).map(esc).join(', ') || '—' }}</p>
        <h2>Incoming</h2><ul>${{inc || '<li class="empty">—</li>'}}</ul>
        <h2>Outgoing</h2><ul>${{out || '<li class="empty">—</li>'}}</ul>
        ${{fm ? '<h2>SKILL frontmatter</h2>' + fm : ''}}
        ${{agentLabel}}
      `;
    }}

    cy.on('tap', 'node', evt => {{
      cy.nodes().removeClass('highlight');
      const n = evt.target;
      n.addClass('highlight');
      showNode(n.id());
    }});

    document.getElementById('theme-toggle').onclick = () => {{
      applyTheme(getTheme() === 'dark' ? 'light' : 'dark');
    }};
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
            "repository_root": str(ctx.repo_root),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator": "factory-view/scripts/generate_factory_view.py",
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