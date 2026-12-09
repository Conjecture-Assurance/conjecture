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
    + 'LLM vector: <span class="mono">python -m ' + escapeHtml(bootValue('host_quality')) + ' daily_seek --llm --limit 8</span> '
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
