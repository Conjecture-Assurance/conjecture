"""Local browser UI for Conjecture demos (stdlib only — no Flask/FastAPI).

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
  <title>Conjecture — local console</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
  <link rel="alternate icon" href="/favicon.ico" />
  <link rel="apple-touch-icon" href="/static/bot0-logo.png" />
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
    h1 { font-size: 1.25rem; margin: 0 0 .15rem; }
    .tagline { color: #71717a; font-size: .82rem; margin: 0 0 .65rem; line-height: 1.4; }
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
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <h1><img class="brand-mark" src="/static/favicon.svg" width="24" height="24" alt="" />Conjecture console</h1>
      <p class="tagline">
        <strong>Candidates</strong> → <strong>Runner</strong> → <strong>Verdict</strong>
        (backlog in practice). LLM proposes · code enforces.
      </p>
      <nav class="app-nav" id="appNav" aria-label="Console sections">
        <button type="button" class="active" data-view="candidates">Candidates</button>
        <button type="button" data-view="run">Runner</button>
        <button type="button" data-view="backlog">Verdict</button>
        <button type="button" data-view="admin">Admin</button>
        <button type="button" data-view="demo">Demo</button>
        <button type="button" data-view="help">Help</button>
        <span class="status-pill" id="status" title="Status"></span>
      </nav>
    </div>
  </header>
<main>

  <!-- ========== CANDIDATES ========== -->
  <section class="app-view active" id="view-candidates" data-view="candidates">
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
    <div class="view-title">Runner</div>
    <p class="view-lead" style="margin-bottom:.5rem">
      Execute candidates (geometry stub or host product). Each finished run enqueues a
      <strong>Verdict</strong> item for session review — that queue is the backlog in practice.
    </p>
    <ol class="muted" style="margin:0 0 1rem; padding-left:1.25rem; font-size:.88rem; line-height:1.5">
      <li><strong>Candidates</strong> — tick rows (or filter → Select all visible).</li>
      <li><strong>Runner</strong> — Selected only · adapter · <strong>Run batch</strong>.</li>
      <li><strong>Verdict</strong> — session agent classifies · suggests fixes · <code>fix</code> closes with patch.</li>
    </ol>
    <p class="muted" style="margin:0 0 .75rem; font-size:.85rem">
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
    <p class="muted" style="margin:.75rem 0 0;font-size:.85rem">
      Pipeline: <strong>Candidates</strong> → <strong>Runner</strong> → <strong>Verdict</strong>.
      Session commands: <strong>review conjecture backlog</strong> → <strong>fix</strong>
      (open items close; patch documented on the closed item).
    </p>
    <p class="muted mono" id="backlogMeta" style="margin:.5rem 0 0;font-size:.78rem"></p>
  </div>
  <div id="backlogList" class="muted">Loading backlog…</div>
  <div id="backlogDetail" style="display:none" class="card"></div>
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
      <p class="muted" style="margin:.35rem 0 .5rem; font-size:.82rem">Bot0 HTTP Adapter · product APIs only.</p>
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
      <strong id="adminLimitsTitle">Host product abuse controls (why empty shells / 429s)</strong>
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
      <button type="button" class="secondary" id="btnCleanupPreview">Preview cleanup</button>
      <button type="button" id="btnCleanupRun">Clean up Conjecture runs</button>
      <label title="Only archive threads with 0 messages">
        <input type="checkbox" id="cleanupEmptyOnly" checked /> empty shells only
      </label>
    </div>
    <p class="muted mono" id="adminCleanupMeta" style="margin:.5rem 0 0; font-size:.78rem"></p>
    <div id="candCleanupReport" class="report-card" style="display:none"></div>
  </div>
  </section>

  <!-- ========== DEMO ========== -->
  <section class="app-view" id="view-demo" data-view="demo">
  <div class="card">
    <div class="view-title">Path-faithful demo</div>
    <p class="view-lead">Mini-app sole-continue story (not host product E2E). Healthy PASS; planted bugs must FAIL.</p>
    <div class="row">
      <button id="btnHealthy" type="button">Run healthy story</button>
      <button id="btnProve" class="secondary" type="button">Prove planted bugs</button>
    </div>
  </div>

  <div class="card" id="storyCard">
    <strong id="storyTitle">Loading story…</strong>
    <p class="muted" id="storyWhy"></p>
    <p class="muted" id="storyPlot"></p>
    <p class="muted" id="storyGreen"></p>
    <div id="plannedTurns"></div>
  </div>

  <div class="card" id="resultCard" style="display:none">
    <div class="row">
      <strong>What just ran</strong>
      <span id="resultBadge" class="badge"></span>
      <span class="muted mono" id="resultMeta"></span>
    </div>
    <div id="resultTurns"></div>
  </div>

  <div class="card" id="proveCard" style="display:none">
    <div class="row">
      <strong>Planted-bug proof</strong>
      <span id="proveBadge" class="badge"></span>
    </div>
    <p class="muted">Same story four ways: clean must PASS; three deliberate state bugs must FAIL.</p>
    <div class="grid2" id="proveGrid"></div>
  </div>
  </section>

  <!-- ========== HELP ========== -->
  <section class="app-view" id="view-help" data-view="help">
  <div class="card">
    <div class="view-title">Help</div>
    <p class="view-lead" style="margin:0">
      Three lenses on the same system: <strong>what we name</strong> (taxonomy),
      <strong>how we plug into a product</strong> (harness), and
      <strong>how we dedicate agents / LLM skills</strong> so discovery stays rigorous
      and hooked into the monorepo.
    </p>
    <p class="muted" style="margin:.65rem 0 0; font-size:.88rem">
      Core nouns: <strong>Script</strong> · <strong>Turn</strong> · <strong>Driver</strong> ·
      <strong>Observation</strong> · <strong>Invariant</strong>.
      Scenario = flexible description of twists (precursor to Script). See docs/SPEC.md.
    </p>
  </div>

  <!-- 1. Taxonomy -->
  <details class="help-block" open>
    <summary style="cursor:pointer; font-weight:700; font-size:.95rem">
      1 · Working taxonomy (not FMEA reinvention)
    </summary>
    <p class="muted" style="margin:.5rem 0">
      Small layered map so discovery, classification, and validation stay consistent.
      <em>Not</em> a full FMEA product — only enough structure to connect failure laws,
      incidents, trajectories, executable tests, and evidence.
    </p>
    <table class="muted" style="width:100%; border-collapse:collapse; font-size:.85rem; margin:.5rem 0">
      <thead>
        <tr style="text-align:left; border-bottom:1px solid #d4d4d8">
          <th style="padding:.3rem .4rem">Layer</th>
          <th style="padding:.3rem .4rem">What it is</th>
          <th style="padding:.3rem .4rem">Example</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Failure mode</strong><br/><span class="mono">id / slug</span></td>
          <td style="padding:.4rem">Named class of prohibited/incorrect behavior in CAQ-FM /
            <span class="mono">registry.yaml</span>. Slug = unique id for the <em>class</em>, not one occurrence.</td>
          <td style="padding:.4rem" class="mono">owner_steal, hollow_open, draft_improve_to_ir</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Incident</strong></td>
          <td style="padding:.4rem">One observed production, soak, eval, or test occurrence of a mode.
            Many incidents → one mode.</td>
          <td style="padding:.4rem">conv_1732aa88 · open improve stole to IR</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Candidate scenario</strong></td>
          <td style="padding:.4rem">One authored multi-turn trajectory that can expose or stress a mode.
            Inventory rows are trajectories, not modes.</td>
          <td style="padding:.4rem" class="mono">invent_…_glossary_concept · residual…</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Script / sealed pattern</strong></td>
          <td style="padding:.4rem">CI-runnable form (setup, turns, asserts). Registry
            <span class="mono">portable_seed</span> → <span class="mono">patterns/&lt;seed&gt;/</span>.</td>
          <td style="padding:.4rem" class="mono">patterns/owner_steal_mid_continue/</td>
        </tr>
        <tr>
          <td style="padding:.4rem; vertical-align:top"><strong>Execution evidence</strong></td>
          <td style="padding:.4rem">Trace, assertions, artifacts, verdict from a run —
            proof the law held or broke under that trajectory.</td>
          <td style="padding:.4rem">evidence/…/latest.json · findings tables</td>
        </tr>
      </tbody>
    </table>
    <p class="muted" style="margin:.65rem 0 .35rem; font-size:.85rem"><strong>Discovery workflow</strong></p>
    <p class="muted" style="margin:0; font-size:.85rem">
      <strong>Invent</strong> surface × act × stealer ·
      <strong>Expand</strong> sole×foreign · matrix · residual ·
      Maturation: <strong>Open trajectory → Candidate scenario → Sealed pattern → Execution evidence</strong>
    </p>
    <p class="muted" style="margin:.65rem 0 0; font-size:.85rem">
      <strong>Guardrails:</strong> mode slug ≠ incident id ≠ scenario id.
      Script = runnable artifact. Proof = evidence + verdict (+ session review).
    </p>
  </details>

  <!-- 2. Harness plugs -->
  <details class="help-block" open>
    <summary style="cursor:pointer; font-weight:700; font-size:.95rem">
      2 · Harness plugs (pedantic; for seasoned testers)
    </summary>
    <p class="muted" style="margin:.5rem 0; font-size:.85rem">
      Conjecture is a <strong>test harness</strong>: it runs multi-turn scripts and must drive
      <em>some</em> product while staying product-agnostic. Everyday speech calls every interface
      an “API.” We split names so <strong>who calls whom</strong> is clear.
    </p>
    <pre class="muted" style="margin:.5rem 0; font-size:.72rem; background:#f4f4f5; color:#18181b; padding:.65rem; border-radius:.4rem; overflow:auto">YOU / CI / this console
       │  (1) How you invoke Conjecture  →  CLI · run_script() · this UI
       ▼
  ┌─────────────┐
  │  Conjecture │  testing tool
  └──────┬──────┘
         │  (2) How Conjecture invokes the product
         │      standardized plugin: observe_turn → Observation
         ▼
  ┌─────────────┐
  │ Adapter /   │  product-specific glue (implements the plugin)
  │ Driver      │
  └──────┬──────┘
         │  (3) How the product is actually called
         ▼
  ┌─────────────┐
  │ Product API │  chat / SSE / session / ledger (Bot0, or a third party)
  └─────────────┘</pre>
    <table class="muted" style="width:100%; border-collapse:collapse; font-size:.85rem; margin:.5rem 0">
      <thead>
        <tr style="text-align:left; border-bottom:1px solid #d4d4d8">
          <th style="padding:.3rem .4rem">Term</th>
          <th style="padding:.3rem .4rem">Meaning here</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem; vertical-align:top"><strong>Contract</strong></td>
          <td style="padding:.35rem .4rem">Shared test language: Script · Turn · Observation (owner · pins) ·
            invariants · failure-mode slug · PASS healthy / FAIL planted.</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem; vertical-align:top"><strong>Plugin interface (SPI)</strong></td>
          <td style="padding:.35rem .4rem">Plug shape <em>Conjecture defines</em> and <em>calls</em>.
            Hosts implement <span class="mono">ControlPlaneAdapter</span>
            (<span class="mono">apply_effect</span> · <span class="mono">observe_turn</span>).</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem; vertical-align:top"><strong>Adapter / Driver</strong></td>
          <td style="padding:.35rem .4rem">One concrete plugin for one product.
            Portable: <span class="mono">GeometryHoldAdapter</span> (stub),
            <span class="mono">MiniAppAdapter</span>. Host products supply their own
            HTTP/driver via <span class="mono">CONJECTURE_HOST_RUNNER</span>.</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem; vertical-align:top"><strong>Product API</strong></td>
          <td style="padding:.35rem .4rem">How clients call the chatbot (auth, chat, SSE, control). Adapter uses these —
            not the same arrow as “how you start Conjecture.”</td>
        </tr>
        <tr>
          <td style="padding:.35rem .4rem; vertical-align:top"><strong>Hook</strong></td>
          <td style="padding:.35rem .4rem">Step inside the Adapter: arrange · act · wait · observe · evidence.
            Multi-turn E2E = sequence of hooks.</td>
        </tr>
      </tbody>
    </table>
    <p class="muted" style="margin:.5rem 0 0; font-size:.85rem">
      <strong>SPI ≠ product API:</strong> product API = callers come to the chatbot;
      SPI = Conjecture calls <em>your</em> Adapter and gets owner · pins · outcome.
      That is what keeps the harness product-agnostic. Host E2E uses product HTTP only
      (no harness SQL). Host identity is env-only
      (<span class="mono">CONJECTURE_HOST_EMAIL</span> / <span class="mono">BASE_URL</span> /
      <span class="mono">PASSWORD</span>).
    </p>
  </details>

  <!-- 3. Agentic architecture / pipeline -->
  <details class="help-block" open>
    <summary style="cursor:pointer; font-weight:700; font-size:.95rem">
      3 · Agentic architecture — author · runner · session reviewer · fix backlog
    </summary>
    <p class="muted" style="margin:.5rem 0; font-size:.85rem">
      Conjecture is a <strong>portable pipeline</strong>. Host products (Bot0 is one client)
      wire identity, adapters, and labels via <strong>environment variables</strong> —
      nothing product-specific is baked into the package defaults.
      Skills stay split so discovery is rigorous and hooked into <em>your</em> monorepo.
    </p>
    <pre class="muted" style="margin:.5rem 0; font-size:.72rem; background:#f4f4f5; color:#18181b; padding:.65rem; border-radius:.4rem; overflow:auto">1 AUTHOR (LLM skill)     invent / expand scenarios
   provider from CONJECTURE_INVENT_LLM_*   →  code laws + physics
              │
              ▼  candidate YAML
2 RUNNER (Python only)   execute Act · score envelopes
   GeometryHoldAdapter or Host runner (CONJECTURE_HOST_RUNNER)
              │  evidence + conversation_id
              ▼
3 SESSION REVIEWER       verdict on what just happened
   monorepo coding agent (label: CONJECTURE_SESSION_AGENT_LABEL)
   mode: CONJECTURE_FINDINGS_REVIEWER=session (default)
   classifies: conjecture_caught | product_bug | rate_limit | infra
              │  suggested_fixes[]
              ▼
4 VERDICT (backlog)      product_bug → backlog_fix
   same session can implement seals in-tree</pre>
    <table class="muted" style="width:100%; border-collapse:collapse; font-size:.85rem; margin:.5rem 0">
      <thead>
        <tr style="text-align:left; border-bottom:1px solid #d4d4d8">
          <th style="padding:.3rem .4rem">Skill</th>
          <th style="padding:.3rem .4rem">Who</th>
          <th style="padding:.3rem .4rem">Owns</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Author</strong></td>
          <td style="padding:.4rem">Invent LLM (any OpenAI-compatible endpoint)</td>
          <td style="padding:.4rem">Propose scenarios / geometry. Code backs laws + physics.
            Env: <span class="mono">CONJECTURE_INVENT_LLM_BASE_URL</span> ·
            <span class="mono">_MODEL</span> · <span class="mono">_API_KEY</span>
            (or <span class="mono">OPENAI_API_KEY</span> fallback).</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Runner</strong></td>
          <td style="padding:.4rem">Python — no NL “meaning”</td>
          <td style="padding:.4rem">Drive stub or product Host adapter, evaluate invariants, write evidence.
            Soft PASS ≠ good product flow.
            Host: <span class="mono">CONJECTURE_HOST_RUNNER</span> +
            <span class="mono">CONJECTURE_HOST_EMAIL</span> /
            <span class="mono">_PASSWORD</span> / <span class="mono">_BASE_URL</span>.</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.4rem; vertical-align:top"><strong>Session reviewer</strong></td>
          <td style="padding:.4rem">Monorepo coding agent<br/>
            <span class="muted">label now: <strong>__SESSION_AGENT_LABEL__</strong></span></td>
          <td style="padding:.4rem">Read <span class="mono">conversation_id</span>, ledger, code paths.
            Full findings tables + <strong>suggested fixes</strong>.
            Mode: <span class="mono">CONJECTURE_FINDINGS_REVIEWER=session</span> (default).
            Display name: <span class="mono">CONJECTURE_SESSION_AGENT_LABEL</span>
            (default <em>session coding agent</em>).</td>
        </tr>
        <tr>
          <td style="padding:.4rem; vertical-align:top"><strong>Fix backlog</strong></td>
          <td style="padding:.4rem">Human + session agent</td>
          <td style="padding:.4rem"><span class="mono">product_bug</span> stays on
            <strong>Verdict</strong> (backlog store). Same session seals contracts + ratchets.
            Close with <span class="mono">close_with_patch</span> after command <strong>fix</strong>.</td>
        </tr>
      </tbody>
    </table>
    <p class="muted" style="margin:.65rem 0 .35rem; font-size:.85rem"><strong>Env map (portable — set in host shell / .env, never commit secrets)</strong></p>
    <table class="muted" style="width:100%; border-collapse:collapse; font-size:.8rem; margin:.35rem 0">
      <thead>
        <tr style="text-align:left; border-bottom:1px solid #d4d4d8">
          <th style="padding:.3rem .4rem">Concern</th>
          <th style="padding:.3rem .4rem">Environment variables</th>
        </tr>
      </thead>
      <tbody>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem">Invent / author LLM</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_INVENT_LLM_*</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem">Findings mode</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_FINDINGS_REVIEWER=session|deterministic|openai</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem">Session agent display label</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_SESSION_AGENT_LABEL</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem">Host product account + API</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_HOST_EMAIL · _PASSWORD · _BASE_URL · _RUNNER</td>
        </tr>
        <tr style="border-bottom:1px solid #e4e4e7">
          <td style="padding:.35rem .4rem">Host rate-limit knobs (Admin card)</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_HOST_LIMITS_PROVIDER · _LIMITS_JSON</td>
        </tr>
        <tr>
          <td style="padding:.35rem .4rem">Candidates / backlog dirs</td>
          <td style="padding:.35rem .4rem" class="mono">CONJECTURE_CANDIDATES_DIR · CONJECTURE_BACKLOG_DIR</td>
        </tr>
      </tbody>
    </table>
    <p class="muted" style="margin:.65rem 0 .35rem; font-size:.85rem"><strong>Why dedicate skills?</strong></p>
    <ul class="muted" style="margin:0; font-size:.85rem">
      <li><strong>Author</strong> invents coverage without writing product routing.</li>
      <li><strong>Runner</strong> is deterministic Act — no fake “understanding.”</li>
      <li><strong>Reviewer</strong> has monorepo context so “invariants passed but intent failed”
        becomes <span class="mono">product_bug</span>, not silence.</li>
      <li><strong>Verdict</strong> (backlog) prevents related product issues from being ignored.</li>
    </ul>
    <p class="muted" style="margin:.65rem 0 .35rem; font-size:.85rem"><strong>How the session agent is triggered</strong></p>
    <p class="muted" style="margin:0; font-size:.85rem">
      The console cannot auto-wake your IDE chat. After a run, items land in the host backlog dir.
      In <strong>this</strong> monorepo coding session (label: <strong>__SESSION_AGENT_LABEL__</strong>):
    </p>
    <ol class="muted" style="margin:.35rem 0 0; padding-left:1.25rem; font-size:.85rem">
      <li><strong>review conjecture backlog</strong> — develop findings, classify,
        <span class="mono">product_bug</span> → open <span class="mono">backlog_fix</span>.</li>
      <li><strong>fix</strong> — implement seals from <span class="mono">suggested_fixes</span>;
        open items are <strong>closed</strong>; the <strong>patch is documented on the closed item</strong>
        (summary, files, commits, tests).</li>
    </ol>
    <p class="muted" style="margin:.65rem 0 0; font-size:.85rem">
      Protocol: <span class="mono">prompts/session_reviewer.md</span>
      · host process doc (if any) under the product monorepo
      · console tabs <strong>Candidates</strong> · <strong>Runner</strong> · <strong>Verdict</strong> · <strong>Admin</strong>.
    </p>
  </details>

  <div class="card">
    <strong>Contributor first code</strong>
    <pre id="snippet">from conjecture_behaviour_runner import (
    ConjectureScript, DialogueTurn, InvariantSpec, CognitionPin,
    run_script, LlmMode,
)
from conjecture_behaviour_runner.path_faithful import MiniAppAdapter, MiniChatApp

script = ConjectureScript(
    script_id="demo",
    description="continue keeps owner and pin",
    conversation_id="conv_1",
    turns=[
        DialogueTurn(
            user_text="cost out the onboarding workflow",
            pin=CognitionPin(task_intent="new_task", read_kind="cost_out"),
            invariants=[
                InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                InvariantSpec(kind="pin_present", expected="workflow_id"),
            ],
        ),
        DialogueTurn(
            user_text="make the volume 10k",
            pin=CognitionPin(task_intent="continue"),
            invariants=[
                InvariantSpec(kind="exclusive_owner", expected="cost_out"),
                InvariantSpec(kind="pin_equals",
                              expected={"key": "workflow_id", "value": "wf_1"}),
            ],
        ),
    ],
)
result = run_script(script, adapter=MiniAppAdapter(MiniChatApp()), llm_mode=LlmMode.STUB)
assert result.passed</pre>
  </div>
  </section>
</main>
<script>
/* ---- App shell: top-level views ---- */
function showAppView(view) {
  const v = view || 'candidates';
  document.querySelectorAll('.app-view').forEach(el => {
    el.classList.toggle('active', el.getAttribute('data-view') === v);
  });
  document.querySelectorAll('#appNav button[data-view]').forEach(btn => {
    btn.classList.toggle('active', btn.getAttribute('data-view') === v);
  });
  window._appView = v;
  if (v === 'run') updateRunSelectedHint();
  if (v === 'backlog') loadBacklog();
  if (v === 'admin') loadAdminStatus();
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
        + '<span class="badge ' + (st === 'closed' ? 'pass' : (st === 'backlog_fix' ? 'fail' : 'partial')) + '">'
        + escapeHtml(st) + '</span>'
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
    if (v === 'candidates') location.hash = '#/candidates';
    else if (v === 'run') location.hash = '#/run';
    else if (v === 'backlog') location.hash = '#/verdict';
    else if (v === 'admin' || v === 'cleanup') location.hash = '#/admin';
    else if (v === 'demo') location.hash = '#/demo';
    else if (v === 'help') location.hash = '#/help';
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
      || 'Host product abuse controls (why empty shells / 429s)';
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
        ['Chat / turn API', escapeHtml(limFlat.chat || limFlat.bot0_chat || '')],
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

async function api(path) {
  const r = await fetch(path, { method: 'POST' });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
function badge(el, ok) {
  el.textContent = ok ? 'PASS' : 'FAIL';
  el.className = 'badge ' + (ok ? 'pass' : 'fail');
}
function renderPlanned(story) {
  document.getElementById('storyTitle').textContent = story.title || 'Story';
  document.getElementById('storyWhy').textContent = story.why || '';
  document.getElementById('storyPlot').innerHTML = '<strong>The story:</strong> ' + (story.plot || '');
  document.getElementById('storyGreen').innerHTML = '<strong>Green means:</strong> ' + (story.what_green_means || '');
  const box = document.getElementById('plannedTurns');
  box.innerHTML = (story.turns || []).map(t => `
    <div class="turn">
      <div class="mono">t${t.index}</div>
      <div>${t.story || ''}</div>
      <div class="muted">User: “${t.user_says || ''}”</div>
      <ul>${(t.must_hold || []).map(m => `<li>${m}</li>`).join('')}</ul>
    </div>`).join('');
}
function renderResult(data) {
  const card = document.getElementById('resultCard');
  card.style.display = 'block';
  badge(document.getElementById('resultBadge'), !!data.passed);
  document.getElementById('resultMeta').textContent =
    (data.script_id || '') + (data.bug ? ' · bug=' + data.bug : '');
  const turns = data.turns || [];
  document.getElementById('resultTurns').innerHTML = turns.map(t => `
    <div class="turn ${t.passed ? 'ok' : 'bad'}">
      <div class="row">
        <span class="mono">turn ${t.index}</span>
        <span class="badge ${t.passed ? 'pass' : 'fail'}">${t.passed ? 'PASS' : 'FAIL'}</span>
      </div>
      <div>${t.story || ''}</div>
      <div class="muted">User: “${t.user_text || ''}”</div>
      <div class="grid2" style="margin-top:.5rem">
        <div>
          <div class="muted"><strong>Must hold</strong></div>
          <ul>${(t.must_hold || []).map(m => `<li>${m}</li>`).join('') || '<li>—</li>'}</ul>
        </div>
        <div>
          <div class="muted"><strong>Measured</strong></div>
          <div class="mono">owner=${t.exclusive_owner ?? '—'} · kind=${t.active_kind ?? '—'}</div>
          <div class="mono">pins=${JSON.stringify(t.pins || {})}</div>
          ${(t.failures || []).map(f => `<div style="color:#b91c1c">${f}</div>`).join('')}
        </div>
      </div>
    </div>`).join('');
}
function renderProve(data) {
  document.getElementById('proveCard').style.display = 'block';
  badge(document.getElementById('proveBadge'), !!data.helpful);
  const items = [
    ['clean_passes', 'Healthy PASS'],
    ['owner_steal_caught', 'Owner steal → FAIL'],
    ['drop_pin_caught', 'Drop pin → FAIL'],
    ['illegal_restart_caught', 'Illegal restart → FAIL'],
  ];
  document.getElementById('proveGrid').innerHTML = items.map(([k, label]) => `
    <div class="turn ${data[k] ? 'ok' : 'bad'}">
      <div class="muted">${label}</div>
      <span class="badge ${data[k] ? 'pass' : 'fail'}">${data[k] ? 'yes' : 'no'}</span>
    </div>`).join('');
  if (data.details && data.details.clean) renderResult(data.details.clean);
}
async function loadStory() {
  const r = await fetch('/api/story');
  renderPlanned(await r.json());
}
document.getElementById('btnHealthy').onclick = async () => {
  const st = document.getElementById('status');
  const b1 = document.getElementById('btnHealthy');
  const b2 = document.getElementById('btnProve');
  b1.disabled = b2.disabled = true; st.textContent = 'running…';
  try {
    const data = await api('/api/run-healthy');
    renderResult(data);
    document.getElementById('proveCard').style.display = 'none';
    st.textContent = data.passed ? 'healthy PASS' : 'healthy FAIL';
  } catch (e) { st.textContent = String(e); }
  finally { b1.disabled = b2.disabled = false; }
};
document.getElementById('btnProve').onclick = async () => {
  const st = document.getElementById('status');
  const b1 = document.getElementById('btnHealthy');
  const b2 = document.getElementById('btnProve');
  b1.disabled = b2.disabled = true; st.textContent = 'proving…';
  try {
    const data = await api('/api/prove-bugs');
    renderProve(data);
    st.textContent = data.helpful ? 'prove-bugs helpful' : 'prove-bugs unexpected';
  } catch (e) { st.textContent = String(e); }
  finally { b1.disabled = b2.disabled = false; }
};
function sealBadge(s) {
  if (s === 'open') return 'open';
  if (s === 'partial') return 'partial';
  return 'reg';
}
function escapeHtml(s) {
  return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function parseHash() {
  // #/candidates | #/run | #/verdict|#/backlog | #/admin | #/demo | #/help
  // #/candidate/<id>[/trajectory|scenario|script|evidence]
  // #/cleanup → admin (alias)
  const h = (location.hash || '').replace(/^#/, '');
  const parts = h.split('/').filter(Boolean);
  if (parts[0] === 'candidate' && parts[1]) {
    return {
      view: 'candidates',
      id: decodeURIComponent(parts[1]),
      tab: parts[2] || 'trajectory',
    };
  }
  const views = ['candidates', 'run', 'runner', 'backlog', 'verdict', 'admin', 'cleanup', 'demo', 'help'];
  if (parts[0] && views.includes(parts[0])) {
    let v = parts[0];
    if (v === 'cleanup') v = 'admin';
    if (v === 'verdict') v = 'backlog';  // Verdict tab = backlog store
    if (v === 'runner') v = 'run';      // Runner tab id remains "run"
    return { view: v, id: null, tab: 'trajectory' };
  }
  return { view: 'candidates', id: null, tab: 'trajectory' };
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
  // Incident-shaped turn table (conv_1732aa88 report form)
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
async function runCleanup(dryRun) {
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
document.getElementById('btnCleanupPreview').onclick = () => runCleanup(true);
document.getElementById('btnCleanupRun').onclick = () => runCleanup(false);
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
  const { view, id, tab } = parseHash();
  if (id) {
    openCandidate(id, tab);
    return;
  }
  showAppView(view || 'candidates');
  if ((view || 'candidates') === 'candidates') {
    document.getElementById('candDetail').style.display = 'none';
    document.getElementById('candList').style.display = 'block';
    loadCandidates();
  }
  if (view === 'run') updateRunSelectedHint();
  if (view === 'backlog') loadBacklog();
  if (view === 'admin') loadAdminStatus();
  if (view === 'demo') loadStory();
}
document.getElementById('btnCandReload').onclick = () => loadCandidates();
document.getElementById('btnAdminRefresh').onclick = () => loadAdminStatus();
const btnLog = document.getElementById('btnRunnerLogRefresh');
if (btnLog) btnLog.onclick = () => loadRunnerLog();
document.getElementById('btnBacklogRefresh').onclick = () => loadBacklog();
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
window.addEventListener('hashchange', routeFromHash);
loadHostRunnerStatus();
routeFromHash();
if ((parseHash().view || 'candidates') === 'demo') loadStory();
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
    html = html.replace("__SESSION_AGENT_LABEL__", safe)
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


def _make_handler() -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # quieter default
            if "/api/" in (args[0] if args else ""):
                super().log_message(fmt, *args)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query or "")
            # Browser tab icon (Bot0 mark reused)
            if path in ("/favicon.ico", "/favicon.svg", "/static/favicon.svg"):
                if _serve_static_file(
                    self, rel="favicon.svg", content_type="image/svg+xml"
                ):
                    return
            if path in ("/static/bot0-logo.png", "/apple-touch-icon.png"):
                if _serve_static_file(
                    self, rel="bot0-logo.png", content_type="image/png"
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
            if path == "/api/story":
                from conjecture_behaviour_runner.path_faithful import sole_continue_story

                _json_response(self, 200, sole_continue_story())
                return
            if path == "/api/host-runner":
                from conjecture_behaviour_runner.candidate_run import host_runner_status

                _json_response(self, 200, host_runner_status())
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
            parsed = urlparse(self.path)
            path = parsed.path
            qs = parse_qs(parsed.query or "")
            try:
                if path == "/api/run-healthy":
                    from conjecture_behaviour_runner.path_faithful import (
                        run_path_faithful_demo,
                    )

                    _json_response(self, 200, run_path_faithful_demo(bug=None))
                    return
                if path == "/api/prove-bugs":
                    from conjecture_behaviour_runner.path_faithful import (
                        prove_planted_bugs,
                    )

                    _json_response(self, 200, prove_planted_bugs())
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
                    # Host monorepo driver (product APIs only)
                    try:
                        from regression_suite.conjecture_bot0_http_driver import (
                            cleanup_conjecture_conversations,
                        )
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


def serve_ui(
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    """Block and serve the local Conjecture UI."""
    handler = _make_handler()
    httpd = ThreadingHTTPServer((host, port), handler)
    url = f"http://{host}:{port}/"
    print(f"Conjecture local console → {url}")
    print("  Candidate Scenarios · batch run (all / selected) · report card")
    print("  Host HTTP Driver when CONJECTURE_HOST_RUNNER or monorepo Bot0 driver is importable")
    print("Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        httpd.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="conjecture ui")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    args = p.parse_args(argv)
    serve_ui(host=args.host, port=args.port, open_browser=not args.no_browser)
    return 0
