#!/usr/bin/env python3
"""Generate factory map HTML, JSON graph, and findings from factory.yaml."""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict, deque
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
REPO_ROOT = FACTORY_VIEW_DIR.parent
OUTPUT_DIR = FACTORY_VIEW_DIR / "output"
FACTORY_YAML = FACTORY_VIEW_DIR / "factory.yaml"
VENDOR_CYTO = FACTORY_VIEW_DIR / "vendor" / "cytoscape.min.js"

README_SKILLS_HEADER = "## Included skills"
RETIRED_SKILL = "feature-walkthrough"


def load_factory() -> dict:
    return _load_yaml_file(FACTORY_YAML)


def parse_skill_frontmatter(skill_md: Path) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end]
    return _load_yaml_text(block)


def read_agent_yaml(skill_dir: Path) -> str | None:
    agent_path = skill_dir / "agents" / "openai.yaml"
    if agent_path.is_file():
        return agent_path.read_text(encoding="utf-8")
    return None


def skill_dir_for_node(node: dict) -> Path | None:
    skill_dir = node.get("skill_dir")
    if skill_dir:
        return REPO_ROOT / skill_dir
    return None


def build_node_payload(node: dict, transitions_in: list, transitions_out: list) -> dict:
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
    sd = skill_dir_for_node(node)
    if sd and (sd / "SKILL.md").is_file():
        fm = parse_skill_frontmatter(sd / "SKILL.md")
        payload["skill_frontmatter"] = fm
        payload["agent_yaml"] = read_agent_yaml(sd)
        skill_md = (sd / "SKILL.md").read_text(encoding="utf-8")
        payload["skill_md_excerpt"] = skill_md[:4000] + (
            "\n\n… [truncated; open SKILL.md in repo]" if len(skill_md) > 4000 else ""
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
    starts = [n["id"] for n in factory_nodes(nodes_by_id) if n["kind"] == "start"]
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


def factory_nodes(nodes_by_id: dict) -> list:
    return list(nodes_by_id.values())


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


def readme_included_skills() -> set[str]:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    if README_SKILLS_HEADER not in readme:
        return set()
    section = readme.split(README_SKILLS_HEADER, 1)[1].split("##", 1)[0]
    return set(re.findall(r"`([a-z0-9-]+)`", section))


def disk_skills() -> set[str]:
    names = set()
    for p in REPO_ROOT.iterdir():
        if p.is_dir() and (p / "SKILL.md").is_file():
            names.add(p.name)
    return names


def write_findings(
    factory: dict,
    nodes_by_id: dict,
    outgoing: dict,
    incoming: dict,
    path: Path,
) -> None:
    lines: list[str] = []
    lines.append("# Factory view findings\n")
    lines.append(
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}\n"
    )
    lines.append("Source: `factory-view/factory.yaml` (re-run generator after edits).\n")

    # Reachability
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

    # Per-path coverage
    lines.append("## Path coverage\n")
    for pid, pinfo in factory.get("paths", {}).items():
        on_path = nodes_on_path(factory, pid)
        skills_missing = [
            n["id"]
            for n in skill_nodes
            if n["id"] not in on_path and n["kind"] == "skill"
        ]
        lines.append(f"### `{pid}` — {pinfo.get('label', pid)}\n")
        if skills_missing:
            lines.append(
                "Skills not tagged on this path (may still appear as optional triggers):\n"
            )
            for s in sorted(skills_missing):
                lines.append(f"- `{s}`")
            lines.append("")
        else:
            lines.append("Every skill appears on this path or as a cross-path optional edge.\n")

    # Dead ends
    lines.append("## Dead ends (non-terminal nodes with no outgoing transition)\n")
    dead = []
    for node in factory["nodes"]:
        if node["kind"] == "end":
            continue
        if not outgoing.get(node["id"]):
            dead.append(node["id"])
    lines.append(
        "_Companion and analysis skills are composed by orchestrators; "
        "return edges may be marked optional._\n"
    )
    if dead:
        for d in sorted(dead):
            lines.append(f"- `{d}`")
        lines.append("")
    else:
        lines.append("None.\n")

    # Loops
    lines.append("## Loops (documented exit triggers)\n")
    for loop in factory.get("loops", []):
        lines.append(
            f"- **{loop['label']}** (`{loop['id']}`): enter `{loop['entry_trigger']}` → "
            f"exit `{loop['exit_trigger']}` — evidence: `{loop['evidence']}`"
        )
    lines.append("")

    # Overlaps
    lines.append("## Overlapping skills (similar_to + known pairs)\n")
    for node in factory["nodes"]:
        sim = node.get("similar_to") or []
        if sim:
            lines.append(
                f"- `{node['id']}` ↔ {', '.join(f'`{s}`' for s in sim)}"
            )
    lines.append("")
    lines.append(
        "Notable workflow overlap (from docs, not edges): "
        "`pull-request-review` vs `pr-review-and-fix` — interactive adjudication "
        "vs autonomous correction ownership; latter replaces ordinary issue-delivery handoff "
        "for in-scope fixes."
    )
    lines.append("")

    # Doc drift
    lines.append("## Documentation drift\n")
    readme_set = readme_included_skills()
    disk_set = disk_skills() - {"factory-view"}
    missing_readme = sorted(disk_set - readme_set - {"factory-view"})
    extra_readme = sorted(readme_set - disk_set)
    if missing_readme:
        lines.append("Skills on disk but omitted from README “Included skills”:\n")
        for s in missing_readme:
            lines.append(f"- `{s}`")
        lines.append("")
    if extra_readme:
        lines.append("Skills listed in README but missing SKILL.md directory:\n")
        for s in extra_readme:
            lines.append(f"- `{s}`")
        lines.append("")
    if RETIRED_SKILL in readme_set or (REPO_ROOT / RETIRED_SKILL).exists():
        lines.append(
            f"- Retired `{RETIRED_SKILL}` should not appear in the factory graph "
            "(README notes retirement)."
        )
        lines.append("")

    lines.append("## Suggested improvements\n")
    lines.append(
        "- Keep `factory.yaml` as the single machine-readable spine; cite `evidence` "
        "on every new transition when skills change upstream."
    )
    lines.append(
        "- Add README “Included skills” entries for any companion omitted today "
        "(e.g. `engineering-effect`) to match install bundles."
    )
    lines.append(
        "- Encode `delivery_mode: human-gated` as an explicit issue-level branch when "
        "issues disable `$issue-delivery` automation."
    )
    lines.append(
        "- Consider a small schema validator in CI that fails when a skill directory "
        "exists but has no `skill:*` node."
    )
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def cytoscape_elements(graph_nodes: list, graph_edges: list) -> dict:
    elements = {"nodes": [], "edges": []}
    kind_style = {
        "start": "start",
        "end": "end",
        "skill": "skill",
        "state": "state",
    }
    for n in graph_nodes:
        elements["nodes"].append(
            {
                "data": {
                    "id": n["id"],
                    "label": n["label"],
                    "kind": n["kind"],
                    "styleClass": kind_style.get(n["kind"], "default"),
                    "paths": n.get("paths", []),
                    "required": n.get("required"),
                    "optional": n.get("required") is False and n["kind"] == "skill",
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
                    "label": e.get("trigger", ""),
                    "paths": e.get("paths", []),
                    "optional": e.get("optional", False),
                }
            }
        )
    return elements


def render_html(factory: dict, elements: dict, path: Path) -> None:
    data_json = json.dumps(
        {
            "meta": factory.get("meta", {}),
            "paths": factory.get("paths", {}),
            "elements": elements,
        },
        ensure_ascii=False,
    )
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{factory.get("meta", {}).get("title", "Factory View")}</title>
  <style>
    :root {{
      --bg: #0f1419;
      --panel: #1a2332;
      --text: #e7ecf3;
      --muted: #9aa8bc;
      --accent: #6cb6ff;
      --border: #2d3a4f;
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
    #cy {{ flex: 1; min-width: 0; background: radial-gradient(ellipse at top, #151d2b, var(--bg)); }}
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
      background: #0c1018;
      border: 1px solid var(--border);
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
    .empty {{ color: var(--muted); font-style: italic; }}
  </style>
</head>
<body>
  <header>
    <h1>{factory.get("meta", {}).get("title", "Factory View")}</h1>
    <div id="path-filters"></div>
    <div class="legend">
      <span><i class="swatch" style="background:#3dd68c"></i>Start</span>
      <span><i class="swatch" style="background:#6cb6ff"></i>Skill</span>
      <span><i class="swatch" style="background:#d2a8ff"></i>State</span>
      <span><i class="swatch" style="background:#f0883e"></i>End</span>
      <span><i class="swatch" style="background:#484f58"></i>Optional edge</span>
    </div>
  </header>
  <main>
    <div id="cy"></div>
    <aside id="detail">
      <p class="empty">Click a node to inspect YAML, purpose, and transitions.</p>
    </aside>
  </main>
  <script src="../vendor/cytoscape.min.js"></script>
  <script>
    const FACTORY = {data_json};
    const pathKeys = Object.keys(FACTORY.paths);
    let activePath = "all";

    const cy = cytoscape({{
      container: document.getElementById("cy"),
      elements: [],
      style: [
        {{ selector: 'node', style: {{
          'label': 'data(label)',
          'text-wrap': 'wrap',
          'text-max-width': 90,
          'font-size': 10,
          'color': '#e7ecf3',
          'text-valign': 'center',
          'text-halign': 'center',
          'background-color': '#6cb6ff',
          'width': 56,
          'height': 56,
          'border-width': 2,
          'border-color': '#2d3a4f'
        }}}},
        {{ selector: 'node[styleClass = "start"]', style: {{ 'background-color': '#3dd68c', 'shape': 'round-rectangle' }} }},
        {{ selector: 'node[styleClass = "end"]', style: {{ 'background-color': '#f0883e', 'shape': 'barrel' }} }},
        {{ selector: 'node[styleClass = "state"]', style: {{ 'background-color': '#d2a8ff', 'shape': 'diamond', 'width': 48, 'height': 48 }} }},
        {{ selector: 'node[optional = true]', style: {{ 'border-style': 'dashed' }} }},
        {{ selector: 'edge', style: {{
          'width': 1.5,
          'line-color': '#55607a',
          'target-arrow-color': '#55607a',
          'target-arrow-shape': 'triangle',
          'curve-style': 'bezier',
          'label': 'data(label)',
          'font-size': 7,
          'color': '#9aa8bc',
          'text-rotation': 'autorotate',
          'text-margin-y': -8
        }}}},
        {{ selector: 'edge[optional = true]', style: {{ 'line-style': 'dashed', 'line-color': '#484f58' }} }},
        {{ selector: '.dim', style: {{ 'opacity': 0.12 }} }},
        {{ selector: '.highlight', style: {{ 'border-color': '#6cb6ff', 'border-width': 3 }} }}
      ],
      layout: {{ name: 'cose', animate: false, padding: 40, nodeRepulsion: 8000 }}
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
    function applyFilter() {{
      cy.batch(() => {{
        cy.nodes().forEach(n => n.removeClass('dim'));
        cy.edges().forEach(e => e.removeClass('dim'));
        if (activePath === 'all') return;
        cy.nodes().forEach(n => {{ if (!nodeVisible(n)) n.addClass('dim'); }});
        cy.edges().forEach(e => {{ if (!edgeVisible(e)) e.addClass('dim'); }});
      }});
    }}

    function loadElements() {{
      cy.elements().remove();
      cy.add(FACTORY.elements.nodes).add(FACTORY.elements.edges);
      cy.layout({{ name: 'cose', animate: false, padding: 40 }}).run();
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
      const ay = p.agent_yaml ? '<h2>agents/openai.yaml</h2><pre>' + esc(p.agent_yaml) + '</pre>' : '';
      document.getElementById('detail').innerHTML = `
        <h2>${{esc(p.label)}}</h2>
        <p class="muted">${{esc(p.id)}} · ${{esc(p.kind)}}${{p.role ? ' · ' + esc(p.role) : ''}}</p>
        <p>${{esc(p.purpose || '')}}</p>
        <p class="muted">Similar: ${{ (p.similar_to||[]).map(esc).join(', ') || '—' }}</p>
        <h2>Incoming</h2><ul>${{inc || '<li class="empty">—</li>'}}</ul>
        <h2>Outgoing</h2><ul>${{out || '<li class="empty">—</li>'}}</ul>
        ${{fm ? '<h2>SKILL frontmatter</h2>' + fm : ''}}
        ${{ay}}
      `;
    }}

    cy.on('tap', 'node', evt => {{
      cy.nodes().removeClass('highlight');
      const n = evt.target;
      n.addClass('highlight');
      showNode(n.id());
    }});

    loadElements();
  </script>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def main() -> int:
    if not FACTORY_YAML.is_file():
        print(f"Missing {FACTORY_YAML}", file=sys.stderr)
        return 1
    if not VENDOR_CYTO.is_file():
        print(f"Missing {VENDOR_CYTO}; run curl or vendor script.", file=sys.stderr)
        return 1

    factory = load_factory()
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
        graph_nodes.append(build_node_payload(node, inc, out))

    graph_edges = []
    for tr in factory.get("transitions", []):
        graph_edges.append(
            {
                "id": tr["id"],
                "from": tr["from"],
                "to": tr["to"],
                "trigger": tr.get("trigger"),
                "paths": tr.get("paths", []),
                "optional": tr.get("optional", False),
                "evidence": tr.get("evidence"),
            }
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    graph = {
        "meta": {
            **factory.get("meta", {}),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator": "factory-view/scripts/generate_factory_view.py",
        },
        "paths": factory.get("paths", {}),
        "loops": factory.get("loops", []),
        "nodes": graph_nodes,
        "edges": graph_edges,
    }
    (OUTPUT_DIR / "factory-graph.json").write_text(
        json.dumps(graph, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    elements = cytoscape_elements(graph_nodes, graph_edges)
    render_html(factory, elements, OUTPUT_DIR / "factory-map.html")
    write_findings(factory, nodes_by_id, outgoing, incoming, OUTPUT_DIR / "factory-findings.md")

    print(f"Wrote {OUTPUT_DIR / 'factory-map.html'}")
    print(f"Wrote {OUTPUT_DIR / 'factory-graph.json'}")
    print(f"Wrote {OUTPUT_DIR / 'factory-findings.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())