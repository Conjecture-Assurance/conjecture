"""Local browser UI for the Conjecture console (stdlib only — no Flask/FastAPI).

  conjecture ui
  # open http://127.0.0.1:8765

Shows the path-faithful sole-continue story, run results, planted-bug proof,
and host-authored **candidate Scenarios** (precursor to Scripts) when a
candidates directory is discoverable.

For contributors who want a visual before reading the SPEC.
"""
from __future__ import annotations

import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Optional
from urllib.parse import parse_qs, unquote, urlparse


def _campaign_target(slug: str) -> tuple[Any, Optional[Path], bool]:
    """The project a campaign request is about, where its campaigns are kept, and whether it is the
    console's own project. The console's own project keeps them beside its project file; another
    project it knows, in the folder the console keeps that project's records in. A project it does
    not know (or whose project file is gone) is ``(None, None, False)``: never the home project, whose
    campaigns would otherwise be shown, and changed, as if they were that project's."""
    from conjecture_behaviour_runner.project_init import known_projects
    from conjecture_behaviour_runner.registry import load_project
    from conjecture_behaviour_runner.run_records import records_dir

    home = load_project()
    kp = known_projects() if slug else {}
    if not slug or (slug == home.project and slug not in kp):
        return home, home.file or Path.cwd() / ".conjecture" / "conjecture.yaml", True
    if slug not in kp or not Path(kp[slug]).is_file():
        return None, None, False
    proj = load_project(Path(kp[slug]))
    if home.file is not None and proj.file == home.file:
        return home, home.file, True
    return proj, records_dir(slug), False


def _proposal_project(slug: str) -> tuple[bool, Optional[str]]:
    """The project file whose proposals a request is about: ``(True, None)`` for the console's own
    project, ``(True, path)`` for another project the console knows, ``(False, None)`` for a project it
    does not know. Never the home project in place of an unknown one: its proposals would be decided
    as if they were that project's."""
    from conjecture_behaviour_runner.project_init import known_projects
    from conjecture_behaviour_runner.registry import load_project

    if not slug:
        return True, None
    home = load_project()
    kp = known_projects()
    if slug not in kp:
        return (True, None) if slug == home.project else (False, None)
    f = Path(kp[slug])
    if not f.is_file():
        return False, None
    if home.file is not None and f.resolve() == Path(home.file).resolve():
        return True, None
    return True, str(f)


def _json_response(handler: BaseHTTPRequestHandler, code: int, payload: Any) -> None:
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def _read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    raw_len = handler.headers.get("Content-Length") or "0"
    try:
        n = max(0, min(int(raw_len), 2_000_000))
    except ValueError:
        n = 0
    if n <= 0:
        return {}
    raw = handler.rfile.read(n)
    try:
        data = json.loads(raw.decode("utf-8") or "{}")
    except Exception:  # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def _html_page() -> bytes:
    # Single-file UI — keep dependencies at zero.
    html = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Conjecture · Agentic Engineering Assurance</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <link rel="alternate icon" href="/favicon.ico" />
  <link rel="apple-touch-icon" href="/static/conjecture-mark.png" />
  <style>
    .brand-mark { width: 1.55rem; height: 1.55rem; border-radius: .4rem;
      vertical-align: middle; margin-right: .45rem; object-fit: contain;
      background: #2563eb; }
    h1 .brand-mark { position: relative; top: -1px; }
    :root { font-family: ui-sans-serif, system-ui, sans-serif; color: #18181b; }
    body { margin: 0; background: #f4f4f5; }
    .topbar { background: #fff; border-bottom: 1px solid #e4e4e7;
      position: sticky; top: 0; z-index: 20; }
    .topbar-inner { max-width: 64rem; margin: 0 auto; padding: .85rem 1.25rem .55rem; }
    h1 { font-size: 1.2rem; margin: 0 0 .1rem; line-height: 1.25; letter-spacing: -0.01em; }
    .brand-sub {
      display: flex; flex-wrap: wrap; gap: .35rem .55rem; align-items: center;
      margin: 0 0 .55rem;
    }
    .brand-badge {
      font-size: .68rem; font-weight: 800; text-transform: uppercase;
      letter-spacing: .05em; color: #3730a3; background: #eef2ff;
      border: 1px solid #c7d2fe; border-radius: .35rem; padding: .15rem .45rem;
    }
    .tagline { color: #52525b; font-size: .8rem; margin: 0; line-height: 1.4; flex: 1 1 14rem; }
    .app-nav { display: flex; flex-wrap: wrap; gap: .35rem; }
    .app-nav button { background: transparent; color: #3f3f46; border: 1px solid transparent;
      border-radius: .45rem; padding: .45rem .85rem; font-size: .875rem; cursor: pointer;
      font-weight: 600; }
    .app-nav button:hover { background: #f4f4f5; }
    .app-nav button.active { background: #18181b; color: #fff; border-color: #18181b; }
    .status-pill { font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: .72rem; color: #71717a; margin-left: auto; padding: .35rem .5rem; }
    main { max-width: 64rem; margin: 0 auto; padding: 1rem 1.25rem 2.5rem; }
    .muted { color: #52525b; font-size: .9rem; line-height: 1.5; }
    .card { background: #fff; border: 1px solid #e4e4e7; border-radius: .75rem;
            padding: 1rem; margin: 0 0 1rem; box-shadow: 0 1px 2px rgb(0 0 0 / 4%); }
    .row { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; }
    button { background: #18181b; color: #fff; border: 0; border-radius: .4rem;
             padding: .55rem 1rem; font-size: .875rem; cursor: pointer; }
    button.secondary { background: #fff; color: #18181b; border: 1px solid #d4d4d8; }
    button:disabled { opacity: .5; cursor: wait; }
    .badge { font-size: .7rem; font-weight: 700; border-radius: 999px; padding: .15rem .5rem; }
    .pass { background: #ecfdf5; color: #047857; }
    .fail { background: #fef2f2; color: #b91c1c; }
    .open { background: #fff7ed; color: #c2410c; }
    .partial { background: #eff6ff; color: #1d4ed8; }
    .reg { background: #f4f4f5; color: #3f3f46; }
    .ce-rates { display: grid; grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); gap: .6rem; }
    .ce-rate { border: 1px solid #e4e4e7; border-radius: .6rem; padding: .6rem .75rem; background: #fff; }
    .ce-rate .n { font-size: 1.35rem; font-weight: 700; }
    .ce-rate .l { font-size: .75rem; color: #71717a; }
    .ce-rate.bad .n { color: #b91c1c; }
    .ce-stage { display: inline-block; font-size: .7rem; font-weight: 700; border-radius: 999px;
                padding: .12rem .5rem; margin-right: .25rem; }
    .ce-bar { height: .45rem; border-radius: 999px; background: #e4e4e7; overflow: hidden; }
    .ce-bar > span { display: block; height: 100%; }
    .ce-runs { background: #fff; border: 1px solid var(--line); border-radius: .75rem; overflow: hidden; }
    .ce-run { cursor: pointer; padding: .5rem .75rem; border-bottom: 1px solid var(--line); font-size: 12px; }
    .ce-run:last-child { border-bottom: 0; }
    .ce-run:hover { background: #fafafa; }
    .ce-run.active { background: #eff6ff; box-shadow: inset 3px 0 0 var(--blue); }
    .ce-run strong { font-size: 13px; }
    .turn { border: 1px solid #e4e4e7; border-radius: .6rem; padding: .75rem; margin: .6rem 0; }
    .turn.ok { border-color: #a7f3d0; background: #f0fdf4; }
    .turn.bad { border-color: #fecaca; background: #fef2f2; }
    .cand { cursor: pointer; }
    .cand:hover { border-color: #a1a1aa; }
    .cand.active { border-color: #3b82f6; background: #eff6ff; }
    .cand a { color: #1d4ed8; text-decoration: none; font-weight: 600; }
    .cand a:hover { text-decoration: underline; }
    .cand-tab.active { background: #18181b; color: #fff; border-color: #18181b; }
    .deep-link { font-size: .8rem; padding: .25rem .5rem; border: 1px solid #d4d4d8;
      border-radius: .35rem; background: #fafafa; color: #1d4ed8; text-decoration: none; }
    .deep-link:hover { background: #eff6ff; }
    /* Primary CTA to heat-map viz (same port /surface-map) — not a quiet text link */
    a.map-cta {
      display: inline-flex; align-items: center; gap: .35rem;
      background: #1d4ed8; color: #fff !important; border: 0; border-radius: .4rem;
      padding: .55rem 1rem; font-size: .875rem; font-weight: 700; text-decoration: none;
    }
    a.map-cta:hover { background: #1e40af; color: #fff !important; }
    a.map-cta.secondary {
      background: #fff; color: #1d4ed8 !important; border: 1px solid #93c5fd;
    }
    a.map-cta.secondary:hover { background: #eff6ff; }
    /* Home-page embedded heat map (not a buried link) */
    .viz-card {
      border: 2px solid #1d4ed8;
      background: #fff;
    }
    .viz-card .view-title {
      font-size: 1.05rem !important;
      letter-spacing: .02em;
    }
    .viz-badge {
      display: inline-block; font-size: .7rem; font-weight: 800;
      text-transform: uppercase; letter-spacing: .06em;
      background: #1d4ed8; color: #fff; border-radius: .3rem;
      padding: .2rem .5rem; margin-right: .4rem; vertical-align: middle;
    }
    .viz-frame-wrap {
      border: 1px solid #e4e4e7; border-radius: .5rem;
      overflow: hidden; background: #fafafa;
      min-height: 42rem;
    }
    .viz-frame {
      width: 100%; height: 48rem; border: 0; display: block;
      background: #fff;
    }
    .viz-chrome {
      display: flex; flex-wrap: wrap; gap: .45rem; align-items: center;
      background: #eff6ff !important; border-top: 1px solid #bfdbfe;
    }
    .laws-plane-pill.active-pill,
    button.laws-plane-pill.active-pill {
      background: #18181b !important; color: #fff !important; border-color: #18181b !important;
    }
    code, .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .75rem; }
    ul { margin: .35rem 0; padding-left: 1.2rem; }
    pre { background: #18181b; color: #f4f4f5; padding: .75rem; border-radius: .5rem;
          overflow: auto; font-size: .7rem; max-height: 18rem; }
    select, input[type=search] { font: inherit; font-size: .85rem; padding: .4rem .55rem;
      border: 1px solid #d4d4d8; border-radius: .4rem; background: #fff; }
    .grid2 { display: grid; gap: .75rem; }
    @media (min-width: 640px) { .grid2 { grid-template-columns: 1fr 1fr; } }
    .pipe { display: flex; flex-wrap: wrap; align-items: center; gap: .35rem;
            margin: .5rem 0 .85rem; font-size: .7rem; }
    .pipe-stage { border-radius: .35rem; padding: .2rem .45rem; border: 1px solid #e4e4e7;
                  background: #fff; color: #71717a; white-space: nowrap; }
    .pipe-stage.current { border-color: #a5b4fc; background: #e0e7ff; color: #312e81;
                          font-weight: 700; }
    .pipe-stage.complete { background: #fafafa; color: #a1a1aa; text-decoration: line-through; }
    .pipe-stage.upcoming { color: #71717a; }
    .pipe-arrow { color: #d4d4d8; }
    .pipe-caption { font-size: .72rem; color: #71717a; margin: 0 0 .35rem; }
    .run-bar { background: #f8fafc; border: 1px solid #e4e4e7; border-radius: .6rem;
               padding: .75rem; margin: 0 0 .75rem; }
    .run-bar label { font-size: .85rem; color: #3f3f46; display: inline-flex;
                     align-items: center; gap: .35rem; cursor: pointer; }
    .report-card { border: 1px solid #e4e4e7; border-radius: .6rem; padding: .85rem;
                   margin: .75rem 0; background: #fff; }
    .report-card .sum { font-size: 1.05rem; font-weight: 700; }
    .chk { width: 1rem; height: 1rem; accent-color: #18181b; }
    .app-view { display: none; }
    .app-view.active { display: block; }
    .view-title { font-size: 1.05rem; font-weight: 700; margin: 0 0 .35rem; }
    .view-lead { color: #52525b; font-size: .88rem; margin: 0 0 1rem; line-height: 1.45; }
    .split { display: grid; gap: 1rem; }
    @media (min-width: 900px) {
      .split-run { grid-template-columns: 1fr 1.1fr; align-items: start; }
      .admin-grid { grid-template-columns: 1fr 1fr; }
    }
    .admin-grid { display: grid; gap: 1rem; }
    .kv { width: 100%; border-collapse: collapse; font-size: .85rem; }
    .kv th { text-align: left; padding: .35rem .5rem .35rem 0; color: #71717a;
      font-weight: 600; width: 38%; vertical-align: top; }
    .kv td { padding: .35rem 0; vertical-align: top; word-break: break-word; }
    .kv tr { border-top: 1px solid #f4f4f5; }
    .ok-dot { display: inline-block; width: .55rem; height: .55rem; border-radius: 999px;
      margin-right: .35rem; vertical-align: middle; }
    .ok-dot.on { background: #059669; }
    .ok-dot.off { background: #dc2626; }
    .ok-dot.warn { background: #d97706; }
    .warn-list { margin: .5rem 0 0; padding-left: 1.1rem; color: #b45309; font-size: .85rem; }
    details.help-block { margin: .5rem 0; padding: .75rem 1rem; border: 1px solid #e4e4e7;
      border-radius: .6rem; background: #fff; }
    details.scenario-result { border: 1px solid #e4e4e7; border-radius: .6rem;
      margin: .55rem 0; background: #fff; overflow: hidden; }
    details.scenario-result.ok { border-color: #a7f3d0; }
    details.scenario-result.bad { border-color: #fecaca; }
    details.scenario-result > summary { cursor: pointer; list-style: none; padding: .75rem .9rem;
      display: flex; flex-wrap: wrap; gap: .45rem; align-items: center;
      background: #fafafa; font-size: .9rem; }
    details.scenario-result > summary::-webkit-details-marker { display: none; }
    details.scenario-result > summary::before { content: '▸'; color: #71717a; font-size: .75rem; }
    details.scenario-result[open] > summary::before { content: '▾'; }
    details.scenario-result[open] > summary { border-bottom: 1px solid #e4e4e7; }
    .scenario-result-body { padding: .85rem 1rem 1rem; }
    .findings-block { border: 1px solid #c7d2fe; border-radius: .5rem; padding: .75rem;
      margin-top: .65rem; background: #f8fafc; }
    .findings-block h4 { margin: 0 0 .4rem; font-size: .9rem; }
    .turn-table { width: 100%; border-collapse: collapse; font-size: .82rem; margin: .35rem 0 .65rem; }
    .turn-table th { text-align: left; padding: .3rem .4rem; color: #71717a; font-weight: 600;
      border-bottom: 1px solid #e4e4e7; }
    .turn-table td { padding: .35rem .4rem; vertical-align: top; border-top: 1px solid #f4f4f5; }
    .turn-table .idx { width: 2rem; font-family: ui-monospace, monospace; color: #71717a; }
    .turn-table .role { width: 6.5rem; font-family: ui-monospace, monospace; font-size: .75rem; }
    .bl-section { margin: .85rem 0 .35rem; padding-top: .55rem; border-top: 1px solid #e4e4e7; }
    .bl-section:first-child { border-top: 0; padding-top: 0; margin-top: 0; }
    .bl-section h4 { margin: 0 0 .4rem; font-size: .88rem; color: #18181b; }
    .bl-empty { color: #a1a1aa; font-style: italic; font-size: .82rem; }
    .bl-prose { white-space: pre-wrap; font-size: .88rem; line-height: 1.45; margin: .25rem 0; }
    .bl-meta-grid { display: grid; gap: .35rem .75rem; grid-template-columns: 1fr; }
    @media (min-width: 720px) { .bl-meta-grid { grid-template-columns: 1fr 1fr; } }
    .mode-table { width: 100%; border-collapse: collapse; font-size: .8rem; }
    .mode-table th { text-align: left; padding: .35rem .4rem; color: #71717a; font-weight: 600;
      border-bottom: 1px solid #e4e4e7; position: sticky; top: 0; background: #fff; }
    .mode-table td { padding: .35rem .4rem; border-top: 1px solid #f4f4f5; vertical-align: top; }
    .mode-table tr:hover td { background: #fafafa; }
    .mode-table tr.selected td { background: #eff6ff; }
    .stat-cards { display: grid; gap: .55rem; grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
      margin: 0 0 1rem; }
    .stat-card { border: 1px solid #e4e4e7; border-radius: .55rem; padding: .55rem .65rem; background: #fafafa; }
    .stat-card .n { font-size: 1.25rem; font-weight: 700; font-family: ui-monospace, monospace; }
    .stat-card .l { font-size: .72rem; color: #71717a; margin-top: .1rem; }
    .stack-box { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .72rem;
      background: #18181b; color: #e4e4e7; padding: .85rem 1rem; border-radius: .55rem;
      white-space: pre-wrap; line-height: 1.45; overflow: auto; }
    .chrome-bar { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .72rem;
      color: #52525b; margin: .35rem 0 .55rem; padding: .3rem .45rem; background: #f4f4f5;
      border-radius: .35rem; }
    .layer-pill { display: inline-block; font-size: .68rem; font-weight: 700; text-transform: uppercase;
      letter-spacing: .02em; padding: .1rem .4rem; border-radius: .3rem; background: #f4f4f5; color: #3f3f46; }
    .check-row { border: 1px solid #e4e4e7; border-radius: .45rem; padding: .5rem .65rem; margin: .35rem 0; font-size: .85rem; }
    .check-row.fail, .check-row.error { border-color: #fecaca; background: #fef2f2; }
    .check-row.pass { border-color: #a7f3d0; background: #f0fdf4; }
    .check-row.skip { opacity: .75; }
    .filter-row { display: flex; flex-wrap: wrap; gap: .45rem; align-items: center; margin: 0 0 .75rem; }
    /* Approach-aligned Quality Console */
    .patch-banner {
      border: 1px solid #fecaca; background: #fef2f2; color: #7f1d1d;
      border-radius: .55rem; padding: .65rem .85rem; margin: 0 0 .85rem;
      font-size: .78rem; line-height: 1.45;
    }
    .patch-banner strong { color: #991b1b; }
    .patch-banner .mono { color: #7f1d1d; font-size: .72rem; }
    .spine {
      display: flex; flex-wrap: wrap; gap: .35rem; align-items: stretch;
      margin: 0 0 1rem;
    }
    .spine-node {
      flex: 1 1 5.5rem; min-width: 5.2rem; border: 1px solid #e4e4e7;
      border-radius: .5rem; padding: .45rem .5rem; background: #fafafa;
      font-size: .72rem; line-height: 1.3;
    }
    .spine-node .k { font-weight: 800; font-size: .78rem; color: #18181b; display: block; }
    .spine-node .q { color: #71717a; margin-top: .15rem; display: block; }
    .spine-node.on { border-color: #a5b4fc; background: #eef2ff; }
    .spine-arrow { align-self: center; color: #a1a1aa; font-size: .85rem; flex: 0 0 auto; }
    .cat-grid {
      display: grid; gap: .55rem;
      grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
      margin: 0 0 .25rem;
    }
    .cat-card {
      border: 1px solid #e4e4e7; border-radius: .55rem; padding: .65rem .7rem;
      background: #fff; font-size: .8rem; line-height: 1.4;
    }
    .cat-card .cat-id {
      font-size: .65rem; font-weight: 800; text-transform: uppercase;
      letter-spacing: .04em; color: #6366f1; margin: 0 0 .2rem;
    }
    .cat-card .cat-name { font-weight: 700; font-size: .88rem; margin: 0 0 .35rem; }
    .cat-card .cat-q { color: #52525b; margin: 0 0 .4rem; }
    .cat-card .cat-meta { color: #71717a; font-size: .72rem; }
    .ladder {
      display: flex; flex-wrap: wrap; gap: .35rem; align-items: center;
      font-size: .78rem; margin: .35rem 0 .75rem;
    }
    .ladder-step {
      border: 1px solid #d4d4d8; border-radius: .4rem; padding: .3rem .5rem;
      background: #fff; font-weight: 600;
    }
    .ladder-step em { font-style: normal; color: #71717a; font-weight: 500; font-size: .72rem; }
    .nav-group {
      display: inline-flex; flex-wrap: wrap; gap: .3rem; align-items: center;
      margin-right: .55rem; padding-right: .55rem; border-right: 1px solid #e4e4e7;
    }
    .nav-group:last-of-type { border-right: 0; margin-right: 0; padding-right: 0; }
    .nav-group-label {
      font-size: .62rem; font-weight: 800; text-transform: uppercase;
      letter-spacing: .06em; color: #a1a1aa; padding: 0 .15rem;
    }
    .cov-bar {
      height: .55rem; border-radius: 999px; background: #e4e4e7; overflow: hidden;
      margin: .35rem 0 .15rem;
    }
    .cov-bar > i { display: block; height: 100%; background: #059669; }
    .cov-bar.warn > i { background: #d97706; }
    .cov-bar.bad > i { background: #dc2626; }
    .do-dont {
      display: grid; gap: .55rem; grid-template-columns: 1fr;
      margin: .5rem 0 0;
    }
    @media (min-width: 720px) { .do-dont { grid-template-columns: 1fr 1fr; } }
    .do-dont .col {
      border-radius: .5rem; padding: .55rem .7rem; font-size: .78rem; line-height: 1.4;
    }
    .do-dont .do { background: #ecfdf5; border: 1px solid #a7f3d0; color: #065f46; }
    .do-dont .dont { background: #fef2f2; border: 1px solid #fecaca; color: #7f1d1d; }
    .do-dont h4 { margin: 0 0 .35rem; font-size: .8rem; }
    .do-dont ul { margin: 0; padding-left: 1.05rem; }
    .job-cards {
      display: grid; gap: .45rem;
      grid-template-columns: repeat(auto-fill, minmax(11.5rem, 1fr));
    }
    .job-card {
      border: 1px solid #e4e4e7; border-radius: .5rem; padding: .55rem .6rem;
      background: #fafafa; font-size: .78rem;
    }
    .job-card .jid { font-weight: 800; font-size: .72rem; text-transform: uppercase;
      letter-spacing: .03em; color: #4338ca; }
    .job-card .jown { color: #71717a; font-size: .72rem; margin: .15rem 0; }
    .job-card .jq { color: #3f3f46; }
    .nav-rows { display: flex; flex-direction: column; gap: .4rem; }
    .nav-row { display: flex; flex-wrap: wrap; gap: .35rem; align-items: center; }
    .cat-card.clickable { cursor: pointer; transition: border-color .12s, box-shadow .12s; }
    .cat-card.clickable:hover { border-color: #818cf8; box-shadow: 0 0 0 2px #e0e7ff; }
    button.danger { background: #b91c1c; color: #fff; }
    button.danger:hover { background: #991b1b; }
    button.danger:disabled { opacity: .45; cursor: not-allowed; background: #b91c1c; }
    .prog-tools { display: flex; flex-wrap: wrap; gap: .4rem; margin: .5rem 0; }
    .gap-board { margin: 1rem 0 0; }
    .gap-board > .gb-head { margin: 0 0 .5rem; }
    .gap-board > .gb-head h3 { margin: 0 0 .25rem; font-size: .95rem; }
    .gap-class {
      border: 1px solid #e4e4e7; border-radius: .65rem; margin: 0 0 .75rem;
      background: #fff; overflow: hidden;
    }
    .gap-class.featured { border-color: #a5b4fc; box-shadow: 0 0 0 1px #e0e7ff; }
    .gap-class > summary {
      list-style: none; cursor: pointer; padding: .65rem .8rem;
      display: flex; flex-wrap: wrap; gap: .4rem; align-items: center;
      background: #fafafa; font-size: .85rem;
    }
    .gap-class > summary::-webkit-details-marker { display: none; }
    .gap-class[open] > summary { border-bottom: 1px solid #f4f4f5; }
    .gap-class .gc-id { font-family: ui-monospace, monospace; font-weight: 700; color: #3730a3; }
    .gap-class .gc-title { font-weight: 600; }
    .gap-class .gc-body { padding: .65rem .8rem .85rem; }
    .lens-grid {
      display: grid; gap: .55rem;
      grid-template-columns: 1fr;
    }
    @media (min-width: 900px) {
      .lens-grid { grid-template-columns: 1fr 1fr 1fr; }
    }
    .lens-card {
      border: 1px solid #e4e4e7; border-radius: .5rem; padding: .55rem .65rem;
      background: #fafafa; font-size: .78rem; min-height: 6rem;
    }
    .lens-card h4 {
      margin: 0 0 .35rem; font-size: .78rem; display: flex; flex-wrap: wrap;
      gap: .3rem; align-items: center;
    }
    .lens-card .lens-sum { color: #52525b; margin: 0 0 .45rem; line-height: 1.4; }
    .lens-card ul.compact { margin: 0; padding-left: 1rem; max-height: 9rem; overflow: auto; }
    .lens-card ul.compact li { margin: .15rem 0; line-height: 1.35; }
    .lens-card .empty-note { color: #a1a1aa; font-style: italic; }
    .prog-sot li { margin: .2rem 0; font-size: .82rem; }

    /* ── Redesign 11-12: the product's visual language (AGENTS.md "Visual design language").
       Charcoal = primary actions + active navigation · blue = interaction (links, focus) ·
       violet = AI · grey = panels and secondary controls · semantic colours only for real
       exceptions. Type scale 11 / 12 / 13 / 16. Explanations behind one ⓘ. ── */
    :root { --ink:#202124; --ink2:#3f3f46; --mute:#71717a; --line:#e4e4e7; --panel:#fafafa;
            --bg:#f4f4f5; --blue:#2563eb; --violet:#8753e8; --ok:#047857; --bad:#b91c1c; }
    body { background: var(--bg); color: var(--ink); font-size: 13px; }
    /* Sidebar: the house dark navigation (charcoal panel, grey text, an icon per section, the
       active section lifted). Grouped by stage: define · execute · assess. */
    .side { position: fixed; inset: 0 auto 0 0; width: 15rem; background: #18181b; color: #d4d4d8;
            border-right: 1px solid #27272a; display: flex; flex-direction: column;
            padding: .9rem .5rem; box-sizing: border-box; z-index: 30; overflow-y: auto; }
    .side-brand { display: flex; gap: .5rem; align-items: center; padding: 0 .45rem .9rem;
            border-bottom: 1px solid #27272a; margin-bottom: .7rem; }
    .side-brand .brand-mark { margin: 0; width: 1.5rem; height: 1.5rem; }
    .side-name { font-size: 16px; font-weight: 700; letter-spacing: -.01em; color: #fff; }
    .side-sub { font-size: 11px; color: #a1a1aa; }
    .side .muted { color: #a1a1aa; }
    .side .info-dot { background: #27272a; color: #a1a1aa; border-color: #3f3f46; }
    .side a { color: #d4d4d8; }
    .side-nav { display: flex; flex-direction: column; gap: .55rem; flex: 1; }
    .side-group { display: flex; flex-direction: column; gap: 1px; }
    .side-label { font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
            color: #71717a; padding: .45rem .6rem .25rem; }
    .side-nav button { display: flex; gap: .6rem; align-items: flex-start; text-align: left;
            background: transparent; color: #a1a1aa; border: 0; border-radius: .45rem;
            padding: .4rem .6rem; font-size: 13px; font-weight: 500; cursor: pointer; }
    .side-nav button:hover { background: rgba(39,39,42,.6); color: #fff; }
    .side-nav button.active { background: #27272a; color: #fff; }
    .side-nav .nav-icon { width: 16px; height: 16px; flex: none; margin-top: .1rem; fill: none;
            stroke: currentColor; stroke-width: 1.75; stroke-linecap: round; stroke-linejoin: round; }
    .side-nav .nav-text { display: flex; flex-direction: column; min-width: 0; }
    .side-nav .nav-sub { font-size: 11px; font-weight: 400; color: #71717a; line-height: 1.35; margin-top: .05rem; }
    .side-nav button.active .nav-sub, .side-nav button:hover .nav-sub { color: #a1a1aa; }
    .side-tail { border-top: 1px solid #27272a; padding-top: .5rem; margin-top: auto; }
    .side-foot { border-top: 1px solid #27272a; padding: .6rem .4rem 0; margin-top: .6rem; color: #71717a; }
    .side-foot .chrome-bar { font-size: 11px; line-height: 1.4; white-space: normal; color: #71717a;
            background: transparent; border: 0; padding: 0; margin: 0; }
    .side-foot .signed-in { font-size: 11px; margin: .45rem 0 0; color: #a1a1aa; }
    .side-foot .signed-in button { background: none; border: 0; padding: 0; color: #a1a1aa; font: inherit;
      cursor: pointer; text-decoration: underline; }
    .side-foot .status-pill { display: block; margin: .3rem 0 0; padding: 0; font-size: 11px; }
    main { margin-left: 15rem; max-width: 72rem; padding: 1.25rem 1.75rem 3rem; }
    .card { border-radius: .75rem; border-color: var(--line); box-shadow: none; padding: 1rem 1.1rem; }
    .view-title { font-size: 16px; font-weight: 650; margin: 0 0 .25rem;
            display: flex; align-items: center; gap: .4rem; flex-wrap: wrap; }
    .view-lead { font-size: 13px; color: var(--ink2); }
    .view-lead.folded { display: none; }
    .muted { font-size: 12px; color: var(--mute); }
    button { background: var(--ink); border-radius: .45rem; font-size: 12px; padding: .42rem .8rem; }
    button.secondary { background: #fff; color: var(--ink); border: 1px solid #d4d4d8; border-radius: 999px; }
    button.secondary:hover { background: #f4f4f5; }
    a { color: var(--blue); }
    a.map-cta { background: var(--ink); border-color: var(--ink); color: #fff !important;
            border-radius: .45rem; font-size: 12px; }
    a.map-cta:hover { background: #3f3f46; }
    a.map-cta.secondary { background: #fff; color: var(--ink) !important; border: 1px solid #d4d4d8;
            border-radius: 999px; }
    a.map-cta.secondary:hover { background: #f4f4f5; }
    :focus-visible { outline: 2px solid var(--blue); outline-offset: 2px; }
    input, select, textarea { font-size: 12px; border-radius: .45rem; }
    /* One field style for every search and text box: the house field (zinc border, rounded, 13px,
       blue focus ring), not each box's own inline variant. */
    .as-field { display: block; width: 100%; box-sizing: border-box; padding: .5rem .75rem; font-size: 13px;
            line-height: 1.4; color: var(--ink); background: #fff; border: 1px solid #e4e4e7; border-radius: .5rem;
            outline: none; transition: border-color .12s, box-shadow .12s; }
    .as-field::placeholder { color: #a1a1aa; }
    .as-field:hover { border-color: #d4d4d8; }
    .as-field:focus, .as-field:focus-visible { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37,99,235,.15); outline: none; }
    .badge { font-size: 11px; }
    table { font-size: 12px; }
    /* Lists of results read as one list of compact rows, not a stack of cards. */
    #backlogList, #contentReport > details { }
    #backlogList { background: #fff; border: 1px solid var(--line); border-radius: .75rem; overflow: hidden; }
    #backlogList > details.scenario-result { margin: 0; border: 0; border-radius: 0;
            border-bottom: 1px solid var(--line); box-shadow: none; }
    #backlogList > details.scenario-result:last-child { border-bottom: 0; }
    details.scenario-result > summary { padding: .45rem .75rem; font-size: 12px; gap: .45rem; }
    details.scenario-result > summary .muted { font-size: 12px; }
    .patch-banner { background: var(--panel) !important; border: 1px solid var(--line) !important;
            color: var(--ink2) !important; font-size: 11px !important; border-radius: .6rem !important; }
    .patch-banner strong { color: var(--ink) !important; }
    .info-dot { font-family: Georgia, "Times New Roman", serif; font-style: italic; display: inline-flex; align-items: center; justify-content: center; cursor: pointer;
            width: 1.05rem; height: 1.05rem; border-radius: 999px; font-size: 11px; color: var(--mute);
            border: 1px solid #d4d4d8; background: #fff; font-weight: 600; line-height: 1; user-select: none; }
    .info-dot:hover, .info-dot.on { color: var(--ink); border-color: var(--ink); }
    [data-tooltip] { position: relative; }
    [data-tooltip]:hover::after { content: attr(data-tooltip); position: absolute; left: 0; top: 100%;
            margin-top: .35rem; background: var(--ink); color: #fff; font-size: 11px; font-weight: 400;
            line-height: 1.4; padding: .35rem .55rem; border-radius: .4rem; width: max-content;
            max-width: 18rem; white-space: normal; z-index: 50; pointer-events: none; text-align: left; }
    .side-nav [data-tooltip]:hover::after { left: calc(100% + .4rem); top: 0; margin-top: 0; }
    @media (max-width: 760px) {
      .side { position: static; width: auto; border-right: 0; border-bottom: 1px solid var(--line); }
      .side-nav { flex-direction: row; flex-wrap: wrap; }
      main { margin-left: 0; padding: 1rem; }
    }
  </style>
</head>
<body>
  <aside class="side">
    <div class="side-brand">
      <img class="brand-mark" src="/static/favicon.svg" width="22" height="22" alt="" />
      <div>
        <div class="side-name">Conjecture</div>
        <div class="side-sub">Agentic Engineering Assurance
        </div>
      </div>
    </div>
    <nav class="app-nav side-nav" id="appNav" aria-label="Console sections">
__ASSURANCE_NAV__
    </nav>
    <div class="side-foot">
      <span class="status-pill" id="status"></span>
      <form class="signed-in" method="post" action="/logout" id="signedIn" hidden>
        <span id="signedInAs"></span> · <button type="submit">Sign out</button>
      </form>
    </div>
  </aside>
<main>

  <!-- ========== SECURITY SCAN ========== -->
  <section class="app-view" id="view-security" data-view="security">
    <div class="view-title">Security scan</div>
    <p class="muted" style="margin:.25rem 0 .75rem;font-size:.88rem;max-width:52rem">
      Static scan of the host repo for weaknesses: the host's own Semgrep rules (untrusted text in system prompts,
      SQL built from strings, reads by id without a tenant check, error echoes, raw HTML), Bandit, dependency
      CVEs (pip-audit, npm audit, osv-scanner) and secrets in git history (gitleaks). Every row is a
      <strong>candidate</strong>: it is triaged into a finding or a non-finding before anything is fixed.
      No model calls. CLI: <code>__HOST_CMD_SECURITY_SCAN__</code>.
    </p>
    <div class="row" style="gap:.5rem;flex-wrap:wrap;margin-bottom:.75rem;align-items:center">
      <button type="button" id="btnSecRefresh">Refresh</button>
      <button type="button" id="btnSecRun">Run scan</button>
      <span class="muted" id="secStatus" style="font-size:.85rem"></span>
    </div>
    <div style="display:grid;grid-template-columns:16rem 1fr;gap:1rem;align-items:start">
      <div id="secList" style="border:1px solid #e4e4e7;border-radius:10px;max-height:70vh;overflow:auto"></div>
      <div id="secReport" style="min-width:0"></div>
    </div>
  </section>

  <!-- ========== OFFER 2 · ARCHITECTURE AUDIT ========== -->
  <section class="app-view" id="view-architecture-audit" data-view="architecture-audit">
    <!-- A mechanism workspace: criteria, configuration, execution and doctrine are separate tabs;
         prompts and raw payloads are artifacts behind a fold, not the page. -->
    <div class="card" data-testid="audit-workspace">
      <div style="font-size:17px;font-weight:700">Architecture Audit</div>
      <div class="muted" id="auditProvider" style="font-size:13px;margin-top:.1rem">Project plug-in</div>
      <div id="auditHeadStats" data-testid="audit-head" style="display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin:.7rem 0">—</div>
      <div id="auditTabs" style="display:flex;gap:.3rem;flex-wrap:wrap;border-bottom:1px solid #e4e4e7;padding-bottom:.7rem;margin-bottom:.8rem"></div>
      <div data-aapane="overview" data-testid="audit-pane-overview">
        <p class="muted" style="font-size:13px;margin:0 0 .6rem">Assesses a hybrid probabilistic and deterministic multi-agent system against twelve architecture parameters: consistency, resilience, authority, ownership, progressive hardening, exposure, memory, grounding, heterogeneity, observability, time and space, and operational control. Static assessors scan the code without a model; review prompts let a person or a model interrogate the inventory and its evidence. It is a project plug-in: its method is this project&#39;s, not imposed on others.</p>
        <div id="auditOverview">—</div>
      </div>
      <div data-aapane="criteria" data-testid="audit-pane-criteria" style="display:none"><div id="auditCriteria">—</div></div>
      <div data-aapane="configuration" data-testid="audit-pane-configuration" style="display:none">
        <p class="muted" style="font-size:13px;margin:0 0 .5rem">Static assessors need no configuration. The review prompts are versioned; the live one is <code>audit_review</code> v1, the others are planned.</p>
        <div class="row" style="gap:.5rem;flex-wrap:wrap;margin-bottom:.5rem;align-items:center">
          <label class="muted" style="font-size:.8rem" for="auditPromptMode">Prompt</label>
          <select id="auditPromptMode" style="font-size:.85rem;padding:.25rem .4rem;border-radius:.35rem;border:1px solid #d4d4d8">
            <option value="audit_review" selected>audit_review (live)</option>
            <option value="invent">invent (planned)</option>
            <option value="compare">compare (planned)</option>
            <option value="interrogate">interrogate (planned)</option>
          </select>
          <button type="button" class="secondary" id="btnAuditPromptShow" style="font-size:.8rem">Show prompt</button>
        </div>
        <div id="auditPromptMeta" class="card" style="margin-bottom:.5rem;padding:.65rem .85rem;font-size:.82rem">—</div>
        <details style="margin-top:.4rem"><summary style="cursor:pointer;font-size:13px;font-weight:600">System instruction</summary>
          <pre id="auditPromptSystem" style="max-height:14rem;overflow:auto;font-size:.72rem;white-space:pre-wrap;background:#fafafa;border:1px solid #e4e4e7;border-radius:.4rem;padding:.75rem">Loading…</pre></details>
        <details style="margin-top:.4rem"><summary style="cursor:pointer;font-size:13px;font-weight:600">User payload (evidence-bound)</summary>
          <pre id="auditPromptUser" style="max-height:18rem;overflow:auto;font-size:.72rem;white-space:pre-wrap;background:#fafafa;border:1px solid #e4e4e7;border-radius:.4rem;padding:.75rem">Load the full prompt after a run.</pre></details>
        <div id="auditPromptCatalog" class="muted" style="font-size:.78rem;margin:.5rem 0 0">—</div>
      </div>
      <div data-aapane="execution" data-testid="audit-pane-execution" style="display:none">
        <div class="row" style="gap:.5rem;flex-wrap:wrap;margin-bottom:.75rem">
          <button type="button" id="btnAuditRefresh">Load inventory</button>
          <button type="button" id="btnAuditRun">Run the audit</button>
          <button type="button" class="secondary" id="btnAuditDepth">Load full prompt + evidence</button>
        </div>
        <div id="auditSummary" class="card" style="margin-bottom:.75rem;padding:.75rem 1rem">—</div>
        <div class="muted" style="font-size:12px;margin-bottom:.6rem">The latest report is an execution record: <a href="#/evidence-records" data-testid="audit-to-evidence" onclick="window._asEv={src:'audit',sel:''}">view it in Evidence</a>.</div>
        <details><summary style="cursor:pointer;font-size:13px;font-weight:600">Latest run, in full</summary><div id="auditReport">—</div></details>
        <details style="margin-top:.4rem"><summary style="cursor:pointer;font-size:13px;font-weight:600">Inventory: parameters and concepts</summary><div id="auditInventory">—</div></details>
      </div>
      <div data-aapane="doctrine" data-testid="audit-pane-doctrine" style="display:none">
        <p class="muted" style="font-size:13px;margin:0 0 .5rem">Reference models the audit uses (memory layers, observability layers). Not scores: a shared picture for people and model review.</p>
        <div id="auditDoctrine" style="font-size:.82rem">—</div>
      </div>
    </div>
  </section>

  <!-- The legacy "System map" page is retired: its surface map moved to
       Coverage, its programs to Assurance Mechanisms → Programs, its method loop to Knowledge → Method,
       its open work to Findings → Assurance gaps, its counters to Posture. -->

  <!-- ========== PROGRAM DETAIL (Laundry / Antipatterns / Voice / Purity / Surface) ========== -->
  <section class="app-view" id="view-program" data-view="program">
  <div class="card">
    <div class="view-title" id="progTitle">Program</div>
    <p class="view-lead" id="progLead"></p>
    <div class="patch-banner" id="progPatch" style="display:none"></div>
    <div id="progBody"></div>
  </div>
  </section>

  <!-- ========== FAILURE MODES ========== -->
  <section class="app-view" id="view-laws" data-view="laws">
  <div class="card">
    <div class="view-title">Failure modes · named burns we track</div>
    <p class="view-lead">
      One row = one <strong>failure mode</strong> (shared registry id).
      Categories (Authority, Voice, …) are how you <em>enter</em> the problem;
      this table is the full book of modes. Each mode links to
      <strong>incidents</strong>, <strong>mitigations</strong> (ratchets), and
      <strong>observation</strong> (still red on surfaces?).
      Source: <span class="mono">failure-mode-registry.yaml</span>.
    </p>
    <p class="view-lead muted" style="margin:.35rem 0 .5rem">
      <strong>How to read a row (simple):</strong>
      <em>named?</em> = mode is in the book ·
      <em>mitigations</em> = code ratchets ·
      <em>observe</em> = battery on that law ·
      <em>proven on surfaces / still open</em> = how widely the mitigation is path-proven
      (not “product broken %”).
      Named/sealed in the book does <strong>not</strong> mean every product surface is proven.
    </p>
    <p class="view-lead muted" style="margin:0 0 .35rem">
      <strong>Category</strong> = how you enter the problem (authority, laundry, antipattern, voice, purity, memory).
      A mode can have several. <strong>Slice</strong> = where it breaks in the control plane (ownership, delivery, …).
    </p>
    <div id="lawsCategoryPills" class="row" style="margin:0 0 .4rem;gap:.35rem"></div>
    <div id="lawsPlanePills" class="row" style="margin:0 0 .55rem;gap:.35rem"></div>
    <div class="filter-row">
      <input type="search" id="lawsQ" placeholder="search mode id / name / category / incident…" style="min-width:12rem" />
      <select id="lawsCategory" title="Quality category (authority / laundry / …)">
        <option value="">all categories</option>
        <option value="authority">authority</option>
        <option value="laundry">laundry</option>
        <option value="antipattern">antipattern</option>
        <option value="voice">voice</option>
        <option value="purity">purity</option>
        <option value="memory">memory</option>
      </select>
      <select id="lawsPlane" title="Control-plane slice — not category">
        <option value="">all slices</option>
        <option value="memory">memory</option>
        <option value="ownership">ownership</option>
        <option value="delivery">delivery</option>
        <option value="packaging">packaging</option>
        <option value="cognition">cognition</option>
        <option value="substrate">substrate</option>
        <option value="authoring">authoring</option>
      </select>
      <select id="lawsLife" title="Is the mode named/sealed in the registry book?">
        <option value="">all named states</option>
        <option value="sealed">named+unit sealed</option>
        <option value="named">named</option>
        <option value="partial">partial</option>
        <option value="open">open</option>
      </select>
      <select id="lawsHealth" title="Observation battery for this mode">
        <option value="">all observe status</option>
        <option value="fail">observe fail</option>
        <option value="gap">gap</option>
        <option value="thin">thin</option>
        <option value="pass">observe✓</option>
        <option value="ok">join only</option>
      </select>
      <label style="font-size:.85rem"><input type="checkbox" id="lawsSoakOnly" /> needs soak</label>
      <label style="font-size:.85rem"><input type="checkbox" id="lawsSurfaceRed" /> still open on surfaces</label>
      <button type="button" class="secondary" id="btnLawsShowAll">Show all</button>
      <button type="button" class="secondary" id="btnLawsReload">Reload</button>
      <span class="muted mono" id="lawsMeta"></span>
    </div>
    <div style="overflow:auto;max-height:min(70vh, 40rem)">
      <table class="mode-table" id="lawsTable">
        <thead>
          <tr>
            <th title="Failure mode id (registry)">failure mode</th>
            <th data-tooltip="Where the failure mode comes from: this project's own registry, or a pack that ships with Conjecture. A mode of your own that a pack also carries says so.">source</th>
            <th data-tooltip="The quality programs that track this failure mode: authority, laundry, anti-patterns, product voice, purity, memory. Separate from its domain and family (Knowledge → Risks and failure modes).">programs</th>
            <th title="Where in the control plane it breaks — not category">slice</th>
            <th title="In the book: named / unit sealed — not surface-wide proven">named?</th>
            <th title="Honest: unit-only / surface_proven / overclaim">honest status</th>
            <th title="Observation battery for this mode">observe</th>
            <th title="% of product surfaces with any proof for this mode">proven on surfaces</th>
            <th title="Surfaces still without path-faithful proof">still open</th>
            <th title="Multi-turn soak still wanted">soak</th>
            <th title="Matrix cells for this mode">matrix</th>
            <th title="Seek transition edges">edges</th>
            <th title="Code mitigations (ratchets)">mitigations</th>
            <th></th>
          </tr>
        </thead>
        <tbody id="lawsBody"></tbody>
      </table>
    </div>
  </div>
  <div class="card" id="lawDetailCard" style="display:none">
    <div class="row" style="justify-content:space-between">
      <strong id="lawDetailTitle">Mode</strong>
      <a class="deep-link" id="lawDetailSeekLink" href="#/seek">Seek</a>
    </div>
    <div id="lawDetailBody" class="muted" style="margin-top:.5rem"></div>
  </div>
  </section>

  <!-- ========== HOW WE RUN (techniques map) ========== -->
  <section class="app-view" id="view-techniques" data-view="techniques">
  <div class="card">
    <div class="view-title">How we run · proof techniques</div>
    <p class="view-lead">
      One place for <strong>static</strong> vs <strong>dynamic</strong> proof and
      <strong>how a run starts</strong> for each quality program.
      The multi-turn harness (portable package) implements path-faithful freezes;
      it is one tool under <em>Multi-turn proof</em> — not a second law book.
    </p>
  </div>
  <div class="card">
    <div class="view-title" style="font-size:.95rem">Two technique families</div>
    <div class="job-cards" style="margin-top:.5rem">
      <div class="job-card">
        <div class="jid">Static</div>
        <div class="jown">Code / inventory — no product chat turn required</div>
        <div class="jq">
          <strong>Ratchets</strong> — contracts + pytest (fail closed without soak).<br/>
          <strong>Daily FM seek</strong> — known ratchets + path sketch + optional LLM code hunt from the law.<br/>
          <strong>Coverage board</strong> — surface × FM cells (empty = red debt).<br/>
          <strong>Coverage battery join/ratchet</strong> — registry ↔ matrix ↔ files exist / pytest batch.
        </div>
      </div>
      <div class="job-card">
        <div class="jid">Dynamic</div>
        <div class="jown">Multi-turn path — chat looks fine while ledger may burn</div>
        <div class="jq">
          <strong>Transition edges</strong> — surface × SoR × finite act catalog.<br/>
          <strong>Author → Runner → Verdict</strong> — scenarios / freezes (geometry stub or host HTTP).<br/>
          <strong>Coverage battery scripts + live</strong> — freeze scripts + live SoR audit.<br/>
          <strong>Matrix neighbors</strong> — finite expansion core + neighbor cells.
        </div>
      </div>
    </div>
  </div>
  <div class="card">
    <div class="view-title" style="font-size:.95rem">Initiate runs by quality program</div>
    <p class="muted" style="font-size:.85rem;margin:0 0 .65rem">
      Classification programs name failure modes; <strong>Coverage</strong> is the runtime proof program that schedules static + dynamic work.
    </p>
    <div style="overflow:auto">
      <table class="mode-table">
        <thead>
          <tr>
            <th>Program</th>
            <th>Static entry</th>
            <th>Dynamic entry</th>
            <th>Console</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Authority</strong><br/><span class="muted">CAQ FM slugs</span></td>
            <td class="mono" style="font-size:.72rem">registry ratchets · daily_seek --registry-id … · surface×FM column</td>
            <td class="mono" style="font-size:.72rem">matrix cell · freeze script · Author residual · Runner host</td>
            <td><a class="deep-link" href="#/laws">Failure modes</a> · <a class="deep-link" href="#/program/cognitive_authority">Authority</a></td>
          </tr>
          <tr>
            <td><strong>Antipatterns</strong><br/><span class="muted">A1–A19</span></td>
            <td class="mono" style="font-size:.72rem">structural contracts · pre_decide · failsoft · antipattern ratchets</td>
            <td class="mono" style="font-size:.72rem">only when mapped CAQ FM needs soak (via Authority path)</td>
            <td><a class="deep-link" href="#/program/construction_antipattern">Antipatterns</a></td>
          </tr>
          <tr>
            <td><strong>Laundry</strong><br/><span class="muted">regex · if-else · phrase · A17–19</span></td>
            <td class="mono" style="font-size:.72rem">caq8 · no-vocabulary · failsoft · pre_decide tables</td>
            <td class="mono" style="font-size:.72rem">rare — laundry is construction; prove via unit + related FM soak</td>
            <td><a class="deep-link" href="#/program/code_poison_laundry">Laundry</a></td>
          </tr>
          <tr>
            <td><strong>Voice</strong><br/><span class="muted">DT / packaging</span></td>
            <td class="mono" style="font-size:.72rem">content_block · failsoft packaging · FE chip seals</td>
            <td class="mono" style="font-size:.72rem">path freezes that assert blocks/chips on open leaf</td>
            <td><a class="deep-link" href="#/program/product_voice">Voice</a></td>
          </tr>
          <tr>
            <td><strong>Purity</strong><br/><span class="muted">seal grade</span></td>
            <td class="mono" style="font-size:.72rem">scoreboard sweep tests · known_gap inventory</td>
            <td class="mono" style="font-size:.72rem">re-burn soaks pointed from purity rows</td>
            <td><a class="deep-link" href="#/program/purity_scoreboard">Purity</a></td>
          </tr>
          <tr>
            <td><strong>Coverage</strong><br/><span class="badge partial">runtime proof</span></td>
            <td class="mono" style="font-size:.72rem">surface_coverage · daily_seek --quick · law_seek join/ratchet</td>
            <td class="mono" style="font-size:.72rem">law_seek scripts/live · Author → Runner → Verdict · seek edges</td>
            <td><a class="deep-link" href="#/seek">Observe</a> · <a class="deep-link" href="#/program/surface_law_coverage">Where unproven</a> · <a class="deep-link" href="/surface-map" target="_blank" rel="noopener">Heat map ↗</a></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
  <div class="card">
    <div class="view-title" style="font-size:.95rem">CLI cheat sheet (host monorepo)</div>
    <pre class="stack-box" style="margin:0"># Static — everyday
python -m __HOST_QUALITY__ daily_seek --quick
python -m __HOST_QUALITY__ surface_coverage

# Coverage battery (static join + optional dynamic scripts/live)
python -m __HOST_QUALITY__ law_seek --quick
python -m __HOST_QUALITY__ law_seek --live --quick

# Dynamic multi-turn (Author → Runner)
python -m __HOST_QUALITY__ candidates --write --limit 30
# then Console: Author → select → Runner (geometry stub | host HTTP) → Verdict

# One FM static + optional LLM code hunt (Conjecture invent LLM env — not platform library)
python -m __HOST_QUALITY__ daily_seek --registry-id owner_steal --llm</pre>
    <p class="muted" style="margin:.65rem 0 0;font-size:.82rem">
      Artifacts: <span class="mono">artifacts/fm_daily_seek/</span> ·
      <span class="mono">artifacts/law_seek/</span> ·
      <span class="mono">artifacts/surface_coverage/</span> ·
      candidate evidence under the portable package.
    </p>
  </div>
  </section>

  <!-- ========== SEEK (law_seek battery) ========== -->
  <section class="app-view" id="view-seek" data-view="seek">
  <div class="card">
    <div class="view-title">Observe · evidence battery (law_seek)</div>
    <p class="view-lead" style="margin:0 0 .5rem;font-size:.88rem">
      After mitigations are in code, run observation here: joins, ratchets, multi-turn scripts,
      and live SoR. Failures mean “still seeing the burn,” not a new failure-mode taxonomy.
    </p>
    <p class="view-lead">
      <strong>Crawl coverage + live SoR</strong> — not a second law book.
      Join integrity · registry ratchets · transition edges · Conjecture scripts · optional live ledger.
      Artifacts: <span class="mono">the quality extension's artifact directory</span> (MD export, not primary UX).
    </p>
    <div class="run-bar">
      <div class="row">
        <button type="button" id="btnSeekRunQuick">Run quick</button>
        <button type="button" class="secondary" id="btnSeekRunFull">Run full</button>
        <button type="button" class="secondary" id="btnSeekRunLive">Run quick + live</button>
        <button type="button" class="danger" id="btnSeekStop" disabled title="Stop the in-flight Coverage battery">Stop</button>
        <button type="button" class="secondary" id="btnSeekReload">Load latest</button>
        <label style="font-size:.85rem"><input type="checkbox" id="seekSkipScripts" /> skip scripts</label>
        <span class="muted mono" id="seekRunStatus"></span>
      </div>
      <p class="muted" style="margin:.45rem 0 0;font-size:.78rem">
        While running: use <strong>Stop</strong> (cancels between phases). Status shows
        <span class="mono">running…</span> until finish or stop.
      </p>
    </div>
    <div class="stat-cards" id="seekStats"></div>
    <p class="muted mono" id="seekMeta" style="font-size:.8rem;margin:0 0 .75rem"></p>
  </div>
  <div class="card">
    <strong>Mode board</strong>
    <p class="muted" style="font-size:.82rem;margin:.25rem 0 .5rem">
      Same table as <span class="mono">latest.md</span> — click registry_id → Laws.
    </p>
    <div style="overflow:auto;max-height:16rem">
      <table class="mode-table">
        <thead>
          <tr>
            <th>Failure mode</th>
            <th>lifecycle</th>
            <th>soak</th>
            <th>matrix</th>
            <th>edges</th>
            <th>ratchets</th>
          </tr>
        </thead>
        <tbody id="seekModeBody"></tbody>
      </table>
    </div>
  </div>
  <div class="card">
    <div class="filter-row">
      <strong>Checks by layer</strong>
      <select id="seekLayer">
        <option value="">all layers</option>
        <option value="join">join</option>
        <option value="ratchet">ratchet</option>
        <option value="seek">seek</option>
        <option value="script">script</option>
        <option value="live">live</option>
      </select>
      <select id="seekStatus">
        <option value="">all status</option>
        <option value="fail">fail</option>
        <option value="error">error</option>
        <option value="pass">pass</option>
        <option value="skip">skip</option>
      </select>
      <input type="search" id="seekQ" placeholder="filter check_id / registry…" style="min-width:10rem" />
    </div>
    <div id="seekChecks"></div>
  </div>
  <div class="card">
    <strong>Open work queue</strong>
    <div id="seekOpenWork" class="muted" style="margin-top:.5rem">—</div>
  </div>
  <div class="card" id="seekLiveCard" style="display:none">
    <strong>Live ledger hits</strong>
    <div id="seekLiveHits" class="muted" style="margin-top:.5rem">—</div>
  </div>
  <details class="help-block">
    <summary style="cursor:pointer;font-weight:600">Markdown export (latest.md)</summary>
    <pre id="seekMarkdown" style="max-height:14rem"></pre>
  </details>
  </section>

  <!-- ========== CANDIDATES ========== -->
  <section class="app-view" id="view-candidates" data-view="candidates">
  <div class="card" id="candidatesCard">
    <div class="row" style="justify-content:space-between">
      <div>
        <div class="view-title">Candidates</div>
        <p class="view-lead" style="margin:0">
          Browse invent / expand / residual scenarios. Select rows →
          <strong>Runner</strong> executes · results enqueue to
          <strong>Verdict</strong> (session review backlog).
        </p>
      </div>
      <span class="muted mono" id="candMeta"></span>
    </div>
    <p class="pipe-caption">Console path — Candidates → Runner → Verdict</p>
    <div class="pipe" id="discoveryPipe" role="list" aria-label="Console path">
      <span class="pipe-stage current" role="listitem" title="invent / expand YAML">● Candidates</span>
      <span class="pipe-arrow" aria-hidden>→</span>
      <span class="pipe-stage upcoming" role="listitem" title="geometry or host HTTP">○ Runner</span>
      <span class="pipe-arrow" aria-hidden>→</span>
      <span class="pipe-stage upcoming" role="listitem" title="session review backlog">○ Verdict</span>
      <span class="pipe-arrow" aria-hidden>→</span>
      <span class="pipe-stage upcoming" role="listitem" title="CI golden">○ Sealed</span>
    </div>
    <p class="muted" style="margin:0 0 1rem; font-size:.85rem">
      Concepts under <strong>Help</strong>: taxonomy · harness plugs · agentic pipeline.
      After a run, open <strong>Verdict</strong> for session review (<span class="mono">review conjecture backlog</span>).
    </p>
    <div id="candTaxonomy" class="muted" style="margin:0 0 .75rem; font-size:.9rem"></div>
    <div id="candInventRun" class="muted" style="margin:0 0 .75rem; display:none"></div>
    <div class="row" style="margin-bottom:.75rem">
      <select id="candSeal" title="seal status">
        <option value="">all seals</option>
        <option value="open">open</option>
        <option value="partial">partial</option>
        <option value="regression_check">regression_check</option>
      </select>
      <select id="candPri" title="priority">
        <option value="">all priority</option>
        <option value="high">high</option>
        <option value="medium">medium</option>
        <option value="low">low</option>
      </select>
      <select id="candSrc" title="family / source">
        <option value="">all families</option>
        <option value="invention">Invention only</option>
        <option value="expansion">Expansion only</option>
        <option value="incident">Incident seeds</option>
        <option value="sole_continue_x_foreign">expand (sole×foreign)</option>
        <option value="matrix_queue">matrix</option>
        <option value="residual_heuristic">residual</option>
        <option value="host_incident">incident source</option>
      </select>
      <input type="search" id="candQ" placeholder="filter id / failure class…" style="min-width:10rem" />
      <button type="button" class="secondary" id="btnCandReload">Reload</button>
      <button type="button" class="secondary" id="btnGoRunFromList">Run selected →</button>
    </div>
    <div id="candList" class="muted">Loading candidates…</div>
    <div id="candDetail" style="display:none; margin-top:1rem">
      <div class="row" style="justify-content:space-between; margin-bottom:.5rem">
        <div>
          <a href="#/candidates" class="muted" id="candBack" style="text-decoration:none">← all candidates</a>
          <div class="row" style="margin-top:.35rem">
            <strong id="candDetailTitle">—</strong>
            <span class="badge" id="candDetailSeal"></span>
          </div>
          <p class="muted mono" id="candDetailPath" style="margin:.25rem 0"></p>
        </div>
      </div>
      <div class="row" id="candTabs" style="margin-bottom:.75rem">
        <button type="button" class="secondary cand-tab" data-tab="trajectory">Trajectory</button>
        <button type="button" class="secondary cand-tab" data-tab="scenario">Scenario</button>
        <button type="button" class="secondary cand-tab" data-tab="script">Script</button>
        <button type="button" class="secondary cand-tab" data-tab="evidence">Evidence</button>
      </div>
      <div class="row" id="candDeepLinks" style="margin-bottom:.75rem"></div>
      <div class="row" style="margin-bottom:.75rem">
        <button type="button" id="btnCandRun">Run (geometry hold)</button>
        <button type="button" class="secondary" id="btnCandSteal">Run planted steal</button>
        <button type="button" class="secondary" id="btnCandRunHost">Run (host HTTP)</button>
        <button type="button" class="secondary" id="btnCandFindings">Author findings</button>
        <button type="button" class="secondary" id="btnOpenInRunTab">Open in Runner</button>
        <button type="button" class="secondary" id="btnOpenVerdict">Open Verdict</button>
        <span class="muted" style="font-size:.8rem">Evidence under <span class="mono">evidence/&lt;id&gt;/</span>. Geometry = stub; Host = product Act · Verdict = backlog review.</span>
      </div>
      <div id="candPanelTrajectory" class="cand-panel"></div>
      <div id="candPanelScenario" class="cand-panel" style="display:none"></div>
      <div id="candPanelScript" class="cand-panel" style="display:none"></div>
      <div id="candPanelEvidence" class="cand-panel" style="display:none"></div>
    </div>
  </div>
  </section>

  <!-- ========== RUNNER ========== -->
  <section class="app-view" id="view-run" data-view="run">
  <div class="card">
    <div class="view-title">Runner · multi-turn execute</div>
    <p class="view-lead" style="margin-bottom:.5rem">
      <strong>Dynamic</strong> technique only: execute authored scenarios
      (geometry stub or host product). Full map of static vs dynamic:
      <a class="deep-link" href="#/techniques">How we run</a>.
      Each finished run enqueues a <strong>Verdict</strong> item for session review.
    </p>
    <ol class="view-lead muted" style="margin:0 0 1rem; padding-left:1.25rem">
      <li><strong>Candidates</strong> — tick rows (or filter → Select all visible).</li>
      <li><strong>Runner</strong> — Selected only · adapter · <strong>Run batch</strong>.</li>
      <li><strong>Verdict</strong> — session agent classifies · suggests fixes · <code>fix</code> closes with patch.</li>
    </ol>
    <p class="view-lead muted" style="margin:0 0 .75rem">
      One scenario: open it on Candidates → <strong>Run (host HTTP)</strong> on the detail page.
    </p>
    <div class="row" style="margin-bottom:.75rem">
      <span class="muted mono" id="hostRunnerMeta">checking host driver…</span>
    </div>
    <div class="run-bar" id="candRunBar">
      <div class="row" style="margin-bottom:.5rem">
        <label><input type="radio" name="candSelMode" value="ids" id="candSelModeIds" checked /> Selected only</label>
        <label><input type="radio" name="candSelMode" value="all" id="candSelModeAll" /> All (filtered on Candidates)</label>
        <button type="button" class="secondary" id="btnCandSelectVisible" style="padding:.35rem .65rem">Select all visible</button>
        <button type="button" class="secondary" id="btnCandClearSel" style="padding:.35rem .65rem">Clear selection</button>
        <span class="muted" id="candSelCount" style="font-size:.8rem"></span>
      </div>
      <div id="runSelectedList" class="muted mono" style="font-size:.78rem; margin:0 0 .65rem; max-height:6rem; overflow:auto; border:1px solid #e4e4e7; border-radius:.4rem; padding:.5rem; background:#fff">
        No scenarios selected — go to Candidates and tick checkboxes.
      </div>
      <div class="row">
        <label>Adapter
          <select id="candAdapter" title="adapter">
            <option value="geometry">Geometry hold (stub — no product API)</option>
            <option value="host">Host HTTP (product E2E · burns LLM quota)</option>
          </select>
        </label>
        <label id="candStealLabel" style="display:none">
          <input type="checkbox" id="candBatchSteal" /> planted steal
        </label>
        <button type="button" id="btnCandBatchRun">Run batch</button>
        <button type="button" class="secondary" id="btnRunFailedOnly" style="display:none">Re-run last failures</button>
        <button type="button" class="secondary" id="btnGoCandidatesFromRun">← Candidates</button>
      </div>
      <p class="muted" style="margin:.5rem 0 0; font-size:.8rem">
        Host uses <span class="mono">CONJECTURE_HOST_EMAIL</span> /
        <span class="mono">CONJECTURE_HOST_BASE_URL</span> (env only — never baked into the package).
        Product LLM hourly caps often 429 large Host batches — run a few at a time, or use Geometry for stub checks.
      </p>
    </div>
    <div id="candBatchReport" class="report-card" style="display:none"></div>
    <div id="runSelectedHint" class="muted" style="margin-top:.75rem"></div>
  </div>
  </section>

  <!-- ========== VERDICT (session review queue = backlog in practice) ========== -->
  <section class="app-view" id="view-backlog" data-view="backlog">
  <div class="card">
    <div class="row" style="justify-content:space-between;align-items:flex-start">
      <div>
        <div class="view-title">Verdict</div>
        <p class="view-lead" style="margin:0">
          <strong>The practical backlog.</strong> After <strong>Runner</strong> finishes, each scenario
          lands here for the <strong>session agent</strong>
          (label: <span class="mono">__SESSION_AGENT_LABEL__</span> via
          <span class="mono">CONJECTURE_SESSION_AGENT_LABEL</span>).
          Classify <span class="mono">conjecture_caught</span> vs
          <span class="mono">product_bug</span> (or rate_limit / infra), write findings tables,
          then <strong>fix</strong> to close with a documented patch.
        </p>
      </div>
      <button type="button" class="secondary" id="btnBacklogRefresh">Refresh</button>
    </div>
    <p class="view-lead muted" style="margin:.5rem 0 0">
      Pipeline: <strong>Candidates</strong> → <strong>Runner</strong> → <strong>Verdict</strong>.
      Session commands: <strong>review conjecture backlog</strong> → <strong>fix</strong>
      (open items close; patch documented on the closed item).
    </p>
    <p class="muted mono" id="backlogMeta" style="margin:.5rem 0 0;font-size:.78rem"></p>
  </div>
  <div id="backlogList" class="muted">Loading backlog…</div>
  <div id="backlogDetail" style="display:none" class="card"></div>
  </section>

  <!-- ========== CONTENT (content evaluation) ========== -->
  <section class="app-view" id="view-content" data-view="content">
  <div class="card">
    <div class="row" style="justify-content:space-between;align-items:flex-start">
      <div>
        <div class="view-title">Model evals</div>
        <p class="view-lead" style="margin:0">
          <strong>A case file scored against one model.</strong> Every suite shows each case: the question,
          the expected answer, what the model said, and the failure modes the case guards. A miss
          <strong>re-burns</strong> those modes. Content suites (the glossary) also go stage by stage:
          <strong>retrieve</strong> and <strong>select</strong> are graded by code, and the
          <strong>answer</strong>, when a run includes it, is graded by DeepEval. Each report says which
          graders took part, which model was asked for and which one answered, and whether it was published
          to MLflow. The report is the result; MLflow, when used, receives a copy for comparing runs.
        </p>
      </div>
      <button type="button" class="secondary" id="btnContentRefresh">Refresh</button>
    </div>
    <p class="muted mono" id="contentMeta" style="margin:.5rem 0 0;font-size:.78rem"></p>
    <p class="view-lead muted" style="margin:.5rem 0 0">
      Runs are started from the command line with a stated model-call budget; this view only reads their reports.
    </p>
  </div>
  <div class="row" style="gap:1rem;align-items:flex-start">
    <div id="contentRuns" style="flex:0 0 19rem" class="muted">Loading reports…</div>
    <div id="contentReport" style="flex:1;min-width:0"></div>
  </div>
  </section>

  <!-- ========== JOURNEYS ========== -->
  <section class="app-view" id="view-journeys" data-view="journeys">
  <div class="card">
    <div class="row" style="justify-content:space-between;align-items:flex-start">
      <div>
        <div class="view-title">Journeys</div>
        <p class="view-lead" style="margin:0">
          <strong>Use-case journeys, step by step.</strong> Each journey is a file of ordered steps: who acts,
          on what surface, which maneuver, and what must hold. Each run keeps its result for every step.
        </p>
      </div>
      <button type="button" class="secondary" id="btnJourneysRefresh">Refresh</button>
    </div>
    <p class="muted mono" id="journeysMeta" style="margin:.5rem 0 0;font-size:.78rem"></p>
    <p class="view-lead muted" style="margin:.5rem 0 0">
      Runs are started from the command line with a stated model-call budget; this view only reads them.
    </p>
  </div>
  <div class="card" id="storageCard">
    <div class="row" style="justify-content:space-between;align-items:center">
      <div><strong>Storage</strong> <span class="muted" id="storageLine">…</span></div>
      <button type="button" class="secondary" id="btnStorageToggle" data-testid="storage-toggle">Clean up…</button>
    </div>
    <div id="storagePanel" style="display:none;margin-top:.6rem;font-size:.85rem">
      <div class="row" style="gap:1rem;align-items:center;flex-wrap:wrap">
        <label><input type="radio" name="cuRule" value="keep" checked> Keep the newest
          <input type="number" id="cuKeep" value="5" min="0" style="width:4rem"> runs of each journey</label>
        <label><input type="radio" name="cuRule" value="age"> Delete runs older than
          <input type="number" id="cuDays" value="30" min="0" style="width:4rem"> days</label>
        <label><input type="radio" name="cuRule" value="all"> Delete everything</label>
        <label><input type="checkbox" id="cuReports" checked> Content reports too</label>
      </div>
      <div class="row" style="gap:.5rem;margin-top:.6rem;align-items:center">
        <button type="button" class="secondary" id="btnStorageCleanupPreview" data-testid="storage-cleanup-preview">Preview</button>
        <button type="button" id="btnStorageCleanupDelete" disabled>Delete</button>
        <span class="muted" id="cleanupResult" data-testid="storage-cleanup-result"></span>
      </div>
    </div>
  </div>
  <div class="row" style="gap:1rem;align-items:flex-start">
    <div id="journeyList" style="flex:0 0 22rem" class="muted">Loading journeys…</div>
    <div id="journeyDetail" style="flex:1;min-width:0"></div>
  </div>
  </section>

  <!-- ========== ADMIN ========== -->
  <section class="app-view" id="view-admin" data-view="admin">
  <div class="card">
    <div class="row" style="justify-content:space-between; align-items:flex-start">
      <div>
        <div class="view-title">Admin</div>
        <p class="view-lead" style="margin:0">
          Environment settings, test account, LLM endpoints, host driver, and conversation cleanup.
          Secrets are never shown in full — only set / masked preview.
        </p>
      </div>
      <button type="button" class="secondary" id="btnAdminRefresh">Refresh</button>
    </div>
    <ul class="warn-list" id="adminWarnings" style="display:none"></ul>
  </div>

  <!-- Where each value comes from: the environment variable that set it, the project file, or the default. -->
  <div class="card" data-testid="value-sources">
    <strong>Where each value comes from</strong>
    <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">Each setting names its source: an environment variable on the console's process (in a Docker setup, the service's environment in the compose file), the project file's host block, or the code default. A secret shows only whether it is set.</p>
    <table id="adminSourcesTable" style="width:100%;font-size:12px;border-collapse:collapse"><tbody><tr><td class="muted">Loading…</td></tr></tbody></table>
  </div>

  <div class="admin-grid">
    <div class="card">
      <strong>Test account (host E2E)</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">Product runs and cleanup use this tenant account — not superadmin by default.</p>
      <table class="kv" id="adminAccountTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Host driver</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">The declared host driver (host.driver) · product APIs only.</p>
      <table class="kv" id="adminHostTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Invent LLM</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">Scenario / geometry invent proposals.</p>
      <table class="kv" id="adminInventTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Findings reviewer</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">
        Who writes post-run verdicts. Default: <strong>session</strong> —
        coding agent + monorepo + Verdict (backlog) handoff.
      </p>
      <table class="kv" id="adminReviewerTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Remote findings LLM</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">
        Optional. Only when <span class="mono">CONJECTURE_FINDINGS_REVIEWER=openai</span>.
        Idle under default session mode.
      </p>
      <table class="kv" id="adminFindingsTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Candidates directory</strong>
      <table class="kv" id="adminCandTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card">
      <strong>Console process</strong>
      <table class="kv" id="adminConsoleTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
    </div>
    <div class="card" style="grid-column: 1 / -1">
      <div class="row" style="justify-content:space-between;align-items:center">
        <div>
          <strong>Runner log</strong>
          <p class="muted" style="margin:.25rem 0 0;font-size:.82rem">
            In-process ring buffer (stderr also). Env:
            <span class="mono">CONJECTURE_LOG_LEVEL</span> ·
            <span class="mono">CONJECTURE_LOG_JSON=1</span>
          </p>
        </div>
        <button type="button" class="secondary" id="btnRunnerLogRefresh">Refresh log</button>
      </div>
      <pre id="adminRunnerLog" class="muted" style="margin:.65rem 0 0;max-height:14rem;font-size:.72rem;background:#fafafa;color:#18181b;border:1px solid #e4e4e7;padding:.65rem;border-radius:.4rem;overflow:auto">No events yet — run a candidate.</pre>
    </div>
    <div class="card" style="grid-column: 1 / -1">
      <strong id="adminLimitsTitle">Rate limits on the system under test</strong>
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem" id="adminLimitsLead">
        Portable categories (login · chat · LLM burst/hour · thread create · empty shells).
        Product-specific knobs are filled by host SPI when available.
        GeometryHold never calls product chat/login.
      </p>
      <table class="kv" id="adminLimitsTable"><tbody>
        <tr><th>Loading…</th><td></td></tr>
      </tbody></table>
      <p class="muted" style="margin:.5rem 0 0; font-size:.8rem" id="adminLimitsHint"></p>
    </div>
  </div>

  <div class="card">
    <strong>Conversation cleanup</strong>
    <p class="view-lead" style="margin:.35rem 0 .75rem">
      Archive Conjecture-owned product threads for the test account
      (<span class="mono">cbr-*</span> / <span class="mono">conjecture*</span>).
      Soft-delete via product API — not SQL. Does not touch real demo chats.
    </p>
    <div class="row">
      <button type="button" class="secondary" id="btnConversationCleanupPreview">Preview cleanup</button>
      <button type="button" id="btnConversationCleanupRun">Clean up Conjecture runs</button>
      <label title="Only archive threads with 0 messages">
        <input type="checkbox" id="cleanupEmptyOnly" checked /> empty shells only
      </label>
    </div>
    <p class="muted mono" id="adminCleanupMeta" style="margin:.5rem 0 0; font-size:.78rem"></p>
    <div id="candCleanupReport" class="report-card" style="display:none"></div>
  </div>
  </section>

  <!-- ========== HELP ========== -->
  <section class="app-view" id="view-help" data-view="help">
  <div class="card" data-testid="help-guide">
    <div class="view-title">Help</div>
    <p class="view-lead" style="margin:0">The console reads one project: its <span class="mono">conjecture.yaml</span>, the knowledge it adopts, and the evidence recorded against it. The files in Git are the authority; the console shows them and records what people decide.</p>
  </div>
  <div class="card">
    <strong>Where things are</strong>
    <table style="margin-top:.4rem;font-size:13px">
      <tr><td><strong>Posture</strong></td><td>The current standing, computed. Nothing here is authored.</td></tr>
      <tr><td><strong>Context</strong></td><td>The system being assessed: its profile, map, product surfaces, stack and engineering constitution, the knowledge it adopts, and proposals waiting for a decision.</td></tr>
      <tr><td><strong>Knowledge</strong></td><td>The ontology, the body of knowledge (principles, laws, failure modes, anti-patterns, controls, checks) and the packs that compose it.</td></tr>
      <tr><td><strong>Assurance Plan</strong></td><td>What must be established: the knowledge selected, the obligations that apply, the policy evidence is judged by, the planned checks and the confirmed baseline.</td></tr>
      <tr><td><strong>Assurance Mechanisms</strong></td><td>The means by which assurance is established: architecture audit, security analysis, behavioural verification, evaluations, regression tests and journeys.</td></tr>
      <tr><td><strong>Evidence</strong></td><td>What has been observed: run records and incidents.</td></tr>
      <tr><td><strong>Findings</strong></td><td>Findings, verdicts, assurance gaps and remediation.</td></tr>
      <tr><td><strong>Coverage</strong></td><td>What is established, what is not, and the residual risk.</td></tr>
      <tr><td><strong>Settings</strong></td><td>Projects, registry sources, integrations, agent access (MCP) and the console's configuration.</td></tr>
    </table>
  </div>
  <div class="card">
    <strong>Common tasks</strong>
    <ul style="font-size:13px;margin:.4rem 0 0;padding-left:1.1rem">
      <li><strong>Change what the project declares</strong> (surfaces, stack, agents, adopted packs): edit <span class="mono">conjecture.yaml</span>, then <em>Settings → Registry sources → Sync from Git</em>. Sync re-reads the files into the console's database; it never writes a file.</li>
      <li><strong>Decide on a proposal</strong>: <em>Findings → Review inbox</em>. Agents propose and observe; a person accepts or rejects.</li>
      <li><strong>Connect an agent</strong>: <em>Settings → Agent access (MCP)</em>. Conjecture's discovery agent and a project's coding agent use the same tools.</li>
      <li><strong>See why something applies</strong>: open an entry in <em>Knowledge</em>; its applicability names the declaration, observation or inference it rests on.</li>
    </ul>
  </div>
  <div class="card">
    <strong>Command line</strong>
<pre class="mono" style="font-size:.78rem">conjecture ui                         # this console, http://127.0.0.1:8765
conjecture mcp                        # the MCP server, over stdin/stdout
conjecture agent &lt;operation&gt; --name value   # the same operations, as JSON
conjecture ontology check             # the ontology is consistent
conjecture path-faithful --prove-bugs # the runner's self-test: planted bugs must fail</pre>
    <p class="muted" style="font-size:12px;margin:.4rem 0 0">Reference: <span class="mono">README.md</span>, <span class="mono">docs/README.md</span> (the documentation in eight parts), <span class="mono">docs/ontology.md</span>, <span class="mono">docs/SPEC.md</span> (behavioural verification).</p>
  </div>
  </section>
</main>
<script>
(function () {
  // The session is a cookie; a request made after it ends answers 401 and the page goes to sign in.
  const _fetch = window.fetch.bind(window);
  window.fetch = function () {
    return _fetch.apply(null, arguments).then(function (r) {
      if (r.status === 401) { location.href = '/login'; }
      return r;
    });
  };
  _fetch('/api/auth/me').then(function (r) { return r.ok ? r.json() : null; }).then(function (me) {
    if (!me || !me.username) return;
    document.getElementById('signedInAs').textContent = 'Signed in as ' + me.username;
    document.getElementById('signedIn').hidden = false;
  }).catch(function () {});
})();
// ── Redesign 11-12 (product design language) ──
// 1. Native title= tooltips become the styled data-tooltip, including on rows rendered later.
(function () {
  function convert(root) {
    (root.querySelectorAll ? root.querySelectorAll('[title]') : []).forEach(el => {
      if (el.tagName === 'IFRAME' || el.closest('svg')) return;
      const t = el.getAttribute('title');
      if (t && !el.hasAttribute('data-tooltip')) el.setAttribute('data-tooltip', t);
      if (t && !el.hasAttribute('aria-label') && !el.textContent.trim()) el.setAttribute('aria-label', t);
      el.removeAttribute('title');
    });
  }
  // 2. Each screen's explanation folds behind one ⓘ beside its title.
  function foldLeads(root) {
    (root.querySelectorAll ? root.querySelectorAll('.view-lead:not([data-folded])') : []).forEach(lead => {
      lead.setAttribute('data-folded', '1');
      lead.classList.add('folded');
      const scope = lead.closest('.card') || lead.parentElement;
      const title = scope && scope.querySelector('.view-title');
      // One ⓘ per screen title: further explanation paragraphs of the same card join it.
      const existing = title && title.querySelector(':scope > .info-dot');
      if (existing) { existing._leads.push(lead); return; }
      const dot = document.createElement('span');
      dot.className = 'info-dot'; dot.textContent = 'i'; dot.setAttribute('role', 'button');
      dot._leads = [lead];
      dot.setAttribute('aria-label', 'What this screen is'); dot.tabIndex = 0;
      const toggle = () => { dot.classList.toggle('on'); dot._leads.forEach(l => l.classList.toggle('folded', !dot.classList.contains('on'))); };
      dot.onclick = toggle; dot.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } };
      (title || lead.parentElement).appendChild(dot);
    });
  }
  function apply(root) { convert(root); foldLeads(root); }
  document.addEventListener('DOMContentLoaded', () => {
    apply(document);
    new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.nodeType === 1) apply(n.parentElement || n); })))
      .observe(document.body, { childList: true, subtree: true });
  });
})();
</script>
<script>
/* ---- App shell: top-level views ---- */
const PROGRAM_NAV = {
  'program-authority': 'cognitive_authority',
  'program-laundry': 'code_poison_laundry',
  'program-antipattern': 'construction_antipattern',
  'program-voice': 'product_voice',
  'program-purity': 'purity_scoreboard',
  'program-memory': 'memory_management',
  'program-surface': 'surface_law_coverage',
};
function showAppView(view) {
  let v = view || 'posture';
  // Program-* tabs share one section (data-view="program")
  let programId = null;
  if (PROGRAM_NAV[v]) {
    programId = PROGRAM_NAV[v];
    v = 'program';
  } else if (v === 'program' && window._programId) {
    programId = window._programId;
  }
  document.querySelectorAll('.app-view').forEach(el => {
    el.classList.toggle('active', el.getAttribute('data-view') === v);
  });
  document.querySelectorAll('#appNav button[data-view]').forEach(btn => {
    const bv = btn.getAttribute('data-view');
    let on = bv === view || bv === v;
    if (programId && PROGRAM_NAV[bv] === programId) on = true;
    if (v === 'program' && bv === 'program') on = false;
    btn.classList.toggle('active', on);
  });
  window._appView = view || v;
  if (v === 'run') updateRunSelectedHint();
  if (v === 'backlog') loadBacklog();
  if (v === 'content') loadContentReports();
  if (v === 'journeys') loadJourneys();
  if (v === 'admin') loadAdminStatus();
  if (v === 'laws') loadLaws();
  if (v === 'seek') loadSeek();
  if (v === 'program' && programId) loadProgram(programId);
  if (v === 'security') loadSecurityScans();
  if (window.assuranceShow) window.assuranceShow(v);
  if (v === 'architecture-audit') {
    loadArchitectureAudit();
    loadAuditPrompt('audit_review');
  }
}


/* ---- Security scan ---- */
const SEC_SEV = {high:'#b91c1c', medium:'#b45309', low:'#52525b', info:'#71717a'};
const SEC_CAT = {sid:'Sensitive information', ea:'Excessive agency', injection:'Injection', secret:'Secret', dependency:'Dependency', generic:'Other'};
window._secFilter = {sev:'', cat:'', tool:'', q:'', triaged:false};
async function loadSecurityScans(select) {
  const list = document.getElementById('secList');
  const st = document.getElementById('secStatus');
  try {
    const r = await fetch('/api/security-scans');
    const data = await r.json();
    if (st) st.textContent = data.running ? 'A scan is running (about 3-4 minutes)…' : (data.scans.length ? data.scans.length + ' report(s)' : (data.hint || 'No scan yet.'));
    if (!data.scans.length) { if (list) list.innerHTML = '<div class="muted" style="padding:.5rem">No scan yet.</div>'; return; }
    const pick = select || window._secSelected || data.scans[0].name;
    list.innerHTML = data.scans.map(sc => {
      const s = sc.summary || {};
      const on = sc.name === pick;
      return '<button type="button" class="secondary" data-sec="' + escapeHtml(sc.name) + '" style="display:block;width:100%;text-align:left;border:0;border-bottom:1px solid #f4f4f5;border-radius:0;padding:.5rem .6rem;background:' + (on ? '#eff6ff' : 'transparent') + '">'
        + '<div style="font-weight:600;font-size:.82rem">' + escapeHtml((sc.created_at || sc.name).replace('T', ' ').replace('Z', ' UTC')) + '</div>'
        + '<div class="muted" style="font-size:.78rem">' + (s.open != null ? s.open + ' open of ' : '') + (sc.total || 0) + ' · <span style="color:' + SEC_SEV.high + '">high ' + (s.high || 0) + '</span> · medium ' + (s.medium || 0) + '</div></button>';
    }).join('');
    list.querySelectorAll('button[data-sec]').forEach(b => b.onclick = () => loadSecurityScans(b.getAttribute('data-sec')));
    window._secSelected = pick;
    const rr = await fetch('/api/security-scans/' + encodeURIComponent(pick));
    renderSecurityScan(await rr.json());
  } catch (e) {
    if (st) st.textContent = 'Failed: ' + e;
  }
}
function renderSecurityScan(rep) {
  window._secReport = rep;
  const el = document.getElementById('secReport');
  if (!el || !rep || !rep.summary) { if (el) el.textContent = 'Report not readable.'; return; }
  const f = window._secFilter;
  const s = rep.summary;
  const sevCards = ['high','medium','low','info'].map(k =>
    '<button type="button" class="secondary" data-secsev="' + k + '" style="text-align:left;padding:.5rem .75rem;border:1px solid ' + (f.sev === k ? '#3b82f6' : '#e4e4e7') + ';border-radius:8px">'
    + '<div style="font-size:.75rem;color:' + SEC_SEV[k] + ';font-weight:600">' + k + '</div><div style="font-size:1.3rem;font-weight:700">' + (s.by_severity[k] || 0) + '</div></button>').join('');
  const cats = Object.entries(s.by_category).filter(([, n]) => n > 0).map(([k, n]) =>
    '<button type="button" class="secondary" data-seccat="' + k + '" style="border-radius:999px;padding:.15rem .6rem;font-size:.78rem;' + (f.cat === k ? 'border-color:#3b82f6;background:#eff6ff' : '') + '">' + escapeHtml(SEC_CAT[k] || k) + ' · ' + n + '</button>').join(' ');
  const tools = Object.entries(rep.tools).map(([name, t]) =>
    '<tr><td><a href="#" data-sectool="' + escapeHtml(name) + '" style="' + (f.tool === name ? 'font-weight:700' : '') + '">' + escapeHtml(name) + '</a></td><td>' + escapeHtml(t.status) + '</td><td style="text-align:right">' + (t.count || 0) + '</td><td class="muted">'
    + escapeHtml(t.reason || (t.baseline_medium_plus != null ? 'medium and above ' + t.medium_plus + ' · baseline ' + t.baseline_medium_plus : '')) + '</td></tr>').join('');
  const q = (f.q || '').toLowerCase();
  const nTri = rep.findings.filter(x => x.triage).length;
  const rows = rep.findings.filter(x => (f.triaged || !x.triage) && (!f.sev || x.severity === f.sev) && (!f.cat || x.category === f.cat) && (!f.tool || x.tool === f.tool)
    && (!q || (x.rule + ' ' + x.file + ' ' + x.message).toLowerCase().includes(q)));
  const body = rows.slice(0, 500).map(x =>
    '<tr style="vertical-align:top;border-top:1px solid #f4f4f5"><td style="color:' + SEC_SEV[x.severity] + ';font-weight:600">' + x.severity + '</td><td>' + escapeHtml(SEC_CAT[x.category] || x.category) + '</td>'
    + '<td><span class="muted">' + escapeHtml(x.tool) + '</span> ' + escapeHtml(x.rule) + '</td>'
    + '<td class="mono" style="font-size:.75rem;word-break:break-all">' + escapeHtml(x.file || '') + (x.line ? ':' + x.line : '') + '</td>'
    + '<td>' + (x.triage ? '<span style="border:1px solid #d4d4d8;border-radius:999px;padding:0 .4rem;font-size:.72rem;margin-right:.3rem">' + escapeHtml(x.triage.verdict) + '</span>' : '')
    + (x.triage_exceeded ? '<span style="color:#b45309;font-size:.72rem">' + escapeHtml(x.triage_exceeded) + '</span> ' : '')
    + escapeHtml(x.message || '') + (x.fix ? '<div class="muted">fix: ' + escapeHtml(x.fix) + '</div>' : '')
    + (x.triage ? '<div class="muted">' + escapeHtml(x.triage.reason || '') + '</div>' : '') + '</td></tr>').join('');
  el.innerHTML =
    '<div style="border:1px solid #e4e4e7;border-radius:10px;padding:.75rem 1rem;margin-bottom:.75rem">'
    + '<div style="font-weight:700">Scan · ' + escapeHtml((rep.created_at || '').replace('T', ' ').replace('Z', ' UTC')) + '</div>'
    + '<div class="muted" style="font-size:.85rem">' + s.total + ' candidates in ' + rep.seconds + 's' + (s.triaged != null ? ' · <strong>' + s.open + ' open</strong> · ' + s.triaged + ' triaged (counts below are open only)' : '') + '. ' + escapeHtml(rep.note || '') + '</div>'
    + '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:.5rem;margin:.6rem 0">' + sevCards + '</div>'
    + '<div style="margin-bottom:.5rem">' + cats + '</div>'
    + '<table style="width:100%;font-size:.82rem"><thead><tr class="muted"><th style="text-align:left">Scanner</th><th style="text-align:left">Status</th><th style="text-align:right">Candidates</th><th style="text-align:left">Note</th></tr></thead><tbody>' + tools + '</tbody></table></div>'
    + '<div style="border:1px solid #e4e4e7;border-radius:10px;padding:.75rem 1rem">'
    + '<div class="row" style="justify-content:space-between;align-items:center"><strong>Candidates · ' + rows.length + (rows.length !== s.total ? ' of ' + s.total : '') + '</strong>'
    + '<span><label style="font-size:.8rem;margin-right:.6rem"><input type="checkbox" id="secTri"' + (f.triaged ? ' checked' : '') + '> show triaged (' + nTri + ')</label>'
    + '<input id="secQ" placeholder="Search rule, file or message" value="' + escapeHtml(f.q || '') + '" style="width:16rem"></span></div>'
    + '<div style="max-height:60vh;overflow:auto;margin-top:.5rem"><table style="width:100%;table-layout:fixed;font-size:.8rem">'
    + '<colgroup><col style="width:4.5rem"><col style="width:8rem"><col style="width:13rem"><col style="width:18rem"><col></colgroup>'
    + '<thead><tr class="muted"><th style="text-align:left">Severity</th><th style="text-align:left">Kind</th><th style="text-align:left">Rule</th><th style="text-align:left">Where</th><th style="text-align:left">What</th></tr></thead><tbody>' + body + '</tbody></table>'
    + (rows.length > 500 ? '<div class="muted">Showing the first 500; filter to narrow.</div>' : '') + '</div></div>';
  el.querySelectorAll('[data-secsev]').forEach(b => b.onclick = () => { f.sev = f.sev === b.dataset.secsev ? '' : b.dataset.secsev; renderSecurityScan(rep); });
  el.querySelectorAll('[data-seccat]').forEach(b => b.onclick = () => { f.cat = f.cat === b.dataset.seccat ? '' : b.dataset.seccat; renderSecurityScan(rep); });
  el.querySelectorAll('[data-sectool]').forEach(a => a.onclick = (ev) => { ev.preventDefault(); f.tool = f.tool === a.dataset.sectool ? '' : a.dataset.sectool; renderSecurityScan(rep); });
  const tri = document.getElementById('secTri');
  if (tri) tri.onchange = () => { f.triaged = tri.checked; renderSecurityScan(rep); };
  const qi = document.getElementById('secQ');
  if (qi) qi.onchange = () => { f.q = qi.value; renderSecurityScan(rep); };
}
document.addEventListener('DOMContentLoaded', () => {
  const rf = document.getElementById('btnSecRefresh');
  if (rf) rf.onclick = () => loadSecurityScans();
  const rn = document.getElementById('btnSecRun');
  if (rn) rn.onclick = async () => {
    const st = document.getElementById('secStatus');
    const r = await fetch('/api/security-scan/run', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
    const d = await r.json();
    if (st) st.textContent = d.ok ? 'Scan started — about 3-4 minutes. Refresh to see it.'
      : d.run_with ? ('The scanners run in their own container. In a terminal: ' + d.run_with + ' — then Refresh.')
      : ('Could not start: ' + (d.error || r.status));
  };
});

/* ---- Offer 2: Architecture Audit ---- */
async function loadArchitectureAudit() {
  const sum = document.getElementById('auditSummary');
  const inv = document.getElementById('auditInventory');
  const rep = document.getElementById('auditReport');
  if (sum) sum.textContent = 'Loading…';
  try {
    const r = await fetch('/api/architecture-audit');
    const data = await r.json();
    renderArchitectureAudit(data);
  } catch (e) {
    if (sum) sum.textContent = 'Failed: ' + e;
    if (inv) inv.textContent = '—';
    if (rep) rep.textContent = '—';
  }
}

function renderOneDoctrinePanel(mem) {
  let html = '<div style="margin-bottom:1rem"><div><strong>' + escapeHtml(mem.title || 'Doctrine') + '</strong>';
  html += ' · <code>' + escapeHtml(String(mem.id || '')) + '</code>';
  html += ' · v' + escapeHtml(String(mem.version != null ? mem.version : '?')) + '</div>';
  if (mem.ascii) {
    html += '<pre style="margin:.5rem 0;font-size:.72rem;white-space:pre-wrap;background:#f4f4f5;border-radius:.35rem;padding:.65rem;overflow:auto">' +
      escapeHtml(mem.ascii) + '</pre>';
  }
  // Q → where it lives (grounding/memory questions panel)
  if (mem.questions && mem.questions.length) {
    html += '<table class="mode-table" style="margin-top:.35rem"><thead><tr>' +
      '<th>Question</th><th>Where it lives</th><th>Kind</th><th>Audit concept</th></tr></thead><tbody>';
    mem.questions.forEach(function (Q) {
      html += '<tr><td style="font-size:.8rem"><strong>' + escapeHtml(Q.question || '') +
        '</strong></td><td style="font-size:.75rem">' + escapeHtml(Q.where_it_lives || '') +
        '</td><td class="mono" style="font-size:.72rem">' + escapeHtml(Q.kind || '') +
        '</td><td style="font-size:.72rem">' + escapeHtml(Q.audit_concept || '') +
        '</td></tr>';
    });
    html += '</tbody></table>';
  }
  if (mem.layers && mem.layers.length) {
    html += '<table class="mode-table" style="margin-top:.35rem"><thead><tr>' +
      '<th>Layer</th><th>Role</th><th>Proper use</th><th>Graded by</th></tr></thead><tbody>';
    mem.layers.forEach(function (L) {
      html += '<tr><td class="mono"><strong>' + escapeHtml(L.id || '') + '</strong> ' +
        escapeHtml(L.name || '') + '</td><td style="font-size:.75rem">' +
        escapeHtml(L.role || '') + '</td><td style="font-size:.75rem">' +
        escapeHtml(L.proper_use || '') + '</td><td style="font-size:.75rem">' +
        escapeHtml(L.graded_by || '') + '</td></tr>';
    });
    html += '</tbody></table>';
  }
  if (mem.grading_honesty) {
    const g = mem.grading_honesty;
    html += '<div class="muted" style="margin-top:.5rem;font-size:.78rem"><strong>We grade today:</strong> ' +
      escapeHtml((g.what_we_grade_today || []).join(' · ')) + '</div>';
    html += '<div class="muted" style="margin-top:.25rem;font-size:.78rem"><strong>Not yet:</strong> ' +
      escapeHtml((g.what_we_do_not_grade_yet || []).join(' · ')) + '</div>';
  }
  html += '</div>';
  return html;
}

function renderAuditDoctrine(data) {
  const el = document.getElementById('auditDoctrine');
  if (!el) return;
  const doc = data && data.doctrine_visibility;
  const panels = (doc && doc.panels) || [];
  if (!panels.length) {
    el.innerHTML = '<span class="muted">No doctrine panels loaded.</span>';
    return;
  }
  el.innerHTML = panels.map(renderOneDoctrinePanel).join('');
}

function renderArchitectureAudit(data) {
  const sum = document.getElementById('auditSummary');
  const inv = document.getElementById('auditInventory');
  const rep = document.getElementById('auditReport');
  if (!data || !data.ok) {
    if (sum) sum.innerHTML = '<strong>Unavailable</strong> · ' + escapeHtml(data && (data.error || data.hint) || 'unknown');
    return;
  }
  renderAuditDoctrine(data);
  if (typeof asAuditWorkspace === 'function') asAuditWorkspace(data);
  const s = data.summary || {};
  const report = data.report;
  if (sum) {
    sum.innerHTML =
      '<div><strong>audit v' + escapeHtml(String(s.audit_version || (data.registry && data.registry.audit_version) || '?')) + '</strong> · ' +
      escapeHtml(String(s.title || 'Architecture Audit')) + '</div>' +
      '<div class="muted" style="font-size:.82rem;margin-top:.35rem">' +
      'parameters: ' + (s.parameter_count || 0) +
      ' · concepts: ' + (s.concept_count || 0) +
      ' · implemented: <code>' + escapeHtml((s.implemented || []).join(', ') || '—') + '</code>' +
      ' · stubs: ' + ((s.stubs || []).length) +
      (report ? ' · last overall: <strong>' + escapeHtml(String(report.overall_grade || '—').replace(/_/g, ' ')) + '</strong>' : ' · no run yet') +
      '</div>' +
      '<div class="muted" style="font-size:.75rem;margin-top:.25rem">registry: ' + escapeHtml(String(s.registry_path || '')) + '</div>';
  }
  const reg = data.registry || {};
  const params = reg.parameters || [];
  const concepts = reg.concepts || [];
  let html = '<table class="mode-table"><thead><tr><th>Concept</th><th>Parameter</th><th>Status</th><th>Title</th></tr></thead><tbody>';
  concepts.forEach(c => {
    const st = String(c.status || '');
    const badge = st === 'implemented' ? 'pass' : (st === 'stub' ? 'thin' : 'gap');
    html += '<tr><td class="mono">' + escapeHtml(c.id || '') + '</td><td>' + escapeHtml(c.parameter || '') +
      '</td><td><span class="badge ' + badge + '">' + escapeHtml(st) + '</span></td><td>' + escapeHtml(c.title || '') + '</td></tr>';
  });
  html += '</tbody></table>';
  html += '<p class="muted" style="font-size:.8rem;margin-top:.5rem"><strong>Parameters:</strong> ' +
    params.map(p => escapeHtml(p.id || '')).join(' · ') + '</p>';
  if (inv) inv.innerHTML = html;

  if (!rep) return;
  if (!report) {
    rep.innerHTML = '<p class="muted">No artifact yet. Click <strong>Run dogfood audit</strong>.</p>';
    return;
  }
  // A check that could not examine the system has not failed: it says not assessed, and why.
  const aaGrade = g => String(g || '').replace(/_/g, ' ');
  let rh = '<p><strong>Overall:</strong> ' + escapeHtml(aaGrade(report.overall_grade)) +
    ' · subject <code>' + escapeHtml(String(report.subject || '')) + '</code>' +
    ' · ' + escapeHtml(String(report.ran_at || '')) + '</p>';
  (report.results || []).forEach(res => {
    rh += '<div class="card" style="margin:.5rem 0;padding:.65rem .85rem">';
    rh += '<div><strong>' + escapeHtml(res.concept_id || '') + '</strong> · grade <code>' +
      escapeHtml(aaGrade(res.grade)) + '</code>';
    if (res.passed_count != null) rh += ' · criteria ' + res.passed_count + '/' + res.criteria_count;
    rh += '</div>';
    if (res.reason) rh += '<div class="muted" data-testid="aa-not-assessed" style="font-size:12px">Not assessed: ' + escapeHtml(res.reason) + '</div>';
    if (res.message) rh += '<div class="muted" style="font-size:.8rem">' + escapeHtml(res.message) + '</div>';
    if (res.criteria && res.criteria.length) {
      rh += '<table class="mode-table" style="margin-top:.4rem"><thead><tr>' +
        '<th>Criterion</th><th>Pass</th><th>Description (what we mean)</th><th>Evidence</th></tr></thead><tbody>';
      res.criteria.forEach(cr => {
        const desc = cr.description || cr.detail || '';
        rh += '<tr><td class="mono">' + escapeHtml(cr.id || '') + '</td><td>' +
          (cr.passed ? '✓' : '✗') + '</td><td style="font-size:.72rem;max-width:18rem">' +
          escapeHtml(String(desc).slice(0, 280)) + '</td><td style="font-size:.72rem">' +
          escapeHtml(String(cr.evidence || '').slice(0, 180)) + '</td></tr>';
      });
      rh += '</tbody></table>';
    }
    if (res.findings && res.findings.length) {
      rh += '<ul style="margin:.35rem 0 0;padding-left:1.1rem;font-size:.82rem">';
      res.findings.forEach(f => {
        rh += '<li><strong>' + escapeHtml(f.severity || '') + '</strong> ' + escapeHtml(f.code || '') +
          ' — ' + escapeHtml(f.message || '') + '</li>';
      });
      rh += '</ul>';
    }
    if (res.inventory && res.inventory.agents) {
      rh += '<div class="muted" style="font-size:.78rem;margin-top:.35rem">Agents: ' +
        res.inventory.agents.map(a => escapeHtml(a.id) + ' (' + escapeHtml(a.engine || '') + ')').join(', ') +
        '</div>';
    }
    rh += '</div>';
  });
  rep.innerHTML = rh;
}

async function runArchitectureAudit() {
  const sum = document.getElementById('auditSummary');
  if (sum) sum.textContent = 'Running dogfood audit…';
  try {
    const r = await fetch('/api/architecture-audit/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject: 'host' }),
    });
    const data = await r.json();
    renderArchitectureAudit(data);
  } catch (e) {
    if (sum) sum.textContent = 'Run failed: ' + e;
  }
}

function renderAuditPrompt(data) {
  const meta = document.getElementById('auditPromptMeta');
  const sys = document.getElementById('auditPromptSystem');
  const user = document.getElementById('auditPromptUser');
  const cat = document.getElementById('auditPromptCatalog');
  if (!data || !data.ok) {
    if (meta) meta.textContent = 'Prompt unavailable: ' + (data && (data.error || data.detail) || 'unknown');
    return;
  }
  if (meta) {
    meta.innerHTML =
      '<strong>' + escapeHtml(String(data.title || data.prompt_id || '')) + '</strong>' +
      ' · <code>' + escapeHtml(String(data.prompt_id || '')) + '</code>' +
      ' · mode <code>' + escapeHtml(String(data.mode || '')) + '</code>' +
      ' · v' + escapeHtml(String(data.version != null ? data.version : '?')) +
      ' · <span class="badge ' + (data.planned ? 'thin' : 'pass') + '">' +
      escapeHtml(String(data.status || (data.planned ? 'planned' : 'live'))) + '</span>' +
      (data.one_liner ? '<div class="muted" style="margin-top:.35rem">' + escapeHtml(String(data.one_liner)) + '</div>' : '') +
      (data.use_when ? '<div class="muted" style="margin-top:.2rem">Use when: ' + escapeHtml(String(data.use_when)) + '</div>' : '') +
      (data.hint ? '<div class="muted" style="margin-top:.35rem;font-size:.78rem">' + escapeHtml(String(data.hint)) + '</div>' : '');
  }
  if (sys) sys.textContent = data.system || '(empty system)';
  if (user) user.textContent = data.user || '(empty user)';
  if (cat && data.catalog) {
    cat.innerHTML = '<strong>Prompt catalog:</strong> ' + data.catalog.map(function (p) {
      return escapeHtml(String(p.prompt_id || '')) +
        ' <span class="badge ' + (p.status === 'live' ? 'pass' : 'thin') + '">' +
        escapeHtml(String(p.status || '')) + '</span>';
    }).join(' · ');
  }
}

async function loadAuditPrompt(mode) {
  const m = mode || (document.getElementById('auditPromptMode') || {}).value || 'audit_review';
  const sys = document.getElementById('auditPromptSystem');
  if (sys) sys.textContent = 'Loading prompt…';
  try {
    const qs = new URLSearchParams({ mode: m });
    if (m === 'audit_review') qs.set('version', '1');
    const r = await fetch('/api/architecture-audit/prompt?' + qs.toString());
    const data = await r.json();
    renderAuditPrompt(data);
  } catch (e) {
    if (sys) sys.textContent = String(e);
  }
}

async function loadAuditDepthPrompt() {
  // Full evidence-bound payload (audit_review v1)
  const sel = document.getElementById('auditPromptMode');
  if (sel) sel.value = 'audit_review';
  await loadAuditPrompt('audit_review');
}
function surfaceProofBadge(r) {
  const empty = r.surface_empty;
  const pct = r.surface_any_pct;
  if (empty == null && pct == null) {
    return '<span class="muted">—</span>';
  }
  const pctN = Number(pct || 0);
  const emptyN = Number(empty || 0);
  let cls = 'reg';
  if (emptyN > 0) cls = emptyN >= 20 ? 'fail' : 'open';
  if (pctN >= 40) cls = 'pass';
  else if (pctN >= 15) cls = 'partial';
  return '<span class="badge ' + cls + '" title="Surfaces with any sealed/partial proof for this FM">'
    + escapeHtml(String(pctN)) + '%</span>';
}
function inventoryBadge(r) {
  // Honest open-debt grade — never treat lifecycle:sealed as board-complete.
  const inv = String(r.inventory_status || '');
  const over = !!r.lifecycle_overclaim;
  const m = {
    open: 'fail',
    unit_only: 'fail',
    partial: 'partial',
    surface_proven: 'pass',
  };
  const labels = {
    open: 'open',
    unit_only: 'unit-only',
    partial: 'partial',
    surface_proven: 'surf✓',
  };
  let cls = m[inv] || 'reg';
  let label = labels[inv] || (inv || '—');
  if (over) {
    cls = 'fail';
    label = 'overclaim';
  }
  const title = over
    ? ('registry lifecycle=sealed but 0 surface-sealed cells — open debt'
      + (r.inventory_note ? (': ' + r.inventory_note) : ''))
    : (r.inventory_note || 'inventory_status from surface×law board');
  return '<span class="badge ' + cls + '" title="' + escapeHtml(title) + '">'
    + escapeHtml(label) + '</span>';
}
function setSeekChrome(text, passed) {
  const el = document.getElementById('seekChrome');
  if (!el) return;
  el.textContent = text || 'observation: —';
  el.style.color = passed === true ? '#047857' : (passed === false ? '#b91c1c' : '#52525b');
}
async function loadQualitySnapshot(opts) {
  opts = opts || {};
  const qs = new URLSearchParams();
  if (opts.rebuild) qs.set('rebuild', '1');
  if (opts.run_seek) qs.set('run_seek', '1');
  if (opts.live) qs.set('live', '1');
  if (opts.quick === false) qs.set('quick', '0');
  else qs.set('quick', '1');
  const r = await fetch('/api/quality-snapshot?' + qs.toString());
  const data = await r.json();
  if (data && data.snapshot) {
    window._qcSnapshot = data.snapshot;
    const chrome = (data.snapshot.nav || {}).chrome;
    const passed = (data.snapshot.summary || {}).law_seek_passed;
    if (chrome) setSeekChrome(chrome, passed);
  }
  return data;
}
function renderInventoryTables(invProg, catId) {
  if (!invProg) return '';
  let html = '';
  const native = invProg.native_rows || [];
  const related = invProg.related_failure_modes || [];
  html += '<p class="muted" style="font-size:.82rem;margin:0 0 .5rem">'
    + 'Unit: <span class="mono">' + escapeHtml(invProg.unit || '—') + '</span>'
    + ' · native rows: <strong>' + escapeHtml(String(invProg.native_count || 0)) + '</strong>'
    + ' · related FMs: <strong>' + escapeHtml(String(invProg.related_fm_count || 0)) + '</strong>'
    + (invProg.sot ? ' · SoT: <span class="mono">' + escapeHtml(invProg.sot) + '</span>' : '')
    + '</p>';
  if (invProg.notes) {
    html += '<p class="muted" style="font-size:.82rem">' + escapeHtml(invProg.notes) + '</p>';
  }
  // Native inventory (A#, laundry class, purity board, …)
  if (native.length) {
    const isA = catId === 'construction_antipattern';
    // A program whose unit is a failure mode does not keep its own status: the registry's
    // lifecycle is shown, and a copy the inventory still states is flagged where it disagrees.
    const fromRegistry = invProg.status_source === 'registry';
    const col3 = isA ? 'root' : (catId === 'code_poison_laundry' ? 'ratchets' : (fromRegistry ? 'lifecycle (registry)' : 'status'));
    html += '<p style="margin:.75rem 0 .35rem"><strong>Program inventory</strong> '
      + '<span class="muted">(not a second FM registry)</span>'
      + (fromRegistry ? ' <span class="muted" data-testid="inv-status-source">· each row\'s lifecycle is read from the registry'
        + (invProg.status_drift_count ? '; <strong>' + escapeHtml(String(invProg.status_drift_count)) + '</strong> inventory row(s) state something different' : '')
        + '</span>' : '')
      + (catId === 'code_poison_laundry'
        ? ' · click a row → multi-lens gaps below'
        : '')
      + '</p>';
    // Members chosen by objective carry their role (direct or supporting) and what each contributes.
    const byObjective = native.some(r => r.membership);
    html += '<div style="overflow:auto;max-height:24rem"><table class="mode-table"' + (byObjective ? ' data-testid="inv-by-objective"' : '') + '><thead><tr>'
      + '<th>id</th><th>title</th><th>' + escapeHtml(col3) + '</th><th>' + (byObjective ? 'role in this program' : 'related FMs') + '</th>'
      + '</tr></thead><tbody>';
    native.forEach(r => {
      const rel = byObjective
        ? '<span class="badge ' + (r.membership === 'direct' ? 'pass' : 'partial') + '">' + escapeHtml(r.membership || '') + '</span> ' + escapeHtml(r.authority_role || '')
        : (r.related_fms || []).slice(0, 6).map(id =>
          '<a class="deep-link" href="#/laws/' + encodeURIComponent(id) + '">' + escapeHtml(id) + '</a>'
        ).join(' ');
      let mid = '';
      if (isA) mid = escapeHtml(r.root || '');
      else if (catId === 'code_poison_laundry') mid = escapeHtml((r.ratchets || []).slice(0, 2).join(', ') || '—');
      else if (fromRegistry) {
        mid = '<span data-testid="inv-status-' + escapeHtml(r.id || '') + '">'
          + escapeHtml(r.in_registry === false ? 'not in the registry' : (r.status || '—')) + '</span>'
          + (r.status_drift ? ' <span class="badge fail" data-tooltip="The program inventory states a different status; the registry is the source.">inventory says '
            + escapeHtml(r.stated_status || '') + '</span>' : '')
          + (r.ratchets_drift ? ' <span class="badge fail" data-tooltip="The program inventory lists different regressions from the registry.">regressions differ</span>' : '');
      }
      else mid = escapeHtml(r.status || r.notes || '—').slice(0, 80);
      const rowId = r.id || '';
      const jump = catId === 'code_poison_laundry' && rowId
        ? ' data-gap-jump="' + escapeHtml(rowId) + '" style="cursor:pointer"'
        : '';
      html += '<tr' + jump + '><td class="mono">' + escapeHtml(rowId) + '</td>'
        + '<td>' + escapeHtml(r.title || '') + '</td>'
        + '<td class="mono" style="font-size:.72rem">' + mid + '</td>'
        + '<td style="font-size:.75rem">' + (rel || '—') + '</td></tr>';
    });
    html += '</tbody></table></div>';
  }
  const kept = invProg.not_failure_modes || [];
  if (kept.length) {
    html += '<p style="margin:.75rem 0 .35rem" data-testid="inv-not-failure-modes"><strong>Kept beside the failure modes</strong> '
      + '<span class="muted">(registry entries this program keeps for another reason; not counted as failure modes)</span></p>'
      + '<ul style="margin:0;font-size:.8rem">' + kept.map(k => '<li><a class="deep-link mono" href="#/laws/' + encodeURIComponent(k.id) + '">' + escapeHtml(k.id) + '</a> — '
        + escapeHtml(k.treatment || '') + (k.note ? '. <span class="muted">' + escapeHtml(k.note) + '</span>' : '')
        + (k.in_registry === false ? ' <span class="badge fail">not in the registry</span>' : '') + '</li>').join('') + '</ul>';
  }
  // Related failure modes from collective registry
  if (related.length) {
    html += '<p style="margin:1rem 0 .35rem" data-testid="related-fm-lead"><strong>Failure modes this program covers</strong> '
      + '<span class="muted">(from the project\'s failure-mode registry; open one for its detail. The grey text under each name is its identifier, as written in the files.)</span></p>';
    html += '<div style="overflow:auto;max-height:16rem"><table class="mode-table"><thead><tr>'
      + '<th>Failure mode</th><th>Where it happens</th><th>Status</th>'
      + '</tr></thead><tbody>';
    related.forEach(r => {
      const orphan = r.in_registry === false;
      html += '<tr>'
        + '<td><a href="#/laws/' + encodeURIComponent(r.id || '') + '">' + escapeHtml(r.title || r.id || '') + '</a>'
        + (orphan ? ' <span class="badge fail">not in the registry</span>' : '')
        + '<div class="muted mono" style="font-size:11px">' + escapeHtml(r.id || '') + '</div></td>'
        + '<td>' + escapeHtml(String(r.plane || '—').replace(/_/g, ' ')) + '</td>'
        + '<td>' + escapeHtml(String(r.lifecycle || '—').replace(/_/g, ' ')) + '</td>'
        + '</tr>';
    });
    html += '</tbody></table></div>';
  } else if (catId !== 'surface_law_coverage') {
    html += '<p class="muted">No related FM mapping yet for this program.</p>';
  }
  html += '<p class="muted" style="margin:.65rem 0 0;font-size:.8rem">'
    + '<a class="deep-link" href="#/laws">All failure modes</a> · '
    + 'collective SoT is only the registry — programs map onto it.</p>';
  return html;
}
function healthBadge(h) {
  const key = String(h || 'unknown');
  // ok is join-only — not full Seek pass (was mis-painted as green pass).
  // present / declared / searched name a declaration or a search, never a run, so none is green.
  const map = {
    ok: 'reg', thin: 'partial', pass: 'pass', sealed: 'pass',
    partial: 'partial', mixed: 'partial', n_a: 'reg',
    gap: 'open', fail: 'fail', error: 'fail', open: 'open',
    present: 'reg', declared: 'reg', searched: 'reg', not_searched: 'reg',
    missing: 'open', undeclared: 'open',
    unknown: 'reg',
  };
  const cls = map[key] || 'reg';
  const label = { not_searched: 'not searched', n_a: 'n/a' }[key] || key;
  return '<span class="badge ' + cls + '">' + escapeHtml(label) + '</span>';
}
function renderVoiceProofBoard(board) {
  if (!board || board.error) {
    return '<div class="gap-board" id="voiceProofBoard"><p class="muted">'
      + escapeHtml((board && board.error) || 'Voice proof board unavailable')
      + '</p></div>';
  }
  const rows = board.rows || [];
  const sum = board.summary || {};
  let html = '<div class="gap-board" id="voiceProofBoard">';
  html += '<div class="gb-head"><h3>Voice · product shaping + proof flip</h3>';
  html += '<p class="muted" style="margin:0;font-size:.82rem;line-height:1.45">'
    + escapeHtml(board.doctrine || '')
    + '</p>';
  html += '<p class="muted" style="margin:.4rem 0 0;font-size:.78rem">'
    + 'Declared, not run: of <span class="mono">' + escapeHtml(String(sum.registry_fm_count ?? '—'))
    + '</span> failure modes, '
    + escapeHtml(String(sum.registry_needs_soak ?? '—')) + ' need a multi-turn soak; '
    + escapeHtml(String(sum.registry_soak_declared ?? '—')) + ' have one declared and '
    + escapeHtml(String(sum.registry_soak_undeclared ?? '—')) + ' have none. '
    + escapeHtml(String(sum.registry_static_missing ?? '—')) + ' name a ratchet file that is missing. '
    + 'daily_seek modes cached: ' + escapeHtml(String(sum.seek_modes_cached ?? '—'))
    + '</p>';
  // A declared soak or ratchet is a plan, not a result: this board reads no runs (spec F2).
  html += '<p data-testid="voice-board-evidence" style="margin:.4rem 0 0;font-size:.8rem">'
    + '<strong>Executed evidence is not read on this board.</strong> Whether a declared soak or ratchet '
    + 'ran and passed is shown per failure mode on the '
    + '<a class="deep-link" href="#/ladder" data-testid="voice-board-ladder-link">Assurance ladder</a>.</p></div>';
  if (!rows.length) {
    html += '<p class="muted">No voice inventory rows.</p></div>';
    return html;
  }
  rows.forEach(row => {
    const open = (row.id === 'sparse_ceremony' || row.id === 'passive_non_advance'
      || (row.kind === 'product_shaping_lens' && String(row.id || '').includes('front_door')))
      ? ' open' : '';
    const feat = (row.id === 'sparse_ceremony' || row.id === 'passive_non_advance')
      ? ' featured' : '';
    html += '<details class="gap-class' + feat + '" id="voice-'
      + escapeHtml(row.id || '') + '"' + open + '>';
    html += '<summary>';
    html += '<span class="gc-id">' + escapeHtml(row.id || '') + '</span>';
    html += '<span class="gc-title">' + escapeHtml(row.title || '') + '</span>';
    html += healthBadge(row.overall_health);
    if (row.kind === 'product_shaping_lens') {
      html += '<span class="badge reg">shaping lens</span>';
    }
    html += '</summary><div class="gc-body">';
    if (row.notes) {
      html += '<p class="muted" style="margin:0 0 .55rem;font-size:.8rem">'
        + escapeHtml(row.notes) + '</p>';
    }
    const lenses = row.lenses || {};
    html += '<div class="lens-grid">';
    ['static', 'dynamic', 'llm_vector'].forEach(k => {
      const lens = lenses[k];
      if (!lens) return;
      html += '<div class="lens-card"><h4>' + escapeHtml(lens.label || k) + ' '
        + healthBadge(lens.health) + '</h4>';
      html += '<p class="lens-sum">' + escapeHtml(lens.summary || '') + '</p></div>';
    });
    html += '</div>';
    // Flip related FMs with proof
    const fps = row.fm_proofs || [];
    if (fps.length) {
      html += '<p style="margin:.65rem 0 .3rem;font-weight:600;font-size:.82rem">Related FMs (flip)</p>';
      html += '<div style="overflow:auto;max-height:12rem"><table class="mode-table"><thead><tr>'
        + '<th>Failure mode</th><th>ratchet files</th><th>soak</th><th>LLM seek</th><th>lifecycle</th>'
        + '</tr></thead><tbody>';
      fps.forEach(fp => {
        const st = (fp.static || {});
        const dy = (fp.dynamic || {});
        const lv = (fp.llm_vector || {});
        html += '<tr>'
          + '<td><a href="#/laws/' + encodeURIComponent(fp.registry_id || '') + '">'
          + '<span data-as-mode="' + escapeHtml(fp.registry_id || '') + '" data-tooltip="' + escapeHtml(fp.registry_id || '') + '">' + escapeHtml(window.asModeLabel ? window.asModeLabel(fp.registry_id || '') : (fp.registry_id || '')) + '</span>' + '</a></td>'
          + '<td>' + healthBadge(st.health)
          + ' <span class="muted mono" style="font-size:.7rem">'
          + escapeHtml(String(st.count_ok ?? 0) + '/' + String(st.count_total ?? 0))
          + '</span></td>'
          + '<td>' + healthBadge(dy.health)
          + (dy.in_matrix ? ' <span class="badge reg">matrix row</span>' : '')
          + (dy.portable_seed ? ' <span class="badge reg">seed</span>' : '')
          + '</td>'
          + '<td>' + healthBadge(lv.in_last_seek ? 'searched' : 'not_searched')
          + (lv.suspect_count ? ' <span class="muted">' + escapeHtml(String(lv.suspect_count)) + ' suspects</span>' : '')
          + '</td>'
          + '<td class="mono">' + escapeHtml(fp.lifecycle || '—') + '</td></tr>';
      });
      html += '</tbody></table></div>';
    }
    html += '</div></details>';
  });
  // Compact all-FM proof honesty table
  const allp = board.all_failure_mode_proof || [];
  if (allp.length) {
    html += '<p style="margin:1rem 0 .35rem"><strong>All failure modes — declared proof</strong> '
      + '<span class="muted">(what is declared, not what ran; not every mode needs a multi-turn soak)</span></p>';
    html += '<div style="overflow:auto;max-height:16rem"><table class="mode-table"><thead><tr>'
      + '<th>Failure mode</th><th>ratchet files</th><th>soak</th><th>needs soak</th><th>plane</th>'
      + '</tr></thead><tbody>';
    allp.forEach(fp => {
      html += '<tr><td><a href="#/laws/' + encodeURIComponent(fp.registry_id || '') + '">'
        + '<span data-as-mode="' + escapeHtml(fp.registry_id || '') + '" data-tooltip="' + escapeHtml(fp.registry_id || '') + '">' + escapeHtml(window.asModeLabel ? window.asModeLabel(fp.registry_id || '') : (fp.registry_id || '')) + '</span>' + '</a></td>'
        + '<td>' + healthBadge((fp.static || {}).health) + '</td>'
        + '<td>' + healthBadge((fp.dynamic || {}).health) + '</td>'
        + '<td class="mono">' + (fp.needs_generative_soak ? 'yes' : 'no') + '</td>'
        + '<td class="mono">' + escapeHtml(fp.plane || '—') + '</td></tr>';
    });
    html += '</tbody></table></div>';
  }
  html += '<p class="muted" style="margin:.5rem 0 0;font-size:.78rem">'
    + 'LLM vector: <span class="mono">python -m __HOST_QUALITY__ daily_seek --llm --limit 8</span> '
    + '· Multi-turn: matrix.yaml + Conjecture freezes · Static: registry coverage.ratchets</p>';
  html += '</div>';
  return html;
}
function renderLensCard(lens) {
  if (!lens) return '';
  const counts = lens.counts || {};
  let body = '<div class="lens-card">';
  body += '<h4>' + escapeHtml(lens.label || lens.id || 'lens') + ' '
    + healthBadge(lens.health) + '</h4>';
  body += '<p class="lens-sum">' + escapeHtml(lens.summary || '') + '</p>';

  if (lens.id === 'static') {
    const rats = (lens.ratchets || []).slice(0, 8);
    const findings = (lens.findings || []).slice(0, 10);
    const probes = (lens.probes || []).slice(0, 8);
    if (rats.length) {
      body += '<p style="margin:0 0 .2rem;font-weight:600">Ratchets</p><ul class="compact">';
      rats.forEach(r => {
        body += '<li><span class="mono">' + escapeHtml(r.path || '') + '</span> '
          + (r.exists ? healthBadge('present') : healthBadge('missing'))
          + ' <span class="muted">' + escapeHtml(r.kind || '') + '</span></li>';
      });
      body += '</ul>';
    }
    if (probes.length) {
      body += '<p style="margin:.4rem 0 .2rem;font-weight:600">Contract probes</p><ul class="compact">';
      probes.forEach(p => {
        body += '<li><span class="mono">' + escapeHtml(p.id || '') + '</span> '
          + healthBadge(p.health || (p.ok ? 'ok' : 'gap'))
          + ' — ' + escapeHtml((p.detail || '').slice(0, 120)) + '</li>';
      });
      body += '</ul>';
    }
    if (findings.length) {
      body += '<p style="margin:.4rem 0 .2rem;font-weight:600">Findings / signals</p><ul class="compact">';
      findings.forEach(f => {
        const loc = (f.path || '') + (f.line ? (':' + f.line) : '');
        body += '<li><span class="mono">' + escapeHtml(loc) + '</span> '
          + healthBadge(f.severity === 'high' ? 'gap' : 'partial')
          + ' <span class="muted">' + escapeHtml(f.pattern || '') + '</span>'
          + (f.snippet ? '<br><span class="muted">' + escapeHtml(f.snippet) + '</span>' : '')
          + '</li>';
      });
      body += '</ul>';
    } else if (!rats.length && !probes.length) {
      body += '<p class="empty-note">No static probes for this class yet.</p>';
    }
  } else if (lens.id === 'llm_vector') {
    const suspects = (lens.suspects || []).slice(0, 12);
    if (lens.how_to_refresh) {
      body += '<p class="muted" style="margin:0 0 .35rem;font-size:.72rem">'
        + 'Refresh: <span class="mono">' + escapeHtml(lens.how_to_refresh) + '</span></p>';
    }
    if (suspects.length) {
      body += '<ul class="compact">';
      suspects.forEach(s => {
        body += '<li><span class="mono">' + escapeHtml(s.path || '') + '</span> '
          + healthBadge(s.risk === 'high' ? 'gap' : (s.risk || 'partial'))
          + (s.already_ratcheted ? ' <span class="badge pass">ratcheted</span>' : '')
          + '<br><span class="muted">' + escapeHtml((s.why || '').slice(0, 140))
          + ' · ' + escapeHtml(s.source || '') + ' · ' + modeLabelHtml(s.registry_id)
          + '</span></li>';
      });
      body += '</ul>';
    } else {
      body += '<p class="empty-note">'
        + (counts.modes_covered
          ? 'No suspects for related FMs in last daily_seek.'
          : 'Related FMs not in last daily_seek scope — run daily_seek with those modes.')
        + '</p>';
    }
  } else if (lens.id === 'behaviour') {
    const fms = (lens.related_fms || []).slice(0, 10);
    const cells = (lens.surface_empty_cells || []).slice(0, 8);
    const sketches = (lens.path_sketches || []).slice(0, 3);
    if (fms.length) {
      body += '<p style="margin:0 0 .2rem;font-weight:600">Related FMs</p><ul class="compact">';
      fms.forEach(f => {
        body += '<li><a class="deep-link" href="#/laws/'
          + encodeURIComponent(f.registry_id || '') + '">'
          + modeLabelHtml(f.registry_id) + '</a> '
          + healthBadge(f.seek_health || f.lifecycle || 'unknown')
          + ' <span class="muted">' + escapeHtml(f.lifecycle || '') + '</span></li>';
      });
      body += '</ul>';
    }
    if (cells.length) {
      body += '<p style="margin:.4rem 0 .2rem;font-weight:600">Surface empty/partial (sample)</p><ul class="compact">';
      cells.forEach(c => {
        body += '<li><span class="mono">' + escapeHtml(c.surface || '') + '</span> × '
          + modeLabelHtml(c.registry_id) + ' '
          + healthBadge(c.status || 'empty') + '</li>';
      });
      body += '</ul>';
    }
    if (sketches.length) {
      body += '<p style="margin:.4rem 0 .2rem;font-weight:600">Path sketches</p><ul class="compact">';
      sketches.forEach(s => {
        body += '<li><strong>' + '<span data-as-mode="' + escapeHtml(s.registry_id || '') + '" data-tooltip="' + escapeHtml(s.registry_id || '') + '">' + escapeHtml(window.asModeLabel ? window.asModeLabel(s.registry_id || '') : (s.registry_id || '')) + '</span>' + '</strong><br>'
          + '<span class="muted">' + escapeHtml((s.path_sketch || '').slice(0, 220))
          + '</span></li>';
      });
      body += '</ul>';
    }
    if (!fms.length && !cells.length) {
      body += '<p class="empty-note">No behaviour join data yet.</p>';
    }
  }
  body += '</div>';
  return body;
}
function renderLaundryGapBoard(board) {
  if (!board || board.error) {
    return '<div class="gap-board"><p class="muted">'
      + escapeHtml((board && board.error) || 'Laundry gap board unavailable')
      + '</p></div>';
  }
  const classes = board.classes || [];
  let html = '<div class="gap-board" id="laundryGapBoard">';
  html += '<div class="gb-head"><h3>Multi-lens gap board</h3>';
  html += '<p class="muted" style="margin:0;font-size:.82rem;line-height:1.45">'
    + escapeHtml(board.doctrine || '')
    + ' · Featured: <span class="mono">if_else_policy_on_freetext</span> '
    + '(if-then-else poison)</p></div>';
  if (!classes.length) {
    html += '<p class="muted">No laundry classes in inventory.</p></div>';
    return html;
  }
  classes.forEach(cls => {
    const open = cls.featured || cls.id === 'if_else_policy_on_freetext' ? ' open' : '';
    const feat = cls.featured ? ' featured' : '';
    html += '<details class="gap-class' + feat + '" id="gap-'
      + escapeHtml(cls.id || '') + '"' + open + '>';
    html += '<summary>';
    html += '<span class="gc-id">' + escapeHtml(cls.id || '') + '</span>';
    html += '<span class="gc-title">' + escapeHtml(cls.title || '') + '</span>';
    html += healthBadge(cls.overall_health);
    html += '<span class="badge reg">score ' + escapeHtml(String(cls.gap_score ?? 0)) + '</span>';
    if (cls.a_numbers && cls.a_numbers.length) {
      html += '<span class="muted" style="font-size:.72rem">'
        + escapeHtml(cls.a_numbers.join(' · ')) + '</span>';
    }
    html += '</summary>';
    html += '<div class="gc-body">';
    if (cls.notes) {
      html += '<p class="muted" style="margin:0 0 .55rem;font-size:.8rem">'
        + escapeHtml(cls.notes) + '</p>';
    }
    const lenses = cls.lenses || {};
    html += '<div class="lens-grid">';
    html += renderLensCard(lenses.static);
    html += renderLensCard(lenses.llm_vector);
    html += renderLensCard(lenses.behaviour);
    html += '</div></div></details>';
  });
  html += '</div>';
  return html;
}
function bindLaundryGapJumps(root) {
  if (!root) return;
  root.querySelectorAll('[data-gap-jump]').forEach(tr => {
    tr.addEventListener('click', (ev) => {
      if (ev.target && ev.target.closest && ev.target.closest('a')) return;
      const id = tr.getAttribute('data-gap-jump');
      if (!id) return;
      const el = document.getElementById('gap-' + id);
      if (el) {
        el.open = true;
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });
}
async function loadProgram(catId) {
  window._programId = catId;
  const title = document.getElementById('progTitle');
  const lead = document.getElementById('progLead');
  const body = document.getElementById('progBody');
  const patch = document.getElementById('progPatch');
  try {
    let snap = window._qcSnapshot;
    if (!snap) {
      const data = await loadQualitySnapshot({});
      snap = (data && data.snapshot) || {};
    }
    const cats = snap.quality_categories || [];
    // The project's declaration names the program; what the run reports adds to it, never replaces it.
    const declared = await fetch('/api/registry' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).then(r => r.programs || []).catch(() => []);
    const found = declared.find(x => x && x.id === catId) || null;
    const c = found ? { ...(cats.find(x => x && x.id === catId) || {}), ...found } : { id: catId, name: catId };
    // A snapshot that could not be read is not a host that declares nothing.
    const unread = !Object.keys(snap).length;
    const isRuntime = String(c.kind || '') === 'runtime_proof_program';
    // A program is how one context assures one concern: the host's category map says
    // which concern and which context; nothing here infers them.
    const isMethod = c.role === 'method';
    if (title) title.textContent = c.name || catId;
    if (lead) lead.innerHTML = '<strong>' + escapeHtml(c.question || 'Quality program') + '</strong>';
    // Engineering doctrine lives in the active engineering context, not on each program.
    if (patch) patch.style.display = 'none';
    const invRoot = snap.program_inventories || {};
    const invProg = (invRoot.programs || {})[catId] || null;
    let html = '';
    // What the program is: the concern it assures and the context it was written for. These are facts
    // about the program, not explanation, so they stay in the page rather than behind the ⓘ.
    const crumb = isMethod ? 'Coverage · the assurance method\'s own program'
      : 'Knowledge / Programs' + (c.context ? ' / ' + c.context : '');
    html += '<div data-testid="program-identity" style="margin:0 0 .7rem;font-size:13px">'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(crumb) + '</div>'
      + (c.concern ? '<div>' + (isMethod ? 'Assures the assurance itself: ' : 'Assures ') + '<strong>' + escapeHtml(c.concern) + '</strong>'
        + (Array.isArray(c.domains) && c.domains.length ? ' <span class="muted">· ' + escapeHtml(c.domains.map(d => d.charAt(0).toUpperCase() + d.slice(1)).join(' · ')) + '</span>' : '') + '</div>'
        : '<div class="muted">' + (found ? 'The project\'s declaration does not state which concern this program assures.'
          : unread ? 'No assurance snapshot could be read, so what this program assures cannot be shown.'
          : 'This project does not declare this program (conjecture.yaml: programs).') + '</div>')
      + '</div>';
    // Program overview narrative (from quality_category_map)
    html += '<div class="card" style="margin:0 0 .85rem;padding:.75rem .85rem;background:#fafafa">';
    html += '<p style="margin:0 0 .4rem;font-size:.8rem">'
      + (isRuntime
        ? '<span class="badge partial">measures proof</span> — counts where each failure mode has been shown not to happen; it adds no failure modes of its own'
        : '<span class="badge pass">classifies failure modes</span> for this program\'s objective')
      + '</p>';
    if (c.overview) {
      html += '<p style="margin:0;font-size:.88rem;line-height:1.5;color:#3f3f46">'
        + escapeHtml(c.overview) + '</p>';
    }
    // Each kind of proof the program counts, named in the reader's terms; an unnamed one shows its id.
    const LAYER = { static_ratchets: 'checks that read the code', multi_turn_proof: 'multi-turn conversations driven on the real path', join_seek_live: 'checks against the live records', daily_fm_seek: 'the daily search for each failure mode' };
    if (isRuntime && Array.isArray(c.runtime_layers) && c.runtime_layers.length) {
      html += '<p style="margin:.5rem 0 0;font-size:.8rem" class="muted">Proof it counts: '
        + escapeHtml(c.runtime_layers.map(l => LAYER[l] || l).join(' · ')) + '</p>';
    }
    // A program may declare the failure families it assures; its rows are then the registry's
    // modes in those families, and the complete inventory stays the body of knowledge's.
    // A program may declare which areas of a generalised assurance grid it addresses, and how far.
    // That is the program's scope; it never says an area is verified.
    const areaDecl = c.addresses_areas && Array.isArray(c.addresses_areas.areas) ? c.addresses_areas : null;
    if (areaDecl && areaDecl.areas.length) {
      html += '<div data-testid="program-areas" style="margin:.6rem 0 0">'
        + '<p style="margin:0 0 .3rem;font-size:.82rem"><strong>Areas addressed</strong>'
        + (areaDecl.grid ? ' <span class="muted">· ' + escapeHtml(areaDecl.grid) + '</span>' : '') + '</p>'
        + '<table class="mode-table"><thead><tr><th>area</th><th>program scope</th><th>mechanisms</th></tr></thead><tbody>'
        + areaDecl.areas.map(a => '<tr><td>' + escapeHtml(a.area || '') + '</td>'
          + '<td><span class="badge ' + (a.scope === 'substantial' ? 'reg' : 'partial') + '">' + escapeHtml(a.scope || 'not stated') + '</span></td>'
          + '<td style="font-size:.78rem">' + escapeHtml((a.mechanisms || []).join(' · ')) + '</td></tr>').join('')
        + '</tbody></table>'
        + '<p class="muted" style="margin:.3rem 0 0;font-size:.78rem" data-testid="program-areas-caption">This maps the program\'s scope. It does not say that any area is verified or sealed; that is what evidence and the assurance ladder show.</p>'
        + '</div>';
    }
    // A program may declare its members by its assurance objective: direct failures of what it
    // assures, and supporting failures whose evidence bears on it. Membership only selects from
    // the registry and is many-to-many; the complete list stays the body of knowledge's.
    const mem = c.membership && typeof c.membership === 'object' ? c.membership : null;
    if (c.objective || mem) {
      const nDirect = mem && Array.isArray(mem.direct) ? mem.direct.length : 0;
      const nSupport = mem && Array.isArray(mem.supporting) ? mem.supporting.length : 0;
      html += '<p data-testid="program-membership" style="margin:.55rem 0 0;font-size:.82rem;color:#3f3f46">'
        + (c.objective ? '<strong>Objective.</strong> ' + escapeHtml(String(c.objective).trim()) + '<br>' : '')
        + (mem ? 'Members are chosen by its assurance objective, not by the domain or family of a failure mode: <strong>'
          + nDirect + '</strong> direct and <strong>' + nSupport + '</strong> supporting. A failure mode can belong to other programs as well. '
          + (mem.status ? 'Membership <span class="badge ' + (mem.status === 'accepted' ? 'reg' : 'partial') + '">' + escapeHtml(mem.status) + '</span>'
            + (mem.caveat ? ', ' + escapeHtml(mem.caveat) : '') + '. ' : '') : '')
        + 'The complete list is the body of knowledge\'s (<a class="deep-link" href="#/laws">Knowledge → Failure modes</a>).</p>';
      if (c.within && c.within.program) {
        html += '<p class="muted" style="margin:.3rem 0 0;font-size:.78rem">Within <strong>' + escapeHtml(c.within.program) + '</strong>'
          + (c.within.capability ? ', part of ' + escapeHtml(c.within.capability) : '') + '.</p>';
      }
    }
    html += '</div>';
    html += '<div class="prog-tools">';
    html += '<a class="deep-link" href="#/programs">All programs</a>';
    html += '<a class="deep-link" href="#/laws">All failure modes</a>';
    if (catId === 'cognitive_authority') {
      html += '<a class="deep-link" href="#/seek">Observe</a>';
    }
    if (catId === 'surface_law_coverage') {
      html += '<a class="deep-link" href="#/seek">Run Coverage battery</a>';
      html += '<a class="deep-link" href="#/surface-map">Surface map</a>';
      html += '<span class="badge reg">static · multi-turn · join/live</span>';
    }
    if (catId === 'code_poison_laundry') {
      html += '<span class="badge open">no laundry / regex as sole NL</span>';
      html += '<a class="deep-link" href="#" data-testid="program-jump-gaps" data-scroll-to="gap-if_else_policy_on_freetext">If-else poison gaps ↓</a>';
    }
    if (catId === 'product_voice') {
      html += '<span class="badge partial">product shaping · voice FMs</span>';
      html += '<a class="deep-link" href="#" data-testid="program-jump-proof-board" data-scroll-to="voiceProofBoard">Proof board ↓</a>';
    }
    html += '</div>';
    if (catId === 'surface_law_coverage') {
      html += '<div id="progSurfaceEmbed"></div>';
    }
    html += renderInventoryTables(invProg, catId);
    if (catId === 'product_voice') {
      const vboard = snap.voice_proof_board
        || (invProg && invProg.proof_board)
        || null;
      html += renderVoiceProofBoard(vboard);
    }
    if (catId === 'code_poison_laundry') {
      const board = snap.laundry_gap_board
        || (invProg && invProg.gap_board)
        || null;
      html += renderLaundryGapBoard(board);
      html += '<div class="do-dont" style="margin-top:.75rem"><div class="col do"><h4>Seal shape</h4><ul>'
        + '<li>Classifier enums + allow-tables</li>'
        + '<li>Finite chip send_text</li>'
        + '<li>Named ratchet that fails without the seal</li>'
        + '</ul></div><div class="col dont"><h4>Forbidden</h4><ul>'
        + '<li>Growing phrase / synonym lists for meaning</li>'
        + '<li>Regex as sole NL arbiter</li>'
        + '<li>If-then-else policy ladders on free text</li>'
        + '<li>Fail-soft multi-option prose menus</li>'
        + '</ul></div></div>';
    }
    if (body) body.innerHTML = html;
    // In-page jumps scroll without touching the hash: a hash change would route away from this page.
    if (body) body.querySelectorAll('[data-scroll-to]').forEach(a => {
      a.onclick = (ev) => {
        ev.preventDefault();
        const t = document.getElementById(a.getAttribute('data-scroll-to'));
        if (t) { if ('open' in t) t.open = true; t.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      };
    });
    if (catId === 'code_poison_laundry') {
      bindLaundryGapJumps(body);
    }
    if (catId === 'surface_law_coverage') {
      const emb = document.getElementById('progSurfaceEmbed');
      renderSurfaceCoverageStats(snap, emb);
    }
  } catch (e) {
    if (body) body.innerHTML = '<p class="muted">' + escapeHtml(String(e)) + '</p>';
  }
}
function renderSurfaceCoverageStats(snap, el) {
  if (!el) return;
  const s = snap.summary || {};
  const sc = ((snap.surface_coverage || {}).summary) || {};
  const cells = sc.cells != null ? sc.cells : s.surface_coverage_cells;
  const empty = sc.empty != null ? sc.empty : s.surface_coverage_empty;
  const sealed = sc.sealed != null ? sc.sealed : s.surface_coverage_sealed;
  const partial = sc.partial != null ? sc.partial : s.surface_coverage_partial;
  const pct = sc.coverage_pct_any_proof != null
    ? sc.coverage_pct_any_proof
    : s.surface_coverage_pct_any;
  const pkgRed = s.package_path_red_count != null
    ? s.package_path_red_count
    : (sc.package_path_red || 0);
  if (cells == null && empty == null) {
    el.innerHTML = '<p class="muted">Surface coverage not in this snapshot.</p>';
    return;
  }
  const pctN = Number(pct || 0);
  const barCls = pctN < 10 ? 'bad' : (pctN < 40 ? 'warn' : '');
  const width = Math.max(0, Math.min(100, pctN));
  el.innerHTML =
    '<div class="stat-cards">'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(cells ?? '—')) + '</div><div class="l">surface×FM cells</div></div>'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(sealed ?? '—')) + '</div><div class="l">sealed cells</div></div>'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(partial ?? '—')) + '</div><div class="l">partial</div></div>'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(empty ?? '—')) + '</div><div class="l">empty (red debt)</div></div>'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(pctN)) + '%</div><div class="l">any-proof coverage</div></div>'
    + '<div class="stat-card"><div class="n">' + escapeHtml(String(pkgRed)) + '</div><div class="l">package-path red</div></div>'
    + '</div>'
    + '<div class="cov-bar ' + barCls + '" title="coverage_pct_any_proof"><i style="width:' + width + '%"></i></div>'
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">'
    + 'Empty cells stay red until a path-faithful ratchet or Conjecture freeze joins the surface. '
    + '<a class="deep-link" href="#/surface-map">Surface map</a>'
    + '</p>';
}
async function loadLaws(focusId) {
  const st = document.getElementById('status');
  try {
    let snap = window._qcSnapshot;
    if (!snap) {
      const data = await loadQualitySnapshot({});
      snap = (data && data.snapshot) || null;
    }
    if (!snap) {
      document.getElementById('lawsBody').innerHTML =
        '<tr><td colspan="8" class="muted">Snapshot unavailable — run from monorepo.</td></tr>';
      return;
    }
    window._lawsAll = snap.laws || [];
    await loadFmSources();
    renderLawsTable(focusId || window._lawFocusId);
    st.textContent = 'laws registry ' + window._lawsAll.length
      + ' · lifecycle-sealed ' + ((snap.summary || {}).modes_lifecycle_sealed
        != null ? (snap.summary || {}).modes_lifecycle_sealed : (snap.summary || {}).modes_sealed || 0)
      + ' · surface-proven ' + ((snap.summary || {}).modes_surface_proven != null
        ? (snap.summary || {}).modes_surface_proven : '—')
      + ' · overclaim ' + ((snap.summary || {}).modes_lifecycle_overclaim != null
        ? (snap.summary || {}).modes_lifecycle_overclaim : '—');
  } catch (e) {
    st.textContent = String(e);
  }
}
function _lawCategories(r) {
  if (Array.isArray(r.categories) && r.categories.length) {
    return r.categories.map(String);
  }
  if (r.category) return [String(r.category)];
  // A mode in no program has no category; it is not an authority mode by default.
  return [];
}
// Where each failure mode comes from: the project's own registry, or a pack Conjecture ships.
// Read once from the registry and the installed packs; a mode of the project's own that a pack also
// carries says so, so a shipped generalisation is never mistaken for the project's record or back.
async function loadFmSources() {
  if (window._fmSrc) return window._fmSrc;
  const [reg, pk] = await Promise.all([
    fetch('/api/registry' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).catch(() => ({})),
    fetch('/api/packs').then(r => r.json()).catch(() => ({}))]);
  const prov = {}, inPack = {};
  (reg.failure_modes || []).forEach(m => { prov[m.key] = m.provenance || ''; });
  (pk.installed || []).forEach(p => (p.keys || []).forEach(k => { (inPack[k] = inPack[k] || []).push(p.name); }));
  window._fmSrc = { prov, inPack, project: reg.project || 'this project' };
  return window._fmSrc;
}
function fmSourceHtml(rid) {
  const s = window._fmSrc;
  if (!s) return '—';
  const p = s.prov[rid], packs = s.inPack[rid] || [];
  const own = '<span class="badge" style="background:#18181b;color:#fff;margin:0 2px 2px 0">' + escapeHtml(s.project) + '</span>';
  const lib = n => '<span class="badge" style="background:#f4f4f5;color:#3f3f46;margin:0 2px 2px 0">Conjecture · ' + escapeHtml(n.replace(/_/g, ' ')) + '</span>';
  if (p === 'local' || p === 'project') return own + (packs.length ? '<div class="muted" style="font-size:11px">also shipped in ' + packs.map(n => escapeHtml(n.replace(/_/g, ' '))).join(', ') + '</div>' : '');
  if (p) return lib(p);
  return packs.length ? lib(packs[0]) : '—';
}
function renderLawsCategoryPills() {
  const el = document.getElementById('lawsCategoryPills');
  if (!el) return;
  const all = window._lawsAll || [];
  const order = ['authority', 'laundry', 'antipattern', 'voice', 'purity', 'memory'];
  const counts = {};
  order.forEach(c => { counts[c] = 0; });
  all.forEach(r => {
    _lawCategories(r).forEach(c => {
      counts[c] = (counts[c] || 0) + 1;
    });
  });
  const catSel = document.getElementById('lawsCategory');
  const cur = catSel ? catSel.value : '';
  let html = '<span class="muted" style="font-size:.75rem;margin-right:.25rem">Program:</span>'
    + '<button type="button" class="secondary laws-cat-pill' + (!cur ? ' active-pill' : '')
    + '" data-cat="" style="font-size:.78rem" title="All failure modes">all ('
    + all.length + ')</button>';
  order.forEach(c => {
    const n = counts[c] || 0;
    if (!n && c !== 'authority') return;
    const on = cur === c ? ' active-pill' : '';
    html += '<button type="button" class="secondary laws-cat-pill' + on
      + '" data-cat="' + escapeHtml(c) + '" style="font-size:.78rem" title="Filter by category '
      + escapeHtml(c) + '">'
      + escapeHtml(c) + ' (' + n + ')</button>';
  });
  el.innerHTML = html;
  el.querySelectorAll('.laws-cat-pill').forEach(btn => {
    btn.onclick = () => {
      if (catSel) catSel.value = btn.getAttribute('data-cat') || '';
      renderLawsTable(window._lawFocusId);
    };
  });
}
function renderLawsPlanePills() {
  const el = document.getElementById('lawsPlanePills');
  if (!el) return;
  const all = window._lawsAll || [];
  const counts = {};
  all.forEach(r => {
    const p = String(r.plane || '—');
    counts[p] = (counts[p] || 0) + 1;
  });
  const planeSel = document.getElementById('lawsPlane');
  const cur = planeSel ? planeSel.value : '';
  const planes = Object.keys(counts).sort();
  let html = '<span class="muted" style="font-size:.75rem;margin-right:.25rem">Slice:</span>'
    + '<button type="button" class="secondary laws-plane-pill' + (!cur ? ' active-pill' : '')
    + '" data-plane="" style="font-size:.78rem" title="All slices">any slice</button>';
  planes.forEach(p => {
    const on = cur === p ? ' active-pill' : '';
    html += '<button type="button" class="secondary laws-plane-pill' + on
      + '" data-plane="' + escapeHtml(p) + '" style="font-size:.78rem" title="Control-plane slice: '
      + escapeHtml(p) + ' (not a quality category)">'
      + 'slice:' + escapeHtml(p) + ' (' + counts[p] + ')</button>';
  });
  el.innerHTML = html;
  el.querySelectorAll('.laws-plane-pill').forEach(btn => {
    btn.onclick = () => {
      if (planeSel) planeSel.value = btn.getAttribute('data-plane') || '';
      renderLawsTable(window._lawFocusId);
    };
  });
}
function renderLawsTable(focusId) {
  const q = (document.getElementById('lawsQ').value || '').toLowerCase();
  const life = document.getElementById('lawsLife').value;
  const cat = (document.getElementById('lawsCategory') || {}).value || '';
  const plane = (document.getElementById('lawsPlane') || {}).value || '';
  const health = document.getElementById('lawsHealth').value;
  const soakOnly = document.getElementById('lawsSoakOnly').checked;
  const surfaceRed = !!(document.getElementById('lawsSurfaceRed') || {}).checked;
  const all = window._lawsAll || [];
  const rows = all.filter(r => {
    const cats = _lawCategories(r);
    if (cat && cats.indexOf(cat) < 0) return false;
    if (plane && String(r.plane || '') !== plane) return false;
    if (life && String(r.lifecycle || '') !== life) return false;
    if (health && String(r.seek_health || '') !== health) return false;
    if (soakOnly && !r.needs_generative_soak) return false;
    if (surfaceRed && !r.surface_red && !(Number(r.surface_empty || 0) > 0)) return false;
    if (q) {
      const hay = (
        (r.registry_id || '') + ' ' + (r.failure_mode || '') + ' ' + (r.plane || '')
        + ' ' + (r.family || '') + ' ' + cats.join(' ')
        + ' ' + ((r.incidents || []).join(' '))
      ).toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  // Prefer category then id when filtering; else slice then id
  rows.sort((a, b) => {
    if (cat) {
      return String(a.registry_id || '').localeCompare(String(b.registry_id || ''));
    }
    const pa = String(a.plane || ''), pb = String(b.plane || '');
    if (pa !== pb) return pa.localeCompare(pb);
    return String(a.registry_id || '').localeCompare(String(b.registry_id || ''));
  });
  const meta = document.getElementById('lawsMeta');
  if (meta) {
    meta.textContent = 'showing ' + rows.length + ' of ' + all.length
      + ' failure modes'
      + (cat ? ' · category=' + cat : '')
      + (plane ? ' · slice=' + plane : '');
  }
  renderLawsCategoryPills();
  renderLawsPlanePills();
  const body = document.getElementById('lawsBody');
  body.innerHTML = rows.map(r => {
    const rid = r.registry_id || '';
    const miss = (r.ratchets_missing || []).length;
    const sel = focusId && focusId === rid ? ' selected' : '';
    const emptyN = r.surface_empty != null ? String(r.surface_empty) : '—';
    const cats = _lawCategories(r);
    const catBadges = cats.map(c => {
      const cls = (c === 'laundry' || c === 'antipattern') ? 'open'
        : (c === 'memory' ? 'partial' : (c === 'voice' ? 'reg' : 'pass'));
      return '<span class="badge ' + cls + '" style="margin:0 2px 2px 0">' + escapeHtml(c) + '</span>';
    }).join('');
    const planeBadge = r.plane === 'memory'
      ? '<span class="badge partial">' + escapeHtml(r.plane) + '</span>'
      : '<span class="mono">' + escapeHtml(r.plane || '—') + '</span>';
    return '<tr class="' + sel + '" data-rid="' + escapeHtml(rid) + '">'
      + '<td><a href="#/laws/' + encodeURIComponent(rid) + '">' + modeLabelHtml(rid) + '</a></td>'
      + '<td data-testid="fm-source-' + escapeHtml(rid) + '">' + fmSourceHtml(rid) + '</td>'
      + '<td>' + (catBadges || '—') + '</td>'
      + '<td>' + planeBadge + '</td>'
      + '<td title="Doctrine/unit claim only — not surface board">' + escapeHtml(r.lifecycle || '') + '</td>'
      + '<td>' + inventoryBadge(r) + '</td>'
      + '<td>' + healthBadge(r.seek_health) + '</td>'
      + '<td>' + surfaceProofBadge(r) + '</td>'
      + '<td class="mono" title="Surfaces with no proof for this FM">' + escapeHtml(emptyN) + '</td>'
      + '<td>' + (r.needs_generative_soak ? 'yes' : 'no') + '</td>'
      + '<td class="mono">' + (r.matrix_modes || []).length + '</td>'
      + '<td class="mono">' + (r.seek_edges || []).length + '</td>'
      + '<td class="mono">' + (r.ratchet_count || 0)
      + (miss ? ' <span class="badge open">⚠' + miss + '</span>' : '') + '</td>'
      + '<td><a class="deep-link" href="#/seek?registry=' + encodeURIComponent(rid) + '">Observe</a></td>'
      + '</tr>';
  }).join('') || '<tr><td colspan="14" class="muted">No modes match filters — click <strong>Show all</strong> or clear category/slice.</td></tr>';
  body.querySelectorAll('tr[data-rid]').forEach(tr => {
    tr.onclick = (e) => {
      if (e.target.tagName === 'A') return;
      const rid = tr.getAttribute('data-rid');
      location.hash = '#/laws/' + encodeURIComponent(rid);
    };
  });
  if (focusId) showLawDetail(focusId);
}
function showLawDetail(rid) {
  window._lawFocusId = rid;
  const row = (window._lawsAll || []).find(r => r.registry_id === rid);
  const card = document.getElementById('lawDetailCard');
  if (!row) {
    card.style.display = 'none';
    return;
  }
  card.style.display = 'block';
  document.getElementById('lawDetailTitle').textContent = rid + ' — ' + (row.failure_mode || '');
  document.getElementById('lawDetailSeekLink').href = '#/seek?registry=' + encodeURIComponent(rid);
  let html = '<table class="kv">';
  const fields = [
    ['1. Failure mode', rid + ' — ' + (row.failure_mode || '')],
    ['2. Categories (browse)', (_lawCategories(row).join(', ') || 'none')],
    ['3. Control-plane slice', row.plane || '—'],
    ['4. Incidents we track', (row.incidents || []).join(', ') || '—'],
    ['5. Mitigations in code (ratchets)', (row.ratchet_count != null ? row.ratchet_count : '—')
      + ((row.ratchets_missing || []).length
        ? ' · missing: ' + (row.ratchets_missing || []).join(', ')
        : '')],
    ['6. Named in book?', row.lifecycle || '—'],
    ['7. Honest status (after observation)', row.inventory_status || '—'],
    ['   overclaim?', row.lifecycle_overclaim
      ? 'YES — book says sealed but 0 surfaces proven'
      : 'no'],
    ['8. Observe battery', row.seek_health || '—'],
    ['   observe note', row.seek_health_note || '—'],
    ['9. Proven on product surfaces', row.surface_any_pct != null ? row.surface_any_pct + '%' : '—'],
    ['   still open (surfaces)', row.surface_empty != null ? row.surface_empty : '—'],
    ['   sealed / partial cells', (row.surface_sealed != null ? row.surface_sealed : '—')
      + ' / ' + (row.surface_partial != null ? row.surface_partial : '—')],
    ['Needs multi-turn soak?', row.needs_generative_soak ? 'yes' : 'no'],
    ['Matrix / edges', ((row.matrix_modes || []).join(', ') || '—')
      + ' · edges: ' + ((row.seek_edges || []).join(', ') || '—')],
  ];
  fields.forEach(f => {
    html += '<tr><th>' + escapeHtml(f[0]) + '</th><td class="mono">' + escapeHtml(String(f[1])) + '</td></tr>';
  });
  html += '</table>';
  const rel = row.related_checks || [];
  if (rel.length) {
    html += '<p style="margin:.65rem 0 .35rem"><strong>Observation checks</strong></p><ul>';
    rel.forEach(c => {
      html += '<li><span class="badge ' + (c.status === 'pass' ? 'pass' : (c.status === 'fail' || c.status === 'error' ? 'fail' : 'reg')) + '">'
        + escapeHtml(c.status) + '</span> <span class="layer-pill">' + escapeHtml(c.layer || '') + '</span> '
        + '<span class="mono">' + escapeHtml(c.check_id || '') + '</span> — ' + escapeHtml(c.title || '') + '</li>';
    });
    html += '</ul>';
  }
  html += '<p class="muted" style="margin:.5rem 0 0;font-size:.82rem">'
    + '<a class="deep-link" href="#/candidates?mode=' + encodeURIComponent(rid) + '">Author from this mode</a> · '
    + '<a class="deep-link" href="#/seek?registry=' + encodeURIComponent(rid) + '">Observe this mode</a></p>';
  const note = window._asPatchNote || ((window._qcSnapshot || {}).agent_patching_note || {}).short
    || 'No engineering context declared (conjecture.yaml: engineering_context).';
  html += '<div class="patch-banner" style="margin-top:.75rem">'
    + '<strong>When mitigating</strong>, engineering guidance from the active engineering context: '
    + '<span>' + escapeHtml(note) + '</span> <a class="deep-link" href="#/constitution-remediation">Remediation protocol</a></div>';
  // The entry's classification and who decided each part of it (draft until a person does). The
  // table re-renders this card when its data arrives; a classification already read is kept in
  // place rather than removed and fetched again, so the card does not lose it for a moment.
  window._lawCls = window._lawCls || {};
  document.getElementById('lawDetailBody').innerHTML = (window._lawCls[rid] || '') + html;
  if (!window._lawCls[rid] && typeof window.asClassification === 'function') window.asClassification(rid).then(c => {
    if (!c) return;
    window._lawCls[rid] = c;
    const body = document.getElementById('lawDetailBody');
    if (window._lawFocusId === rid && body && !body.querySelector('[data-testid="entry-classification"]')) body.insertAdjacentHTML('afterbegin', c);
  }).catch(() => {});
}
async function loadSeek(filterReg) {
  const st = document.getElementById('status');
  try {
    const r = await fetch('/api/law-seek');
    const data = await r.json();
    window._seekData = data;
    renderSeek(data, filterReg || window._seekFilterReg);
    if (data.passed === true) setSeekChrome('observation: PASS', true);
    else if (data.passed === false) setSeekChrome('observation: FAIL', false);
    st.textContent = data.ran ? 'seek ran' : (data.ok ? 'seek loaded' : (data.error || 'seek empty'));
  } catch (e) {
    st.textContent = String(e);
  }
}
function renderSeek(data, filterReg) {
  const report = (data && data.report) || {};
  const sum = report.summary || {};
  const stats = document.getElementById('seekStats');
  const passed = data && data.passed;
  const cards = [
    ['result', passed === true ? 'PASS' : (passed === false ? 'FAIL' : '—'), 'overall'],
    ['pass', sum.pass || 0, 'checks pass'],
    ['fail', sum.fail || 0, 'checks fail'],
    ['error', sum.error || 0, 'errors'],
    ['skip', sum.skip || 0, 'skipped'],
    ['ms', report.duration_ms || '—', 'duration ms'],
    ['modes', (report.mode_board || []).length, 'mode board'],
    ['open', (report.open_work || []).length, 'open work'],
  ];
  stats.innerHTML = cards.map(c =>
    '<div class="stat-card"><div class="n">' + escapeHtml(String(c[1])) + '</div>'
    + '<div class="l">' + escapeHtml(c[2]) + '</div></div>'
  ).join('');
  document.getElementById('seekMeta').textContent =
    (report.started_at || '') + ' → ' + (report.finished_at || '')
    + (data.artifact_dir ? ' · ' + data.artifact_dir : '');
  // Mode board
  const mb = report.mode_board || [];
  document.getElementById('seekModeBody').innerHTML = mb.map(r => {
    const rid = r.registry_id || '';
    const miss = (r.ratchets_missing || []).length;
    return '<tr><td><a href="#/laws/' + encodeURIComponent(rid) + '">'
      + modeLabelHtml(rid) + '</a></td>'
      + '<td>' + escapeHtml(r.lifecycle || '') + '</td>'
      + '<td>' + (r.needs_generative_soak ? 'yes' : 'no') + '</td>'
      + '<td class="mono">' + (r.matrix_modes || []).length + '</td>'
      + '<td class="mono">' + (r.seek_edges || []).length + '</td>'
      + '<td class="mono">' + (r.ratchet_count || 0) + (miss ? ' ⚠' : '') + '</td></tr>';
  }).join('') || '<tr><td colspan="6" class="muted">No mode board — run Seek.</td></tr>';
  // Checks
  window._seekChecks = report.checks || [];
  window._seekFilterReg = filterReg || '';
  if (filterReg) {
    const sq = document.getElementById('seekQ');
    if (sq && !sq.value) sq.value = filterReg;
  }
  renderSeekChecks();
  // Open work
  const open = report.open_work || [];
  const ow = document.getElementById('seekOpenWork');
  if (!open.length) ow.innerHTML = '<p class="bl-empty">Empty queue.</p>';
  else {
    ow.innerHTML = '<ul style="margin:0;padding-left:1.1rem">' + open.slice(0, 40).map(w => {
      const rid = w.registry_id || '';
      return '<li><span class="mono">' + escapeHtml(w.kind || '') + '</span> '
        + (rid ? '<a class="deep-link" href="#/laws/' + encodeURIComponent(rid) + '">' + modeLabelHtml(rid) + '</a> ' : '')
        + escapeHtml(JSON.stringify(w).slice(0, 140)) + '</li>';
    }).join('') + '</ul>';
  }
  // Live
  const hits = (report.live_hits || []).filter(h =>
    h && h.probe_id !== 'audit_unavailable' && h.probe_id !== 'audit_error'
    && h.conversation_id && h.conversation_id !== '—');
  const liveCard = document.getElementById('seekLiveCard');
  if (hits.length) {
    liveCard.style.display = 'block';
    document.getElementById('seekLiveHits').innerHTML = '<ul style="margin:0;padding-left:1.1rem">'
      + hits.slice(0, 25).map(h =>
        '<li class="mono">' + escapeHtml(h.conversation_id || '') + ' · '
        + escapeHtml(h.probe_id || '') + ' · ' + escapeHtml(String(h.detail || '').slice(0, 100)) + '</li>'
      ).join('') + '</ul>';
  } else {
    liveCard.style.display = 'none';
  }
  document.getElementById('seekMarkdown').textContent = (data && data.markdown) || '(no markdown)';
}
function renderSeekChecks() {
  const layer = document.getElementById('seekLayer').value;
  const status = document.getElementById('seekStatus').value;
  const q = (document.getElementById('seekQ').value || '').toLowerCase();
  const rows = (window._seekChecks || []).filter(c => {
    if (layer && c.layer !== layer) return false;
    if (status && c.status !== status) return false;
    if (q) {
      const hay = ((c.check_id || '') + ' ' + (c.title || '') + ' ' + (c.registry_id || '') + ' ' + (c.detail || '')).toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
  const box = document.getElementById('seekChecks');
  if (!rows.length) {
    box.innerHTML = '<p class="bl-empty">No checks match (load latest or run battery).</p>';
    return;
  }
  box.innerHTML = rows.map(c => {
    const st = c.status || '';
    const rid = c.registry_id || '';
    return '<div class="check-row ' + escapeHtml(st) + '">'
      + '<span class="badge ' + (st === 'pass' ? 'pass' : (st === 'fail' || st === 'error' ? 'fail' : 'reg')) + '">'
      + escapeHtml(st) + '</span> '
      + '<span class="layer-pill">' + escapeHtml(c.layer || '') + '</span> '
      + '<span class="mono">' + escapeHtml(c.check_id || '') + '</span> — '
      + escapeHtml(c.title || '')
      + (rid ? ' · <a href="#/laws/' + encodeURIComponent(rid) + '">' + modeLabelHtml(rid) + '</a>' : '')
      + (c.detail ? '<div class="muted" style="margin-top:.25rem;font-size:.8rem">' + escapeHtml(String(c.detail).slice(0, 280)) + '</div>' : '')
      + '</div>';
  }).join('');
}
function setSeekRunningUi(running) {
  window._seekRunning = !!running;
  ['btnSeekRunQuick','btnSeekRunFull','btnSeekRunLive'].forEach(id => {
    const b = document.getElementById(id); if (b) b.disabled = !!running;
  });
  const stop = document.getElementById('btnSeekStop');
  if (stop) stop.disabled = !running;
}
function stopSeekBattery() {
  if (window._seekAbort) {
    try { window._seekAbort.abort(); } catch (e) { /* ignore */ }
  }
  // Best-effort server cancel (between phases when harness supports it)
  fetch('/api/law-seek/stop', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' })
    .catch(() => {});
  const rs = document.getElementById('seekRunStatus');
  const st = document.getElementById('status');
  if (rs) rs.textContent = 'stopping…';
  if (st) st.textContent = 'coverage stop requested';
}
async function runSeekBattery(opts) {
  opts = opts || {};
  if (window._seekRunning) return;
  const st = document.getElementById('status');
  const rs = document.getElementById('seekRunStatus');
  const skip = document.getElementById('seekSkipScripts').checked;
  if (rs) rs.textContent = 'running… (may take 30s–minutes) — use Stop to cancel';
  if (st) st.textContent = 'coverage running…';
  setSeekRunningUi(true);
  const ac = new AbortController();
  window._seekAbort = ac;
  try {
    const r = await fetch('/api/law-seek/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        quick: opts.quick !== false,
        live: !!opts.live,
        skip_scripts: skip,
      }),
      signal: ac.signal,
    });
    const data = await r.json();
    window._seekData = data;
    renderSeek(data, window._seekFilterReg);
    await loadQualitySnapshot({ rebuild: true });
    const cancelled = !!(data.cancelled || (data.report || {}).cancelled);
    if (cancelled) {
      if (rs) rs.textContent = 'STOPPED';
      if (st) st.textContent = 'coverage STOPPED';
      setSeekChrome('coverage battery: STOPPED · just now', false);
    } else {
      if (rs) rs.textContent = data.passed ? 'PASS' : (data.ok === false ? (data.error || 'fail') : 'FAIL');
      if (st) st.textContent = 'coverage ' + (data.passed ? 'PASS' : 'FAIL');
      setSeekChrome(
        'coverage battery: ' + (data.passed ? 'PASS' : 'FAIL') + ' · just now',
        !!data.passed,
      );
    }
  } catch (e) {
    const aborted = e && (e.name === 'AbortError' || String(e).includes('abort'));
    if (rs) rs.textContent = aborted ? 'STOPPED (client)' : String(e);
    if (st) st.textContent = aborted ? 'coverage STOPPED' : String(e);
    if (aborted) setSeekChrome('coverage battery: STOPPED · just now', false);
  } finally {
    window._seekAbort = null;
    setSeekRunningUi(false);
  }
}
function blEmpty(msg) {
  return '<p class="bl-empty">' + escapeHtml(msg || '— not filled yet') + '</p>';
}
function blKv(rows) {
  // rows: [[label, valueHtmlOrText, isHtml?], ...]
  let html = '<table class="kv">';
  rows.forEach(r => {
    const label = r[0];
    const val = r[1];
    const isHtml = r[2];
    const empty = val === null || val === undefined || val === ''
      || (Array.isArray(val) && !val.length);
    html += '<tr><th>' + escapeHtml(label) + '</th><td>';
    if (empty) html += '<span class="bl-empty">—</span>';
    else if (isHtml) html += val;
    else html += escapeHtml(String(val));
    html += '</td></tr>';
  });
  html += '</table>';
  return html;
}
function blSection(title, bodyHtml) {
  return '<div class="bl-section"><h4>' + escapeHtml(title) + '</h4>'
    + (bodyHtml || blEmpty()) + '</div>';
}
function renderAnalysisDetail(analysis) {
  if (!analysis) return blEmpty('No session analysis yet. Say: review conjecture backlog');
  if (typeof analysis === 'string') {
    return '<div class="bl-prose">' + escapeHtml(analysis) + '</div>';
  }
  const a = analysis;
  let html = '';
  if (a.prose) html += '<div class="bl-prose">' + escapeHtml(a.prose) + '</div>';
  const metaRows = [
    ['Classification (analysis)', a.classification || ''],
    ['Conversation', a.conversation_id || ''],
    ['Reviewed at', a.reviewed_at || ''],
    ['Reviewer', a.reviewer || ''],
    ['Layer trace', a.layer_trace || a.code_path || ''],
    ['Root cause', a.root_cause || a.root_cause_hypothesis || ''],
    ['Confidence', a.confidence != null && a.confidence !== '' ? String(a.confidence) : ''],
  ];
  // Extra string fields not already shown
  const skip = new Set([
    'prose', 'classification', 'conversation_id', 'reviewed_at', 'reviewer',
    'layer_trace', 'code_path', 'root_cause', 'root_cause_hypothesis', 'confidence',
    'suggested_fixes', 'related_scenarios', 'patch', 'expected_vs_observed',
    'what_should_have_happened', 'what_actually_happened',
  ]);
  Object.keys(a).forEach(k => {
    if (skip.has(k)) return;
    const v = a[k];
    if (v == null || v === '') return;
    if (typeof v === 'string' || typeof v === 'number' || typeof v === 'boolean') {
      metaRows.push([k, String(v)]);
    }
  });
  html += blKv(metaRows);
  if ((a.related_scenarios || []).length) {
    html += '<p class="muted" style="margin:.5rem 0 .2rem"><strong>Related scenarios</strong></p><ul>';
    a.related_scenarios.forEach(s => {
      html += '<li class="mono">' + escapeHtml(String(s)) + '</li>';
    });
    html += '</ul>';
  }
  if ((a.suggested_fixes || []).length) {
    html += renderFindingsBlock({
      headline: 'Suggested fixes (from analysis)',
      verdict: a.classification || '',
      suggested_fixes: a.suggested_fixes,
      source: a.reviewer || 'session_agent',
    });
  }
  if ((a.what_should_have_happened || []).length || (a.what_actually_happened || []).length
      || (a.expected_vs_observed || []).length) {
    html += renderFindingsBlock({
      headline: 'Tables embedded in analysis',
      verdict: a.classification || '',
      what_should_have_happened: a.what_should_have_happened,
      what_actually_happened: a.what_actually_happened,
      expected_vs_observed: a.expected_vs_observed,
      source: 'analysis',
    });
  }
  if (!a.prose && !html) {
    html += '<pre style="max-height:16rem">' + escapeHtml(JSON.stringify(a, null, 2)) + '</pre>';
  }
  return html;
}
function renderWahEnvelope(wah) {
  if (!wah || (typeof wah === 'object' && !Object.keys(wah).length)) {
    return blEmpty('No what_actually_happened envelope on this item');
  }
  if (Array.isArray(wah)) {
    return renderTurnTable(wah, 'What actually happened (turns)');
  }
  let html = blKv([
    ['Incident id', wah.incident_id || ''],
    ['Failure mode', wah.failure_mode || ''],
    ['Verdict', wah.verdict || ''],
    ['Adapter', wah.adapter || ''],
    ['Ledger', wah.ledger || ''],
    ['Code path', wah.code_path || ''],
    ['Root cause', wah.root_cause || ''],
    ['Planted steal', wah.planted_steal != null ? String(wah.planted_steal) : ''],
    ['Note', wah.note || ''],
  ]);
  const turns = wah.turns || wah.turn_table || [];
  if ((turns || []).length) {
    html += renderTurnTable(turns, 'Turn table');
  } else {
    html += blEmpty('No turn rows in envelope');
  }
  return html;
}
function renderRunTurns(turns) {
  if (!turns || !turns.length) return blEmpty('No run turn observations captured');
  let html = '<table class="turn-table"><thead><tr>'
    + '<th class="idx">#</th><th>User</th><th>Owner</th><th>Kind</th>'
    + '<th>Outcome</th><th>Agent</th><th>Failures</th></tr></thead><tbody>';
  turns.forEach(t => {
    const fails = (t.failures || []).join('; ');
    html += '<tr>'
      + '<td class="idx">' + escapeHtml(String(t.index ?? '')) + '</td>'
      + '<td>' + escapeHtml(t.user_text || '') + '</td>'
      + '<td class="mono">' + escapeHtml(t.owner || '—') + '</td>'
      + '<td class="mono">' + escapeHtml(t.active_kind || '—') + '</td>'
      + '<td class="mono">' + escapeHtml(t.outcome || '—') + '</td>'
      + '<td class="mono">' + escapeHtml(t.agent_type || '—') + '</td>'
      + '<td class="muted">' + escapeHtml(fails || '—') + '</td>'
      + '</tr>';
  });
  html += '</tbody></table>';
  return html;
}
function renderPatchDetail(p, it) {
  if (!p) return blEmpty('No patch yet — after fix, close_with_patch documents it here');
  let html = blKv([
    ['Summary', p.summary || ''],
    ['Seal', p.seal || ''],
    ['Notes', p.notes || ''],
    ['Closed at', p.closed_at || (it && it.closed_at) || ''],
    ['Closed by', p.closed_by || (it && it.reviewer) || ''],
    ['Command', p.command || 'fix'],
  ]);
  if ((p.files || []).length) {
    html += '<p class="muted" style="margin:.45rem 0 .15rem"><strong>Files</strong></p><ul>';
    p.files.forEach(f => { html += '<li class="mono">' + escapeHtml(f) + '</li>'; });
    html += '</ul>';
  }
  if ((p.commits || []).length) {
    html += '<p class="muted mono" style="font-size:.8rem">commits: '
      + escapeHtml(p.commits.join(', ')) + '</p>';
  }
  if ((p.tests || []).length) {
    html += '<p class="muted" style="margin:.45rem 0 .15rem"><strong>Tests / ratchets</strong></p><ul>';
    p.tests.forEach(t => { html += '<li class="mono">' + escapeHtml(t) + '</li>'; });
    html += '</ul>';
  }
  return html;
}
function renderBacklogItemDetail(it) {
  const st = it.status || '';
  const cl = it.classification || '';
  const fin = it.findings || it.findings_skeleton || {};
  let html = '';

  // 1. Identity + run
  html += blSection('Identity & run', blKv([
    ['Item id', it.id || ''],
    ['Scenario', it.scenario_id || ''],
    ['Headline', it.headline || fin.headline || ''],
    ['Status', st],
    ['Classification', cl],
    ['Failure mode', it.failure_mode || fin.failure_mode_slug || ''],
    ['Incident id', it.incident_id || ''],
    ['Reason enqueued', it.reason || ''],
    ['Adapter', it.adapter || ''],
    ['Product path', it.product_path != null ? String(it.product_path) : ''],
    ['Run ok', it.run_ok != null ? String(it.run_ok) : ''],
    ['Run passed', it.run_passed != null ? String(it.run_passed) : ''],
    ['Run error', it.run_error || ''],
    ['Account', it.account || ''],
    ['Conversation id', it.conversation_id || it.thread_id || ''],
    ['Thread id', it.thread_id || ''],
    ['Evidence path', it.evidence_path || ''],
    ['Reviewer', it.reviewer || ''],
    ['Created', it.created_at || ''],
    ['Updated', it.updated_at || ''],
    ['Closed at', it.closed_at || ''],
  ]));

  if (it.scenario_purpose) {
    html += blSection('Scenario purpose',
      '<div class="bl-prose">' + escapeHtml(it.scenario_purpose) + '</div>');
  }
  if (it.user_trajectory) {
    html += blSection('User trajectory',
      '<div class="bl-prose">' + escapeHtml(it.user_trajectory) + '</div>');
  }

  // Run failures
  const fails = it.run_failures || [];
  if (fails.length) {
    html += blSection('Invariant / run failures',
      '<ul>' + fails.map(f => '<li class="mono">' + escapeHtml(String(f)) + '</li>').join('')
      + '</ul>');
  } else if (it.run_passed === false) {
    html += blSection('Invariant / run failures',
      blEmpty('run_passed=false but no failure strings on item — check evidence_path or re-run host'));
  }

  // Conversation callout
  if (it.conversation_id || it.thread_id) {
    html += blSection('Product conversation',
      '<p>Open in product UI or admin: <span class="mono">'
      + escapeHtml(it.conversation_id || it.thread_id) + '</span></p>'
      + '<p class="muted" style="font-size:.82rem">Session reviewer should load transcript + '
      + 'route_data / control events (local Postgres or staging admin API).</p>');
  } else {
    html += blSection('Product conversation',
      blEmpty('No conversation_id — geometry stub, create-failed, or non-host adapter'));
  }

  // Session analysis
  html += blSection('Session analysis (' + (window._sessionAgentLabel || 'session coding agent') + ')',
    renderAnalysisDetail(it.analysis));

  // Findings (full tables)
  html += blSection('Findings tables', renderFindingsBlock(fin));

  // WAH envelope (execution)
  html += blSection('What actually happened (execution envelope)',
    renderWahEnvelope(it.what_actually_happened));

  // Run turn observations
  if ((it.run_turns || []).length) {
    html += blSection('Run turn observations (adapter)', renderRunTurns(it.run_turns));
  }

  // Suggested fixes (item-level, may duplicate findings)
  const sfx = it.suggested_fixes || [];
  if (sfx.length) {
    html += blSection('Suggested fixes (item)', renderFindingsBlock({
      headline: 'Suggested monorepo fixes',
      verdict: cl || st,
      suggested_fixes: sfx,
      source: it.reviewer || 'session_agent',
    }));
  } else if (st === 'backlog_fix' || cl === 'product_bug') {
    html += blSection('Suggested fixes (item)',
      blEmpty('None yet — session review should fill suggested_fixes[] before fix'));
  }

  // Patch on close
  html += blSection('Patch (documented on close)', renderPatchDetail(it.patch, it));

  if (it.fix_notes && !(it.patch && it.patch.summary === it.fix_notes)) {
    html += blSection('Fix notes',
      '<div class="bl-prose">' + escapeHtml(it.fix_notes) + '</div>');
  }

  // Checklist
  if ((it.review_checklist || []).length) {
    html += blSection('Review checklist',
      '<ol style="margin:0;padding-left:1.2rem;font-size:.85rem">'
      + it.review_checklist.map(c => '<li>' + escapeHtml(c) + '</li>').join('')
      + '</ol>');
  }

  // Taxonomy / split
  const tax = it.taxonomy || {};
  const split = it.candidate_split || {};
  if (Object.keys(tax).length || Object.keys(split).length) {
    const rows = [];
    Object.keys(tax).forEach(k => rows.push(['taxonomy.' + k, String(tax[k] ?? '')]));
    Object.keys(split).forEach(k => {
      const v = split[k];
      rows.push(['split.' + k, typeof v === 'object' ? JSON.stringify(v) : String(v ?? '')]);
    });
    html += blSection('Taxonomy & candidate split', blKv(rows));
  }

  // Related
  if ((it.related_item_ids || []).length) {
    html += blSection('Related items',
      '<ul>' + it.related_item_ids.map(x =>
        '<li class="mono">' + escapeHtml(String(x)) + '</li>').join('') + '</ul>');
  }

  // Next action
  if (st === 'needs_review') {
    html += blSection('Next action',
      '<p>In session: <code>review conjecture backlog</code> — fill analysis + findings tables '
      + '+ classification. <span class="mono">product_bug</span> → <span class="mono">backlog_fix</span>.</p>');
  } else if (st === 'backlog_fix') {
    html += blSection('Next action',
      '<p>In session: <code>fix</code> — implement seals from suggested_fixes, then '
      + '<span class="mono">close_with_patch</span> so this item is <strong>closed</strong> '
      + 'with the patch documented above.</p>');
  } else if (st === 'closed' && cl === 'fixed') {
    html += blSection('Next action',
      '<p class="muted">Closed as fixed. Re-run scenario to prove the seal if not already green.</p>');
  }

  // Raw JSON (power users)
  html += '<details class="help-block" style="margin-top:.75rem">'
    + '<summary style="cursor:pointer;font-weight:600;font-size:.85rem">'
    + 'Raw item JSON</summary>'
    + '<pre style="max-height:22rem">' + escapeHtml(JSON.stringify(it, null, 2)) + '</pre>'
    + '</details>';

  return html;
}
// ── Journeys (journey files + the run folders a host's journey driver writes) ──
function jrBytes(n) { n = n || 0; return n >= 1048576 ? (n / 1048576).toFixed(1) + ' MB' : (n >= 1024 ? Math.round(n / 1024) + ' KB' : n + ' B'); }
function jrWhen(s) { return escapeHtml(String(s || '').replace('T', ' ').slice(0, 16)); }
function jrBadge(r) {
  if (!r) return '<span class="badge reg">no runs</span>';
  const ok = r.overall_pass;
  return '<span class="badge ' + (ok ? 'pass' : 'fail') + '">' + (r.steps_passed ?? '?') + '/' + (r.steps_run ?? '?') + '</span>';
}
async function loadStorage() {
  try {
    const d = await (await fetch('/api/storage')).json();
    const j = d.journey_runs || {}, c = d.content_reports || {};
    document.getElementById('storageLine').innerHTML = '· journey runs ' + (j.count || 0) + ' (' + jrBytes(j.bytes) + ')'
      + ' · content reports ' + (c.count || 0) + ' (' + jrBytes(c.bytes) + ')'
      + (j.oldest ? ' · oldest run ' + jrWhen(j.oldest) : '');
  } catch (e) { document.getElementById('storageLine').textContent = 'unavailable'; }
}
function cleanupBody(dry) {
  const rule = (document.querySelector('input[name=cuRule]:checked') || {}).value;
  const body = { dry_run: dry, include_reports: document.getElementById('cuReports').checked };
  if (rule === 'keep') body.keep_last = document.getElementById('cuKeep').value;
  if (rule === 'age') body.older_than_days = document.getElementById('cuDays').value;
  if (rule === 'all') body.everything = true;
  return body;
}
async function runStorageCleanup(dry) {
  const out = document.getElementById('cleanupResult');
  const del = document.getElementById('btnStorageCleanupDelete');
  const d = await (await fetch('/api/storage/cleanup', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(cleanupBody(dry)) })).json();
  if (!d.ok) { out.textContent = d.error || 'could not clean up'; del.disabled = true; return; }
  if (dry) {
    out.textContent = (d.runs + d.reports) ? ('Preview: would delete ' + d.runs + ' runs and ' + d.reports + ' reports (' + jrBytes(d.bytes) + ').')
      : 'Preview: nothing matches that rule.';
    del.disabled = !(d.runs + d.reports);
  } else {
    out.textContent = 'Deleted ' + d.runs + ' runs and ' + d.reports + ' reports (' + jrBytes(d.freed) + ' freed).';
    del.disabled = true;
    loadJourneys();
  }
}
async function loadJourneys() {
  loadStorage();
  const box = document.getElementById('journeyList');
  const meta = document.getElementById('journeysMeta');
  try {
    const d = await (await fetch('/api/journeys')).json();
    if (meta) meta.textContent = 'journeys=' + (d.dir || '—') + ' · runs=' + (d.runs_dir || '—') + ' · ' + (d.count || 0) + ' journeys · ' + (d.runs || 0) + ' runs';
    if (!d.count) { box.innerHTML = '<div class="card"><p class="muted">' + escapeHtml(d.hint || 'No journeys found.') + '</p></div>'; return; }
    let html = '';
    (d.use_cases || []).forEach(uc => {
      const ran = uc.journeys.filter(j => j.runs).length;
      html += '<details class="ce-runs" style="margin-bottom:.5rem"' + (uc.journeys.some(j => j.id === window._jrId) ? ' open' : '') + '>'
        + '<summary style="cursor:pointer;padding:.5rem .75rem;font-size:13px"><strong>' + escapeHtml(uc.name.replace(/_/g, ' ')) + '</strong>'
        + ' <span class="muted">· ' + uc.journeys.length + ' journeys · ' + ran + ' run</span></summary>';
      uc.journeys.forEach(j => {
        html += '<div class="ce-run" data-id="' + escapeHtml(j.id) + '">'
          + '<div class="row" style="justify-content:space-between;gap:.5rem"><strong>' + escapeHtml(j.id.split('/').pop()) + '</strong>' + jrBadge(j.last_run) + '</div>'
          + '<div class="muted" style="font-size:.72rem">' + j.steps + ' steps · ' + Object.entries(j.maneuvers || {}).map(([m, n]) => escapeHtml(m) + ' ' + n).join(' · ') + '</div>'
          + (j.last_run ? '<div class="muted" style="font-size:.72rem">last run ' + jrWhen(j.last_run.started_at) + ' · ' + (j.runs) + ' runs · ' + (j.last_run.llm_calls ?? '—') + ' model calls</div>' : '')
          + '</div>';
      });
      html += '</details>';
    });
    box.innerHTML = html;
    box.querySelectorAll('.ce-run').forEach(el => { el.onclick = () => openJourney(el.getAttribute('data-id')); });
    if (window._jrId) openJourney(window._jrId);
  } catch (e) {
    box.innerHTML = '<div class="card"><p class="muted">Could not load journeys: ' + escapeHtml(String(e)) + '</p></div>';
  }
}
async function openJourney(id) {
  window._jrId = id;
  document.querySelectorAll('#journeyList .ce-run').forEach(el => el.classList.toggle('active', el.getAttribute('data-id') === id));
  const out = document.getElementById('journeyDetail');
  const r = await fetch('/api/journey?id=' + encodeURIComponent(id));
  if (!r.ok) { out.innerHTML = '<div class="card"><p class="muted">Journey not found.</p></div>'; return; }
  const j = await r.json();
  let html = '<div class="card"><div class="view-title" style="font-size:1rem">' + escapeHtml(j.id) + '</div>'
    + '<div class="muted mono" style="font-size:.72rem">' + escapeHtml(j.file || '') + ' · scenario ' + escapeHtml(j.scenario_id || '') + '</div>'
    + (j.about ? '<pre class="muted" style="white-space:pre-wrap;font-size:.78rem;margin:.5rem 0 0">' + escapeHtml(j.about) + '</pre>' : '')
    + '</div>';
  const ck = j.check || {}, cs = ck.summary || {};
  html += '<div class="card" data-testid="journey-check"><strong>Check</strong> '
    + (ck.ok ? '<span class="badge pass">checks</span>' : '<span class="badge fail">does not check</span>')
    + '<div class="muted" style="font-size:.78rem;margin-top:.3rem">' + escapeHtml((cs.runs_in && cs.runs_in !== 'unstated' ? 'runs in the ' + cs.runs_in + ' driver' : 'driver not determined'))
    + ' · ' + (cs.crosses_a_model ? (cs.budget_stated ? 'crosses a model, budget stated' : 'crosses a model, no budget stated') : 'no model calls')
    + ' · ' + ((cs.writing_maneuvers || []).length ? 'writes through ' + cs.writing_maneuvers.map(escapeHtml).join(', ') : 'reads only') + '</div>'
    + (j.writes ? '<div style="font-size:.78rem;margin-top:.2rem">Writes: ' + escapeHtml(j.writes) + '</div>' : '')
    + ((ck.problems || []).length ? '<ul style="font-size:.78rem;color:#b91c1c;margin:.3rem 0 0;padding-left:1.1rem">' + ck.problems.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>' : '')
    + ((ck.warnings || []).length ? '<details style="margin-top:.3rem"><summary class="muted" style="font-size:.75rem;cursor:pointer">' + ck.warnings.length + ' warnings</summary><ul style="font-size:.75rem;margin:.2rem 0 0;padding-left:1.1rem">' + ck.warnings.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul></details>' : '')
    + '</div>';
  html += '<div class="card"><strong>Runs</strong> <span class="muted">(' + (j.runs || []).length + ')</span>';
  if (!(j.runs || []).length) html += '<p class="muted" style="margin:.4rem 0 0">Not run since runs were kept. Run it from the command line; it will appear here.</p>';
  else {
    html += '<div class="ce-runs" style="margin-top:.4rem">';
    j.runs.forEach(rn => {
      html += '<div class="ce-run" data-run="' + escapeHtml(rn.run) + '"><div class="row" style="justify-content:space-between">'
        + '<span class="mono" style="font-size:.75rem">' + jrWhen(rn.started_at) + '</span>' + jrBadge(rn) + '</div>'
        + '<div class="muted" style="font-size:.72rem">' + escapeHtml(rn.bucket || '') + ' · ' + (rn.llm_calls ?? '—') + ' model calls · ' + (rn.seconds ?? '—') + 's · ' + jrBytes(rn.bytes)
        + (rn.partial && Object.keys(rn.partial).length ? ' · partial ' + escapeHtml(JSON.stringify(rn.partial)) : '') + '</div></div>';
    });
    html += '</div>';
  }
  html += '<div id="journeyRun"></div></div>';
  html += '<div class="card"><strong>Steps</strong> <span class="muted">(' + j.steps.length + ')</span><ol style="margin:.4rem 0 0;padding-left:1.4rem;font-size:.82rem">';
  j.steps.forEach(st => {
    html += '<li style="margin:.45rem 0"><span class="mono"><strong>' + escapeHtml(st.id) + '</strong></span>'
      + ' <span class="ce-stage" style="background:#f4f4f5;color:#3f3f46">' + escapeHtml(st.actor || '') + ' · ' + escapeHtml(st.control_point || '') + ' · ' + escapeHtml(st.maneuver || '') + '</span>'
      + (st.llm ? ' <span class="ce-stage" style="background:#f5f3ff;color:#6d28d9">model</span>' : '')
      + (st.note ? '<div class="muted" style="font-size:.78rem;white-space:pre-wrap">' + escapeHtml(st.note) + '</div>' : '')
      + (st.what ? '<div class="mono" style="font-size:.74rem">' + escapeHtml(st.what) + '</div>' : '')
      + ((st.checks || []).length ? '<div style="font-size:.74rem">checks: <span class="mono">' + st.checks.map(escapeHtml).join(' · ') + '</span></div>' : '')
      + '</li>';
  });
  html += '</ol></div>';
  out.innerHTML = html;
  out.querySelectorAll('.ce-run[data-run]').forEach(el => { el.onclick = () => openJourneyRun(el.getAttribute('data-run')); });
}
async function openJourneyRun(run) {
  document.querySelectorAll('#journeyDetail .ce-run[data-run]').forEach(el => el.classList.toggle('active', el.getAttribute('data-run') === run));
  const box = document.getElementById('journeyRun');
  const r = await fetch('/api/journey-run?run=' + encodeURIComponent(run));
  if (!r.ok) { box.innerHTML = '<p class="muted">Run not found.</p>'; return; }
  const d = await r.json();
  const steps = ((d.trajectory || {}).step_results) || [];
  const files = new Set((d.files || []).map(f => f.name));
  let html = '<div style="margin-top:.75rem;font-size:.82rem">';
  if ((d.known_findings || []).length) html += '<div style="margin:.3rem 0"><strong>Known findings</strong>: ' + d.known_findings.map(k => escapeHtml(k.step + ' — ' + k.finding)).join(' · ') + '</div>';
  if ((d.wrote || []).length) html += '<div style="margin:.3rem 0"><strong>Wrote</strong>: <span class="mono" style="font-size:.74rem">' + d.wrote.map(escapeHtml).join(' · ') + '</span></div>';
  html += '<table style="width:100%;border-collapse:collapse;margin-top:.4rem"><tr class="muted" style="text-align:left;font-size:.72rem"><th>step</th><th>result</th><th>time</th><th>model calls</th><th>violated / note</th><th></th></tr>';
  steps.forEach(s => {
    const n = s.runner_notes || {}, llm = n.llm || {};
    const resp = s.step_id + '.response.json';
    html += '<tr style="border-top:1px solid #e4e4e7;vertical-align:top"><td class="mono" style="padding:.3rem .3rem .3rem 0">' + escapeHtml(s.step_id) + '</td>'
      + '<td><span class="badge ' + (s.passed ? 'pass' : 'fail') + '">' + (s.passed ? 'pass' : 'fail') + '</span> <span class="muted" style="font-size:.72rem">' + escapeHtml(s.observed_outcome || '') + '</span></td>'
      + '<td class="muted">' + ((s.latency_ms || 0) / 1000).toFixed(1) + 's</td>'
      + '<td class="muted">' + (llm.calls ?? '—') + '</td>'
      + '<td style="font-size:.74rem">' + (s.invariants_violated || []).map(escapeHtml).join('<br>') + (n.error ? '<div class="muted">' + escapeHtml(String(n.error).slice(0, 300)) + '</div>' : '') + '</td>'
      + '<td>' + (files.has(resp) ? '<a href="#" class="muted jr-resp" data-run="' + escapeHtml(run) + '" data-file="' + escapeHtml(resp) + '">response</a>' : '') + '</td></tr>';
  });
  html += '</table><pre id="journeyResp" class="mono" style="display:none;max-height:24rem;overflow:auto;font-size:.72rem;background:#fafafa;padding:.5rem;border-radius:.5rem"></pre></div>';
  box.innerHTML = html;
  box.querySelectorAll('.jr-resp').forEach(a => { a.onclick = async (ev) => {
    ev.preventDefault();
    const pre = document.getElementById('journeyResp');
    const doc = await (await fetch('/api/journey-run?run=' + encodeURIComponent(a.getAttribute('data-run')) + '&file=' + encodeURIComponent(a.getAttribute('data-file')))).json();
    pre.textContent = JSON.stringify(doc, null, 2).slice(0, 200000);
    pre.style.display = 'block';
  }; });
}
document.addEventListener('DOMContentLoaded', () => {
  const g = (id) => document.getElementById(id);
  if (g('btnJourneysRefresh')) g('btnJourneysRefresh').onclick = loadJourneys;
  if (g('btnStorageToggle')) g('btnStorageToggle').onclick = () => { const p = g('storagePanel'); p.style.display = p.style.display === 'none' ? 'block' : 'none'; };
  if (g('btnStorageCleanupPreview')) g('btnStorageCleanupPreview').onclick = () => runStorageCleanup(true);
  if (g('btnStorageCleanupDelete')) g('btnStorageCleanupDelete').onclick = () => runStorageCleanup(false);
  document.querySelectorAll('input[name=cuRule], #cuKeep, #cuDays, #cuReports').forEach(el => { el.onchange = () => { g('btnStorageCleanupDelete').disabled = true; g('cleanupResult').textContent = ''; }; });
});
// ── Content evaluation (reports written by a host's content-eval runner) ──
// Stage names are neutral; colour is for pass / fail only (violet is reserved for AI).
const CE_STAGE_COLOR = { retrieve: '#52525b', select: '#52525b', answer: '#52525b' };
function cePct(x) { return (x === null || x === undefined) ? '—' : Math.round(x * 100) + '%'; }
function ceScoreColor(s) { return s >= 0.7 ? '#059669' : (s >= 0.5 ? '#d97706' : '#dc2626'); }
async function loadContentReports() {
  const box = document.getElementById('contentRuns');
  const meta = document.getElementById('contentMeta');
  try {
    const d = await (await fetch('/api/content-reports')).json();
    if (meta) meta.textContent = 'dir=' + (d.dir || '') + ' · reports=' + (d.count || 0);
    const items = d.items || [];
    if (!items.length) {
      box.innerHTML = '<div class="card"><p class="muted">No content reports yet. Run a content evaluation '
        + 'and point <span class="mono">CONJECTURE_CONTENT_REPORTS_DIR</span> at its output.</p></div>';
      document.getElementById('contentReport').innerHTML = '';
      return;
    }
    let html = '';
    items.forEach((it, i) => {
      const ok = it.passed === it.cases;
      const forb = (it.rates || {}).forbidden_selection;
      html += '<div class="ce-run" data-file="' + escapeHtml(it.file) + '">'
        + '<div class="row" style="justify-content:space-between">'
        + '<strong>' + escapeHtml(it.suite || 'report') + '</strong>'
        + '<span class="badge ' + (ok ? 'pass' : 'fail') + '">' + (it.passed ?? '?') + '/' + (it.cases ?? '?') + '</span></div>'
        + '<div class="muted mono" style="font-size:.72rem">' + escapeHtml((it.ran_at || '').replace('T', ' ').slice(0, 19)) + '</div>'
        + '<div style="font-size:.75rem;margin-top:.25rem">'
        + (it.stages || []).map(st => '<span class="ce-stage" style="background:' + CE_STAGE_COLOR[st] + '22;color:' + CE_STAGE_COLOR[st] + '">' + escapeHtml(st) + '</span>').join('')
        + '</div><div class="muted" style="font-size:.72rem;margin-top:.2rem">'
        + (it.candidate ? escapeHtml(it.candidate) + ' · ' : '')
        + 'model calls ' + (it.model_calls ?? '—') + (forb ? ' · <span style="color:#b91c1c">forbidden ' + cePct(forb) + '</span>' : '')
        + ((it.reburned || []).length ? ' · <span style="color:#b91c1c">re-burned ' + it.reburned.map(escapeHtml).join(', ') + '</span>' : '')
        + '</div></div>';
    });
    box.innerHTML = '<div class="ce-runs">' + html + '</div>';
    box.querySelectorAll('.ce-run').forEach(el => { el.onclick = () => openContentReport(el.getAttribute('data-file')); });
    const want = window._ceFile && items.some(x => x.file === window._ceFile) ? window._ceFile : items[0].file;
    openContentReport(want);
  } catch (e) {
    box.innerHTML = '<div class="card"><p class="muted">Could not load reports: ' + escapeHtml(String(e)) + '</p></div>';
  }
}
// Who graded each stage, which model was asked for and which answered, and where the report was
// published. Read from the report only: a field an older report does not carry is said to be
// not recorded, never inferred, so no grader or publication is implied that did not happen.
function ceServed(m) {
  const e = Object.entries(m || {});
  return e.length ? e.map(([k, n]) => escapeHtml(k) + ' (' + n + ')').join(', ') : '<span class="muted">no calls recorded</span>';
}
function ceProvenance(d) {
  const nr = '<span class="muted">not recorded by this report</span>';
  let h = '<div data-testid="ce-provenance" style="margin-top:.75rem;font-size:.8rem;border-top:1px solid #f4f4f5;padding-top:.6rem">';
  h += '<div style="margin:.2rem 0"><strong>Graded by</strong> ';
  if (d.graders) {
    h += (d.stages || []).map(st => {
      const g = d.graders[st];
      if (!g) return '<span class="ce-stage">' + escapeHtml(st) + ': not graded</span>';
      const label = g.kind === 'deterministic' ? 'code (deterministic)'
        : escapeHtml(g.by || 'a model') + ' (probabilistic' + ((g.metrics || []).length ? ': ' + g.metrics.map(escapeHtml).join(', ') : '') + ')';
      return '<span class="ce-stage" data-grader-kind="' + escapeHtml(g.kind || '') + '">' + escapeHtml(st) + ': ' + label + '</span>';
    }).join(' ');
  } else {
    h += nr;
  }
  h += '</div>';
  if (d.requested || d.effective) {
    const req = d.requested || {}, eff = d.effective || {};
    const svcs = Array.from(new Set(Object.keys(req).concat(Object.keys(eff))));
    h += '<table style="font-size:.78rem;border-collapse:collapse;margin:.3rem 0"><tr><th align="left" style="padding-right:1rem">service</th><th align="left" style="padding-right:1rem">asked for</th><th align="left">answered by</th></tr>'
      + svcs.map(sv => '<tr><td class="mono" style="padding-right:1rem">' + escapeHtml(sv) + '</td><td class="mono" style="padding-right:1rem">' + escapeHtml(String(req[sv] || '—')) + '</td><td class="mono">' + ceServed(eff[sv]) + '</td></tr>').join('')
      + '</table>';
  } else {
    h += '<div style="margin:.2rem 0"><strong>Asked for</strong> ' + nr
      + (d.binder_served_by ? ' · <strong>binder answered by</strong> <span class="mono">' + ceServed(d.binder_served_by) + '</span>' : '') + '</div>';
  }
  const pub = (d.publication || {}).mlflow;
  h += '<div style="margin:.2rem 0"><strong>MLflow</strong> ';
  if (!pub) {
    h += nr;
  } else if (pub.status === 'published') {
    const base = String(pub.uri || '').replace(/\/$/, '');
    const link = /^https?:/.test(base) && pub.experiment_id && pub.run_id
      ? ' <a href="' + escapeHtml(base + '/#/experiments/' + pub.experiment_id + '/runs/' + pub.run_id) + '" target="_blank" rel="noopener">open run ↗</a>' : '';
    h += 'published to experiment <span class="mono">' + escapeHtml(pub.experiment || '') + '</span>, run <span class="mono">' + escapeHtml(pub.run_id || '') + '</span>' + link;
  } else if (pub.status === 'failed') {
    h += '<span style="color:#b45309">publication failed</span> (' + escapeHtml(pub.reason || 'no reason recorded') + '). The result above is unaffected.';
  } else {
    h += 'not published';
  }
  return h + '</div></div>';
}
async function openContentReport(file) {
  window._ceFile = file;
  document.querySelectorAll('#contentRuns .ce-run').forEach(el => el.classList.toggle('active', el.getAttribute('data-file') === file));
  const out = document.getElementById('contentReport');
  const r = await fetch('/api/content-reports/' + encodeURIComponent(file));
  if (!r.ok) { out.innerHTML = '<div class="card"><p class="muted">Report not found.</p></div>'; return; }
  const d = await r.json();
  const rates = d.rates || {};
  const card = (n, l, bad) => '<div class="ce-rate' + (bad ? ' bad' : '') + '"><div class="n">' + n + '</div><div class="l">' + l + '</div></div>';
  const nCases = Number.isInteger(d.cases) ? d.cases : (Number.isInteger(d.total) ? d.total : (d.answers || []).length);
  let html = '<div class="card"><div class="ce-rates">'
    + card((d.passed ?? '?') + '/' + nCases, 'cases passed', d.passed !== nCases);
  if (Object.keys(rates).length) {
    html += card(cePct(rates.top1), 'Top-1 (expected source)')
      + card(cePct(rates.acceptable_hit), 'acceptable hit')
      + card(cePct(rates.forbidden_selection), 'forbidden selection', (rates.forbidden_selection || 0) > 0)
      + card(cePct(rates.abstention_correct), 'abstained when told');
  }
  if (d.candidate) html += card(escapeHtml(d.candidate), 'candidate');
  Object.entries(d.judged_means || {}).forEach(([m, v]) => { html += card(v === null ? '—' : v.toFixed(2), escapeHtml(m.replace('_', ' ')) + ' (mean)', v !== null && v < 0.7); });
  html += card(d.model_calls ?? '—', 'model calls · ' + (d.seconds ?? '—') + 's') + '</div>';
  const bs = d.by_stage || {};
  html += '<div style="margin-top:.75rem;font-size:.82rem">';
  Object.entries(bs).forEach(([st, v]) => {
    const tot = (v.held || 0) + (v.failed || []).length;
    html += '<div style="margin:.2rem 0"><span class="ce-stage" style="background:' + CE_STAGE_COLOR[st] + '22;color:' + CE_STAGE_COLOR[st] + '">' + escapeHtml(st) + '</span>'
      + ' held ' + (v.held || 0) + '/' + tot
      + ((v.failed || []).length ? ' · <span class="muted">failed ' + v.failed.map(escapeHtml).join(', ') + '</span>' : '') + '</div>';
  });
  html += '</div>';
  html += ceProvenance(d);
  // A pin that names a model is dropped: older reports pinned each service's configured default,
  // which is not what ran. Which model was asked for and which answered is the provenance above.
  const pins = d.pins || {};
  html += '<p class="muted mono" style="font-size:.72rem;margin:.6rem 0 0">'
    + Object.entries(pins).filter(([k, v]) => v !== null && v !== undefined && !/_model$/.test(k)).map(([k, v]) => escapeHtml(k) + '=' + escapeHtml(String(v))).join(' · ')
    + (d.budget && d.budget.stopped ? ' · <span style="color:#b91c1c">STOPPED: ' + escapeHtml(d.budget.stopped) + '</span>' : '')
    + '</p></div>';
  const rb = d.reburned || {};
  if (Object.keys(rb).length) {
    html += '<div class="card"><strong>Failure modes re-burned</strong><ul style="margin:.4rem 0 0;font-size:.82rem">'
      + Object.entries(rb).map(([m, cs]) => '<li><span class="mono">' + escapeHtml(m) + '</span> — by ' + cs.map(escapeHtml).join(', ') + '</li>').join('')
      + '</ul></div>';
  }
  if (!(d.results || []).length && (d.answers || []).length) {
    const show = v => (v === null || v === undefined) ? '—' : (typeof v === 'object' ? JSON.stringify(v) : String(v));
    html += '<div class="card"><table class="ce-answers" style="width:100%;font-size:.8rem;border-collapse:collapse">'
      + '<tr><th align="left">case</th><th align="left">question</th><th align="left">expected</th><th align="left">said</th><th align="left">guards</th><th></th></tr>'
      + d.answers.map(a => '<tr style="border-top:1px solid #e4e4e7;vertical-align:top">'
        + '<td class="mono">' + escapeHtml(show(a.case)) + '</td>'
        + '<td>' + escapeHtml(show(a.question)) + '</td>'
        + '<td class="mono">' + escapeHtml(show(a.expected)) + (a.never ? '<div class="muted">never ' + escapeHtml(show(a.never)) + '</div>' : '') + '</td>'
        + '<td class="mono">' + escapeHtml(show(a.said ?? a.picked)) + ((a.why || []).length ? '<div style="color:#b91c1c">' + escapeHtml(show(a.why)) + '</div>' : '') + '</td>'
        + '<td class="mono">' + (a.guards || []).map(escapeHtml).join(', ') + '</td>'
        + '<td><span class="badge ' + (a.passed ? 'pass' : 'fail') + '">' + (a.passed ? 'PASS' : 'FAIL') + '</span></td></tr>').join('')
      + '</table></div>';
  }
  (d.results || []).forEach(c => {
    const failed = new Set();
    (c.failures || []).forEach(f => {
      if (/retrieved_/.test(f)) failed.add('retrieve');
      else if (/selected_|abstained/.test(f)) failed.add('select');
      else if (/judged_at_least/.test(f)) failed.add('answer');
    });
    html += '<details class="scenario-result ' + (c.passed ? 'ok' : 'bad') + '"><summary>'
      + '<span class="badge ' + (c.passed ? 'pass' : 'fail') + '">' + (c.passed ? 'PASS' : 'FAIL') + '</span> '
      + '<strong>' + escapeHtml(c.case) + '</strong> '
      + (d.stages || []).map(st => '<span class="ce-stage" style="background:' + (failed.has(st) ? '#fef2f2' : '#ecfdf5') + ';color:' + (failed.has(st) ? '#b91c1c' : '#047857') + '">' + (failed.has(st) ? '✗ ' : '✓ ') + escapeHtml(st) + '</span>').join('')
      + ' <span class="muted mono" style="font-size:.75rem">→ ' + escapeHtml(c.selected || 'abstained') + (c.via ? ' · via ' + escapeHtml(c.via) : '') + '</span>'
      + '</summary><div style="padding:.5rem .25rem">';
    if ((c.failures || []).length) {
      html += '<ul style="margin:.25rem 0 .6rem;font-size:.8rem;color:#b91c1c">' + c.failures.map(f => '<li>' + escapeHtml(f.replace(/^turn\[0\] /, '')) + '</li>').join('') + '</ul>';
    }
    const judged = c.judged || {};
    Object.entries(judged).forEach(([m, j]) => {
      const s = Number(j.score || 0);
      html += '<div style="margin:.4rem 0"><div class="row" style="justify-content:space-between;font-size:.8rem"><strong>' + escapeHtml(m.replace('_', ' ')) + '</strong><span class="mono">' + s.toFixed(2) + '</span></div>'
        + '<div class="ce-bar"><span style="width:' + Math.round(s * 100) + '%;background:' + ceScoreColor(s) + '"></span></div>'
        + (j.reason ? '<div class="muted" style="font-size:.76rem;margin-top:.2rem">' + escapeHtml(j.reason) + '</div>' : '') + '</div>';
    });
    if ((c.retrieved || []).length) {
      html += '<div style="font-size:.78rem;margin:.4rem 0"><span class="muted">candidates:</span> <span class="mono">' + c.retrieved.map(escapeHtml).join(' · ') + '</span></div>';
    }
    if (c.answer) {
      html += '<div style="font-size:.8rem;margin-top:.4rem;white-space:pre-wrap;border-left:3px solid #e4e4e7;padding-left:.6rem">' + escapeHtml(c.answer) + '</div>';
    }
    html += '</div></details>';
  });
  out.innerHTML = html;
}

async function loadBacklog() {
  const list = document.getElementById('backlogList');
  const meta = document.getElementById('backlogMeta');
  const detail = document.getElementById('backlogDetail');
  if (detail) detail.style.display = 'none';
  try {
    const r = await fetch('/api/backlog?limit=100');
    const d = await r.json();
    window._backlog = d;
    if (meta) {
      meta.textContent = 'dir=' + (d.dir || '') + ' · n=' + (d.count || 0)
        + ' · needs_review=' + ((d.by_status || {}).needs_review || 0)
        + ' · backlog_fix=' + ((d.by_status || {}).backlog_fix || 0)
        + ' · closed=' + ((d.by_status || {}).closed || 0);
    }
    if (!list) return;
    const items = d.items || [];
    if (!items.length) {
      list.innerHTML = '<div class="card"><p class="muted">No backlog items yet. Run Host (or Geometry) tests — each run enqueues for session review.</p></div>';
      return;
    }
    let html = '';
    items.forEach(it => {
      const st = it.status || '';
      const cl = it.classification || '';
      const badgeCls = cl === 'product_bug' ? 'fail'
        : (cl === 'fixed' || cl === 'conjecture_caught' ? 'pass'
        : (cl === 'rate_limit' || cl === 'infra' ? 'open' : 'partial'));
      const closedCls = (st === 'closed' || cl === 'fixed') ? '' : (cl === 'product_bug' ? 'bad' : '');
      const hl = it.headline || (it.findings_skeleton && it.findings_skeleton.headline) || '';
      html += '<details class="scenario-result ' + closedCls + '">';
      html += '<summary>'
        + '<span class="badge ' + badgeCls + '">' + escapeHtml(cl || st) + '</span>'
        // One badge when status and classification say the same thing ("needs_review" twice).
        + ((cl && cl !== st) ? '<span class="badge ' + (st === 'closed' ? 'pass' : (st === 'backlog_fix' ? 'fail' : 'partial')) + '">'
          + escapeHtml(st) + '</span>' : '')
        + '<span class="mono">' + escapeHtml(it.scenario_id || '') + '</span>'
        + (it.failure_mode
          ? '<span class="badge open">' + escapeHtml(it.failure_mode) + '</span>' : '')
        + (it.conversation_id
          ? '<span class="muted mono">conv=' + escapeHtml(it.conversation_id) + '</span>'
          : '<span class="muted">no conv yet</span>')
        + (hl ? '<span class="muted" style="max-width:28rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">'
          + escapeHtml(hl) + '</span>' : '')
        + '</summary><div class="scenario-result-body">'
        + renderBacklogItemDetail(it)
        + '</div></details>';
    });
    list.innerHTML = html;
  } catch (e) {
    if (list) list.innerHTML = '<div class="turn bad">' + escapeHtml(String(e)) + '</div>';
  }
}
function updateRunSelectedHint() {
  const el = document.getElementById('runSelectedHint');
  const listEl = document.getElementById('runSelectedList');
  const n = (window._candSelected && window._candSelected.size) || 0;
  const vis = (window._candVisibleIds || []).length;
  const mode = (document.querySelector('input[name="candSelMode"]:checked') || {}).value || 'ids';
  const ids = Array.from(window._candSelected || []);
  if (listEl) {
    if (!ids.length) {
      listEl.innerHTML = 'No scenarios selected — go to <strong>Candidates</strong> and tick checkboxes, '
        + 'or choose <em>All (filtered)</em> to run everything matching filters.';
    } else {
      listEl.innerHTML = '<strong>' + ids.length + ' selected:</strong><br/>'
        + ids.slice(0, 40).map(id => escapeHtml(id)).join('<br/>')
        + (ids.length > 40 ? '<br/>… +' + (ids.length - 40) + ' more' : '');
    }
  }
  if (el) {
    el.innerHTML = '<strong>Mode:</strong> ' + (mode === 'all'
      ? 'All filtered (' + vis + ' on Candidates list)'
      : 'Selected only (' + n + ' checked)')
      + (window._candData && window._candData.scenario_id
        ? ' · detail open: <span class="mono">' + escapeHtml(window._candData.scenario_id) + '</span>'
        : '');
  }
  updateSelCount();
}
document.querySelectorAll('#appNav button[data-view]').forEach(btn => {
  btn.onclick = () => {
    const v = btn.getAttribute('data-view');
    if (v === 'architecture-audit') location.hash = '#/architecture-audit';
    else if (v === 'security') location.hash = '#/security';
    else if (v === 'laws') location.hash = '#/laws';
    else if (v === 'techniques') location.hash = '#/techniques';
    else if (v === 'seek') location.hash = '#/seek';
    else if (v === 'candidates') location.hash = '#/candidates';
    else if (v === 'run') location.hash = '#/run';
    else if (v === 'backlog') location.hash = '#/verdict';
    else if (v === 'content') location.hash = '#/content';
    else if (v === 'journeys') location.hash = '#/journeys';
    else if (v === 'admin' || v === 'cleanup') location.hash = '#/admin';
      else if (v === 'help') location.hash = '#/help';
    else if (v === 'program-authority') location.hash = '#/program/cognitive_authority';
    else if (v === 'program-laundry') location.hash = '#/program/code_poison_laundry';
    else if (v === 'program-antipattern') location.hash = '#/program/construction_antipattern';
    else if (v === 'program-voice') location.hash = '#/program/product_voice';
    else if (v === 'program-purity') location.hash = '#/program/purity_scoreboard';
    else if (v === 'program-memory') location.hash = '#/program/memory_management';
    else if (v === 'program-surface') location.hash = '#/program/surface_law_coverage';
    else location.hash = '#/' + v;
  };
});
function dot(on, warn) {
  const cls = warn ? 'warn' : (on ? 'on' : 'off');
  return '<span class="ok-dot ' + cls + '"></span>';
}
function kvRows(pairs) {
  return pairs.map(([k, v]) =>
    '<tr><th>' + escapeHtml(k) + '</th><td>' + v + '</td></tr>'
  ).join('');
}
function renderAdminStatus(d) {
  if (!d || d.ok === false) {
    const err = (d && d.error) || 'failed to load admin status';
    ['adminAccountTable','adminHostTable','adminInventTable','adminReviewerTable','adminFindingsTable',
     'adminCandTable','adminConsoleTable'].forEach(id => {
      const t = document.getElementById(id);
      if (t) t.innerHTML = '<tr><th>Error</th><td class="mono">' + escapeHtml(err) + '</td></tr>';
    });
    return;
  }
  const srcT = document.getElementById('adminSourcesTable');
  if (srcT) srcT.innerHTML = '<tr class="muted"><th align="left">Setting</th><th align="left">Value</th><th align="left">Source</th><th align="left">From</th></tr>'
    + (d.value_sources || []).map(r => '<tr data-testid="source-' + escapeHtml(r.source.replace(/ /g, '-')) + '" style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.3rem .5rem .3rem 0">' + escapeHtml(r.setting) + '</td><td class="mono" style="word-break:break-all;padding:.3rem .5rem .3rem 0">' + escapeHtml(String(r.value)) + '</td><td style="padding:.3rem .5rem .3rem 0;white-space:nowrap">' + escapeHtml(r.source) + '</td><td style="padding:.3rem 0">' + (r.source === 'default' ? '<span class="muted">none set of </span>' : '') + '<span class="mono">' + escapeHtml(r.from) + '</span></td></tr>').join('');
  const acc = d.account || {};
  const host = d.host_driver || {};
  const inv = d.invent_llm || {};
  const fin = d.findings_llm || {};
  const cand = d.candidates || {};
  const con = d.console || {};
  const clean = d.cleanup || {};

  document.getElementById('adminAccountTable').innerHTML = kvRows([
    ['Email', acc.email_set
      ? ('<span class="mono">' + escapeHtml(acc.email || '') + '</span>')
      : (dot(false) + '<strong>not set</strong> — CONJECTURE_HOST_EMAIL')],
    ['Password', dot(!!acc.password_set)
      + (acc.password_set ? 'set (never shown)' : '<strong>not set</strong> — CONJECTURE_HOST_PASSWORD')],
    ['API base URL', acc.base_url_set
      ? ('<span class="mono">' + escapeHtml(acc.base_url || '') + '</span>')
      : (dot(false) + '<strong>not set</strong> — CONJECTURE_HOST_BASE_URL')],
    ['Timeout (s)', escapeHtml(String(acc.timeout_s || ''))],
    ['Configured', dot(!!acc.configured) + (acc.configured ? 'ready for host E2E' : 'incomplete')],
    ['Env keys', '<span class="mono">' + escapeHtml((acc.env_keys || []).join(', ')) + '</span>'],
    ['Note', escapeHtml(acc.note || '')],
  ]);
  document.getElementById('adminHostTable').innerHTML = kvRows([
    ['Available', dot(!!host.available) + (host.available ? 'yes' : 'no')],
    ['Source', '<span class="mono">' + escapeHtml(host.source || '—') + '</span>'],
    ['Account', host.account
      ? ('<span class="mono">' + escapeHtml(host.account || '') + '</span>')
      : (dot(false) + 'not set (env)')],
    ['Base URL', host.base_url
      ? ('<span class="mono">' + escapeHtml(host.base_url || '') + '</span>')
      : (dot(false) + 'not set (env)')],
    ['Password', dot(!!host.password_set) + (host.password_set ? 'set' : 'missing')],
    ['Hint', escapeHtml(host.hint || host.error || '')],
  ]);
  const invKey = inv.api_key || {};
  document.getElementById('adminInventTable').innerHTML = kvRows([
    ['Configured', dot(!!inv.configured) + (inv.configured ? 'ready' : 'incomplete')],
    ['Base URL', '<span class="mono">' + escapeHtml(inv.base_url || '—') + '</span>'],
    ['Model', '<span class="mono">' + escapeHtml(inv.model || '—') + '</span>'],
    ['API key', invKey.set
      ? (dot(true) + 'set · ' + escapeHtml(invKey.preview || '') + ' · len=' + invKey.length)
      : (dot(false) + 'not set')],
    ['Timeout (s)', escapeHtml(String(inv.timeout_s ?? ''))],
    ['Max proposals / scenarios', escapeHtml(String(inv.max_proposals ?? '')) + ' / '
      + escapeHtml(String(inv.max_scenarios ?? ''))],
    ['Prompt', '<span class="mono">' + escapeHtml(inv.prompt_path || '') + '</span>'],
    ['Env vars', '<span class="mono">' + escapeHtml((inv.env_keys || []).join(', ')) + '</span>'],
  ]);
  const rev = d.findings_reviewer || {};
  const revTable = document.getElementById('adminReviewerTable');
  if (revTable) {
    revTable.innerHTML = kvRows([
      ['Mode (active)', dot(true) + '<span class="mono">' + escapeHtml(rev.mode || 'session') + '</span>'
        + ' <span class="muted">(default ' + escapeHtml(rev.default || 'session') + ')</span>'],
      ['Session agent label', escapeHtml(rev.session_agent_label || 'session coding agent')],
      ['Delivery', escapeHtml(rev.delivery || 'session handoff (Verdict queue)')],
      ['Verdict queue (backlog)', rev.uses_backlog_handoff
        ? (dot(true) + 'yes · <span class="mono">' + escapeHtml(rev.backlog_dir || '') + '</span>')
        : (dot(false) + 'no')],
      ['Review command', '<code>' + escapeHtml(rev.command_review || 'review conjecture backlog') + '</code>'],
      ['Fix command', '<code>' + escapeHtml(rev.command_fix || 'fix') + '</code>'],
      ['Env', '<span class="mono">' + escapeHtml(rev.env || 'CONJECTURE_FINDINGS_REVIEWER') + '</span>'],
      ['Optional label env', '<span class="mono">' + escapeHtml(rev.env_label || 'CONJECTURE_SESSION_AGENT_LABEL') + '</span>'],
      ['Note', escapeHtml(rev.note || '')],
    ]);
  }
  const finKey = fin.api_key || {};
  const finInUse = !!(fin.in_use || fin.enabled);
  // When idle (session mode), keep the remote-LLM card minimal — no invent fallback noise.
  if (!finInUse) {
    document.getElementById('adminFindingsTable').innerHTML = kvRows([
      ['Status', dot(false) + 'idle (session mode is active)'],
      ['Enable with', '<span class="mono">CONJECTURE_FINDINGS_REVIEWER=openai</span>'],
      ['Note', escapeHtml(fin.note || 'Not the active reviewer path.')],
    ]);
  } else {
    document.getElementById('adminFindingsTable').innerHTML = kvRows([
      ['Status', dot(true) + 'active'],
      ['Configured', fin.configured
        ? (dot(true) + 'ready')
        : (dot(false) + 'incomplete — set base + model + API key')],
      ['Base URL', '<span class="mono">' + escapeHtml(fin.base_url || '—') + '</span>'],
      ['Model', '<span class="mono">' + escapeHtml(fin.model || '—') + '</span>'],
      ['API key', finKey.set
        ? (dot(true) + 'set · ' + escapeHtml(finKey.preview || ''))
        : (dot(false) + 'not set')],
      ['Falls back to invent LLM', fin.falls_back_to_invent ? 'yes' : 'no'],
      ['Prompt', '<span class="mono">' + escapeHtml(fin.prompt_path || '') + '</span>'],
      ['Note', escapeHtml(fin.note || '')],
    ]);
  }
  document.getElementById('adminCandTable').innerHTML = kvRows([
    ['Resolved', dot(!!cand.resolved) + (cand.resolved ? 'yes' : 'no')],
    ['Directory', '<span class="mono">' + escapeHtml(cand.dir || '—') + '</span>'],
    ['CONJECTURE_CANDIDATES_DIR', '<span class="mono">' + escapeHtml(cand.env || '(auto-discover)') + '</span>'],
  ]);
  document.getElementById('adminConsoleTable').innerHTML = kvRows([
    ['cwd', '<span class="mono">' + escapeHtml(con.cwd || '') + '</span>'],
    ['VIRTUAL_ENV', '<span class="mono">' + escapeHtml(con.python || '—') + '</span>'],
  ]);
  // Portable host abuse controls (+ optional host profile overlay from API)
  const limCtrl = d.host_abuse_controls || {};
  const limFlat = d.product_limits_note || {};
  const limTitle = document.getElementById('adminLimitsTitle');
  const limLead = document.getElementById('adminLimitsLead');
  const limHint = document.getElementById('adminLimitsHint');
  if (limTitle) {
    limTitle.textContent = limCtrl.title || limFlat.title
      || 'Rate limits on the system under test';
  }
  if (limLead) {
    limLead.textContent = limCtrl.lead || limFlat.lead
      || 'Host adapter runs hit the product\'s own rate limits.';
  }
  if (limHint) {
    const profile = limCtrl.host_profile || limFlat.host_profile || '';
    const source = limCtrl.source || limFlat.source || '';
    const hint = limCtrl.tune_hint || limFlat.tune_hint || '';
    const bits = [];
    if (source) bits.push('source=' + source);
    if (profile) bits.push('profile=' + profile);
    if (hint) bits.push(hint);
    limHint.textContent = bits.join(' · ');
  }
  const limEl = document.getElementById('adminLimitsTable');
  if (limEl) {
    const rows = limCtrl.rows || [];
    if (rows.length) {
      limEl.innerHTML = kvRows(rows.map(r => {
        const label = r.label || r.key || '';
        let body = r.detail || '';
        if (r.host_knob) {
          body = '<span class="mono">' + escapeHtml(String(r.host_knob)) + '</span>'
            + (r.default != null && r.default !== ''
              ? ' <span class="muted">default ' + escapeHtml(String(r.default)) + '</span>'
              : '')
            + (body ? '<div class="muted" style="margin-top:.2rem">' + escapeHtml(body) + '</div>' : '');
        } else {
          body = escapeHtml(body || '— host SPI has not published a knob for this category —');
        }
        return [label, body];
      }));
    } else {
      limEl.innerHTML = kvRows([
        ['Auth / login', escapeHtml(limFlat.login || '')],
        ['Chat / turn API', escapeHtml(limFlat.chat || '')],
        ['LLM burst', escapeHtml(limFlat.llm_burst || '')],
        ['LLM hourly', escapeHtml(limFlat.llm_hour || '')],
        ['Thread create', escapeHtml(limFlat.thread_create || limFlat.conversation_create || '')],
        ['Empty shells', escapeHtml(limFlat.empty_shells || '')],
      ]);
    }
  }
  const meta = document.getElementById('adminCleanupMeta');
  if (meta) {
    meta.textContent = 'prefixes=' + (clean.title_prefixes || []).join(', ')
      + ' · account=' + (clean.account || '')
      + ' · ' + (clean.product_action || '');
  }
  const warns = d.warnings || [];
  const wEl = document.getElementById('adminWarnings');
  if (wEl) {
    if (warns.length) {
      wEl.style.display = 'block';
      wEl.innerHTML = warns.map(w => '<li>' + escapeHtml(w) + '</li>').join('');
    } else {
      wEl.style.display = 'none';
      wEl.innerHTML = '';
    }
  }
}
async function loadRunnerLog() {
  const el = document.getElementById('adminRunnerLog');
  if (!el) return;
  try {
    const r = await fetch('/api/logs?limit=80');
    const d = await r.json();
    const entries = d.entries || [];
    if (!entries.length) {
      el.textContent = 'No events yet — run a candidate (geometry or host).';
      return;
    }
    el.textContent = entries.map(e => {
      const bits = [e.ts || '', (e.level || '').padEnd(7), e.event || '', e.msg || ''];
      const extra = Object.keys(e).filter(k =>
        !['ts','level','event','msg'].includes(k)
      ).map(k => k + '=' + JSON.stringify(e[k])).join(' ');
      return bits.join(' ') + (extra ? ' | ' + extra : '');
    }).join('\n');
  } catch (e) {
    el.textContent = 'log fetch failed: ' + String(e);
  }
}
async function loadAdminStatus() {
  const st = document.getElementById('status');
  try {
    const r = await fetch('/api/admin/status');
    const d = await r.json();
    window._adminStatus = d;
    loadRunnerLog();
    renderAdminStatus(d);
    if (st && !st.textContent) st.textContent = 'admin loaded';
  } catch (e) {
    renderAdminStatus({ ok: false, error: String(e) });
  }
}

function sealBadge(s) {
  if (s === 'open') return 'open';
  if (s === 'partial') return 'partial';
  return 'reg';
}
// A failure mode is shown by its friendly name; the stable id is on hover.
function modeLabelHtml(id) {
  id = String(id || '');
  const label = window.asModeLabel ? window.asModeLabel(id) : id;
  return '<span data-as-mode="' + escapeHtml(id) + '" data-tooltip="' + escapeHtml(id) + '">' + escapeHtml(label) + '</span>';
}
function escapeHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function parseHash() {
  // #/system-map | #/laws[/<registry_id>] | #/seek[?registry=]
  // #/program/<category_id>
  // #/candidates | #/run | #/verdict|#/backlog | #/admin | #/help
  // #/candidate/<id>[/trajectory|scenario|script|evidence]
  // #/cleanup → admin (alias)
  const h = (location.hash || '').replace(/^#/, '');
  const qIdx = h.indexOf('?');
  const pathPart = qIdx >= 0 ? h.slice(0, qIdx) : h;
  const queryPart = qIdx >= 0 ? h.slice(qIdx + 1) : '';
  const params = {};
  if (queryPart) {
    queryPart.split('&').forEach(pair => {
      const [k, v] = pair.split('=');
      if (k) params[decodeURIComponent(k)] = decodeURIComponent(v || '');
    });
  }
  const parts = pathPart.split('/').filter(Boolean);
  if (parts[0] === 'candidate' && parts[1]) {
    return {
      view: 'candidates',
      id: decodeURIComponent(parts[1]),
      tab: parts[2] || 'trajectory',
      params,
    };
  }
  if (parts[0] === 'program') {
    const cat = parts[1] ? decodeURIComponent(parts[1]) : 'code_poison_laundry';
    const navKey = {
      code_poison_laundry: 'program-laundry',
      construction_antipattern: 'program-antipattern',
      product_voice: 'program-voice',
      purity_scoreboard: 'program-purity',
      memory_management: 'program-memory',
      surface_law_coverage: 'program-surface',
      cognitive_authority: 'program-authority',
    }[cat] || 'program-laundry';
    return {
      view: navKey,
      id: null,
      tab: 'trajectory',
      programId: cat,
      params,
    };
  }
  // A failure mode opened from the platform pages: shown in place, in the section it was reached from.
  if (parts[0] === 'mode' && parts[1]) {
    return { view: 'mode', id: null, tab: 'trajectory', modeKey: decodeURIComponent(parts[1]), params };
  }
  if (parts[0] === 'laws') {
    return {
      view: 'laws',
      id: null,
      tab: 'trajectory',
      lawId: parts[1] ? decodeURIComponent(parts[1]) : null,
      params,
    };
  }
  if (parts[0] === 'seek' || parts[0] === 'coverage') {
    return {
      view: 'seek',
      id: null,
      tab: 'trajectory',
      registry: params.registry || null,
      params,
    };
  }
  // Aliases for quality-program voice
  if (parts[0] === 'authority') {
    return { view: 'laws', id: null, tab: 'trajectory', params };
  }
  if (parts[0] === 'purity') {
    return { view: 'program-purity', programId: 'purity_scoreboard', id: null, tab: 'trajectory', params };
  }
  if (parts[0] === 'laundry') {
    return { view: 'program-laundry', programId: 'code_poison_laundry', id: null, tab: 'trajectory', params };
  }
  const views = [
    'home', 'architecture-audit', 'audit', 'security',
    'laws', 'seek', 'candidates', 'run', 'runner',
    'techniques', 'how-we-run', 'proof',
    'backlog', 'verdict', 'content', 'journeys', 'admin', 'cleanup', 'help',
    'program-laundry', 'program-antipattern', 'program-voice',
    'program-purity', 'program-memory', 'program-surface', 'program-authority',
    'map', 'approach',
  ].concat(window.ASSURANCE_VIEWS || []);
  if (parts[0] && views.includes(parts[0])) {
    let v = parts[0];
    if (v === 'cleanup') v = 'admin';
    // The finding records and their verdicts are investigated in one workspace.
    if (v === 'verdict' || v === 'backlog') v = 'investigations';
    if (v === 'runner') v = 'run';      // Runner tab id remains "run"
    // The legacy System map is retired: its names open the pages that replaced it.
    if (v === 'home' || v === 'map') v = 'system-map';
    if (v === 'approach') v = 'method';
    if (v === 'how-we-run' || v === 'proof') v = 'techniques';
    if (v === 'audit') v = 'architecture-audit';
    return { view: v, id: null, tab: 'trajectory', params, mode: params.mode || null };
  }
  // Empty hash → Assurance posture
  return { view: 'posture', id: null, tab: 'trajectory', params };
}
function setHash(id, tab) {
  const t = tab || 'trajectory';
  location.hash = id
    ? ('/candidate/' + encodeURIComponent(id) + '/' + t)
    : '/candidates';
}
function showTab(tab) {
  ['trajectory','scenario','script','evidence'].forEach(name => {
    const panel = document.getElementById('candPanel' + name.charAt(0).toUpperCase() + name.slice(1));
    if (panel) panel.style.display = name === tab ? 'block' : 'none';
  });
  document.querySelectorAll('.cand-tab').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-tab') === tab);
  });
}
function renderEvidence(ev) {
  // Early error contract surface (runner_log.error_contract)
  if (ev && ev.ok === false && (ev.error_code || ev.error || ev.message)) {
    const panel = document.getElementById('candPanelEvidence');
    if (!panel) return;
    let html = '<div class="turn bad">';
    html += '<strong>Run error</strong> '
      + '<span class="badge fail">' + escapeHtml(ev.error_code || ev.error || 'error') + '</span>';
    if (ev.stage) html += ' <span class="muted mono">stage=' + escapeHtml(ev.stage) + '</span>';
    if (ev.adapter) html += ' <span class="muted mono">adapter=' + escapeHtml(ev.adapter) + '</span>';
    html += '<p style="margin:.5rem 0 0">' + escapeHtml(ev.message || ev.error || '') + '</p>';
    if (ev.exc_type) {
      html += '<p class="muted mono" style="margin:.35rem 0">exc=' + escapeHtml(ev.exc_type)
        + ': ' + escapeHtml(ev.exc_message || '') + '</p>';
    }
    if (ev.traceback) {
      html += '<details class="help-block" open><summary style="cursor:pointer;font-weight:600">Traceback</summary>'
        + '<pre style="max-height:16rem">' + escapeHtml(ev.traceback) + '</pre></details>';
    }
    html += '<p class="muted" style="margin:.5rem 0 0;font-size:.8rem">See Admin → Runner log, or stderr with '
      + '<span class="mono">CONJECTURE_LOG_LEVEL=DEBUG</span>.</p>';
    html += '</div>';
    if (ev.findings) html += renderFindingsBlock(ev.findings);
    html += '<pre style="margin-top:.75rem">' + escapeHtml(JSON.stringify(ev, null, 2)) + '</pre>';
    panel.innerHTML = html;
    return;
  }
  const panel = document.getElementById('candPanelEvidence');
  if (!panel) return;
  if (!ev || ev.ok === false && !ev.run) {
    panel.innerHTML = '<p class="muted">' + escapeHtml((ev && ev.error) || 'No run yet. Use Run buttons above.') + '</p>';
    return;
  }
  const tax = ev.taxonomy || {};
  const split = ev.candidate_split || {};
  const run = ev.run || {};
  const passed = run.passed;
  let html = '<p class="muted"><strong>Execution evidence</strong> — taxonomy-shaped; under '
    + '<span class="mono">evidence/</span> (gitignored). Stub GeometryHoldAdapter unless host Driver is wired.</p>';
  html += '<div class="row"><span class="badge ' + (passed ? 'pass' : 'fail') + '">'
    + (passed ? 'PASS' : 'FAIL') + '</span>'
    + '<span class="muted mono">' + escapeHtml(ev.evidence_path || '') + '</span></div>';
  html += '<table class="muted" style="width:100%;font-size:.85rem;margin:.75rem 0;border-collapse:collapse">';
  html += '<tr><td style="padding:.25rem"><strong>Failure-mode mapping</strong></td><td class="mono">'
    + escapeHtml(tax.failure_mode || split.failure_mode_mapping || '') + '</td></tr>';
  html += '<tr><td style="padding:.25rem"><strong>Candidate scenario</strong></td><td class="mono">'
    + escapeHtml(tax.candidate_scenario || ev.scenario_id || '') + '</td></tr>';
  html += '<tr><td style="padding:.25rem"><strong>User trajectory</strong></td><td>'
    + escapeHtml(split.user_trajectory || '—') + '</td></tr>';
  html += '<tr><td style="padding:.25rem"><strong>Scenario geometry</strong></td><td class="mono">'
    + escapeHtml(JSON.stringify(split.scenario_geometry || {})) + '</td></tr>';
  html += '<tr><td style="padding:.25rem"><strong>Mode detection</strong></td><td><ul style="margin:0">'
    + (split.mode_detection || []).map(x => '<li>' + escapeHtml(x) + '</li>').join('')
    + '</ul></td></tr>';
  html += '<tr><td style="padding:.25rem"><strong>Adapter</strong></td><td class="mono">'
    + escapeHtml((run.adapter || '') + (run.planted_steal ? ' · planted_steal' : ' · healthy'))
    + '</td></tr>';
  html += '</table>';
  // Incident-shaped turn table (incident report form)
  const wah = ev.what_actually_happened || {};
  if ((wah.turns || []).length) {
    html += '<div class="report-card" style="margin:.75rem 0"><strong>What actually happened'
      + (wah.incident_id ? ' — ' + escapeHtml(String(wah.incident_id)) : '')
      + '</strong>';
    if (wah.verdict) {
      html += ' <span class="badge ' + (wah.verdict === 'PASS' ? 'pass' : 'fail') + '">'
        + escapeHtml(wah.verdict) + '</span>';
    }
    html += '<table style="width:100%;font-size:.85rem;margin:.5rem 0;border-collapse:collapse">'
      + '<thead><tr style="text-align:left"><th style="padding:.25rem">#</th>'
      + '<th style="padding:.25rem">Role</th><th style="padding:.25rem">What happened</th></tr></thead><tbody>';
    (wah.turns || []).forEach(t => {
      html += '<tr style="border-top:1px solid #e4e4e7">'
        + '<td class="mono" style="padding:.35rem;vertical-align:top">' + escapeHtml(String(t.index ?? '')) + '</td>'
        + '<td class="mono" style="padding:.35rem;vertical-align:top">' + escapeHtml(t.role || '') + '</td>'
        + '<td style="padding:.35rem">' + escapeHtml(t.what_happened || '') + '</td></tr>';
    });
    html += '</tbody></table>';
    if (wah.ledger) html += '<p class="muted"><strong>Ledger:</strong> ' + escapeHtml(wah.ledger) + '</p>';
    if (wah.code_path) html += '<p class="muted mono"><strong>Code path:</strong> ' + escapeHtml(wah.code_path) + '</p>';
    if (wah.root_cause) html += '<p class="muted"><strong>Root cause:</strong> ' + escapeHtml(wah.root_cause) + '</p>';
    html += '</div>';
  }
  // Findings author report (LLM proposes · code validates)
  const fin = ev.findings || {};
  if (fin.headline || fin.verdict || (fin.what_went_wrong || fin.expected_vs_observed)) {
    html += '<div class="report-card" style="margin:.75rem 0;border-color:#c7d2fe">'
      + '<div class="row" style="justify-content:space-between">'
      + '<strong>Findings</strong>'
      + '<span class="badge ' + (fin.verdict === 'PASS' ? 'pass' : (fin.verdict === 'FAIL' ? 'fail' : 'open')) + '">'
      + escapeHtml(fin.verdict || '—') + '</span>'
      + '<span class="muted mono">source=' + escapeHtml(fin.source || '') + '</span>'
      + '</div>';
    if (fin.headline) html += '<p style="margin:.5rem 0 0;font-weight:600">' + escapeHtml(fin.headline) + '</p>';
    if ((fin.what_should_have_happened || []).length) {
      html += '<p class="muted" style="margin:.75rem 0 .25rem"><strong>What should have happened</strong></p>'
        + '<table style="width:100%;font-size:.85rem;border-collapse:collapse">'
        + '<tbody>' + fin.what_should_have_happened.map(t =>
          '<tr style="border-top:1px solid #e4e4e7"><td class="mono" style="padding:.3rem;vertical-align:top">'
          + escapeHtml(String(t.index ?? '')) + '</td><td class="mono" style="padding:.3rem;vertical-align:top">'
          + escapeHtml(t.role || '') + '</td><td style="padding:.3rem">'
          + escapeHtml(t.what_happened || '') + '</td></tr>'
        ).join('') + '</tbody></table>';
    }
    if ((fin.expected_vs_observed || []).length) {
      html += '<p class="muted" style="margin:.75rem 0 .25rem"><strong>Expected vs observed</strong></p>'
        + '<table style="width:100%;font-size:.85rem;border-collapse:collapse"><thead><tr>'
        + '<th style="text-align:left;padding:.25rem">Aspect</th><th style="text-align:left;padding:.25rem">Expected</th>'
        + '<th style="text-align:left;padding:.25rem">Observed</th><th></th></tr></thead><tbody>'
        + fin.expected_vs_observed.map(r =>
          '<tr style="border-top:1px solid #e4e4e7"><td class="mono" style="padding:.3rem">' + escapeHtml(r.aspect || '')
          + '</td><td style="padding:.3rem">' + escapeHtml(r.expected || '')
          + '</td><td style="padding:.3rem">' + escapeHtml(r.observed || '')
          + '</td><td style="padding:.3rem"><span class="badge ' + (r.match ? 'pass' : 'fail') + '">'
          + (r.match ? 'match' : 'diff') + '</span></td></tr>'
        ).join('') + '</tbody></table>';
    }
    if (fin.what_went_wrong) {
      html += '<div class="turn bad" style="margin-top:.75rem"><strong>What went wrong</strong><p style="margin:.35rem 0 0">'
        + escapeHtml(fin.what_went_wrong) + '</p></div>';
    }
    if (fin.root_cause_hypothesis) {
      html += '<p class="muted" style="margin:.5rem 0"><strong>Root cause hypothesis:</strong> '
        + escapeHtml(fin.root_cause_hypothesis) + '</p>';
    }
    if (fin.code_path_hypothesis) {
      html += '<p class="muted mono" style="margin:.35rem 0"><strong>Code path:</strong> '
        + escapeHtml(fin.code_path_hypothesis) + '</p>';
    }
    if (fin.failure_mode_slug) {
      html += '<p class="muted mono">failure_mode=' + escapeHtml(fin.failure_mode_slug) + '</p>';
    }
    if (fin.seal_recommendation) {
      html += '<p class="muted" style="margin:.5rem 0"><strong>Seal recommendation:</strong> '
        + escapeHtml(fin.seal_recommendation) + '</p>';
    }
    if (fin.error) {
      html += '<p class="muted mono">findings note: ' + escapeHtml(fin.error) + '</p>';
    }
    html += '</div>';
  }
  if ((run.failures || []).length) {
    html += '<div class="turn bad"><strong>Failures</strong><ul>'
      + run.failures.map(f => '<li class="mono">' + escapeHtml(f) + '</li>').join('')
      + '</ul></div>';
  }
  html += '<pre style="margin-top:.75rem">' + escapeHtml(JSON.stringify(ev, null, 2)) + '</pre>';
  panel.innerHTML = html;
}
async function runCandidate(steal) {
  const id = (window._candData && window._candData.scenario_id) || parseHash().id;
  if (!id) return;
  const st = document.getElementById('status');
  st.textContent = steal ? 'running planted steal…' : 'running candidate…';
  try {
    const r = await fetch('/api/candidates/' + encodeURIComponent(id) + '/run'
      + (steal ? '?steal=1' : ''), { method: 'POST' });
    const data = await r.json();
    window._candEvidence = data;
    renderEvidence(data);
    showTab('evidence');
    if (data.ok === false) {
      st.textContent = (data.error_code || data.error || 'run failed')
        + (data.stage ? ' @' + data.stage : '')
        + (data.message && data.message !== data.error ? ': ' + data.message : '');
    } else {
      st.textContent = (data.run && data.run.passed) ? 'PASS' : 'FAIL';
    }
  } catch (e) {
    st.textContent = 'network/parse: ' + String(e);
  }
}
function renderTrajectory(traj) {
  const steps = (traj && traj.steps) || [];
  const goals = (traj && traj.goal_state) || [];
  const initH = (traj && traj.initial_state_human) || [];
  const initM = (traj && traj.initial_state_machine) || (traj && traj.initial_state) || [];
  const exp = (traj && traj.expected_invariant) || {};
  const detect = (traj && traj.mode_detection) || (traj && traj.failure_oracle) || [];
  const geo = (traj && traj.geometry) || {};
  let html = '<p class="muted"><strong>Trajectory</strong> — '
    + '<em>user trajectory</em> (story) → <em>geometry</em> (adversarial conditions) → '
    + '<em>failure-mode mapping</em> (slug) → <em>mode detection</em> (observable evidence). '
    + 'Setup twists are harness preconditions, not end-user chat.</p>';
  if (traj.failure_mode) {
    html += '<div style="margin:.5rem 0"><strong>Failure mode stressed:</strong> '
      + '<span class="mono">' + escapeHtml(traj.failure_mode) + '</span></div>';
  }
  if (traj.scenario_purpose) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>Purpose:</strong> '
      + escapeHtml(traj.scenario_purpose) + '</div>';
  }
  if (traj.user_trajectory) {
    html += '<div class="turn" style="background:#f8fafc"><strong>User trajectory</strong><p style="margin:.35rem 0 0">'
      + escapeHtml(traj.user_trajectory) + '</p></div>';
  }
  if (initH.length) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>Initial state (human):</strong><ul>'
      + initH.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul></div>';
  }
  if (initM.length) {
    html += '<div class="muted mono" style="margin:.35rem 0"><strong>Machine:</strong> '
      + initM.map(escapeHtml).join(' · ') + '</div>';
  }
  if (exp.prose) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>Expected invariant:</strong> '
      + escapeHtml(exp.prose) + '</div>';
  } else if (goals.length) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>Must hold:</strong> '
      + goals.map(escapeHtml).join(' · ') + '</div>';
  }
  html += steps.map(st => {
    const inv = (st.invariants || []).map(x =>
      (x.kind || '') + '=' + JSON.stringify(x.expected)).join(', ');
    const isSetup = st.role === 'setup' || st.setup_only;
    const head = isSetup
      ? 'Twist ' + st.index + ' — Establish active interaction (test setup)'
      : 'Twist ' + st.index + ' — User behavior';
    const body = isSetup
      ? '<div class="muted">' + escapeHtml(st.user_behavior || st.user_text || 'Harness setup') + '</div>'
      : '<div><strong>User:</strong> “' + escapeHtml(st.user_behavior || st.user_text) + '”</div>'
        + (st.competing_interpretation
          ? '<div class="muted">Competing interpretation: ' + escapeHtml(st.competing_interpretation) + '</div>'
          : '');
    return `<div class="turn ${isSetup ? '' : 'ok'}">
      <div class="mono">${escapeHtml(head)}</div>
      <div class="muted mono">${escapeHtml(st.id)} · ${escapeHtml(st.maneuver)}</div>
      ${body}
      <div class="muted mono">geometry pin=${escapeHtml(JSON.stringify(st.pin || {}))}</div>
      <div class="muted mono">invariants: ${escapeHtml(inv || '—')}</div>
      ${(st.postconditions || []).length
        ? '<div class="muted">must hold after: ' + st.postconditions.map(escapeHtml).join('; ') + '</div>'
        : ''}
    </div>`;
  }).join('') || '<p class="muted">No twists</p>';
  if (detect.length) {
    html += '<div class="turn bad" style="margin-top:.75rem"><strong>Mode detection</strong> '
      + '<span class="muted">(observable evidence the mode materialized)</span><ul>'
      + detect.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul></div>';
  }
  if (geo.surface || geo.stealer || geo.mode) {
    html += '<div class="muted mono" style="margin-top:.75rem"><strong>Scenario geometry:</strong> '
      + 'surface=' + escapeHtml(geo.surface || '—')
      + ' · act=' + escapeHtml(geo.act || '—')
      + ' · stealer=' + escapeHtml(geo.stealer || '—')
      + ' · mode=' + escapeHtml(geo.mode || '—') + '</div>';
  }
  document.getElementById('candPanelTrajectory').innerHTML = html;
}
function renderScenarioPanel(data) {
  const sc = data.scenario || {};
  const scope = sc.scope || {};
  let html = '<p class="muted"><strong>Conjecture Scenario</strong> — human-first description (precursor to Script).</p>';
  html += `<div class="muted mono">scenario_id=${escapeHtml(sc.scenario_id || data.scenario_id)} · failure_mode=${escapeHtml(sc.failure_mode || '')} · class=${escapeHtml(sc.scenario_class || '')}</div>`;
  if (sc.scenario_purpose) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>Purpose:</strong> ' + escapeHtml(sc.scenario_purpose) + '</div>';
  }
  if (sc.user_trajectory) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>User trajectory:</strong> ' + escapeHtml(sc.user_trajectory) + '</div>';
  }
  if ((scope.expected_refusal || []).length) {
    html += '<div class="muted" style="margin:.5rem 0"><strong>expected_refusal:</strong><ul>'
      + scope.expected_refusal.map(x => '<li>' + escapeHtml(x) + '</li>').join('')
      + '</ul></div>';
  }
  html += '<pre style="margin-top:.75rem">' + escapeHtml(data.yaml || '') + '</pre>';
  document.getElementById('candPanelScenario').innerHTML = html;
}
function renderScriptPanel(data) {
  const sv = data.script_view || {};
  let html = '<p class="muted"><strong>Conjecture Script</strong> — play-back form (compiled from Scenario when possible).</p>';
  if (sv.ok === false && sv.error) {
    html += '<div class="turn bad"><div class="muted">Compile note (payload fallback used if turns shown):</div>'
      + '<div class="mono">' + escapeHtml(sv.error) + '</div></div>';
  }
  html += `<div class="muted mono">script_id=${escapeHtml(sv.script_id || '')} · turns=${(sv.turns||[]).length}</div>`;
  html += (sv.turns || []).map(t => {
    const inv = (t.invariants || []).map(x =>
      (x.kind || '') + '=' + JSON.stringify(x.expected)).join(', ');
    return `<div class="turn">
      <div class="mono">turn ${t.index}${t.freeze_key ? ' · freeze=' + escapeHtml(t.freeze_key) : ''}</div>
      <div><strong>User:</strong> “${escapeHtml(t.user_text)}”</div>
      <div class="muted mono">pin=${escapeHtml(JSON.stringify(t.pin || {}))}</div>
      <div class="muted mono">invariants: ${escapeHtml(inv || '—')}</div>
    </div>`;
  }).join('') || '<p class="muted">No script turns</p>';
  if (sv.script) {
    html += '<pre style="margin-top:.75rem">' + escapeHtml(JSON.stringify(sv.script, null, 2)) + '</pre>';
  }
  document.getElementById('candPanelScript').innerHTML = html;
}
function renderCandRow(s, active) {
  const id = s.scenario_id;
  const href = '#/candidate/' + encodeURIComponent(id) + '/trajectory';
  const fc = s.failure_class || '';
  const checked = window._candSelected && window._candSelected.has(id) ? ' checked' : '';
  return `<div class="turn cand ${active === id ? 'active' : ''}" data-id="${escapeHtml(id)}">
    <div class="row">
      <input type="checkbox" class="chk cand-pick" data-id="${escapeHtml(id)}"${checked}
        title="Include in Selected only batch" onclick="event.stopPropagation()" />
      <a href="${href}">${escapeHtml(id)}</a>
      <span class="badge ${sealBadge(s.seal_status)}">${escapeHtml(s.seal_status || '?')}</span>
      <span class="muted">${escapeHtml(s.priority || '')}</span>
      <span class="muted mono">${escapeHtml(s.family || s.source || '')}</span>
    </div>
    <div class="muted mono">${escapeHtml(fc ? 'failure_mode=' + fc + ' · ' : '')}${escapeHtml(s.path_id || '')}</div>
    <div class="row" style="margin-top:.35rem">
      <a class="deep-link" href="#/candidate/${encodeURIComponent(id)}/trajectory">Trajectory</a>
      <a class="deep-link" href="#/candidate/${encodeURIComponent(id)}/scenario">Scenario</a>
      <a class="deep-link" href="#/candidate/${encodeURIComponent(id)}/script">Script</a>
    </div>
  </div>`;
}
function ensureCandSelected() {
  if (!window._candSelected) window._candSelected = new Set();
  return window._candSelected;
}
function updateSelCount() {
  const n = ensureCandSelected().size;
  const el = document.getElementById('candSelCount');
  if (el) el.textContent = n ? (n + ' checked') : '0 checked';
}
function wireCandCheckboxes() {
  document.querySelectorAll('.cand-pick').forEach(cb => {
    cb.onchange = () => {
      const set = ensureCandSelected();
      const id = cb.getAttribute('data-id');
      if (cb.checked) set.add(id); else set.delete(id);
      updateSelCount();
      if (window._appView === 'run') updateRunSelectedHint();
    };
  });
  updateSelCount();
}
function renderTurnTable(rows, caption) {
  if (!rows || !rows.length) return '';
  let html = (caption ? '<p class="muted" style="margin:.5rem 0 .2rem"><strong>'
    + escapeHtml(caption) + '</strong></p>' : '');
  html += '<table class="turn-table"><thead><tr><th class="idx">#</th><th class="role">Role</th>'
    + '<th>What happened</th></tr></thead><tbody>';
  rows.forEach(t => {
    html += '<tr><td class="idx">' + escapeHtml(String(t.index ?? '')) + '</td>'
      + '<td class="role">' + escapeHtml(t.role || '') + '</td>'
      + '<td>' + escapeHtml(t.what_happened || '') + '</td></tr>';
  });
  html += '</tbody></table>';
  return html;
}
function renderEvoTable(rows) {
  if (!rows || !rows.length) return '';
  let html = '<p class="muted" style="margin:.5rem 0 .2rem"><strong>Expected vs observed</strong></p>'
    + '<table class="turn-table"><thead><tr><th>Aspect</th><th>Expected</th><th>Observed</th><th></th></tr></thead><tbody>';
  rows.forEach(r => {
    html += '<tr><td class="mono">' + escapeHtml(r.aspect || '') + '</td>'
      + '<td>' + escapeHtml(r.expected || '') + '</td>'
      + '<td>' + escapeHtml(r.observed || '') + '</td>'
      + '<td><span class="badge ' + (r.match ? 'pass' : 'fail') + '">'
      + (r.match ? 'match' : 'diff') + '</span></td></tr>';
  });
  html += '</tbody></table>';
  return html;
}
function renderFindingsBlock(fin) {
  if (!fin || typeof fin !== 'object') {
    return '<p class="bl-empty">No findings object on this item yet.</p>';
  }
  const hasTables = (fin.what_should_have_happened || []).length
    || (fin.what_actually_happened || []).length
    || (fin.expected_vs_observed || []).length
    || (fin.suggested_fixes || []).length;
  const hasNarrative = !!(fin.headline || fin.verdict || fin.what_went_wrong
    || fin.root_cause_hypothesis || fin.code_path_hypothesis || fin.seal_recommendation
    || fin.note || fin.error);
  if (!hasTables && !hasNarrative) {
    return '<p class="bl-empty">Findings empty — deterministic/session author not run, or skeleton only.</p>';
  }
  const v = fin.verdict || '—';
  const vCls = v === 'PASS' ? 'pass' : (v === 'FAIL' || v === 'ERROR' ? 'fail' : 'open');
  let html = '<div class="findings-block">';
  html += '<div class="row" style="justify-content:space-between;margin-bottom:.35rem">'
    + '<h4 style="margin:0">Findings</h4>'
    + '<span class="badge ' + vCls + '">' + escapeHtml(v) + '</span>'
    + '<span class="muted mono">source=' + escapeHtml(fin.source || '') + '</span>'
    + (fin.reviewer ? '<span class="muted mono">reviewer=' + escapeHtml(fin.reviewer) + '</span>' : '')
    + '</div>';
  if (fin.headline) {
    html += '<p style="margin:.25rem 0 .5rem;font-weight:600">' + escapeHtml(fin.headline) + '</p>';
  }
  // Always show table sections with empty markers so the report card is complete
  if ((fin.what_should_have_happened || []).length) {
    html += renderTurnTable(fin.what_should_have_happened, 'What should have happened');
  } else {
    html += '<p class="muted" style="margin:.5rem 0 .2rem"><strong>What should have happened</strong></p>'
      + blEmpty('No rows — session review should fill expected trajectory');
  }
  if ((fin.what_actually_happened || []).length) {
    html += renderTurnTable(fin.what_actually_happened, 'What actually happened');
  } else {
    html += '<p class="muted" style="margin:.5rem 0 .2rem"><strong>What actually happened</strong></p>'
      + blEmpty('No rows in findings — see execution envelope below if present');
  }
  if ((fin.expected_vs_observed || []).length) {
    html += renderEvoTable(fin.expected_vs_observed);
  } else {
    html += '<p class="muted" style="margin:.5rem 0 .2rem"><strong>Expected vs observed</strong></p>'
      + blEmpty('No aspect rows yet');
  }
  if (fin.what_went_wrong) {
    html += '<div class="turn bad" style="margin-top:.5rem"><strong>What went wrong</strong>'
      + '<p style="margin:.35rem 0 0">' + escapeHtml(fin.what_went_wrong) + '</p></div>';
  } else {
    html += '<p class="muted" style="margin:.45rem 0"><strong>What went wrong:</strong> '
      + '<span class="bl-empty">—</span></p>';
  }
  html += blKv([
    ['Root cause hypothesis', fin.root_cause_hypothesis || ''],
    ['Code path hypothesis', fin.code_path_hypothesis || ''],
    ['Failure mode slug', fin.failure_mode_slug || ''],
    ['Seal recommendation', fin.seal_recommendation || ''],
    ['Classification (findings)', fin.classification || ''],
    ['Confidence', fin.confidence != null && fin.confidence !== '' ? String(fin.confidence) : ''],
    ['Note', fin.note || ''],
    ['Error', fin.error || ''],
  ]);
  if ((fin.suggested_fixes || []).length) {
    html += '<p class="muted" style="margin:.65rem 0 .25rem"><strong>Suggested fixes</strong></p><ul>';
    fin.suggested_fixes.forEach(fx => {
      html += '<li><span class="badge open">' + escapeHtml(fx.priority || 'P1') + '</span> '
        + '<strong>' + escapeHtml(fx.title || '') + '</strong>'
        + (fx.layer ? ' <span class="muted mono">[' + escapeHtml(fx.layer) + ']</span>' : '')
        + '<div class="muted">' + escapeHtml(fx.action || '') + '</div>'
        + ((fx.files || []).length
          ? '<div class="mono" style="font-size:.75rem">' + escapeHtml((fx.files || []).join(', ')) + '</div>'
          : '')
        + (fx.ratchet ? '<div class="muted mono">ratchet: ' + escapeHtml(fx.ratchet) + '</div>' : '')
        + '</li>';
    });
    html += '</ul>';
  }
  html += '</div>';
  return html;
}
function renderBatchReport(rep) {
  const box = document.getElementById('candBatchReport');
  if (!box) return;
  if (!rep) { box.style.display = 'none'; return; }
  box.style.display = 'block';
  if (rep.ok === false && !(rep.results || []).length) {
    box.innerHTML = '<div class="turn bad"><strong>Batch failed</strong><div class="mono">'
      + escapeHtml(rep.error || 'unknown') + '</div>'
      + (rep.host && rep.host.hint ? '<p class="muted">' + escapeHtml(rep.host.hint) + '</p>' : '')
      + '</div>';
    return;
  }
  const s = rep.summary || {};
  const badgeCls = (s.failed || 0) + (s.errors || 0) === 0 && (s.total || 0) > 0
    ? 'pass' : ((s.passed || 0) > 0 ? 'partial' : 'fail');
  // Organize by scenario_id (stable sort: errors, fails, then pass)
  const results = (rep.results || []).slice().sort((a, b) => {
    const rank = (r) => (!r.ok ? 0 : (r.passed ? 2 : 1));
    const d = rank(a) - rank(b);
    if (d !== 0) return d;
    return String(a.scenario_id || '').localeCompare(String(b.scenario_id || ''));
  });
  let html = '<div class="row" style="justify-content:space-between">'
    + '<span class="sum">Results by scenario</span>'
    + '<span class="badge ' + badgeCls + '">' + escapeHtml(rep.adapter || '') + '</span>'
    + '</div>';
  html += '<div class="row" style="margin:.5rem 0">'
    + '<span class="badge pass">' + (s.passed || 0) + ' pass</span>'
    + '<span class="badge fail">' + (s.failed || 0) + ' fail</span>'
    + '<span class="badge open">' + (s.errors || 0) + ' error</span>'
    + '<span class="muted mono">total ' + (s.total || 0) + '</span>'
    + (rep.account ? '<span class="muted mono">account=' + escapeHtml(rep.account) + '</span>' : '')
    + '</div>';
  if (rep.note) html += '<p class="muted" style="margin:.25rem 0 .5rem">' + escapeHtml(rep.note) + '</p>';
  html += '<p class="muted" style="font-size:.8rem;margin:0 0 .5rem">Expand a scenario for trajectory tables + LLM findings.</p>';

  results.forEach((r, i) => {
    const cls = !r.ok ? 'bad' : (r.passed ? 'ok' : 'bad');
    const mark = !r.ok ? 'ERROR' : (r.passed ? 'PASS' : 'FAIL');
    const badgeClass = (r.passed && r.ok) ? 'pass' : 'fail';
    const fin = r.findings || {};
    const openFirst = i === 0 && results.length <= 5;
    html += '<details class="scenario-result ' + cls + '"' + (openFirst ? ' open' : '') + '>';
    html += '<summary>'
      + '<span class="badge ' + badgeClass + '">' + mark + '</span>'
      + '<a class="mono" href="#/candidate/' + encodeURIComponent(r.scenario_id) + '/evidence" '
      + 'onclick="event.stopPropagation()">' + escapeHtml(r.scenario_id) + '</a>';
    if (r.failure_mode) {
      html += '<span class="muted mono">mode=' + escapeHtml(r.failure_mode) + '</span>';
    }
    if (fin.headline) {
      html += '<span class="muted" style="flex:1;min-width:8rem">'
        + escapeHtml(String(fin.headline).slice(0, 100))
        + (String(fin.headline).length > 100 ? '…' : '') + '</span>';
    } else if (r.headline) {
      html += '<span class="muted">' + escapeHtml(String(r.headline).slice(0, 100)) + '</span>';
    }
    html += '</summary><div class="scenario-result-body">';

    // Scenario identity
    html += '<p class="muted" style="margin:0 0 .5rem"><strong>Scenario</strong> · '
      + '<span class="mono">' + escapeHtml(r.scenario_id) + '</span>';
    if (r.incident_id) html += ' · incident=<span class="mono">' + escapeHtml(r.incident_id) + '</span>';
    html += '</p>';
    if (r.scenario_purpose) {
      html += '<p class="muted" style="margin:0 0 .35rem"><strong>Purpose:</strong> '
        + escapeHtml(r.scenario_purpose) + '</p>';
    }
    if (r.user_trajectory) {
      html += '<p class="muted" style="margin:0 0 .35rem"><strong>User trajectory:</strong> '
        + escapeHtml(r.user_trajectory) + '</p>';
    }
    if (r.thread_id) {
      html += '<p class="muted mono" style="margin:0 0 .25rem">thread=' + escapeHtml(r.thread_id) + '</p>';
    }
    if (r.evidence_path) {
      html += '<p class="muted mono" style="margin:0 0 .35rem;font-size:.75rem">'
        + escapeHtml(r.evidence_path) + '</p>';
    }
    if (r.error) {
      html += '<div class="turn bad"><strong>Run error</strong><div class="mono">'
        + escapeHtml(r.error) + '</div></div>';
    }
    if ((r.failures || []).length) {
      html += '<div class="turn bad"><strong>Invariant failures</strong><ul>'
        + r.failures.map(f => '<li class="mono">' + escapeHtml(f) + '</li>').join('')
        + '</ul></div>';
    }
    // Authored / observed turn table from evidence when findings thin
    const wah = r.what_actually_happened || {};
    if ((wah.turns || []).length && !(fin.what_actually_happened || []).length) {
      html += renderTurnTable(wah.turns, 'What actually happened (evidence)');
      if (wah.ledger) html += '<p class="muted"><strong>Ledger:</strong> ' + escapeHtml(wah.ledger) + '</p>';
      if (wah.code_path) html += '<p class="muted mono"><strong>Code path:</strong> ' + escapeHtml(wah.code_path) + '</p>';
      if (wah.root_cause) html += '<p class="muted"><strong>Root cause:</strong> ' + escapeHtml(wah.root_cause) + '</p>';
    }
    // Full findings (LLM / deterministic) — agreed format
    html += renderFindingsBlock(fin);
    html += '<div class="row" style="margin-top:.65rem">'
      + '<a class="deep-link" href="#/candidate/' + encodeURIComponent(r.scenario_id) + '/trajectory">Trajectory</a>'
      + '<a class="deep-link" href="#/candidate/' + encodeURIComponent(r.scenario_id) + '/evidence">Evidence</a>'
      + '<a class="deep-link" href="#/candidate/' + encodeURIComponent(r.scenario_id) + '/scenario">Scenario YAML</a>'
      + '</div>';
    html += '</div></details>';
  });
  box.innerHTML = html;
}
async function loadHostRunnerStatus() {
  const el = document.getElementById('hostRunnerMeta');
  try {
    const r = await fetch('/api/host-runner');
    const data = await r.json();
    window._hostRunner = data;
    if (!el) return;
    if (data.available) {
      el.textContent = 'host ready · ' + (data.account || '') + ' · ' + (data.base_url || '');
      el.style.color = data.password_set ? '#047857' : '#c2410c';
      if (!data.password_set) el.textContent += ' · set CONJECTURE_HOST_PASSWORD';
    } else {
      el.textContent = 'host not wired · geometry only';
      el.title = data.hint || data.error || '';
    }
  } catch (e) {
    if (el) el.textContent = 'host status failed';
  }
}
function renderCleanupReport(rep) {
  const box = document.getElementById('candCleanupReport');
  if (!box) return;
  if (!rep) { box.style.display = 'none'; return; }
  box.style.display = 'block';
  if (rep.ok === false) {
    box.innerHTML = '<div class="turn bad"><strong>Cleanup failed</strong><div class="mono">'
      + escapeHtml(rep.error || 'unknown') + '</div></div>';
    return;
  }
  let html = '<div class="row" style="justify-content:space-between">'
    + '<span class="sum">' + (rep.dry_run ? 'Cleanup preview' : 'Cleanup done') + '</span>'
    + '<span class="muted mono">account=' + escapeHtml(rep.account || '') + '</span></div>';
  html += '<div class="row" style="margin:.5rem 0">'
    + '<span class="badge open">' + (rep.matched_count || 0) + ' matched</span>'
    + '<span class="badge fail">' + (rep.empty_matched || 0) + ' empty</span>'
    + (rep.dry_run
      ? '<span class="muted">dry-run — nothing archived</span>'
      : '<span class="badge pass">' + (rep.archived_count || 0) + ' archived</span>')
    + ((rep.error_count || 0) ? '<span class="badge fail">' + rep.error_count + ' errors</span>' : '')
    + '</div>';
  if (rep.note) html += '<p class="muted" style="margin:.25rem 0">' + escapeHtml(rep.note) + '</p>';
  const rows = rep.matched || [];
  if (rows.length) {
    html += '<table style="width:100%;font-size:.8rem;border-collapse:collapse;margin-top:.5rem">'
      + '<thead><tr><th style="text-align:left;padding:.25rem">Title</th>'
      + '<th style="text-align:left;padding:.25rem">Msgs</th>'
      + '<th style="text-align:left;padding:.25rem">Id</th></tr></thead><tbody>';
    rows.slice(0, 40).forEach(r => {
      html += '<tr style="border-top:1px solid #e4e4e7">'
        + '<td class="mono" style="padding:.3rem">' + escapeHtml(r.title || '') + '</td>'
        + '<td style="padding:.3rem">' + escapeHtml(String(r.message_count ?? '—')) + '</td>'
        + '<td class="mono" style="padding:.3rem">' + escapeHtml(r.conversation_id || '') + '</td></tr>';
    });
    if (rows.length > 40) {
      html += '<tr><td colspan="3" class="muted" style="padding:.3rem">… +'
        + (rows.length - 40) + ' more</td></tr>';
    }
    html += '</tbody></table>';
  } else {
    html += '<p class="muted">No Conjecture-titled conversations matched.</p>';
  }
  box.innerHTML = html;
}
async function runConversationCleanup(dryRun) {
  showAppView('admin');
  const st = document.getElementById('status');
  const emptyOnly = !!(document.getElementById('cleanupEmptyOnly')
    && document.getElementById('cleanupEmptyOnly').checked);
  if (!dryRun) {
    const nHint = emptyOnly ? 'empty Conjecture shells' : 'all Conjecture-titled runs (cbr- / conjecture*)';
    if (!window.confirm('Archive ' + nHint + ' for the host account? Soft-delete only (product API).')) {
      return;
    }
  }
  st.textContent = dryRun ? 'preview cleanup…' : 'cleaning up…';
  try {
    const r = await fetch('/api/cleanup-conversations', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        dry_run: !!dryRun,
        empty_only: emptyOnly,
        max_delete: 200,
      }),
    });
    const rep = await r.json();
    renderCleanupReport(rep);
    st.textContent = rep.ok === false
      ? (rep.error || 'cleanup failed')
      : (dryRun
        ? ('preview: ' + (rep.matched_count || 0) + ' match · ' + (rep.empty_matched || 0) + ' empty')
        : ('archived ' + (rep.archived_count || 0) + ' / ' + (rep.matched_count || 0)));
  } catch (e) {
    st.textContent = String(e);
    renderCleanupReport({ ok: false, error: String(e) });
  }
}
async function runBatch() {
  const st = document.getElementById('status');
  const btn = document.getElementById('btnCandBatchRun');
  const mode = (document.querySelector('input[name="candSelMode"]:checked') || {}).value || 'ids';
  const adapter = document.getElementById('candAdapter').value || 'geometry';
  const steal = !!(document.getElementById('candBatchSteal') && document.getElementById('candBatchSteal').checked);
  let ids = [];
  if (mode === 'ids') {
    ids = Array.from(ensureCandSelected());
    if (!ids.length) {
      st.textContent = 'No checkboxes selected. Open Candidates, tick rows, then Selected only → Run batch.';
      showAppView('run');
      updateRunSelectedHint();
      return;
    }
  }
  if (mode === 'all' && adapter === 'host') {
    const vis = (window._candVisibleIds || []).length;
    if (vis > 15 && !window.confirm(
      'Host HTTP on ~' + vis + ' filtered scenarios will burn LLM quota and may hit the hourly limit (429). Continue?'
    )) {
      return;
    }
  }
  const body = {
    selection: mode,
    ids: ids,
    adapter: adapter,
    steal: steal,
    filters: {
      seal: document.getElementById('candSeal').value || '',
      priority: document.getElementById('candPri').value || '',
      source: document.getElementById('candSrc').value || '',
      q: document.getElementById('candQ').value.trim() || '',
      limit: 50,
    },
    max_scenarios: 50,
  };
  st.textContent = 'running batch (' + adapter + ')…';
  if (btn) btn.disabled = true;
  try {
    const r = await fetch('/api/candidates/run-batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const rep = await r.json();
    window._batchReport = rep;
    // Remember failures/errors for "Re-run last failures"
    window._lastFailedIds = (rep.results || [])
      .filter(r => !r.passed || !r.ok || r.error)
      .map(r => r.scenario_id)
      .filter(Boolean);
    const failBtn = document.getElementById('btnRunFailedOnly');
    if (failBtn) {
      failBtn.style.display = window._lastFailedIds.length ? 'inline-block' : 'none';
      failBtn.textContent = 'Re-run last failures (' + window._lastFailedIds.length + ')';
    }
    showAppView('run');
    renderBatchReport(rep);
    updateRunSelectedHint();
    const s = rep.summary || {};
    st.textContent = rep.ok === false && !(rep.results || []).length
      ? (rep.error || 'batch failed')
      : ('batch: ' + (s.passed || 0) + ' pass / ' + (s.failed || 0) + ' fail / '
         + (s.errors || 0) + ' err · n=' + (s.total || 0));
  } catch (e) {
    st.textContent = String(e);
    showAppView('run');
    renderBatchReport({ ok: false, error: String(e), results: [] });
  } finally {
    if (btn) btn.disabled = false;
  }
}
async function loadCandidates() {
  const seal = document.getElementById('candSeal').value;
  const pri = document.getElementById('candPri').value;
  const src = document.getElementById('candSrc').value;
  const q = document.getElementById('candQ').value.trim();
  const params = new URLSearchParams();
  if (seal) params.set('seal', seal);
  if (pri) params.set('priority', pri);
  if (src) params.set('source', src);
  if (q) params.set('q', q);
  params.set('limit', '200');
  const r = await fetch('/api/candidates?' + params.toString());
  const data = await r.json();
  const meta = document.getElementById('candMeta');
  const list = document.getElementById('candList');
  const tax = document.getElementById('candTaxonomy');
  const invEl = document.getElementById('candInventRun');
  if (!data.dir) {
    meta.textContent = 'none';
    list.innerHTML = '<p class="muted">' + (data.hint || 'No candidates dir') + '</p>';
    tax.textContent = '';
    invEl.style.display = 'none';
    return;
  }
  const bf = data.by_family || {};
  meta.textContent = (data.count || 0) + '/' + (data.total_in_manifest || 0)
    + ' scenarios · invent=' + (bf.invention || 0)
    + ' expand=' + (bf.expansion || 0)
    + (bf.incident ? ' incident=' + bf.incident : '');
  tax.textContent = data.taxonomy_note || '';
  // Last invent / author run
  const ir = data.invent_run;
  if (ir && !ir.error) {
    invEl.style.display = 'block';
    const n = ir.invention_count != null ? ir.invention_count
      : (ir.scenarios || ir.invention_scenarios || []).length;
    const when = ir.generated_at || '';
    const rows = ir.scenarios || ir.invention_scenarios || [];
    let html = '<strong>Last author run</strong> '
      + '<span class="mono">' + escapeHtml(when) + '</span>'
      + ' · invention scenarios generated: <strong>' + n + '</strong>';
    if (rows.length) {
      html += '<ul style="margin:.35rem 0 0; padding-left:1.2rem">';
      rows.slice(0, 24).forEach(row => {
        const sid = row.scenario_id || '';
        html += '<li class="mono"><a href="#/candidate/'
          + encodeURIComponent(sid) + '/trajectory">' + escapeHtml(sid) + '</a>'
          + (row.failure_class ? ' · mode=' + escapeHtml(row.failure_class) : '')
          + '</li>';
      });
      if (rows.length > 24) html += '<li class="muted">… +' + (rows.length - 24) + ' more</li>';
      html += '</ul>';
    }
    invEl.innerHTML = html;
  } else {
    invEl.style.display = 'none';
  }
  if (!(data.scenarios || []).length) {
    list.innerHTML = '<p class="muted">No scenarios match filters.</p>';
    return;
  }
  const active = parseHash().id;
  const groups = data.groups || {};
  const order = ['invention', 'expansion', 'incident', 'other'];
  const labels = {
    invention: 'Invention scenarios (geometry — not cross-product expand)',
    expansion: 'Expansion scenarios (sole×foreign · matrix · residual)',
    incident: 'Incident-seeded scenarios',
    other: 'Other scenarios',
  };
  let html = '';
  let usedGrouped = false;
  order.forEach(fam => {
    const rows = groups[fam] || [];
    if (!rows.length) return;
    usedGrouped = true;
    html += '<div style="margin:1rem 0 .35rem"><strong>' + escapeHtml(labels[fam] || fam)
      + '</strong> <span class="muted">(' + rows.length + ')</span></div>';
    html += rows.map(s => renderCandRow(s, active)).join('');
  });
  if (!usedGrouped) {
    html = (data.scenarios || []).map(s => renderCandRow(s, active)).join('');
  }
  list.innerHTML = html;
  wireCandCheckboxes();
  window._candVisibleIds = (data.scenarios || []).map(s => s.scenario_id);
}
async function openCandidate(id, tab) {
  tab = tab || 'trajectory';
  showAppView('candidates');
  const r = await fetch('/api/candidates/' + encodeURIComponent(id));
  const data = await r.json();
  if (!data.ok) {
    document.getElementById('status').textContent = data.error || 'load failed';
    return;
  }
  document.getElementById('candList').style.display = 'none';
  document.getElementById('candDetail').style.display = 'block';
  document.getElementById('candDetailTitle').textContent = data.scenario_id;
  const seal = (data.meta && data.meta.seal_status) || '';
  const b = document.getElementById('candDetailSeal');
  b.textContent = seal || 'candidate';
  b.className = 'badge ' + sealBadge(seal);
  const meta = data.meta || {};
  const fc = meta.failure_class || '';
  document.getElementById('candDetailPath').textContent =
    (fc ? 'failure_mode=' + fc + ' · ' : '')
    + (meta.family || meta.source || '') + ' · ' + (data.path || '');
  const links = data.links || {};
  document.getElementById('candDeepLinks').innerHTML = `
    <a class="deep-link" href="${escapeHtml(links.trajectory || '#')}"># trajectory</a>
    <a class="deep-link" href="${escapeHtml(links.scenario || '#')}"># scenario</a>
    <a class="deep-link" href="${escapeHtml(links.script || '#')}"># script</a>
    <a class="deep-link" href="${escapeHtml(links.api || '#')}" target="_blank" rel="noopener">API JSON</a>
  `;
  renderTrajectory(data.trajectory || {});
  renderScenarioPanel(data);
  renderScriptPanel(data);
  // load latest evidence if any
  fetch('/api/candidates/' + encodeURIComponent(id) + '/evidence')
    .then(r => r.json())
    .then(evlist => {
      if (evlist && evlist.runs && evlist.runs[0]) {
        renderEvidence(evlist.runs[0]);
      } else {
        renderEvidence(null);
      }
    }).catch(() => renderEvidence(null));
  showTab(tab);
  window._candData = data;
}
document.getElementById('btnCandRun').onclick = () => runCandidate(false);
document.getElementById('btnCandSteal').onclick = () => runCandidate(true);
document.getElementById('btnCandFindings').onclick = async () => {
  const id = (window._candData && window._candData.scenario_id) || parseHash().id;
  if (!id) return;
  const st = document.getElementById('status');
  st.textContent = 'authoring findings…';
  try {
    const r = await fetch('/api/candidates/' + encodeURIComponent(id) + '/findings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ use_llm: true }),
    });
    const data = await r.json();
    if (data.evidence) {
      window._candEvidence = data.evidence;
      renderEvidence(data.evidence);
    } else {
      renderEvidence({ ok: false, error: data.error || 'findings failed', findings: data.findings });
    }
    showTab('evidence');
    st.textContent = (data.findings && data.findings.verdict)
      ? ('findings ' + data.findings.verdict + ' · ' + (data.findings.source || ''))
      : (data.error || 'findings done');
  } catch (e) {
    st.textContent = String(e);
  }
};
document.getElementById('btnCandRunHost').onclick = async () => {
  const id = (window._candData && window._candData.scenario_id) || parseHash().id;
  if (!id) return;
  const st = document.getElementById('status');
  st.textContent = 'running host HTTP…';
  try {
    const r = await fetch('/api/candidates/run-batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ selection: 'ids', ids: [id], adapter: 'host', max_scenarios: 1 }),
    });
    const rep = await r.json();
    showAppView('run');
    renderBatchReport(rep);
    const row = (rep.results || [])[0];
    if (row && row.ok !== false && !row.error) {
      const er = await fetch('/api/candidates/' + encodeURIComponent(id) + '/evidence');
      const evlist = await er.json();
      if (evlist && evlist.runs && evlist.runs[0]) {
        window._candEvidence = evlist.runs[0];
        renderEvidence(evlist.runs[0]);
      }
      showTab('evidence');
      showAppView('candidates');
      st.textContent = (row.passed ? 'PASS' : 'FAIL')
        + ' host · thread=' + (row.thread_id || '—');
    } else {
      // Surface error contract on Evidence tab so single host runs are debuggable
      const errEv = {
        ok: false,
        error: (row && (row.error_code || row.error)) || rep.error || 'host_run_failed',
        error_code: (row && row.error_code) || rep.error || 'host_run_failed',
        message: (row && row.error) || rep.error || rep.message || 'host run failed',
        stage: (row && row.stage) || 'host',
        scenario_id: id,
        adapter: (row && row.adapter) || 'host',
        traceback: row && row.traceback,
        findings: (row && row.findings) || {
          verdict: 'ERROR',
          headline: 'Host run failed',
          what_went_wrong: (row && row.error) || rep.error || '',
          source: 'runtime',
        },
        run: { passed: false, failures: [(row && row.error) || rep.error || 'host failed'] },
      };
      window._candEvidence = errEv;
      showAppView('candidates');
      renderEvidence(errEv);
      showTab('evidence');
      st.textContent = (errEv.error_code || 'ERROR')
        + (errEv.stage ? ' @' + errEv.stage : '')
        + ': ' + String(errEv.message || '').slice(0, 120);
    }
  } catch (e) {
    st.textContent = 'network/parse: ' + String(e);
  }
};
document.getElementById('btnCandBatchRun').onclick = () => runBatch();
document.getElementById('btnConversationCleanupPreview').onclick = () => runConversationCleanup(true);
document.getElementById('btnConversationCleanupRun').onclick = () => runConversationCleanup(false);
document.getElementById('btnCandSelectVisible').onclick = () => {
  const set = ensureCandSelected();
  (window._candVisibleIds || []).forEach(id => set.add(id));
  document.querySelectorAll('.cand-pick').forEach(cb => { cb.checked = true; });
  // Prefer Selected only after mass-select
  const idsRadio = document.getElementById('candSelModeIds');
  if (idsRadio) idsRadio.checked = true;
  updateRunSelectedHint();
};
document.getElementById('btnCandClearSel').onclick = () => {
  ensureCandSelected().clear();
  document.querySelectorAll('.cand-pick').forEach(cb => { cb.checked = false; });
  updateRunSelectedHint();
};
document.getElementById('btnRunFailedOnly').onclick = () => {
  const fails = window._lastFailedIds || [];
  if (!fails.length) {
    document.getElementById('status').textContent = 'no last failures to re-run';
    return;
  }
  const set = ensureCandSelected();
  set.clear();
  fails.forEach(id => set.add(id));
  const idsRadio = document.getElementById('candSelModeIds');
  if (idsRadio) idsRadio.checked = true;
  updateRunSelectedHint();
  document.getElementById('status').textContent =
    'selected ' + fails.length + ' last failure(s) — click Run batch';
};
['candSelModeIds', 'candSelModeAll'].forEach(id => {
  const el = document.getElementById(id);
  if (el) el.onchange = () => updateRunSelectedHint();
});
document.getElementById('candAdapter').onchange = () => {
  const isGeo = document.getElementById('candAdapter').value === 'geometry';
  const lab = document.getElementById('candStealLabel');
  if (lab) lab.style.display = isGeo ? 'inline-flex' : 'none';
};
function routeFromHash() {
  const parsed = parseHash();
  const { view, id, tab, lawId, registry, mode, params, programId } = parsed;
  if (parsed.modeKey) window._asModeKey = parsed.modeKey;
  if (id) {
    openCandidate(id, tab);
    return;
  }
  if (programId) window._programId = programId;
  showAppView(view || 'posture');
  if ((view || 'posture') === 'candidates') {
    document.getElementById('candDetail').style.display = 'none';
    document.getElementById('candList').style.display = 'block';
    // Deep-link: #/candidates?mode=<registry_id>
    if (mode || (params && params.mode)) {
      const m = mode || params.mode;
      const q = document.getElementById('candQ');
      if (q && m) q.value = m;
    }
    loadCandidates();
  }
  if (view === 'run') updateRunSelectedHint();
  if (view === 'backlog') loadBacklog();
  if (view === 'content') loadContentReports();
  if (view === 'journeys') { if (params && params.id) window._jrId = params.id; loadJourneys(); }
  if (view === 'admin') loadAdminStatus();
  if (view === 'laws') {
    loadLaws(lawId || null);
    if (lawId) showLawDetail(lawId);
  }
  if (view === 'seek') {
    loadSeek(registry || (params && params.registry) || null);
  }
  if (view && String(view).startsWith('program-') && (programId || PROGRAM_NAV[view])) {
    loadProgram(programId || PROGRAM_NAV[view]);
  }
}
document.getElementById('btnCandReload').onclick = () => loadCandidates();
document.getElementById('btnAdminRefresh').onclick = () => loadAdminStatus();
const btnLog = document.getElementById('btnRunnerLogRefresh');
if (btnLog) btnLog.onclick = () => loadRunnerLog();
document.getElementById('btnBacklogRefresh').onclick = () => loadBacklog();
document.getElementById('btnContentRefresh').onclick = () => loadContentReports();
document.getElementById('btnGoRunFromList').onclick = () => {
  location.hash = '#/run';
};
document.getElementById('btnGoCandidatesFromRun').onclick = () => {
  location.hash = '#/candidates';
};
document.getElementById('btnOpenInRunTab').onclick = () => {
  const id = (window._candData && window._candData.scenario_id) || parseHash().id;
  if (id) {
    ensureCandSelected().add(id);
    updateSelCount();
  }
  location.hash = '#/run';
  updateRunSelectedHint();
};
const btnOpenVerdict = document.getElementById('btnOpenVerdict');
if (btnOpenVerdict) {
  btnOpenVerdict.onclick = () => { location.hash = '#/verdict'; };
}
document.getElementById('candBack').onclick = (e) => {
  e.preventDefault();
  setHash(null);
};
document.querySelectorAll('.cand-tab').forEach(btn => {
  btn.onclick = () => {
    const tab = btn.getAttribute('data-tab');
    const { id } = parseHash();
    if (id) setHash(id, tab);
    else showTab(tab);
  };
});
['candSeal','candPri','candSrc'].forEach(id => {
  document.getElementById(id).onchange = () => loadCandidates();
});
document.getElementById('candQ').oninput = () => {
  clearTimeout(window._candT);
  window._candT = setTimeout(loadCandidates, 200);
};
// Quality Console: Laws / Seek controls
document.querySelectorAll('[data-goto]').forEach(btn => {
  btn.onclick = () => { location.hash = '#/' + btn.getAttribute('data-goto'); };
});
const btnAuditRefresh = document.getElementById('btnAuditRefresh');
if (btnAuditRefresh) btnAuditRefresh.onclick = () => loadArchitectureAudit();
const btnAuditRun = document.getElementById('btnAuditRun');
if (btnAuditRun) btnAuditRun.onclick = () => runArchitectureAudit();
const btnAuditDepth = document.getElementById('btnAuditDepth');
if (btnAuditDepth) btnAuditDepth.onclick = () => loadAuditDepthPrompt();
const btnAuditPromptShow = document.getElementById('btnAuditPromptShow');
if (btnAuditPromptShow) btnAuditPromptShow.onclick = () => loadAuditPrompt();
const auditPromptMode = document.getElementById('auditPromptMode');
if (auditPromptMode) auditPromptMode.onchange = () => loadAuditPrompt();
const btnLawsReload = document.getElementById('btnLawsReload');
if (btnLawsReload) btnLawsReload.onclick = async () => {
  await loadQualitySnapshot({ rebuild: true });
  loadLaws(window._lawFocusId);
};
const btnLawsShowAll = document.getElementById('btnLawsShowAll');
if (btnLawsShowAll) {
  btnLawsShowAll.onclick = () => {
    ['lawsQ','lawsLife','lawsCategory','lawsPlane','lawsHealth'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.value = '';
    });
    ['lawsSoakOnly','lawsSurfaceRed'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.checked = false;
    });
    renderLawsTable(window._lawFocusId);
  };
}
['lawsQ','lawsLife','lawsCategory','lawsPlane','lawsHealth','lawsSoakOnly','lawsSurfaceRed'].forEach(id => {
  const el = document.getElementById(id);
  if (!el) return;
  el.onchange = () => renderLawsTable(window._lawFocusId);
  el.oninput = () => {
    clearTimeout(window._lawsT);
    window._lawsT = setTimeout(() => renderLawsTable(window._lawFocusId), 150);
  };
});
const btnSeekReload = document.getElementById('btnSeekReload');
if (btnSeekReload) btnSeekReload.onclick = () => loadSeek(window._seekFilterReg);
const btnSeekRunQuick = document.getElementById('btnSeekRunQuick');
if (btnSeekRunQuick) btnSeekRunQuick.onclick = () => runSeekBattery({ quick: true, live: false });
const btnSeekRunFull = document.getElementById('btnSeekRunFull');
if (btnSeekRunFull) btnSeekRunFull.onclick = () => runSeekBattery({ quick: false, live: false });
const btnSeekRunLive = document.getElementById('btnSeekRunLive');
if (btnSeekRunLive) btnSeekRunLive.onclick = () => runSeekBattery({ quick: true, live: true });
const btnSeekStop = document.getElementById('btnSeekStop');
if (btnSeekStop) btnSeekStop.onclick = () => stopSeekBattery();
['seekLayer','seekStatus'].forEach(id => {
  const el = document.getElementById(id);
  if (el) el.onchange = () => renderSeekChecks();
});
const seekQ = document.getElementById('seekQ');
if (seekQ) seekQ.oninput = () => {
  clearTimeout(window._seekQT);
  window._seekQT = setTimeout(renderSeekChecks, 150);
};
window.addEventListener('hashchange', routeFromHash);
loadHostRunnerStatus();
// Warm chrome from snapshot (non-blocking)
loadQualitySnapshot({}).catch(() => {});
routeFromHash();
</script>
</body>
</html>
"""
    # Portable brand: default "session coding agent"; hosts set
    # CONJECTURE_SESSION_AGENT_LABEL in env (never bake vendor names into package).
    try:
        from conjecture_behaviour_runner.review_backlog import session_agent_label

        label = session_agent_label()
    except Exception:  # noqa: BLE001
        label = (
            (os.environ.get("CONJECTURE_SESSION_AGENT_LABEL") or "").strip()
            or "session coding agent"
        )
    # Escape for HTML text nodes / attributes
    safe = (
        label.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
    # JS string for window._sessionAgentLabel
    js_safe = (
        label.replace("\\", "\\\\")
        .replace("'", "\\'")
        .replace("\n", " ")
    )
    from conjecture_behaviour_runner import assurance_console as _ac

    html = html.replace("__ASSURANCE_NAV__", _ac.NAV_HTML)
    html = html.replace("<head>", "<head>\n" + _ac.HEAD_SCRIPT, 1)
    html = html.replace("<main>", "<main>\n" + _ac.SECTION_BAR_HTML, 1)
    html = html.replace("</main>", _ac.SECTIONS_HTML + "\n</main>", 1)
    html = html.replace("</body>", _ac.SCRIPT + "\n</body>", 1)
    html = html.replace("__SESSION_AGENT_LABEL__", safe)
    from conjecture_behaviour_runner.host_adapter import host_command, host_config
    html = html.replace("__HOST_QUALITY__", host_config()["extensions"].get("quality") or "&lt;quality extension&gt;")
    html = html.replace("__HOST_CMD_SECURITY_SCAN__", host_command("security_scan") or "host.extensions.security_scan not declared")
    # Inject early so backlog render can use it
    inject = (
        f"<script>window._sessionAgentLabel = '{js_safe}';</script>\n"
    )
    if "<head>" in html:
        html = html.replace("<head>", "<head>\n" + inject, 1)
    else:
        html = inject + html
    return html.encode("utf-8")


def _static_dir() -> Path:
    return Path(__file__).resolve().parent / "static"


def _serve_static_file(
    handler: BaseHTTPRequestHandler, *, rel: str, content_type: str
) -> bool:
    """Serve a file from package static/. Returns True if handled."""
    base = _static_dir()
    # Allow only basename paths under static/
    name = Path(rel).name
    path = base / name
    if not path.is_file():
        # Prefer monorepo frontend favicon when package static missing
        mono = Path.cwd() / "frontend" / "public" / name
        if mono.is_file():
            path = mono
        else:
            return False
    try:
        body = path.read_bytes()
    except OSError:
        return False
    handler.send_response(200)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "public, max-age=3600")
    handler.end_headers()
    handler.wfile.write(body)
    return True


def _surface_map_path() -> Path | None:
    """The host's surface×agent×FM heat map (``host.reports.surface_map``), if present."""
    from conjecture_behaviour_runner.host_adapter import host_report
    p = host_report("surface_map")
    try:
        return p if p is not None and p.is_file() else None
    except OSError:
        return None


def _serve_surface_map(handler: BaseHTTPRequestHandler) -> bool:
    path = _surface_map_path()
    if path is None:
        return False
    try:
        body = path.read_bytes()
    except OSError:
        return False
    handler.send_response(200)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
    handler.end_headers()
    handler.wfile.write(body)
    return True


# Reachable before sign-in: the sign-in page and the images it shows.
_OPEN_PATHS = frozenset({"/login", "/favicon.ico", "/favicon.svg", "/static/favicon.svg",
                         "/static/conjecture-mark.png", "/apple-touch-icon.png"})


def _make_handler(sign_in: bool = True) -> type[BaseHTTPRequestHandler]:
    """The console's request handler. ``sign_in=False`` is for tests of other behaviour; the
    console itself (``serve_ui``) always requires it."""

    class Handler(BaseHTTPRequestHandler):
        user: Optional[str] = None

        def _person(self) -> str:
            """Who a decision made on this request is attributed to."""
            return f"person:{self.user}" if self.user else "person"

        def _html(self, code: int, body: bytes, headers: Optional[dict] = None) -> None:
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _redirect(self, to: str, cookie: Optional[str] = None) -> None:
            self.send_response(303)
            self.send_header("Location", to)
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _signed_in(self, path: str) -> bool:
            """True when the request may go on. Otherwise answers it: a page goes to sign in, an
            API call is told 401."""
            from conjecture_behaviour_runner import console_auth as ca

            if not sign_in or path in _OPEN_PATHS:
                return True
            try:
                self.user = ca.session_user(ca.cookie_token(self.headers.get("Cookie")))
            except Exception as exc:  # noqa: BLE001 — the database is unreachable: say so, never let anyone in
                _json_response(self, 503, {"error": f"sign-in is unavailable: the installation database cannot be read ({type(exc).__name__})"})
                return False
            if self.user:
                return True
            if path.startswith("/api/"):
                _json_response(self, 401, {"error": "sign in first", "sign_in": "/login"})
            else:
                self._redirect("/login")
            return False

        def _auth_routes(self, method: str, path: str) -> bool:
            """/login, /logout and /api/auth/me. True when the request was one of them."""
            from urllib.parse import parse_qs as _pq

            from conjecture_behaviour_runner import console_auth as ca

            if path == "/login" and method == "GET":
                self._html(200, ca.sign_in_page())
                return True
            if path == "/login" and method == "POST":
                n = max(0, min(int(self.headers.get("Content-Length") or 0), 10_000))
                form = _pq(self.rfile.read(n).decode("utf-8", "replace"))
                try:
                    token = ca.sign_in((form.get("username") or [""])[0], (form.get("password") or [""])[0])
                except Exception as exc:  # noqa: BLE001
                    self._html(503, ca.sign_in_page(f"Sign-in is unavailable: the installation database cannot be read ({type(exc).__name__})."))
                    return True
                if token:
                    self._redirect("/", ca.set_cookie_header(token))
                else:
                    self._html(401, ca.sign_in_page("That user name and password do not match."))
                return True
            if path == "/logout" and method == "POST":
                ca.sign_out(ca.cookie_token(self.headers.get("Cookie")))
                self._redirect("/login", ca.clear_cookie_header())
                return True
            if path == "/api/auth/me" and method == "GET":
                _json_response(self, 200, {"username": self.user, "sign_in_required": sign_in})
                return True
            return False

        def log_message(self, fmt: str, *args: Any) -> None:  # quieter default
            if "/api/" in (args[0] if args else ""):
                super().log_message(fmt, *args)

        def _refuse_non_local(self, writes: bool) -> bool:
            """Local-only: refuse a non-loopback Host, and a write from a non-loopback Origin."""
            from conjecture_behaviour_runner.local_only import host_allowed, origin_allowed

            if not host_allowed(self.headers.get("Host")):
                _json_response(self, 403, {"error": "the console is local-only: open it at http://127.0.0.1"})
                return True
            if writes and not origin_allowed(self.headers.get("Origin")):
                _json_response(self, 403, {"error": "the console is local-only: writes from another origin are refused"})
                return True
            return False

        def do_GET(self) -> None:  # noqa: N802
            if self._refuse_non_local(False):
                return
            parsed = urlparse(self.path)
            path = parsed.path
            if not self._signed_in(path) or self._auth_routes("GET", path):
                return
            qs = parse_qs(parsed.query or "")
            # Browser tab icon
            if path in ("/favicon.ico", "/favicon.svg", "/static/favicon.svg"):
                if _serve_static_file(
                    self, rel="favicon.svg", content_type="image/svg+xml"
                ):
                    return
            if path == "/static/reference-model.svg":
                if _serve_static_file(self, rel="reference-model.svg", content_type="image/svg+xml"):
                    return
            if path in ("/static/conjecture-mark.png", "/apple-touch-icon.png"):
                if _serve_static_file(
                    self, rel="conjecture-mark.png", content_type="image/png"
                ):
                    return
            if path in ("/", "/index.html"):
                body = _html_page()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.end_headers()
                self.wfile.write(body)
                return
            # Host surface area heat map (same port as console — no :8766 required)
            if path in (
                "/surface-map",
                "/surface-map.html",
                "/surface_area_map.html",
                "/docs/surface-map",
            ):
                if _serve_surface_map(self):
                    return
                _json_response(
                    self,
                    404,
                    {
                        "error": "surface_map_missing",
                        "hint": (
                            "Declare host.reports.surface_map in conjecture.yaml "
                            "and generate it with the host's tooling."
                        ),
                    },
                )
                return
            if path == "/api/logs":
                from conjecture_behaviour_runner.runner_log import recent_logs

                def _one_log(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    lim = int(_one_log("limit") or "80")
                except ValueError:
                    lim = 80
                entries = recent_logs(limit=lim, level=_one_log("level"))
                _json_response(
                    self,
                    200,
                    {
                        "ok": True,
                        "count": len(entries),
                        "level": _one_log("level"),
                        "entries": entries,
                    },
                )
                return
            if path == "/api/host-runner":
                from conjecture_behaviour_runner.candidate_run import host_runner_status

                _json_response(self, 200, host_runner_status())
                return
            # Quality Console: law_seek + snapshot + laws board
            if path == "/api/law-seek":
                from conjecture_behaviour_runner.quality_console_api import get_law_seek

                def _one_ls(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                run = (_one_ls("run") or "") in ("1", "true", "yes")
                live = (_one_ls("live") or "") in ("1", "true", "yes")
                quick_raw = (_one_ls("quick") or "1").lower()
                quick = quick_raw not in ("0", "false", "no")
                try:
                    payload = get_law_seek(run=run, live=live, quick=quick)
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path == "/api/quality-snapshot":
                from conjecture_behaviour_runner.quality_console_api import (
                    get_quality_snapshot,
                )

                def _one_qs(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                rebuild = (_one_qs("rebuild") or "") in ("1", "true", "yes")
                run_seek = (_one_qs("run_seek") or "") in ("1", "true", "yes")
                live = (_one_qs("live") or "") in ("1", "true", "yes")
                quick_raw = (_one_qs("quick") or "1").lower()
                quick = quick_raw not in ("0", "false", "no")
                try:
                    payload = get_quality_snapshot(
                        rebuild=rebuild,
                        run_seek=run_seek,
                        live=live,
                        quick=quick,
                    )
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path == "/api/laws":
                from conjecture_behaviour_runner.quality_console_api import get_laws

                def _one_law(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    payload = get_laws(registry_id=_one_law("id") or _one_law("registry_id"))
                    code = 200 if payload.get("ok") else 404
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            # Static security scans (host monorepo reports).
            if path == "/api/process-measures":
                from conjecture_behaviour_runner.quality_console_api import latest_process_measure

                _json_response(self, 200, latest_process_measure())
                return
            if path == "/api/security-scans":
                from conjecture_behaviour_runner.quality_console_api import list_security_scans

                _json_response(self, 200, list_security_scans())
                return
            if path.startswith("/api/security-scans/"):
                from conjecture_behaviour_runner.quality_console_api import get_security_scan

                rep = get_security_scan(path.rsplit("/", 1)[-1])
                if rep is None:
                    _json_response(self, 404, {"ok": False, "error": "scan report not found"})
                else:
                    _json_response(self, 200, rep)
                return
            if path == "/api/architecture-audit":
                from conjecture_behaviour_runner.quality_console_api import (
                    get_architecture_audit,
                )

                def _one_aa(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    run = (_one_aa("run") or "") in ("1", "true", "yes")
                    payload = get_architecture_audit(
                        run=run,
                        subject=_one_aa("subject") or "host",
                        concept_id=_one_aa("concept") or _one_aa("concept_id"),
                    )
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in (
                "/api/architecture-audit/depth-prompt",
                "/api/architecture-audit/prompt",
            ):
                from conjecture_behaviour_runner.quality_console_api import (
                    get_architecture_audit_prompt,
                )

                def _one_ap(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    mode = _one_ap("mode") or "audit_review"
                    ver_raw = _one_ap("version")
                    version = int(ver_raw) if ver_raw and str(ver_raw).isdigit() else None
                    payload = get_architecture_audit_prompt(mode=mode, version=version)
                    code = 200 if payload.get("ok") or payload.get("available") else 503
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path.startswith("/api/laws/"):
                from conjecture_behaviour_runner.quality_console_api import get_laws

                rid = unquote(path[len("/api/laws/") :].strip("/"))
                try:
                    payload = get_laws(registry_id=rid)
                    code = 200 if payload.get("ok") else 404
                    _json_response(self, code, payload)
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in ("/api/admin/status", "/api/admin/env"):
                from conjecture_behaviour_runner.console_admin import (
                    console_admin_status,
                )

                try:
                    _json_response(self, 200, console_admin_status())
                except Exception as exc:  # noqa: BLE001
                    _json_response(self, 500, {"ok": False, "error": str(exc)})
                return
            if path in ("/api/journeys", "/api/journey", "/api/journey-run", "/api/storage"):
                from conjecture_behaviour_runner import journeys as _jr

                one = lambda k: unquote((qs.get(k) or [""])[0])  # noqa: E731
                if path == "/api/journeys":
                    _json_response(self, 200, _jr.list_journeys())
                elif path == "/api/storage":
                    _json_response(self, 200, _jr.storage())
                elif path == "/api/journey":
                    j = _jr.get_journey(one("id"))
                    _json_response(self, 200 if j else 404, j or {"error": "journey not found"})
                elif one("file"):
                    doc = _jr.get_run_file(one("run"), one("file"))
                    _json_response(self, 200 if doc is not None else 404,
                                   doc if doc is not None else {"error": "file not found"})
                else:
                    r = _jr.get_run(one("run"))
                    _json_response(self, 200 if r else 404, r or {"error": "run not found"})
                return
            if path == "/api/coverage":
                from conjecture_behaviour_runner.coverage import ladder

                _json_response(self, 200, ladder())
                return
            if path == "/api/project-file-schema":
                # The project file's schema, as the agent operation serves it, with the capability keys
                # its profile and surfaces take. Read only.
                from conjecture_behaviour_runner.agent_api import op_project_file_schema
                from conjecture_behaviour_runner.registry import taxonomy

                caps = {k: {f: c.get(f) for f in ("label", "domain", "definition", "status")}
                        for k, c in taxonomy()["capabilities"].items()}
                _json_response(self, 200, {**op_project_file_schema(), "capability_keys": caps})
                return
            if path == "/api/verdicts":
                from conjecture_behaviour_runner.agent_api import op_list_verdicts

                _json_response(self, 200, op_list_verdicts(subject_type=(qs.get("subject_type") or [""])[0]))
                return
            if path == "/api/ontology":
                from conjecture_behaviour_runner.ontology import ontology, problems

                _json_response(self, 200, {**ontology(), "problems": problems()})
                return
            if path == "/api/method":
                from conjecture_behaviour_runner.skills import method

                _json_response(self, 200, method())
                return
            if path == "/api/skill":
                from conjecture_behaviour_runner.skills import get_skill

                sk = get_skill((qs.get("name") or [""])[0])
                _json_response(self, 200 if sk else 404, sk or {"error": "no such skill"})
                return
            if path == "/api/operations":
                from conjecture_behaviour_runner.ledger import operations

                _json_response(self, 200, {"items": operations(limit=int((qs.get("limit") or ["50"])[0]))})
                return
            if path == "/api/proposals":
                from conjecture_behaviour_runner.agent_api import op_list_proposals

                slug = unquote((qs.get("project") or [""])[0])
                known, pf = _proposal_project(slug)
                if not known:
                    _json_response(self, 404, {"items": [], "error": f"No project {slug!r} is known to this console."})
                    return
                _json_response(self, 200, op_list_proposals(project=pf))
                return
            if path == "/api/status":
                # What is missing before the numbers mean something, and who acts: the agent's status
                # operation, for the selected project, with its campaigns where the console keeps them.
                from conjecture_behaviour_runner.readiness import status as _status

                slug = unquote((qs.get("project") or [""])[0])
                known, pf = _proposal_project(slug)
                if not known:
                    _json_response(self, 404, {"ok": False, "error": f"No project {slug!r} is known to this console."})
                    return
                _, store, _ = _campaign_target(slug)
                _json_response(self, 200, _status(pf, campaigns_store=store))
                return
            if path == "/api/packs":
                from conjecture_behaviour_runner.registry_api import packs

                _json_response(self, 200, packs())
                return
            if path == "/api/projects":
                from conjecture_behaviour_runner import project_init as pi

                from conjecture_behaviour_runner.workspaces import describe as _ws

                _json_response(self, 200, {"roots": [str(r) for r in pi.workspace_roots()], "workspaces": _ws(),
                                           "known": pi.known_projects()})
                return
            if path == "/api/risk-library":
                # Every risk record in full (threat, examples, mitigations, references, sources) with
                # its registry's frameworks: the project's adopted registries, or every installed one
                # when it adopts none, said so by `adopted`.
                from conjecture_behaviour_runner.assessment import installed_risk_registries, project_risks
                from conjecture_behaviour_runner.registry import load_project

                proj = load_project()
                names = list(getattr(proj, "risk_registries", None) or [])
                adopted = bool(names)
                regs, risks, problems = project_risks(names or [r["name"] for r in installed_risk_registries()],
                                                      getattr(proj, "root", None))
                _json_response(self, 200, {"adopted": adopted, "problems": problems, "risks": risks,
                                           "registries": [{k: r.get(k) for k in ("name", "title", "description", "provenance", "frameworks")} for r in regs]})
                return
            if path == "/api/campaigns" or path.startswith("/api/campaigns/"):
                # The project's campaigns; with an id, one campaign: its definition and plan state,
                # its obligations now (under its own policy) and its executions, each compared with
                # the one before. Without an id at /api/campaigns/project, the project's own plan.
                from conjecture_behaviour_runner import campaigns as _cp
                from conjecture_behaviour_runner.assessment import assess_project
                from conjecture_behaviour_runner.registry import load_project
                from conjecture_behaviour_runner.registry_api import registry as _registry

                slug = unquote((qs.get("project") or [""])[0])
                home, store, is_home = _campaign_target(slug)
                if home is None:
                    _json_response(self, 404, {"available": False, "project": slug, "campaigns": [],
                                               "error": f"No project {slug!r} is known to this console."})
                    return
                cid = path[len("/api/campaigns/"):] if path.startswith("/api/campaigns/") else ""
                if not cid:
                    _json_response(self, 200, {"available": home.file is not None, "project": home.project,
                                               "campaigns": _cp.list_campaigns(store),
                                               "rigor": list(_cp.RIGOR), "triggers": list(_cp.TRIGGERS)})
                    return
                reg = _registry(slug or None)
                if cid == "project":
                    a = _cp.campaign_assessment(home, None, lambda p: assess_project(p, home=is_home))
                    _json_response(self, 200, {"ok": True, "obligations": _cp.obligations(reg, a)})
                    return
                c = _cp.load(store, cid)
                if c is None:
                    _json_response(self, 404, {"ok": False, "error": "No campaign has that id."})
                    return
                ex = _cp.executions(store, cid)
                for k, e in enumerate(ex):
                    e["compared"] = _cp.compare(ex[k + 1], e) if k + 1 < len(ex) else None
                a = _cp.campaign_assessment(home, c, lambda p: assess_project(p, home=is_home))
                _json_response(self, 200, {"ok": True, "campaign": {**c, **_cp.plan_state(c), "problems": _cp.check_definition(c)},
                                           "obligations": _cp.obligations(reg, a, c), "policy": a.get("policy"),
                                           "executions": ex})
                return
            if path == "/api/assessment":
                # Declared checks against what is on record, and the adopted risks they bear on.
                from pathlib import Path as _P

                from conjecture_behaviour_runner.assessment import assess_project
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp, home = known_projects(), load_project()
                proj = load_project(_P(kp[slug])) if slug in kp else home
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project,
                                           **assess_project(proj, home=proj.file == home.file)})
                return
            if path == "/api/stack":
                # The stack inventory, read from the files now: its freshness is computed on every read.
                from pathlib import Path as _P

                from conjecture_behaviour_runner import stack as _stack
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                proj = load_project(_P(kp[slug])) if slug in kp else load_project()
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                if not proj.stack:
                    _json_response(self, 200, {"available": True, "project": proj.project, "declared": False,
                                               "manifests": [r for r, _ in _stack.manifests(proj.root)]})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project,
                                           **_stack.describe(proj.root, proj.stack["path"], proj.stack["exclude"])})
                return
            if path == "/api/discovery":
                # The declaration against what a person accepted from discovery: computed, never stated.
                from pathlib import Path as _P

                from conjecture_behaviour_runner.discovery import reconcile
                from conjecture_behaviour_runner.project_init import known_projects
                from conjecture_behaviour_runner.registry import load_project

                slug = unquote((qs.get("project") or [""])[0])
                kp = known_projects()
                proj = load_project(_P(kp[slug])) if slug in kp else load_project()
                if proj.file is None or (slug and slug not in kp and slug != proj.project):
                    _json_response(self, 200, {"available": False})
                    return
                _json_response(self, 200, {"available": True, "project": proj.project, **reconcile(proj)})
                return
            if path == "/api/journey-contract":
                from conjecture_behaviour_runner import journey_agent

                _json_response(self, 200, journey_agent.contract())
                return
            if path == "/api/project-file":
                from conjecture_behaviour_runner import project_file

                _json_response(self, 200, project_file.read())
                return
            if path == "/api/project-file/history":
                from conjecture_behaviour_runner import project_file

                _json_response(self, 200, {"versions": project_file.history()})
                return
            if path == "/api/registry":
                from conjecture_behaviour_runner.registry_api import registry

                _json_response(self, 200, registry(unquote((qs.get("project") or [""])[0]) or None))
                return
            if path in ("/api/catalog/regressions", "/api/catalog/fixtures"):
                from conjecture_behaviour_runner.catalog import inventory

                _json_response(self, 200, inventory(path.rsplit("/", 1)[-1]))
                return
            if path == "/api/catalog/regression-runs":
                from conjecture_behaviour_runner.catalog import regression_runs

                _json_response(self, 200, regression_runs())
                return
            if path.startswith("/api/catalog/regression-runs/"):
                from conjecture_behaviour_runner.catalog import regression_run

                rr = regression_run(unquote(path.rsplit("/", 1)[-1]))
                _json_response(self, 200 if rr else 404, rr or {"error": "run not found"})
                return
            if path == "/api/content-reports":
                from conjecture_behaviour_runner.content_reports import list_reports

                _json_response(self, 200, list_reports())
                return
            if path.startswith("/api/content-reports/"):
                from conjecture_behaviour_runner.content_reports import get_report

                rep = get_report(unquote(path.rsplit("/", 1)[-1]))
                if rep is None:
                    _json_response(self, 404, {"error": "report not found"})
                else:
                    _json_response(self, 200, rep)
                return
            if path == "/api/backlog":
                from conjecture_behaviour_runner.review_backlog import list_backlog

                def _one(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                try:
                    lim = int(_one("limit") or "100")
                except ValueError:
                    lim = 100
                _json_response(
                    self,
                    200,
                    list_backlog(
                        status=_one("status"),
                        classification=_one("classification"),
                        limit=lim,
                    ),
                )
                return
            if path.startswith("/api/backlog/"):
                from conjecture_behaviour_runner.review_backlog import get_backlog_item

                bid = unquote(path[len("/api/backlog/") :].strip("/"))
                payload = get_backlog_item(bid)
                _json_response(self, 200 if payload.get("ok") else 404, payload)
                return
            if path == "/api/candidates":
                from conjecture_behaviour_runner.candidates_ui import list_candidates

                def _one(key: str) -> Optional[str]:
                    vals = qs.get(key) or []
                    return vals[0] if vals else None

                limit_raw = _one("limit") or "200"
                try:
                    limit = int(limit_raw)
                except ValueError:
                    limit = 200
                _json_response(
                    self,
                    200,
                    list_candidates(
                        seal=_one("seal"),
                        priority=_one("priority"),
                        source=_one("source"),
                        q=_one("q"),
                        limit=limit,
                    ),
                )
                return
            if path.startswith("/api/candidates/"):
                rest = unquote(path[len("/api/candidates/") :].strip("/"))
                if rest.endswith("/evidence"):
                    from conjecture_behaviour_runner.candidate_run import list_evidence

                    sid = rest[: -len("/evidence")].strip("/")
                    payload = list_evidence(sid)
                    _json_response(self, 200 if payload.get("ok") else 404, payload)
                    return
                from conjecture_behaviour_runner.candidates_ui import get_candidate

                payload = get_candidate(rest)
                _json_response(self, 200 if payload.get("ok") else 404, payload)
                return
            _json_response(self, 404, {"error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            if self._refuse_non_local(True):
                return
            parsed = urlparse(self.path)
            path = parsed.path
            if not self._signed_in(path) or self._auth_routes("POST", path):
                return
            qs = parse_qs(parsed.query or "")
            try:
                if path == "/api/verdicts":
                    # A person's verdict, from the console. Agents propose verdicts; they cannot post here
                    # through the agent doors (there is no record_verdict operation).
                    from conjecture_behaviour_runner.ledger import record_verdict

                    body = _read_json_body(self)
                    out = record_verdict(str(body.get("subject_type") or ""), str(body.get("subject_key") or ""),
                                         str(body.get("disposition") or ""), note=str(body.get("note") or ""),
                                         evidence=body.get("evidence") or [], decided_by=self.user or "person")
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/mcp":
                    # The MCP inspector: one JSON-RPC message through the real handler (read-only tools only).
                    from conjecture_behaviour_runner.mcp_server import console_exchange

                    body = _read_json_body(self)
                    out = console_exchange(str(body.get("method") or ""), body.get("params") or {})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path in ("/api/projects/preview", "/api/projects/create"):
                    # Initialize a new project or register an existing one: the CLI's service, called
                    # with the console as its door. Preview writes nothing; create needs its digest.
                    from conjecture_behaviour_runner import project_init as pi

                    body = _read_json_body(self)
                    mode, d = str(body.get("mode") or ""), str(body.get("directory") or "")
                    name, system = str(body.get("project") or ""), str(body.get("system") or "")
                    scope = body.get("scope") if isinstance(body.get("scope"), dict) else None
                    caps = body.get("capabilities") if isinstance(body.get("capabilities"), dict) else None
                    if mode not in ("init", "register", "rename"):
                        _json_response(self, 400, {"ok": False, "problems": ["mode must be init, register or rename"]})
                        return
                    if mode == "rename":
                        to = str(body.get("to") or "")
                        out = (pi.plan_rename(name, to) if path.endswith("preview")
                               else pi.rename(name, to, str(body.get("digest") or ""), door="console"))
                        _json_response(self, 200, out)
                        return
                    proposal = str(body.get("proposal") or "")
                    if path.endswith("preview"):
                        out = pi.plan_init(d, name, system, scope, caps, proposal=proposal) if mode == "init" else pi.plan_register(d)
                    elif mode == "init":
                        out = pi.initialize(d, str(body.get("digest") or ""), name, system, scope, caps, door="console",
                                            proposal=proposal, decided_by=str(body.get("decided_by") or self.user or ""))
                    else:
                        out = pi.register(d, str(body.get("digest") or ""), door="console")
                    _json_response(self, 200, out)
                    return
                if path == "/api/proposals/apply":
                    # Apply an accepted proposal: the CLI's service. A preview (dry_run) names the file
                    # and shows the diff; the apply must carry that preview's digest.
                    from conjecture_behaviour_runner.apply import apply_proposal

                    body = _read_json_body(self)
                    known, pf = _proposal_project(str(body.get("project") or ""))
                    out = (apply_proposal(str(body.get("id") or ""), dry_run=bool(body.get("dry_run")),
                                          digest=str(body.get("digest") or ""), project=pf)
                           if known else {"ok": False, "error": f"No project {body.get('project')!r} is known to this console."})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path in ("/api/skills/install/preview", "/api/skills/install"):
                    # Install the shipped skills for a coding agent: the CLI's service, previewed first.
                    from conjecture_behaviour_runner import skills as _sk

                    body = _read_json_body(self)
                    d = str(body.get("directory") or "")
                    names = [str(n) for n in body.get("names") or []] or None
                    out = (_sk.plan_install(d, names) if path.endswith("preview")
                           else _sk.install(d, names, digest=str(body.get("digest") or ""), door="console"))
                    _json_response(self, 200, out)
                    return
                if path == "/api/proposals/decide":
                    from conjecture_behaviour_runner.agent_api import decide_proposal

                    body = _read_json_body(self)
                    known, pf = _proposal_project(str(body.get("project") or ""))
                    out = (decide_proposal(str(body.get("id") or ""), str(body.get("decision") or ""),
                                           str(body.get("note") or ""), project=pf, decided_by=self._person(),
                                           version=body.get("version") if isinstance(body.get("version"), int) else None)
                           if known else {"ok": False, "error": f"No project {body.get('project')!r} is known to this console."})
                    _json_response(self, 200 if out.get("ok") else 400, out)
                    return
                if path == "/api/journey-check":
                    from conjecture_behaviour_runner import journey_agent

                    _json_response(self, 200, journey_agent.validate(str(_read_json_body(self).get("text") or "")))
                    return
                if path in ("/api/campaigns/create", "/api/campaigns/save", "/api/campaigns/confirm-plan", "/api/campaigns/execute"):
                    # Campaigns are files beside the project file: a definition per campaign, its
                    # confirmed plan versions, and one record per execution. Nothing else is written.
                    import os as _os

                    from conjecture_behaviour_runner import campaigns as _cp
                    from conjecture_behaviour_runner.assessment import assess_project
                    from conjecture_behaviour_runner.registry_api import registry as _registry

                    body = _read_json_body(self)
                    slug = str(body.get("project") or "")
                    home, store, is_home = _campaign_target(slug)
                    if home is None or home.file is None:
                        _json_response(self, 404, {"ok": False, "error": "No conjecture.yaml was found for this project."})
                        return
                    writable = store.parent if is_home else store
                    while not writable.exists() and writable != writable.parent:
                        writable = writable.parent
                    if not _os.access(writable, _os.W_OK):
                        _json_response(self, 403, {"ok": False, "error": "This console may not write where this project's campaigns are kept, so it cannot change a campaign."})
                        return
                    body = {k: v for k, v in body.items() if k != "project"}
                    cid = str(body.get("id") or "")
                    if path == "/api/campaigns/create":
                        r = _cp.create(store, body)
                    elif path == "/api/campaigns/save":
                        c = _cp.load(store, cid)
                        if c is None:
                            r = {"ok": False, "error": "No campaign has that id."}
                        else:
                            editable = ("name", "purpose", "objectives", "status", "scope", "knowledge", "policy", "verification",
                                        "evidence_requirements", "acceptance", "schedule")
                            r = _cp.save(store, {**c, **{k: body[k] for k in editable if k in body}})
                    elif path == "/api/campaigns/confirm-plan":
                        r = _cp.confirm_plan(store, cid, str(body.get("by") or ""))
                    else:
                        r = _cp.execute(store, cid, home, _registry(slug or None), lambda p: assess_project(p, home=is_home))
                    _json_response(self, 200 if r.get("ok") else 400, r)
                    return
                if path == "/api/project-file/foundation-exclusion":
                    # Leave a foundation entry out of assurance, or take it back in: the edit is made to
                    # the project file as text, checked like any edit, and saved only when the console
                    # may write the file. Otherwise the edited file comes back to copy into an editor.
                    import re as _re

                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    key = str(body.get("id") or "")
                    if not _re.match(r"^[a-z][a-z0-9_]*$", key):
                        _json_response(self, 400, {"ok": False, "error": "Not an entry id."})
                        return
                    cur = project_file.read()
                    if not cur.get("ok"):
                        _json_response(self, 404, cur)
                        return
                    reason = body.get("reason")
                    edit = project_file.with_foundation_exclusion(cur["text"], key, None if body.get("include") else str(reason or ""))
                    if not edit.get("ok"):
                        _json_response(self, 400, edit)
                        return
                    verdict = project_file.check(edit["text"])
                    if not verdict.get("ok"):
                        _json_response(self, 400, {**verdict, "error": "Not saved: the edit would add a problem to the project file."})
                        return
                    if not cur.get("writable"):
                        import difflib as _difflib

                        change = [ln for ln in _difflib.unified_diff(cur["text"].splitlines(), edit["text"].splitlines(), lineterm="", n=2)
                                  if not ln.startswith(("---", "+++"))]
                        _json_response(self, 200, {"ok": False, "read_only": True, "text": edit["text"], "change": change, "path": cur["path"],
                                                   "error": "This console cannot write conjecture.yaml here. Make this change in your editor (lines marked + are added, − removed); the whole edited file is below it."})
                        return
                    out = project_file.save(edit["text"], cur["digest"])
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else 409, out)
                    return
                if path == "/api/project-file/restore":
                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    out = project_file.restore(str(body.get("name") or ""), str(body.get("base_digest") or ""))
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else (409 if out.get("conflict") else 400), out)
                    return
                if path in ("/api/project-file/check", "/api/project-file/save"):
                    from conjecture_behaviour_runner import project_file

                    body = _read_json_body(self)
                    text = str(body.get("text") or "")
                    if path.endswith("/check"):
                        _json_response(self, 200, project_file.check(text))
                        return
                    out = project_file.save(text, str(body.get("base_digest") or ""))
                    if out.get("ok"):
                        from conjecture_behaviour_runner.registry_api import sync

                        out["sync"] = sync()
                    _json_response(self, 200 if out.get("ok") else (409 if out.get("conflict") else 400), out)
                    return
                if path == "/api/registry/sync":
                    from conjecture_behaviour_runner.registry_api import sync

                    _json_response(self, 200, sync())
                    return
                if path == "/api/storage/cleanup":
                    from conjecture_behaviour_runner.journeys import cleanup

                    body = _read_json_body(self)
                    num = lambda k: (float(body[k]) if body.get(k) not in (None, "") else None)  # noqa: E731
                    keep = num("keep_last")
                    _json_response(self, 200, cleanup(
                        keep_last=int(keep) if keep is not None else None,
                        older_than_days=num("older_than_days"),
                        everything=bool(body.get("everything")),
                        include_reports=bool(body.get("include_reports", True)),
                        dry_run=bool(body.get("dry_run", True)),
                    ))
                    return
                if path == "/api/law-seek/stop":
                    from conjecture_behaviour_runner.quality_console_api import (
                        request_law_seek_stop,
                    )

                    _read_json_body(self)  # consume body if any
                    _json_response(self, 200, request_law_seek_stop())
                    return
                if path in ("/api/law-seek/run", "/api/law-seek"):
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_law_seek,
                    )

                    body = _read_json_body(self)
                    live = bool(body.get("live"))
                    if "live" not in body:
                        live = (qs.get("live") or [""])[0] in ("1", "true", "yes")
                    quick = body.get("quick")
                    if quick is None:
                        quick_raw = (qs.get("quick") or ["1"])[0].lower()
                        quick = quick_raw not in ("0", "false", "no")
                    else:
                        quick = bool(quick)
                    skip_scripts = bool(body.get("skip_scripts"))
                    try:
                        payload = get_law_seek(
                            run=True,
                            live=live,
                            quick=bool(quick),
                            skip_scripts=skip_scripts,
                        )
                        code = 200 if payload.get("ok") else 500
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path == "/api/security-scan/run":
                    from conjecture_behaviour_runner.quality_console_api import start_security_scan

                    payload = start_security_scan()
                    _json_response(self, 200 if payload.get("ok") else 503, payload)
                    return
                if path in ("/api/architecture-audit/run", "/api/architecture-audit"):
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_architecture_audit,
                    )

                    body = _read_json_body(self)
                    subject = str(body.get("subject") or "host")
                    concept_id = body.get("concept_id") or body.get("concept")
                    try:
                        payload = get_architecture_audit(
                            run=True,
                            subject=subject,
                            concept_id=str(concept_id) if concept_id else None,
                        )
                        code = 200 if payload.get("ok") else 500
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path == "/api/quality-snapshot":
                    from conjecture_behaviour_runner.quality_console_api import (
                        get_quality_snapshot,
                    )

                    body = _read_json_body(self)
                    try:
                        payload = get_quality_snapshot(
                            rebuild=bool(body.get("rebuild", True)),
                            run_seek=bool(body.get("run_seek")),
                            live=bool(body.get("live")),
                            quick=bool(body.get("quick", True)),
                        )
                        code = 200 if payload.get("ok") else 503
                        _json_response(self, code, payload)
                    except Exception as exc:  # noqa: BLE001
                        _json_response(self, 500, {"ok": False, "error": str(exc)})
                    return
                if path.startswith("/api/backlog/") and path.rstrip("/").endswith(
                    "/update"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        update_backlog_item,
                    )

                    mid = path[len("/api/backlog/") :].strip("/")
                    if mid.endswith("/update"):
                        mid = mid[: -len("/update")].strip("/")
                    bid = unquote(mid)
                    body = _read_json_body(self)
                    payload = update_backlog_item(
                        bid,
                        classification=body.get("classification"),
                        status=body.get("status"),
                        analysis=body.get("analysis"),
                        suggested_fixes=body.get("suggested_fixes"),
                        fix_notes=body.get("fix_notes"),
                        related_item_ids=body.get("related_item_ids"),
                        findings=body.get("findings"),
                        reviewer=body.get("reviewer") or "session_agent",
                    )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                # Session "fix" command: close open item(s) + document patch
                if path == "/api/backlog/close" or path.rstrip("/").endswith(
                    "/api/backlog/close"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        close_open_with_patch,
                        close_with_patch,
                    )

                    body = _read_json_body(self)
                    reviewer = body.get("reviewer") or "session_agent"
                    patch = body.get("patch")
                    if patch is None and body.get("summary"):
                        patch = {
                            "summary": body.get("summary"),
                            "files": body.get("files") or [],
                            "commits": body.get("commits") or [],
                            "tests": body.get("tests") or [],
                            "seal": body.get("seal") or "",
                            "notes": body.get("fix_notes") or body.get("notes") or "",
                        }
                    item_id = body.get("item_id") or body.get("id")
                    item_ids = body.get("item_ids")
                    if item_id and not item_ids:
                        payload = close_with_patch(
                            str(item_id),
                            patch=patch,
                            fix_notes=body.get("fix_notes"),
                            related_item_ids=body.get("related_item_ids"),
                            findings=body.get("findings"),
                            analysis=body.get("analysis"),
                            reviewer=reviewer,
                        )
                    else:
                        if not patch:
                            payload = {
                                "ok": False,
                                "error": "patch_required",
                                "hint": "Body needs patch or summary (+ optional files/commits/tests)",
                            }
                        else:
                            payload = close_open_with_patch(
                                patch=patch,
                                item_ids=[str(x) for x in item_ids]
                                if isinstance(item_ids, list)
                                else None,
                                fix_notes=body.get("fix_notes"),
                                reviewer=reviewer,
                            )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                if path.startswith("/api/backlog/") and path.rstrip("/").endswith(
                    "/close"
                ):
                    from conjecture_behaviour_runner.review_backlog import (
                        close_with_patch,
                    )

                    mid = path[len("/api/backlog/") :].strip("/")
                    if mid.endswith("/close"):
                        mid = mid[: -len("/close")].strip("/")
                    bid = unquote(mid)
                    body = _read_json_body(self)
                    patch = body.get("patch")
                    if patch is None and (
                        body.get("summary") or body.get("fix_notes")
                    ):
                        patch = {
                            "summary": body.get("summary") or body.get("fix_notes"),
                            "files": body.get("files") or [],
                            "commits": body.get("commits") or [],
                            "tests": body.get("tests") or [],
                            "seal": body.get("seal") or "",
                            "notes": body.get("fix_notes") or body.get("notes") or "",
                        }
                    payload = close_with_patch(
                        bid,
                        patch=patch,
                        fix_notes=body.get("fix_notes"),
                        related_item_ids=body.get("related_item_ids"),
                        findings=body.get("findings"),
                        analysis=body.get("analysis"),
                        reviewer=body.get("reviewer") or "session_agent",
                    )
                    _json_response(
                        self, 200 if payload.get("ok") else 400, payload
                    )
                    return
                if path == "/api/cleanup-conversations":
                    body = _read_json_body(self)
                    dry_run = body.get("dry_run")
                    if dry_run is None:
                        dry_run = True
                    empty_only = bool(body.get("empty_only"))
                    try:
                        max_del = int(body.get("max_delete") or 200)
                    except (TypeError, ValueError):
                        max_del = 200
                    # The declared host driver (product APIs only)
                    try:
                        from conjecture_behaviour_runner.host_adapter import driver_attr

                        cleanup_conjecture_conversations = driver_attr("cleanup_conjecture_conversations")
                        if cleanup_conjecture_conversations is None:
                            raise ImportError("host.driver declares no cleanup_conjecture_conversations")
                    except Exception as imp_exc:  # noqa: BLE001
                        _json_response(
                            self,
                            400,
                            {
                                "ok": False,
                                "error": (
                                    "cleanup_unavailable: host driver not importable "
                                    f"({type(imp_exc).__name__}: {imp_exc})"
                                ),
                            },
                        )
                        return
                    try:
                        payload = cleanup_conjecture_conversations(
                            dry_run=bool(dry_run),
                            empty_only=empty_only,
                            max_delete=max_del,
                        )
                    except Exception as exc:  # noqa: BLE001
                        _json_response(
                            self,
                            500,
                            {"ok": False, "error": str(exc)},
                        )
                        return
                    code = 200 if payload.get("ok") is not False else 400
                    _json_response(self, code, payload)
                    return
                if path == "/api/candidates/run-batch":
                    from conjecture_behaviour_runner.candidate_run import (
                        run_candidate_batch,
                    )

                    body = _read_json_body(self)
                    selection = str(body.get("selection") or "ids")
                    adapter = str(body.get("adapter") or "geometry")
                    steal = bool(body.get("steal"))
                    ids_raw = body.get("ids") or []
                    ids = [str(x) for x in ids_raw if str(x).strip()] if isinstance(
                        ids_raw, list
                    ) else []
                    filters = body.get("filters") if isinstance(body.get("filters"), dict) else {}
                    try:
                        max_sc = int(body.get("max_scenarios") or 50)
                    except (TypeError, ValueError):
                        max_sc = 50
                    payload = run_candidate_batch(
                        selection=selection,
                        ids=ids,
                        adapter=adapter,
                        steal=steal,
                        filters=filters,
                        max_scenarios=max_sc,
                        write=True,
                    )
                    code = 200
                    if payload.get("ok") is False and not payload.get("results"):
                        code = 400
                    _json_response(self, code, payload)
                    return
                if path.startswith("/api/candidates/") and path.rstrip("/").endswith(
                    "/run"
                ):
                    from conjecture_behaviour_runner.candidate_run import run_candidate

                    mid = path[len("/api/candidates/") :].strip("/")
                    if mid.endswith("/run"):
                        mid = mid[: -len("/run")].strip("/")
                    sid = unquote(mid)
                    steal = (qs.get("steal") or [""])[0] in ("1", "true", "yes")
                    payload = run_candidate(sid, steal=steal, write=True)
                    _json_response(
                        self, 200 if payload.get("ok") is not False else 400, payload
                    )
                    return
                if path.startswith("/api/candidates/") and path.rstrip("/").endswith(
                    "/findings"
                ):
                    from conjecture_behaviour_runner.candidate_run import list_evidence
                    from conjecture_behaviour_runner.candidates_ui import get_candidate
                    from conjecture_behaviour_runner.findings_author import (
                        attach_findings_to_evidence,
                    )

                    mid = path[len("/api/candidates/") :].strip("/")
                    if mid.endswith("/findings"):
                        mid = mid[: -len("/findings")].strip("/")
                    sid = unquote(mid)
                    body = _read_json_body(self)
                    use_llm = body.get("use_llm")
                    if use_llm is None:
                        use_llm = True
                    cand = get_candidate(sid)
                    scenario = cand.get("scenario") if cand.get("ok") else {}
                    evlist = list_evidence(sid)
                    evidence = None
                    if evlist.get("runs"):
                        evidence = dict(evlist["runs"][0])
                    if not evidence:
                        # Minimal empty evidence shell from scenario alone
                        evidence = {
                            "ok": True,
                            "scenario_id": sid,
                            "run": {"passed": None, "failures": [], "turns": []},
                            "what_actually_happened": {
                                "turns": (scenario or {}).get("incident_turns") or [],
                            },
                        }
                    attach_findings_to_evidence(
                        evidence,
                        scenario=scenario if isinstance(scenario, dict) else {},
                        use_llm=bool(use_llm),
                    )
                    # Persist latest with findings
                    try:
                        from pathlib import Path
                        from conjecture_behaviour_runner.candidates_ui import (
                            resolve_candidates_dir,
                        )

                        cdir = resolve_candidates_dir()
                        if cdir is not None:
                            ed = Path(cdir) / "evidence" / sid
                            ed.mkdir(parents=True, exist_ok=True)
                            (ed / "latest.json").write_text(
                                json.dumps(evidence, indent=2) + "\n",
                                encoding="utf-8",
                            )
                            evidence["latest_path"] = str(ed / "latest.json")
                    except Exception:  # noqa: BLE001
                        pass
                    _json_response(
                        self,
                        200,
                        {
                            "ok": True,
                            "scenario_id": sid,
                            "findings": evidence.get("findings"),
                            "evidence": evidence,
                        },
                    )
                    return
            except Exception as exc:  # noqa: BLE001
                _json_response(self, 500, {"error": str(exc)})
                return
            _json_response(self, 404, {"error": "not_found"})

    return Handler


def _default_ui_host() -> str:
    """Bind host for the console: loopback unless CONJECTURE_UI_HOST says otherwise (local_only)."""
    return (os.environ.get("CONJECTURE_UI_HOST") or "").strip() or "127.0.0.1"


def _guess_lan_ips() -> list[str]:
    """Best-effort non-loopback IPv4s for WSL/Windows open hints."""
    ips: list[str] = []
    try:
        import socket

        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if ip and not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except Exception:  # noqa: BLE001
        pass
    # /proc net route heuristic (WSL eth0)
    try:
        import subprocess

        out = subprocess.check_output(
            ["hostname", "-I"], text=True, stderr=subprocess.DEVNULL, timeout=2,
        )
        for tok in out.split():
            if tok and not tok.startswith("127.") and tok not in ips:
                ips.append(tok)
    except Exception:  # noqa: BLE001
        pass
    return ips[:4]


def serve_ui(
    *,
    host: str | None = None,
    port: int = 8765,
    open_browser: bool = True,
    allow_network: bool = False,
) -> None:
    """Block and serve the local console. Loopback only unless ``allow_network`` (local_only)."""
    from conjecture_behaviour_runner.local_only import network_warning, resolve_bind

    bind_host = resolve_bind(host, allow_network=allow_network)
    handler = _make_handler()

    class _ReuseHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True

    try:
        httpd = _ReuseHTTPServer((bind_host, port), handler)
    except OSError as exc:
        print(
            f"ERROR: cannot bind {bind_host}:{port} ({exc}).\n"
            f"  Is another console already running?\n"
            f"  Check: ss -ltnp | grep {port}\n"
            f"  Stop:  scripts/quality-console.sh stop",
            flush=True,
        )
        raise SystemExit(1) from exc

    open_url = f"http://127.0.0.1:{port}/"
    print(
        "Conjecture · Agentic Engineering Assurance  (console)",
        flush=True,
    )
    print(f"  Listening on {bind_host}:{port}  ·  single port for all quality UI", flush=True)
    print(f"  Open → {open_url}", flush=True)
    print(
        f"         {open_url}#/system-map  ·  #/laws  ·  #/program/purity_scoreboard  ·  #/seek",
        flush=True,
    )
    print(
        f"  Surface map (same port, no http.server) → {open_url}surface-map",
        flush=True,
    )
    warn = network_warning(bind_host)
    if warn:
        print("  " + warn, flush=True)
    if bind_host in ("0.0.0.0", "::", "[::]"):
        for ip in _guess_lan_ips():
            print(
                f"  WSL/LAN (if localhost fails from Windows) → "
                f"http://{ip}:{port}/",
                flush=True,
            )
    print(
        "  Programs: Authority · State and context · Interaction and delivery · Cognitive responsibility · Construction integrity · Seal integrity · Coverage verification",
        flush=True,
    )
    print(
        "  Proof tools: Coverage battery · Author · Runner · Verdict | Ops: Admin · Help",
        flush=True,
    )
    print("  APIs: /api/quality-snapshot · /api/law-seek · /api/laws", flush=True)
    print(
        "  Port policy: do not spin extra ports for quality artifacts "
        f"(no python -m http.server). Use this :{port} only.",
        flush=True,
    )
    print("Ctrl+C to stop.", flush=True)
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(open_url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
    finally:
        httpd.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="conjecture ui")
    p.add_argument(
        "--host",
        default=None,
        help="Bind address (default: CONJECTURE_UI_HOST or 127.0.0.1)",
    )
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--allow-network", action="store_true", help="Allow a non-loopback bind (a container publishing on 127.0.0.1 only)")
    args = p.parse_args(argv)
    serve_ui(host=args.host, port=args.port, open_browser=not args.no_browser, allow_network=args.allow_network)
    return 0
