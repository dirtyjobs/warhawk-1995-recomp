#!/usr/bin/env python3
"""Generate the Warhawk project page from PLAN.md, README.md, git and disc/.

Reads only what is in the repo; writes HTML to stdout (or --out PATH).
No external assets: the output is a single self-contained file.
"""
import argparse
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BADGE = {
    "done": ("done", "done"),
    "next": ("next", "next up"),
    "skipped": ("skipped", "skipped"),
    "todo": ("todo", "to do"),
}


def read(name):
    p = ROOT / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


def parse_plan(text):
    steps = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        name, status = cells[0], cells[1]
        if name.lower() == "step":
            continue
        head, _, detail = status.partition(" - ")
        key = head.strip().lower()
        if key not in BADGE:
            continue
        steps.append(
            {
                "name": name,
                "status": key,
                "detail": detail.strip() or head.strip(),
            }
        )
    return steps


def section(text, title):
    """Body lines of a markdown section, at whatever heading level it uses."""
    out, level = [], None
    for line in text.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            lvl, name = len(m.group(1)), m.group(2).strip()
            if level is None:
                if name.lower().startswith(title.lower()):
                    level = lvl
                continue
            if lvl <= level:
                break
            out.append(line)
            continue
        if level is not None:
            out.append(line)
    return "\n".join(out).strip()


def parse_table(block):
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append(cells)
    return rows[1:] if rows and rows[0] and rows[0][0].lower() in ("task", "step") else rows


def bullets(block):
    """Bullet items, joining wrapped continuation lines onto their bullet."""
    items, cur = [], None
    for raw in block.splitlines():
        line = raw.strip()
        if raw.lstrip().startswith(("- ", "* ")):
            if cur is not None:
                items.append(cur)
            cur = raw.lstrip()[2:].strip()
        elif cur is not None:
            if not line or line.startswith(("#", "|")):
                items.append(cur)
                cur = None
            else:
                cur = f"{cur} {line}"
    if cur is not None:
        items.append(cur)
    return items


def git_log(n=6):
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "log", f"-{n}", "--date=short",
             "--pretty=%h|%ad|%s"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return []
    rows = []
    for line in out.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            rows.append(parts)
    return rows


def disc_facts():
    d = ROOT / "disc"
    if not d.is_dir():
        return None
    tracks = sorted(d.glob("*.bin"))
    cues = sorted(d.glob("*.cue"))
    size = sum(t.stat().st_size for t in tracks)
    return {
        "tracks": len(tracks),
        "cue": cues[0].name if cues else "no cue file",
        "size": f"{size / 1e9:.2f} GB" if size else "empty",
    }


def esc(s):
    return html.escape(str(s))


def md(s):
    """Escape, then render the inline markdown the plan actually uses."""
    t = html.escape(str(s))
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", t)


def build():
    plan = read("PLAN.md")
    steps = parse_plan(plan)
    counts = {k: sum(1 for s in steps if s["status"] == k) for k in BADGE}
    total = len(steps) or 1
    closed = counts["done"] + counts["skipped"]
    open_steps = counts["next"] + counts["todo"]
    done_pct = round(100 * closed / total)
    nxt = next((s for s in steps if s["status"] == "next"), None)
    last_done = next((s for s in reversed(steps) if s["status"] == "done"), None)
    commits = git_log()
    disc = disc_facts()
    constraints = bullets(section(plan, "Known constraints"))
    delegation = parse_table(section(plan, "Delegation split (agreed 2026-12-10)"))
    limits = bullets(section(plan, "Two limits"))
    identity = bullets(section(plan, "Disc identity"))
    last_line = (
        f"&middot; latest closed: <b>{esc(last_done['name'])}</b>" if last_done else ""
    )

    step_rows = "\n".join(
        f"""      <li class="step {BADGE[s['status']][0]}">
        <span class="dot"></span>
        <div class="step-body">
          <div class="step-head">
            <span class="step-name">{esc(s['name'])}</span>
            <span class="badge {BADGE[s['status']][0]}">{BADGE[s['status']][1]}</span>
          </div>
          <p class="step-detail">{md(s['detail'])}</p>
        </div>
      </li>"""
        for s in steps
    )

    cons_rows = "\n".join(f"        <li>{md(c)}</li>" for c in constraints)
    limit_rows = "\n".join(f"        <li>{md(c)}</li>" for c in limits)
    ident_rows = "\n".join(f"        <li>{md(c)}</li>" for c in identity)

    del_rows = "\n".join(
        "        <tr>"
        + "".join(f"<td>{md(c)}</td>" for c in row[:3])
        + "</tr>"
        for row in delegation
    )

    commit_rows = "\n".join(
        f"        <tr><td class=\"mono\">{esc(h)}</td><td class=\"mono dim\">{esc(d)}</td><td>{esc(s)}</td></tr>"
        for h, d, s in commits
    )

    disc_html = (
        f"""      <dl class="facts">
        <div><dt>Disc</dt><dd class="mono">{esc(disc['cue'])}</dd></div>
        <div><dt>Tracks</dt><dd>{disc['tracks']} (data + CD audio)</dd></div>
        <div><dt>On disk</dt><dd>{esc(disc['size'])}</dd></div>
      </dl>"""
        if disc
        else '      <p class="muted">No disc/ directory present.</p>'
    )

    next_html = (
        f"""    <div class="callout">
      <span class="callout-label">Next step</span>
      <strong>{esc(nxt['name'])}</strong>
      <p>{md(nxt['detail'])}</p>
    </div>"""
        if nxt
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Warhawk - The Red Mercury Missions | project status</title>
<style>
  :root {{
    --bg: #0e1117; --panel: #161b22; --panel-2: #1c222b; --line: #2a313c;
    --ink: #e6edf3; --dim: #8b98a9; --green: #3fb950; --amber: #d29922;
    --blue: #58a6ff; --grey: #6e7681;
    --mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
  }}
  * {{ box-sizing: border-box; }}
  html {{ background: var(--bg); }}
  body {{
    margin: 0; padding: 24px 26px 40px;
    background: var(--bg); color: var(--ink);
    font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  h1, h2, h3 {{ margin: 0; font-weight: 600; letter-spacing: -0.01em; }}
  p {{ margin: 0; }}
  .mono {{ font-family: var(--mono); font-size: 0.86em; }}
  .dim {{ color: var(--dim); }}

  header {{ margin-bottom: 22px; }}
  .eyebrow {{
    font: 600 11px/1 var(--mono); text-transform: uppercase;
    letter-spacing: 0.14em; color: var(--dim); margin-bottom: 8px;
  }}
  h1 {{ font-size: 26px; }}
  h1 span {{ color: var(--dim); font-weight: 400; }}
  .sub {{ color: var(--dim); margin-top: 6px; max-width: 76ch; }}

  .strip {{
    display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px;
  }}
  .chip {{
    display: inline-flex; align-items: center; gap: 7px;
    background: var(--panel); border: 1px solid var(--line);
    border-radius: 999px; padding: 6px 13px; font-size: 13px; color: var(--dim);
  }}
  .chip b {{ color: var(--ink); font-weight: 600; }}
  .chip .mark {{ width: 8px; height: 8px; border-radius: 50%; background: var(--amber); }}
  .chip .mark.green {{ background: var(--green); }}
  .chip .mark.blue {{ background: var(--blue); }}

  .bar {{
    height: 6px; border-radius: 3px; background: var(--panel-2);
    margin: 18px 0 4px; overflow: hidden;
  }}
  .bar > i {{ display: block; height: 100%; background: linear-gradient(90deg, #2ea043, var(--green)); }}
  .bar-note {{ font-size: 12px; color: var(--dim); }}

  .grid {{
    display: grid; gap: 16px; margin-top: 22px;
    grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
  }}
  @media (max-width: 820px) {{ .grid {{ grid-template-columns: minmax(0, 1fr); }} }}

  .card {{
    background: var(--panel); border: 1px solid var(--line);
    border-radius: 12px; padding: 18px 18px 16px;
  }}
  .card > h2 {{
    font-size: 12px; text-transform: uppercase; letter-spacing: 0.12em;
    color: var(--dim); margin-bottom: 14px; font-family: var(--mono);
  }}

  .callout {{
    border: 1px solid #3d3418; background: #1d2026;
    border-left: 3px solid var(--amber);
    border-radius: 10px; padding: 13px 15px; margin-bottom: 18px;
  }}
  .callout-label {{
    display: block; font: 600 10px/1 var(--mono); letter-spacing: 0.14em;
    text-transform: uppercase; color: var(--amber); margin-bottom: 7px;
  }}
  .callout p {{ color: var(--dim); font-size: 13px; margin-top: 3px; }}

  ol.steps {{ list-style: none; margin: 0; padding: 0; }}
  .step {{ display: flex; gap: 13px; padding: 9px 0; }}
  .step + .step {{ border-top: 1px solid #21262d; }}
  .dot {{
    flex: 0 0 auto; width: 10px; height: 10px; border-radius: 50%;
    margin-top: 6px; background: var(--grey);
  }}
  .step.done .dot {{ background: var(--green); }}
  .step.next .dot {{ background: var(--amber); box-shadow: 0 0 0 4px rgba(210,153,34,.14); }}
  .step-body {{ min-width: 0; flex: 1 1 auto; }}
  .step-head {{ display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; }}
  .step-name {{ font-weight: 500; }}
  .step.done .step-name {{ color: var(--dim); }}
  .step.next .step-name {{ color: #fff; }}
  .step-detail {{ font-size: 12.5px; color: var(--dim); margin-top: 2px; }}
  .badge {{
    font: 600 10px/1 var(--mono); text-transform: uppercase; letter-spacing: .08em;
    padding: 4px 7px; border-radius: 5px; border: 1px solid transparent; white-space: nowrap;
  }}
  .badge.done {{ color: var(--green); border-color: #1c3b24; background: #12231a; }}
  .badge.next {{ color: var(--amber); border-color: #3d3418; background: #211d13; }}
  .badge.skipped {{ color: #8aa4c8; border-color: #22303f; background: #141b23; }}
  .step.skipped .dot {{ background: #3d4a5a; }}
  .badge.todo {{ color: var(--dim); border-color: var(--line); background: var(--panel-2); }}

  dl.facts {{ margin: 0; display: grid; gap: 10px; }}
  dl.facts > div {{ display: flex; justify-content: space-between; gap: 14px; }}
  dt {{ color: var(--dim); font-size: 12.5px; }}
  dd {{ margin: 0; text-align: right; }}

  ul.plain {{ margin: 0; padding-left: 18px; color: var(--dim); font-size: 13px; }}
  ul.plain li + li {{ margin-top: 6px; }}
  code {{ font-family: var(--mono); font-size: 0.88em; background: var(--panel-2); padding: 1px 4px; border-radius: 3px; }}
  .mono-list {{ font-family: var(--mono); font-size: 11.5px; line-height: 1.55; word-break: break-word; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 7px 10px 7px 0; vertical-align: top; }}
  th {{
    font: 600 10px/1.4 var(--mono); text-transform: uppercase; letter-spacing: .1em;
    color: var(--dim); border-bottom: 1px solid var(--line); padding-bottom: 9px;
  }}
  td {{ border-bottom: 1px solid #21262d; color: #c9d4e0; }}
  td:first-child {{ color: var(--ink); }}
  td:nth-child(2) {{ white-space: nowrap; }}
  tr:last-child td {{ border-bottom: 0; }}

  .wide {{ margin-top: 16px; }}
  footer {{
    margin-top: 24px; padding-top: 14px; border-top: 1px solid var(--line);
    font: 12px/1.6 var(--mono); color: var(--grey);
  }}
</style>
</head>
<body>
<header>
  <div class="eyebrow">PS1 static recompilation &middot; psxrecomp</div>
  <h1>Warhawk <span>&mdash; The Red Mercury Missions</span></h1>
  <p class="sub">1995 SingleTrac PS1 title, targeting a native Linux build through psxrecomp.
     No existing decomp or recomp project covers this game, so the work starts from the recompiler.</p>

  <div class="strip">
    <span class="chip"><span class="mark green"></span>Steps closed: <b>{closed} / {len(steps)}</b></span>
    <span class="chip"><span class="mark"></span>Skipped: <b>{counts['skipped']}</b></span>
    <span class="chip"><span class="mark blue"></span>Disc: <b>{disc['tracks'] if disc else 0} tracks, copied</b></span>
  </div>

  <div class="bar"><i style="width:{done_pct}%"></i></div>
  <p class="bar-note">{done_pct}% of the plan closed &middot; {open_steps} step{"s" if open_steps != 1 else ""} still open
     {last_line}</p>
</header>

{next_html}

<div class="grid">
  <section class="card">
    <h2>Plan</h2>
    <ol class="steps">
{step_rows}
    </ol>
  </section>

  <div style="display:grid; gap:16px; align-content:start;">
    <section class="card">
      <h2>The disc</h2>
{disc_html}
    </section>

    <section class="card">
      <h2>Disc identity</h2>
      <ul class="plain mono-list">
{ident_rows}
      </ul>
    </section>

    <section class="card">
      <h2>Constraints</h2>
      <ul class="plain">
{cons_rows}
      </ul>
    </section>

    <section class="card">
      <h2>Delegation &mdash; limits</h2>
      <ul class="plain">
{limit_rows}
      </ul>
    </section>
  </div>
</div>

<section class="card wide">
  <h2>Who does what</h2>
  <table>
    <thead><tr><th>Task</th><th>Owner</th><th>Volume</th></tr></thead>
    <tbody>
{del_rows}
    </tbody>
  </table>
</section>

<section class="card wide">
  <h2>Recent commits</h2>
  <table>
    <thead><tr><th>Commit</th><th>Date</th><th>Change</th></tr></thead>
    <tbody>
{commit_rows}
    </tbody>
  </table>
</section>

<footer>
  Generated from PLAN.md + git in ~/Projects/ps1-warhawk on Cybertron &middot;
  {esc(__import__('time').strftime('%Y-%m-%d %H:%M %Z'))}
</footer>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    args = ap.parse_args()
    page = build()
    if args.out:
        Path(args.out).write_text(page, encoding="utf-8")
    else:
        print(page)


if __name__ == "__main__":
    main()
