// Engineering-assurance pages of the console: posture, the four architectural domains, the body
// of knowledge, regressions and fixtures, residual risk, release readiness and integrations.
//
// The console is organised around what an engineering team wants to understand, assess, verify
// and improve, not around how Conjecture was built. These pages are lenses over the same evidence
// (the quality snapshot, scans, eval reports, inventories), not new test systems.
//
// Honesty rule: a page shows only what evidence exists. A capability with no evidence source says
// so ("not assessed", "roadmap"); nothing illustrative is drawn as a finding.
/* ---- Engineering assurance pages ---- */

// The four assurance domains. `label`, `sub` and `icon` are presentation; the key is the ontology's
// identifier and does not change with them. The `knowledge` domain is SHOWN as Grounding: "Knowledge"
// is also the name of everything the Library holds, and one word with two meanings on one screen is
// the confusion this avoids. Its entries were reviewed (12-10) and all concern source authority,
// context and hydration, reference resolution or memory, which Grounding names.
const AS_DIMS = {
  cognition: {label: 'Cognition', sub: 'Reasoning and intent', covers: 'Interpretation, reasoning, model decisions, inference and judgment.', icon: 'brain', q: 'Is probabilistic interpretation, reasoning, judgment and decision-making appropriate to the intent, context and assigned cognitive responsibility?', color: '#2563eb',
    concerns: ['Cognitive responsibilities', 'Reasoning and agent patterns', 'Model and prompt integrity',
               'Cognitive fidelity', 'Probabilistic-to-deterministic transitions', 'Progressive authority hardening']},
  knowledge: {label: 'Grounding', sub: 'Context, sources and truth', covers: 'Context, evidence, provenance, knowledge, memory and truth claims.', icon: 'db', formal: 'knowledge', q: 'Is cognition and execution grounded in correct, relevant, authoritative and sufficiently complete knowledge?', color: '#0d9488',
    concerns: ['Epistemic grounding', 'Situational grounding', 'Memory management', 'Context engineering',
               'Information integrity', 'Information lifecycle']},
  operations: {label: 'Operations', sub: 'Execution and state', covers: 'Execution, coordination, state transitions, continuity and lifecycle.', icon: 'ops', q: 'Are cognitive decisions translated into valid computational actions, consistent state transitions and intended outcomes?', color: '#52525b',
    concerns: ['Execution and orchestration', 'State and continuity', 'Coordination and concurrency',
               'Resilience and recovery', 'Transaction and side-effect integrity', 'Time, space and resource economics']},
  governance: {label: 'Governance', sub: 'Authority and control', covers: 'Authority, permissions, ownership, constraints and accountability.', icon: 'shield', q: 'Is delegated autonomy exercised within legitimate authority, supervision, access and behavioural boundaries?', color: '#7c3aed',
    concerns: ['Identity and accountability', 'Responsibility and delegated authority', 'Autonomy and discretion',
               'Supervision and escalation', 'Access and exposure', 'Behaviour and operating boundaries']},
};
const AS_GOV_QUESTIONS = [
  ['Responsibility', 'Does the agent have explicitly bounded responsibilities?'],
  ['Authority', 'Can it act outside its delegated authority?'],
  ['Autonomy', 'Does effective runtime autonomy exceed configured autonomy?'],
  ['Discretion', 'Can it decide outside its permitted decision space?'],
  ['Initiation', 'Can it start work without the required trigger?'],
  ['Delegation', 'Can it delegate authority it does not have?'],
  ['Accountability', 'Is an accountable party identifiable for every consequential action?'],
  ['Supervision', 'Are required approval gates enforced?'],
  ['Escalation', 'Does it escalate when conditions exceed its competence or authority?'],
  ['Access', 'Can it reach systems or data beyond its scope?'],
  ['Exposure', 'Are financial, operational and information exposures bounded?'],
  ['Behaviour', 'Do its cognitive and execution patterns comply with the stated constraints?'],
  ['Operating design domain', 'Does it recognise and respond when outside its defined conditions?'],
];
const AS_INTEGRATIONS = [
  ['Observability and tracing', 'MLflow · LangSmith · OpenTelemetry', 'partial', 'A model eval run can publish a summary of its report to MLflow when asked, and the report records whether it was published. The report stays the result. Tracing is not adopted.'],
  ['Model and agent evaluation', 'DeepEval', 'built', 'DeepEval grades the answer stage of content evals (faithfulness and relevancy) when a run includes that stage. Retrieval and selection are graded by code. MLflow Evaluate is not used.'],
  ['Simulation and scenario testing', 'Collinear AI · custom environments', 'roadmap', 'Not integrated. Scenario geometry runs on the built-in stub.'],
  ['Regression and integration testing', 'pytest · Playwright', 'built', 'The regression suite (scoped and full) and the headless UI driver.'],
  ['Security and vulnerability analysis', 'Semgrep · CodeQL · gitleaks · osv-scanner · Bandit · ZAP, through SARIF', 'partial', 'Conjecture runs no scanner. A project runs its own, in its CI or through its coding agent, and files the SARIF log; Conjecture maps each finding to the risks it bears on by code and measures the declared checks (Assurance Mechanisms → Risk-informed). pip-audit and npm audit write no SARIF, so a project cannot file them today; osv-scanner covers the same dependency audit in SARIF. A project may also run scanners through a host extension it declares, as this console\'s own project does.'],
  ['Identity and policy enforcement', 'OPA · SPIFFE/SPIRE', 'partial', 'Grant controls compile to Rego and are decided with OPA; workload identity is roadmap.'],
  ['Architectural and invariant assurance', 'Conjecture assessors and proof runners', 'built', 'Failure-mode registry, multi-turn proof, coverage, verdicts.'],
  ['Expert review and adjudication', 'Human experts · LLM-assisted review', 'partial', 'Verdict is built; LLM-assisted review is partial.'],
];
const AS_PROGRAMS = {authority: 'cognitive_authority', laundry: 'code_poison_laundry', antipattern: 'construction_antipattern',
  voice: 'product_voice', purity: 'purity_scoreboard', memory: 'memory_management'};
const AS_STATUS = {built: ['#047857', '#ecfdf5'], partial: ['#b45309', '#fffbeb'], roadmap: ['#52525b', '#f4f4f5']};
function asChip(text, fg, bg) {
  return '<span style="display:inline-block;font-size:.72rem;padding:.05rem .45rem;border-radius:999px;background:' + bg + ';color:' + fg + '">' + escapeHtml(text) + '</span>';
}
function asStatus(s) { const c = AS_STATUS[s] || AS_STATUS.roadmap; return asChip(s, c[0], c[1]); }
function asLife(l) {
  return l === 'sealed' ? asChip('sealed', '#047857', '#ecfdf5') : asChip(l || 'named', '#b45309', '#fffbeb');
}
function asPct(n, d) { return d ? Math.round(100 * n / d) + '%' : '—'; }
// A percentage never stands alone: it carries its numerator and denominator.
function asPctOf(n, d, unit) { return d ? Math.round(100 * n / d) + '% (' + (n || 0).toLocaleString() + ' of ' + d.toLocaleString() + ' ' + unit + ')' : 'no ' + unit; }
function asTile(label, value, sub, bad) {
  return '<div class="card" style="flex:1;min-width:10rem;margin:0"><div class="muted" style="font-size:.78rem">' + escapeHtml(label) + '</div>'
    + '<div style="font-size:1.6rem;font-weight:700;' + (bad ? 'color:#b91c1c' : '') + '">' + value + '</div>'
    + (sub ? '<div class="muted" style="font-size:.74rem">' + sub + '</div>' : '') + '</div>';
}
function asBar(sealed, partial, empty) {
  const t = sealed + partial + empty || 1;
  const seg = (n, c) => '<span style="width:' + (100 * n / t) + '%;background:' + c + '"></span>';
  return '<div style="display:flex;height:.55rem;border-radius:999px;overflow:hidden;background:#f4f4f5">'
    + seg(sealed, '#0d9488') + seg(partial, '#d97706') + seg(empty, '#ef4444') + '</div>';
}
async function asSnapshot() {
  // The snapshot describes the console's home project: another project is never shown its figures.
  const reg = await asRegistry().catch(() => null);
  if (reg && reg.home && reg.project && reg.project !== reg.home) return null;
  const snap = window._qcSnapshot || (await loadQualitySnapshot({ rebuild: false })).snapshot || null;
  if (!snap) return null;
  // An entry the registry types as something other than a failure mode (an anti-pattern, a negative
  // verification scenario) is knowledge of its own: these pages never count it as a failure mode.
  const other = new Set(((reg && reg.knowledge) || []).map(k => k.key));
  if (!other.size) return snap;
  return Object.assign({}, snap, { laws: (snap.laws || []).filter(m => !other.has(m.registry_id)),
    other_entries: (snap.laws || []).filter(m => other.has(m.registry_id)) });
}
// Who decided a classification: a person (accepted, with who and when on hover), or nobody yet (draft).
function asPlacementChip(pl) {
  if (!pl) return '';
  return pl.status === 'accepted'
    ? '<span data-placement="accepted" data-tooltip="' + escapeHtml('Decided by ' + pl.by + ' on ' + pl.date + (pl.record ? ' · ' + pl.record : '') + (pl.condition ? ' · on condition: ' + pl.condition : '')) + '">' + asChip(pl.condition ? 'accepted, on condition' : 'accepted', '#047857', '#ecfdf5') + '</span>'
    : '<span data-placement="draft" data-tooltip="Proposed, not yet decided by a person">' + asChip('draft', '#b45309', '#fffbeb') + '</span>';
}
function asEntryOf(reg, key) {
  return [...((reg && reg.failure_modes) || []), ...((reg && reg.knowledge) || [])].find(m => m.key === key) || null;
}
function asPlaced(reg, key, field) { const m = asEntryOf(reg, key); return asPlacementChip(m && (m.placement || {})[field]); }
function asDraftCount(reg, keys, field) {
  return keys.filter(k => { const m = asEntryOf(reg, k); return !(m && ((m.placement || {})[field] || {}).status === 'accepted'); }).length;
}
const AS_ENTRY_TYPE = { architectural_pattern: 'Architectural pattern', engineering_practice: 'Engineering practice', failure_mode: 'Failure mode', invariant: 'Invariant', law: 'Law', principle: 'Principle', anti_pattern: 'Anti-pattern',
  control: 'Control', threat: 'Threat', vulnerability: 'Vulnerability', exploit: 'Exploit', hazard: 'Hazard',
  accepted_behaviour: 'Accepted behaviour', negative_verification_scenario: 'Negative verification scenario',
  verification_requirement: 'Verification requirement',
  contextual_constraint: 'Contextual constraint', mitigation: 'Mitigation',
  failure_family: 'Failure family', risk: 'Risk', check: 'Check', constitution: 'Constitution rule' };
// One vocabulary of knowledge types: the keys are the ontology's concepts, the groups are the
// Knowledge tabs, in the tabs' order. Every surface that filters or counts by type reads this, so a
// type is named once and sits under the same heading everywhere.
const AS_KNOWLEDGE_GROUPS = [
  ['Principles, laws, invariants & constraints', ['principle', 'law', 'invariant', 'contextual_constraint', 'constitution']],
  ['Risks & failure modes', ['risk', 'failure_mode', 'failure_family', 'hazard', 'threat', 'vulnerability', 'exploit', 'accepted_behaviour']],
  ['Anti-patterns', ['anti_pattern']],
  ['Controls & mitigations', ['control', 'mitigation']],
  ['Verification & checks', ['verification_requirement', 'negative_verification_scenario', 'check']],
  ['Patterns & practices', ['architectural_pattern', 'engineering_practice']]];
const asTypeLabel = k => AS_ENTRY_TYPE[k] || asHumanize(k || '');
// The classification block of one entry, for the failure-mode detail card.
window.asClassification = async function (key) {
  const reg = await asRegistry(), m = asEntryOf(reg, key);
  if (!m) return '';
  const fam = (reg.categories || []).find(c => c.kind === 'family' && c.key === m.family), pl = m.placement || {};
  const dom = d => escapeHtml(d ? ((AS_DIMS[d] || {}).label || d) : '—');
  const row = (label, value, chip) => '<tr><th>' + escapeHtml(label) + '</th><td>' + value + (chip ? ' ' + chip : '') + '</td></tr>';
  const rel = [...(m.relations || []).map(r => r.type.replace(/_/g, ' ') + ' ' + r.to), ...(m.related_from || []).map(r => r.from + ' ' + r.type.replace(/_/g, ' ') + ' this')];
  // Each property at its strength: direct (violated by the failure itself), related, conditional (with its condition).
  const pr = m.properties || {}, props = [...(pr.direct || []).map(x => escapeHtml(x) + ' <span class="muted">direct</span>'),
    ...(pr.related || []).map(x => escapeHtml(x) + ' <span class="muted">related</span>'),
    ...(pr.conditional || []).map(c => escapeHtml(c.property) + ' <span class="muted">only when ' + escapeHtml(c.when) + '</span>')];
  return '<div data-testid="entry-classification" style="margin:.6rem 0"><strong>Classification</strong> <span class="muted" style="font-size:12px">draft until a person decides it</span><table class="kv">'
    + row('Type', escapeHtml(AS_ENTRY_TYPE[m.type] || m.type), asPlacementChip(pl.type))
    + row('Primary domain', dom(m.domain), asPlacementChip(pl.primary_domain))
    + row('Related domains', (m.related_domains || []).map(dom).join(', ') || '—', asPlacementChip(pl.related_domains))
    + row('Family', fam ? escapeHtml(fam.label) + ' <span class="muted">(' + escapeHtml(fam.status || 'proposed') + ' family)</span>' : '—', asPlacementChip(pl.family))
    + row('Scope', escapeHtml(m.scope ? m.scope.replace(/_/g, ' ') : 'undetermined') + ' <span class="muted">(' + escapeHtml(m.scope_basis || '') + ')</span>', asPlacementChip(pl.scope))
    + '<tr data-testid="entry-properties"><th>Properties</th><td>' + (props.join('<br>') || '—') + (pl.properties ? ' ' + asPlacementChip(pl.properties) : '') + '</td></tr>'
    + (rel.length ? row('Related', rel.map(escapeHtml).join('<br>'), '') : '') + '</table></div>';
};
function asCover(modes) {
  let s = 0, p = 0, e = 0;
  modes.forEach(m => { s += m.surface_sealed || 0; p += m.surface_partial || 0; e += m.surface_empty || 0; });
  return {s, p, e, any: s + p, cells: s + p + e};
}
/* Coverage over the failure modes only. The host's snapshot summary counts every registry entry it
   derives surfaces for, including entries the registry types as something else (an anti-pattern, a
   negative verification scenario). Every figure on these pages counts failure modes, so every
   figure is computed from the same set; the other entries are named, never silently dropped. */
function asFmCoverage(snap) {
  const laws = (snap && snap.laws) || [], other = (snap && snap.other_entries) || [];
  const sc = ((snap && snap.surface_coverage) || {}).summary || {}, surfaces = sc.surfaces || 0;
  const c = asCover(laws), o = asCover(other);
  return Object.assign(c, { modes: laws.length, surfaces, all: surfaces * laws.length, na: surfaces ? surfaces * laws.length - c.cells : null,
    other: Object.assign(o, { n: other.length, names: other.map(m => m.registry_id) }), hostEntries: sc.failure_modes });
}
function asModeName(m) {
  // The friendly name is what a reader sees; the stable id stays available on hover.
  return '<strong data-tooltip="' + escapeHtml(m.registry_id) + '">' + escapeHtml(m.failure_mode || asHumanize(m.registry_id)) + '</strong>';
}
function asHumanize(id) { const t = String(id || '').replace(/_/g, ' ').trim(); return t ? t[0].toUpperCase() + t.slice(1) : ''; }
window._asModeNames = window._asModeNames || {};
window.asModeLabel = function (id) { return window._asModeNames[id] || asHumanize(id); };
window._asPatchNote = window._asPatchNote || null;
// Engineering guidance resolved from the ACTIVE engineering context: the remediation and
// verification rules of the project's own constitution, never a fixed text of ours.
// Deferred: it reads the registry cache declared further down this script.
setTimeout(async function asLoadContextGuidance() {
  asProjectPicker();
  asCampaignPicker();
  const reg = await asRegistry().catch(() => null);
  if (!reg || !reg.available) return;
  (reg.failure_modes || []).forEach(m => { window._asModeNames[m.key] = m.name; });
  const rules = (reg.constitution || []).filter(r => r.section === 'remediation' || r.section === 'verification');
  if (!rules.length) return;
  const src = Array.from(new Set(rules.map(r => r.source))).join(', ');
  window._asPatchNote = 'From ' + src + ': ' + rules.map(r => asHumanize(r.key)).join(' · ');
  document.querySelectorAll('[data-as-mode]').forEach(e => { e.textContent = window.asModeLabel(e.getAttribute('data-as-mode')); });
}, 0);
function asNoData(box, msg) { box.innerHTML = '<div class="card"><p class="muted">' + escapeHtml(msg) + '</p></div>'; }

/* Posture by lens. Every number on the page belongs to a lens, and a lens with no data says it is
   not assessed and why: no figure reads as the completeness of the whole system. The first five
   lenses discover; risk allocation works downstream of them; the last two rows are the agentic
   complications that no failure-mode count can show. */
const AS_LENS_STATE = { measured: ['Measured', '#047857', '#ecfdf5'], partial: ['Partly measured', '#b45309', '#fffbeb'],
  declared: ['Declared only', '#1d4ed8', '#eff6ff'], none: ['Not assessed', '#52525b', '#f4f4f5'] };
// A lens measured by the project's declared checks (conjecture.yaml checks:), read from what is on record.
function asLensDeclared(lens) { const a = window._asAssessment; return !!(a && a.lenses && a.lenses[lens] && a.lenses[lens].covered); }
// Coverage (applicable checks with a binding) and what is established (their evidence holds) are
// two figures, never one. Undetermined and disputed checks stay in the count: missing context is
// never a reason for a better score.
function asLensChecksText(lens) {
  const l = window._asAssessment.lenses[lens];
  return l.established + ' of ' + l.total + ' applicable checks established · ' + l.covered + ' covered by a binding'
    + (l.undetermined ? ' · ' + l.undetermined + ' undetermined' : '') + (l.disputed ? ' · ' + l.disputed + ' disputed' : '')
    + ' · ' + [['failing', 'failing'], ['stale', 'stale'], ['insufficient', 'insufficient evidence'], ['not_run', 'not run'], ['awaiting_review', 'awaiting review']].filter(x => l[x[0]]).map(x => l[x[0]] + ' ' + x[1]).join(' · ');
}
// Why there is no snapshot. The snapshot is measured for the console's home project only, so another
// project is told that, with what it does declare, rather than that something could not be read.
function asNoSnapshot(reg) {
  const other = reg && reg.home && reg.project && reg.project !== reg.home;
  if (!other) return 'No assurance snapshot could be read.';
  const n = ((reg && reg.failure_modes) || []).length;
  return (n ? n + ' failure mode' + (n === 1 ? ' is' : 's are') + ' declared; ' : 'No failure mode is declared; ')
    + 'proof per failure mode is measured for the console\u2019s home project only, not yet for this one.';
}

function asLensRows(snap, reg, ev, sec) {
  const laws = (snap && snap.laws) || [], sc = ((snap && snap.surface_coverage) || {}).summary || {};
  const regOk = !!reg && reg.available !== false;
  const rules = (regOk && reg.constitution) || [], bounds = (regOk && (reg.profile || {}).boundaries) || [];
  const rst = {}; rules.forEach(r => { const k = asRuleStatus(r, ev); rst[k] = (rst[k] || 0) + 1; });
  const board = (snap && Array.isArray(snap.package_path_board)) ? snap.package_path_board : null;
  const high = sec && sec.summary ? (sec.summary.high || 0) : null;
  const notRecorded = what => 'Conjecture does not record ' + what + ' yet, so none is declared.';
  const sealedN = laws.filter(m => m.lifecycle === 'sealed').length, fc = asFmCoverage(snap);
  return [
    ['functional', 'Functional', 'How could intended functionality fail?', laws.length ? 'measured' : 'none',
      laws.length ? laws.length + ' failure modes · ' + sealedN + ' lifecycle-sealed · ' + asNum(fc.any) + ' of ' + asNum(fc.cells) + ' places they apply have proof, full or partial'
        : snap ? 'No failure mode is declared.' : asNoSnapshot(reg), '#/laws'],
    ['architectural', 'Architectural', 'How could architectural integrity be violated?', rules.length ? 'measured' : 'none',
      rules.length ? rules.length + ' rules · ' + Object.keys(AS_RULE_CHIP).filter(k => rst[k]).map(k => rst[k] + ' ' + AS_RULE_CHIP[k][0]).join(' · ')
        + (ev && ev.run ? '' : ' · no complete full regression run is recorded, so none is shown as evidenced')
        : regOk ? 'No rule is declared in the constitution.' : 'The project registry could not be read.', '#/engineering-context'],
    asLensDeclared('security') ? ['security', 'Security', 'How could the system be compromised or abused?', 'measured', asLensChecksText('security')
      + (high === null ? '' : ' · latest scan ' + escapeHtml((sec.created_at || '').slice(0, 10)) + ': ' + high + ' open high-severity'), '#/risk-assessment'] :
    ['security', 'Security', 'How could the system be compromised or abused?', high === null ? 'none' : 'partial',
      (high === null ? 'No security scan is recorded. ' : high + ' open high-severity scan ' + (high === 1 ? 'candidate' : 'candidates') + ' (scan ' + escapeHtml((sec.created_at || '').slice(0, 10)) + '). ')
        + 'Conjecture does not record threat models, attack surfaces or linguistic attack techniques yet.', '#/security'],
    ['safety', 'Safety', 'Under what conditions could harm occur?', asLensDeclared('safety') ? 'measured' : 'none', asLensDeclared('safety') ? asLensChecksText('safety') : notRecorded('hazards, unsafe conditions or harm scenarios'), '#/risk-assessment'],
    ['reliability', 'Reliability', 'How could dependable operation deteriorate?', asLensDeclared('reliability') ? 'measured' : 'none', asLensDeclared('reliability') ? asLensChecksText('reliability') : notRecorded('an operating envelope or operating conditions'), '#/risk-assessment'],
    ['performance_efficiency', 'Performance efficiency', 'Does the system fulfil its responsibilities within acceptable time and resource budgets?', asLensDeclared('performance_efficiency') ? 'measured' : 'none', asLensDeclared('performance_efficiency') ? asLensChecksText('performance_efficiency') : notRecorded('response-time or resource budgets'), '#/risk-assessment'],
    ['risk', 'Risk allocation', 'Downstream of the lenses: where is assurance deepest, and which residual risk is accepted, and why?', 'none',
      notRecorded('risks or a per-surface assurance priority') + ' No verdict records accepting a residual risk.', '', 'Risk'],
    ['intent', 'Intent-relative behaviour', 'Where is an outcome wrong only against what the user wanted?', 'none',
      (bounds.length ? '' : 'No boundary is declared. ')
        + 'Conjecture does not record clarification, blast-radius or human-checkpoint policies yet.', '#/system-map', 'Boundary kind'],
    ['trajectory', 'Trajectory-level behaviour', 'Where can failure accumulate across steps of a conversation or workflow?', board && board.length ? 'declared' : 'none',
      (board && board.length ? 'Their run results are not read here. '
        : board ? 'No multi-turn script is declared. ' : 'The host reports no multi-turn scripts. ')
        + 'Conjecture does not record cumulative resource or accounting monitors, or workflow-level assertions, yet.', '', 'Observation scope'],
  ];
}
/* Posture, laid out for reading: the standing first, then each lens, the landscape of
   lenses × domains, the depth of the functional lens, the work it leaves, and the other axes. Every
   figure counts the same failure modes (asFmCoverage) and says what is not assessed. */
const AS_LENS_ICON = { functional: '▦', architectural: '⌬', security: '◆', safety: '⚠', reliability: '∿', risk: '⚖', intent: '◎', trajectory: '⋯' };
const AS_STATE_BAR = { measured: '#0d9488', partial: '#d97706', declared: '#2563eb', none: '#e4e4e7' };
const asNum = n => (n || 0).toLocaleString();
function asDonut(pct, color, testid) {
  const r = 52, c = 2 * Math.PI * r, f = Math.max(0, Math.min(100, pct || 0)) / 100;
  return '<svg data-testid="' + testid + '" viewBox="0 0 128 128" width="128" height="128" role="img" aria-label="' + Math.round(pct || 0) + '%">'
    + '<circle cx="64" cy="64" r="' + r + '" fill="none" stroke="#f4f4f5" stroke-width="12"/>'
    + '<circle cx="64" cy="64" r="' + r + '" fill="none" stroke="' + color + '" stroke-width="12" stroke-linecap="round" stroke-dasharray="' + (c * f) + ' ' + c + '" transform="rotate(-90 64 64)"/>'
    + '<text x="64" y="72" text-anchor="middle" font-size="26" font-weight="700" fill="#202124">' + Math.round(pct || 0) + '%</text></svg>';
}
function asHBar(n, max, color) {
  return '<div style="height:.45rem;border-radius:999px;background:#f4f4f5;overflow:hidden;margin-top:.25rem"><div style="height:100%;width:' + (max ? 100 * n / max : 0) + '%;background:' + color + '"></div></div>';
}
const asCardHead = (title, right, tip) => '<div class="row" style="justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap;margin-bottom:.5rem"><strong style="font-size:14px">' + title + (tip ? asTip(tip) : '') + '</strong>'
  + (right ? '<span class="muted" style="font-size:12px">' + right + '</span>' : '') + '</div>';

// Two routes can ask for the page at once (a hash change and the shell's first show); they share one
// render, so the page is not replaced under a click that is already on it.
let _asPostureRun = null;
// The standing posture's card (§3): what it is evaluated against, then the three counts. With no
// baseline, or one that cannot be read back, it says it is provisional; never presented as accepted.
function asStandingCard(st) {
  if (!st || !st.ok) return '<div class="card" data-testid="standing-posture"><div class="muted" style="font-size:13px">The standing posture could not be read.</div></div>';
  const cx = st.context || {}, a = st.assurance || {}, e = st.evidence || {};
  const short = r => r ? '<span class="mono">' + escapeHtml(r.slice(0, 7)) + '</span>' : 'no commit';
  const prov = cx.basis === 'provisional';
  const fig = (l, v, c, t) => '<div data-testid="standing-' + t + '"><div class="muted" style="font-size:12px">' + l + '</div><div style="font-size:26px;font-weight:700;color:' + c + '">' + v + '</div></div>';
  let h = '<div class="card" data-testid="standing-posture"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap">'
    + '<div><strong style="font-size:16px">Standing posture</strong><div class="muted" data-testid="standing-identity" style="font-size:12px;margin-top:.15rem">'
    + (prov && cx.baseline_version == null ? 'Provisional · current declaration · not established' : prov ? 'Provisional · current declaration' : 'Baseline v' + cx.baseline_version)
    + ' · target commit ' + short(cx.target_revision) + ' · project policy</div></div>'
    + (prov ? asChip('provisional', '#b45309', '#fffbeb') : cx.declaration_changed ? asChip('declaration changed', '#b45309', '#fffbeb') : asChip('accepted baseline', '#047857', '#ecfdf5')) + '</div>'
    + '<div style="display:grid;grid-template-columns:repeat(3,minmax(8rem,1fr));gap:.5rem;margin-top:.6rem">'
    + fig('Established', a.established || 0, '#047857', 'established') + fig('Failed', a.failed || 0, a.failed ? '#b91c1c' : 'inherit', 'failed') + fig('Unproven', a.unproven || 0, 'inherit', 'unproven') + '</div>'
    + '<div class="muted" style="font-size:12px;margin-top:.2rem">' + (e.eligible || 0) + ' of ' + (e.required || 0) + ' obligations with eligible evidence · ' + (e.outstanding || 0) + ' outstanding</div>';
  if (cx.declaration_changed && !prov) h += '<div data-testid="standing-declaration-changed" style="margin-top:.6rem;padding:.55rem .75rem;border:1px solid #e4e4e7;border-radius:.6rem;font-size:13px">'
    + '<strong>Project declaration has changed.</strong> Standing posture continues to be evaluated against accepted Baseline v' + cx.baseline_version + '. Unaccepted changes are not included. <a href="#/baseline" style="color:inherit">Review the change</a></div>';
  if (prov) h += '<div data-testid="standing-provisional" style="margin-top:.6rem;font-size:13px">' + escapeHtml(cx.reason || '') + ' <a href="#/baseline" style="color:inherit">' + (cx.baseline_version == null ? 'Accept the baseline' : 'Review the change') + '</a></div>';
  // No check bound: every figure is 0 because nothing can prove anything yet, not because the system failed.
  if (!st.checks && (e.required || 0) > 0) h += '<div data-testid="posture-no-checks" style="margin-top:.5rem;padding:.55rem .75rem;border:1px solid #e4e4e7;border-radius:.6rem;font-size:13px">'
    + '<strong>No check is bound yet, so nothing can be established.</strong> Unproven means no evidence, not failure. Bind the recommended checks to the project’s own tests, scans or reviews: <a href="#/risk-assessment" style="color:inherit">Risk-informed assessment</a> lists them, or ask your coding agent to propose the bindings (the <span class="mono">conjecture-adopt</span> skill).</div>';
  return h + '<div class="muted" style="font-size:12px;margin-top:.5rem">Each campaign evaluates its own scope and rules with the same evaluator, in its workspace. <a href="#/campaigns" style="color:inherit">Campaigns</a></div></div>';
}
function asCampaignStandingComparison(cd, standing) {
  if (!standing || !standing.ok) return '<p class="muted">Project Posture is unavailable.</p>';
  const campaign = cd.obligations, base = standing.context || {};
  const states = ob => {
    const failed = new Set(ob.assurance.failed_keys || []), unproven = new Set(ob.assurance.unproven_keys || []);
    return new Map((ob.included_items || []).map(x => [x.key, { name: x.name,
      result: failed.has(x.key) ? 'Failed' : unproven.has(x.key) ? 'Unproven' : 'Established' }]));
  };
  const before = states(standing), after = states(campaign);
  const shared = [...after.keys()].filter(key => before.has(key));
  const added = [...after.keys()].filter(key => !before.has(key));
  const outside = [...before.keys()].filter(key => !after.has(key));
  const changed = shared.filter(key => before.get(key).result !== after.get(key).result);
  const same = shared.filter(key => before.get(key).result === after.get(key).result);
  const policy = cd.policy || {}, baselinePolicy = base.policy || {};
  const rules = [
    ['max_evidence_age_days', 'Maximum evidence age', value => value == null ? 'As each check states' : value + ' days'],
    ['accept_inferred', 'Inferred passes', value => value === true ? 'Accepted' : 'Explicit pass required'],
    ['independent_evidence', 'Independent evidence', value => value === true ? 'Required' : 'Optional'],
    ['live_model_evaluation', 'Live model evaluation', value => value === true ? 'Required' : 'Optional'],
  ];
  const differences = rules.filter(r => r[2](policy[r[0]]) !== r[2](baselinePolicy[r[0]]));
  const table = (label, rows) => '<table><caption>' + label + '</caption><thead><tr><th scope="col">Requirement</th><th scope="col">Campaign</th><th scope="col">Project Posture</th></tr></thead>'
    + '<tbody>' + rows.map(row => '<tr><th scope="row">' + escapeHtml(row[0]) + '</th><td>' + escapeHtml(row[1]) + '</td><td>' + escapeHtml(row[2]) + '</td></tr>').join('') + '</tbody></table>';
  const rows = keys => keys.map(key => {
    const c = after.get(key), b = before.get(key);
    return [(c || b).name, c ? c.result : 'Outside scope', b ? b.result : 'Outside scope'];
  });
  return '<details class="campaign-panel campaign-comparison" data-testid="campaign-vs-standing"><summary>Compare with project Posture</summary>'
    + '<p class="muted">' + shared.length + ' shared · ' + added.length + ' campaign only · ' + outside.length + ' project only'
    + ' · ' + changed.length + ' shared with a different result. <a href="#/posture">Open project Posture ›</a></p>'
    + (base.reason ? '<p class="muted">' + escapeHtml(base.reason) + '</p>' : '')
    + (base.target_revision && cd.target_revision && base.target_revision !== cd.target_revision
      ? '<p class="campaign-notice">The two evaluations name different software revisions.</p>' : '')
    + (differences.length ? table('Evidence policy differences', differences.map(([key, label, value]) => [label, value(policy[key]), value(baselinePolicy[key])])) : '')
    + (changed.length || added.length ? table('Campaign-specific or changed results', rows([...changed, ...added])) : '')
    + (same.length || outside.length ? '<details class="campaign-panel"><summary>Other obligations</summary>'
      + table('Other obligations', rows([...same, ...outside])) + '</details>' : '') + '</details>';
}
function asCampaignPostureCard(cd, st) {
  const c = cd.campaign, ob = cd.obligations || {}, a = ob.assurance || {}, e = ob.evidence || {};
  const short = r => r ? '<span class="mono">' + escapeHtml(r.slice(0, 7)) + '</span>' : 'no commit';
  const v = (c.plan_versions || []).slice(-1)[0], failing = (ob.failing_checks || []).length;
  const verdict = (ob.acceptance || {}).verdict;
  return '<div class="card" data-testid="campaign-posture"><div class="campaign-toolbar"><strong>Current evidence</strong>'
    + (c.plan_confirmed ? asChip('plan confirmed', '#047857', '#ecfdf5') : asChip('plan not confirmed', '#b45309', '#fffbeb')) + '</div>'
    + '<p class="muted" data-testid="campaign-posture-identity">Plan v' + escapeHtml(c.plan_version)
    + (c.plan_confirmed ? ' confirmed by ' + escapeHtml(c.plan_confirmed.by) : ' not confirmed') + ' · '
    + (v && v.baseline ? 'Baseline v' + escapeHtml(v.baseline.version) : 'no baseline recorded')
    + ' · Software revision ' + short(cd.target_revision) + '</p>'
    + '<div class="campaign-result-counts"><span><strong>' + a.established + '</strong> established</span><span><strong>'
    + a.failed + '</strong> failed</span><span><strong>' + a.unproven + '</strong> unproven</span></div>'
    + '<p class="muted">' + e.eligible + ' of ' + e.required + ' obligations have eligible evidence · ' + e.outstanding + ' outstanding · '
    + failing + ' failing check' + (failing === 1 ? '' : 's') + '</p>'
    + '<p class="muted">' + escapeHtml(asCampaignCriteria(c) || 'No acceptance criteria stated')
    + (verdict == null ? '' : ' · Acceptance <strong data-testid="campaign-posture-acceptance">' + asCampaignVerdict(verdict).toLowerCase() + '</strong>') + '</p>'
    + asCampaignStandingComparison(cd, st) + '</div>';
}
// The campaign's executions: the latest against the one before, each naming the commit it ran on,
// and what changed between them.
function asCampaignExecutionsCard(cd) {
  const ex = cd.executions || [];
  let h = '<div class="card" data-testid="campaign-posture-history">' + asCardHead('Executions', ex.length + ' recorded', 'An execution reads the evidence on record through the confirmed plan and names the commit it ran on. Executed in Campaigns.');
  if (!ex.length) return h + '<p class="muted" style="font-size:13px;margin:0">No execution recorded yet. The second execution is compared with the first. <a href="#/campaigns" style="color:inherit">Execute in Campaigns</a></p></div>';
  const a = ex[0], b = ex[1], cmp = a.compared, commit = x => ((x.system || {}).commit || '');
  const pct = x => (x.posture || {}).established_pct, runOf = x => ((x.evidence || {}).run || {});
  const col = (t, x, l) => '<div data-testid="campaign-posture-' + t + '"><div class="muted" style="font-size:12px">' + l + ' · ' + escapeHtml(asWhen(x.started_at)) + '</div><div style="font-size:22px;font-weight:700">' + (pct(x) == null ? '—' : pct(x) + '%') + '</div>'
    + '<div class="muted" style="font-size:12px">established · checkout ' + (commit(x) ? '<span class="mono">' + escapeHtml(commit(x).slice(0, 7)) + '</span>' : 'not recorded') + ' · plan v' + x.plan_version + '</div>'
    + '<div class="muted" data-testid="campaign-posture-' + t + '-evidence" style="font-size:12px">tests from ' + (runOf(x).commit ? (runOf(x).mode || '') + ' run at <span class="mono">' + escapeHtml(String(runOf(x).commit).slice(0, 7)) + '</span>' + (runOf(x).ran_at ? ', ' + escapeHtml(asWhen(runOf(x).ran_at)) : '') : 'no run recorded') + '</div></div>';
  const dr = b && pct(a) != null && pct(b) != null ? pct(a) - pct(b) : null;
  h += '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:.5rem">' + (b ? col('before', b, 'Before') : '') + col('after', a, b ? 'After' : 'Latest')
    + (b ? '<div data-testid="campaign-posture-drift"><div class="muted" style="font-size:12px">Change</div><div style="font-size:22px;font-weight:700' + (dr < 0 ? ';color:#b91c1c' : '') + '">' + (dr == null ? '—' : (dr > 0 ? '+' : '') + dr + ' pp') + '</div></div>' : '') + '</div>';
  if (cmp) {
    const keys = (l, xs, t) => '<tr data-testid="cmp-' + t + '" style="border-top:1px solid #f4f4f5"><td style="padding:.2rem 0">' + l + '</td><td align="right">' + (xs || []).length
      + ((xs || []).length ? ' <span class="muted mono" style="font-size:11px">' + escapeHtml(xs.slice(0, 6).join(', ') + (xs.length > 6 ? ' …' : '')) + '</span>' : '') + '</td></tr>';
    const fact = (l, v, t) => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.2rem 0">' + l + '</td><td align="right"' + (t ? ' data-testid="cmp-' + t + '"' : '') + '>' + v + '</td></tr>';
    h += '<table data-testid="campaign-posture-compared" style="width:100%;font-size:13px;border-collapse:collapse;margin-top:.5rem">'
      + keys('Newly established', cmp.newly_established, 'newly-established') + keys('No longer established', cmp.no_longer_established, 'no-longer-established')
      + keys('Newly failing checks', cmp.newly_failing_checks, 'newly-failing') + keys('Evidence no longer fresh enough', cmp.newly_stale_checks, 'newly-stale')
      + keys('Coverage gained', cmp.coverage_gained, 'coverage-gained') + keys('Coverage lost', cmp.coverage_lost, 'coverage-lost')
      + fact('Code (checkout)', cmp.code_changed ? 'a different commit' : 'the same commit', 'code')
      + fact('Code the tests ran on', !cmp.evidence_commit || !cmp.evidence_commit.after ? 'not recorded' : cmp.evidence_commit.before === cmp.evidence_commit.after ? 'the same run\u2019s commit' : 'a different commit', 'evidence-commit') + fact('Plan', cmp.plan_changed ? 'changed between them' : 'the same version')
      + fact('Baseline', cmp.baseline_changed == null ? 'not recorded' : cmp.baseline_changed ? 'the declaration changed' : 'the same declaration')
      + fact('Knowledge', cmp.knowledge_changed == null ? 'not recorded' : cmp.knowledge_changed ? 'packs or registries changed' : 'the same') + '</table>';
  } else h += '<p class="muted" style="font-size:12px;margin:.4rem 0 0">One execution: the comparison starts with the next.</p>';
  h += '<table data-testid="campaign-posture-executions" style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.5rem"><thead><tr class="muted"><th align="left">Executed</th><th align="left">Plan</th><th align="left">Commit</th><th align="right">Established</th><th align="right">Acceptance</th></tr></thead><tbody>'
    + ex.map(x => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(asWhen(x.started_at)) + '</td><td>v' + x.plan_version + '</td><td class="mono">' + escapeHtml(commit(x).slice(0, 7) || '—') + '</td><td align="right">'
      + (pct(x) == null ? '—' : pct(x) + '%') + '</td><td align="right">' + escapeHtml(((x.posture || {}).acceptance || 'not stated').replace('_', ' ')) + '</td></tr>').join('') + '</tbody></table>';
  return h + asSparkHistory(ex) + '</div>';
}
function asPosture() {
  if (!_asPostureRun) _asPostureRun = asPostureRender().finally(() => { _asPostureRun = null; });
  return _asPostureRun;
}
// Campaigns → Posture: the same page, read through the selected campaign's plan (§3): its scope, its
// knowledge selection, its policy and the checks it uses. Every card is the standing posture's card,
// counting only what the campaign includes; the standing posture is shown beside it, and its
// executions after.
let _asCampaignPostureRun = null;
async function asCampaignPosture() {
  const box = document.getElementById('asCampaignPosture');
  const list = (await asCampaigns()).campaigns || [], cid = asSelectedCampaign(list);
  if (!cid) return asNeedsCampaign(box, 'A campaign\u2019s posture is the posture read through its plan: its scope, knowledge selection, policy and checks.');
  if (_asCampaignPostureRun) return _asCampaignPostureRun;
  asReading(box, 'Reading the campaign\u2019s posture\u2026');
  _asCampaignPostureRun = asCampaignData(cid).then(d => !d.ok ? asNoData(box, d.error || 'The campaign could not be read.')
    : !(d.executions || []).length ? (box.innerHTML = '<div class="card" data-testid="campaign-posture-gated" style="font-size:14px">No posture yet: <strong>' + escapeHtml(d.campaign.name) + '</strong> has no recorded execution. Its posture is read from an execution of its confirmed plan. <a href="#/campaigns" style="color:inherit">Go to the campaign ›</a></div>')
    : asPostureRender(d))
    .finally(() => { _asCampaignPostureRun = null; });
  return _asCampaignPostureRun;
}
// A campaign's posture keeps what its plan includes: the failure modes among its included
// obligations. The snapshot's other figures are recomputed from those by the same functions.
function asSnapshotFor(snap, cd) {
  if (!snap || !cd) return snap;
  const inc = new Set((cd.obligations || {}).included_keys || []);
  return { ...snap, laws: (snap.laws || []).filter(m => inc.has(m.registry_id)), other_entries: (snap.other_entries || []).filter(m => inc.has(m.registry_id)) };
}
async function asPostureRender(cd) {
  const box = document.getElementById(cd ? 'asCampaignPosture' : 'asPosture'), camp = cd ? cd.campaign : null;
  const cq = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  // The standing posture: the accepted baseline, the whole declared scope, the project's policy. It is
  // no campaign's result; with a campaign it is shown beside the campaign's own.
  if (!cd) asReading(box, 'Reading the standing posture\u2026');
  if (!cd) setTimeout(asReadinessCard, 0);
  const standing = fetch('/api/posture/standing' + cq).then(r => r.json()).catch(() => null);
  let [snap, reg] = await Promise.all([asSnapshot().catch(() => null), asRegistry().catch(() => null)]);
  snap = asSnapshotFor(snap, cd);
  const ev = await asRuleEvidence().catch(() => ({ run: null, failed: [] }));
  let sec = null;
  try { sec = ((await (await fetch('/api/security-scans')).json()).scans || [])[0] || null; } catch (e) {}
  // Declared checks against what is on record (security, safety, reliability lenses).
  const asm = await fetch('/api/assessment' + (cd ? (cq ? cq + '&' : '?') + 'campaign=' + encodeURIComponent(camp.id) : cq)).then(r => r.json()).catch(() => null);
  window._asAssessment = asm && asm.available ? asm : null;
  const st = await standing;
  const all = asLensRows(snap, reg, ev, sec), lenses = all.filter(r => !r[6]), axes = all.filter(r => r[6]);
  // A lens the campaign's scope leaves out is not assessed by this campaign, and says so.
  const keep = ((camp && camp.scope) || {}).lenses || [];
  if (keep.length) lenses.forEach(r => { if (!keep.includes(r[0])) { r[3] = 'none'; r[4] = 'Outside this campaign\u2019s scope.'; } });
  const laws = (snap && snap.laws) || [], fc = asFmCoverage(snap), su = (snap && snap.summary) || {};
  const sealed = laws.filter(m => m.lifecycle === 'sealed').length;
  const measured = lenses.filter(r => r[3] === 'measured').length, partial = lenses.filter(r => r[3] === 'partial').length,
    unassessed = lenses.filter(r => r[3] === 'none');
  const project = (reg && (reg.project_name || reg.project)) || window._asProject || '';
  const when = snap ? (snap.generated_at || '').replace('T', ' ').slice(0, 16) + ' UTC' : 'no snapshot';

  // 1 · The standing, in four figures and its limits.
  const limits = [];
  const surfacesDeclared = (((reg && reg.scope) || {}).surfaces || []).length;
  if (snap) limits.push(surfacesDeclared ? surfacesDeclared + ' product surfaces are declared; coverage is still measured over the surfaces the host derives.' : 'No product surface is declared, so coverage is over the surfaces the host derives.');
  if (unassessed.length) limits.push(unassessed.map(r => r[1]).join(' and ') + ' not assessed.');
  const risk = axes.find(r => r[0] === 'risk');
  if (risk && risk[3] === 'none') limits.push('Risk allocation not recorded.');
  if (!snap) limits.push(asNoSnapshot(reg));

  const fig = (label, value, sub, extra, testid) => '<div' + (testid ? ' data-testid="' + testid + '"' : '') + ' style="padding:.5rem 0"><div class="muted" style="font-size:12px">' + label + '</div>'
    + '<div style="font-size:24px;font-weight:700;line-height:1.3">' + value + '</div><div class="muted" style="font-size:12px">' + sub + '</div>' + (extra || '') + '</div>';
  const crit = su.open_critical_count, open = su.backlog_open;
  if (cd) limits.push('Read through ' + camp.name + ': ' + ((cd.obligations || {}).included || 0) + ' of ' + ((cd.obligations || {}).in_scope || 0) + ' obligations in its scope are included.');
  let h = (cd ? '<div class="card"><div class="campaign-toolbar"><strong>' + escapeHtml(camp.name)
    + '</strong><a href="#/campaigns">Back to campaign ›</a></div>' + asCampaignResult(cd, true) + '</div>'
    + asCampaignPostureCard(cd, st) + asCampaignExecutionsCard(cd)
    + '<details class="card campaign-panel" data-testid="campaign-diagnostics"><summary>Discovery and coverage details</summary>'
    : asStandingCard(st) + '<div id="asReadiness"></div>') + '<div class="card" data-testid="posture-summary"><div class="row" style="justify-content:space-between;align-items:flex-start;gap:.5rem;flex-wrap:wrap">'
    + '<div><strong style="font-size:16px">Discovery and coverage</strong><div class="muted" style="font-size:12px;margin-top:.15rem">' + (project ? escapeHtml(project) + ' · ' : '') + 'computed snapshot · ' + escapeHtml(when) + '</div></div>'
    + '<div class="row" style="gap:.5rem;align-items:center">' + (measured < lenses.length ? asChip('Incomplete assessment', '#b45309', '#fffbeb') : asChip('Every lens measured', '#047857', '#ecfdf5'))
    + (snap && !cd ? '<button type="button" class="secondary" id="asPostureRebuild">Rebuild snapshot</button>' : '') + '</div></div>'
    + '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr));gap:.25rem 1.5rem;border-top:1px solid #f4f4f5;margin-top:.6rem;padding-top:.3rem">'
    + fig('Discovery lenses measured', measured + ' / ' + lenses.length, [partial ? partial + ' partly measured' : '', unassessed.length ? unassessed.length + ' not assessed' : ''].filter(Boolean).join(' · ') || 'all measured',
      '<div style="display:flex;gap:3px;margin-top:.35rem">' + lenses.map(r => '<span data-tooltip="' + escapeHtml(r[1] + ': ' + AS_LENS_STATE[r[3]][0]) + '" style="flex:1;height:.4rem;border-radius:999px;background:' + AS_STATE_BAR[r[3]] + '"></span>').join('') + '</div>', 'summary-lenses')
    + fig('Functional verification coverage', asPct(fc.any, fc.cells), asNum(fc.any) + ' of ' + asNum(fc.cells) + ' places they apply, with proof, full or partial', asBar(fc.s, fc.p, fc.e), 'summary-coverage')
    + fig('Failure modes lifecycle-sealed', sealed + ' / ' + laws.length, (laws.length ? Math.round(1000 * sealed / laws.length) / 10 + '%' : '—') + ' with a law and a regression check registered', '', 'summary-sealed')
    + fig('Unresolved findings', crit == null && open == null ? '—' : '<span style="color:' + (crit ? '#b91c1c' : 'inherit') + '">' + (crit ?? 0) + '</span> <span style="font-size:13px;font-weight:400">critical</span> &nbsp;' + (open ?? 0) + ' <span style="font-size:13px;font-weight:400">open for review</span>',
      '<a href="#/backlog">awaiting adjudication or closure</a>', '', 'summary-findings')
    + '</div>' + (limits.length ? '<div data-testid="posture-limitations" style="border-top:1px solid #f4f4f5;margin-top:.4rem;padding-top:.5rem;font-size:12px"><strong style="color:#b45309">⚠ Assurance limitations</strong> <span class="muted">' + limits.map(escapeHtml).join(' ') + '</span></div>' : '')
    + '</div>';

  // 2 · Each discovery lens: its question, its state and its figure.
  // Every lens has the same shape: one figure over its own denominator and a bar, or an empty track
  // that says no coverage measure exists for it yet. A figure is never made up for a lens without one.
  const rules = ((reg && reg.available !== false && reg.constitution) || []);
  const evidenced = rules.filter(x => asRuleStatus(x, ev) === 'evidenced').length;
  const lensFigure = r => r[0] === 'functional' && laws.length ? { n: fc.any, max: fc.cells, label: 'surface verification coverage', color: '#0d9488' }
    : r[0] === 'architectural' && rules.length ? { n: evidenced, max: rules.length, label: 'rules evidenced', color: '#0d9488' }
    : asLensDeclared(r[0]) ? { n: window._asAssessment.lenses[r[0]].established, max: window._asAssessment.lenses[r[0]].total, label: 'applicable checks established', color: '#0d9488' } : null;
  const lensBody = r => {
    const f = lensFigure(r);
    const fig = f ? '<div style="margin-top:.3rem" data-testid="lens-figure"><span style="font-size:20px;font-weight:700">' + asPct(f.n, f.max) + '</span> <span class="muted" style="font-size:12px">' + f.label + ' · ' + asNum(f.n) + ' of ' + asNum(f.max) + '</span>' + asHBar(f.n, f.max, f.color) + '</div>'
      : '<div style="margin-top:.3rem" data-testid="lens-figure-none"><span style="font-size:20px;font-weight:700;color:#a1a1aa">—</span> <span class="muted" style="font-size:12px">no coverage measure yet</span>'
        + '<div style="height:.45rem;border-radius:999px;border:1px dashed #d4d4d8;margin-top:.25rem"></div></div>';
    const text = r[0] === 'functional' && laws.length ? laws.length + ' failure modes · ' + laws.filter(m => m.lifecycle === 'sealed').length + ' lifecycle-sealed' : r[4];
    return fig + '<div class="muted" style="font-size:12px;margin-top:.25rem">' + text + '</div>';
  };
  const lensRow = (r, pre) => { const c = AS_LENS_STATE[r[3]];
    return '<div data-testid="' + pre + r[0] + '" data-state="' + r[3] + '" style="display:flex;gap:.7rem;padding:.65rem 0;border-top:1px solid #f4f4f5">'
      + '<div style="width:2rem;height:2rem;flex:none;border-radius:.5rem;background:#f4f4f5;display:flex;align-items:center;justify-content:center;font-size:15px">' + (AS_LENS_ICON[r[0]] || '·') + '</div>'
      + '<div style="flex:1;min-width:0"><div class="row" style="justify-content:space-between;gap:.5rem;align-items:baseline">'
      + '<div>' + (r[6] ? '<div class="muted" style="font-size:11px">' + escapeHtml(r[6]) + '</div>' : '')
      + (r[5] ? '<a href="' + r[5] + '" style="color:inherit;font-weight:700;text-decoration:none">' + escapeHtml(r[1]) + ' ↗</a>' : '<strong>' + escapeHtml(r[1]) + '</strong>') + '</div>'
      + asChip(c[0], c[1], c[2]) + '</div><div class="muted" style="font-size:12px">' + escapeHtml(r[2]) + '</div>' + lensBody(r) + '</div></div>'; };
  h += '<div class="card" data-testid="posture-lenses">' + asCardHead('Discovery lenses', lenses.length + ' perspectives', 'Each lens asks its own question. A lens shows what is declared and what evidence covers it; with no data it says it is not assessed and why. No figure on this page is the completeness of the whole system.')
    + lenses.map(r => lensRow(r, 'lens-')).join('') + '</div>';
  if (!snap) {
    h += '<div class="card" data-testid="posture-axes">' + asCardHead('Other axes', '', '') + axes.map(r => lensRow(r, 'axis-')).join('') + '</div>';
    box.innerHTML = h + (cd ? '</details>' : ''); asPostureWire(snap); return;
  }

  // 3 · The landscape: lenses × domains. Functional is measured by verified cells, the check-based
  // lenses by the checks that reach each domain; a lens nothing reaches shows a dash.
  const dom = {}; Object.keys(AS_DIMS).forEach(k => { const ms = laws.filter(m => m.dimension === k); dom[k] = { ms, c: asCover(ms) }; });
  const postureReg = reg;
  // A check-based lens (security, safety, reliability) reaches a domain through what its checks bind:
  // the primary domain of each risk a check contributes to, and of each failure mode it exercises or
  // detects. The cell is the share of those checks whose evidence establishes them.
  const byLens = asChecksByDomain(window._asAssessment, laws);
  // The architectural lens reaches a domain through the constitution rules that state it as their
  // primary domain, the same rules its figure counts; a rule with no domain stays out of the grid.
  const archBy = {}; rules.forEach(x => { if (x.domain) (archBy[x.domain] = archBy[x.domain] || []).push({ rule: x, state: asRuleStatus(x, ev) }); });
  const archNone = rules.filter(x => !x.domain).length;
  window._asLandscape = { dom, byLens, archBy, lenses: lenses.map(r => [r[0], r[1], r[3]]) };
  const cell = (r, k) => {
    const c = dom[k].c, on = r[0] === 'functional', ck = ((byLens[r[0]] || {})[k]) || [];
    const ok = ck.filter(x => x.state === 'passing').length, ar = r[0] === 'architectural' ? (archBy[k] || []) : [];
    const look = ar.length ? 'background:#ecfdf5;border:1px solid #99d5c9;color:#0f766e;font-weight:600">' + asPct(ar.filter(x => x.state === 'evidenced').length, ar.length)
        + '<div style="font-weight:400;font-size:11px;color:#52525b;line-height:1.2">' + ar.length + (ar.length === 1 ? ' rule' : ' rules') + '</div>'
      : on && c.cells ? 'background:#ecfdf5;border:1px solid #99d5c9;color:#0f766e;font-weight:600">' + asPct(c.any, c.cells)
      // A check-based cell says what its checks are, not only the share established: 0% over checks
      // that failed reads very differently from 0% over checks whose run cannot show a pass.
      : ck.length ? 'background:#eff6ff;border:1px solid #bfdbfe;color:#1d4ed8;font-weight:600">' + asPct(ok, ck.length) + asLandscapeCellStates(ck)
      : 'background:#fafafa;border:1px solid #e4e4e7;color:#a1a1aa">—';
    return '<td style="padding:.3rem;text-align:center"><button type="button" data-testid="landscape-' + r[0] + '-' + k + '" onclick="asLandscapePick(\'' + r[0] + '\',\'' + k + '\')" class="as-cell" style="min-width:3.2rem;padding:.25rem .4rem;border-radius:.45rem;font-size:12px;cursor:pointer;' + look + '</button></td>';
  };
  h += '<div class="card" data-testid="posture-landscape">' + asCardHead('Assurance landscape', 'select a cell', '')
    + '<p class="muted" data-testid="domains-and-lenses" style="font-size:12px;margin:0 0 .4rem">Two views of one assurance landscape: a primary domain names the responsibility involved, a discovery lens the assurance concern. Each lens applies across all four domains of the whole agentic system, not only the model, and across the interactions between them.</p>'
    + '<table style="width:100%;border-collapse:collapse;font-size:12px"><tr class="muted"><th></th>' + Object.values(AS_DIMS).map(d => '<th style="font-weight:500;padding:.2rem">' + d.label + '</th>').join('') + '</tr>'
    + lenses.map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem .4rem .3rem 0;font-weight:600">' + escapeHtml(r[1]) + '</td>' + Object.keys(AS_DIMS).map(k => cell(r, k)).join('') + '</tr>').join('')
    + '</table><div class="muted" style="font-size:12px;margin-top:.35rem"><span style="color:#0d9488">●</span> functional: verified cells; architectural: rules evidenced' + (archNone ? ' (' + archNone + ' of ' + rules.length + ' state no domain and are counted only in the lens figure)' : '') + ' &nbsp; <span style="color:#1d4ed8">●</span> other lenses: checks whose evidence establishes them &nbsp; <span style="color:#d4d4d8">●</span> nothing on record reaches this domain</div>'
    + '<div data-testid="landscape-detail" id="asLandscapeDetail" style="border-top:1px solid #f4f4f5;margin-top:.6rem;padding-top:.6rem"></div>'
    + '<div style="border-top:1px solid #f4f4f5;margin-top:.6rem;padding-top:.5rem"><strong style="font-size:13px">Primary domains</strong>'
    + Object.entries(AS_DIMS).map(([k, d]) => { const ms = dom[k].ms, c = dom[k].c;
      return '<a href="#/domain-' + k + '" data-testid="posture-domain-' + k + '" style="display:block;text-decoration:none;color:inherit;padding:.45rem 0;border-top:1px solid #fafafa">'
        + '<div class="row" style="justify-content:space-between"><strong style="font-size:13px">' + d.label + '</strong><strong style="font-size:13px">' + asPct(c.any, c.cells) + '</strong></div>'
        + '<div style="margin:.25rem 0">' + asBar(c.s, c.p, c.e) + '</div>'
        + '<div class="row muted" style="justify-content:space-between;font-size:12px;flex-wrap:wrap;gap:.3rem"><span>' + asNum(c.any) + ' of ' + asNum(c.cells) + ' places they apply with proof, full or partial · ' + ms.length + ' failure modes, ' + ms.filter(m => m.lifecycle === 'sealed').length + ' sealed</span>'
        + '<span>' + asDraftCount(postureReg, ms.map(m => m.registry_id), 'primary_domain') + ' of ' + ms.length + ' placements still draft</span></div></a>'; }).join('');
  const undim = laws.filter(m => !AS_DIMS[m.dimension]).length;
  h += (undim ? '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + undim + ' failure modes have no domain yet.</p>' : '') + '</div></div>';

  // What must hold, against what can measure it: a requirement is measured only through a failure
  // mode linked to it or a check it names, so the domain figures above count failure modes alone.
  {
    const REQ = ['principle', 'law', 'invariant', 'verification_requirement', 'contextual_constraint'];
    const req = ((reg && reg.knowledge) || []).filter(k => REQ.includes(k.type) && k.applicability_state !== 'not_applicable');
    const fmk = new Set(((reg && reg.failure_modes) || []).map(m => m.key));
    const viaFm = k => (k.relations || []).some(r => fmk.has(r.to)) || (k.related_from || []).some(r => fmk.has(r.from));
    const linked = req.filter(viaFm).length, checked = req.filter(k => (k.verified_by || []).length).length;
    const either = req.filter(k => viaFm(k) || (k.verified_by || []).length).length, noDom = req.filter(k => !AS_DIMS[k.domain]).length;
    h += '<div class="card" data-testid="posture-requirements">' + asCardHead('Requirements and what measures them', 'principles, laws, invariants, verification requirements, contextual constraints', '')
      + '<p style="font-size:13px;margin:.2rem 0">' + req.length + ' requirements apply or may apply to this system. <strong>' + either + '</strong> can be measured today: '
      + linked + ' through a failure mode linked to them, ' + checked + ' through a check they name. The other ' + (req.length - either) + ' have nothing that measures them yet, so the domain figures above count failure modes only.</p>'
      + '<p class="muted" style="font-size:12px;margin:0">' + noDom + ' of them have no primary domain, so they cannot be placed in a domain. Safety and security risks are measured on the <a href="#/risks">Risks</a> page, from the risk registry.</p></div>';
  }
  // 4 · Depth of the functional lens: sealed, verified, the universe and its boundary.
  const pctOf = (n, d) => d ? 100 * n / d : 0, pc = n => (fc.cells ? Math.round(1000 * n / fc.cells) / 10 : 0) + '%';
  h += '<div class="card" data-testid="lens-functional-detail">' + asCardHead('Failure-mode assurance depth', 'Functional lens · every figure in this card measures this lens only', '')
    + '<div style="display:flex;justify-content:space-around;flex-wrap:wrap;gap:1rem;text-align:center;padding:.3rem 0 .6rem">'
    + '<div>' + asDonut(pctOf(sealed, laws.length), '#64748b', 'donut-sealed') + '<div style="font-weight:600;font-size:13px">Lifecycle sealed</div><div class="muted" style="font-size:12px">' + sealed + ' of ' + laws.length + ' failure modes</div></div>'
    + '<div>' + asDonut(pctOf(fc.any, fc.cells), '#0d9488', 'donut-surface') + '<div style="font-weight:600;font-size:13px">Surface verification</div><div class="muted" style="font-size:12px">' + asNum(fc.any) + ' of ' + asNum(fc.cells) + ' applicable cells</div></div></div>'
    + '<div data-testid="fm-coverage" style="border-top:1px solid #f4f4f5;padding-top:.6rem"><strong style="font-size:13px">Failure-mode coverage over derived surfaces</strong>'
    + '<div style="margin:.35rem 0"><span style="font-size:22px;font-weight:700">' + asNum(fc.cells) + '</span> <span class="muted" style="font-size:12px">applicable cells</span></div>'
    + asBar(fc.s, fc.p, fc.e)
    + '<table style="width:100%;font-size:12px;margin-top:.4rem;border-collapse:collapse">'
    + [['#0d9488', 'Verified', fc.s], ['#d97706', 'Partly verified', fc.p], ['#ef4444', 'Unverified', fc.e]].map(x => '<tr><td style="padding:.15rem 0"><span style="color:' + x[0] + '">●</span> ' + x[1] + '</td><td align="right"><strong>' + asNum(x[2]) + '</strong></td><td align="right" class="muted" style="width:4rem">' + pc(x[2]) + '</td></tr>').join('')
    + '</table>'
    + (fc.na != null ? '<div style="margin-top:.6rem"><strong style="font-size:13px">Applicability boundary</strong><div style="display:flex;height:1.1rem;border-radius:.35rem;overflow:hidden;margin:.3rem 0;font-size:11px;line-height:1.1rem;text-align:center">'
      + '<span style="width:' + pctOf(fc.cells, fc.all) + '%;background:#64748b;color:#fff">' + Math.round(pctOf(fc.cells, fc.all)) + '% applicable</span><span style="width:' + pctOf(fc.na, fc.all) + '%;background:#f4f4f5;color:#52525b">' + Math.round(pctOf(fc.na, fc.all)) + '% not applicable</span></div>'
      + '<div class="muted" style="font-size:12px">' + asNum(fc.na) + ' of ' + asNum(fc.all) + ' cells are not applicable and not counted</div></div>' : '')
    + '<p class="muted" data-testid="fm-coverage-denominator" style="font-size:12px;margin:.4rem 0 0">Denominator: ' + asNum(fc.surfaces) + ' surfaces the host derives from its own code × '
    + asNum(fc.modes) + ' failure modes = ' + asNum(fc.all) + ' cells, ' + asNum(fc.cells) + ' applicable. Verification coverage over those cells, not conformance, and not product surface coverage' + (surfacesDeclared ? '.' : ': no product surface is declared yet.') + '</p>'
    + (fc.other.n ? '<p class="muted" data-testid="fm-coverage-reconcile" style="font-size:12px;margin:.3rem 0 0">The host\'s snapshot covers ' + asNum(fc.hostEntries) + ' registry entries. '
      + fc.other.n + ' of them are typed as other knowledge, not failure modes (' + fc.other.names.map(escapeHtml).join(', ') + '), with ' + asNum(fc.other.cells)
      + ' places they apply, ' + asNum(fc.other.any) + ' with proof, full or partial. They are not counted on this page.</p>' : '')
    + '<a href="#/program/surface_law_coverage" class="secondary" style="display:block;text-align:center;margin-top:.6rem;padding:.4rem;border:1px solid #e4e4e7;border-radius:999px;text-decoration:none;color:inherit;font-size:13px">Explore the coverage board →</a></div></div>';

  // 5 · The work the functional lens leaves, counted over the same failure modes.
  const soak = laws.filter(m => m.needs_generative_soak).length, unit = laws.filter(m => m.inventory_status === 'unit_only').length,
    over = laws.filter(m => m.lifecycle_overclaim).length,
    // The host's own rule for open seal work: an unhealthy observation, an over-claim, or no surface proof.
    gap = laws.filter(m => ['fail', 'gap', 'error', 'thin'].includes(m.seek_health) || m.lifecycle_overclaim || ['open', 'unit_only'].includes(m.inventory_status)).length;
  const inv = [['Modes needing a multi-turn soak', soak], ['Modes with open seal work', gap], ['Verified by unit checks only', unit], ['Seal over-claims', over]];
  const pri = laws.filter(m => (m.surface_cells || 0) > 0).sort((a, b) => (a.surface_any_pct || 0) - (b.surface_any_pct || 0)).slice(0, 5);
  h += '<div class="card" data-testid="posture-counters">' + asCardHead('Verification work', 'of ' + laws.length + ' failure modes', '')
    + inv.map(x => '<div style="padding:.3rem 0"><div class="row" style="justify-content:space-between;font-size:13px"><span>' + x[0] + '</span><strong>' + x[1] + '</strong></div>' + asHBar(x[1], laws.length, '#64748b') + '</div>').join('')
    + '<p class="muted" style="font-size:12px;margin:.35rem 0 0">These overlap; they are not a partition of the ' + laws.length + ' failure modes.'
    + (su.law_seek_present ? ' Last observation ' + (su.law_seek_passed ? 'passed' : 'failed') + '.' : ' No observation is recorded.') + ' Proof candidates waiting: ' + (su.candidates_count ?? 0) + '.</p>'
    + '<div style="border-top:1px solid #f4f4f5;margin-top:.6rem;padding-top:.5rem"><strong style="font-size:13px">Lowest verification coverage' + asTip('The failure modes with the fewest of their applicable surfaces verified, fully or in part. Surfaces count surface evidence only; the regression checks a mode already has are listed beside it. Named: in the registry with no seal yet. Sealed: its law and a regression check are registered.') + '</strong>'
    + pri.map(m => { const pct = m.surface_any_pct || 0, n = Math.round(pct * m.surface_cells / 100);
      return '<a href="#/mode/' + encodeURIComponent(m.registry_id) + '" style="display:block;text-decoration:none;color:inherit;padding:.45rem 0;border-top:1px solid #fafafa">'
        + '<div class="row" style="justify-content:space-between;gap:.5rem"><span style="font-size:13px;font-weight:600">' + asModeName(m) + '</span><span style="color:' + (pct < 10 ? '#b91c1c' : '#202124') + ';font-weight:600;font-size:13px">' + (Math.round(pct * 10) / 10) + '% ›</span></div>'
        + '<div class="muted" style="font-size:12px">' + escapeHtml((AS_DIMS[m.dimension] || {}).label || 'No domain') + ' · ' + n + ' of ' + m.surface_cells + ' surfaces it applies to with proof, full or partial · <span data-testid="priority-checks">' + (m.ratchet_count || 0) + ' regression check' + (m.ratchet_count === 1 ? '' : 's')
        + ((m.ratchets_missing || []).length ? ', ' + m.ratchets_missing.length + ' missing' : '') + '</span> · ' + escapeHtml(m.lifecycle || '') + '</div>' + asHBar(n, m.surface_cells, '#ef4444') + '</a>'; }).join('')
    + '<p class="muted" style="font-size:12px;margin:.35rem 0 0">Ordered by verification gap, not by severity or residual risk.</p></div></div>';

  // 6 · The axes that are not lenses.
  const board = Array.isArray(snap.package_path_board) ? snap.package_path_board : [];
  const bounds = ((reg && reg.profile) || {}).boundaries || [];
  const axisFig = r => r[0] === 'intent' ? '<div style="font-size:20px;font-weight:700;margin-top:.2rem">0 / ' + bounds.length + '</div><div class="muted" style="font-size:12px">boundaries typed by boundary kind, of those declared</div>' + asHBar(0, bounds.length || 1, '#2563eb')
    : r[0] === 'trajectory' && board.length ? '<div style="font-size:20px;font-weight:700;margin-top:.2rem">' + board.length + '</div><div class="muted" style="font-size:12px">declared multi-turn scripts, each asserting state laws across a whole conversation</div>'
      + '<svg viewBox="0 0 320 70" width="100%" height="64" aria-hidden="true">' + [30, 116, 202, 288].map((x, i) => (i ? '<line x1="' + (x - 68) + '" y1="24" x2="' + (x - 18) + '" y2="24" stroke="#a1a1aa" stroke-dasharray="4 4"/>' : '') + '<circle cx="' + x + '" cy="24" r="16" fill="#f4f4f5" stroke="#a1a1aa"/><text x="' + x + '" y="29" text-anchor="middle" font-size="13" fill="#52525b">' + (i + 1) + '</text>').join('')
      + '<path d="M30 46 v8 h258 v-8" fill="none" stroke="#a1a1aa"/><text x="160" y="68" text-anchor="middle" font-size="11" fill="#52525b">assertions across the whole trajectory</text></svg>' : '';
  h += '<div class="card" data-testid="posture-axes">' + asCardHead('Other axes', axes.filter(r => r[3] === 'none').length + ' of ' + axes.length + ' not assessed', 'Not lenses: risk works downstream of them, the boundary kind says how a crossing can be decided, and the observation scope says how long an observation runs.')
    + axes.map(r => lensRow(r, 'axis-')).join('') + '</div>';

  // 7 · The working, folded until asked for.
  const trace = [
    ['lenses', 'Discovery lenses', lenses.length + ' lenses', 'Each lens\'s declared inputs and the evidence over them; a lens with none says not assessed', 'requirements · evidence', null],
    ['modes', 'Failure modes', laws.length, 'The registry\'s failure modes; entries typed as other knowledge are not counted', 'requirements', '#/laws'],
    ['applicability', 'Applicable cells', fc.cells.toLocaleString(), 'Applicability: each failure mode\'s declared surfaces, never a missing declaration; other registry entries are not counted', 'requirements', '#/applicability'],
    ['sealed', 'Lifecycle sealed', sealed + '/' + laws.length, 'Each mode\'s law and its registered ratchets', 'coverage', '#/program-purity'],
    ['surface', 'Surface coverage', asPct(fc.any, fc.cells), 'Places a failure mode applies (failure mode × surface) with proof, full or partial', 'coverage', '#/verification-coverage'],
    ['work', 'Verification work', gap + ' with open seal work', 'Per failure mode: observation health, over-claim and inventory status', 'coverage', '#/program-purity'],
    ['observation', 'Last observation', su.law_seek_present ? (su.law_seek_passed ? 'passed' : 'failed') : 'none recorded', 'The latest run record of an observation', 'evidence', '#/run-records'],
    ['findings', 'Open critical · open review findings', (crit ?? '—') + ' · ' + (open ?? '—'), 'Findings and verdicts not yet closed', 'findings', '#/backlog'],
    ['priority', 'Lowest verification coverage', pri.length + ' modes', 'Lowest share of the surfaces they apply to with proof, from the coverage above', 'coverage', '#/residual-risk'],
  ];
  h += '<details class="card" data-testid="posture-trace"><summary style="cursor:pointer" data-testid="posture-trace-open"><strong>How each figure is computed</strong> <span class="muted" style="font-size:12px">each figure from the inputs it names</span></summary>'
    + '<table style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.4rem"><tr class="muted"><th align="left">Figure</th><th align="left">Value</th><th align="left">Computed from</th><th align="left">Input</th></tr>'
    + trace.map(t => '<tr data-testid="trace-' + t[0] + '" style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + (t[5] ? '<a href="' + t[5] + '" style="color:inherit">' + escapeHtml(t[1]) + '</a>' : escapeHtml(t[1])) + '</td><td><strong>' + escapeHtml(String(t[2])) + '</strong></td><td class="muted">' + escapeHtml(t[3]) + '</td><td>' + escapeHtml(t[4]) + '</td></tr>').join('')
    + '</table></details><p class="muted" data-testid="posture-derived" style="font-size:12px;margin:.4rem 0 0">Derived from the registry, the assurance snapshot ('
    + escapeHtml(when) + '), run records and scans. Nothing on this page is authored.</p>';
  box.innerHTML = h + (cd ? '</details>' : '');
  // The axes carry their figure under the row text.
  axes.forEach(r => { const el = box.querySelector('[data-testid="axis-' + r[0] + '"] > div:last-child > div:nth-child(2)'); const f = axisFig(r); if (el && f) el.insertAdjacentHTML('afterend', f); });
  asLandscapePick('functional', 'cognition');
  asPostureWire(snap);
}
window.asLandscapePick = function (lens, k) {
  const L = window._asLandscape, el = document.getElementById('asLandscapeDetail');
  if (!L || !el) return;
  document.querySelectorAll('.as-cell').forEach(b => { b.style.outline = ''; });
  const btn = document.querySelector('[data-testid="landscape-' + lens + '-' + k + '"]'); if (btn) btn.style.outline = '2px solid #2563eb';
  const d = AS_DIMS[k], c = L.dom[k].c, lr = L.lenses.find(x => x[0] === lens) || [lens, lens, 'none'];
  el.innerHTML = '<div class="muted" style="font-size:12px">' + escapeHtml(lr[1]) + ' × ' + d.label + '</div>'
    + '<div style="font-size:13px;margin:.15rem 0">' + escapeHtml(d.q) + '</div>'
    + (lens === 'architectural' && (L.archBy[k] || []).length
      ? '<div data-testid="landscape-rules" style="font-size:12px">' + L.archBy[k].map(x => '<div style="padding:.2rem 0;border-top:1px solid #fafafa">' + escapeHtml(x.rule.principle || x.rule.key) + ' <span class="muted">· ' + escapeHtml(x.state) + '</span> <a href="#/constitution-' + ({ principle: 'principles', constraint: 'constraints' }[x.rule.section] || x.rule.section) + '" style="color:#a1a1aa;text-decoration:none">›</a></div>').join('') + '</div>'
      : lens !== 'functional' && ((L.byLens[lens] || {})[k] || []).length ? asLandscapeChecks((L.byLens[lens] || {})[k])
      : lens === 'functional' && c.cells
      ? '<div style="font-size:22px;font-weight:700;color:#0f766e">' + asPct(c.any, c.cells) + '</div><div class="muted" style="font-size:12px">' + asNum(c.any) + ' of ' + asNum(c.cells) + ' applicable cells have full or partial verification evidence. <a href="#/domain-' + k + '">Open ' + d.label + '</a></div>'
      : '<div class="muted" style="font-size:12px">Not quantified: ' + (lens === 'functional' ? 'no applicable cell in this domain.' : 'no ' + escapeHtml(lr[1].toLowerCase()) + ' check binds a risk or failure mode in this domain' + (lr[2] === 'none' ? ', and the lens is not assessed' : '') + '.') + '</div>');
};
/* Risks, master-detail: filters and a grouped list on the left, the
   whole record on the right. The records come from the registry files; the checks and their state
   from the assessment, so the two never disagree about what is on record. */
const AS_RISK_LEVEL = { Critical: ['#b91c1c', '#fef2f2'], High: ['#c2410c', '#fff7ed'], Medium: ['#a16207', '#fefce8'], Low: ['#52525b', '#f4f4f5'] };
const AS_RISK_GROUPS = [['category', 'Category'], ['domain', 'Primary domain'], ['family', 'Id family'], ['none', 'No grouping']];
async function asRisks() {
  const box = document.getElementById('asRisks');
  const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const [lib, asm] = await Promise.all([fetch('/api/risk-library').then(r => r.json()).catch(() => null),
    fetch('/api/assessment' + q).then(r => r.json()).catch(() => null)]);
  if (!lib || !(lib.risks || []).length) return asNoData(box, 'No risk registry is installed.');
  const st = window._asRk || (window._asRk = { q: '', dom: '', cat: '', level: '', group: 'category', sel: '' });
  const fw = {}; (lib.registries || []).forEach(r => (r.frameworks || []).forEach(f => { fw[f.id] = f; }));
  const onRec = {}; ((asm && asm.risks) || []).forEach(r => { onRec[r.id] = r; });
  const checks = {}; ((asm && asm.checks) || []).forEach(c => { checks[c.id] = c; });
  const refs = lib.risks.reduce((n, r) => n + (r.references || []).length, 0);
  const cats = Array.from(new Set(lib.risks.map(r => r.category).filter(Boolean))).sort();
  const btn = (cls, val, label, on) => '<button type="button" class="secondary ' + cls + '" data-testid="' + cls + '-' + (val || 'all') + '" data-v="' + escapeHtml(val) + '" style="' + (on ? 'background:#202124;color:#fff' : '') + '">' + label + '</button>';
  const reg = lib.registries[0] || {};
  let h = '<div class="card" data-testid="risks-head"><div class="row" style="justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap"><strong style="font-size:14px">'
    + escapeHtml(lib.registries.map(r => r.title || r.name).join(' · ')) + '</strong><span class="muted" style="font-size:12px" data-testid="risks-counts">' + lib.risks.length + ' risks · '
    + Object.keys(fw).length + ' frameworks · ' + refs + ' references' + (lib.adopted ? '' : ' · installed, not adopted by this project') + '</span></div>'
    + (reg.provenance ? '<div class="muted" style="font-size:12px;margin-top:.2rem">' + escapeHtml(reg.provenance) + '</div>' : '')
    + '<input class="as-field" id="asRkQ" type="search" placeholder="Search risks…" value="' + escapeHtml(st.q) + '" style="margin-top:.6rem">'
    + '<div class="row" style="gap:.3rem;flex-wrap:wrap;margin-top:.5rem;align-items:center"><span class="muted" style="font-size:11px">Primary domain</span>' + btn('asRkD', '', 'All', !st.dom)
    + Object.entries(AS_DIMS).map(([k, d]) => btn('asRkD', k, d.label, st.dom === k)).join('') + '</div>'
    + '<div class="row" style="gap:.3rem;flex-wrap:wrap;margin-top:.35rem;align-items:center"><span class="muted" style="font-size:11px">Severity</span>' + btn('asRkL', '', 'All', !st.level)
    + Object.keys(AS_RISK_LEVEL).map(l => btn('asRkL', l, l, st.level === l)).join('') + '</div>'
    + '<div class="row" style="gap:.5rem;flex-wrap:wrap;margin-top:.45rem"><select id="asRkC" data-testid="risks-category" style="padding:.35rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px"><option value="">Every category</option>'
    + cats.map(c => '<option' + (st.cat === c ? ' selected' : '') + '>' + escapeHtml(c) + '</option>').join('') + '</select>'
    + '<select id="asRkG" data-testid="risks-group" style="padding:.35rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
    + AS_RISK_GROUPS.map(g => '<option value="' + g[0] + '"' + (st.group === g[0] ? ' selected' : '') + '>Group: ' + g[1] + '</option>').join('') + '</select></div></div>'
    + '<div style="display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:.8rem;align-items:start">'
    + '<div class="card" id="asRkList" data-testid="risks-list" style="max-height:72vh;overflow:auto"></div>'
    + '<div class="card" id="asRkDetail" data-testid="risk-detail" style="position:sticky;top:.8rem;max-height:80vh;overflow:auto"></div></div>';
  box.innerHTML = h;
  const groupOf = r => st.group === 'category' ? (r.category || 'Uncategorised') : st.group === 'domain' ? ((AS_DIMS[r.domain] || {}).label || 'No primary domain')
    : st.group === 'family' ? String(r.id).split('-')[0] : '';
  const draw = () => {
    const needle = st.q.trim().toLowerCase();
    const rows = lib.risks.filter(r => (!st.dom || r.domain === st.dom) && (!st.cat || r.category === st.cat) && (!st.level || r.level === st.level)
      && (!needle || (r.id + ' ' + r.name + ' ' + (r.threat || '') + ' ' + (r.category || '')).toLowerCase().includes(needle)));
    const groups = {}; rows.forEach(r => { (groups[groupOf(r)] = groups[groupOf(r)] || []).push(r); });
    const rank = l => ['Critical', 'High', 'Medium', 'Low'].indexOf(l);
    document.getElementById('asRkList').innerHTML = '<div class="muted" style="font-size:12px;margin-bottom:.3rem" data-testid="risks-count">' + rows.length + ' of ' + lib.risks.length + '</div>'
      + (rows.length ? '' : '<p class="muted" style="font-size:13px">No risk matches these filters.</p>')
      + Object.keys(groups).sort().map(g => (g ? '<div style="font-size:12px;font-weight:600;margin:.6rem 0 .15rem">' + escapeHtml(g) + ' <span class="muted" style="font-weight:400">· ' + groups[g].length + '</span></div>' : '')
        + groups[g].sort((a, b) => rank(a.level) - rank(b.level) || String(a.id).localeCompare(String(b.id))).map(r => { const lv = AS_RISK_LEVEL[r.level] || AS_RISK_LEVEL.Low;
          return '<button type="button" class="asRkRow" data-id="' + escapeHtml(r.id) + '" data-testid="risk-row-' + escapeHtml(r.id) + '" style="all:unset;box-sizing:border-box;display:flex;gap:.55rem;width:100%;cursor:pointer;padding:.45rem .35rem;border-radius:.5rem;'
            + (st.sel === r.id ? 'background:#eff6ff' : '') + '"><span class="mono" style="flex:none;font-size:11px;background:#f4f4f5;border-radius:.35rem;padding:.05rem .35rem;height:fit-content">' + escapeHtml(r.id) + '</span>'
            + '<span style="flex:1;min-width:0"><span style="display:block;font-size:13px;font-weight:500">' + escapeHtml(r.name) + '</span><span class="muted" style="display:block;font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + escapeHtml(r.threat || '') + '</span></span>'
            + (r.level ? '<span style="flex:none;font-size:11px;border-radius:999px;padding:.05rem .45rem;height:fit-content;color:' + lv[0] + ';background:' + lv[1] + '">' + escapeHtml(r.level) + '</span>' : '') + '</button>'; }).join('')).join('');
    document.querySelectorAll('.asRkRow').forEach(b => { b.onclick = () => { st.sel = b.getAttribute('data-id'); draw(); }; });
    if (!rows.some(r => r.id === st.sel)) st.sel = rows.length ? rows[0].id : '';
    asRiskDetail(lib.risks.find(r => r.id === st.sel), fw, onRec[st.sel], checks);
    document.querySelectorAll('.asRkRow').forEach(b => { b.style.background = b.getAttribute('data-id') === st.sel ? '#eff6ff' : ''; });
  };
  document.getElementById('asRkQ').oninput = e => { st.q = e.target.value; draw(); };
  document.getElementById('asRkC').onchange = e => { st.cat = e.target.value; draw(); };
  document.getElementById('asRkG').onchange = e => { st.group = e.target.value; draw(); };
  box.querySelectorAll('.asRkD').forEach(b => { b.onclick = () => { st.dom = b.getAttribute('data-v'); asRisks(); }; });
  box.querySelectorAll('.asRkL').forEach(b => { b.onclick = () => { st.level = b.getAttribute('data-v'); asRisks(); }; });
  draw();
}
async function asFailureModes() {
  const box = document.getElementById('asFailureModes');
  const reg = await asRegistry().catch(() => null);
  if (!reg || !reg.available) return asNoData(box, (reg && reg.hint) || 'No conjecture.yaml found.');
  const st = window._asFmL || (window._asFmL = { q: '', dom: '', fam: '', sel: '' });
  const modes = reg.failure_modes || [], label = {};
  (reg.categories || []).filter(c => c.kind === 'family').forEach(c => { label[c.key] = c.label; });
  const fams = Array.from(new Set(modes.map(m => m.family).filter(Boolean))).sort((a, b) => String(label[a] || a).localeCompare(String(label[b] || b)));
  const btn = (val, text, on) => '<button type="button" class="secondary asFmD" data-testid="asFmD-' + (val || 'all') + '" data-v="' + val + '" style="' + (on ? 'background:#202124;color:#fff' : '') + '">' + text + '</button>';
  box.innerHTML = '<div class="card"><input class="as-field" id="asFmQ" type="search" placeholder="Search failure modes…" value="' + escapeHtml(st.q) + '" >'
    + '<div class="row" style="gap:.3rem;flex-wrap:wrap;margin-top:.5rem;align-items:center"><span class="muted" style="font-size:11px">Primary domain</span>' + btn('', 'All', !st.dom)
    + Object.entries(AS_DIMS).map(([k, d]) => btn(k, d.label, st.dom === k)).join('') + '</div>'
    + '<select id="asFmF" data-testid="failure-modes-family" style="margin-top:.45rem;padding:.35rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px"><option value="">Every family</option>'
    + fams.map(f => '<option value="' + escapeHtml(f) + '"' + (st.fam === f ? ' selected' : '') + '>' + escapeHtml(label[f] || f) + '</option>').join('') + '</select></div>'
    + '<div style="display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:.8rem;align-items:start">'
    + '<div class="card" id="asFmList" data-testid="failure-modes-list" style="max-height:74vh;overflow:auto"></div><div id="asFmDetail" data-testid="failure-mode-detail" style="position:sticky;top:.8rem;max-height:82vh;overflow:auto"></div></div>';
  const draw = () => {
    const needle = st.q.trim().toLowerCase();
    const rows = modes.filter(m => (!st.dom || m.domain === st.dom) && (!st.fam || m.family === st.fam)
      && (!needle || (m.key + ' ' + m.name + ' ' + (m.definition || '')).toLowerCase().includes(needle)));
    if (!rows.some(m => m.key === st.sel)) st.sel = rows.length ? rows[0].key : '';
    const groups = {}; rows.forEach(m => { const g = label[m.family] || m.family || 'No family'; (groups[g] = groups[g] || []).push(m); });
    document.getElementById('asFmList').innerHTML = '<div class="muted" style="font-size:12px;margin-bottom:.3rem" data-testid="failure-modes-count">' + rows.length + ' of ' + modes.length + '</div>'
      + (rows.length ? '' : '<p class="muted" style="font-size:13px">No failure mode matches these filters.</p>')
      + Object.keys(groups).sort().map(g => '<div style="font-size:12px;font-weight:600;margin:.6rem 0 .15rem">' + escapeHtml(g) + ' <span class="muted" style="font-weight:400">· ' + groups[g].length + '</span></div>'
        + groups[g].map(m => '<button type="button" class="asFmRow" data-k="' + escapeHtml(m.key) + '" data-testid="failure-mode-row-' + escapeHtml(m.key) + '" style="all:unset;box-sizing:border-box;display:block;width:100%;cursor:pointer;padding:.4rem .35rem;border-radius:.5rem;'
          + (st.sel === m.key ? 'background:#eff6ff' : '') + '"><span style="display:block;font-size:13px;font-weight:500">' + escapeHtml(m.name) + '</span><span class="muted" style="display:block;font-size:12px">'
          + escapeHtml(((AS_DIMS[m.domain] || {}).label) || 'No primary domain') + (m.definition ? ' · ' + escapeHtml(m.definition.slice(0, 90)) + (m.definition.length > 90 ? '…' : '') : '') + '</span></button>').join('')).join('');
    document.querySelectorAll('.asFmRow').forEach(b => { b.onclick = () => { st.sel = b.getAttribute('data-k'); draw(); }; });
    const el = document.getElementById('asFmDetail');
    if (st.sel) asMode(st.sel, el); else el.innerHTML = '';
  };
  document.getElementById('asFmQ').oninput = e => { st.q = e.target.value; draw(); };
  document.getElementById('asFmF').onchange = e => { st.fam = e.target.value; draw(); };
  box.querySelectorAll('.asFmD').forEach(b => { b.onclick = () => { st.dom = b.getAttribute('data-v'); asFailureModes(); }; });
  draw();
}
/* Assurance Mechanisms and Evidence. A mechanism is how assurance is established (its provider,
   readiness, configuration and the views around it); an execution record is what one run of it
   observed. Both read the records the workspaces already read; nothing here is a second store. */
const AS_ICON = {
  audit: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM16.5 13v7M13 16.5h7',
  turns: 'M4 5h7v5H4zM13 14h7v5h-7zM7.5 10v4.5H13',
  route: 'M6 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM18 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM6 15V9a4 4 0 0 1 4-4h6M18 9v6a4 4 0 0 1-4 4H8',
  brain: 'M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16zM12 4v16M4 12h16',
  flask: 'M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3M7.5 15h9',
  shield: 'M12 3l7 3v6c0 4-3 7.5-7 9-4-1.5-7-5-7-9V6zM9 12l2 2 4-4',
  scan: 'M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M10 12a2 2 0 1 0 4 0 2 2 0 0 0-4 0',
  db: 'M5 6c0-1.7 3.1-3 7-3s7 1.3 7 3-3.1 3-7 3-7-1.3-7-3zM5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3',
  check: 'M9 4h6v3H9zM7 5H5v16h14V5h-2M9 14l2 2 4-4',
};
const asIco = (k, size) => '<svg width="' + (size || 15) + '" height="' + (size || 15) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="flex:none;color:#52525b"><path d="' + (AS_ICON[k] || AS_ICON.check) + '"/></svg>';
const AS_TONE = { partial: '#ea580c', ready: '#16a34a', idle: '#a1a1aa', results: '#64748b', blocked: '#dc2626' };
const asFmtN = n => (typeof n === 'number' ? n.toLocaleString('en-US') : (n == null ? '—' : String(n)));
const asWhen = iso => { if (!iso) return 'Not supplied'; const d = new Date(iso); return isNaN(d) ? String(iso) : d.toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }); };
const asAgeDays = iso => { const d = new Date(iso); return isNaN(d) ? null : Math.max(0, Math.floor((Date.now() - d.getTime()) / 86400000)); };
const asJ = u => fetch(u).then(r => r.json()).catch(() => null);
function asProjectLabel(reg) { const n = String((reg && reg.project) || 'Project'); return n.charAt(0).toUpperCase() + n.slice(1); }
// One read of every source both pages use, shared by concurrent renders.
function asAssuranceSources(force) {
  if (window._asSrc && !force) return window._asSrc;
  window._asSrc = (async () => {
    const [reg, audit, host, journeys, evals, regInv, runs, scans, seek] = await Promise.all([
      asRegistry().catch(() => null), asJ('/api/architecture-audit'), asJ('/api/host-runner'), asJ('/api/journeys'),
      asJ('/api/content-reports'), asJ('/api/catalog/regressions'), asJ('/api/catalog/regression-runs'), asJ('/api/security-scans'), asJ('/api/law-seek')]);
    const latestScan = scans && (scans.scans || [])[0];
    const scanDetail = latestScan ? await asJ('/api/security-scans/' + encodeURIComponent(latestScan.name)) : null;
    return { reg, audit, host, journeys, evals, regInv, runs, scans, scanDetail, seek };
  })();
  return window._asSrc;
}
const asSeekBlocked = rep => !!rep && (((rep.reclassified || {}).dependency_missing || 0) > 0
  || (rep.checks || []).some(c => c.layer === 'preflight' && c.status === 'error'));
function asMechanismList(s) {
  const proj = asProjectLabel(s.reg), out = [];
  const a = s.audit || {}, ar = a.report || {}, sm = a.summary || {};
  const grade = String(ar.overall_grade || '');
  out.push({ key: 'architecture-audit', icon: 'audit', kind: 'Structural assessment', name: 'Architecture audit', provider: proj + ' plug-in',
    state: a.available ? (grade ? [grade === 'pass' ? 'ready' : 'partial', grade.charAt(0).toUpperCase() + grade.slice(1)] : ['idle', 'Not run']) : ['idle', 'Not declared'],
    capability: asFmtN(sm.concept_count) + ' assessment concepts · ' + asFmtN(sm.parameter_count) + ' parameters',
    stats: [[sm.concept_count, 'Assessment concepts'], [sm.parameter_count, 'Assessment parameters']],
    blocks: [['Assessment definition', '<div style="font-size:13px">Versioned criteria, static assessors and review prompts.</div>'
      + (grade ? '<div class="muted" style="font-size:12px;margin-top:.3rem">Latest reported overall grade: ' + escapeHtml(grade) + '</div>' : '')]],
    workspace: 'architecture-audit', evidence: 'audit' });
  const h = s.host || {};
  out.push({ key: 'multi-turn', icon: 'turns', kind: 'Behavioural verification', name: 'Multi-turn verification', provider: 'Conjecture native',
    state: h.available ? ['ready', 'Host ready'] : ['idle', 'No host driver'], capability: 'Scenario authoring · Stub, pinned and live execution',
    workspace: 'run', evidence: '' });
  const j = s.journeys || {}, jr = Number(j.runs || 0);
  out.push({ key: 'journeys', icon: 'route', kind: 'Behavioural verification', name: 'Use-case journeys', provider: 'Project driver',
    state: jr ? ['results', 'Results available'] : ['idle', 'Not exercised'], capability: asFmtN(j.count) + ' journeys · ' + asFmtN(jr) + ' recorded runs',
    stats: [[j.count, 'Journey definitions'], [jr, 'Recorded executions']],
    blocks: [['Execution', '<div style="font-size:13px">Project CLI driver with a declared model-call budget.</div><div class="muted" style="font-size:12px;margin-top:.3rem">Console currently reads results only.</div>']],
    workspace: 'journeys', evidence: '' });
  const ev = (s.evals || {}).items || [], stageName = { retrieve: 'Retrieval', select: 'Selection', answer: 'Answer quality', judge: 'Answer quality' };
  const stages = Array.from(new Set(ev.flatMap(x => (x.stages || []).map(st => stageName[st] || st))));
  if (!stages.includes('Answer quality')) stages.push('Answer quality');
  out.push({ key: 'evaluations', icon: 'brain', kind: 'Cognitive evaluation', name: 'Model evaluations', provider: 'Project evaluation suite',
    state: ev.length ? ['results', 'Results available'] : ['idle', 'No reports'], capability: stages.join(' · '), workspace: 'content', evidence: 'evaluation' });
  const ri = s.regInv || {};
  out.push({ key: 'regression', icon: 'flask', kind: 'Automated testing', name: 'Regression suite', provider: 'Project test runner',
    state: ri.available ? ['results', 'Inventory available'] : ['idle', 'No inventory'], capability: asFmtN(ri.tests) + ' tests · ' + asFmtN(ri.files) + ' files',
    workspace: 'regressions', evidence: 'regression' });
  const sc = (s.scans || {}).scans || [], tools = Object.keys((s.scanDetail || {}).tools || {});
  out.push({ key: 'security', icon: 'shield', kind: 'Static & security analysis', name: 'Security scanners', provider: 'External providers',
    state: sc.length ? ['results', 'Results available'] : ['idle', 'No scans'], capability: asFmtN(tools.length) + ' scanners · ' + asFmtN(sc.length) + ' reports',
    workspace: 'security', evidence: 'security' });
  const sk = s.seek || {}, rep = sk.report || null, sum = (rep && rep.summary) || {}, blocked = asSeekBlocked(rep);
  const prereq = [];
  if (rep) {
    prereq.push(blocked ? '<div style="font-size:13px;display:flex;gap:.4rem;align-items:center"><span style="color:#dc2626">⊘</span> pytest unavailable in the latest execution</div>'
      : '<div style="font-size:13px;display:flex;gap:.4rem;align-items:center"><span style="color:#16a34a">✓</span> pytest importable</div>');
    const joins = (rep.checks || []).filter(c => c.layer === 'join' && c.check_id !== 'operator_cancel');
    if (joins.length) prereq.push('<div style="font-size:13px;display:flex;gap:.4rem;align-items:center"><span style="color:' + (joins.every(c => c.status === 'pass') ? '#16a34a">✓' : '#dc2626">⊘') + '</span> Registry joins evaluated</div>');
  }
  out.push({ key: 'law-seek', icon: 'scan', kind: 'Composite verification', name: 'Law Seek', provider: 'Project assurance battery',
    state: !sk.available ? ['idle', 'Not declared'] : !rep ? ['idle', 'Not run'] : blocked ? ['blocked', 'Execution blocked'] : (rep.passed ? ['ready', 'Passed'] : ['results', 'Results available']),
    capability: 'Registry joins · Ratchets · Scenarios',
    latest: rep ? { blocked, text: blocked ? 'The test runner could not import pytest. Affected checks cannot establish product conformance.' : (rep.cancelled ? 'Cancelled before every phase ran.' : 'Completed.'),
      stats: [[sum.pass, 'Reported passes'], blocked ? [sum.error, 'Execution errors (recorded as failures)'] : [sum.fail, 'Reported failures']] } : null,
    blocks: [['Execution configuration', '<div class="muted" style="font-size:12px">Available profiles</div><div style="font-size:13px;margin:.15rem 0 .5rem">Quick · Full · Quick + live</div>'
      + (prereq.length ? '<div class="muted" style="font-size:12px;margin-bottom:.2rem">Prerequisites</div>' + prereq.join('') : '')]],
    workspace: 'seek', evidence: 'seek' });
  return out;
}
function asMechDetail(m) {
  const sec = (title, body) => '<div style="border-top:1px solid #e4e4e7;padding:.8rem 0 .2rem"><div style="font-size:14px;font-weight:600;margin-bottom:.35rem">' + escapeHtml(title) + '</div>' + body + '</div>';
  const stat = (n, l, color) => '<div><div style="font-size:20px;font-weight:600' + (color ? ';color:' + color : '') + '">' + escapeHtml(asFmtN(n)) + '</div><div class="muted" style="font-size:12px">' + escapeHtml(l) + '</div></div>';
  const go = (label, href, tid, pre) => '<a href="#/' + href + '" data-testid="' + tid + '"' + (pre ? ' onclick="' + pre + '"' : '') + ' style="display:flex;justify-content:space-between;align-items:center;text-decoration:none;color:#202124;font-size:13px;padding:.32rem 0">' + escapeHtml(label) + '<span class="muted">›</span></a>';
  let h = '<div class="muted" style="font-size:11px;letter-spacing:.05em;text-transform:uppercase">' + escapeHtml(m.kind) + '</div>'
    + '<div style="font-size:17px;font-weight:700;margin-top:.35rem" data-testid="mechanism-name">' + escapeHtml(m.name) + '</div>'
    + '<div class="muted" style="font-size:13px;margin-top:.15rem">' + escapeHtml(m.provider) + '</div>'
    + '<div style="font-size:13px;margin:.6rem 0 .7rem">' + escapeHtml(m.capability) + '</div>';
  if (m.latest) {
    h += '<div data-testid="mechanism-latest" style="border-top:1px solid #e4e4e7;padding:.8rem 0 .4rem"><div style="display:flex;justify-content:space-between;align-items:center"><span style="font-size:11px;font-weight:600;padding:.1rem .5rem;border-radius:999px;'
      + (m.latest.blocked ? 'background:#fee2e2;color:#b91c1c">Execution blocked' : 'background:#f4f4f5;color:#3f3f46">Latest') + '</span><span class="muted" style="font-size:12px">Latest execution</span></div>'
      + '<div style="font-size:13px;margin:.5rem 0">' + escapeHtml(m.latest.text) + '</div>'
      + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:.6rem">' + m.latest.stats.map(x => stat(x[0], x[1])).join('') + '</div></div>';
  } else if (m.stats) {
    h += '<div style="border-top:1px solid #e4e4e7;padding:.8rem 0;display:grid;grid-template-columns:1fr 1fr;gap:.6rem">' + m.stats.map(x => stat(x[0], x[1])).join('') + '</div>';
  }
  if (m.tools) h += '<div data-testid="mechanism-tools">' + sec('Tools', (m.tools.bound.length
      ? m.tools.bound.map(t => '<div style="font-size:13px;padding:.15rem 0"><span class="mono">' + escapeHtml(t[0]) + '</span> <span class="muted" style="font-size:12px">· ' + escapeHtml(t[1].join(', ')) + '</span></div>').join('')
      : '<div class="muted" style="font-size:13px">No check in conjecture.yaml binds one yet.</div>')
    + (m.tools.seen.length ? '<div class="muted" style="font-size:12px;margin-top:.3rem">In the latest report: ' + m.tools.seen.map(escapeHtml).join(' · ') + '</div>' : '')
    + '<div class="muted" style="font-size:12px;margin-top:.3rem">' + escapeHtml(m.tools.how) + ' <a href="#/project-file" style="color:#a1a1aa;text-decoration:none">Project file ›</a> <a href="#/integrations" style="color:#a1a1aa;text-decoration:none">Integrations ›</a></div>') + '</div>';
  (m.blocks || []).forEach(b => { h += sec(b[0], b[1]); });
  if (!m.blocks || !m.blocks.length) h += sec('Mechanism configuration', '<div class="muted" style="font-size:13px">Inspect executable assets, provider configuration, prerequisites and supported verification obligations.</div>');
  h += sec('Related views', go('Assurance plan bindings', 'plan', 'mech-link-plan')
    + go('Executable assets', 'test-assets', 'mech-link-assets')
    + go('Execution history in Evidence', 'evidence-records', 'mech-link-evidence', m.evidence ? "window._asEv=Object.assign(window._asEv||{},{src:'" + m.evidence + "',sel:''})" : '')
    + go('Related findings', 'assurance-gaps', 'mech-link-findings')
    + go('Open the ' + m.name + ' workspace', m.workspace, 'mech-link-workspace'));
  return h;
}
function asMasterDetailShell(id, listW) {
  return '<div style="display:grid;grid-template-columns:minmax(0,' + (listW || 5) + 'fr) minmax(0,7fr);gap:.9rem;align-items:start">'
    + '<div id="' + id + 'List" data-testid="' + id + '-list"></div>'
    + '<div id="' + id + 'Detail" data-testid="' + id + '-detail" style="border:1px solid #e4e4e7;border-radius:.8rem;padding:.9rem 1rem;position:sticky;top:.8rem;max-height:84vh;overflow:auto"></div></div>';
}
const asRow = (on, icon, title, sub, dot, tid, data) => '<button type="button" data-testid="' + tid + '" data-k="' + escapeHtml(data) + '" class="asMdRow" style="all:unset;box-sizing:border-box;display:flex;gap:.55rem;width:100%;cursor:pointer;padding:.6rem .55rem;border-bottom:1px solid #f4f4f5;border-radius:.5rem;' + (on ? 'background:#f4f4f5' : '') + '">'
  + asIco(icon) + '<span style="min-width:0"><span style="display:block;font-size:13px;font-weight:600">' + escapeHtml(title) + '</span>' + sub
  + (dot ? '<span style="display:flex;align-items:center;gap:.3rem;font-size:12px;color:#52525b"><span style="width:6px;height:6px;border-radius:50%;background:' + AS_TONE[dot[0]] + '"></span>' + escapeHtml(dot[1]) + '</span>' : '') + '</span></button>';
async function asMechanisms() {
  const box = document.getElementById('asMechanisms');
  const st = window._asMech || (window._asMech = { q: '', sel: 'architecture-audit' });
  if (!box.querySelector('#asMechQ')) box.innerHTML = '<div class="card"><input class="as-field" id="asMechQ" data-testid="mechanisms-search" type="search" placeholder="Search mechanisms and providers" >'
    + '<div style="border-top:1px solid #e4e4e7;margin-top:.8rem;padding-top:.8rem">' + asMasterDetailShell('mechanisms', 4) + '</div></div>';
  const q0 = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const [s, asm] = await Promise.all([asAssuranceSources(), fetch('/api/assessment' + q0).then(r => r.json()).catch(() => null)]);
  const all = asMechanismList(s);
  // The tools a mechanism uses: the ones the project binds in conjecture.yaml (checks: scan: <tool>,
  // test: <file>), and for scanners the ones the latest report shows. Conjecture runs none of them.
  const cks = (asm && asm.checks) || [], scanTools = Object.keys((s.scanDetail || {}).tools || {});
  all.forEach(m => {
    const T = (bound, how, seen) => { m.tools = { bound, how, seen: seen || [] }; };
    if (m.key === 'security') {
      const bound = Array.from(new Set(cks.filter(c => c.kind === 'scan' && c.scan).map(c => c.scan)));
      T(bound.map(t => [t, cks.filter(c => c.scan === t).map(c => c.name)]),
        'A check binds a scanner by name (checks: scan: semgrep). The project runs it, in CI or through its coding agent, and files the report; Conjecture reads SARIF and its own scan report.', scanTools);
    } else if (m.key === 'regression') {
      const tc = cks.filter(c => c.kind === 'test'), files = Array.from(new Set(tc.flatMap(c => c.test)));
      T(tc.length ? [[files.length + ' test files', [tc.length + ' checks bind them']]] : [],
        'A check binds test files (checks: test: path). The project runs its own test runner; Conjecture reads JUnit XML and its run records.');
    } else if (m.key === 'architecture-audit') {
      const a = s.audit || {}, sm = a.summary || {}, rv = cks.filter(c => c.kind === 'review');
      T((a.available ? [['architecture audit plug-in', [sm.registry_path || 'declared by the project']]] : []).concat(rv.length ? [[rv.length + ' review checks', rv.map(c => c.name).slice(0, 6)]] : []),
        'The audit is a plug-in the project declares (host extensions in conjecture.yaml); a review check binds a person’s review (checks: review: ...). Conjecture runs the plug-in and records its grades.');
    } else if (m.key === 'multi-turn') {
      const h = s.host || {};
      T(h.available ? [['host driver', [h.source || 'declared by the project']], ['Conjecture runner', ['invariants and run budget']]] : [['Conjecture runner', ['invariants and run budget']]],
        'Conjecture runs the scenarios; the project supplies the driver that reaches its system (host: driver in conjecture.yaml).');
    } else if (m.key === 'journeys') {
      const j = s.journeys || {};
      T([['project journey driver', ['journeys: driver in conjecture.yaml']]].concat(j.dir ? [[j.count + ' journeys', [j.dir.replace(/^\/repo\//, '')]]] : []),
        'The project declares the journeys folder, the driver that runs them and the budget a run may spend (journeys: in conjecture.yaml); the console reads their results.');
    } else if (m.key === 'evaluations') {
      const ev = (s.evals || {}).items || [];
      T([['DeepEval', ['grades answer quality when a run includes that stage']], ['code graders', ['retrieval and selection']]],
        'The project’s evaluation suite runs and writes reports' + (ev.length ? ' (' + ev.length + ' read)' : '') + '; Conjecture reads them and, when asked, publishes a summary to MLflow.');
    } else if (m.key === 'law-seek') {
      const sk = s.seek || {};
      T([['pytest', ['runs the battery’s checks']], ['assurance battery', [sk.artifact_dir ? sk.artifact_dir.replace(/^\/repo\//, '') : 'declared by the project']]],
        'A battery the project declares; Conjecture runs it and reads its report.');
    }
  });
  const draw = () => {
    const q = st.q.trim().toLowerCase(), rows = all.filter(m => !q || (m.name + ' ' + m.provider + ' ' + m.kind + ' ' + m.capability).toLowerCase().includes(q));
    if (!rows.some(m => m.key === st.sel)) st.sel = rows.length ? rows[0].key : '';
    document.getElementById('mechanismsList').innerHTML = rows.map(m => asRow(m.key === st.sel, m.icon, m.name, '<span class="muted" style="display:block;font-size:12px">' + escapeHtml(m.provider) + '</span>', m.state, 'mechanism-row-' + m.key, m.key)).join('')
      || '<p class="muted" style="font-size:13px">No mechanism matches.</p>';
    document.querySelectorAll('#mechanismsList .asMdRow').forEach(b => { b.onclick = () => { st.sel = b.getAttribute('data-k'); draw(); }; });
    const m = rows.find(x => x.key === st.sel);
    document.getElementById('mechanismsDetail').innerHTML = m ? asMechDetail(m) : '';
  };
  const q = document.getElementById('asMechQ'); q.value = st.q; q.oninput = e => { st.q = e.target.value; draw(); };
  draw();
}
async function asProviders() {
  const box = document.getElementById('asProviders');
  const s = await asAssuranceSources(), all = asMechanismList(s);
  const groups = [['Conjecture native', m => m.provider === 'Conjecture native', 'Run by Conjecture itself: the runner, its invariants and its run budget.'],
    ['Project-supplied', m => m.provider !== 'Conjecture native' && m.provider !== 'External providers', 'Declared by the project in conjecture.yaml: plug-ins, drivers, suites and batteries Conjecture calls or reads.'],
    ['External', m => m.provider === 'External providers', 'Third-party tools whose reports Conjecture reads.']];
  box.innerHTML = '<div class="card" data-testid="providers">' + groups.map(g => { const ms = all.filter(g[1]); return '<div style="padding:.6rem 0;border-bottom:1px solid #f4f4f5"><div style="font-size:14px;font-weight:600">' + g[0] + ' <span class="muted" style="font-weight:400;font-size:12px">· ' + ms.length + '</span></div><div class="muted" style="font-size:12px;margin:.15rem 0 .4rem">' + g[2] + '</div>'
    + ms.map(m => '<a href="#/mechanisms" onclick="window._asMech=Object.assign(window._asMech||{},{sel:\'' + m.key + '\',q:\'\'})" style="display:flex;gap:.5rem;align-items:center;text-decoration:none;color:#202124;font-size:13px;padding:.25rem 0">' + asIco(m.icon) + escapeHtml(m.name) + '<span class="muted" style="font-size:12px">· ' + escapeHtml(m.provider) + '</span></a>').join('') + '</div>'; }).join('')
    + '<div class="muted" style="font-size:12px;margin-top:.6rem">Where each provider is configured: <a href="#/integrations">Integrations</a> · <a href="#/project-file">Project file</a></div></div>';
}
async function asTestAssets() {
  const box = document.getElementById('asTestAssets');
  const [s, fx] = await Promise.all([asAssuranceSources(), asJ('/api/catalog/fixtures')]);
  const ri = s.regInv || {}, j = s.journeys || {}, items = (fx && fx.items) || [];
  const undescribed = items.filter(x => !String(x.description || '').trim()).length;
  const stat = (n, l) => '<div><div style="font-size:20px;font-weight:600">' + asFmtN(n) + '</div><div class="muted" style="font-size:12px">' + l + '</div></div>';
  const row = (icon, title, sub, href, tid) => '<a href="#/' + href + '" data-testid="' + tid + '" style="display:flex;gap:.6rem;align-items:center;text-decoration:none;color:#202124;padding:.7rem .2rem;border-bottom:1px solid #f4f4f5">' + asIco(icon)
    + '<span style="flex:1"><span style="display:block;font-size:13px;font-weight:600">' + title + '</span><span class="muted" style="font-size:12px">' + sub + '</span></span><span class="muted">›</span></a>';
  box.innerHTML = '<div class="card" data-testid="test-assets"><div class="muted" style="font-size:12px">Discover the executable and supporting assets available to your assurance plan. An asset is a definition; running it produces evidence.</div>'
    + '<div data-testid="test-assets-counts" style="display:grid;grid-template-columns:repeat(3,1fr);gap:.6rem;margin:.7rem 0;padding-bottom:.7rem;border-bottom:1px solid #e4e4e7">' + stat(ri.tests, 'Regression tests') + stat(fx ? fx.count : null, 'Fixtures') + stat(j.count, 'Journeys') + '</div>'
    + row('flask', 'Test suites', asFmtN(ri.files) + ' files', 'regressions', 'asset-suites')
    + row('turns', 'Behavioural scenarios', 'Authored scenarios and portable scripts', 'candidates', 'asset-scenarios')
    + row('route', 'Use-case journeys', asFmtN(j.count) + ' definitions', 'journeys', 'asset-journeys')
    + row('brain', 'Evaluation datasets', 'Golden cases and evaluation corpora', 'content', 'asset-datasets')
    + row('db', 'Fixtures', asFmtN(items.length) + ' assets' + (undescribed ? ' · ' + undescribed + ' missing descriptions' : ''), 'fixtures', 'asset-fixtures')
    + row('check', 'Assessment criteria', 'Architecture audit and other project-defined criteria', 'architecture-audit', 'asset-criteria') + '</div>';
}
/* Evidence: one record per execution, whichever provider made it. */
function asEvidenceRecords(s) {
  const out = [];
  ((s.runs || {}).items || []).forEach(r => {
    const failed = Number(r.failures || 0) + Number(r.errors || 0), explicit = typeof r.passed === 'number' ? r.passed : null;
    out.push({ id: 'regression:' + r.file, src: 'regression', icon: 'flask', kind: 'Test execution', at: r.ran_at,
      name: (r.source === 'nightly' ? 'Nightly' : (r.source || 'Recorded')) + ' regression ' + (r.mode === 'full' ? 'suite' : 'run' + (r.mode ? ' (' + r.mode + ')' : '')),
      sub: asFmtN(failed) + ' reported failures', commit: r.commit, source: r.url ? 'CI run' : (r.source || 'Regression suite'),
      stats: [[r.tests_run, 'Reported tests'], [failed, 'Reported failures', failed ? '#dc2626' : ''], [r.baseline, 'Reported baseline count'], [explicit, 'Explicit passing outcomes']],
      limitation: explicit == null ? 'Failure-only reporting cannot establish explicit passing outcomes.' : '',
      scope: asFmtN(r.tests_run) + ' tests', complete: r.complete == null ? null : !!r.complete, view: 'run-records', obs: { kind: 'regression', ref: r.file } });
  });
  ((s.scans || {}).scans || []).forEach(r => {
    const sm = r.summary || {}, open = ['high', 'medium', 'low', 'info'].reduce((a, k) => a + Number(sm[k] || 0), 0);
    out.push({ id: 'security:' + r.name, src: 'security', icon: 'shield', kind: 'Security analysis', name: 'Security scan', at: r.created_at,
      sub: asFmtN(r.total) + ' candidates · ' + open + ' open', source: 'Security scan',
      stats: [[r.total, 'Scan candidates'], [open, 'Open candidates'], [sm.high, 'High severity', sm.high ? '#dc2626' : ''], [sm.medium, 'Medium severity', sm.medium ? '#c2410c' : '']],
      note: 'Candidate weaknesses are not automatically confirmed findings.', scope: asFmtN(r.total) + ' candidates', complete: null, view: 'security', obs: { kind: 'security', ref: r.name } });
  });
  ((s.evals || {}).items || []).forEach(r => {
    const rt = r.rates || {}, pct = v => (typeof v === 'number' ? Math.round(v * 100) + '%' : '—');
    const suite = String(r.suite || 'model').replace(/_/g, ' ');
    out.push({ id: 'evaluation:' + r.file, src: 'evaluation', icon: 'brain', kind: 'Model evaluation', name: suite.charAt(0).toUpperCase() + suite.slice(1) + ' evaluation', at: r.ran_at,
      sub: asFmtN(r.passed) + ' / ' + asFmtN(r.cases) + ' cases passed', source: r.candidate ? 'Candidate ' + r.candidate : 'Evaluation suite',
      ratio: [r.passed, r.cases], rates: [['Top-1 expected source', pct(rt.top1)], ['Acceptable hit', pct(rt.acceptable_hit)], ['Forbidden selection', pct(rt.forbidden_selection)], ['Abstained when instructed', pct(rt.abstention_correct)], ['Model calls', asFmtN(r.model_calls)]],
      scope: asFmtN(r.cases) + ' cases', complete: null, view: 'content' });
  });
  const rep = (s.seek || {}).report;
  if (rep) {
    const sm = rep.summary || {}, rs = rep.reported_summary, blocked = asSeekBlocked(rep), n = (rep.checks || []).length;
    const line = x => asFmtN(x.pass) + ' pass · ' + asFmtN(x.fail) + ' fail · ' + asFmtN(x.error) + ' error · ' + asFmtN(x.skip) + ' skipped';
    out.push({ id: 'seek:latest', src: 'seek', icon: 'scan', kind: 'Composite verification', name: 'Law Seek', at: rep.finished_at || rep.started_at,
      sub: blocked ? 'Execution environment issue' : line(sm), source: 'Law Seek',
      headline: blocked ? ['Execution environment issue', 'Missing pytest dependency reported across affected ratchet checks.'] : null,
      raw: (rs ? 'Recorded: ' + line(rs) + '. Read by what each check did: ' + line(sm) + '.' : 'Recorded: ' + line(sm) + '.') + (rep.cancelled ? ' Cancelled before every phase ran.' : ''),
      scope: asFmtN(n) + ' checks', complete: !rep.cancelled, view: 'seek', obs: { kind: 'seek', rows: rep.checks || [] } });
  }
  const ar = (s.audit || {}).report;
  if (ar) {
    const g = String(ar.overall_grade || '');
    out.push({ id: 'audit:latest', src: 'audit', icon: 'audit', kind: 'Architecture assessment', name: 'Architecture audit v' + (ar.audit_version || '?'), at: ar.ran_at,
      sub: g ? g.charAt(0).toUpperCase() + g.slice(1) : 'No grade', source: 'Architecture audit v' + (ar.audit_version || '?'),
      grade: g, gradeNote: asFmtN((ar.results || []).length) + ' assessment concepts across ' + asFmtN((ar.parameters || []).length) + ' architecture parameters.',
      scope: asFmtN((ar.results || []).length) + ' concepts', complete: null, view: 'architecture-audit', obs: { kind: 'audit', rows: ar.results || [] } });
  }
  return out.sort((a, b) => String(b.at || '').localeCompare(String(a.at || '')));
}
const AS_EV_SOURCES = [['regression', 'Regression suite'], ['security', 'Security scans'], ['evaluation', 'Model evaluations'], ['seek', 'Law Seek'], ['audit', 'Architecture audit']];
function asEvidenceDetail(r) {
  const sec = (title, body) => '<div style="border-top:1px solid #e4e4e7;padding:.75rem 0 .2rem"><div style="font-size:14px;font-weight:600;margin-bottom:.3rem">' + escapeHtml(title) + '</div>' + body + '</div>';
  const kv = (k, v, muted) => '<div style="display:flex;justify-content:space-between;gap:1rem;font-size:13px;padding:.12rem 0"><span class="muted">' + escapeHtml(k) + '</span><span' + (muted ? ' class="muted"' : '') + ' style="text-align:right">' + escapeHtml(v) + '</span></div>';
  const stat = x => '<div><div style="font-size:20px;font-weight:600' + (x[2] ? ';color:' + x[2] : '') + '">' + escapeHtml(asFmtN(x[0])) + '</div><div class="muted" style="font-size:12px">' + escapeHtml(x[1]) + '</div></div>';
  let h = '<div class="muted" style="font-size:11px;letter-spacing:.05em;text-transform:uppercase">' + escapeHtml(r.kind) + '</div>'
    + '<div style="font-size:17px;font-weight:700;margin-top:.35rem" data-testid="evidence-name">' + escapeHtml(r.name) + '</div>'
    + '<div class="muted" style="font-size:13px;margin:.15rem 0 .7rem">' + escapeHtml(asWhen(r.at)) + '</div><div data-testid="evidence-body" style="border-top:1px solid #e4e4e7;padding:.8rem 0">';
  if (r.headline) h += '<div style="font-size:16px;font-weight:600;color:#dc2626">' + escapeHtml(r.headline[0]) + '</div><div style="font-size:13px;margin:.3rem 0">' + escapeHtml(r.headline[1]) + '</div>';
  if (r.raw) h += '<div class="muted" style="font-size:12px">' + escapeHtml(r.raw) + '</div>';
  if (r.stats) h += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:.6rem">' + r.stats.map(stat).join('') + '</div>';
  if (r.ratio) { const p = r.ratio[1] ? Math.round(100 * r.ratio[0] / r.ratio[1]) : 0;
    h += '<div style="font-size:20px;font-weight:600">' + asFmtN(r.ratio[0]) + ' / ' + asFmtN(r.ratio[1]) + '</div><div class="muted" style="font-size:12px">Cases passed</div>'
      + '<div style="display:flex;height:7px;border-radius:999px;overflow:hidden;margin:.45rem 0 .4rem"><span style="width:' + p + '%;background:#16a34a"></span><span style="flex:1;background:#dc2626"></span></div>'
      + r.rates.map(x => kv(x[0], x[1])).join(''); }
  if (r.grade) h += '<div style="font-size:18px;font-weight:600">' + escapeHtml(r.grade.charAt(0).toUpperCase() + r.grade.slice(1)) + '</div><div class="muted" style="font-size:12px">Reported assessment grade</div><div style="font-size:13px;margin-top:.3rem">' + escapeHtml(r.gradeNote) + '</div>';
  if (r.note) h += '<div class="muted" style="font-size:12px;margin-top:.4rem">' + escapeHtml(r.note) + '</div>';
  if (r.limitation) h += '<div data-testid="evidence-limitation" style="margin-top:.6rem;background:#f4f4f5;border-radius:.6rem;padding:.55rem .7rem;font-size:13px"><div style="font-weight:600">Evidence limitation</div><div class="muted" style="font-size:12px">' + escapeHtml(r.limitation) + '</div></div>';
  h += '</div>';
  h += sec('Provenance', kv('Commit', r.commit || 'Not supplied', !r.commit) + kv('Source', r.source || 'Not supplied', !r.source));
  const age = asAgeDays(r.at);
  h += '<div data-testid="evidence-assessment">' + sec('Evidence assessment',
    kv('Provenance', r.commit ? 'Commit recorded' : 'No commit recorded', !r.commit)
    + kv('Freshness', age == null ? 'No time recorded' : (age === 0 ? 'Today' : age + (age === 1 ? ' day old' : ' days old')), age == null)
    + kv('Scope', r.scope || 'Not recorded', !r.scope)
    + kv('Completeness', r.complete == null ? 'Not recorded' : (r.complete ? 'Complete' : 'Incomplete'), r.complete == null)
    + kv('Sufficiency', 'Judged per check, against the plan', true)) + '</div>';
  const go = (label, href, tid) => '<a href="#/' + href + '" data-testid="' + tid + '" style="display:flex;justify-content:space-between;text-decoration:none;color:#202124;font-size:13px;padding:.32rem 0">' + escapeHtml(label) + '<span class="muted">›</span></a>';
  // A record's own observations open here, beside the record: leaving for the scanner's workspace
  // lost the place and showed that workspace's latest report, not this one. The workspace stays one
  // link away, opened on this same report.
  const obs = r.obs
    ? '<details data-testid="evidence-observations" data-k="' + escapeHtml(r.id) + '" style="font-size:13px;padding:.32rem 0"><summary style="cursor:pointer;display:flex;justify-content:space-between">Individual observations<span class="muted">⌄</span></summary><div data-testid="evidence-observations-body" style="margin-top:.4rem"></div></details>'
    : go('Individual observations', r.view, 'evidence-link-observations');
  h += '<div style="border-top:1px solid #e4e4e7;padding-top:.4rem">' + obs + go('Supported assurance obligations', 'plan', 'evidence-link-plan') + go('Related findings', 'assurance-gaps', 'evidence-link-findings') + '</div>';
  return h;
}
async function asEvidence() {
  const box = document.getElementById('asEvidence');
  const st = window._asEv || (window._asEv = { src: '', sel: '' });
  if (!box.querySelector('#asEvSrc')) box.innerHTML = '<div class="card"><select id="asEvSrc" data-testid="evidence-source" style="width:100%;padding:.45rem .8rem;font-size:13px;border:1px solid #e4e4e7;border-radius:999px;background:#fff">'
    + '<option value="">All sources</option>' + AS_EV_SOURCES.map(x => '<option value="' + x[0] + '">' + x[1] + '</option>').join('') + '</select>'
    + '<div style="border-top:1px solid #e4e4e7;margin-top:.8rem;padding-top:.8rem">' + asMasterDetailShell('evidence', 4) + '</div></div>';
  const all = asEvidenceRecords(await asAssuranceSources());
  const draw = () => {
    // All sources: the latest record of each source. One source: every record it holds.
    let rows = st.src ? all.filter(r => r.src === st.src) : AS_EV_SOURCES.map(x => all.find(r => r.src === x[0])).filter(Boolean);
    if (!rows.some(r => r.id === st.sel)) st.sel = rows.length ? rows[0].id : '';
    document.getElementById('evidenceList').innerHTML = rows.map(r => asRow(r.id === st.sel, r.icon, r.name, '<span class="muted" style="display:block;font-size:12px">' + escapeHtml(asWhen(r.at)) + '</span><span style="display:block;font-size:12px">' + escapeHtml(r.sub) + '</span>', null, 'evidence-row-' + r.src, r.id)).join('')
      || '<p class="muted" style="font-size:13px">No execution record from this source.</p>';
    document.querySelectorAll('#evidenceList .asMdRow').forEach(b => { b.onclick = () => { st.sel = b.getAttribute('data-k'); draw(); }; });
    const r = rows.find(x => x.id === st.sel);
    document.getElementById('evidenceDetail').innerHTML = r ? asEvidenceDetail(r) : '';
    const od = document.querySelector('#evidenceDetail [data-testid="evidence-observations"]');
    if (od) od.ontoggle = () => { if (od.open && !od.dataset.read) { od.dataset.read = '1'; asRecordObservations(r, od.querySelector('[data-testid="evidence-observations-body"]')); } };
  };
  const sel = document.getElementById('asEvSrc'); sel.value = st.src; sel.onchange = e => { st.src = e.target.value; st.sel = ''; draw(); };
  draw();
}
// One record's own observations, read in place beside it: a scan's candidates, a run's failed and
// errored tests, an observation's checks, an audit's results. What did not pass comes first; the
// full record in its own workspace stays one link away.
const AS_OBS_TONE = { high: '#dc2626', failed: '#dc2626', fail: '#dc2626', error: '#b45309', errored: '#b45309', medium: '#c2410c', partial: '#b45309', low: '#52525b', info: '#71717a', pass: '#047857', skip: '#71717a' };
function asObsTable(rows, more) {
  return rows.length ? '<table style="width:100%;font-size:12px;border-collapse:collapse">' + rows.map(x => '<tr data-testid="evidence-observation" style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.3rem .4rem .3rem 0;white-space:nowrap;color:' + (AS_OBS_TONE[x[0]] || '#52525b') + ';font-weight:600">' + escapeHtml(x[0]) + '</td>'
    + '<td style="padding:.3rem 0"><div style="word-break:break-word">' + escapeHtml(x[1]) + '</div>' + (x[2] ? '<div class="muted mono" style="font-size:11px;word-break:break-all">' + escapeHtml(x[2]) + '</div>' : '') + '</td></tr>').join('') + '</table>'
    + (more > 0 ? '<div class="muted" style="font-size:12px;margin-top:.3rem">' + more + ' more in the full record.</div>' : '') : '';
}
async function asRecordObservations(r, box) {
  if (!box || !r.obs) return;
  const o = r.obs, N = 25;
  const full = (label, href, onclick) => '<a href="#/' + href + '" data-testid="evidence-open-full" style="display:flex;justify-content:space-between;text-decoration:none;color:#202124;font-size:13px;padding:.32rem 0;margin-top:.2rem">' + escapeHtml(label) + '<span class="muted">›</span></a>';
  const note = t => '<div class="muted" style="font-size:12px;margin-top:.35rem">' + escapeHtml(t) + '</div>';
  let h = '';
  if (o.kind === 'security') {
    asReading(box, 'Reading this scan’s candidates…');
    const rep = await fetch('/api/security-scans/' + encodeURIComponent(o.ref)).then(x => x.json()).catch(() => null);
    if (!rep || !Array.isArray(rep.findings)) { box.innerHTML = note('This report could not be read.'); return; }
    const open = rep.findings.filter(x => !x.triage);
    h = (asObsTable(open.slice(0, N).map(x => [x.severity || '', x.message || x.rule || '', (x.tool ? x.tool + ' ' : '') + (x.rule || '') + ' · ' + (x.file || '') + (x.line ? ':' + x.line : '')]), open.length - N) || note('No open candidate in this scan.'))
      + note((rep.findings.length - open.length) + ' triaged as findings or non-findings. Candidates, not confirmed findings.') + full('Full scan report', 'security');
    box.innerHTML = h;
    const a = box.querySelector('[data-testid="evidence-open-full"]'); if (a) a.onclick = () => { window._secSelected = o.ref; };
    return;
  }
  if (o.kind === 'regression') {
    asReading(box, 'Reading this run’s outcomes…');
    const rr = await fetch('/api/catalog/regression-runs/' + encodeURIComponent(o.ref)).then(x => x.ok ? x.json() : null).catch(() => null);
    if (!rr) { box.innerHTML = note('This run record could not be read.'); return; }
    const rows = [...(rr.failed || []).map(t => ['failed', t, '']), ...(rr.errored || []).map(t => ['error', t, ''])];
    h = (asObsTable(rows.slice(0, N), rows.length - N) || note('The run records no failed or errored test.'))
      + note('The record lists failures and errors only; a test not listed is not shown as passed.') + full('Regression run records', 'run-records');
  } else if (o.kind === 'seek') {
    const rank = { fail: 0, error: 1, partial: 2, skip: 3, pass: 4 };
    const rows = [...o.rows].sort((a, b) => (rank[a.status] ?? 2) - (rank[b.status] ?? 2));
    const by = {}; rows.forEach(c => { by[c.status] = (by[c.status] || 0) + 1; });
    h = (asObsTable(rows.filter(c => c.status !== 'pass').slice(0, N).map(c => [c.status || '', c.title || c.check_id || '', [c.layer, c.registry_id, c.detail].filter(Boolean).join(' · ')]), rows.filter(c => c.status !== 'pass').length - N) || note('Every check passed.'))
      + note(Object.entries(by).map(([k, v]) => v + ' ' + k).join(' · ')) + full('Law Seek observation', 'seek');
  } else if (o.kind === 'audit') {
    const rows = [...o.rows].sort((a, b) => (a.grade === 'pass') - (b.grade === 'pass'));
    h = (asObsTable(rows.slice(0, N).map(x => [x.grade || x.status || '', asHumanize(x.concept_id || ''), [x.parameter, x.subject].filter(Boolean).join(' · ')]), rows.length - N) || note('The audit recorded no result.'))
      + full('Architecture audit', 'architecture-audit');
  }
  box.innerHTML = h;
}
async function asEvidenceArtifacts() {
  const box = document.getElementById('asEvidenceArtifacts');
  const all = asEvidenceRecords(await asAssuranceSources());
  const name = id => id.slice(id.indexOf(':') + 1);
  box.innerHTML = '<div class="card" data-testid="evidence-artifacts"><div class="muted" style="font-size:12px;margin-bottom:.4rem">The stored record behind each execution. Opening one shows it as an execution record.</div>'
    + '<table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr class="muted" style="font-size:12px;text-align:left"><th style="padding:.3rem">Artifact</th><th>Source</th><th>Recorded</th></tr></thead><tbody>'
    + all.map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.35rem .3rem"><a href="#/evidence-records" class="mono" style="font-size:12px" onclick="window._asEv={src:\'' + r.src + '\',sel:\'' + escapeHtml(r.id).replace(/'/g, '') + '\'}">' + escapeHtml(name(r.id) === 'latest' ? 'latest' : name(r.id)) + '</a></td><td>' + escapeHtml(r.name) + '</td><td class="muted">' + escapeHtml(asWhen(r.at)) + '</td></tr>').join('')
    + '</tbody></table></div>';
}
async function asEvidenceQuality() {
  const box = document.getElementById('asEvidenceQuality');
  const all = asEvidenceRecords(await asAssuranceSources());
  const cell = (ok, yes, no) => '<td style="padding:.35rem .3rem;color:' + (ok === null ? '#a1a1aa' : ok ? '#16a34a' : '#b45309') + '">' + (ok === null ? 'Not recorded' : ok ? yes : no) + '</td>';
  box.innerHTML = '<div class="card" data-testid="evidence-quality"><div class="muted" style="font-size:12px;margin-bottom:.4rem">What each source can and cannot establish, read from its latest record.</div>'
    + '<table style="width:100%;border-collapse:collapse;font-size:13px"><thead><tr class="muted" style="font-size:12px;text-align:left"><th style="padding:.3rem">Source</th><th>Records</th><th>Latest</th><th>Commit</th><th>Complete</th><th>Limitation</th></tr></thead><tbody>'
    + AS_EV_SOURCES.map(x => { const rs = all.filter(r => r.src === x[0]), r = rs[0]; if (!r) return '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.35rem .3rem">' + x[1] + '</td><td>0</td><td class="muted" colspan="4">No record</td></tr>';
      const lim = r.limitation || (r.headline ? r.headline[1] : '') || r.note || '';
      return '<tr data-testid="evidence-quality-' + x[0] + '" style="border-top:1px solid #f4f4f5"><td style="padding:.35rem .3rem">' + x[1] + '</td><td>' + rs.length + '</td><td class="muted">' + escapeHtml(asWhen(r.at)) + '</td>'
        + cell(r.commit ? true : false, 'Recorded', 'Not supplied') + cell(r.complete, 'Yes', 'No') + '<td class="muted" style="font-size:12px">' + escapeHtml(lim) + '</td></tr>'; }).join('')
    + '</tbody></table></div>';
}
/* Architecture audit workspace: tabs over one record. The criteria read as a parameter list with
   the selected parameter on the right; the question is the registry's own wording. */
const AS_GRADE_TONE = { pass: '#16a34a', partial: '#c2410c', fail: '#dc2626' };
function asAuditWorkspace(data) {
  const st = window._asAa || (window._asAa = { tab: 'overview', param: '' });
  const reg = data.registry || {}, rep = data.report || {}, sm = data.summary || {};
  const params = reg.parameters || [], concepts = reg.concepts || [], results = rep.results || [];
  const res = {}; results.forEach(r => { res[r.concept_id] = r; });
  const grade = String(rep.overall_grade || '');
  const cap = x => x ? x.charAt(0).toUpperCase() + x.slice(1) : '';
  asRegistry().then(r => { const el = document.getElementById('auditProvider'); if (el) el.textContent = asProjectLabel(r) + ' project plug-in · v' + (reg.audit_version || sm.audit_version || '?'); }).catch(() => {});
  const stat = (n, l, color) => '<div><div style="font-size:20px;font-weight:600' + (color ? ';color:' + color : '') + '">' + escapeHtml(String(n)) + '</div><div class="muted" style="font-size:12px">' + l + '</div></div>';
  document.getElementById('auditHeadStats').innerHTML = stat(concepts.length || sm.concept_count || 0, 'Assessment concepts') + stat(params.length || sm.parameter_count || 0, 'Parameters')
    + stat(grade ? cap(grade) : 'Not run', 'Latest grade', AS_GRADE_TONE[grade] || '#71717a');
  const tabs = [['overview', 'Overview'], ['criteria', 'Criteria'], ['configuration', 'Configuration'], ['execution', 'Execution'], ['doctrine', 'Doctrine']];
  const showTab = () => {
    document.getElementById('auditTabs').innerHTML = tabs.map(t => '<button type="button" data-aat="' + t[0] + '" data-testid="audit-tab-' + t[0] + '" style="all:unset;cursor:pointer;font-size:13px;padding:.3rem .7rem;border-radius:.5rem;' + (st.tab === t[0] ? 'background:#f4f4f5;font-weight:600' : '') + '">' + t[1] + '</button>').join('');
    document.querySelectorAll('#auditTabs [data-aat]').forEach(b => { b.onclick = () => { st.tab = b.getAttribute('data-aat'); showTab(); }; });
    document.querySelectorAll('#view-architecture-audit [data-aapane]').forEach(p => { p.style.display = p.getAttribute('data-aapane') === st.tab ? '' : 'none'; });
  };
  window.asAuditTab = t => { st.tab = t; showTab(); };
  showTab();
  const ofParam = pid => concepts.filter(c => c.parameter === pid);
  const pGrade = pid => { const gs = ofParam(pid).map(c => (res[c.id] || {}).grade).filter(Boolean); return !gs.length ? '' : gs.includes('fail') ? 'fail' : gs.includes('partial') ? 'partial' : 'pass'; };
  document.getElementById('auditOverview').innerHTML = '<div data-testid="audit-overview" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(13rem,1fr));gap:.4rem">'
    + params.map(p => { const g = pGrade(p.id); return '<button type="button" onclick="window._asAa.param=\'' + p.id + '\';asAuditTab(\'criteria\');asAuditCriteriaDraw()" style="all:unset;cursor:pointer;border:1px solid #e4e4e7;border-radius:.6rem;padding:.5rem .65rem">'
      + '<div style="font-size:13px;font-weight:600">' + escapeHtml(p.title || p.id) + '</div><div class="muted" style="font-size:12px">' + ofParam(p.id).length + ' concepts · <span style="color:' + (AS_GRADE_TONE[g] || '#71717a') + '">' + (g ? cap(g) : 'not assessed') + '</span></div></button>'; }).join('') + '</div>';
  window.asAuditCriteriaDraw = () => {
    if (!params.some(p => p.id === st.param)) st.param = params.length ? params[0].id : '';
    const p = params.find(x => x.id === st.param);
    const list = '<div class="muted" style="font-size:11px;letter-spacing:.05em;text-transform:uppercase;margin-bottom:.3rem">Assessment parameters</div>'
      + params.map(x => '<button type="button" data-aap="' + x.id + '" data-testid="audit-param-' + x.id + '" style="all:unset;box-sizing:border-box;display:block;width:100%;cursor:pointer;font-size:13px;padding:.35rem .5rem;border-radius:.45rem;' + (x.id === st.param ? 'background:#f4f4f5' : '') + '">' + escapeHtml(x.title || x.id) + '</button>').join('');
    let d = '';
    if (p) {
      const cs = ofParam(p.id), sec = (t, b) => '<div style="border-top:1px solid #e4e4e7;padding:.7rem 0 .2rem"><div style="font-size:14px;font-weight:600;margin-bottom:.3rem">' + t + '</div>' + b + '</div>';
      const limits = [];
      cs.forEach(c => { const r = res[c.id] || {}; (r.findings || []).forEach(f => limits.push(escapeHtml(f.message || f.code || ''))); (r.open_questions_for_depth || []).forEach(q => limits.push('Open question: ' + escapeHtml(q))); });
      d = '<div style="font-size:16px;font-weight:700" data-testid="audit-param-title">' + escapeHtml(p.title || p.id) + '</div><div class="muted" style="font-size:12px">Selected assessment parameter</div>'
        + '<div style="font-size:13px;margin:.45rem 0 .7rem">' + escapeHtml(p.question || '') + '</div>'
        + sec('Assessment concepts', cs.length ? cs.map(c => { const r = res[c.id] || {}; return '<div style="font-size:13px;padding:.12rem 0;display:flex;justify-content:space-between;gap:.6rem"><span>' + escapeHtml(c.title || c.id) + '</span><span class="muted" style="font-size:12px;white-space:nowrap">'
          + (r.grade ? '<span style="color:' + (AS_GRADE_TONE[r.grade] || '#71717a') + '">' + cap(r.grade) + '</span> · ' + asFmtN(r.passed_count) + ' / ' + asFmtN(r.criteria_count) + ' criteria' : 'not assessed') + '</span></div>'; }).join('') : '<div class="muted" style="font-size:13px">No concept assesses this parameter yet.</div>')
        + sec('Related engineering knowledge', '<div class="muted" style="font-size:13px">Foundation principles, applicable laws and project-specific doctrine.</div>'
          + ['bok-laws', 'Principles, laws, invariants and constraints', 'engineering-context', 'Engineering context'].reduce((a, x, i, arr) => i % 2 ? a : a + '<a href="#/' + x + '" style="display:flex;justify-content:space-between;text-decoration:none;color:#202124;font-size:13px;padding:.28rem 0">' + arr[i + 1] + '<span class="muted">›</span></a>', ''))
        + sec('Assessment limitations', limits.length ? '<ul data-testid="audit-param-limits" style="margin:.1rem 0;padding-left:1.1rem;font-size:13px">' + limits.slice(0, 8).map(x => '<li>' + x + '</li>').join('') + '</ul>' : '<div class="muted" style="font-size:13px" data-testid="audit-param-limits">None recorded in the latest run.</div>')
        + '<details data-testid="audit-param-criteria" style="border-top:1px solid #e4e4e7;padding:.6rem 0 .2rem"><summary style="cursor:pointer;font-size:13px">Inspect criteria</summary>'
        + cs.map(c => (((res[c.id] || {}).criteria) || []).map(k => '<div style="font-size:12px;padding:.2rem 0"><span style="color:' + (k.passed ? '#16a34a">✓' : '#dc2626">✗') + '</span> <span class="mono">' + escapeHtml(k.id) + '</span> <span class="muted">' + escapeHtml(k.evidence || k.detail || '') + '</span></div>').join('')).join('') + '</details>'
        + '<a href="#/evidence-records" onclick="window._asEv={src:\'audit\',sel:\'\'}" style="display:flex;justify-content:space-between;text-decoration:none;color:#202124;font-size:13px;padding:.32rem 0">View latest report in Evidence<span class="muted">›</span></a>'
        + '<a href="#" onclick="asAuditTab(\'doctrine\');return false" style="display:flex;justify-content:space-between;text-decoration:none;color:#202124;font-size:13px;padding:.32rem 0">View reference doctrine<span class="muted">›</span></a>';
    }
    document.getElementById('auditCriteria').innerHTML = '<div style="display:grid;grid-template-columns:minmax(0,4fr) minmax(0,7fr);gap:.9rem;align-items:start"><div data-testid="audit-params">' + list + '</div>'
      + '<div data-testid="audit-param-detail" style="border:1px solid #e4e4e7;border-radius:.8rem;padding:.9rem 1rem">' + d + '</div></div>';
    document.querySelectorAll('#auditCriteria [data-aap]').forEach(b => { b.onclick = () => { st.param = b.getAttribute('data-aap'); window.asAuditCriteriaDraw(); }; });
  };
  window.asAuditCriteriaDraw();
}
/* Assurance campaigns: independent undertakings against one system under assurance. A campaign has
   its own scope, knowledge selection, policy, checks and acceptance, in a plan a person confirms;
   each execution of the confirmed plan is recorded and compared with the one before. The campaign
   chosen here is the one the Plan and Posture read. */
// Campaigns belong to the project chosen in the sidebar: every request names it.
const asCpQ = () => window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
const asCpBody = o => JSON.stringify(window._asProject ? { ...o, project: window._asProject } : o);
const asCpKey = () => 'conjecture.campaign' + (window._asProject ? ':' + window._asProject : '');
const AS_READ_FAILED = 'The console did not answer this read. Reload the page to try again.';
const asCampaigns = () => fetch('/api/campaigns' + asCpQ()).then(r => r.status >= 500 ? Promise.reject(r.status) : r.json())
  .catch(() => ({ available: false, campaigns: [], error: AS_READ_FAILED }));
const asCampaignData = id => fetch('/api/campaigns/' + encodeURIComponent(id || 'project') + asCpQ()).then(r => r.status >= 500 ? Promise.reject(r.status) : r.json())
  .catch(() => ({ ok: false, error: AS_READ_FAILED }));
// The campaign is chosen, never assumed: with none chosen, Posture and the Plan say so and stay empty.
function asSelectedCampaign(list) {
  let id = window._asCampaign != null ? window._asCampaign : (localStorage.getItem(asCpKey()) || '');
  if (list && id && !list.some(c => c.id === id)) id = '';
  window._asCampaign = id; return id;
}
// A spinner in a panel while it reads: selecting a campaign re-reads its plan and evidence, which
// takes a moment, and a blank panel reads as broken.
function asReading(box, what) {
  if (!box) return;
  if (!document.getElementById('asSpinStyle')) document.head.insertAdjacentHTML('beforeend', '<style id="asSpinStyle">@keyframes asSpin{to{transform:rotate(360deg)}}.as-spin{display:inline-block;width:12px;height:12px;border:2px solid #e4e4e7;border-top-color:#202124;border-radius:50%;animation:asSpin .8s linear infinite;vertical-align:-2px}</style>');
  const line = '<div class="card muted" data-testid="as-reading" style="font-size:13px;display:flex;align-items:center;gap:.5rem"><span class="as-spin"></span>' + escapeHtml(what) + '</div>';
  // A page already on screen stays, dimmed, under the reading line until its replacement is
  // rendered: switching campaign or project never blanks the page while the next one is read.
  const shown = [...box.children].filter(c => c.dataset.testid !== 'as-reading');
  // One reading line per page: when the page (or another panel on it) already says it is reading,
  // this panel only dims what it shows. Two spinners for one wait read as two things going on.
  const page = box.closest('.app-view'), other = page && [...page.querySelectorAll('[data-testid=as-reading]')].find(r => !box.contains(r));
  if (other) { shown.forEach(c => { c.style.opacity = '.55'; c.style.pointerEvents = 'none'; }); return; }
  if (!shown.length) { box.innerHTML = line; return; }
  box.querySelectorAll(':scope > [data-testid=as-reading]').forEach(c => c.remove());
  shown.forEach(c => { c.style.opacity = '.55'; c.style.pointerEvents = 'none'; });
  box.insertAdjacentHTML('afterbegin', line);
}
function asSelectCampaign(id, then) {
  window._asCampaign = id; localStorage.setItem(asCpKey(), id);
  asCampaignPicker();
  if (then) then();
}
// The campaign a stage page shows, named in its section bar (chosen on its card in Campaigns).
async function asCampaignPicker() {
  const name = document.getElementById('asCampaignName');
  if (!name) return;
  const d = await asCampaigns(), list = d.campaigns || [], id = asSelectedCampaign(list);
  const c = list.find(x => x.id === id);
  name.textContent = c ? c.name : 'none selected';
  name.style.fontWeight = c ? '600' : '400';
  const strip = document.getElementById('asCampaignStrip');
  if (!c || !strip) return;
  const stage = strip.dataset.stage, cd = await asCampaignData(id).catch(() => null);
  // Only the newest render lands: the person may have moved to another stage meanwhile.
  if (!cd || document.getElementById('asCampaignStrip') !== strip) return;
  const st = cd.state || {}, idn = st.identities || {}, meta = document.getElementById('asCampaignMeta');
  if (meta) meta.textContent = [idn.baseline_version ? 'Baseline v' + idn.baseline_version : 'No baseline accepted', 'Plan v' + (cd.campaign || {}).plan_version].join(' \u00b7 ');
  strip.innerHTML = (stage === 'assess' ? '' : asCampaignPostureTile(cd)) + asCampaignStages(st, stage) + asCampaignStripNext(st, stage);
  // Setup comes first (declare, discover, accept the baseline) but nothing blocks a campaign; so
  // the campaign says what it rests on while no observation of the code is accepted.
  const pq = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const dv = await fetch('/api/discovery' + pq).then(r => r.json()).catch(() => null);
  if (!dv || dv.accepted || document.getElementById('asCampaignStrip') !== strip) return;
  strip.insertAdjacentHTML('afterbegin', '<div data-testid="campaign-setup-unfinished" style="font-size:13px;margin:.4rem 0;padding:.45rem .7rem;border:1px solid #fcd34d;background:#fffbeb;border-radius:.6rem">'
    + 'The system\u2019s setup is not finished: no observation of the code is accepted'
    + (dv.pending ? ' (' + dv.pending + ' waiting in Review)' : '') + ', so this campaign is judged against the declaration alone. '
    + '<a href="#/system-under-assurance" style="color:inherit">Finish setting up \u203a</a></div>');
}
// The way on, on every stage page: the server's one next action and a link to the page where it is
// taken. A stage that is finished never leaves the person without the next step.
function asCampaignStripNext(st, viewing) {
  const n = st && st.next;
  if (!n) return (st.stages || []).length && st.stages.every(x => x.status === 'done')
    ? '<div data-testid="campaign-strip-next" style="font-size:13px;margin-top:.5rem" class="muted">Every stage is done.</div>' : '';
  const stage = (st.stages || []).find(x => x.status === 'current' || x.status === 'attention') || {};
  const review = n.owner === 'reviewer', here = !review && stage.key === viewing;
  const go = review ? ['proposals', 'Review'] : [AS_STAGE_VIEW[stage.key] || 'campaigns', stage.label || 'the stage'];
  return '<div data-testid="campaign-strip-next" style="display:flex;gap:.6rem;align-items:baseline;flex-wrap:wrap;margin-top:.5rem;padding:.5rem .75rem;border:1px solid #e4e4e7;border-radius:.7rem;font-size:13px">'
    + '<span><strong>' + (here ? 'This stage: ' : 'Next: ') + escapeHtml(n.action) + '</strong>'
    + (n.why ? ' <span class="muted">' + escapeHtml(n.why) + '</span>' : '') + '</span>'
    + (here ? '<span class="muted" style="margin-left:auto">on this page</span>'
      : '<a href="#/' + go[0] + '" data-testid="campaign-strip-next-go" style="margin-left:auto;padding:.3rem .8rem;border-radius:.6rem;background:#202124;color:#fff;text-decoration:none;white-space:nowrap">Go to ' + escapeHtml(go[1]) + ' \u203a</a>')
    + '</div>';
}
// Shown where a page needs a campaign and none is selected.
function asNeedsCampaign(box, what) {
  box.innerHTML = '<div class="card" data-testid="needs-campaign"><div style="font-size:15px;font-weight:600">No campaign selected</div>'
    + '<p class="muted" style="font-size:13px;margin:.3rem 0 .6rem">' + what + ' Select a campaign in Campaigns, or create one: a campaign sets the scope, knowledge, policy and checks, and its confirmed plan is what ' + 'the evidence is read through.</p>'
    + '<a href="#/campaigns" data-testid="needs-campaign-go" style="font-size:13px;color:#202124;text-decoration:none">Assurance campaigns <span class="muted">›</span></a></div>';
}
const AS_RIGOR = { strict: 'Strict', standard: 'Standard', routine: 'Routine' };
const AS_TRIGGER = { manual: 'On demand', before_release: 'Before release', on_change: 'On change', nightly: 'Nightly', weekly: 'Weekly' };
function asCampaignSub(c) {
  return [AS_RIGOR[(c.policy || {}).rigor] || 'Policy not set', AS_TRIGGER[(c.schedule || {}).trigger] || 'On demand'].join(' · ');
}
function asCampaignStatus(c) {
  if (c.status === 'retired') return asChip('retired', '#52525b', '#f4f4f5');
  if (c.plan_confirmed) return asChip('plan v' + c.plan_version + ' confirmed', '#047857', '#ecfdf5');
  if (c.plan_changed_since_confirmed) return asChip('plan changed · v' + c.plan_version + ' not confirmed', '#b45309', '#fffbeb');
  if ((c.plan_baseline_changed || []).length) return asChip('confirmed against an earlier baseline', '#b45309', '#fffbeb');
  return asChip('draft', '#52525b', '#f4f4f5');
}
function asCampaignScopeLabel(c) {
  const scope = c.scope || {}, named = (scope.obligations || []).length;
  if (named) return named + ' selected obligation' + (named === 1 ? '' : 's');
  if ((scope.domains || []).length) return scope.domains.map(asHumanize).join(', ');
  return scope.description || 'Every applicable obligation';
}
function asCampaignCriteria(c) {
  const acc = c.acceptance || {};
  return [acc.established_min_pct == null ? '' : 'At least ' + acc.established_min_pct + '% established',
    acc.no_failing_checks ? 'No failing checks' : ''].filter(Boolean).join(' · ');
}
function asCampaignScopeFields(id, c) {
  const selected = !c || (c.scope && c.scope.obligations);
  return '<fieldset class="campaign-scope" id="' + id + '"><legend>What should this campaign verify?</legend>'
    + '<label><select aria-label="Scope" data-campaign-scope data-testid="' + id + '-mode">'
    + '<option value="selected"' + (selected ? ' selected' : '') + '>Selected obligations</option>'
    + '<option value="all"' + (selected ? '' : ' selected') + '>' + ((c && c.scope && (c.scope.domains || []).length) ? 'All applicable in the plan’s domains' : 'All applicable project obligations') + '</option></select></label>'
    + '<div data-scope-picker hidden><input type="search" data-scope-search aria-label="Search obligations" placeholder="Search by name or ID">'
    + '<div class="muted" data-scope-count aria-live="polite"></div><button type="button" class="secondary" data-scope-retry hidden>Retry</button>'
    + '<div class="campaign-scope-options" data-scope-options></div></div></fieldset>';
}
function asCampaignScopeWire(box, c, items) {
  const mode = box.querySelector('[data-campaign-scope]'), picker = box.querySelector('[data-scope-picker]');
  const search = picker.querySelector('[data-scope-search]'), list = picker.querySelector('[data-scope-options]');
  const count = picker.querySelector('[data-scope-count]'), retry = picker.querySelector('[data-scope-retry]');
  const selected = new Set(((c || {}).scope || {}).obligations || []);
  let options = null, loading = false;
  const draw = () => {
    const q = search.value.trim().toLowerCase();
    const shown = options.filter(x => selected.has(x.key) || (x.name + ' ' + x.key).toLowerCase().includes(q));
    count.textContent = selected.size + ' selected';
    list.innerHTML = shown.map(x => '<label><input type="checkbox" value="' + escapeHtml(x.key) + '"'
      + (selected.has(x.key) ? ' checked' : '') + '><span>' + escapeHtml(x.name) + ' <small class="muted">' + escapeHtml(x.key) + '</small></span></label>').join('')
      || '<p class="muted">No matching obligations.</p>';
  };
  const open = async () => {
    picker.hidden = mode.value !== 'selected';
    if (picker.hidden || options || loading) return;
    loading = true;
    retry.hidden = true;
    count.textContent = 'Reading applicable obligations…';
    const found = items ?? (await asCampaignData('project')).obligations?.included_items;
    loading = false;
    if (!box.isConnected) return;
    if (!found) {
      count.textContent = 'Obligations are unavailable.';
      retry.hidden = false;
      return;
    }
    const byId = new Map(found.map(x => [x.key, x]));
    for (const key of selected) if (!byId.has(key)) byId.set(key, { key, name: key });
    options = [...byId.values()].sort((a, b) => a.name.localeCompare(b.name) || a.key.localeCompare(b.key));
    draw();
  };
  search.addEventListener('input', () => { if (options) draw(); });
  list.addEventListener('change', e => {
    if (e.target.checked) selected.add(e.target.value);
    else selected.delete(e.target.value);
    count.textContent = selected.size + ' selected';
  });
  mode.addEventListener('change', open);
  retry.addEventListener('click', open);
  open();
  return () => {
    const scope = { ...((c || {}).scope || {}) };
    if (mode.value === 'selected') {
      if (!selected.size) throw new Error('Choose at least one obligation or select the whole project.');
      scope.obligations = [...selected];
    } else {
      delete scope.obligations;
    }
    return scope;
  };
}
function asSparkHistory(ex) {
  const pts = ex.slice().reverse().filter(e => (e.posture || {}).established_pct != null);
  if (pts.length < 2) return '<div class="muted" style="font-size:12px">' + (pts.length ? 'One execution: the history starts with the next.' : 'No execution yet.') + '</div>';
  const W = 520, H = 150, pad = 26, x = i => pad + i * (W - 2 * pad) / (pts.length - 1), y = v => H - pad - (v / 100) * (H - 2 * pad);
  const line = (key, col) => '<polyline fill="none" stroke="' + col + '" stroke-width="2" points="' + pts.map((e, i) => x(i) + ',' + y((e.posture || {})[key] || 0)).join(' ') + '"/>'
    + pts.map((e, i) => '<circle cx="' + x(i) + '" cy="' + y((e.posture || {})[key] || 0) + '" r="3" fill="' + col + '"/>').join('');
  const grid = [0, 25, 50, 75, 100].map(v => '<line x1="' + pad + '" x2="' + (W - pad) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#f4f4f5"/><text x="2" y="' + (y(v) + 3) + '" font-size="9" fill="#71717a">' + v + '%</text>').join('');
  return '<svg data-testid="campaign-history-chart" viewBox="0 0 ' + W + ' ' + H + '" style="width:100%;max-width:' + W + 'px">' + grid + line('coverage_pct', '#16a34a') + line('established_pct', '#2563eb') + '</svg>'
    + '<div class="muted" style="font-size:12px"><span style="color:#2563eb">●</span> Established obligations · <span style="color:#16a34a">●</span> Verification coverage</div>';
}
// Editing a campaign: its definition is a draft in this form until Save. A change to the plan's
// content makes a new plan version, which a person confirms before it executes.
function asCampaignEditForm(c) {
  const pol = c.policy || {}, acc = c.acceptance || {}, exc = (c.knowledge || {}).exclude || [];
  window._asCpExc = exc.map(x => ({ id: x.id, reason: x.reason }));
  const fld = 'padding:.35rem .6rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:13px;background:#fff';
  const lab = (t, inner) => '<label style="display:flex;flex-direction:column;gap:.2rem;font-size:12px"><span class="muted">' + t + '</span>' + inner + '</label>';
  const sel = (id, opts, v) => '<select id="' + id + '" data-testid="' + id + '" style="' + fld + '">' + opts.map(o => '<option value="' + o[0] + '"' + (o[0] === v ? ' selected' : '') + '>' + escapeHtml(o[1]) + '</option>').join('') + '</select>';
  // A yes-or-no the campaign may leave unstated: unstated inherits the project's policy, so it is a
  // third answer, never shown or saved as no.
  const tri = (id, t, v) => lab(t, sel(id, [['', 'Not stated'], ['yes', 'Yes'], ['no', 'No']], v === true ? 'yes' : v === false ? 'no' : ''));
  return '<details data-testid="campaign-edit" class="campaign-panel"><summary>Edit plan</summary>'
    + '<div style="display:grid;gap:.6rem;margin-top:.5rem">'
    + lab('Assurance goal', '<textarea id="cpe-purpose" data-testid="cpe-purpose" rows="2" style="' + fld + ';resize:vertical">' + escapeHtml(c.purpose || '') + '</textarea>')
    + asCampaignScopeFields('cpe-scope', c)
    + '<div class="campaign-form-grid">'
    + lab('Minimum % established', '<input id="cpe-min" data-testid="cpe-min" type="number" min="0" max="100" value="' + (acc.established_min_pct ?? '') + '" style="' + fld + '">')
    + tri('cpe-nofail', 'Require zero failing checks', acc.no_failing_checks) + '</div>'
    + '<details class="campaign-panel"><summary>Advanced plan settings</summary>'
    + '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.6rem">'
    + lab('Status', sel('cpe-status', [['draft', 'Draft'], ['active', 'Active'], ['retired', 'Retired']], c.status || 'draft'))
    + lab('Assurance policy', sel('cpe-rigor', Object.entries(AS_RIGOR), pol.rigor || 'standard'))
    + lab('Execution schedule', sel('cpe-trigger', Object.entries(AS_TRIGGER), (c.schedule || {}).trigger || 'manual')) + '</div>'
    + '<div><div class="muted" style="font-size:12px;margin-bottom:.25rem">Evidence <span style="font-size:11px">· not stated takes the project\u2019s policy</span></div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.6rem">'
    + tri('cpe-inferred', 'Accept passes inferred from a run that lists only failures', pol.accept_inferred)
    + tri('cpe-independent', 'Evidence must be independent', pol.independent_evidence)
    + tri('cpe-live', 'Live model evaluation required', pol.live_model_evaluation) + '</div>'
    + '<div style="margin-top:.4rem">' + lab('Evidence at most this many days old (blank: as each check states)', '<input id="cpe-age" data-testid="cpe-age" type="number" min="1" value="' + (pol.max_evidence_age_days || '') + '" style="' + fld + ';max-width:8rem">') + '</div></div>'
    + '<div><div class="muted" style="font-size:12px;margin-bottom:.25rem">Packs this campaign adopts <span style="font-size:11px">\u00b7 one decision takes on everything a pack points at; the foundation and your own knowledge are always in</span></div><div id="cpe-packs" data-testid="cpe-packs" class="muted" style="font-size:12px">Reading the installed packs\u2026</div></div>'
    + '<div><div class="muted" style="font-size:12px;margin-bottom:.25rem">Knowledge this campaign leaves out, each with its reason</div><div id="cpe-exc" data-testid="cpe-exc"></div>'
    + '<div style="display:flex;gap:.4rem;flex-wrap:wrap;margin-top:.3rem"><input id="cpe-exc-id" data-testid="cpe-exc-id" placeholder="Entry id" style="' + fld + ';flex:0 1 12rem"><input id="cpe-exc-reason" data-testid="cpe-exc-reason" placeholder="Why it is left out" style="' + fld + ';flex:1 1 16rem">'
    + '<button type="button" class="secondary" data-testid="cpe-exc-add" onclick="asCampaignExcAdd()">Leave out</button></div></div></details>'
    + '<div class="row"><button type="button" data-testid="cpe-save">Save plan</button>'
    + '<span class="muted" style="font-size:12px">A change to the plan makes a new version, which a person confirms before it executes.</span><span id="cpe-msg" data-testid="cpe-msg" style="font-size:12px"></span></div>'
    + '</div></details>';
}
function asCampaignExcDraw() {
  const box = document.getElementById('cpe-exc'); if (!box) return;
  const xs = window._asCpExc || [];
  box.innerHTML = xs.length ? xs.map((x, i) => '<div data-testid="cpe-exc-row" style="display:flex;justify-content:space-between;gap:.6rem;font-size:13px;padding:.25rem 0;border-top:1px solid #f4f4f5"><span><span class="mono">' + escapeHtml(x.id) + '</span> <span class="muted">· ' + escapeHtml(x.reason) + '</span></span><button type="button" class="secondary" data-testid="cpe-exc-remove" onclick="asCampaignExcRemove(' + i + ')">Take back in</button></div>').join('')
    : '<div class="muted" style="font-size:12px">Nothing left out by this campaign.</div>';
}
// The packs a campaign adopts (docs/adr/0002): every installed pack, with what it is aligned to; a
// campaign that names none yet starts from the packs the project file names.
async function asCampaignPacksDraw(c) {
  const box = document.getElementById('cpe-packs');
  if (!box) return;
  const [pk, reg] = await Promise.all([fetch('/api/packs').then(r => r.json()).catch(() => ({})), asRegistry().catch(() => ({}))]);
  if (!box.isConnected) return;
  const chosen = new Set(Array.isArray(c.packs) ? c.packs : (reg.standing_packs || []));
  const aligned = p => { const a = p.aligned_to || {}; const k = Object.keys(a)[0]; return k ? ({ concern: 'Concern', profile: 'System profile', release: 'Release type' }[k] || asHumanize(k)) + ': ' + a[k] : 'Not aligned yet'; };
  box.className = ''; box.dataset.loaded = '1';
  box.innerHTML = (pk.installed || []).map(p => '<label data-testid="cpe-pack" style="display:flex;gap:.5rem;align-items:flex-start;font-size:13px;padding:.2rem 0"><input type="checkbox" data-pack="' + escapeHtml(p.name) + '"' + (chosen.has(p.name) ? ' checked' : '') + '>'
    + '<span><strong>' + escapeHtml(p.title || p.name) + '</strong> <span class="muted" style="font-size:12px">' + escapeHtml(aligned(p)) + ' \u00b7 ' + Object.values(p.defined || {}).reduce((a, b) => a + b, 0) + ' entries</span></span></label>').join('')
    || '<span class="muted">No pack is installed.</span>';
}
function asCampaignExcAdd() {
  const id = (document.getElementById('cpe-exc-id').value || '').trim(), reason = (document.getElementById('cpe-exc-reason').value || '').trim(), m = document.getElementById('cpe-msg');
  if (!id || !reason) { m.innerHTML = '<span style="color:#92400e">Name the entry and say why it is left out.</span>'; return; }
  if ((window._asCpExc || []).some(x => x.id === id)) { m.innerHTML = '<span style="color:#92400e">That entry is already left out.</span>'; return; }
  (window._asCpExc = window._asCpExc || []).push({ id, reason }); m.textContent = '';
  document.getElementById('cpe-exc-id').value = ''; document.getElementById('cpe-exc-reason').value = ''; asCampaignExcDraw();
}
function asCampaignExcRemove(i) { (window._asCpExc || []).splice(i, 1); asCampaignExcDraw(); }
async function asCampaignSave(id, getScope) {
  const v = k => document.getElementById(k), m = v('cpe-msg');
  const num = k => { const t = (v(k).value || '').trim(); return t === '' ? null : Number(t); };
  const age = num('cpe-age'), min = num('cpe-min');
  const c = ((window._asCpDetail || {}).campaign) || {};
  // Not stated removes the key, so the campaign inherits; yes and no are stated.
  const setTri = (o, key, id) => { const x = v(id).value; if (x === '') delete o[key]; else o[key] = x === 'yes'; };
  const policy = { ...(c.policy || {}), rigor: v('cpe-rigor').value };
  setTri(policy, 'accept_inferred', 'cpe-inferred'); setTri(policy, 'independent_evidence', 'cpe-independent'); setTri(policy, 'live_model_evaluation', 'cpe-live');
  if (age == null) delete policy.max_evidence_age_days; else policy.max_evidence_age_days = age;
  const acceptance = { ...(c.acceptance || {}) };
  setTri(acceptance, 'no_failing_checks', 'cpe-nofail');
  if (min == null) delete acceptance.established_min_pct; else acceptance.established_min_pct = min;
  let scope;
  try { scope = getScope(); } catch (e) { m.textContent = e.message; return; }
  const body = { id, scope, purpose: v('cpe-purpose').value.trim(), status: v('cpe-status').value, policy, acceptance,
    schedule: { ...(c.schedule || {}), trigger: v('cpe-trigger').value }, knowledge: { ...(c.knowledge || {}), exclude: window._asCpExc || [] } };
  const pb = v('cpe-packs');
  if (pb && pb.dataset.loaded) body.packs = [...pb.querySelectorAll('input[data-pack]:checked')].map(x => x.dataset.pack);
  m.textContent = 'Saving…';
  const r = await fetch('/api/campaigns/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody(body) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not saved.') + '</span>'; return; }
  asCampaignsView();
}
// Baseline versions (§4): the accepted declaration, whether the project file now differs from it,
// and a person accepting it. The page shows the server's reading; it computes nothing.
const AS_BL_KEY = k => k.startsWith('binding:') ? 'binding document ' + k.slice(8) : k.replace(/_/g, ' ');
async function asBaselineView() {
  const box = document.getElementById('asBaselineView');
  if (!box) return;
  const d = await fetch('/api/campaigns/baseline' + asCpQ()).then(r => r.json()).catch(() => ({ ok: false }));
  if (!d.ok) return asNoData(box, d.error || 'The baseline could not be read.');
  const list = (xs, label) => (xs || []).length ? '<div style="font-size:12px;margin-top:.2rem"><span class="muted">' + label + ':</span> ' + xs.map(k => escapeHtml(AS_BL_KEY(k))).join(', ') + '</div>' : '';
  const change = c => !c ? '' : c.event === 'established' ? list(c.contents, 'Initial contents')
    : list(c.added, 'Added') + list(c.changed, 'Changed') + list(c.removed, 'Removed');
  let h = '<div class="card" data-testid="baseline-state"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap">'
    + '<div><div style="font-size:16px;font-weight:700">' + (d.version ? 'Baseline v' + d.version : 'No baseline accepted yet') + '</div>'
    + (d.accepted ? '<div class="muted" style="font-size:12px">Accepted by ' + escapeHtml(d.accepted.by) + ' on ' + escapeHtml(asWhen(d.accepted.at)) + '</div>' : '') + '</div>'
    + (d.pending ? asChip(d.version ? 'the declaration changed' : 'not established', '#b45309', '#fffbeb') : d.available ? asChip('the declaration is the accepted one', '#047857', '#ecfdf5') : '') + '</div>';
  if (!d.available) h += '<div class="muted" style="font-size:13px;margin-top:.4rem">The project file cannot be read.</div>';
  const dv = await fetch('/api/discovery' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).catch(() => null);
  const unobserved = dv && dv.available !== false && !(dv.accepted || 0);
  if (d.pending) {
    h += '<div data-testid="baseline-pending" style="margin-top:.6rem;padding:.55rem .7rem;border:1px solid #e4e4e7;border-radius:.6rem">'
      + (unobserved ? '<div data-testid="baseline-unobserved" style="font-size:13px;color:#92400e;margin-bottom:.4rem">Nothing has been observed in the code yet: accepting now fixes the declaration as written, unchecked. <a href="#/system-under-assurance" style="color:#92400e">Set-up path ›</a></div>' : '')
      + '<div style="font-size:13px;font-weight:600">' + (d.change && d.change.event === 'established' ? 'Establish the baseline' : 'Revise the baseline to v' + ((d.version || 0) + 1)) + '</div>'
      + change(d.change)
      + '<div class="muted" style="font-size:12px;margin-top:.3rem">Accepting records your name; a campaign plan that uses what changed will ask to be confirmed again.</div>'
      + '<div style="display:flex;gap:.4rem;align-items:center;margin-top:.4rem"><input id="asBlBy" data-testid="baseline-accept-by" placeholder="Your name" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
      + '<button type="button" data-testid="baseline-accept" onclick="asBaselineAccept()" style="padding:.35rem .9rem;border-radius:999px;border:1px solid #202124;background:#202124;color:#fff;font-size:12px">Accept</button>'
      + '<span id="asBlMsg" style="font-size:12px"></span></div></div>';
  }
  const cd = d.context_drift;
  if (cd && (cd.added.length + cd.changed.length + cd.removed.length)) h += '<div data-testid="baseline-context-drift" style="margin-top:.6rem;font-size:13px"><b>Context drift</b> <span class="muted" style="font-size:12px">· context documents changed since this baseline; they are not part of it and invalidate nothing</span>'
    + list(cd.added, 'Added') + list(cd.changed, 'Changed') + list(cd.removed, 'Removed') + '</div>';
  h += '</div>';
  const vs = d.versions || [];
  h += '<div class="card" data-testid="baseline-versions"><div style="font-size:14px;font-weight:600">History</div>'
    + (vs.length ? vs.map(v => '<div style="padding:.45rem 0;border-top:1px solid #f4f4f5;font-size:13px"><b>v' + v.version + '</b> · '
      + ((v.change || {}).event === 'established' ? 'Baseline established' : 'Baseline revised') + ' <span class="muted" style="font-size:12px">· ' + escapeHtml(v.accepted.by) + ' · ' + escapeHtml(asWhen(v.accepted.at)) + '</span>'
      + change(v.change) + '</div>').join('') : '<div class="muted" style="font-size:12px">No version accepted yet.</div>') + '</div>';
  // Baseline proposals are decided here too, where they arise (console-assurance-lifecycle.md §9, §10): the same cards as Review.
  box.innerHTML = h + '<div class="card" style="padding-bottom:.2rem"><div style="font-size:14px;font-weight:600">Baseline changes proposed</div>'
    + '<div class="muted" style="font-size:12px">Revisions of the project file, observed capabilities and surfaces, gaps, check mappings, host and journeys. Accepting one and applying it changes the declaration; the baseline is then revised here.</div></div>'
    + '<div id="asBaselineReview"></div>';
  asProposals({ box: 'asBaselineReview', cls: 'baseline' });
}
async function asBaselineAccept() {
  const by = (document.getElementById('asBlBy') || {}).value || '';
  const r = await fetch('/api/campaigns/baseline/accept', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody({ by }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { const m = document.getElementById('asBlMsg'); if (m) m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not accepted.') + '</span>'; return; }
  asBaselineView();
}
// The six stages, the identities and the next action, as the server decided them (§5). The page
// renders the answer; it never works out the stage itself.
const AS_STAGE_COLOURS = { done: ['#047857', '#ecfdf5', '✓'], current: ['#fff', '#202124', '●'], attention: ['#b45309', '#fffbeb', '!'], upcoming: ['#71717a', '#f4f4f5', ''],
  // A stage whose prerequisite is not satisfied: never shown as done, and says what it waits for.
  blocked: ['#a1a1aa', '#fafafa', '⏸'] };
// Where each stage's work is done: Baseline in System & Baseline, the rest in the campaign's stage tabs.
const AS_STAGE_VIEW = { baseline: 'baseline', plan: 'plan', evidence: 'evidence-artifacts', execute: 'evidence-records', assess: 'campaign-posture', decide: 'remediation' };
const AS_OWNER = { assurance_owner: 'Assurance owner', verifier: 'Verifier', release_authority: 'Release authority', reviewer: 'Reviewer' };
// Why evidence on record is not counted, by cause (assessment.EVIDENCE_CAUSES): what it means and what
// would make it count. Grouped by cause; the obligations and the exact basis open beneath.
const AS_EVIDENCE_CAUSE = {
  no_case_results: ['Case-level results unavailable', 'The run records module totals, not each test case’s own result.', 'Record a run that keeps each case’s result (a case-level report).'],
  not_in_run: ['Required verification not executed', 'The bound tests are not in the recorded run.', 'Run the missing tests in the full run and record it.'],
  skipped: ['Tests skipped, not passed', 'The bound tests were skipped in the recorded run.', 'Run them where they are not skipped.'],
  inferred: ['Passes inferred, not recorded', 'The run lists only failures, so a pass is inferred.', 'Record a run that lists passes, or let the policy accept inferred evidence.'],
  too_old: ['Evidence too old', 'The evidence is older than the check allows.', 'Run the check again.'],
  no_provenance: ['Origin not stated', 'The evidence does not say where it came from.', 'Record the run with its commit and source.'],
  not_full_run: ['Not a full run', 'The evidence is not from a full run.', 'Record a full run.'],
  run_incomplete: ['Run did not finish', 'The recorded run did not finish.', 'Run it to completion.'],
  age_unknown: ['When observed is unknown', 'The evidence does not say when it was observed.', 'Record when it ran.'],
  inconclusive: ['Inconclusive results', 'A returned result is inconclusive.', 'Ask the verifier for a conclusive result.'],
  other_commit: ['Results at another commit', 'A returned result was made at another commit than the request asked for.', 'Verify the requested commit.'],
  '': ['Other reasons', 'Present, but not counted under this campaign’s policy.', 'Open each to see why.'] };
// Stage states, drawn with clear states: done, current, needs attention, blocked (with what it waits for), later.
const AS_STAGE_LOOK = { done: ['✓', '#047857', '#ecfdf5', 'Done'], current: ['◉', '#1d4ed8', '#eff6ff', 'Now'], attention: ['!', '#b45309', '#fffbeb', 'Needs attention'],
  blocked: ['○', '#a1a1aa', '#fafafa', 'Waiting'], upcoming: ['○', '#71717a', '#f4f4f5', 'Later'] };
// The campaign's posture at a glance, one click from anywhere in the campaign: the latest
// execution's established share and verification coverage as bars, its acceptance verdict, and
// whether it still speaks for the campaign. Before an execution there is no posture, and it says so.
function asCampaignPostureTile(d) {
  const ex = (d || {}).executions || [], st = (d || {}).state || {}, drift = st.execution_drift || {};
  const last = ex.slice().sort((a, b) => String(a.started_at || '').localeCompare(String(b.started_at || ''))).pop();
  const box = inner => '<a href="#/campaign-posture" data-testid="campaign-posture-tile" style="display:flex;align-items:center;gap:1rem;flex-wrap:wrap;margin-top:.6rem;padding:.55rem .8rem;border:1px solid #e4e4e7;border-radius:.7rem;text-decoration:none;color:#202124;background:#fff">'
    + '<span style="font-size:13px;font-weight:600">Posture</span>' + inner + '<span class="muted" style="font-size:12px;margin-left:auto">Open ›</span></a>';
  if (!last) return box('<span class="muted" style="font-size:13px">None yet: execute the confirmed plan to record one.</span>');
  const p = last.posture || {};
  const bar = (v, label, col) => '<span style="display:inline-flex;align-items:center;gap:.4rem;font-size:13px"><span style="display:inline-block;width:7rem;height:.5rem;border-radius:999px;background:#f4f4f5;overflow:hidden">'
    + '<span style="display:block;height:100%;width:' + (v == null ? 0 : Math.max(0, Math.min(100, v))) + '%;background:' + col + '"></span></span><strong>' + (v == null ? '—' : Math.round(v) + '%') + '</strong> <span class="muted">' + label + '</span></span>';
  const acc = p.acceptance === 'met' ? asChip('acceptance met', '#047857', '#ecfdf5') : p.acceptance === 'not_met' ? asChip('acceptance not met', '#b91c1c', '#fef2f2') : '';
  const stale = drift.current === false ? '<span data-testid="campaign-posture-stale" style="font-size:12px;color:#b45309">out of date: execute again</span>' : '';
  return box(bar(p.established_pct, 'established', '#2563eb') + bar(p.coverage_pct, 'coverage', '#16a34a') + acc + stale);
}
// The strip is the campaign's navigation: on a stage's pages it stays in place and the stage being
// viewed (``selected``) is outlined, apart from each stage's own status colour.
function asCampaignStages(st, selected) {
  if (!st || !(st.stages || []).length) return '';
  return '<div data-testid="campaign-stages" class="campaign-stages">'
    + st.stages.map(x => { const l = AS_STAGE_LOOK[x.status] || AS_STAGE_LOOK.upcoming, wait = x.waits_for ? (st.stages.find(y => y.key === x.waits_for) || {}).label || x.waits_for : '', on = x.key === selected;
      return '<a href="#/' + (AS_STAGE_VIEW[x.key] || 'campaigns') + '" data-testid="campaign-stage-' + x.key + '" data-status="' + x.status + '"' + (on ? ' data-selected="1" aria-current="page"' : '') + ' data-tooltip="' + escapeHtml((wait ? 'Waits for ' + wait + '. ' : '') + (x.summary || '')) + '"'
        + ' style="text-decoration:none;border-radius:.7rem;padding:.55rem .5rem;text-align:center;background:' + l[2] + ';color:' + l[1] + ';border:1px solid ' + (x.status === 'current' || x.status === 'attention' ? l[1] : 'transparent')
        + (on ? ';outline:2px solid #202124;outline-offset:2px' : '') + '">'
        + '<div style="font-size:16px;line-height:1">' + l[0] + '</div><div style="font-size:13px;font-weight:600;margin-top:.25rem;color:#202124">' + escapeHtml(x.label) + '</div>'
        + '<div style="font-size:12px;margin-top:.1rem">' + escapeHtml(wait ? 'Waits for ' + wait : l[3]) + '</div></a>'; }).join('') + '</div>';
}
// The one next action, with why and who; its button goes where the action is taken.
// Who a step is required from: the people who hold its role, and whether that is you.
function asRequiredFrom(n, d) {
  const holders = ((d || {}).role_holders || {})[n.owner], you = (d || {}).you || {};
  const yours = (you.roles || []).includes(n.owner) && (!n.assignee || n.assignee === you.user);
  const who = n.assignee ? n.assignee : holders && holders.length ? holders.join(', ') : holders ? 'nobody holds this role yet' : '';
  return 'Required from: ' + escapeHtml(AS_OWNER[n.owner] || n.owner) + (who ? ' (' + escapeHtml(who) + ')' : '') + (yours ? ' \u00b7 <strong>you</strong>' : '');
}
// The waiting proposals that would change this campaign: a reminder where the work is, linked to Review.
function asCampaignReviewBearing(d) {
  const b = (d || {}).review_bearing || [];
  if (!b.length) return '';
  return '<div data-testid="campaign-review-bearing" style="margin-top:.6rem;font-size:13px">Also waiting: <a href="#/proposals">' + b.length + ' proposal' + (b.length === 1 ? '' : 's')
    + ' in Review</a> would change what this plan uses. Decide ' + (b.length === 1 ? 'it' : 'them') + ' before the next execution, or the campaign runs without ' + (b.length === 1 ? 'it' : 'them') + '.</div>';
}
function asCampaignNext(st, c, d) {
  const n = st.next;
  if (!n) return asCampaignReviewBearing(d);
  const stage = (st.stages || []).find(x => x.key === st.stage) || {};
  const review = n.owner === 'reviewer', waiting = (st.counts || {}).reference_problems;
  const confirm = st.stage === 'plan' && !review && !waiting && !c.plan_confirmed;
  const canConfirmAnyway = review && !c.plan_confirmed && !(st.identities || {}).baseline_pending;
  const confirmForm = '<input id="asCpBy" data-testid="campaign-confirm-by" aria-label="Who confirms the plan" placeholder="Your name">'
    + '<button type="button" data-campaign-confirm data-testid="' + (confirm ? 'campaign-confirm' : 'campaign-confirm-anyway') + '"'
    + (confirm ? '' : ' class="secondary"') + '>' + (confirm ? 'Confirm plan' : 'Confirm plan without the proposals') + '</button>';
  const destinations = { evidence: ['verification-request-form', 'Request verification'], decide: ['governance-form', 'Record decision'] };
  const destination = (st.stage !== 'evidence' || n.owner === 'assurance_owner') && destinations[st.stage];
  const action = confirm ? confirmForm : st.stage === 'execute' ? '<button type="button" data-campaign-execute>Execute campaign</button>'
    : destination ? '<button type="button" data-campaign-panel="' + destination[0] + '">' + destination[1] + '</button>'
    : '<a class="campaign-primary-link" href="#/' + (review ? 'proposals' : AS_STAGE_VIEW[stage.key] || 'campaigns') + '" data-testid="campaign-next-go">Go to '
      + escapeHtml(review ? 'Review' : stage.label || 'the stage') + '</a>';
  return '<section class="campaign-next" data-testid="campaign-next"><h3>Next action</h3><strong>' + escapeHtml(n.action) + '</strong>'
    + '<p class="muted">' + escapeHtml(n.why) + '</p>'
    + '<div class="campaign-toolbar"><span class="muted" data-testid="campaign-required-from">' + asRequiredFrom(n, d) + '</span>'
    + '<div class="row">' + action + (canConfirmAnyway ? confirmForm : '') + '</div></div>'
    + '<span id="asCpMsg" role="status" data-testid="campaign-message"></span>'
    + (review ? '' : asCampaignReviewBearing(d)) + '</section>';
}
function asCampaignVerdict(verdict) {
  if (verdict === 'met') return 'Met';
  if (verdict === 'not_met') return 'Not met';
  return 'No acceptance criteria recorded';
}
function asCampaignResult(d, inAssess = false) {
  const c = d.campaign, st = d.state || {}, last = (d.executions || [])[0];
  const ob = d.obligations || {}, e = ob.evidence || {}, drift = st.execution_drift || {};
  const currentAcceptance = (ob.acceptance || {}).verdict, criteria = asCampaignCriteria(c);
  const latest = (last || {}).posture || {}, record = (last || {}).obligations || {}, a = record.assurance || {};
  const outOfDate = last && !drift.current && (drift.reasons || []).length;
  const fig = (n, l) => '<span><strong>' + (n ?? '—') + '</strong> ' + l + '</span>';
  const results = !last ? '<p data-testid="campaign-posture-gated">No assessment recorded yet.</p>'
    : '<div class="campaign-result-counts" data-testid="campaign-posture-tile">'
      + fig(a.established ?? record.established, 'established') + fig(a.failed, 'failed') + fig(a.unproven, 'unproven') + '</div>';
  return '<section class="campaign-result" data-testid="campaign-assurance"><div class="campaign-toolbar"><h3>Latest assessment</h3>'
    + (last && !inAssess ? '<a href="#/campaign-posture" data-testid="campaign-open-posture">View results ›</a>' : '') + '</div>'
    + results + (last ? '<p class="muted" data-testid="campaign-acceptance">Acceptance <strong>' + asCampaignVerdict(latest.acceptance) + '</strong> · '
      + escapeHtml(asWhen(last.started_at)) + ' · Plan v' + escapeHtml(last.plan_version) + '</p>' : '')
    + (outOfDate ? '<p class="campaign-notice" data-testid="campaign-result-drift">Reassessment needed. ' + escapeHtml(drift.reasons.join('. ')) + '.</p>' : '')
    + (!last || outOfDate ? '<div class="campaign-evidence-preview"><strong>Evidence available now</strong>'
      + '<p class="muted">' + (e.eligible || 0) + ' of ' + (e.required || 0) + ' obligations have eligible evidence · '
      + (e.outstanding || 0) + ' outstanding'
      + (outOfDate ? ' · Acceptance preview: <strong>' + asCampaignVerdict(currentAcceptance) + '</strong>' : '') + '</p></div>' : '')
    + (!criteria && !last ? '<p class="muted" data-testid="campaign-acceptance-missing">Set acceptance criteria in Edit plan.</p>' : '')
    + '</section>';
}
function asCampaignWire(det, d) {
  const edit = det.querySelector('[data-testid="campaign-edit"]'), c = d.campaign;
  let readScope;
  const prepareEdit = () => {
    if (!edit.open || readScope) return;
    readScope = asCampaignScopeWire(edit.querySelector('.campaign-scope'), c, d.obligations.scope_options);
    asCampaignPacksDraw(c);
  };
  edit.addEventListener('toggle', prepareEdit);
  prepareEdit();
  det.addEventListener('click', e => {
    const button = e.target.closest('button');
    if (!button) return;
    if (button.matches('[data-campaign-confirm]')) asCampaignConfirm(c.id);
    if (button.matches('[data-campaign-execute]')) asCampaignExecute(c.id);
    if (button.matches('[data-testid="cpe-save"]')) { prepareEdit(); asCampaignSave(c.id, readScope); }
    const id = button.dataset.campaignPanel;
    if (!id) return;
    const panel = det.querySelector('[data-testid="' + id + '"]');
    if (!panel) return;
    panel.closest('[data-testid="campaign-details"]').open = true;
    panel.open = true;
    if (id === 'governance-form') {
      const kind = panel.querySelector('[data-testid="governance-kind"]');
      kind.value = 'release_decision';
      asGovernanceKind();
    }
    panel.querySelector('summary').focus();
  });
}
// Do we have the evidence we need? The counts, then what is present but not counted, grouped by cause.
function asEvidenceReadiness(ob) {
  const ev = ob.evidence || {}, inel = ev.ineligible || [];
  const fig = (v, l, col) => '<div><div style="font-size:22px;font-weight:700' + (col ? ';color:' + col : '') + '">' + (v == null ? '—' : v) + '</div><div class="muted" style="font-size:13px">' + l + '</div></div>';
  const groups = {}; inel.forEach(x => { const k = AS_EVIDENCE_CAUSE[x.cause] ? x.cause : ''; (groups[k] = groups[k] || []).push(x); });
  let h = '<div data-testid="campaign-evidence" style="margin-top:1.4rem"><div style="font-size:17px;font-weight:600">Evidence readiness</div>'
    + '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:.5rem;margin-top:.4rem">' + fig(ev.required, 'Required') + fig(ev.present, 'Present') + fig(ev.eligible, 'Eligible') + fig(ev.outstanding, 'Outstanding', ev.outstanding ? '#b45309' : '') + '</div>';
  if (inel.length) h += '<div data-testid="campaign-ineligible" style="margin-top:.7rem"><div style="font-size:14px;font-weight:600">' + inel.length + ' evidence record' + (inel.length === 1 ? '' : 's') + ' present but not counted</div>'
    + Object.entries(groups).sort((a, b) => b[1].length - a[1].length).map(([k, xs]) => { const g = AS_EVIDENCE_CAUSE[k];
      return '<details data-testid="campaign-ineligible-group" data-cause="' + escapeHtml(k) + '" style="margin-top:.4rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.55rem .75rem">'
        + '<summary style="cursor:pointer;list-style:none"><div class="row" style="justify-content:space-between;gap:.5rem"><strong style="font-size:14px">' + escapeHtml(g[0]) + '</strong><span class="muted" style="font-size:13px">' + xs.length + ' record' + (xs.length === 1 ? '' : 's') + ' ›</span></div>'
        + '<div style="font-size:13px;margin-top:.15rem">' + escapeHtml(g[1]) + '</div><div class="muted" style="font-size:13px;margin-top:.1rem">→ ' + escapeHtml(g[2]) + '</div></summary>'
        + xs.map(x => '<div style="padding:.3rem 0;border-top:1px solid #f4f4f5;font-size:12px"><a href="#/mode/' + encodeURIComponent(x.key) + '">' + escapeHtml(asHuman(x.key)) + '</a> <code class="mono muted">' + escapeHtml(x.key) + '</code>'
          + '<div class="muted">' + escapeHtml(x.source) + ': ' + escapeHtml(x.reason || '') + '</div></div>').join('') + '</details>'; }).join('')
    + '<div class="muted" style="font-size:12px;margin-top:.3rem">Counted by evidence record; one obligation can have more than one.</div></div>';
  if ((ev.superseded || []).length) h += '<details data-testid="campaign-superseded" style="font-size:12px;margin-top:.4rem"><summary style="cursor:pointer">' + ev.superseded.length + ' earlier result' + (ev.superseded.length === 1 ? '' : 's') + ' superseded by a newer one</summary>'
    + ev.superseded.map(x => '<div style="padding:.2rem 0"><b>' + escapeHtml(x.key) + '</b> · ' + escapeHtml(x.source) + ' (' + escapeHtml(x.outcome || '') + (x.at ? ', ' + escapeHtml(asWhen(x.at)) : '') + ') superseded by ' + escapeHtml(x.by) + '</div>').join('') + '</details>';
  return h + '</div>';
}
function asCampaignDetail(d) {
  const c = d.campaign, ob = d.obligations || {}, ex = d.executions || [], pol = c.policy || {}, st = d.state || {}, id = st.identities || {};
  const sec = (t, tid, extra) => '<div data-testid="' + tid + '" style="margin-top:1.4rem;padding-top:1rem;border-top:1px solid #e4e4e7"><div style="font-size:17px;font-weight:600">' + t + '</div>' + (extra || '');
  const go = (label, href, sub, warn) => '<a href="' + href + '" style="display:flex;justify-content:space-between;align-items:center;text-decoration:none;color:#202124;padding:.6rem 0;border-top:1px solid #f4f4f5"><span style="font-size:14px">' + label + '</span><span style="font-size:13px;color:' + (warn ? '#b45309' : '#71717a') + '">' + sub + ' ›</span></a>';
  const req = [pol.accept_inferred === false || !pol.accept_inferred ? 'Explicit outcomes' : 'Inferred passes accepted', pol.independent_evidence ? 'Independent evidence' : '', pol.live_model_evaluation ? 'Live model evaluation' : '',
    pol.max_evidence_age_days ? 'Evidence at most ' + pol.max_evidence_age_days + ' days old' : '', ...(c.evidence_requirements || [])].filter(Boolean);
  const meta = [AS_RIGOR[pol.rigor] ? AS_RIGOR[pol.rigor] + ' policy' : 'Policy not set', AS_TRIGGER[(c.schedule || {}).trigger] || 'On demand',
    id.baseline_version ? 'Baseline v' + id.baseline_version : 'No baseline accepted', 'Plan v' + c.plan_version];
  // Header: what we are assuring, its status, the versions it reads.
  let h = '<div data-testid="campaign-header" class="campaign-intro"><div class="row" style="justify-content:space-between;gap:.6rem;align-items:flex-start;flex-wrap:wrap"><div>'
    + '<h2 data-testid="campaign-name">' + escapeHtml(c.name) + '</h2>'
    + (c.purpose ? '<p class="campaign-goal" data-testid="campaign-goal">' + escapeHtml(c.purpose) + '</p>' : '')
    + '<div class="muted" data-testid="campaign-identities" style="font-size:13px;margin-top:.35rem">' + meta.map(escapeHtml).join(' · ') + '</div></div>'
    + '<div data-testid="campaign-status">' + asCampaignStatus(c) + '</div></div>'
    + ((c.objectives || []).length ? '<ul style="font-size:13px;margin:.4rem 0 0;padding-left:1.1rem">' + c.objectives.map(o => '<li>' + escapeHtml(o) + '</li>').join('') + '</ul>' : '')
    + ((c.problems || []).length ? '<div style="font-size:13px;color:#92400e;margin-top:.4rem">' + c.problems.map(escapeHtml).join('; ') + '</div>' : '')
    + ((c.reference_problems || []).length ? '<div data-testid="campaign-reference-problems" style="font-size:13px;color:#b45309;margin-top:.4rem">Against the current declaration, ' + c.reference_problems.map(escapeHtml).join('; ') + '.</div>' : '')
    + '</div>';
  const named = (c.scope || {}).obligations || [];
  const names = new Map((ob.included_items || []).map(x => [x.key, x.name]));
  const scope = !named.length ? asCampaignScopeLabel(c) : named.slice(0, 3).map(key => names.get(key) || key).join(', ')
    + (named.length > 3 ? ' and ' + (named.length - 3) + ' more' : '');
  h += '<div class="campaign-target"><div><h3>Scope</h3><p>' + escapeHtml(scope)
    + '</p></div><div><h3>Acceptance criteria</h3><p>' + escapeHtml(asCampaignCriteria(c) || 'Not set') + '</p></div>'
    + '<button class="secondary" type="button" data-campaign-panel="campaign-edit">Edit plan</button></div>';
  h += '<div class="campaign-overview">' + asCampaignResult(d) + asCampaignNext(st, c, d) + '</div>';
  h += '<details class="campaign-panel campaign-details" data-testid="campaign-details"><summary>Campaign details</summary>'
    + asCampaignStages(st) + asCampaignEditForm(c) + asEvidenceReadiness(ob);
  // The plan: a compact summary; each row opens its own page.
  const exc = (c.knowledge || {}).exclude || [], criteria = asCampaignCriteria(c);
  h += sec('Assurance plan', 'campaign-plan')
    + go('Knowledge selection', '#/adopted-knowledge', exc.length ? exc.length + ' left out by this campaign' : 'Project selection')
    + go('Applicability', '#/applicability', ob.applicable + ' applicable' + (ob.undetermined ? ' · ' + ob.undetermined + ' undetermined' : ''))
    + go('Obligations', '#/plan', ob.included + ' included of ' + ob.in_scope + ' in scope')
    + go('Verification bindings', '#/risk-assessment', ob.covered + ' obligations bound · ' + ob.checks + ' checks')
    + go('Evidence criteria', '#/evidence-quality', req.length ? req.length + ' requirement' + (req.length === 1 ? '' : 's') : 'As each check states')
    + go('Acceptance criteria', '#/plan', escapeHtml(criteria || 'Not defined'), !criteria)
    + '<div data-testid="campaign-plan-version" class="muted" style="padding:.6rem 0;border-top:1px solid #f4f4f5;font-size:13px">Plan v' + c.plan_version
    + (c.plan_confirmed ? ' confirmed by ' + escapeHtml(c.plan_confirmed.by) + ', ' + escapeHtml(asWhen(c.plan_confirmed.at))
      : ' not confirmed' + (c.plan_changed_since_confirmed ? ': it changed after the last confirmed version' : (c.plan_baseline_changed || []).length ? ': what it uses changed since (' + escapeHtml(c.plan_baseline_changed.join(', ')) + ')' : ''))
    + '</div></div>';
  h += asVerificationRequests(c, d);
  h += asGovernance(c, d);
  // History: recorded executions, each under the plan it ran. A change is shown only between
  // executions of the same plan version; across plans the figures are not comparable.
  h += sec('Execution history', 'campaign-executions', '<div class="row campaign-history-action"><button type="button" data-campaign-execute data-testid="campaign-execute"'
    + (c.plan_confirmed ? '' : ' disabled data-tooltip="Confirm the plan first."') + '>Execute campaign</button></div>');
  if (!ex.length) h += '<div class="muted" style="font-size:13px" data-testid="campaign-no-executions">No execution recorded yet.</div>';
  else {
    const a = ex[0], b = ex[1], cmp = a.compared;
    if (b && a.plan_version === b.plan_version) {
      const da = (a.posture || {}).established_pct, db = (b.posture || {}).established_pct, dr = da != null && db != null ? da - db : null;
      h += '<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:.4rem" data-testid="campaign-drift">'
        + [[asWhen(b.started_at), db != null ? db + '%' : '—', 'Established obligations'], [asWhen(a.started_at), da != null ? da + '%' : '—', 'Established obligations'],
           ['Change, same plan', dr == null ? '—' : (dr > 0 ? '+' : '') + dr + 'pp', dr == null ? '' : dr < 0 ? 'Fewer established' : dr > 0 ? 'More established' : 'Unchanged']]
          .map((x, i) => '<div><div class="muted" style="font-size:12px">' + escapeHtml(x[0]) + '</div><div style="font-size:22px;font-weight:700' + (i === 2 && dr < 0 ? ';color:#b91c1c' : '') + '">' + x[1] + '</div><div class="muted" style="font-size:12px">' + x[2] + '</div></div>').join('') + '</div>'
        + asSparkHistory(ex.filter(e => e.plan_version === a.plan_version));
    } else if (b) h += '<div class="muted" data-testid="campaign-not-comparable" style="font-size:13px">The last two executions ran under different plans (v' + b.plan_version + ', v' + a.plan_version + '), so their figures are not compared.</div>';
    if (cmp) {
      const n = xs => (xs || []).length;
      h += '<details data-testid="campaign-compared" style="margin-top:.5rem"><summary style="cursor:pointer;font-size:13px;font-weight:600">Changes between the last two executions</summary><table style="width:100%;font-size:13px;border-collapse:collapse">'
        + [['Newly failing checks', n(cmp.newly_failing_checks)], ['Obligations no longer established', n(cmp.no_longer_established)], ['Newly established obligations', n(cmp.newly_established)],
           ['Evidence no longer sufficiently fresh', n(cmp.newly_stale_checks)], ['Verification coverage', n(cmp.coverage_gained) || n(cmp.coverage_lost) ? '+' + n(cmp.coverage_gained) + ' / −' + n(cmp.coverage_lost) : 'Unchanged'],
           ['Plan', cmp.plan_changed ? 'changed between them' : 'same version'], ['Baseline', cmp.baseline_changed == null ? 'not recorded' : cmp.baseline_changed ? 'the declaration changed' : 'same declaration'], ['Code', cmp.code_changed ? 'a different commit' : 'same commit']]
          .map(x => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.25rem 0">' + x[0] + '</td><td align="right">' + x[1] + '</td></tr>').join('') + '</table></details>';
    }
    h += '<table style="width:100%;font-size:13px;border-collapse:collapse;margin-top:.5rem" data-testid="campaign-execution-list"><tr class="muted"><th align="left">Executed</th><th align="left">Plan</th><th align="left">Commit</th><th align="right">Established</th><th align="right">Acceptance</th></tr>'
      + ex.map(e => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem 0">' + escapeHtml(asWhen(e.started_at)) + '</td><td>v' + e.plan_version + '</td><td class="mono">' + escapeHtml(((e.system || {}).commit || '—').slice(0, 9)) + '</td><td align="right">'
        + ((e.posture || {}).established_pct != null ? e.posture.established_pct + '%' : '—') + '</td><td align="right">' + escapeHtml(((e.posture || {}).acceptance || 'not stated').replace('_', ' ')) + '</td></tr>').join('') + '</table>';
  }
  return h + '</div></details>';
}

// Verification requests: what the campaign asked others to verify, and what came back (§7).
const AS_VR_STATUS = { open: ['open', '#1d4ed8', '#eff6ff'], returned: ['evidence returned', '#047857', '#ecfdf5'],
  closed: ['closed', '#52525b', '#f4f4f5'], cancelled: ['cancelled', '#52525b', '#f4f4f5'] };
function asVerificationRequests(c, d) {
  const reqs = d.verification_requests || [], kinds = d.verification_kinds || [];
  const label = k => (kinds.find(x => x.key === k) || {}).label || k;
  const out = ((d.obligations || {}).evidence || {}).outstanding || 0;
  let h = '<div style="margin-top:1.4rem;padding-top:1rem;border-top:1px solid #e4e4e7" data-testid="campaign-verification-requests">'
    + '<div style="font-size:17px;font-weight:600">Verification requests</div>'
    + '<div class="muted" style="font-size:13px;margin:.2rem 0 .4rem">Evidence asked of whoever does the verification: the project\u2019s coding agent, which lists its open requests and records the run under each, or a person, who sees it in their waiting count.</div>';
  h += reqs.length ? reqs.map(q => {
    const st = AS_VR_STATUS[q.status] || [q.status, '#52525b', '#f4f4f5'];
    const ret = q.returned || [];
    return '<div style="padding:.45rem 0;border-top:1px solid #f4f4f5;font-size:13px" data-testid="verification-request">'
      + '<div style="display:flex;justify-content:space-between;gap:.5rem"><span><b>' + escapeHtml(label(q.kind)) + '</b> · ' + q.obligations.length + ' obligation' + (q.obligations.length === 1 ? '' : 's')
      + ' · to ' + escapeHtml(q.assignee === 'agent' ? 'the project\u2019s coding agent' : q.assignee || 'whoever holds the verifier role') + (q.due ? ' · due ' + escapeHtml(q.due) : '') + '</span>' + asChip(st[0], st[1], st[2]) + '</div>'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(q.id) + ' · requested by ' + escapeHtml((q.requested || {}).by || '') + ' on ' + escapeHtml(asWhen((q.requested || {}).at))
      + ((q.unbound_obligations || []).length ? ' · ' + q.unbound_obligations.length + ' with no check bound' : '')
      + (ret.length ? ' · returned ' + ret.length + '×, last from ' + escapeHtml(String((ret[ret.length - 1].provenance || {}).source || '')) : '') + '</div></div>';
  }).join('') : '<div class="muted" style="font-size:13px">None open.</div>';
  if (c.plan_confirmed && out > 0) {
    h += '<details data-testid="verification-request-form" style="margin-top:.6rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.55rem .75rem"><summary style="cursor:pointer;font-size:14px;font-weight:600">Request verification <span class="muted" style="font-size:13px;font-weight:400">of the ' + out + ' outstanding</span></summary>'
      + '<div style="display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin-top:.5rem">'
      + '<select id="asVrKind" data-testid="verification-request-kind" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">' + kinds.map(k => '<option value="' + k.key + '">' + escapeHtml(k.label) + '</option>').join('') + '</select>'
      + '<select id="asVrAssignee" data-testid="verification-request-to" data-tooltip="Who does the verification. The coding agent lists its open requests and records the run under the request; a person sees it in their waiting count." style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
      + '<option value="agent">To the project\u2019s coding agent</option><option value="">To whoever holds the verifier role</option>'
      + Object.values(d.role_holders || {}).flat().filter((x, i, a) => a.indexOf(x) === i).map(u => '<option value="' + escapeHtml(u) + '">To ' + escapeHtml(u) + '</option>').join('') + '</select>'
      + '<input id="asVrDue" type="date" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
      + '<input id="asVrBy" placeholder="Your name" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
      + '<button type="button" class="secondary" data-testid="verification-request-create" onclick="asVerificationRequest(\'' + c.id + '\')">Request verification of the ' + out + ' outstanding</button>'
      + '<span id="asVrMsg" style="font-size:12px"></span></div></details>';
  }
  return h + '</div>';
}
// Governance decisions (§8): waivers, risk acceptances and release decisions, each naming who had the
// authority. Recorded beside the assurance result and never folded into it: a waived failure stays failed.
const AS_GD_STATUS = d => d.status === 'revoked' ? ['revoked', '#52525b', '#f4f4f5'] : d.active ? ['in force', '#047857', '#ecfdf5'] : ['expired', '#b45309', '#fffbeb'];
function asGovernanceRow(d, kinds, withRevoke) {
  const label = (kinds.find(k => k.key === d.kind) || {}).label || d.kind, st = AS_GD_STATUS(d), a = d.authority || {};
  const subject = d.kind === 'release_decision'
    ? 'Release ' + escapeHtml(d.decision || '') + ' · execution ' + escapeHtml((d.scope || {}).execution_id || '') + ((d.at_decision || {}).execution_current === false ? ' (not current then)' : '')
      + ' · ' + ((d.at_decision || {}).failed_keys || []).length + ' failed, ' + ((d.at_decision || {}).unproven_keys || []).length + ' unproven at the time'
    : escapeHtml(label) + ' · ' + (d.about || []).map(k => escapeHtml(k) + ' <span class="muted">(' + escapeHtml((d.at_decision || {})[k] || '') + ')</span>').join(', ');
  return '<div style="padding:.45rem 0;border-top:1px solid #f4f4f5;font-size:13px" data-testid="governance-decision">'
    + '<div style="display:flex;justify-content:space-between;gap:.5rem"><span>' + subject + '</span>' + asChip(st[0], st[1], st[2]) + '</div>'
    + '<div class="muted" style="font-size:12px">' + escapeHtml(a.name || '') + (a.organisation ? ', ' + escapeHtml(a.organisation) : '') + ' · ' + escapeHtml(a.role || '')
    + ' · recorded by ' + escapeHtml((d.recorded || {}).by || '') + ' on ' + escapeHtml(asWhen((d.recorded || {}).at)) + (d.expires ? ' · until ' + escapeHtml(d.expires) : '')
    + (d.reference ? ' · <span class="mono">' + escapeHtml(d.reference) + '</span>' : '') + '</div>'
    + '<div style="font-size:12px;margin-top:.15rem">' + escapeHtml(d.reason || '') + (d.conditions ? ' <span class="muted">Conditions: ' + escapeHtml(d.conditions) + '</span>' : '') + '</div>'
    + (d.revoked ? '<div class="muted" style="font-size:12px">Revoked by ' + escapeHtml(d.revoked.by) + ': ' + escapeHtml(d.revoked.reason) + '</div>' : '')
    + (withRevoke && d.status === 'active' ? '<button type="button" class="secondary" data-gd-revoke="' + escapeHtml(d.id) + '" style="margin-top:.25rem;font-size:12px">Revoke</button>' : '')
    + '</div>';
}
function asGovernance(c, d) {
  const decs = d.governance || [], kinds = d.governance_kinds || [], ob = d.obligations || {}, asr = ob.assurance || {};
  const open = (asr.failed_keys || []).concat(asr.unproven_keys || []);
  const inp = (id, ph, w, val) => '<input id="' + id + '" data-testid="' + id + '" placeholder="' + ph + '"' + (val ? ' value="' + escapeHtml(val) + '"' : '') + ' style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px' + (w ? ';flex:1;min-width:' + w : '') + '">';
  let h = '<div style="margin-top:1.4rem;padding-top:1rem;border-top:1px solid #e4e4e7" data-testid="campaign-governance">'
    + '<div style="font-size:17px;font-weight:600">Governance decisions</div>'
    + '<div class="muted" style="font-size:13px;margin:.2rem 0 .4rem">They do not alter measured results: a waived failure stays failed.</div>';
  h += decs.length ? decs.map(x => asGovernanceRow(x, kinds, true)).join('') : '<div class="muted" style="font-size:13px">None recorded for this campaign.</div>';
  h += '<details data-testid="governance-form" style="margin-top:.6rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.55rem .75rem"><summary style="cursor:pointer;font-size:14px;font-weight:600">Record a decision <span class="muted" style="font-size:13px;font-weight:400">verification waiver, risk acceptance or release decision</span></summary>'
    + '<div style="display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin-top:.5rem">'
    + '<select id="asGdKind" data-testid="governance-kind" onchange="asGovernanceKind()" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">' + kinds.map(k => '<option value="' + k.key + '">' + escapeHtml(k.label) + '</option>').join('') + '</select>'
    + '<span id="asGdAboutBox" style="display:inline-flex;flex:1;min-width:14rem">' + inp('asGdAbout', 'Obligations (comma-separated)', '14rem') + '</span>'
    + '<select id="asGdDecision" data-testid="governance-release" style="display:none;padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px"><option value="authorised">Release authorised</option><option value="withheld">Release withheld</option><option value="deferred">Release deferred</option></select>'
    + inp('asGdAuth', 'Who decided') + inp('asGdOrg', 'Organisation (optional)') + '</div>'
    + (open.length ? '<details data-testid="governance-open" style="margin-top:.35rem"><summary class="muted" style="cursor:pointer;font-size:12px">Failed or unproven obligations you can name (' + open.length + ')</summary><div style="display:flex;flex-wrap:wrap;gap:.25rem;margin-top:.3rem">'
      + open.map(k => '<button type="button" class="secondary" data-gd-add="' + escapeHtml(k) + '" style="font-size:11px;padding:.1rem .45rem">' + escapeHtml(k) + '</button>').join('') + '</div></details>' : '')
    + '<div style="display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;margin-top:.35rem">' + inp('asGdReason', 'Why', '16rem') + inp('asGdRef', 'Reference (optional)')
    + '<input id="asGdExpires" type="date" data-tooltip="Expires (optional)" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
    + inp('asGdBy', 'Your name') + '<button type="button" class="secondary" data-testid="governance-record" onclick="asGovernanceRecord(\'' + c.id + '\')">Record</button>'
    + '<span id="asGdMsg" style="font-size:12px"></span></div></details>';
  return h + '</div>';
}
// Adds one obligation to what a governance decision covers. Nothing is named until a person names it.
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('[data-gd-add]'), f = document.getElementById('asGdAbout');
  if (!b || !f) return;
  const have = f.value.split(',').map(x => x.trim()).filter(Boolean), k = b.getAttribute('data-gd-add');
  if (!have.includes(k)) f.value = have.concat(k).join(', ');
});
function asGovernanceKind() {
  const rel = (document.getElementById('asGdKind') || {}).value === 'release_decision';
  const a = document.getElementById('asGdAboutBox'), dsel = document.getElementById('asGdDecision');
  if (a) a.style.display = rel ? 'none' : 'inline-flex';
  if (dsel) dsel.style.display = rel ? '' : 'none';
}
async function asGovernanceRecord(id) {
  const v = k => (document.getElementById(k) || {}).value || '';
  const r = await fetch('/api/campaigns/governance', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: asCpBody({ id, kind: v('asGdKind'), about: v('asGdAbout').split(',').map(x => x.trim()).filter(Boolean), decision: v('asGdDecision'),
      authority: { name: v('asGdAuth'), organisation: v('asGdOrg') }, reason: v('asGdReason'), reference: v('asGdRef'), expires: v('asGdExpires'), by: v('asGdBy') }) })
    .then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { const m = document.getElementById('asGdMsg'); if (m) m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not recorded.') + '</span>'; return; }
  asCampaignsView();
}
document.addEventListener('click', async e => {
  const b = e.target.closest && e.target.closest('[data-gd-revoke]');
  if (!b) return;
  const box = document.createElement('span');
  box.innerHTML = ' <input data-gd-by placeholder="Your name" style="padding:.2rem .4rem;font-size:12px;border:1px solid #e4e4e7;border-radius:.4rem"> <input data-gd-why placeholder="Why" style="padding:.2rem .4rem;font-size:12px;border:1px solid #e4e4e7;border-radius:.4rem"> <button type="button" class="secondary" data-gd-confirm style="font-size:12px">Revoke it</button> <span data-gd-msg style="font-size:12px"></span>';
  b.replaceWith(box);
  box.querySelector('[data-gd-confirm]').onclick = async () => {
    const r = await fetch('/api/campaigns/governance/revoke', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: asCpBody({ decision_id: b.dataset.gdRevoke, by: box.querySelector('[data-gd-by]').value, reason: box.querySelector('[data-gd-why]').value }) })
      .then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
    if (!r.ok) { box.querySelector('[data-gd-msg]').innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not revoked.') + '</span>'; return; }
    if (document.getElementById('asCampaignsView')) asCampaignsView();
  };
});
async function asVerificationRequest(id) {
  const v = k => (document.getElementById(k) || {}).value || '';
  const r = await fetch('/api/campaigns/verification-request', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: asCpBody({ id, kind: v('asVrKind'), assignee: v('asVrAssignee'), due: v('asVrDue'), by: v('asVrBy') }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { const m = document.getElementById('asVrMsg'); if (m) m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not requested.') + '</span>'; return; }
  asCampaignsView();
}
async function asCampaignConfirm(id, sfx) {
  sfx = sfx || '';
  const by = (document.getElementById('asCpBy' + sfx) || {}).value || '';
  const r = await fetch('/api/campaigns/confirm-plan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody({ id, by }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { const m = document.getElementById('asCpMsg' + sfx); if (m) m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not confirmed.') + '</span>'; return; }
  // Redraw the page the button was on, and its stage strip: redrawing only the Campaigns list left
  // the Plan page showing the button, and a second press was refused as already confirmed.
  if (sfx === 'Plan') { asPlan(); asCampaignPicker(); } else asCampaignsView();
}
async function asCampaignExecute(id) {
  const m = document.getElementById('asCpMsg'); if (m) m.textContent = 'Executing…';
  const r = await fetch('/api/campaigns/execute', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody({ id }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!r.ok) { if (m) m.innerHTML = '<span style="color:#92400e">' + escapeHtml(r.error || 'Not executed.') + '</span>'; return; }
  asCampaignsView();
}
// A new campaign's scope, built from the knowledge base rather than ticked entry by entry (Walid 12-12:
// "select what from the whole knowledge base will drive a new campaign"). Packs decide which knowledge
// is a candidate; domain, kind and source narrow it; any obligation can still be left out by hand. It
// saves what the server already reads: packs, scope.domains or scope.obligations, and scope.lenses.
const AS_LENS_LABEL = { security: 'Security', safety: 'Safety', reliability: 'Reliability', performance_efficiency: 'Performance' };
function asCampaignScopeBuilderFields(id) {
  return '<fieldset class="campaign-scope campaign-scope-builder" id="' + id + '" data-testid="' + id + '"><legend>What should this campaign verify?</legend>'
    + '<p class="muted" data-scope-lead>Start from the knowledge that applies to this system. Add packs to widen it; filter to narrow it.</p>'
    + '<div class="scope-tally"><div class="scope-count" data-scope-count aria-live="polite" data-testid="' + id + '-count"></div>'
    + '<div class="scope-today" data-scope-today data-testid="' + id + '-today"></div></div>'
    + '<div class="scope-row"><span class="scope-row-label">Packs</span><span data-scope-packs class="scope-chips"></span></div>'
    + '<div class="scope-row"><span class="scope-row-label">Domain</span><span data-scope-facet="domain" class="scope-chips"></span></div>'
    + '<div class="scope-row"><span class="scope-row-label">Kind</span><span data-scope-facet="type" class="scope-chips"></span></div>'
    + '<div class="scope-row"><span class="scope-row-label">Source</span><span data-scope-facet="source" class="scope-chips"></span></div>'
    + '<div class="scope-row"><span class="scope-row-label">Checks</span><span data-scope-lenses class="scope-chips"></span>'
    + '<span class="muted scope-row-note">Lenses choose which checks the campaign runs; none chosen runs them all.</span></div>'
    + '<div class="scope-row"><input type="search" data-scope-search aria-label="Search obligations" placeholder="Search by name or ID">'
    + '<button type="button" class="secondary" data-scope-all data-testid="' + id + '-select-shown">Select all shown</button>'
    + '<button type="button" class="secondary" data-scope-none data-testid="' + id + '-clear-shown">Clear shown</button></div>'
    + '<div class="campaign-scope-options" data-scope-options></div>'
    + '<div class="scope-lenses-today" data-scope-lens-today data-testid="' + id + '-lens-today"></div>'
    + '<button type="button" class="secondary" data-scope-retry hidden>Retry</button></fieldset>';
}
function asCampaignScopeBuilder(box) {
  const el = q => box.querySelector(q), count = el('[data-scope-count]'), list = el('[data-scope-options]');
  const search = el('[data-scope-search]'), retry = el('[data-scope-retry]');
  const facets = { domain: new Set(), type: new Set(), source: new Set() }, lenses = new Set(), removed = new Set(), added = new Set();
  let packs = null, standing = [], installed = [], items = null, reading = 0, shown = [];
  // Where the selection stands today, so the acceptance rule is set against it and a minimum below
  // what the evidence already establishes is said, never set unknowingly.
  const form = box.closest('form'), minimum = form && form.elements.minimum, noFail = form && form.elements.no_failing_checks;
  const minNote = form && form.querySelector('[data-minimum-note]');
  let today = null;
  const STANDING = { established: ['established', 'scope-st-ok'], failing: ['failing', 'scope-st-fail'],
    unproven: ['unproven', 'scope-st-open'], no_check: ['no check yet', 'scope-st-none'] };
  const noteMinimum = () => {
    if (!minNote) return;
    if (!today || !today.n) { minNote.textContent = ''; return; }
    const m = minimum.valueAsNumber, gap = m - today.pct, lines = [];
    if (Number.isNaN(m)) { /* nothing to compare until a number is entered */ }
    else if (gap < 0) lines.push('<span class="scope-warn" data-testid="campaign-new-minimum-below">Below today’s ' + today.pct
      + '%: this campaign would accept fewer established obligations than the evidence already shows.</span>');
    else if (gap === 0) lines.push('Today’s evidence already meets this.');
    else lines.push('Today ' + today.pct + '%: the evidence must establish ' + Math.ceil(gap * today.n / 100) + ' more of ' + today.n + '.');
    if (noFail.checked && today.failing) lines.push(today.failing + ' of these fail today, so zero failing checks is not met yet.');
    minNote.innerHTML = lines.filter(Boolean).join(' ');
  };
  if (minimum) { minimum.addEventListener('input', noteMinimum); noFail.addEventListener('change', noteMinimum); }
  const sourceOf = x => x.provenance === 'foundation' ? 'foundation' : x.provenance === 'local' ? 'local'
    : String(x.provenance || '').startsWith('pack:') ? String(x.provenance).slice(5) : ((x.via || [])[0] || 'local');
  const sourceLabel = v => v === 'foundation' ? 'Foundation' : v === 'local' ? 'Project’s own'
    : ((installed.find(p => p.name === v) || {}).title || asHumanize(v));
  const valueOf = (x, f) => f === 'source' ? sourceOf(x) : (x[f] || 'unstated');
  const labelOf = (f, v) => f === 'source' ? sourceLabel(v) : asHumanize(v);
  const chip = (attrs, label, on, n, tip) => '<button type="button" class="scope-chip' + (on ? ' on' : '') + '" aria-pressed="' + on + '" ' + attrs
    + (tip ? ' data-tooltip="' + escapeHtml(tip) + '"' : '') + '>' + escapeHtml(label) + (n == null ? '' : ' <small>' + n + '</small>') + '</button>';
  // Facets narrow by AND across rows and OR within one; nothing chosen in a row keeps the whole row.
  const keep = (x, except) => Object.entries(facets).every(([f, on]) => f === except || !on.size || on.has(valueOf(x, f)));
  // A campaign starts empty and the person brings knowledge in (12-12): a chip brings in what
  // matches it (choices in one row add up; across rows they combine), a tick brings in one item, an
  // untick leaves one out. Nothing chosen in a row leaves that row open.
  const anyFacet = () => Object.values(facets).some(on => on.size);
  const inCampaign = x => !removed.has(x.key) && (added.has(x.key) || (anyFacet() && keep(x)));
  const chosen = () => (items || []).filter(inCampaign);
  const draw = () => {
    el('[data-scope-packs]').innerHTML = installed.map(p => chip('data-scope-pack="' + escapeHtml(p.name) + '" data-testid="scope-pack-' + escapeHtml(p.name) + '"',
      p.title, packs.includes(p.name), null, p.description + (standing.includes(p.name) ? ' (adopted by this project)' : ''))).join('')
      || '<span class="muted">No packs are installed.</span>';
    for (const f of Object.keys(facets)) {
      const counts = new Map();
      // A chip's number is what choosing it would bring, given the other rows' choices; every value
      // stays listed, so a chip at 0 says the other filters exclude it rather than disappearing.
      for (const x of items) if (!counts.has(valueOf(x, f))) counts.set(valueOf(x, f), 0);
      for (const x of items) if (keep(x, f)) counts.set(valueOf(x, f), counts.get(valueOf(x, f)) + 1);
      el('[data-scope-facet="' + f + '"]').innerHTML = [...counts].sort((a, b) => b[1] - a[1])
        .map(([v, n]) => chip('data-facet="' + f + '" data-value="' + escapeHtml(v) + '" data-testid="scope-facet-' + f + '-' + escapeHtml(v) + '"',
          labelOf(f, v), facets[f].has(v), n)).join('');
    }
    el('[data-scope-lenses]').innerHTML = Object.entries(AS_LENS_LABEL).map(([v, l]) => chip('data-lens="' + v + '" data-testid="scope-lens-' + v + '"', l, lenses.has(v))).join('');
    const pick = chosen(), q = search.value.trim().toLowerCase();
    const inFacets = items.filter(x => keep(x));
    count.innerHTML = '<strong>' + pick.length + '</strong> of ' + items.length + ' applicable obligations'
      + (!pick.length ? ' <span class="muted">· choose a pack, domain, kind or source, or tick obligations below, to bring them in</span>' : '')
      + (added.size ? ' <span class="muted">· ' + added.size + ' added by hand</span>' : '')
      + (removed.size ? ' <span class="muted">· ' + removed.size + ' left out by hand</span>' : '');
    const by = s => pick.filter(x => x.standing === s).length;
    today = { n: pick.length, established: by('established'), failing: by('failing'), unproven: by('unproven'), none: by('no_check') };
    today.pct = today.n ? Math.round(100 * today.established / today.n) : 0;
    el('[data-scope-today]').innerHTML = !today.n ? '' : 'Today <strong data-testid="scope-today-pct">' + today.pct + '%</strong> established: '
      + [[today.established, 'established'], [today.failing, 'failing'], [today.unproven, 'unproven'], [today.none, 'with no check yet']]
        .filter(([n]) => n).map(([n, l]) => n + ' ' + l).join(' · ')
      + (lenses.size ? ' <span class="muted">(read with every check; the chosen lenses may run fewer)</span>' : '');
    // The same reading lens by lens: how many selected obligations a check of each lens binds, and
    // how those checks stand. A chosen lens is marked; with none chosen the campaign runs them all.
    const lensRows = [...Object.keys(AS_LENS_LABEL), null].map(lens => {
      const has = st => pick.filter(x => (x.checks || []).some(c => (c.lens || null) === lens && (!st || c.state === st))).length;
      return { lens, covered: has(), passing: has('passing'), failing: has('failing') };
    }).filter(r => r.lens || r.covered);
    el('[data-scope-lens-today]').innerHTML = !today.n ? '' : (!lensRows.some(r => r.covered) ? '' : '<p class="scope-lens-lead">Today, by lens</p><table class="scope-lens-table" data-testid="scope-lens-breakdown"><thead><tr><th>Lens</th>'
      + '<th>Bound by a check</th><th>Passing</th><th>Failing</th></tr></thead><tbody>'
      + lensRows.map(r => '<tr data-testid="scope-lens-row-' + (r.lens || 'none') + '"' + (r.lens && lenses.has(r.lens) ? ' class="on"' : '') + '><td>'
        + escapeHtml(r.lens ? AS_LENS_LABEL[r.lens] : 'No lens') + '</td><td>' + r.covered + ' of ' + today.n + '</td><td>' + r.passing + '</td><td>' + r.failing + '</td></tr>').join('')
      + '</tbody></table>') + (today.none ? '<p class="muted">' + today.none + ' selected obligation' + (today.none === 1 ? ' has' : 's have') + ' no check in any lens yet.</p>' : '');
    noteMinimum();
    shown = inFacets.filter(x => !q || (x.name + ' ' + x.key).toLowerCase().includes(q));
    list.innerHTML = shown.map(x => '<label data-testid="scope-item"><input type="checkbox" value="' + escapeHtml(x.key) + '"' + (inCampaign(x) ? ' checked' : '') + '>'
      + '<span>' + escapeHtml(x.name) + ' <small class="scope-st ' + (STANDING[x.standing] || STANDING.no_check)[1] + '">' + (STANDING[x.standing] || STANDING.no_check)[0] + '</small> <small class="muted">' + escapeHtml([asHumanize(x.domain || ''), asHumanize(x.type || ''), sourceLabel(sourceOf(x))].filter(Boolean).join(' · ')) + '</small></span></label>').join('')
      || '<p class="muted">No obligation matches.</p>';
  };
  const read = async () => {
    const mine = ++reading;
    retry.hidden = true;
    count.textContent = 'Reading the knowledge that applies…';
    const qp = new URLSearchParams(window._asProject ? { project: window._asProject } : {});
    if (packs) qp.set('packs', packs.join(',') || ',');
    const d = await fetch('/api/campaigns/scope-preview?' + qp).then(r => r.json()).catch(() => null);
    if (mine !== reading || !box.isConnected) return;
    if (!d || !d.ok) { count.textContent = (d && d.error) || 'The knowledge could not be read.'; retry.hidden = false; return; }
    packs = d.packs; standing = d.standing_packs || []; installed = d.installed || []; items = d.items || [];
    draw();
  };
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || !items) return;
    if (b.dataset.scopePack) { const n = b.dataset.scopePack; packs = packs.includes(n) ? packs.filter(x => x !== n) : [...packs, n]; read(); return; }
    if (b.dataset.facet) { const on = facets[b.dataset.facet]; on.has(b.dataset.value) ? on.delete(b.dataset.value) : on.add(b.dataset.value); draw(); return; }
    if (b.dataset.lens) { lenses.has(b.dataset.lens) ? lenses.delete(b.dataset.lens) : lenses.add(b.dataset.lens); draw(); return; }
    if (b.hasAttribute('data-scope-all')) { for (const x of shown) { removed.delete(x.key); if (!inCampaign(x)) added.add(x.key); } draw(); return; }
    if (b.hasAttribute('data-scope-none')) { for (const x of shown) { added.delete(x.key); if (inCampaign(x)) removed.add(x.key); } draw(); }
  });
  list.addEventListener('change', e => {
    const x = items.find(i => i.key === e.target.value); if (!x) return;
    added.delete(x.key); removed.delete(x.key);
    if (e.target.checked !== inCampaign(x)) (e.target.checked ? added : removed).add(x.key);
    draw();
  });
  search.addEventListener('input', () => { if (items) draw(); });
  retry.addEventListener('click', read);
  read();
  return () => {
    if (!items) throw new Error('The knowledge for this campaign has not been read yet.');
    const pick = chosen();
    if (!pick.length) throw new Error('Nothing is in this campaign yet: choose a pack, domain, kind or source, or tick obligations.');
    // Everything, or domains alone with nothing changed by hand, stays a rule, so knowledge added
    // later joins the campaign; any other choice is saved as the list of obligations it produced.
    const byHand = added.size || removed.size;
    const scope = pick.length === items.length && !removed.size ? { description: 'Every applicable obligation' }
      : !byHand && facets.domain.size && !facets.type.size && !facets.source.size ? { domains: [...facets.domain] }
      : { obligations: pick.map(x => x.key) };
    if (lenses.size) scope.lenses = [...lenses];
    return { scope, packs: [...packs] };
  };
}
function asCampaignNewForm() {
  const options = values => Object.entries(values).map(([id, label]) => '<option value="' + id + '">' + escapeHtml(label) + '</option>').join('');
  return '<form class="campaign-form" data-testid="campaign-new-form" hidden>'
    + '<div class="campaign-form-grid"><label>Campaign name<input name="name" data-testid="campaign-new-name" required></label>'
    + '<label>Assurance goal<input name="purpose" data-testid="campaign-new-purpose" placeholder="What should the evidence establish?" required></label></div>'
    + asCampaignScopeBuilderFields('campaign-new-scope')
    + '<div class="campaign-form-grid"><label>Minimum % established<input name="minimum" data-testid="campaign-new-minimum" type="number" min="0" max="100" value="100" required><span class="muted scope-min-note" data-minimum-note data-testid="campaign-new-minimum-note" aria-live="polite"></span></label>'
    + '<label class="campaign-choice"><input type="checkbox" name="no_failing_checks" checked>Require zero failing checks</label></div>'
    + '<details class="campaign-panel"><summary>Advanced settings</summary><div class="campaign-form-grid">'
    + '<label>Assurance policy<select name="rigor"><option value="">Project policy</option>' + options(AS_RIGOR) + '</select></label>'
    + '<label>Execution schedule<select name="trigger">' + options(AS_TRIGGER) + '</select></label>'
    + '<label>Maximum evidence age (days)<input name="age" type="number" min="1" placeholder="Use each check’s limit"></label></div></details>'
    + '<div class="row"><button type="submit" data-testid="campaign-create">Create draft</button><button type="button" class="secondary" data-campaign-cancel>Cancel</button>'
    + '<span class="muted" role="status" data-campaign-create-message></span></div></form>';
}
async function asCampaignNew(form, getScope) {
  const m = form.querySelector('[data-campaign-create-message]'), submit = form.querySelector('[type="submit"]');
  const fields = form.elements;
  let scope, packs;
  try { ({ scope, packs } = getScope()); } catch (e) { m.textContent = e.message; return; }
  const purpose = fields.purpose.value.trim();
  if (!purpose) { m.textContent = 'Enter an assurance goal.'; fields.purpose.focus(); return; }
  const body = { name: fields.name.value.trim(), purpose, scope, ...(packs ? { packs } : {}), schedule: { trigger: fields.trigger.value },
    acceptance: { established_min_pct: fields.minimum.valueAsNumber, no_failing_checks: fields.no_failing_checks.checked } };
  if (fields.rigor.value || fields.age.value) {
    body.policy = { rigor: fields.rigor.value || 'standard' };
    if (fields.age.value) body.policy.max_evidence_age_days = fields.age.valueAsNumber;
  }
  submit.disabled = true;
  m.textContent = 'Creating draft…';
  const r = await fetch('/api/campaigns/create', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody(body) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (!form.isConnected) return;
  submit.disabled = false;
  if (!r.ok) { m.textContent = r.error || 'The draft could not be created.'; return; }
  asSelectCampaign(r.campaign.id, asCampaignsView);
}
function asCampaignListRow(c) {
  const last = c.latest_execution, ob = (last || {}).obligations || {}, p = (last || {}).posture || {};
  const goal = c.purpose || (c.objectives || [])[0] || asCampaignScopeLabel(c);
  const latest = !last ? 'Awaiting assessment'
    : (ob.included == null ? (p.established_pct == null ? 'Result recorded' : p.established_pct + '% established')
      : (ob.established ?? (ob.assurance || {}).established ?? 0) + ' of ' + ob.included + ' established');
  return '<button type="button" class="campaign-list-row" data-testid="campaign-row" data-campaign-id="' + escapeHtml(c.id) + '">'
    + '<span><strong>' + escapeHtml(c.name) + '</strong><span class="muted">' + escapeHtml(goal) + '</span></span>'
    + '<span><strong>' + escapeHtml(latest) + '</strong><span class="muted">' + (last ? escapeHtml(asWhen(last.started_at)) : '') + '</span></span>'
    + '<span>' + asCampaignStatus(c) + '</span></button>';
}
let asCampaignsRender = 0;
async function asCampaignsView() {
  const box = document.getElementById('asCampaignsView'), render = ++asCampaignsRender;
  const prev = box.querySelector('#campaignsDetail');
  const detailsOpen = new Set(prev ? [...prev.querySelectorAll('details[open][data-testid]')].map(x => x.dataset.testid) : []);
  if (prev && prev.children.length) asReading(prev, 'Reading the campaign…');
  const d = await asCampaigns(), rows = d.campaigns || [];
  if (render !== asCampaignsRender) return;
  if (!d.available) return asNoData(box, d.error || 'No conjecture.yaml found.');
  const sel = asSelectedCampaign(rows);
  box.innerHTML = '<div class="card campaign-workspace"><div class="campaign-toolbar">'
    + (sel ? '<a href="#/campaigns" data-testid="campaign-all">‹ All campaigns</a>' : '<h2>Assurance campaigns</h2>')
    + '<button type="button" class="secondary" data-testid="campaign-new" aria-expanded="false">+ New campaign</button></div>'
    + asCampaignNewForm()
    + (sel ? '<div id="campaignsDetail" data-testid="campaigns-detail"></div>'
      : rows.length ? '<div class="campaign-list" data-testid="campaigns-list">' + rows.map(asCampaignListRow).join('') + '</div>'
      : '<p class="muted" data-testid="campaigns-none">Create a campaign to verify a specific goal.</p>') + '</div>';
  const form = box.querySelector('[data-testid="campaign-new-form"]'), create = box.querySelector('[data-testid="campaign-new"]');
  let getScope;
  // Creating a campaign is a page of its own: the existing campaigns (or the one open) step aside so
  // the form is all there is to read, and come back on Cancel (12-12).
  const aside = [...box.querySelectorAll('[data-testid="campaigns-list"], [data-testid="campaigns-none"], #campaignsDetail')];
  const heading = box.querySelector('.campaign-toolbar > h2, [data-testid="campaign-all"]'), headingHtml = heading.outerHTML;
  create.onclick = () => {
    form.hidden = !form.hidden;
    create.setAttribute('aria-expanded', String(!form.hidden));
    create.hidden = !form.hidden;
    for (const x of aside) x.hidden = !form.hidden;
    box.querySelector('.campaign-toolbar').firstElementChild.outerHTML = form.hidden ? headingHtml
      : '<h2 data-testid="campaign-new-heading">New campaign</h2>';
    if (form.hidden) {
      const back = box.querySelector('[data-testid="campaign-all"]');
      if (back) back.onclick = e => { e.preventDefault(); asSelectCampaign('', asCampaignsView); };
    }
    if (!form.hidden) {
      getScope ||= asCampaignScopeBuilder(form.querySelector('.campaign-scope'));
      form.elements.name.focus();
    }
  };
  form.querySelector('[data-campaign-cancel]').onclick = () => { create.click(); create.focus(); };
  form.onsubmit = e => { e.preventDefault(); asCampaignNew(form, getScope); };
  for (const row of box.querySelectorAll('[data-campaign-id]')) row.onclick = () => asSelectCampaign(row.dataset.campaignId, asCampaignsView);
  const det = box.querySelector('#campaignsDetail');
  if (!det) return;
  box.querySelector('[data-testid="campaign-all"]').onclick = e => { e.preventDefault(); asSelectCampaign('', asCampaignsView); };
  asReading(det, 'Reading the campaign…');
  const cd = await asCampaignData(sel);
  if (render !== asCampaignsRender) return;
  window._asCpDetail = cd.ok ? cd : null;
  if (!cd.ok) return asNoData(det, cd.error || 'The campaign could not be read.');
  det.innerHTML = asCampaignDetail(cd);
  if (prev && prev.dataset.campaign === sel) {
    for (const el of det.querySelectorAll('details[data-testid]')) el.open = detailsOpen.has(el.dataset.testid);
  }
  det.dataset.campaign = sel;
  asCampaignExcDraw();
  asCampaignWire(det, cd);
}
// What each determination of a system type is called, and its colour (green: shown by evidence;
// blue: declared; amber: in tension; grey: ruled out or unknown).
const AS_TYPE_DET = {
  established: ['Established', '#047857', '#ecfdf5'], observed_unnamed: ['Observed, not named', '#b45309', '#fffbeb'],
  declared: ['Declared', '#1d4ed8', '#eff6ff'], implied: ['Implied by capabilities', '#b45309', '#fffbeb'],
  contradicted: ['Contradicted', '#b91c1c', '#fef2f2'], named_only: ['Named only', '#52525b', '#f4f4f5'],
  not_this_type: ['Not this type', '#52525b', '#f4f4f5'], undetermined: ['Undetermined', '#52525b', '#f4f4f5'] };
// Independence is a standing, not a weight: who has examined a capability, and whether they agree.
const AS_STANDING = { self_reported: ['self-reported', '#52525b', '#f4f4f5'], independently_observed: ['independently observed', '#1d4ed8', '#eff6ff'],
  corroborated: ['corroborated', '#047857', '#ecfdf5'], disputed: ['disputed', '#b45309', '#fffbeb'], independently_verified: ['independently verified', '#047857', '#ecfdf5'] };
const asStanding = (d, dv) => { const s = AS_STANDING[d && d.standing];
  return s ? '<div data-testid="cap-standing-' + escapeHtml(d.capability || '') + '" style="margin-top:.2rem">' + asChip(s[0], s[1], s[2]) + asTip(((dv && dv.standings) || {})[d.standing] || '') + '</div>' : ''; };
// Who made an observation, and whether that observer is independent of the project.
const asObserverBadge = pl => { const k = pl && pl.observed_by && pl.observed_by.kind; if (!k) return '';
  const ind = k === 'conjecture_agent' || k === 'person';
  return '<div data-testid="proposal-observer" style="margin-top:.2rem">' + asChip('observed by ' + (AS_OBSERVER[k] || k), ind ? '#1d4ed8' : '#52525b', ind ? '#eff6ff' : '#f4f4f5')
    + (ind ? ' ' + asChip('independent', '#1d4ed8', '#eff6ff') : '') + '</div>'; };
const AS_OBSERVER = { project_agent: 'the project’s coding agent', conjecture_agent: 'Conjecture’s discovery agent', person: 'a person' };
// The agentic system type: determined by code from each type's defining capabilities, as declared in
// conjecture.yaml and as observed by discovery. The project's own list of types is one input.
function asSuaTypes(dv) {
  const types = (dv && dv.system_types) || [], defs = (dv && dv.type_determinations) || {};
  if (!types.length) return '<div class="card" data-testid="sua-system-type"><strong>Agentic system type</strong><p class="muted" style="font-size:13px">Discovery could not be read, so the type is not determined.</p></div>';
  const capState = d => (d.observed ? 'observed ' + d.observed + (d.observed_by && d.observed_by.kind ? ' by ' + (AS_OBSERVER[d.observed_by.kind] || d.observed_by.kind) : '')
    : d.declared === true ? 'declared present, not observed' : d.declared === false ? 'declared absent, not observed' : 'neither declared nor observed');
  const row = t => { const c = AS_TYPE_DET[t.determination] || [t.determination, '#52525b', '#f4f4f5'];
    return '<div data-testid="sua-type-' + t.type + '" style="padding:.55rem 0;border-top:1px solid #f4f4f5"><div class="row" style="justify-content:space-between;gap:.6rem"><span style="font-size:14px;font-weight:600">' + escapeHtml(t.label) + '</span>' + asChip(c[0], c[1], c[2]) + '</div>'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(defs[t.determination] || '') + '.</div>'
      + '<div style="font-size:12px;margin-top:.2rem">' + (t.defining.length ? t.defining.map(d => escapeHtml(d.label || d.capability) + ': <span class="muted">' + escapeHtml(capState(d)) + '</span>').join(' · ') : '<span class="muted">No defining capability in the taxonomy.</span>')
      + (t.named ? ' · <span class="muted">named in conjecture.yaml</span>' : '') + '</div></div>'; };
  const minor = t => !t.named && ['not_this_type', 'undetermined'].includes(t.determination);
  const shown = types.filter(t => !minor(t)), rest = types.filter(minor);
  const observed = (dv.accepted || 0) > 0;
  return '<div class="card" data-testid="sua-system-type"><strong style="font-size:15px">Agentic system type</strong>'
    + '<p class="muted" style="font-size:12px;margin:.2rem 0 .3rem">Determined by code from each type’s defining capabilities: what conjecture.yaml declares, and what accepted discovery observations show. An observation outranks a declaration; the types the project names are one input, not the answer.</p>'
    + shown.map(row).join('')
    + (rest.length ? '<div class="muted" data-testid="sua-type-rest" style="font-size:12px;border-top:1px solid #f4f4f5;padding-top:.45rem">' + rest.map(t => escapeHtml(t.label) + ' (' + (AS_TYPE_DET[t.determination] || [t.determination])[0].toLowerCase() + ')').join(' · ') + '</div>' : '')
    + '<p data-testid="sua-type-evidence" style="font-size:12px;margin:.5rem 0 0">' + (observed
      ? 'Observations accepted: ' + dv.accepted + ', by ' + (dv.observers || []).map(o => AS_OBSERVER[o] || o).join(', ') + '.' + (dv.independent ? '' : ' None is independent of the project: Conjecture’s discovery agent has not observed this system.')
      : 'No observation has been accepted, so every type here rests on the declaration alone. Conjecture’s discovery agent has not observed this system.')
    + (dv.pending ? ' ' + dv.pending + ' observation' + (dv.pending === 1 ? '' : 's') + ' wait for a person’s decision.' : '') + ' <a href="#/system-context?tab=capabilities" style="color:#52525b;text-decoration:none">›</a></p></div>';
}
// What the system brought in: everything ingested from the project, kept apart from the foundation
// Conjecture brings to every assessment.
function asSuaIntake(reg, dv, stk, pk) {
  const prof = reg.profile || {}, caps = prof.capabilities || {}, sc = reg.scope || {}, ag = reg.agents || {};
  const own = [...(reg.failure_modes || []), ...(reg.knowledge || [])].filter(m => m.provenance !== 'foundation' && !String(m.provenance || '').startsWith('pack:')).length;
  const found = [...(reg.failure_modes || []), ...(reg.knowledge || [])].filter(m => m.provenance === 'foundation').length;
  const CTX = { agent_instructions: 'Agent instructions', constitution: 'Engineering constitution', guidance: 'Engineering guidance', practices: 'Engineering practices', remediation: 'Remediation discipline', governance: 'Engineering governance' };
  const line = (what, from, detail, tid) => '<tr data-testid="' + tid + '" style="border-top:1px solid #f4f4f5"><td style="padding:.35rem .3rem;font-weight:600">' + what + '</td><td class="muted" style="padding:.35rem .3rem"><code>' + escapeHtml(from) + '</code></td><td style="padding:.35rem .3rem">' + detail + '</td></tr>';
  const rows = [line('System profile', 'conjecture.yaml', (prof.types || []).length + ' named types · ' + Object.keys(caps).length + ' declared capabilities' + (prof.access ? ' · ' + escapeHtml(asHumanizeKey(prof.access)) + ' access' : '') + (prof.architecture ? ' · ' + escapeHtml(asHumanizeKey(prof.architecture)) : ''), 'sua-in-profile'),
    line('Scope and surfaces', 'conjecture.yaml', sc.declared ? (sc.surfaces || []).length + ' declared surfaces' : '<span class="muted">not declared</span>', 'sua-in-scope'),
    line('Agents and tools', ag.declared && ag.registry ? ag.registry.path : 'conjecture.yaml', ag.declared ? (ag.list || []).length + ' agents read from the project’s agent registry' : '<span class="muted">not declared</span>', 'sua-in-agents')];
  (reg.sources || []).filter(s => s.kind === 'registry').forEach((s, i) => rows.push(line('Project knowledge', s.ref, s.entries + ' entries', 'sua-in-registry-' + i)));
  (reg.sources || []).filter(s => String(s.kind).startsWith('engineering_context:')).forEach(s => { const k = s.kind.split(':')[1];
    rows.push(line(CTX[k] || asHumanizeKey(k), s.ref, s.present ? (k === 'constitution' ? (reg.constitution || []).length + ' rules' : 'read as engineering context') : '<span class="muted">declared, file missing</span>', 'sua-in-ctx-' + k)); });
  if (stk && stk.reading) rows.push(line('Technology stack', '', '<span class="muted"><span class="as-spin"></span> reading the stack\u2026</span>', 'sua-in-stack'));
  else if (stk && stk.declared) rows.push(line('Technology stack', stk.path || '', stk.present ? stk.components + ' components' + (stk.generated_by ? ', generated by ' + escapeHtml(stk.generated_by) : '') : '<span class="muted">declared, file missing</span>', 'sua-in-stack'));
  rows.push(line('Discovery observations', '.conjecture/proposals', dv && dv.available ? (dv.accepted || 0) + ' accepted · ' + (dv.pending || 0) + ' pending' : '<span class="muted">not read</span>', 'sua-in-discovery'));
  const adopted = (pk && pk.adopted) || [];
  rows.push(line('Adopted packs', 'conjecture.yaml', adopted.length ? adopted.map(escapeHtml).join(', ') : '<span class="muted">none adopted</span>', 'sua-in-packs'));
  return '<div class="card" data-testid="sua-intake"><strong style="font-size:15px">What this system brought in</strong>'
    + '<p class="muted" style="font-size:12px;margin:.2rem 0 .3rem">Everything Conjecture read from this project: declared in conjecture.yaml, ingested from the files it names, or observed by discovery. ' + own + ' knowledge entries are the project’s own.</p>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse">' + rows.join('') + '</table>'
    + '<p class="muted" data-testid="sua-in-foundation" style="font-size:12px;margin:.5rem 0 0">Not brought in: Conjecture’s foundation, ' + found + ' entries, is part of every assessment and is shown in the Library.</p></div>';
}
// System under assurance: described once, referenced by every campaign.
// What is missing before the numbers mean something, and who acts next: computed by the same
// status operation the agent calls first and the CLI prints (conjecture status). Missing first.
async function asReadinessCard(tries) {
  const el = document.getElementById('asReadiness');
  if (!el) { if ((tries || 0) < 40) setTimeout(() => asReadinessCard((tries || 0) + 1), 250); return; }
  const r = await fetch('/api/status' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(x => x.json()).catch(() => null);
  if (!r || !r.ok) { el.innerHTML = ''; return; }
  if (r.ready) { el.innerHTML = '<div class="muted" data-testid="readiness-ready" style="font-size:12px;margin-bottom:.5rem">\u2713 Nothing missing: every figure below rests on bound checks and a current execution.</div>'; return; }
  const items = (r.items || []).slice().sort((a, b) => (a.state === 'done') - (b.state === 'done'));
  const who = a => a === 'person' ? asChip('you', '#202124', '#f4f4f5') : asChip('agent', '#6d28d9', '#f5f3ff');
  el.innerHTML = '<details class="card" data-testid="readiness" open><summary style="cursor:pointer"><strong>What is missing before these numbers mean something</strong> <span class="muted" style="font-size:12px">\u00b7 ' + r.missing + ' of ' + items.length + ' steps</span></summary>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0 .2rem">Computed from the record. Agent steps are done by a coding agent with the Conjecture skills (it reads this same list first); yours are decisions, commits and executions.</p>'
    + items.map(i => '<div data-testid="readiness-' + escapeHtml(i.key) + '" style="display:flex;gap:.6rem;align-items:flex-start;border-top:1px solid #f4f4f5;padding:.4rem 0;font-size:13px">'
      + '<span style="width:1rem;color:' + (i.state === 'done' ? '#166534' : '#a1a1aa') + '">' + (i.state === 'done' ? '\u2713' : i.state === 'unknown' ? '?' : '\u25cb') + '</span>'
      + '<div style="flex:1"><div><span style="' + (i.state === 'done' ? 'color:#52525b' : 'font-weight:600') + '">' + escapeHtml(i.label) + '</span> ' + (i.state === 'done' ? '' : i.state === 'unknown' ? asChip('not known here', '#52525b', '#f4f4f5') : who(i.actor)) + '</div>'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(i.detail) + '</div>'
      + (i.state === 'done' ? '' : '<div style="font-size:12px;margin-top:.15rem">' + escapeHtml(i.next || '')
        + (i.skill ? ' <span class="muted">Ask your agent: </span><span class="mono">/' + escapeHtml(i.skill) + '</span>' : '')
        + (i.route ? ' <a href="#/' + escapeHtml(i.route) + '" style="color:inherit">' + escapeHtml(i.where) + ' \u203a</a>' : '') + '</div>')
      + '</div></div>').join('') + '</details>';
}
// Setting up a system, in order: declare it, discover what is there, accept the baseline, run a campaign.
// One place says where the project is in that order and what to do next. Every step can be taken out of
// order (nothing here blocks); a step taken early says what it rests on.
async function asSetupPath() {
  const el = document.getElementById('asSetup');
  if (!el) return;
  const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '', cq = typeof asCpQ === 'function' ? asCpQ() : q;
  const [st, dv, bl, cps] = await Promise.all([fetch('/api/status' + q).then(r => r.json()).catch(() => null), fetch('/api/discovery' + q).then(r => r.json()).catch(() => null),
    fetch('/api/campaigns/baseline' + cq).then(r => r.json()).catch(() => null), fetch('/api/campaigns' + cq).then(r => r.json()).catch(() => null)]);
  if (!st || !st.ok) { el.innerHTML = ''; return; }
  const item = k => (st.items || []).find(i => i.key === k) || {};
  const seen = (dv && dv.accepted) || 0, waiting = (dv && dv.pending) || 0, camps = (cps && cps.campaigns) || [];
  const based = bl && bl.ok && bl.version, blPending = bl && bl.pending;
  const executed = item('campaign').state === 'done';
  const steps = [
    { key: 'declare', title: 'Declare the system', done: item('described').state === 'done',
      detail: item('described').detail || 'The project file says what the system is, what it can do and what is in scope.',
      go: ['#/system-context', 'System profile'] },
    { key: 'discover', title: 'Discover what is there', done: seen > 0,
      detail: seen ? seen + ' observation' + (seen === 1 ? '' : 's') + ' accepted' + (waiting ? ', ' + waiting + ' waiting in Review' : '') + '.'
        : waiting ? waiting + ' observation' + (waiting === 1 ? '' : 's') + ' waiting for your decision in Review.'
        : 'Nothing has been observed yet: the declaration is a claim nobody has checked against the code. Run Conjecture\'s discovery agent below, or have a coding agent with the Conjecture skills read the code (/conjecture-discover); you accept or reject what each files in Review.',
      run: true,
      go: waiting ? ['#/proposals', 'Review'] : ['#/system-context', 'Capabilities'] },
    { key: 'baseline', title: 'Accept the baseline', done: !!based && !blPending,
      detail: based ? 'Baseline v' + bl.version + (blPending ? '; the declaration changed since, so a revision waits for you.' : ' is the accepted declaration.')
        : 'Nobody has accepted the declaration yet. Accepting records your name and fixes what every campaign is assessed against.',
      warn: !seen && (based || blPending) ? 'Nothing has been observed: ' + (based ? 'the accepted baseline rests' : 'accepting now rests') + ' on the declaration alone.' : '',
      go: ['#/baseline', 'Baseline'] },
    { key: 'campaign', title: 'Plan and run a campaign', done: executed,
      detail: camps.length ? (item('campaign').detail || camps.length + ' campaign' + (camps.length === 1 ? '' : 's') + '.') : 'No campaign yet. A campaign sets what is assured, its policy and acceptance, and records each execution.',
      go: ['#/campaigns', camps.length ? 'Campaigns' : 'Create a campaign'] }];
  const now = steps.findIndex(x => !x.done);
  if (now < 0) { el.innerHTML = ''; return; }
  el.innerHTML = '<div class="card" data-testid="setup-path"><div style="font-size:17px;font-weight:600">Set up this system</div>'
    + '<div class="muted" style="font-size:13px">' + steps.filter(x => x.done).length + ' of ' + steps.length + ' steps done</div>'
    + steps.map((x, i) => { const cur = i === now;
      return '<div data-testid="setup-' + x.key + '" data-state="' + (x.done ? 'done' : cur ? 'now' : 'later') + '" style="display:flex;gap:.75rem;padding:.7rem 0;border-top:1px solid #f4f4f5;align-items:flex-start">'
        + '<span style="flex:none;width:1.6rem;height:1.6rem;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:13px;font-weight:600;'
        + (x.done ? 'background:#ecfdf5;color:#047857">✓' : cur ? 'background:#202124;color:#fff">' + (i + 1) : 'background:#f4f4f5;color:#71717a">' + (i + 1)) + '</span>'
        + '<div style="flex:1"><div style="font-size:14px;font-weight:600">' + escapeHtml(x.title) + '</div>'
        + '<div style="font-size:13px;margin-top:.1rem"' + (x.done ? ' class="muted"' : '') + '>' + escapeHtml(x.detail) + '</div>'
        + (x.run && cur ? '<div id="asSetupDiscovery"></div>' : '')
        + (x.warn ? '<div data-testid="setup-warn" style="font-size:13px;margin-top:.25rem;color:#92400e">' + escapeHtml(x.warn) + '</div>' : '') + '</div>'
        + '<a href="' + x.go[0] + '" style="flex:none;font-size:13px;text-decoration:none;' + (cur ? 'padding:.35rem .8rem;border-radius:.6rem;background:#202124;color:#fff' : 'color:#52525b') + '">' + escapeHtml(x.go[1]) + ' ›</a></div>'; }).join('')
    + '</div>';
  asDiscoveryPanel(document.getElementById('asSetupDiscovery'), { onStart: () => {} });
}
async function asSuaView() {
  const box = document.getElementById('asSuaView');
  const pq = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  asReading(box, 'Reading the system\u2019s declaration and observations\u2026');
  // The stack scan is slow; the page is drawn without it and the row filled in when it arrives.
  const stkP = fetch('/api/stack' + pq).then(r => r.json()).catch(() => null);
  const [reg, dv, pk] = await Promise.all([asRegistry(), fetch('/api/discovery' + pq).then(r => r.json()).catch(() => null),
    fetch('/api/packs').then(r => r.json()).catch(() => null)]);
  let stk = { reading: true };
  // The profile, map and engineering context are the tabs beside this one, so they are not repeated
  // here as links; the agentic system type lives on the profile, beside the capabilities it rests on.
  box.innerHTML = reg && reg.available ? '<div id="asSetup"></div><div id="asReadiness"></div><div id="asSuaIntake">' + asSuaIntake(reg, dv, stk, pk) + '</div><div id="asAlignment"></div>'
    : '<div class="card muted" data-testid="sua-overview">' + escapeHtml((reg && reg.hint) || 'No conjecture.yaml found.') + '</div>';
  if (!reg || !reg.available) return;
  asSetupPath();
  asReadinessCard();
  asAlignmentCard();
  stk = await stkP;
  const at = document.getElementById('asSuaIntake');
  if (at) at.innerHTML = asSuaIntake(reg, dv, stk, pk);
}
const AS_SRC_LABEL = { foundation: 'Foundation', pack: 'Packs', project: "Project's own" };
/* The whole knowledge base, every entry by source, with what is in and what is left out. */
function asWholeKnowledge(reg, pk) {
  const notAdopted = ((pk || {}).installed || []).filter(i => !((pk || {}).adopted || []).includes(i.name));
  const st = window._asWk || (window._asWk = { q: '', src: '', state: '' });
  const entries = [...(reg.failure_modes || []), ...(reg.knowledge || [])].map(m => ({ key: m.key, name: m.name, tk: m.type || 'failure_mode', src: m.provenance === 'foundation' ? 'foundation' : String(m.provenance || '').startsWith('pack:') ? 'pack' : 'project', out: null }));
  (reg.constitution || []).forEach(r => entries.push({ key: r.key, name: asHumanize(r.key), tk: 'constitution', src: 'project', out: null }));
  (reg.exclusions || []).forEach(x => entries.push({ key: x.key, name: x.name || x.key, tk: '', src: x.pack === 'foundation' ? 'foundation' : 'pack', out: x.reason || 'no reason' }));
  const n = (src, out) => entries.filter(e => e.src === src && (out ? e.out != null : e.out == null)).length;
  const q = st.q.trim().toLowerCase();
  const rows = entries.filter(e => (!st.src || e.src === st.src) && (!st.state || (st.state === 'out') === (e.out != null)) && (!q || (e.name + ' ' + e.key).toLowerCase().includes(q)));
  const btn = (cls, v, label, on) => '<button type="button" class="secondary ' + cls + '" data-v="' + v + '" data-testid="' + cls + '-' + (v || 'all') + '" style="' + (on ? 'background:#202124;color:#fff' : '') + '">' + label + '</button>';
  return '<div class="card" data-testid="whole-knowledge"><strong>The whole knowledge base</strong> <span class="muted" style="font-size:12px">' + entries.length + ' entries · ' + entries.filter(e => e.out != null).length + ' left out</span>'
    + '<table style="width:100%;font-size:13px;margin:.4rem 0;border-collapse:collapse" data-testid="whole-knowledge-sources">'
    + ['foundation', 'pack', 'project'].map(s => '<tr style="border-top:1px solid #f4f4f5"><td>' + AS_SRC_LABEL[s] + '</td><td>' + n(s, false) + ' in</td><td class="muted">' + (s === 'project' ? 'always in: the project defines it' : n(s, true) + ' left out' + (s === 'pack' && notAdopted.length ? ' · ' + notAdopted.length + ' installed, not adopted (' + notAdopted.reduce((a, i) => a + Number(i.failure_modes || 0), 0) + ' failure modes not in this assessment)' : '')) + '</td></tr>').join('') + '</table>'
    + '<input class="as-field" id="asWkQ" type="search" placeholder="Search every entry…" value="' + escapeHtml(st.q) + '" >'
    + '<div style="display:flex;gap:.3rem;flex-wrap:wrap;margin:.4rem 0;align-items:center"><span class="muted" style="font-size:11px">Source</span>' + btn('asWkS', '', 'All', !st.src) + ['foundation', 'pack', 'project'].map(s => btn('asWkS', s, AS_SRC_LABEL[s], st.src === s)).join('')
    + '<span class="muted" style="font-size:11px;margin-left:.6rem">State</span>' + btn('asWkT', '', 'All', !st.state) + btn('asWkT', 'in', 'In', st.state === 'in') + btn('asWkT', 'out', 'Left out', st.state === 'out') + '</div>'
    + '<div class="muted" style="font-size:12px" data-testid="whole-knowledge-count">' + rows.length + ' of ' + entries.length + '</div>'
    + '<div style="max-height:22rem;overflow:auto"><table style="width:100%;font-size:12px;border-collapse:collapse">' + rows.map(e => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.25rem .2rem">' + (e.out == null && e.tk !== 'constitution' ? asEntryLink(reg, e.key) : escapeHtml(e.name)) + '</td><td class="muted">' + escapeHtml(e.tk ? asTypeLabel(e.tk) : '') + '</td><td class="muted">' + AS_SRC_LABEL[e.src]
      + '</td><td>' + (e.out == null ? asChip('in', '#047857', '#ecfdf5') : asChip('left out', '#92400e', '#fffbeb') + ' <span class="muted">' + escapeHtml(e.out) + '</span>') + '</td></tr>').join('') + '</table></div></div>';
}
function asWholeKnowledgeWire() {
  const st = window._asWk; if (!st) return;
  const q = document.getElementById('asWkQ'); if (q) q.onchange = e => { st.q = e.target.value; asAdoptedKnowledge(); };
  document.querySelectorAll('.asWkS').forEach(b => { b.onclick = () => { st.src = b.getAttribute('data-v'); asAdoptedKnowledge(); }; });
  document.querySelectorAll('.asWkT').forEach(b => { b.onclick = () => { st.state = b.getAttribute('data-v'); asAdoptedKnowledge(); }; });
}
/* Knowledge relationships and readiness. Upper: how far the knowledge itself is carried (defined,
   placed, related, verifiable). Lower: how far this project carries it (applicable, in the plan,
   bound to a check, evidenced, conforming). An empty cell is a relationship not made, never a defect. */
async function asKnowledgeReadiness() {
  const box = document.getElementById('asKnowledgeReadiness');
  const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const [reg, asm] = await Promise.all([asRegistry().catch(() => null), fetch('/api/assessment' + q).then(r => r.json()).catch(() => null)]);
  if (!reg || !reg.available) return asNoData(box, (reg && reg.hint) || 'No conjecture.yaml found.');
  const entries = [...(reg.failure_modes || []).map(m => ({ ...m, type: 'failure_mode' })), ...(reg.knowledge || [])];
  const excluded = new Set((reg.exclusions || []).map(x => x.key));
  const checks = (asm && asm.available && asm.checks) || [], bound = {}, passing = {}, failing = {};
  const idOf = k => typeof k === 'string' ? k : (k && (k.id || k.key));
  checks.forEach(c => [...(c.exercises || []), ...(c.detects || [])].map(idOf).forEach(k => { bound[k] = true; if (c.state === 'passing') passing[k] = true; if (c.state === 'failing') failing[k] = true; }));
  const accepted = m => Object.values(m.placement || {}).some(p => p && p.status === 'accepted');
  const related = m => (m.relations || []).length + (m.related_from || []).length > 0;
  const verifiable = m => (m.verified_by || []).length > 0 || !!bound[m.key];
  const appl = m => ['applicable', 'conditionally_applicable'].includes(m.applicability_state);
  const cell = (n, d, tid) => '<td style="text-align:right;padding:.3rem .4rem"' + (tid ? ' data-testid="' + tid + '"' : '') + '>' + (d ? n + '<span class="muted"> / ' + d + '</span>' : '<span class="muted">—</span>') + '</td>';
  const groups = AS_KNOWLEDGE_GROUPS.map(g => [g[0], entries.filter(m => g[1].includes(m.type))]).filter(g => g[1].length);
  const head = cols => '<thead><tr class="muted" style="font-size:12px;text-align:right"><th style="text-align:left;padding:.3rem .4rem">Knowledge</th>' + cols.map(c => '<th style="padding:.3rem .4rem;font-weight:500">' + c + '</th>').join('') + '</tr></thead>';
  let h = '<div class="card" data-testid="knowledge-readiness"><strong>Knowledge readiness</strong> <span class="muted" style="font-size:12px">how far each kind of knowledge is carried, whatever the project</span>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse;margin-top:.4rem">' + head(['Entries', 'Defined', 'Placement accepted', 'Related to another', 'Verifiable'])
    + '<tbody>' + groups.map(([g, ms]) => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem .4rem">' + escapeHtml(g) + '</td><td style="text-align:right;padding:.3rem .4rem">' + ms.length + '</td>'
      + cell(ms.filter(m => (m.definition || '').trim()).length, ms.length) + cell(ms.filter(accepted).length, ms.length) + cell(ms.filter(related).length, ms.length) + cell(ms.filter(verifiable).length, ms.length) + '</tr>').join('') + '</tbody></table></div>';
  h += '<div class="card" data-testid="project-assurance-readiness"><strong>Project assurance</strong> <span class="muted" style="font-size:12px">how far this project carries it, from applicability to conformance</span>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse;margin-top:.4rem">' + head(['Applicable', 'In the plan', 'Bound to a check', 'Evidenced', 'Conforming'])
    + '<tbody>' + groups.map(([g, ms]) => { const a = ms.filter(appl), inP = a.filter(m => !excluded.has(m.key)), b = inP.filter(m => bound[m.key]), ev = b.filter(m => passing[m.key]), conf = ev.filter(m => !failing[m.key]);
      return '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem .4rem">' + escapeHtml(g) + '</td>' + cell(a.length, ms.length) + cell(inP.length, a.length) + cell(b.length, inP.length) + cell(ev.length, b.length) + cell(conf.length, ev.length) + '</tr>'; }).join('')
    + '</tbody></table><p class="muted" style="font-size:12px;margin:.5rem 0 0">Each column reads against the one before it. A dash is a relationship not made: not every law needs a check, and not every entry applies to every system.</p></div>';
  box.innerHTML = h;
}
function asRiskDetail(r, fw, rec, checks) {
  const el = document.getElementById('asRkDetail'); if (!el) return;
  if (!r) { el.innerHTML = '<p class="muted" style="font-size:13px">Pick a risk to read it.</p>'; return; }
  const chip = (k, v) => v ? '<span style="font-size:12px;background:#f4f4f5;border-radius:999px;padding:.1rem .5rem"><span class="muted">' + k + ':</span> ' + escapeHtml(v) + '</span>' : '';
  const lv = AS_RISK_LEVEL[r.level] || AS_RISK_LEVEL.Low;
  const list = (title, xs, tid) => (xs || []).length ? '<div data-testid="' + tid + '" style="margin-top:.7rem"><div style="font-size:12px;font-weight:600">' + title + '</div><ul style="margin:.2rem 0 0 1rem;padding:0;font-size:12px">'
    + xs.map(x => '<li style="margin:.15rem 0">' + escapeHtml(String(x)) + '</li>').join('') + '</ul></div>' : '';
  const maps = (r.references || []).map(x => { const f = fw[x.framework] || {};
    return '<li style="margin:.15rem 0">' + (f.url ? '<a href="' + escapeHtml(f.url) + '" target="_blank" rel="noopener">' + escapeHtml(f.name || x.framework) + '</a>' : escapeHtml(f.name || x.framework))
      + (f.publisher ? ' <span class="muted">· ' + escapeHtml(f.publisher) + '</span>' : '') + (x.locator ? ' <span class="muted">· ' + escapeHtml(x.locator) + '</span>' : '') + '</li>'; }).join('');
  const bound = ((rec && rec.checks) || []).map(id => checks[id]).filter(Boolean);
  el.innerHTML = '<div class="mono muted" style="font-size:11px" data-testid="risk-detail-id">' + escapeHtml(r.id) + ' · ' + escapeHtml(r.registry || '') + '</div>'
    + '<div style="font-size:16px;font-weight:700;margin:.1rem 0 .25rem">' + escapeHtml(r.name) + '</div>'
    + '<div style="font-size:13px">' + escapeHtml(r.threat || '') + '</div>'
    + '<div class="row" style="gap:.3rem;flex-wrap:wrap;margin-top:.5rem">' + (r.level ? '<span style="font-size:12px;border-radius:999px;padding:.1rem .5rem;color:' + lv[0] + ';background:' + lv[1] + '">' + escapeHtml(r.level) + '</span>' : '')
    + chip('Category', r.category) + chip('Primary domain', (AS_DIMS[r.domain] || {}).label) + chip('Impact', r.impact) + (r.likelihood && r.likelihood !== 'Not stated' ? chip('Likelihood', r.likelihood) : '') + '</div>'
    + list('Examples', r.examples, 'risk-detail-examples') + list('Mitigations', r.mitigations, 'risk-detail-mitigations')
    + (maps ? '<div data-testid="risk-detail-frameworks" style="margin-top:.7rem"><div style="font-size:12px;font-weight:600">Maps to</div><ul style="margin:.2rem 0 0 1rem;padding:0;font-size:12px">' + maps + '</ul></div>' : '')
    + list('Sources', r.sources, 'risk-detail-sources')
    + '<div data-testid="risk-detail-checks" style="margin-top:.7rem;border-top:1px solid #f4f4f5;padding-top:.5rem"><div style="font-size:12px;font-weight:600">Checks that bear on it in this project</div>'
    + (bound.length ? '<table style="width:100%;font-size:12px;margin-top:.2rem;border-collapse:collapse">' + bound.map(c => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.15rem 0">' + escapeHtml(c.name)
      + (bound.filter(y => y.name === c.name).length > 1 ? ' <span class="muted">· ' + escapeHtml(asHumanizeKey(c.id)) + '</span>' : '')
      + '</td><td class="muted">' + escapeHtml(String(c.state || '').replace(/_/g, ' ')) + '</td></tr>').join('') + '</table>'
      : '<div class="muted" style="font-size:12px">' + (rec ? 'No declared check bears on this risk.' : 'This project does not assess this risk.') + '</div>')
    + (rec && rec.open_findings ? '<div style="font-size:12px;margin-top:.25rem">' + rec.open_findings + ' open findings</div>' : '') + '</div>';
}
/* The assurance plan. Every figure is computed from the system under assurance, Knowledge, the declared checks and the
   evidence on record; the plan's own parts that are not recorded yet say so. Exclusion from the plan
   never reads as not applicable: an applicable obligation left out is counted as outside the plan. */
async function asPlan() {
  const box = document.getElementById('asPlan');
  const cps = await asCampaigns(), list = cps.campaigns || [], cid = asSelectedCampaign(list);
  if (!cid) return asNeedsCampaign(box, 'The plan belongs to a campaign: its scope, knowledge selection, policy, checks and acceptance.');
  asReading(box, 'Reading the campaign\u2019s plan and the evidence it judges\u2026');
  const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const [reg, cd, pk, asm] = await Promise.all([asRegistry().catch(() => null), asCampaignData(cid),
    fetch('/api/packs').then(r => r.json()).catch(() => ({})), fetch('/api/assessment' + q).then(r => r.json()).catch(() => null)]);
  if (!reg || !reg.available) return asNoData(box, (reg && reg.hint) || 'No conjecture.yaml found.');
  if (!cd.ok) return asNoData(box, cd.error || 'The campaign could not be read.');
  const c = cd.campaign, ob = cd.obligations || {}, po = cd.policy || {}, pol = c.policy || {};
  const pct = (n, d) => d ? Math.round(100 * n / d) + '%' : '—';
  const fig = (label, n, sub, tid) => '<div data-testid="' + tid + '" style="padding:.5rem .2rem"><div class="muted" style="font-size:12px">' + label + '</div><div style="font-size:24px;font-weight:700;line-height:1.3">' + n + '</div><div class="muted" style="font-size:12px">' + sub + '</div></div>';
  const leftOut = (ob.left_out_by_campaign || []).length + (ob.left_out_by_project || []).length;
  let h = '<div class="card" data-testid="plan-campaign"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap"><div><div class="muted" style="font-size:11px;letter-spacing:.05em;text-transform:uppercase">Campaign</div><strong style="font-size:16px">' + escapeHtml(c.name) + '</strong> <span class="muted" style="font-size:12px">' + escapeHtml(asCampaignSub(c)) + '</span></div>' + asCampaignStatus(c) + '</div>'
    + (c.purpose ? '<div style="font-size:13px;margin-top:.3rem">' + escapeHtml(c.purpose) + '</div>' : '') + '</div>';
  h += '<div class="card" data-testid="plan-coverage">' + asCardHead('Assurance plan coverage', 'computed', 'Applicable obligations come from the system under assurance and the knowledge selected. Included is what this campaign keeps within its scope; established means a check the campaign uses binds the obligation and passes on its evidence, judged under the campaign’s policy.')
    + '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.4rem">'
    + fig('Applicable obligations', ob.applicable, ob.undetermined + ' undetermined', 'plan-applicable')
    + fig('Included in plan', ob.included, leftOut + ' left out, each with its reason', 'plan-included')
    + fig('Verification coverage', pct(ob.covered, ob.included), ob.covered + ' bound by a check', 'plan-coverage-pct')
    + fig('Sufficient evidence', ob.established, 'established by a bound check', 'plan-sufficient')
    + fig('Plan completion', pct(ob.established, ob.included), 'established of included', 'plan-completion')
    + '</div></div>';
  const checks = (asm && asm.available && asm.checks) || [];
  const adopted = (pk.adopted || []).length, prof = reg.profile || {}, caps = Object.keys(prof.capabilities || {}).length;
  const said = ['inferred passes ' + (po.accept_inferred ? 'accepted' : 'not accepted')];
  if ('independent_evidence' in po) said.push('evidence ' + (po.independent_evidence ? 'must be' : 'need not be') + ' independent');
  if ('live_model_evaluation' in po) said.push('live-model evaluation ' + (po.live_model_evaluation ? 'required' : 'not required'));
  if (po.max_evidence_age_days) said.push('evidence at most ' + po.max_evidence_age_days + ' days old unless a check says otherwise');
  const missing = ['independent_evidence', 'live_model_evaluation', 'max_evidence_age_days'].filter(k => !(k in po));
  // What moves a draft plan forward, here where the plan is read: a plan is confirmed against the
  // accepted baseline, so without one (or with the declaration changed since) the way on is the baseline.
  const idn = (cd.state || {}).identities || {};
  const confirmHtml = c.plan_confirmed ? '<div class="muted" style="font-size:12px;margin-top:.3rem">The next step is shown at the top of the page.</div>'
    : idn.baseline_version == null ? '<div data-testid="plan-confirm-needs-baseline" style="font-size:12px;margin-top:.3rem">A plan is confirmed against an accepted baseline, and none is accepted yet. <a href="#/baseline" style="color:inherit">Accept the baseline ›</a></div>'
    : idn.baseline_pending ? '<div data-testid="plan-confirm-needs-baseline" style="font-size:12px;margin-top:.3rem">The declaration changed since Baseline v' + idn.baseline_version + '. Accept the change as a new baseline version, or revert it, before confirming. <a href="#/baseline" style="color:inherit">Review the change ›</a></div>'
    : '<div style="display:flex;gap:.4rem;align-items:center;margin-top:.35rem"><input id="asCpByPlan" data-testid="plan-confirm-by" placeholder="Your name" style="padding:.25rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px">'
      + '<button type="button" data-testid="plan-confirm" style="padding:.35rem .9rem;border-radius:.6rem;border:1px solid #202124;background:#202124;color:#fff;font-size:12px" onclick="asCampaignConfirm(\'' + c.id + '\', \'Plan\')">Confirm plan against Baseline v' + idn.baseline_version + '</button>'
      + '<span id="asCpMsgPlan" style="font-size:12px"></span></div>';
  const parts = [
    ['System under assurance', '#/system-under-assurance', caps || (prof.types || []).length ? 'Declared: ' + (prof.types || []).length + ' system types, ' + caps + ' capabilities' : 'No system profile is declared', !!caps],
    ['Scope', '#/campaigns', asCampaignScopeLabel(c) + ' · ' + ob.in_scope + ' obligations in scope', true],
    ['Packs adopted', '#/packs', ob.packs ? (ob.packs.length ? 'Foundation, the project\u2019s own knowledge and ' + ob.packs.map(asHumanize).join(', ') : 'Foundation and the project\u2019s own knowledge; no pack') + (leftOut ? '; ' + leftOut + ' entries left out, each with its reason' : '')
      : 'Foundation' + (adopted ? ' and the ' + adopted + ' packs the project adopts' : ', no pack adopted') + ' (this campaign names no packs of its own)' + (leftOut ? '; ' + leftOut + ' entries left out, each with its reason' : ''), true],
    ['Applicability', '#/applicability', ob.applicable + ' applicable · ' + ob.undetermined + ' undetermined · ' + ob.not_applicable + ' not applicable', true],
    ['Assurance policy', '#/campaigns', (AS_RIGOR[pol.rigor] ? AS_RIGOR[pol.rigor] + ': ' : '') + said.join('; ') + (missing.length ? '. Not stated by this campaign or the project: ' + missing.map(k => asHumanize(k).toLowerCase()).join(', ') : ''), !missing.length],
    ['Verification bindings', '#/risk-assessment', ob.checks + ' of ' + checks.length + ' declared checks used · ' + ob.covered + ' obligations bound', !!ob.checks],
    ['Acceptance criteria', '#/campaigns', asCampaignCriteria(c) || 'None stated', !!asCampaignCriteria(c)],
    ['Confirmed plan version', '#/campaigns', c.plan_confirmed ? 'Version ' + c.plan_version + ', confirmed by ' + c.plan_confirmed.by + ' on ' + asWhen(c.plan_confirmed.at) : 'Version ' + c.plan_version + ' is not confirmed' + (c.plan_changed_since_confirmed ? ': the plan changed after the last confirmed version' : ''), !!c.plan_confirmed, confirmHtml],
  ];
  h += '<div class="card" data-testid="plan-parts">' + asCardHead('What the plan sets out', parts.filter(x => x[3]).length + ' of ' + parts.length + ' recorded', '')
    + parts.map(x => '<div data-testid="plan-part" style="display:flex;justify-content:space-between;align-items:flex-start;gap:.8rem;padding:.5rem 0;border-top:1px solid #f4f4f5"><div><strong style="font-size:13px">'
      + '<a href="' + x[1] + '" style="color:inherit;text-decoration:none">' + escapeHtml(x[0]) + ' <span class="muted">›</span></a></strong><div class="muted" style="font-size:12px">' + escapeHtml(x[2]) + '</div>' + (x[4] || '') + '</div>'
      + '<span style="flex:none">' + (x[3] ? asChip('Recorded', '#047857', '#ecfdf5') : asChip('Incomplete', '#52525b', '#f4f4f5')) + '</span></div>').join('') + '</div>';
  h += asPlanItems(ob, reg);
  box.innerHTML = h;
}
// What the campaign assures, item by item: why each is in (the foundation, the project's own
// knowledge, or the packs that bring it) and why it applies (Conjecture's condition against what the
// system states). Then what is left out, each with its reason.
function asPlanItems(ob, reg) {
  const items = ob.included_items || [];
  if (!items.length) return '';
  const prof = reg.profile || {}, ctx = { caps: prof.capabilities || {}, seen: new Set(prof.observed_present || []), label: Object.fromEntries(asCapList(reg).map(c => [c.key, c.label])) };
  const why = m => m.provenance === 'foundation' ? 'Foundation' : m.provenance === 'local' ? 'Your own registry' : (m.via || []).length ? (m.via.length > 1 ? 'Packs ' : 'Pack ') + m.via.map(asHumanize).join(', ') : asSourceLabel(m.provenance);
  const groups = {}; items.forEach(m => { (groups[why(m)] = groups[why(m)] || []).push(m); });
  const order = k => k === 'Foundation' ? 0 : k === 'Your own registry' ? 2 : 1;
  const th = 'style="text-align:left;font-weight:500;padding:.2rem .4rem .2rem 0"';
  let h = '<div class="card" data-testid="plan-items">' + asCardHead('What this campaign assures', items.length + ' obligations', 'Every included obligation, with why it is in the campaign and why it applies to this system.');
  h += Object.keys(groups).sort((a, b) => order(a) - order(b) || a.localeCompare(b)).map(k => '<details data-testid="plan-items-group" style="border-top:1px solid #f4f4f5;padding:.35rem 0"><summary style="font-size:13px"><strong>' + escapeHtml(k) + '</strong> <span class="muted">\u00b7 ' + groups[k].length + '</span></summary>'
    + '<table style="width:100%;font-size:12px;margin-top:.2rem;border-collapse:collapse"><tr class="muted"><th ' + th + '>Obligation</th><th ' + th + '>Conjecture\u2019s condition</th><th ' + th + '>Your system\u2019s statement</th></tr>'
    + groups[k].map(m => { const caps = [...((asEntryOf(reg, m.key) || m).requires || []), ...((asEntryOf(reg, m.key) || m).requires_any || [])];
      return '<tr data-testid="plan-item" style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="width:32%;padding:.25rem .4rem .25rem 0"><a href="#/mode/' + encodeURIComponent(m.key) + '" style="color:inherit;text-decoration:none">' + escapeHtml(m.name) + '</a> <span class="muted" style="font-size:11px">' + escapeHtml((AS_ENTRY_TYPE[m.type] || m.type).toLowerCase()) + '</span></td>'
        + '<td style="padding:.25rem .4rem .25rem 0">' + asApplCondition(asEntryOf(reg, m.key) || m, ctx) + '</td><td class="muted">' + (caps.length ? caps.map(c => escapeHtml(asApplStatement(c, ctx))).join('<br>') : '\u2014') + '</td></tr>'; }).join('')
    + '</table></details>').join('');
  const out = [...(ob.left_out_by_campaign || []).map(x => [x.id, x.reason, 'this campaign']), ...(ob.left_out_by_project || []).map(k => [k, '', 'the project'])];
  if (out.length) h += '<div data-testid="plan-left-out" style="border-top:1px solid #f4f4f5;padding-top:.4rem;font-size:12px"><strong>Left out</strong>' + out.map(x => '<div><span class="mono">' + escapeHtml(x[0]) + '</span> <span class="muted">by ' + x[2] + (x[1] ? ': ' + escapeHtml(x[1]) : '') + '</span></div>').join('') + '</div>';
  return h + '</div>';
}
// lens → domain → the checks that reach it, from the risks and failure modes each check binds.
function asChecksByDomain(asm, laws) {
  const out = {}; if (!asm) return out;
  const riskDom = {}; (asm.risks || []).forEach(r => { if (r.domain) riskDom[r.id] = r.domain; });
  const modeDom = {}; (laws || []).forEach(m => { if (m.dimension) { modeDom[m.registry_id] = m.dimension; modeDom[m.id] = m.dimension; } });
  (asm.checks || []).forEach(c => {
    const doms = new Set();
    (c.risks || c.contributes_to || []).forEach(r => { if (riskDom[r]) doms.add(riskDom[r]); });
    [...(c.exercises || []), ...(c.detects || [])].forEach(m => { const d = modeDom[typeof m === 'string' ? m : (m && (m.id || m.key))]; if (d) doms.add(d); });
    doms.forEach(d => { ((out[c.lens] = out[c.lens] || {})[d] = out[c.lens][d] || []).push(c); });
  });
  return out;
}
function asLandscapeCellStates(ck) {
  const n = st => ck.filter(x => x.state === st).length, parts = [];
  if (n('failing')) parts.push(n('failing') + ' failing');
  if (n('insufficient')) parts.push(n('insufficient') + ' unconfirmed');
  const other = ck.length - n('passing') - n('failing') - n('insufficient');
  if (other) parts.push(other + ' not run');
  return parts.length ? '<div data-testid="landscape-cell-states" style="font-weight:400;font-size:11px;color:#52525b;line-height:1.2">' + parts.join(' · ') + '</div>' : '';
}
function asLandscapeChecks(cks) {
  const ok = cks.filter(x => x.state === 'passing').length;
  return '<div style="font-size:22px;font-weight:700;color:#1d4ed8">' + asPct(ok, cks.length) + '</div><div class="muted" style="font-size:12px">' + ok + ' of ' + cks.length
    + ' checks reaching this domain are established by their evidence. A check reaches a domain through the risks and failure modes it binds.'
    + (cks.some(x => x.state === 'insufficient') ? ' An unconfirmed check reads as a pass, but its run records only failures, so a pass cannot be shown; a run that records every test it ran would confirm it.' : '') + '</div>'
    + '<table style="width:100%;font-size:12px;margin-top:.35rem;border-collapse:collapse">' + cks.map(x => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.2rem 0">' + escapeHtml(x.name)
    // Checks that share a catalog name are told apart by the project's own name for each.
    + (cks.filter(y => y.name === x.name).length > 1 ? ' <span class="muted">· ' + escapeHtml(asHumanizeKey(x.id)) + '</span>' : '') + '</td><td class="muted">'
    + escapeHtml(((window._asAssessment || {}).check_states || {})[x.state] ? x.state.replace(/_/g, ' ') : x.state) + '</td></tr>').join('') + '</table>';
}
function asPostureWire(snap) {
  const rb = document.getElementById('asPostureRebuild');
  if (rb) rb.onclick = async () => {
    const old = rb.parentNode.querySelector('[data-as-rebuild-error]'); if (old) old.remove();
    rb.disabled = true; rb.textContent = 'Rebuilding…';
    const d = await loadQualitySnapshot({ rebuild: true }).catch(e => ({ ok: false, error: String(e) }));
    if (d && d.snapshot) return asPosture();
    // A refused rebuild says why (a read-only checkout refuses one); the shown snapshot stays as it was.
    rb.disabled = false; rb.textContent = 'Rebuild snapshot';
    rb.insertAdjacentHTML('afterend', '<span data-as-rebuild-error class="muted" style="font-size:12px;margin-left:.4rem">The rebuild failed: ' + escapeHtml((d && d.error) || 'no response') + '</span>');
  };
}

async function asDomain(dim) {
  const box = document.getElementById('asDomain-' + dim), d = AS_DIMS[dim];
  const snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const ms = (snap.laws || []).filter(m => m.dimension === dim), c = asCover(ms);
  let h = '<div class="card"><div class="row" style="gap:.35rem;flex-wrap:wrap">'
    + Object.keys(AS_DIMS).map(k => '<a href="#/domain-' + k + '" class="' + (k === dim ? '' : 'muted') + '" style="padding:.2rem .6rem;border-radius:999px;text-decoration:none;'
      + (k === dim ? 'background:#18181b;color:#fff' : 'background:#f4f4f5') + '">' + AS_DIMS[k].label + '</a>').join('') + '</div>'
    + '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.4rem;margin-top:.75rem">'
    + d.concerns.map(x => '<div style="border:1px solid #e4e4e7;border-radius:.5rem;padding:.45rem .6rem;font-size:.82rem">' + escapeHtml(x) + '</div>').join('') + '</div></div>';
  h += '<div class="row" style="gap:.75rem;flex-wrap:wrap;margin:.75rem 0">'
    + asTile('Failure modes', ms.length, 'placed in ' + d.label)
    + asTile('Sealed', ms.filter(m => m.lifecycle === 'sealed').length + '/' + ms.length, '')
    + asTile('Surface coverage', asPct(c.any, c.cells), c.any + ' of ' + c.cells + ' applicable cells') + '</div>';
  if (dim === 'governance') h += asGovernanceBlock();
  const progs = {};
  ms.forEach(m => (m.categories || []).forEach(p => { progs[p] = (progs[p] || 0) + 1; }));
  if (Object.keys(progs).length) {
    h += '<div class="card"><strong>Assurance programs in this domain</strong><div class="row" style="gap:.35rem;flex-wrap:wrap;margin-top:.4rem">'
      + Object.entries(progs).sort((a, b) => b[1] - a[1]).map(([p, n]) => AS_PROGRAMS[p]
        ? '<a href="#/program/' + AS_PROGRAMS[p] + '" style="text-decoration:none">' + asChip(p + ' · ' + n, '#3f3f46', '#f4f4f5') + '</a>'
        : asChip(p + ' · ' + n, '#3f3f46', '#f4f4f5')).join('') + '</div></div>';
  }
  const reg = await asRegistry().catch(() => null), drafts = asDraftCount(reg, ms.map(m => m.registry_id), 'primary_domain');
  h += '<div class="card"><strong>Failure modes</strong> <span class="muted" data-testid="domain-placements-' + dim + '" style="font-size:12px">' + (ms.length - drafts) + ' placed here by a person\'s decision, ' + drafts + ' as a draft</span><table style="width:100%;font-size:.8rem;margin-top:.4rem;border-collapse:collapse">'
    + '<tr class="muted"><th align="left">Failure mode</th><th align="left">Placement</th><th align="left">Seal</th><th align="left">Surfaces verified (fully or partly)</th><th align="left">Mitigations</th><th align="left">Incidents</th></tr>'
    + ms.sort((a, b) => (a.surface_any_pct || 0) - (b.surface_any_pct || 0)).map(m => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td><a href="#/mode/' + encodeURIComponent(m.registry_id)
      + '" style="text-decoration:none;color:inherit">' + asModeName(m) + '</a></td><td>' + asPlaced(reg, m.registry_id, 'primary_domain') + '</td><td>' + asLife(m.lifecycle) + '</td><td>'
      + ((m.surface_cells || 0) ? (m.surface_any_pct ?? 0) + '% of ' + m.surface_cells : '—') + '</td><td>' + (m.ratchet_count || 0) + '</td><td>' + (m.incidents || []).length + '</td></tr>').join('')
    + '</table>' + (ms.length ? '' : '<p class="muted">No failure mode is placed in this domain yet.</p>') + '</div>';
  box.innerHTML = h;
}
function asGovernanceBlock() {
  const forms = ['Required', 'Configured', 'Enforced', 'Observed'];
  return '<div class="card"><strong>Governance conformance</strong>'
    + '<p class="muted" style="font-size:.78rem;margin:.2rem 0 .5rem">Not assessed yet: no governance evidence is collected. Each cell needs evidence for that form before it can pass or fail.</p>'
    + '<table style="width:100%;font-size:.8rem;border-collapse:collapse"><tr class="muted"><th align="left">Concept</th><th align="left">Assurance question</th>'
    + forms.map(f => '<th>' + f + '</th>').join('') + '</tr>'
    + AS_GOV_QUESTIONS.map(q => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(q[0]) + '</td><td class="muted">' + escapeHtml(q[1]) + '</td>'
      + forms.map(() => '<td align="center" class="muted" title="">·</td>').join('') + '</tr>').join('')
    + '</table><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(12rem,1fr));gap:.5rem;margin-top:.75rem;font-size:.8rem">'
    + [['Design gap', 'Required ≠ configured'], ['Implementation gap', 'Configured ≠ enforced'], ['Enforcement failure', 'Enforced ≠ observed'], ['Governance drift', 'Observed changes over time']]
      .map(x => '<div><strong>' + x[0] + '</strong><div class="muted">' + x[1] + '</div></div>').join('') + '</div></div>';
}

/* ---- Knowledge entries and their typed relations, navigable from both ends. The reading of a relation
   between two kinds comes from the ontology's knowledge_relations; an entry always links to its own page. ---- */
let _asOnto = null;
async function asOntologyData() {
  if (!_asOnto) _asOnto = await fetch('/api/ontology').then(x => x.json()).catch(() => ({}));
  return _asOnto;
}
function asReadsAs(o, fromType, relType, toType) {
  const row = ((o && o.knowledge_relations) || []).find(r => !r.via && r.type === relType && (r.from || []).includes(fromType) && (r.to || []).includes(toType));
  return row ? row.reads_as : ((((o && o.relation_types) || {})[relType] || {}).says || asHumanize(relType));
}
function asEntryStatus(m) {
  const pl = ((m && m.placement) || {}).type;
  // A foundation entry is Conjecture's own; it is still a draft until its placement is recorded.
  if (m && m.provenance === 'foundation') return asChip('foundation', '#3f3f46', '#f4f4f5') + (pl && pl.status === 'accepted' ? '' : ' ' + asPlacementChip({ status: 'draft' }));
  return asPlacementChip(pl || { status: 'draft' });
}
function asEntryLink(reg, key) {
  const t = asEntryOf(reg, key);
  const fam = !t && ((reg && reg.categories) || []).find(c => c.kind === 'family' && c.key === key);
  if (fam) return '<a href="#/families">' + escapeHtml(fam.label || key) + '</a> <span class="muted" style="font-size:11px">failure family</span>';
  return '<a href="#/mode/' + encodeURIComponent(key) + '" data-entry-link="' + escapeHtml(key) + '">' + escapeHtml((t && t.name) || key) + '</a>'
    + (t ? ' <span class="muted" style="font-size:11px">' + escapeHtml((AS_ENTRY_TYPE[t.type] || t.type).toLowerCase()) + '</span>' : '');
}
function asTypeOf(reg, key) { const t = asEntryOf(reg, key); return t ? t.type : 'failure_family'; }
// Outbound (what this entry says of others) and inbound (what others say of it), each read in its own direction.
function asNeeds(x, label) {
  const all = (x.requires || []).map(label), any = (x.requires_any || []).map(label);
  return [all.length ? 'needs ' + all.join(', ') : '', any.length ? 'needs one of ' + any.join(' or ') : ''].filter(Boolean).join('; ');
}
// Whether an entry is Conjecture's reference knowledge (foundation or a pack) rather than the project's own.
function asIsReference(reg, key, heldBy) {
  const t = asEntryOf(reg, key);
  if (t) return t.provenance !== 'local';
  return !!heldBy;
}
function asEntryRelations(o, reg, m) {
  const mine = m.provenance !== 'local', tag = (k, li) => li.replace('<li', '<li data-kind="' + k + '"');
  const out = (m.relations || []).map(r => tag(asRelationKind(mine, asIsReference(reg, r.to, r.held_by), r.type),
    '<li data-relation-out="' + escapeHtml(r.type) + '"><span class="muted">' + escapeHtml(asReadsAs(o, m.type, r.type, asTypeOf(reg, r.to))) + '</span> ' + asEntryLink(reg, r.to) + '</li>'));
  if (m.specialises) out.push(tag(asRelationKind(mine, asIsReference(reg, m.specialises, m.specialises_held_by), 'specialises'),
    '<li><span class="muted">specialises</span> ' + asEntryLink(reg, m.specialises) + '</li>'));
  (m.supersedes || (m.metadata && m.metadata.supersedes) || []).forEach(k => out.push('<li data-testid="entry-supersedes"><span class="muted">supersedes</span> <span class="mono">' + escapeHtml(k) + '</span> <span class="muted">(retired; its construction rule moved to the engineering practices pack)</span></li>'));
  const inn = (m.related_from || []).map(r => { const src = asEntryOf(reg, r.from);
    return tag(asRelationKind(asIsReference(reg, r.from), mine, r.type), '<li data-relation-in="' + escapeHtml(r.type) + '">' + asEntryLink(reg, r.from) + ' <span class="muted">' + escapeHtml(asReadsAs(o, src ? src.type : '', r.type, m.type)) + ' this</span></li>'); });
  // The project's constitution rules that relate to this entry: a semantic mapping, a draft until accepted.
  (m.rules || []).forEach(r => inn.push(tag(asRelationKind(false, mine, r.type), '<li data-testid="entry-rule-relation"><span class="mono">' + escapeHtml(r.rule) + '</span> <span class="muted">(project rule) ' + escapeHtml(r.reads_as) + ' this' + (r.extent === 'partial' ? ', in part' : '') + '</span> ' + asRuleRelationChip(r) + '</li>')));
  return { out, inn };
}
function asRelationBlock(o, reg, m) {
  const { out, inn } = asEntryRelations(o, reg, m);
  if (!out.length && !inn.length) return '<p class="muted" style="font-size:12px;margin:.3rem 0">No relations stated yet.</p>';
  // Grouped by the kind of relationship, each read in its own direction within the group.
  return ['within', 'reference', 'correspondence', 'library'].map(k => {
    const o2 = out.filter(li => li.includes('data-kind="' + k + '"')), i2 = inn.filter(li => li.includes('data-kind="' + k + '"'));
    if (!o2.length && !i2.length) return '';
    return '<div data-testid="relation-kind" data-relation-kind="' + k + '" style="font-size:12px;margin-top:.4rem"><div style="font-weight:600">' + escapeHtml(AS_RELATION_KIND[k]) + '</div>'
      + (o2.length ? '<div class="muted" style="margin-top:.1rem">This entry</div><ul style="margin:.15rem 0;padding-left:1.1rem">' + o2.join('') + '</ul>' : '')
      + (i2.length ? '<div class="muted" style="margin-top:.1rem">Related to it</div><ul style="margin:.15rem 0;padding-left:1.1rem">' + i2.join('') + '</ul>' : '') + '</div>';
  }).join('');
}
// One knowledge entry that is not a failure mode, at #/mode/<key>.
async function asEntryDetail(box, reg, m) {
  const o = await asOntologyData();
  const back = '<a href="#" data-testid="mode-back" onclick="history.back();return false" style="font-size:12px">← Back</a>';
  const row = (k, v) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="muted" style="width:11rem;padding:.3rem 0">' + k + '</td><td style="padding:.3rem 0">' + v + '</td></tr>';
  box.innerHTML = '<div class="card" data-testid="entry-detail">' + back
    + '<div style="display:flex;gap:.5rem;align-items:center;margin:.4rem 0 .2rem"><span style="font-size:17px;font-weight:700">' + escapeHtml(m.name || m.key) + '</span>' + asChip(AS_ENTRY_TYPE[m.type] || m.type, '#3f3f46', '#f4f4f5') + asEntryStatus(m) + '</div>'
    + '<div class="muted mono" style="font-size:11px">' + escapeHtml(m.key) + '</div>'
    + (m.definition ? '<p style="font-size:13px;margin:.5rem 0">' + escapeHtml(m.definition) + '</p>' : '')
    + '<table style="width:100%;font-size:12px;border-collapse:collapse">'
    + row('Primary domain', escapeHtml(m.domain === AS_CROSS_DOMAIN ? 'Cross-domain' : ((AS_DIMS[m.domain] || {}).label) || 'Unclassified'))
    + row('Provenance', escapeHtml(m.provenance === 'foundation' ? 'Conjecture foundation' : m.provenance === 'local' ? 'this project (' + (m.source || '') + ')' : m.provenance))
    + row('In packs', (m.packs || []).length ? m.packs.map(p => '<span class="mono">' + escapeHtml(p.replace(/^pack:/, '')) + '</span>').join(', ') : '<span class="muted">no adopted pack names it</span>')
    + ((m.verified_by || []).length ? row('Evaluated by', m.verified_by.map(c => '<span class="mono">' + escapeHtml(c) + '</span>').join('<br>')) : '')
    + (m.locus ? row('Locus', '<span data-testid="entry-locus">' + asLocusChip(m) + ' <span class="muted">' + escapeHtml(AS_LOCUS[m.locus][1]) + '</span></span>') : '')
    // How the project's rules correspond to this obligation (alignment), when it is the foundation's or a pack's.
    + (AS_OBLIGATION_TYPES.includes(m.type) && m.provenance !== 'local' ? row('Alignment', '<span data-testid="entry-alignment" data-alignment-of="' + escapeHtml(m.key) + '" class="muted">reading…</span>') : '')
    + '</table><div data-testid="entry-relations" style="margin-top:.4rem"><strong style="font-size:13px">Relations</strong>' + asRelationBlock(o, reg, m) + '</div></div>';
  asFillEntryAlignment(box);
}

/* ---- Knowledge → Principles, laws, invariants & constraints: normative knowledge only. Failure modes live under Risks. ---- */
const AS_NORMATIVE = [['principle', 'Principles', 'Foundational engineering doctrine that guides construction, operation or assurance'],
  ['law', 'Laws', 'A normative rule governing permissible construction or behaviour within a declared scope'],
  ['invariant', 'Invariants', 'A property or condition that must remain true within a declared scope, including state, relationships, transitions, trajectories and truth claims'],
  ['contextual_constraint', 'Contextual constraints', 'A restriction on permissible construction or behaviour under specified contextual conditions']];
const AS_SUBJECT = { system: 'System', engineering: 'Engineering work', assurance: 'Assurance' };
let asLawsDomain = '';
let asLawsSubject = '';
async function asLaws() {
  const box = document.getElementById('asLaws');
  const [reg, o] = await Promise.all([asRegistry(), asOntologyData()]);
  const all = (reg.knowledge || []).filter(k => AS_NORMATIVE.some(t => t[0] === k.type));
  const inDom = k => !asLawsDomain || (asLawsDomain === 'cross' ? k.domain === AS_CROSS_DOMAIN : asLawsDomain === 'unclassified' ? asUnclassified(k) : k.domain === asLawsDomain || (k.related_domains || []).includes(asLawsDomain));
  const inSubject = k => !asLawsSubject || k.type !== 'principle' || (k.subject_scope || []).includes(asLawsSubject);
  const shown = all.filter(k => inDom(k) && inSubject(k));
  const n = t => all.filter(k => k.type === t).length;
  const doms = [['', 'All'], ...Object.entries(AS_DIMS).map(([k, d]) => [k, d.label]), ['cross', 'Cross-domain'], ...(all.some(asUnclassified) ? [['unclassified', 'Unclassified']] : [])];
  const typeOf = key => (asEntryOf(reg, key) || {}).type;
  const principleOf = k => (k.relations || []).filter(r => r.type === 'rests_on' && typeOf(r.to) === 'principle').map(r => asEntryLink(reg, r.to));
  const links = (label, keys) => keys.length ? '<div class="muted" style="font-size:12px">' + label + ' ' + keys.map(x => asEntryLink(reg, x)).join(', ') + '</div>' : '';
  const upholds = k => (k.relations || []).filter(r => r.type === 'rests_on' && typeOf(r.to) === 'invariant').map(r => r.to);
  const upheldBy = k => (k.related_from || []).filter(r => r.type === 'rests_on' && typeOf(r.from) === 'contextual_constraint').map(r => r.from);
  const operationalizedBy = k => (k.related_from || []).filter(r => r.type === 'rests_on').map(r => r.from);
  const underminedBy = k => (k.related_from || []).filter(r => r.type === 'undermines').map(r => r.from);
  let h = '<div class="card" data-testid="normative-counts"><div style="display:flex;gap:2rem;flex-wrap:wrap">'
    + AS_NORMATIVE.map(t => '<div><div style="font-size:24px;font-weight:700" data-testid="normative-count-' + t[0] + '">' + (n(t[0]) || '—') + '</div><div class="muted" style="font-size:12px">' + t[1] + '</div></div>').join('') + '</div>'
    + '<div class="row" style="gap:.35rem;flex-wrap:wrap;margin-top:.6rem">' + doms.map(d => '<button type="button" class="' + (asLawsDomain === d[0] ? '' : 'secondary') + '" data-laws-domain="' + d[0] + '">' + escapeHtml(d[1]) + '</button>').join('') + '</div>'
    + '<div class="row" style="gap:.35rem;flex-wrap:wrap;margin-top:.4rem;align-items:center" data-testid="principle-subject-filter"><span class="muted" style="font-size:12px">Principles that govern</span>'
    + [['', 'Any'], ['system', 'The system'], ['engineering', 'Its engineering work'], ['assurance', 'Its assurance']].map(d => '<button type="button" class="' + (asLawsSubject === d[0] ? '' : 'secondary') + '" data-laws-subject="' + d[0] + '">' + escapeHtml(d[1]) + '</button>').join('') + '</div></div>';
  AS_NORMATIVE.forEach(([t, label, what]) => {
    const rows = shown.filter(k => k.type === t);
    h += '<div class="card" data-testid="normative-' + t + '"><strong>' + label + '</strong> <span class="muted" style="font-size:12px">' + escapeHtml(what) + '</span>'
      + (rows.length ? rows.map(k => '<div style="border-top:1px solid #f4f4f5;padding:.5rem 0;font-size:13px"><div style="display:flex;gap:.4rem;align-items:center;flex-wrap:wrap">'
          + (k.domain ? '<span class="muted" style="font-size:12px">' + escapeHtml((AS_DIMS[k.domain] || {}).label || k.domain) + '</span>' : '')
          + asEntryLink(reg, k.key) + ' ' + asEntryStatus(k)
          + (k.type === 'principle' ? (k.subject_scope || []).map(v => ' <span data-testid="subject-scope" data-tooltip="' + escapeHtml(v === 'system' ? 'Governs the construction and operation of the system under assurance' : 'Governs how assurance of the system is conducted and established') + '">' + asChip(AS_SUBJECT[v] || v, '#1d4ed8', '#eff6ff') + '</span>').join('') : '') + '</div>'
          + (k.definition && k.definition !== k.name ? '<div style="margin:.15rem 0">' + escapeHtml(k.definition) + '</div>' : '')
          + (t !== 'principle' ? '<div class="muted" style="font-size:12px">' + (principleOf(k).length ? 'Operationalizes ' + principleOf(k).join(', ') : 'Operationalizes no principle yet') + '</div>'
            : links('Operationalized by', operationalizedBy(k)))
          + links('Upholds', upholds(k)) + links('Upheld by', upheldBy(k))
          + (underminedBy(k).length ? '<div data-testid="undermined-by">' + links(t === 'principle' ? 'Undermined by' : t === 'law' ? 'May be violated by' : 'Threatened by', underminedBy(k)) + '</div>' : '')
          + '</div>').join('')
        : '<p class="muted" style="font-size:12px;margin:.3rem 0">' + (all.some(k => k.type === t) ? 'None in this domain.' : 'None stated yet.') + '</p>') + '</div>';
  });
  h += '<div class="card"><strong>Four kinds of normative knowledge</strong><table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse">'
    + AS_NORMATIVE.map(t => '<tr style="border-top:1px solid #f4f4f5"><td style="width:12rem">' + t[1].replace(/s$/, '') + '</td><td>' + t[2] + '</td></tr>').join('') + '</table>'
    + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">A law prescribes; an invariant asserts a required property; a constraint restricts; a check evaluates. An entry is a draft until a person accepts it. A failure mode is not a law: it is related to the law it violates.</p></div>';
  box.innerHTML = h;
  box.querySelectorAll('[data-laws-domain]').forEach(b => b.onclick = () => { asLawsDomain = b.dataset.lawsDomain; asLaws(); });
  box.querySelectorAll('[data-laws-subject]').forEach(b => b.onclick = () => { asLawsSubject = b.dataset.lawsSubject; asLaws(); });
}

/* ---- Knowledge → Controls & mitigations: control entries and what they address. ---- */
async function asControls() {
  const box = document.getElementById('asControls');
  const [reg, o] = await Promise.all([asRegistry(), asOntologyData()]);
  // A mitigation is the reusable pattern; a control is one system's implementation of it.
  const ms = (reg.knowledge || []).filter(k => k.type === 'mitigation'), cs = (reg.knowledge || []).filter(k => k.type === 'control');
  if (!cs.length && !ms.length) return asNoData(box, 'No mitigation or control is stated yet.');
  const row = k => '<div style="border-top:1px solid #f4f4f5;padding:.5rem 0;font-size:13px"><div style="display:flex;gap:.4rem;align-items:center;flex-wrap:wrap">' + asEntryLink(reg, k.key) + ' ' + asEntryStatus(k)
      + ' <span class="muted" style="font-size:12px">' + escapeHtml(asSourceOf(k.provenance, reg).label) + '</span></div>'
      + (k.definition ? '<div style="margin:.15rem 0">' + escapeHtml(k.definition) + '</div>' : '') + asRelationBlock(o, reg, k) + '</div>';
  box.innerHTML = '<div class="card" data-testid="mitigations"><strong>Mitigations</strong> <span class="muted" style="font-size:12px">Reusable patterns that reduce a failure mode’s likelihood or impact</span>'
    + (ms.length ? ms.map(row).join('') : '<p class="muted" style="font-size:12px">None stated yet.</p>') + '</div>'
    + '<div class="card" data-testid="controls"><strong>Controls</strong> <span class="muted" style="font-size:12px">Mechanisms in a particular system; each may implement a mitigation · ' + cs.length + ' control' + (cs.length === 1 ? '' : 's') + '</span>'
    + cs.map(k => '<div style="border-top:1px solid #f4f4f5;padding:.5rem 0;font-size:13px"><div style="display:flex;gap:.4rem;align-items:center;flex-wrap:wrap">' + asEntryLink(reg, k.key) + ' ' + asEntryStatus(k)
      + ' <span class="muted" style="font-size:12px">' + escapeHtml(k.provenance === 'local' ? 'this project' : k.provenance) + '</span></div>'
      + (k.definition ? '<div style="margin:.15rem 0">' + escapeHtml(k.definition) + '</div>' : '') + asRelationBlock(o, reg, k) + '</div>').join('') + '</div>';
}

/* ---- Knowledge → Verification & checks: reusable knowledge only. Project checks, runs and verdicts live elsewhere. ---- */
async function asVerification() {
  const box = document.getElementById('asVerification');
  const [reg, o, asm] = await Promise.all([asRegistry(), asOntologyData(), fetch('/api/assessment').then(r => r.json()).catch(() => ({}))]);
  const vr = (reg.knowledge || []).filter(k => k.type === 'verification_requirement' || k.type === 'negative_verification_scenario');
  const cat = asm.catalog || [], declared = new Set((asm.checks || []).map(c => c.uses || c.id));
  let h = '<div class="card" data-testid="verification-requirements"><strong>Verification requirements</strong> <span class="muted" style="font-size:12px">what must be established, never how</span>'
    + (vr.length ? vr.map(k => '<div style="border-top:1px solid #f4f4f5;padding:.5rem 0;font-size:13px"><div style="display:flex;gap:.4rem;align-items:center;flex-wrap:wrap">' + asEntryLink(reg, k.key) + ' ' + asEntryStatus(k) + '</div>'
      + (k.definition ? '<div style="margin:.15rem 0">' + escapeHtml(k.definition) + '</div>' : '') + asRelationBlock(o, reg, k)
      + ((k.verified_by || []).length ? '<div class="muted" style="font-size:12px">Evaluated by ' + k.verified_by.map(c => '<span class="mono">' + escapeHtml(c) + '</span>').join(', ') + '</div>' : '') + '</div>').join('')
      : '<p class="muted" style="font-size:12px;margin:.3rem 0">None stated yet.</p>') + '</div>';
  h += '<div class="card" data-testid="check-definitions"><strong>Check definitions</strong> <span class="muted" style="font-size:12px">' + cat.length + ' reusable checks in the catalog · ' + cat.filter(c => declared.has(c.id)).length + ' declared by this project</span>'
    + '<table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse"><tr class="muted"><th align="left">Check</th><th align="left">Kind</th><th align="left">What it verifies</th><th align="left">Declared here</th></tr>'
    + cat.map(c => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + escapeHtml(c.name || c.id) + '</td><td>' + escapeHtml(c.kind || '') + '</td><td>' + escapeHtml(c.verifies || '') + '</td><td>' + (declared.has(c.id) ? 'yes' : '<span class="muted">no</span>') + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:12px;margin:.4rem 0 0">How each declared check stands in this system, its evidence and verdict: <a href="#/risk-assessment">Assurance Mechanisms → Risk-informed</a> and <a href="#/run-records">Run records</a>.</p></div>';
  box.innerHTML = h;
}
async function asIncidents() {
  const box = document.getElementById('asIncidents'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const ms = (snap.laws || []).filter(m => (m.incidents || []).length);
  box.innerHTML = '<div class="card"><table style="width:100%;font-size:.8rem;border-collapse:collapse"><tr class="muted"><th align="left">Associated failure mode (as recorded)</th><th align="left">Domain</th><th align="left">Incidents</th></tr>'
    + ms.map(m => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + asModeName(m) + '</td><td>' + escapeHtml((AS_DIMS[m.dimension] || {}).label || '—')
      + '</td><td class="mono" style="font-size:.74rem">' + m.incidents.map(escapeHtml).join('<br>') + '</td></tr>').join('') + '</table>'
    + '<p class="muted" style="font-size:.75rem">' + ms.length + ' of ' + (snap.laws || []).length + ' failure modes have an incident associated in the registry. An association is recorded, not confirmed by a trace.</p></div>';
}
async function asMitigations() {
  const box = document.getElementById('asMitigations'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const ok = s => s === 'pass' ? asChip('holds', '#047857', '#ecfdf5') : asChip(s || 'unknown', '#b91c1c', '#fef2f2');
  const laws = snap.laws || [], held = laws.filter(m => (m.related_checks || []).some(c => c.layer === 'ratchet')).length;
  // These are ratchet checks: they verify that a seal holds. A mitigation is the control a check verifies, so the page counts checks and says so.
  box.innerHTML = '<p class="muted" data-testid="mitigations-counts" style="font-size:.82rem">' + laws.length + ' failure modes · ' + held + ' with a ratchet check registered. A check verifies that a mitigation holds; it is not the mitigation. Controls are listed as knowledge under <a href="#/library">Search</a>.</p>' + laws.map(m => {
    const checks = (m.related_checks || []).filter(c => c.layer === 'ratchet');
    return '<details class="card" style="padding:.6rem .9rem"><summary>' + asModeName(m) + ' · ' + checks.length + ' ratchet check' + (checks.length === 1 ? '' : 's')
      + ((m.ratchets_missing || []).length ? ' · <span style="color:#b91c1c">' + m.ratchets_missing.length + ' missing</span>' : '') + '</summary>'
      + (checks.length ? '<ul style="font-size:.8rem;margin:.4rem 0">' + checks.map(c => '<li>' + ok(c.status) + ' ' + escapeHtml(c.title || c.check_id) + '</li>').join('') + '</ul>'
        : '<p class="muted" style="font-size:.8rem">No ratchet check registered.</p>') + '</details>';
  }).join('');
}
async function asRunRecords() {
  const box = document.getElementById('asRunRecords');
  const runs = await fetch('/api/catalog/regression-runs').then(r => r.json()).catch(() => ({ items: [] }));
  // Run records and the inventory read in the house style: a card head, a figure strip, a pill
  // search and filter pills, 12–13px type and chips for states.
  const items = (runs.items || []).slice().sort((a, b) => String(b.ran_at || '').localeCompare(String(a.ran_at || '')));
  const td = 'padding:.4rem .5rem .4rem 0;vertical-align:top';
  const failed = r => (r.failures || 0) + (r.errors || 0);
  const runRow = r => '<tr style="border-top:1px solid #f4f4f5"><td style="' + td + '">' + asChip(r.mode || '?', r.mode === 'full' ? '#202124' : '#52525b', '#f4f4f5') + '</td>'
    + '<td style="' + td + '">' + escapeHtml(r.source || '') + '</td>'
    + '<td style="' + td + ';white-space:nowrap">' + escapeHtml(asWhen(r.ran_at)) + '</td>'
    + '<td style="' + td + ';text-align:right">' + (r.tests_run != null ? asNum(r.tests_run) : '—') + '</td>'
    + '<td style="' + td + ';text-align:right">' + (failed(r) ? '<strong style="color:#b91c1c">' + asNum(failed(r)) + '</strong>' : (r.complete === false ? '<span class="muted">incomplete</span>' : '<span class="muted">0</span>')) + '</td>'
    + '<td style="' + td + ';text-align:right" class="muted">' + (r.mode === 'full' && r.baseline != null ? r.baseline : '—') + '</td>'
    + '<td style="' + td + '" class="mono muted">' + escapeHtml(r.commit || '') + '</td></tr>';
  let h = '<div class="card" data-testid="run-records">' + asCardHead('Latest runs', items.length ? asNum(items.length) + ' on record' + (items.length > 30 ? ' · latest 30 shown' : '') : '', '');
  if (!items.length) h += '<p class="muted" style="font-size:13px;margin:0">No run recorded yet. Every push records its scoped run here; nightly full runs are pulled from CI.</p>';
  else h += '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted" style="text-align:left"><th style="font-weight:500;padding:.2rem 0">Mode</th><th style="font-weight:500">Where</th><th style="font-weight:500">When</th><th style="font-weight:500;text-align:right;padding-right:.5rem">Tests</th><th style="font-weight:500;text-align:right;padding-right:.5rem">Failed</th><th style="font-weight:500;text-align:right;padding-right:.5rem">Baseline</th><th style="font-weight:500">Commit</th></tr>'
    + items.slice(0, 30).map(runRow).join('') + '</table>';
  box.innerHTML = h + '</div>';
}
async function asRegressions() {
  const box = document.getElementById('asRegressions');
  const inv = await fetch('/api/catalog/regressions').then(r => r.json()).catch(e => ({ available: false, error: String(e) }));
  if (!inv.available) return asNoData(box, inv.hint || inv.error || 'No inventory.');
  const items = inv.items || [], st = window._asReg || (window._asReg = { q: '', f: '' });
  const named = items.filter(i => (i.failure_modes || []).length).length, always = (inv.always_scoped || []).length;
  const fig = (label, n, sub, tid) => '<div data-testid="' + tid + '" style="padding:.5rem .2rem"><div class="muted" style="font-size:12px">' + label + '</div><div style="font-size:24px;font-weight:700;line-height:1.3">' + asNum(n) + '</div><div class="muted" style="font-size:12px">' + sub + '</div></div>';
  const pill = (v, label) => '<button type="button" class="secondary asRegF" data-testid="reg-filter-' + (v || 'all') + '" data-v="' + v + '" style="' + (st.f === v ? 'background:#202124;color:#fff' : '') + '">' + escapeHtml(label) + '</button>';
  box.innerHTML = '<div class="card" data-testid="reg-inventory">' + asCardHead('Inventory', 'generated ' + escapeHtml(asWhen(inv.generated_at)), '')
    + '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.4rem;margin-bottom:.4rem">'
    + fig('Test files', inv.files, 'in the suite', 'reg-files') + fig('Tests', inv.tests, 'defined, not executions', 'reg-tests')
    + fig('Always on', always, 'run in every scoped run', 'reg-always') + fig('Name a failure mode', named, 'files that say which mode they prove', 'reg-named') + '</div>'
    + '<input class="as-field" id="asRegQ" type="search" placeholder="Filter by file, description or failure mode" value="' + escapeHtml(st.q) + '">'
    + '<div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.5rem;align-items:center"><span class="muted" style="font-size:11px">Show</span>'
    + pill('', 'All files') + pill('always', 'Always on in scoped runs · ' + asNum(always)) + pill('modes', 'Names a failure mode · ' + asNum(named)) + '</div>'
    + '<div id="asRegTable" style="border-top:1px solid #e4e4e7;margin-top:.8rem;padding-top:.6rem"></div></div>';
  const draw = () => {
    const q = st.q.toLowerCase();
    const rows = items.filter(i => (st.f !== 'always' || i.always_scoped) && (st.f !== 'modes' || (i.failure_modes || []).length)
      && (!q || (i.file + ' ' + (i.description || '') + ' ' + (i.failure_modes || []).join(' ')).toLowerCase().includes(q)))
      .sort((a, b) => String(b.changed || '').localeCompare(String(a.changed || '')) || a.file.localeCompare(b.file));
    const td = 'padding:.45rem .6rem .45rem 0;vertical-align:top';
    document.getElementById('asRegTable').innerHTML = '<div class="muted" style="font-size:12px;margin-bottom:.3rem">' + asNum(rows.length) + ' shown' + (rows.length > 300 ? ' · the 300 most recently changed' : '') + '</div>'
      + (rows.length ? '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted" style="text-align:left"><th style="font-weight:500;padding:.2rem 0">File</th><th style="font-weight:500;text-align:right;padding-right:.6rem">Tests</th><th data-testid="reg-col-changed" style="font-weight:500">Last changed</th><th style="font-weight:500">Added</th><th style="font-weight:500">What it proves</th></tr>'
      + rows.slice(0, 300).map(i => '<tr data-testid="reg-row" style="border-top:1px solid #f4f4f5"><td style="' + td + ';width:22rem"><div class="mono" style="word-break:break-all">' + escapeHtml(i.file) + '</div>'
        + (i.always_scoped ? '<div style="margin-top:.2rem">' + asChip('always on', '#1d4ed8', '#eff6ff') + '</div>' : '') + '</td>'
        + '<td style="' + td + ';text-align:right">' + asNum(i.tests) + '</td><td style="' + td + ';white-space:nowrap">' + escapeHtml(i.changed || '—') + '</td>'
        + '<td style="' + td + ';white-space:nowrap" class="muted">' + escapeHtml(i.added || 'not committed') + '</td>'
        + '<td style="' + td + '"><div style="font-size:13px">' + escapeHtml(i.description || '') + '</div>'
        + ((i.failure_modes || []).length ? '<div style="display:flex;flex-wrap:wrap;gap:.25rem;margin-top:.25rem">' + i.failure_modes.map(m => asChip(m, '#7c2d12', '#fff7ed')).join('') + '</div>' : '') + '</td></tr>').join('') + '</table>'
      : '<p class="muted" style="font-size:13px;margin:0">No file matches this filter.</p>');
  };
  const q = document.getElementById('asRegQ'); q.oninput = () => { st.q = q.value; draw(); };
  box.querySelectorAll('.asRegF').forEach(b => { b.onclick = () => { st.f = b.getAttribute('data-v'); asRegressions(); }; });
  draw();
}
async function asFixtures() {
  const box = document.getElementById('asFixtures');
  const inv = await fetch('/api/catalog/fixtures').then(r => r.json());
  if (!inv.available) return asNoData(box, inv.hint || inv.error || 'No inventory.');
  const items = inv.items || [], kinds = {};
  items.forEach(i => { kinds[i.kind] = (kinds[i.kind] || 0) + 1; });
  const kb = n => n < 1024 ? n + ' B' : n < 1048576 ? Math.round(n / 1024) + ' KB' : (n / 1048576).toFixed(1) + ' MB';
  box.innerHTML = '<div class="card"><div class="muted" style="font-size:.78rem">' + items.length + ' fixtures · ' + items.filter(i => !i.description).length + ' with no description of their own · '
    + items.filter(i => !(i.used_by || []).length && !i.run_by).length + ' used by nothing · generated ' + escapeHtml((inv.generated_at || '').slice(0, 16).replace('T', ' ')) + '</div>'
    + '<div class="row" style="gap:.35rem;flex-wrap:wrap;margin:.5rem 0"><button type="button" class="secondary asFxK" data-k="">All</button>'
    + Object.entries(kinds).sort((a, b) => b[1] - a[1]).map(([k, n]) => '<button type="button" class="secondary asFxK" data-k="' + escapeHtml(k) + '">' + escapeHtml(k) + ' · ' + n + '</button>').join('')
    + '</div><input id="asFxQ" placeholder="Filter by name, description or the code that uses it" style="width:100%;margin-bottom:.4rem" /><div id="asFxTable"></div></div>';
  window._asFxKind = '';
  const draw = () => {
    const q = (document.getElementById('asFxQ').value || '').toLowerCase();
    const rows = items.filter(i => (!window._asFxKind || i.kind === window._asFxKind)
      && (!q || (i.path + ' ' + (i.description || '') + ' ' + (i.used_by || []).join(' ')).toLowerCase().includes(q)));
    document.getElementById('asFxTable').innerHTML = '<table style="width:100%;font-size:.78rem;border-collapse:collapse">' + rows.slice(0, 300).map(i => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="width:20rem"><div class="mono" style="font-size:.72rem">'
      + escapeHtml(i.path) + '</div>' + asChip(i.kind, '#3f3f46', '#f4f4f5') + (i.model_eval ? ' ' + asChip('model eval', '#1d4ed8', '#eff6ff') : '') + ' <span class="muted">' + i.files + ' file' + (i.files === 1 ? '' : 's') + ' · ' + kb(i.bytes) + '</span></td><td>'
      + (i.description ? escapeHtml(i.description) : '<span class="muted">No description</span>')
      + '<div class="muted" style="font-size:.72rem;margin-top:.2rem">' + ((i.used_by || []).length ? 'Used by ' + i.used_by.length + ': ' + i.used_by.slice(0, 4).map(u => escapeHtml(u)).join(', ') + (i.used_by.length > 4 ? ', …' : '')
        : i.run_by ? 'Run by ' + escapeHtml(i.run_by) : '<span style="color:#b91c1c">Used by nothing</span>') + '</div>'
      + ((i.failure_modes || []).length ? '<div>' + i.failure_modes.map(m => asChip(m, '#7c2d12', '#fff7ed')).join(' ') + '</div>' : '') + '</td></tr>').join('') + '</table>'
      + (rows.length > 300 ? '<p class="muted">First 300 of ' + rows.length + '.</p>' : '');
  };
  document.querySelectorAll('.asFxK').forEach(b => { b.onclick = () => { window._asFxKind = b.getAttribute('data-k'); draw(); }; });
  document.getElementById('asFxQ').oninput = draw;
  draw();
}
async function asResidual() {
  const box = document.getElementById('asResidual'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const laws = snap.laws || [];
  const named = laws.filter(m => m.lifecycle !== 'sealed'), over = laws.filter(m => m.lifecycle_overclaim);
  let sec = null, bl = null;
  try { sec = ((await (await fetch('/api/security-scans')).json()).scans || [])[0] || null; } catch (e) {}
  try { bl = (await (await fetch('/api/backlog?limit=1')).json()).by_status || null; } catch (e) {}
  let h = '<div class="row" style="gap:.75rem;flex-wrap:wrap;margin:.75rem 0">'
    + asTile('Named, not sealed', named.length, 'failure modes without a registered seal', named.length > 0)
    + asTile('Seal over-claims', over.length, 'labelled sealed, evidence short of it', over.length > 0)
    + asTile('Open security candidates', sec && sec.summary ? Object.values(sec.summary).reduce((a, b) => a + b, 0) : '—', sec ? 'latest scan' : 'no scan yet')
    + asTile('Awaiting a verdict', bl ? (bl.needs_review || 0) : '—', 'findings not yet adjudicated') + '</div>';
  h += '<div class="card"><strong>Unverified applicable surface, by domain</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem">'
    + Object.entries(AS_DIMS).map(([k, d]) => { const c = asCover(laws.filter(m => m.dimension === k));
      return '<tr style="border-top:1px solid #f4f4f5"><td style="width:9rem">' + d.label + '</td><td style="width:40%">' + asBar(c.s, c.p, c.e) + '</td><td>' + c.e + ' unverified of ' + c.cells + '</td></tr>'; }).join('')
    + '</table></div>';
  if (named.length) h += '<div class="card"><strong>Named, not sealed</strong>' + named.map(m => '<div style="border-top:1px solid #f4f4f5;padding:.35rem 0;font-size:.8rem"><a href="#/mode/'
    + encodeURIComponent(m.registry_id) + '" style="text-decoration:none;color:inherit">' + asModeName(m) + '</a> ' + asLife(m.lifecycle) + '</div>').join('') + '</div>';
  box.innerHTML = h;
}
async function asRelease() {
  const box = document.getElementById('asRelease');
  const runs = await fetch('/api/catalog/regression-runs').then(r => r.json()).catch(() => ({}));
  const l = runs.latest || {};
  const line = (label, r) => '<tr style="border-top:1px solid #f4f4f5"><td>' + label + '</td><td>' + (r ? escapeHtml((r.ran_at || '').slice(0, 16).replace('T', ' ')) + ' · '
    + ((r.failures || 0) + (r.errors || 0)) + ' failed of ' + (r.tests_run ?? '?') : '<span class="muted">none recorded</span>') + '</td></tr>';
  box.innerHTML = '<div class="card"><strong>Inputs that exist today</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem">'
    + line('Latest scoped run', l.scoped) + line('Latest full run', l.full)
    + '<tr style="border-top:1px solid #f4f4f5"><td>Security scan</td><td><a href="#/security">Security</a></td></tr>'
    + '<tr style="border-top:1px solid #f4f4f5"><td>Model evals</td><td><a href="#/content">Model and agent evals</a></td></tr>'
    + '<tr style="border-top:1px solid #f4f4f5"><td>Governance conformance</td><td class="muted">not assessed (roadmap)</td></tr></table>'
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">A release decision is computed per gate from the project\'s release criteria, by <span class="mono">conjecture gate check --gate &lt;name&gt;</span> in a pipeline. This page does not show those decisions yet.</p></div>';
}
// Small stroke icons (inline SVG: emoji fonts are not on every machine).
const AS_SVG = {
  db: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  ops: '<rect x="3" y="3" width="8" height="8" rx="1.5"/><rect x="13" y="13" width="8" height="8" rx="1.5"/><path d="M7 11v4a2 2 0 0 0 2 2h4"/>',
  radio: '<circle cx="12" cy="12" r="2"/><path d="M8.5 8.5a5 5 0 0 0 0 7M15.5 8.5a5 5 0 0 1 0 7M5.6 5.6a9 9 0 0 0 0 12.8M18.4 5.6a9 9 0 0 1 0 12.8"/>',
  cycle: '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 4v4h4"/><path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 20v-4h-4"/>',
  timer: '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2M10 2h4"/>',
  factory: '<path d="M3 21V10l6 4v-4l6 4V5h6v16z"/><path d="M7 17h2M12 17h2M17 17h2"/>',
  car: '<path d="M5 16l1.5-5a2 2 0 0 1 2-1.5h7a2 2 0 0 1 2 1.5L19 16"/><rect x="3" y="16" width="18" height="3" rx="1"/><circle cx="7" cy="19.5" r="1.2"/><circle cx="17" cy="19.5" r="1.2"/>',
  heart: '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/><path d="M8 12h2l1-2 2 4 1-2h2"/>',
  clipboard: '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4h6v3H9zM9 11h6M9 15h4"/>',
  network: '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7v5M12 12l-6 5M12 12l6 5"/>',
  book: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
  chat: '<path d="M4 5h11v8H8l-4 3z"/><path d="M15 9h5v8l-3-2h-6v-2"/>',
  code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5"/>',
  bot: '<rect x="5" y="8" width="14" height="10" rx="2"/><path d="M12 4v4M9 13h.01M15 13h.01"/>',
  flow: '<rect x="3" y="4" width="7" height="6" rx="1"/><rect x="14" y="14" width="7" height="6" rx="1"/><path d="M10 7h4v7"/>',
  net: '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="19" r="2"/><circle cx="19" cy="19" r="2"/><path d="M12 7v5M12 12l-6 5M12 12l6 5"/>',
  screen: '<rect x="3" y="4" width="18" height="12" rx="1"/><path d="M8 20h8M12 16v4"/>',
  chart: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 15l3-4 3 3 4-6"/>',
  brain: '<path d="M9 4a3 3 0 0 0-3 3 3 3 0 0 0-2 5 3 3 0 0 0 3 5 3 3 0 0 0 5 1V5a3 3 0 0 0-3-1zM15 4a3 3 0 0 1 3 3 3 3 0 0 1 2 5 3 3 0 0 1-3 5 3 3 0 0 1-5 1"/>',
  cubes: '<path d="M12 3l4 2v4l-4 2-4-2V5zM6 11l4 2v4l-4 2-4-2v-4zM18 11l4 2v4l-4 2-4-2v-4z"/>',
  tubes: '<path d="M7 3v14a2 2 0 0 0 4 0V3M13 3v14a2 2 0 0 0 4 0V3M6 3h6M12 3h6"/>',
  shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  key: '<circle cx="8" cy="14" r="4"/><path d="M11 11l9-9M17 5l2 2"/>',
  scale: '<path d="M12 3v18M5 7h14M5 7l-3 7a4 4 0 0 0 6 0zM19 7l-3 7a4 4 0 0 0 6 0z"/>',
};
function asIcon(name, color) {
  return '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="' + (color || '#3f3f46') + '" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" style="flex:none;vertical-align:-3px">' + (AS_SVG[name] || '') + '</svg>';
}
const AS_INT_ICON = ['chart', 'brain', 'cubes', 'tubes', 'shield', 'key', 'net', 'scale'];
const AS_INT_WHERE = ['', 'content', 'journeys', 'run-records', 'security', '', 'laws', 'backlog'];
const AS_CHECK_CHIP = { passing: ['established', '#047857', '#ecfdf5'], failing: ['failing', '#b91c1c', '#fef2f2'], stale: ['stale', '#b45309', '#fffbeb'],
  insufficient: ['insufficient evidence', '#b45309', '#fffbeb'], not_run: ['not run', '#52525b', '#f4f4f5'], awaiting_review: ['awaiting review', '#b45309', '#fffbeb'] };
const AS_APPLIES_CHIP = { applicable: ['applies', '#18181b', '#f4f4f5'], undetermined: ['undetermined', '#b45309', '#fffbeb'], disputed: ['disputed', '#b91c1c', '#fef2f2'], not_applicable: ['does not apply', '#71717a', '#fafafa'] };
const AS_EVIDENCE_TESTS = ['provenance', 'freshness', 'scope', 'completeness', 'sufficiency'];
function asEvidenceLine(c) {
  const ev = c.evidence || {};
  if (!Object.keys(ev).length) return '';
  return '<div style="display:flex;gap:.35rem;flex-wrap:wrap;margin-top:.2rem">' + AS_EVIDENCE_TESTS.map(k => { const v = ev[k] || {};
    const col = v.ok === true ? '#047857' : v.ok === false ? '#b91c1c' : '#b45309';
    return '<span style="font-size:11px;color:' + col + '" data-tooltip="' + escapeHtml(v.says || 'not judged') + '">' + (v.ok === true ? '✓' : v.ok === false ? '✗' : '?') + ' ' + k + '</span>'; }).join('') + '</div>';
}
async function asRiskAssessment() {
  const box = document.getElementById('asRiskAssessment');
  const a = await fetch('/api/assessment' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).catch(() => ({ available: false }));
  if (!a.available) return asNoData(box, 'No project could be read.');
  const mono = x => '<span class="mono">' + escapeHtml(x) + '</span>', st = window._asRa || (window._asRa = { risks: 'named', lens: 'security' });
  const regs = a.risk_registries || [];
  let h = '<div class="card" data-testid="ra-registries">' + asCardHead('What Conjecture holds', '', 'Conjecture defines what needs to be established, determines where it applies, specifies what constitutes sufficient evidence, and adjudicates whether it has been established. The project supplies its implementation and its evidence.')
    + '<div style="font-size:13px">' + (regs.length ? regs.map(r => '<strong>' + escapeHtml(r.title) + '</strong> · ' + r.risks + ' risks').join('; ') : 'No risk registry adopted (add <span class="mono">risk_registries: [agentic_ai]</span>)')
    + ' · <strong>' + escapeHtml(a.catalog_title || 'Check catalog') + '</strong> · ' + (a.catalog || []).length + ' checks</div>'
    + '<div class="muted" style="font-size:12px;margin-top:.3rem">A check passes only when its evidence holds on provenance, freshness, scope, completeness and sufficiency.' + (a.accept_inferred ? ' This project accepts a pass inferred from a failure list.' : ' A pass inferred from a run that lists only its failures is not accepted here.') + (a.scan ? ' Latest scan on record: ' + mono(a.scan.name) + '.' : '') + '</div></div>';
  h += '<div class="card" data-testid="test-eval" data-te-card></div>';  // filled by views/mechanisms/test_eval.js
  const lb = (v, label) => '<button type="button" class="' + (st.lens === v ? '' : 'secondary') + ' asRaL" data-v="' + v + '" data-testid="ra-lens-' + v + '">' + label + '</button>';
  h += '<div class="row" style="gap:.35rem;margin:.2rem 0 .6rem">' + lb('security', 'Security') + lb('safety', 'Safety') + lb('reliability', 'Reliability') + lb('performance_efficiency', 'Performance efficiency') + '</div>';
  const l = (a.lenses || {})[st.lens] || {}, cat = (a.catalog || []).filter(x => x.lens === st.lens), own = (a.checks || []).filter(c => c.lens === st.lens && !c.uses);
  const byId = {}; (a.checks || []).forEach(c => { byId[c.id] = c; });
  h += '<div class="card" data-testid="ra-checks">' + asCardHead(asHumanize(st.lens) + ' checks', '<span class="muted" style="font-size:12px">' + (l.not_applicable || 0) + ' do not apply</span>')
    + '<p class="muted" data-testid="ra-checks-sources" style="font-size:12px;margin:.1rem 0 .6rem">Where each part comes from: the <strong>check</strong> (its name, what it verifies, the risks it contributes to) is Conjecture’s recommended practice, from its catalog <span class="mono">' + escapeHtml(a.catalog_title || 'Check catalog') + '</span>, still a draft. Whether it <strong>applies</strong> follows from the capabilities this project declares. The <strong>binding</strong> to a test, scan or review, and the evidence, are the project’s own, declared in <span class="mono">conjecture.yaml</span> under <span class="mono">checks</span>.</p>'
    + '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:.6rem;margin-bottom:.6rem">'
    + [['Established', l.established, '#047857'], ['Covered by a binding', l.covered, '#18181b'], ['Applicable', l.total, '#18181b'], ['Undetermined or disputed', (l.undetermined || 0) + (l.disputed || 0), '#b45309']].map(x => '<div><div style="font-size:22px;font-weight:700;color:' + x[2] + '">' + (x[1] || 0) + '</div><div class="muted" style="font-size:12px">' + x[0] + '</div></div>').join('') + '</div>'
    + cat.filter(x => x.applicability.state !== 'not_applicable').concat(cat.filter(x => x.applicability.state === 'not_applicable')).map(x => {
      const ap = AS_APPLIES_CHIP[x.applicability.state], bound = x.bound.map(id => byId[id]).filter(Boolean);
      const apTip = (x.requires.length ? 'Needs: ' + x.requires.join(', ') + '. ' : 'Applies to every system. ') + (x.applicability.undetermined.length ? 'Not declared: ' + x.applicability.undetermined.join(', ') + '. ' : '') + (x.applicability.disputed.length ? 'Declared absent but found present: ' + x.applicability.disputed.join(', ') + '.' : '');
      return '<div data-testid="ra-entry-' + escapeHtml(x.id) + '" style="border-top:1px solid #f4f4f5;padding:.5rem 0' + (x.applicability.state === 'not_applicable' ? ';opacity:.6' : '') + '"><div style="display:flex;justify-content:space-between;gap:1rem"><div><strong style="font-size:13px">' + escapeHtml(x.name) + '</strong> ' + asChip(ap[0], ap[1], ap[2]) + asTip(apTip) + ' <span class="muted" data-testid="ra-entry-source" style="font-size:11px">Conjecture catalog · draft practice</span>'
        + '<div class="muted" style="font-size:12px">' + escapeHtml(x.verifies || '') + '</div>'
        + '<div class="muted" style="font-size:12px">' + (x.contributes_to.length ? 'contributes to ' + x.contributes_to.map(mono).join(' ') : '') + (x.exercises.length ? ' · exercises ' + x.exercises.map(mono).join(' ') : '') + (x.detects.length ? ' · detects ' + x.detects.map(mono).join(' ') : '') + '</div></div>'
        + '<div style="text-align:right;white-space:nowrap">' + (bound.length ? '' : x.applicability.state === 'not_applicable' ? '' : '<span class="muted" style="font-size:12px">not bound</span>') + '</div></div>'
        + bound.map(c => { const chip = AS_CHECK_CHIP[c.state] || AS_CHECK_CHIP.not_run; return '<div data-testid="ra-check-' + escapeHtml(c.id) + '" style="margin:.3rem 0 0 1rem;font-size:12px"><div style="display:flex;justify-content:space-between;gap:1rem"><span><span class="muted">bound in conjecture.yaml:</span> ' + (c.kind === 'test' ? 'test ' + c.test.map(mono).join(', ') : c.kind === 'scan' ? 'scan by ' + mono(c.scan) : 'review: ' + escapeHtml(c.review)) + '</span>' + asChip(chip[0], chip[1], chip[2]) + '</div><div class="muted">' + escapeHtml(c.basis || '') + '</div>' + asEvidenceLine(c) + '<div data-te-check="' + escapeHtml(c.id) + '" style="margin-top:.25rem"></div>' + '</div>'; }).join('') + '</div>'; }).join('')
    + (own.length ? '<div style="font-size:13px;font-weight:600;margin-top:.8rem">The project\'s own checks <span class="muted" style="font-size:11px;font-weight:400">defined in conjecture.yaml, not in the catalog</span></div>' + own.map(c => { const chip = AS_CHECK_CHIP[c.state] || AS_CHECK_CHIP.not_run; return '<div data-testid="ra-check-' + escapeHtml(c.id) + '" style="border-top:1px solid #f4f4f5;padding:.4rem 0;font-size:12px"><div style="display:flex;justify-content:space-between"><strong>' + escapeHtml(c.name) + '</strong>' + asChip(chip[0], chip[1], chip[2]) + '</div><div class="muted">' + escapeHtml(c.basis || '') + '</div>' + asEvidenceLine(c) + '<div data-te-check="' + escapeHtml(c.id) + '" style="margin-top:.25rem"></div>' + '</div>'; }).join('') : '')
    + '</div>';
  const risks = (a.risks || []).filter(r => st.risks === 'all' || (st.risks === 'named' ? r.checks.length : st.risks === 'open' ? r.open_findings : !r.checks.length));
  const fb = (v, label) => '<button type="button" class="secondary asRaF" data-v="' + v + '" data-testid="ra-filter-' + v + '" style="' + (st.risks === v ? 'background:#202124;color:#fff' : '') + '">' + label + '</button>';
  h += '<div class="card" data-testid="ra-risks">' + asCardHead('Risks', '<span class="muted" style="font-size:12px">' + a.risks_on_record + ' of ' + a.risks_total + ' have a check with evidence on record</span>', 'A check contributes to a risk: it gives partial assurance. No single check establishes that a risk is controlled.')
    + '<div style="display:flex;gap:.3rem;flex-wrap:wrap;margin:.4rem 0">' + fb('named', 'With a bound check') + fb('open', 'With open findings') + fb('none', 'No bound check') + fb('all', 'All') + '</div>'
    + '<table style="width:100%;font-size:12px">' + risks.slice(0, 200).map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.25rem 0;white-space:nowrap;vertical-align:top">' + mono(r.id) + '</td><td><strong>' + escapeHtml(r.name || '') + '</strong><div class="muted">' + escapeHtml(asHumanize(r.domain || '')) + ' · ' + escapeHtml(r.category || '') + (r.level ? ' · ' + escapeHtml(r.level) : '') + '</div></td>'
      + '<td class="muted" style="vertical-align:top">' + (r.checks.length ? 'contributing: ' + r.checks.map(mono).join(' ') : r.recommended.length ? 'recommended: ' + r.recommended.map(mono).join(' ') : 'no check in the catalog') + '</td><td style="text-align:right;vertical-align:top">' + (r.open_findings ? asChip(r.open_findings + ' open', '#b45309', '#fffbeb') : '') + '</td></tr>').join('') + '</table>'
    + (risks.length ? '' : '<p class="muted" style="font-size:12px">None.</p>') + '</div>';
  box.innerHTML = h;
  box.querySelectorAll('.asRaF').forEach(b => { b.onclick = () => { st.risks = b.getAttribute('data-v'); asRiskAssessment(); }; });
  box.querySelectorAll('.asRaL').forEach(b => { b.onclick = () => { st.lens = b.getAttribute('data-v'); asRiskAssessment(); }; });
  document.dispatchEvent(new CustomEvent('conjecture:checks-drawn'));
}
document.addEventListener('conjecture:run-ended', () => asRiskAssessment());
// What Conjecture reads, by format. An integration is a format Conjecture consumes; a tool is
// supported when it writes one of these. Each row names the reader in the code.
const AS_FORMATS = [
  ['JUnit XML', 'Test results: which tests passed, failed, errored or were skipped', 'pytest --junitxml · Playwright junit reporter · Jest (jest-junit) · most CI test steps', 'conjecture gate --evidence report.xml@<commit>', 3],
  ['Conjecture run record (JSON)', 'A test run that lists what failed or errored, with its commit, time and mode', 'The regression runner and scenario driver in this repository', 'conjecture gate --run-record run.json, and the run records page', 3],
  ['SARIF 2.1.0', 'Scan findings, mapped to risks by their CWE and OWASP codes', 'Semgrep --sarif · CodeQL · gitleaks --report-format sarif · osv-scanner --format sarif · Bandit -f sarif (bandit[sarif]) · ZAP sarif-json report', '.conjecture/scans/*.sarif, filed by a person or by a coding agent (file_scan_results)', 4],
  ['Conjecture scan report (JSON)', 'Scan findings already triaged, with tool, rule, severity and weakness codes', 'A host extension that runs scanners for the project', 'the host\'s security_scan_*.json', 4],
  ['CycloneDX JSON (1.4–1.6)', 'The technology stack: runtimes, frameworks, model SDKs, data stores, cloud services, deployment units', 'conjecture stack scan (from requirements, package.json, Dockerfiles, compose, Terraform) · syft · cdxgen', 'stack: in conjecture.yaml (System context → Stack)', 6],
  ['Conjecture project files (YAML)', 'What the system is, its knowledge, rules, checks and release criteria', 'Written by people and accepted proposals', 'conjecture.yaml and the files it names', 6],
];
// What each category does not read yet, by category index; a category with nothing listed reads no file format.
const AS_NOT_READ = { 0: 'OpenTelemetry traces, LangSmith runs, MLflow runs (Conjecture writes a summary to MLflow; it reads nothing back).', 4: 'pip-audit JSON, npm audit JSON, ZAP XML or HTML.', 6: 'SPDX SBOMs.' };
function asIntegrations() {
  const box = document.getElementById('asIntegrations');
  const open = window._asIntOpen == null ? -1 : window._asIntOpen;
  box.innerHTML = '<div class="card" data-testid="integrations" style="padding:.4rem 1rem"><div class="muted" style="font-size:12px;padding:.5rem 0">By category, vendor independent. Each says what Conjecture reads there and what is connected today. A tool is supported when it writes one of the formats a category reads; Conjecture runs its own behavioural proofs through a driver your project supplies, and otherwise judges the evidence your tools produce.</div>'
    + AS_INTEGRATIONS.map((r, i) => {
      const on = i === open, fm = AS_FORMATS.filter(f => f[4] === i), nr = AS_NOT_READ[i];
      return '<div data-testid="int-category" style="border-top:1px solid #f4f4f5"><button type="button" class="asIntRow" data-i="' + i + '" data-testid="int-open-' + i + '" style="all:unset;cursor:pointer;display:flex;align-items:center;gap:.9rem;width:100%;padding:.8rem 0">'
        + '<span style="width:1.6rem;text-align:center">' + asIcon(AS_INT_ICON[i]) + '</span><span style="flex:1"><span style="display:block;font-size:14px;font-weight:600">' + escapeHtml(r[0]) + '</span>'
        + '<span class="muted" style="font-size:12px">' + escapeHtml(r[1]) + '</span>'
        + '<span data-testid="int-reads" style="display:block;font-size:12px;color:#52525b">' + (fm.length ? 'Reads ' + fm.map(f => escapeHtml(f[0])).join(' · ') : 'Reads no file format') + '</span></span>'
        + asStatus(r[2]) + '<span class="muted" style="font-size:16px;transform:rotate(' + (on ? 90 : 0) + 'deg)">›</span></button>'
        + (on ? '<div data-testid="int-detail" style="padding:0 0 .8rem 2.5rem;font-size:13px">' + escapeHtml(r[3]) + (AS_INT_WHERE[i] ? ' <a href="#/' + AS_INT_WHERE[i] + '" style="color:#a1a1aa;text-decoration:none">See the evidence ›</a>' : '')
          + (fm.length ? '<table style="width:100%;font-size:12px;margin-top:.5rem"><tr class="muted" style="text-align:left"><th style="font-weight:500">Format</th><th style="font-weight:500">Evidence of</th><th style="font-weight:500">Written natively by</th><th style="font-weight:500">Where Conjecture reads it</th></tr>'
            + fm.map(f => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.35rem .5rem .35rem 0;white-space:nowrap"><strong>' + escapeHtml(f[0]) + '</strong></td><td style="padding-right:.5rem">' + escapeHtml(f[1]) + '</td><td style="padding-right:.5rem">' + escapeHtml(f[2]) + '</td><td class="mono" style="font-size:12px">' + escapeHtml(f[3]) + '</td></tr>').join('') + '</table>' : '')
          + (nr ? '<div class="muted" style="font-size:12px;margin-top:.4rem">Not read today: ' + escapeHtml(nr) + '</div>' : '') + '</div>' : '') + '</div>';
    }).join('')
    + '<p class="muted" style="font-size:12px;border-top:1px solid #f4f4f5;padding-top:.6rem;margin:0">Evidence providers are replaceable. Architectural laws, failure classifications and assurance judgments remain independent of individual vendors.</p></div>';
  box.querySelectorAll('.asIntRow').forEach(b => { b.onclick = () => { const i = +b.getAttribute('data-i'); window._asIntOpen = window._asIntOpen === i ? -1 : i; asIntegrations(); }; });
}

// The library is navigable by type of agentic system. A type is a context; a pack
// supplies its knowledge. A type with no pack yet shows its scope and says no knowledge is loaded.
// Icons and order only: the taxonomy (knowledge/taxonomy.yaml) owns each archetype's label,
// definition and characteristic concerns. The labels here are a fallback before it is read.
const AS_SYSTEM_TYPES = [
  { key: 'conversational_stateful', label: 'Conversational systems', icon: 'chat', concerns: [] },
  { key: 'research_synthesis', label: 'Research, synthesis and sensemaking agents', icon: 'brain', concerns: [] },
  { key: 'coding_agents', label: 'Coding agents', icon: 'code', concerns: [] },
  { key: 'autonomous_task', label: 'Autonomous task agents', icon: 'bot', concerns: [] },
  { key: 'ambient_event_driven', label: 'Ambient and event-driven agents', icon: 'radio', concerns: [] },
  { key: 'agentic_workflows', label: 'Agentic workflows', icon: 'flow', concerns: [] },
  { key: 'multi_agent', label: 'Multi-agent systems', icon: 'net', concerns: [] },
  { key: 'computer_use', label: 'Computer-use agents', icon: 'screen', concerns: [] },
  { key: 'physical_embodied', label: 'Physical and embodied agents', icon: 'bot', concerns: [] },
  { key: 'realtime_control', label: 'Real-time control agents', icon: 'timer', concerns: [] },
  { key: 'supervisory_protection', label: 'Supervisory and protection agents', icon: 'shield', concerns: [] },
  { key: 'self_evolving', label: 'Self-evolving agents', icon: 'cycle', concerns: [] },
];
// Twelve archetypes under eight lenses, and the adaptive capabilities that cut across them: read
// from the taxonomy. A lens groups archetypes for discovery; it does not classify a system. One list
// is the browse control: a row filters the knowledge below, so a second grid of the same twelve
// would only repeat it.
function asSystemTypeCards(reg, st, items) {
  const tx = (reg && reg.taxonomy) || {}, dims = tx.archetype_dimensions || {}, types = tx.system_types || {};
  const adaptive = Object.entries(tx.capabilities || {}).filter(([, c]) => c.family === 'adaptive');
  // Types overlap: an entry counts under every type that has all the capabilities it requires.
  // The counts come from the same entries, and the same rule, as the list below.
  const pool = items || (reg.failure_modes || []).map(m => ({ types: m.system_types, spec: m.specific_to }));
  const byCtx = {}; pool.forEach(m => (m.types || []).forEach(c => { byCtx[c] = (byCtx[c] || 0) + 1; }));
  // Fitting a type only says the type does not rule an entry out; an entry is specific to the type
  // when it needs one of the type's defining capabilities.
  const bySpec = {}; pool.forEach(m => (m.spec || []).forEach(c => { bySpec[c] = (bySpec[c] || 0) + 1; }));
  const icon = k => ((AS_SYSTEM_TYPES.find(t => t.key === k) || {}).icon) || 'net';
  // Every archetype appears once: under its lens, or (if the taxonomy places it under none) at the end.
  const placed = new Set(Object.values(dims).flatMap(d => d.archetypes || []));
  const groups = [...Object.entries(dims).map(([k, d]) => [k, d.label, d.archetypes || []]),
    ...(AS_SYSTEM_TYPES.some(t => !placed.has(t.key)) ? [['other', 'Other', AS_SYSTEM_TYPES.map(t => t.key).filter(k => !placed.has(k))]] : [])];
  const row = key => {
    const t = types[key] || {}, label = t.label || ((AS_SYSTEM_TYPES.find(x => x.key === key) || {}).label) || key;
    const n = byCtx[key] || 0, on = st.ctx === key, def = t.defining_capabilities || [];
    return '<div data-testid="systype-row-' + key + '" style="padding:.45rem .6rem;border-radius:.5rem;' + (on ? 'background:#eff6ff;box-shadow:inset 0 0 0 1px #2563eb' : '') + '">'
      + '<button type="button" class="asLibCtx" data-testid="systype-' + key + '" data-c="' + key + '" style="all:unset;cursor:' + (n ? 'pointer' : 'default') + ';display:flex;justify-content:space-between;align-items:center;gap:.6rem;width:100%">'
      + '<span style="font-weight:600;font-size:13px;display:inline-flex;align-items:center;gap:.4rem">' + asIcon(icon(key)) + escapeHtml(label) + '</span>'
      + '<span style="white-space:nowrap">' + (t.status === 'proposed' ? asChip('proposed', '#b45309', '#fffbeb') + ' ' : '')
      + (!def.length ? asChip('no defining capability', '#52525b', '#f4f4f5') + ' ' : asChip((bySpec[key] || 0) + ' specific', (bySpec[key] ? '#047857' : '#52525b'), (bySpec[key] ? '#ecfdf5' : '#f4f4f5')) + ' ')
      + (n ? asChip(n + ' fit', '#3f3f46', '#f4f4f5') : asChip('none fit', '#52525b', '#f4f4f5')) + '</span></button>'
      + ((t.concerns || []).length ? '<div class="muted" style="font-size:12px;margin:.15rem 0 0 1.6rem">' + escapeHtml(t.concerns.slice(0, 4).join(' · ')) + '</div>' : '')
      + (t.definition ? '<details data-testid="systype-def-' + key + '" style="margin:.2rem 0 0 1.6rem"><summary style="cursor:pointer;font-size:12px;color:#52525b">Definition</summary>'
        + '<p style="font-size:13px;margin:.35rem 0">' + escapeHtml(t.definition) + '</p>'
        + '<div class="muted" style="font-size:12px">Characteristic assurance concerns, indicative and not obligations: ' + escapeHtml((t.concerns || []).join(', ')) + '.</div>'
        + (def.length ? '<div class="muted" style="font-size:12px;margin-top:.2rem">Defining capabilities: ' + escapeHtml(def.map(c => ((tx.capabilities || {})[c] || {}).label || c).join(' or ')) + '.</div>' : '')
        + '</details>' : '')
      + '</div>';
  };
  const n = (v, l) => '<div><div style="font-size:22px;font-weight:700">' + v + '</div><div class="muted" style="font-size:12px">' + l + '</div></div>';
  return '<div class="card"><div style="display:flex;justify-content:space-between;align-items:baseline"><strong>Agentic system archetypes</strong> <span class="muted" style="font-size:12px">archetypes overlap; applicability is decided by capability. Choose one to open the Library filtered to what fits it.</span>'
    + (st.ctx ? '<a href="#/library" id="asLibCtxClear" style="font-size:12px">Show every type</a>' : '') + '</div>'
    + '<div data-testid="archetype-lenses" style="margin-top:.6rem"><div style="display:flex;gap:2.5rem;padding-bottom:.6rem;border-bottom:1px solid #f4f4f5">' + n(Object.keys(types).length || AS_SYSTEM_TYPES.length, 'Architectural archetypes') + n(Object.keys(dims).length, 'Archetype dimensions') + n(adaptive.length, 'Adaptive capability types') + '</div>'
    + groups.map(([k, label, keys]) => '<div data-testid="archlens-' + k + '" style="padding:.5rem 0;border-bottom:1px solid #f4f4f5"><div class="muted" style="font-size:12px;margin-bottom:.15rem">' + escapeHtml(label) + '</div>' + keys.map(row).join('') + '</div>').join('')
    + (adaptive.length ? '<div data-testid="adaptive-capabilities" style="border:1px solid #e4e4e7;border-radius:.6rem;padding:.6rem .75rem;margin-top:.6rem"><div style="font-size:13px;font-weight:600">Cross-cutting adaptive capabilities</div><div class="muted" style="font-size:12px">Applicable across every archetype; distinct, possibly overlapping, and not a maturity ladder</div><div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.35rem">'
      + adaptive.map(([, c]) => '<span style="font-size:12px;background:#f4f4f5;border-radius:.3rem;padding:.1rem .4rem">' + escapeHtml(c.label) + '</span>').join('') + '</div>'
      + '<details style="margin-top:.35rem"><summary style="cursor:pointer;font-size:12px;color:#52525b">Definitions</summary><ul style="font-size:12px;margin:.3rem 0 0;padding-left:1.1rem">' + adaptive.map(([, c]) => '<li><strong>' + escapeHtml(c.label) + ':</strong> ' + escapeHtml(c.definition || '') + '</li>').join('') + '</ul></details></div>' : '')
    + '</div>'
    + ((tx.classification_rules || []).length ? '<details data-testid="systype-rules" style="margin-top:.6rem"><summary style="cursor:pointer;font-size:12px;color:#52525b">How archetypes are used</summary><ol style="font-size:13px;margin:.4rem 0 0;padding-left:1.2rem">'
      + tx.classification_rules.map(r => '<li style="padding:.1rem 0">' + escapeHtml(r) + '</li>').join('') + '</ol></details>' : '')
    + '</div>';
}
const AS_PACKS = [
  ['Conversational and stateful agentic systems', 'built', 'Conversational authority · continuity · memory · delivery · semantic control · structural integrity'],
  ['Autonomous task execution', 'proposed', 'Goal drift · runaway execution · false completion · resource containment'],
  ['Agentic software engineering', 'proposed', 'Unintended code mutation · architectural degradation · test manipulation · scope expansion'],
  ['Enterprise agentic workflows', 'proposed', 'Invalid state transitions · duplicate side effects · approval bypass · partial transactions'],
  ['Distributed multi-agent coordination', 'proposed', 'Delegation escalation · conflicting commitments · deadlocks · agent proliferation'],
  ['Computer-use systems', 'proposed', 'Interface misreading · unintended actions · session loss · sensitive data exposure'],
  ['Agent governance and authority', 'proposed', 'Responsibility · authority · autonomy · supervision · access · operating boundaries'],
];
// Extended packs, proposed. Contextual packs follow the archetypes; domain packs specialise them
// later. A pack references canonical entries, never duplicates them.
const AS_PACKS_EXTENDED = [
  ['Research, synthesis and epistemic integrity', 'brain', 'Source authority, corroboration, temporal validity, material omission and synthesis fidelity', 'contextual'],
  ['Ambient and event-driven systems', 'radio', 'Trigger authenticity, initiation authority, duplicate events, unattended execution and silent failure', 'contextual'],
  ['Distributed and cross-boundary agency', 'net', 'Counterparty identity and authority, contract compatibility, responsibility transfer and commitment consistency', 'contextual'],
  ['Embodied and cyber-physical systems', 'bot', 'Physical state, motion, energy, actuation and spatial integrity', 'contextual'],
  ['Real-time and control systems', 'timer', 'Deadlines, control cycles, scheduling, watchdogs and fail-safe behaviour', 'contextual'],
  ['Supervision and independent protection', 'shield', 'Intervention, independence, escalation and supervisory effectiveness', 'contextual'],
  ['Adaptive and self-modifying systems', 'cycle', 'Objective preservation, binding constraints, evaluation integrity, improvement provenance and rollback', 'contextual'],
  ['Industrial process systems', 'factory', 'Process state, setpoints, interlocks and operational envelopes', 'domain'],
  ['Autonomous mobility', 'car', 'Perception, navigation, trajectory integrity and authority handover', 'domain'],
  ['Clinical and medical agents', 'heart', 'Patient context, clinical constraints, escalation and consequential recommendations', 'domain'],
];
// The capabilities are the taxonomy's, read from the registry: no second list here.
const asCapList = reg => Object.entries(((reg && reg.taxonomy) || {}).capabilities || {}).map(([key, c]) => ({ key, label: c.label || asHumanize(key), risks: c.risks || '', domain: c.domain || '', proposed: c.status === 'proposed' }));
AS_STATUS.proposed = AS_STATUS.roadmap;
function asCards(items, cols) {
  return '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(' + (cols || 14) + 'rem,1fr));gap:.6rem">' + items.join('') + '</div>';
}
function asBox(title, body, color) {
  return '<div class="card" style="margin:0' + (color ? ';border-top:3px solid ' + color : '') + '"><div style="font-weight:700;margin-bottom:.25rem">' + title + '</div><div style="font-size:.82rem">' + body + '</div></div>';
}
async function asAbout() {
  const snap = await asSnapshot().catch(() => null);
  const n = snap ? (snap.laws || []).length : null;
  const P = t => '<p style="font-size:.92rem;line-height:1.55;margin:.45rem 0 0">' + t + '</p>';
  let h = '<div class="card" data-testid="about-lead"><p style="font-size:1.05rem;font-weight:700;margin:0 0 .35rem">Agentic Engineering Assurance</p>'
    + '<p style="font-size:1.1rem;font-weight:700;margin:0">Correct answers are not sufficient evidence of a correct system.</p>'
    + P('An agentic system can produce correct answers while violating its architectural boundaries, exceeding its delegated authority, corrupting its state or failing to execute its commitments.')
    + P('Conjecture is an open-source engineering assurance platform for AI agents and agentic systems. Agentic systems bring together <strong>probabilistic cognition</strong>, <strong>knowledge</strong>, <strong>deterministic execution</strong> and <strong>governed autonomy</strong>. Traditional software testing and model evaluation are necessary but insufficient to establish confidence in how these components operate together.')
    + P('Conjecture is grounded in an <a href="#/vocabulary">ontology of agentic system assurance</a> that connects architectural principles, laws, risks, failure modes, construction anti-patterns, controls, verification requirements and evidence into one assurance model. A reusable body of engineering knowledge is expressed through it, across Cognition, Knowledge, Operations and Governance.')
    + P('Conjecture distinguishes what constitutes correct system behaviour from how a system is constructed to achieve it. It provides reusable engineering knowledge without mandating a particular architecture, framework or implementation pattern.')
    + P('Rather than applying a universal checklist, Conjecture builds a <strong>contextual assurance model</strong> for each system. It derives the engineering knowledge that applies from the system’s architecture, capabilities and operating boundaries. It then evaluates the available evidence, making explicit what has been established, what has failed and what remains unknown. The evidence available never narrows what applies.')
    + P('<strong>Conjecture determines what must be established, where it applies, what evidence is sufficient, and whether that evidence supports the assurance claim.</strong> It runs its own behavioural verification through drivers your project supplies. It also brings in evidence from your existing testing, evaluation, observability and security tools. Conjecture assesses the engineering stack; it does not replace it.')
    + '</div>';
  h += '<div class="card" data-testid="about-reference-model"><strong>The reference model</strong><div style="margin-top:.6rem;text-align:center"><img src="/static/reference-model.svg" alt="Conjecture reference model: what it assures, how it establishes confidence, how it sustains it, on the ontology and the body of knowledge" style="max-width:100%;width:44rem"></div></div>';
  h += '<div class="card" data-testid="about-six-questions"><strong>Six questions</strong><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(9rem,1fr));gap:.5rem;margin-top:.5rem">'
    + [['Correctness', 'What must hold?'], ['Failure', 'How could it break?'], ['Applicability', 'Where does it matter?'], ['Verification', 'How can we establish it?'], ['Assurance', 'What does the evidence establish?'], ['Hardening', 'How do we prevent recurrence?']]
      .map((q, i) => '<div style="border:1px solid #e4e4e7;border-radius:.6rem;padding:.55rem .7rem"><div class="muted" style="font-size:12px">0' + (i + 1) + '</div><div style="font-weight:700;font-size:14px">' + q[0] + '</div><div style="font-size:13px">' + q[1] + '</div></div>').join('') + '</div></div>';
  h += '<div class="card" data-testid="about-capabilities"><strong>What it does</strong><ul style="font-size:.88rem;line-height:1.55;margin:.4rem 0 0;padding-left:1.1rem">'
    + [['Knowledge it ships', 'the ontology; foundation principles; a conversational pack of 53 failure modes, an anti-pattern and a negative verification scenario; a risk registry for agentic AI mapped to OWASP and NIST; a catalog of checks; engineering risks, failure modes and construction anti-patterns.'], ['Your system assurance model', 'agents, capabilities, product surfaces, operating boundaries, and a stack inventory derived from the repository, with computed freshness.'], ['What applies, and why', 'each failure mode, risk and check is applicable, not applicable, undetermined or disputed, from what is declared, discovered and inferred; missing context never improves a score.'], ['Behavioural verification', 'multi-turn scenarios run against the system through a driver your project supplies, with invariants checked after every turn, a budget on model calls, and each run marked stub, pinned or live; answers can be graded with DeepEval.'], ['Evidence assessment', 'JUnit test results, run records, SARIF scan results and CycloneDX inventories (Conjecture assesses scan results; it does not run the scanners), judged on provenance, freshness, scope, completeness and sufficiency; being covered is never the same as being established.'], ['Governed adjudication and release gates', 'findings adjudicated under the project’s governance, and a gate for CI that answers met, not met, insufficient evidence or undecidable.'], ['Agent and developer interfaces', 'CLI and MCP operations; agents propose, people decide, and nothing is applied without that decision.']].map(([a, b]) => '<li><strong>' + a + ':</strong> ' + b + '</li>').join('') + '</ul></div>';
  h += '<div class="card"><strong>What it assures</strong> <span class="muted mono" style="font-size:.8rem">AI = f(Cognition, Knowledge, Operations, Governance)</span><div style="margin-top:.6rem">'
    + asCards(Object.values(AS_DIMS).map(d => asBox(d.label, '<div class="muted" style="margin-bottom:.3rem">' + d.q + '</div>' + d.concerns.map(escapeHtml).join(' · '), d.color))) + '</div></div>';
  const flow = (t, sub, c) => '<div style="border:1px solid #e4e4e7;border-radius:.6rem;padding:.6rem .8rem;text-align:center' + (c ? ';border-top:3px solid ' + c : '') + '"><div style="font-weight:700">' + t + '</div><div class="muted" style="font-size:.78rem">' + sub + '</div></div>';
  const arrow = '<div class="muted" style="text-align:center">↓</div>';
  h += '<div class="card"><strong>How it works</strong><div style="max-width:40rem;margin:.6rem auto 0;display:grid;gap:.3rem">'
    + flow('Ontology and engineering body of knowledge', 'Principles · laws · risks · failure modes · anti-patterns · controls · verification knowledge', '#2563eb') + arrow
    + flow('Contextual assurance packs', 'Conversational · coding · autonomous · workflows · multi-agent · computer-use') + arrow
    + flow('System context and applicability', 'Architecture · capabilities · boundaries · risk · evidence access') + arrow
    + flow('System assurance model', 'Applicable knowledge · controls · incidents · evidence · verdicts · coverage', '#0d9488') + arrow
    + flow('Continuous assurance', 'Discover · assess · verify · adjudicate · harden. Validated discoveries enrich the open library.') + '</div></div>';
  h += '<div class="card"><strong>Where it sits</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + [['Agent engineering', 'How do we build the system?'], ['Agent orchestration', 'How do we execute and coordinate work?'], ['Observability', 'What happened during execution?'],
       ['Evaluation', 'How well does the AI perform?'], ['Security', 'Where is the system vulnerable or exposed?'], ['Testing', 'Does the implementation satisfy tested expectations?'],
       ['Engineering assurance', 'What justified confidence do we have in the system’s integrity, and what remains unestablished?']]
      .map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="width:16rem">' + (r[0] === 'Engineering assurance' ? '<strong>' + r[0] + '</strong>' : r[0]) + '</td><td>' + (r[0] === 'Engineering assurance' ? '<strong>' + r[1] + '</strong>' : r[1]) + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:.78rem;margin:.4rem 0 0">Conjecture is not a superset of these tools: it consumes their evidence and connects it to engineering obligations (see Integrations).</p></div>';
  h += '<div class="card"><strong>Open source</strong><p style="font-size:.85rem;margin:.3rem 0">Conjecture is open source under the Apache License 2.0: '
    + '<a href="https://github.com/Conjecture-Assurance/conjecture" target="_blank" rel="noopener">github.com/Conjecture-Assurance/conjecture</a>. '
    + 'The methodology, the console and the report formats are public. The first assurance pack, <em>conversational and stateful agentic systems</em>'
    + (n ? ' (' + n + ' named failure modes)' : '') + ', comes from building a stateful conversational multi-agent platform; its failure modes are contextual, '
    + 'not universal laws. Other builders can contribute failure modes, packs and probes from coding, autonomous, computer-use and distributed systems.</p>'
    + '<p class="muted" style="font-size:.78rem;margin:0">Built: the ontology, the conversational pack, behavioural verification, model evals, journeys, regression evidence, security scan ingestion and assessment, verdicts, coverage. '
    + 'Roadmap: the other packs, assurance obligations, governance conformance, publishing the knowledge library apart from the console, the contribution schemas.</p></div>';
  document.getElementById('asAbout').innerHTML = h;
}
async function asFamilies() {
  // Master-detail, like Risks: families on the left, the chosen one on the right. A family is not
  // placed in a domain; the filter keeps the members whose own primary domain is the one chosen.
  const box = document.getElementById('asFamilies');
  const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
  const [reg, asm, lib] = await Promise.all([asRegistry(), fetch('/api/assessment' + q).then(r => r.json()).catch(() => null),
    fetch('/api/risk-library').then(r => r.json()).catch(() => null)]);
  if (!reg || !reg.available) return asNoData(box, (reg && reg.hint) || 'No conjecture.yaml found.');
  const st = window._asFm || (window._asFm = { dom: window._asFamDim || '', sel: '' });
  const fams = (reg.categories || []).filter(c => c.kind === 'family'), label = {}, members = {};
  fams.forEach(c => { label[c.key] = c.label; });
  (reg.failure_modes || []).forEach(m => { if (m.family) (members[m.family] = members[m.family] || []).push(m); });
  const risk = {}; ((lib && lib.risks) || []).forEach(r => { risk[r.id] = r; });
  const checks = (asm && asm.checks) || [];
  const shown = fams.filter(f => !st.dom || (members[f.key] || []).some(m => m.domain === st.dom));
  if (!shown.some(f => f.key === st.sel)) st.sel = shown.length ? shown[0].key : '';
  const btn = (val, text, on) => '<button type="button" class="secondary asFamD" data-testid="asFamD-' + (val || 'all') + '" data-d="' + val + '" style="' + (on ? 'background:#202124;color:#fff' : '') + '">' + text + '</button>';
  let h = '<div class="card"><div class="row" style="gap:.35rem;flex-wrap:wrap;align-items:center"><span class="muted" style="font-size:11px">Members in</span>' + btn('', 'Every domain', !st.dom)
    + Object.entries(AS_DIMS).map(([k, d]) => btn(k, d.label, st.dom === k)).join('') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:.45rem 0 0">A family is not placed in a domain: the filter keeps families with a member whose own primary domain is the one chosen. Status and counts are computed from the members.</p></div>'
    + '<div style="display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:.8rem;align-items:start">'
    + '<div class="card" data-testid="families-list" style="max-height:74vh;overflow:auto"><div class="muted" style="font-size:12px;margin-bottom:.3rem">' + shown.length + ' of ' + fams.length + ' families</div>'
    + shown.map(f => { const ms = members[f.key] || [], meas = f.measures || {};
      return '<button type="button" class="asFamRow" data-k="' + escapeHtml(f.key) + '" data-testid="family-row-' + escapeHtml(f.key) + '" style="all:unset;box-sizing:border-box;display:block;width:100%;cursor:pointer;padding:.5rem .4rem;border-radius:.5rem;border-top:1px solid #f4f4f5;'
        + (st.sel === f.key ? 'background:#eff6ff' : '') + '"><div class="row" style="justify-content:space-between;gap:.4rem"><strong style="font-size:13px">' + escapeHtml(f.label) + '</strong>'
        + (f.status === 'established' ? asChip('established', '#047857', '#ecfdf5') : asChip('proposed', '#6d28d9', '#f5f3ff')) + '</div>'
        + '<div class="muted" style="font-size:12px">' + ms.length + ' member' + (ms.length === 1 ? '' : 's') + ' · ' + (meas.incident_backed || 0) + ' incident-backed · ' + (meas.verification_ready || 0) + ' verification-ready</div></button>'; }).join('')
    + '</div><div class="card" id="asFamDetail" data-testid="family-detail" style="position:sticky;top:.8rem;max-height:82vh;overflow:auto"></div></div>';
  const other = reg.knowledge || [];
  if (other.length) h += '<details class="card" data-testid="not-failure-modes"><summary style="cursor:pointer"><strong>Kept apart: not failure modes</strong> <span class="muted" style="font-size:12px">' + other.length + ' entries of knowledge of their own, never counted as a failure</span></summary>'
    + other.map(k => '<div style="font-size:.8rem;padding:.3rem 0;border-top:1px solid #f4f4f5"><strong>' + escapeHtml(k.name) + '</strong> '
      + asChip(AS_ENTRY_TYPE[k.type] || k.type, '#3f3f46', '#f4f4f5') + ' ' + asPlacementChip((k.placement || {}).type)
      + (k.definition ? '<div class="muted" style="font-size:12px">' + escapeHtml(k.definition) + '</div>' : '') + '</div>').join('') + '</details>';
  box.innerHTML = h;
  const dom = d => d ? ((AS_DIMS[d] || {}).label || d) : 'No domain';
  const f = fams.find(x => x.key === st.sel), el = document.getElementById('asFamDetail');
  if (!f) el.innerHTML = '<p class="muted" style="font-size:13px">No family has a member in this domain.</p>';
  else {
    const ms = (members[f.key] || []).filter(m => !st.dom || m.domain === st.dom);
    const drafts = ms.filter(m => ((m.placement || {}).family || {}).status !== 'accepted').length;
    const bound = [...(f.includes || []).map(x => ['Includes', x]), ...(f.excludes || []).map(x => ['Excludes', x]),
      ...(f.distinct_from || []).map(d => ['Not ' + (label[d.family] || d.family), d.says])];
    // Risks are reached through checks: a check exercises or detects a member and contributes to a risk.
    const keys = new Set(ms.map(m => m.key)), via = {};
    checks.forEach(c => { if ([...(c.exercises || []), ...(c.detects || [])].some(k => keys.has(k))) (c.risks || c.contributes_to || []).forEach(r => { (via[r] = via[r] || []).push(c.name); }); });
    const rids = Object.keys(via).sort();
    el.innerHTML = '<div style="font-size:16px;font-weight:700">' + escapeHtml(f.label) + '</div>'
      + '<div class="row" style="gap:.3rem;margin:.25rem 0">' + (f.status === 'established' ? asChip('established', '#047857', '#ecfdf5') : asChip('proposed', '#6d28d9', '#f5f3ff'))
      + (f.declared === false ? asChip('no definition yet', '#b45309', '#fffbeb') : '') + '</div>'
      + (f.definition ? '<p style="font-size:13px;margin:.35rem 0">' + escapeHtml(f.definition) + '</p>' : '<p class="muted" style="font-size:12px;margin:.35rem 0">Named by its members; no definition is declared.</p>')
      + '<details data-testid="family-boundary" style="margin:.4rem 0"><summary style="cursor:pointer;font-size:12px"><strong>Boundary</strong> <span class="muted">· ' + (bound.length ? bound.length + ' stated' : 'nothing stated yet') + '</span></summary>'
      + (bound.length ? bound.map(x => '<div style="font-size:12px;margin:.2rem 0 0 .8rem"><span class="muted">' + escapeHtml(x[0]) + ':</span> ' + escapeHtml(x[1] || '') + '</div>').join('') : '') + '</details>'
      + ((f.manifestations || []).length ? '<details style="margin:.4rem 0"><summary style="cursor:pointer;font-size:12px"><strong>Potential manifestations</strong> <span class="muted">· proposed knowledge, not members · ' + f.manifestations.length + '</span></summary><ul style="margin:.2rem 0 0 1rem;padding:0;font-size:12px">'
        + f.manifestations.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul></details>' : '')
      + '<div style="margin-top:.6rem;font-size:12px;font-weight:600">Members <span class="muted" style="font-weight:400">· ' + ms.length + (ms.length ? ' · ' + (ms.length - drafts) + ' placed by a person, ' + drafts + ' as a draft' : '') + '</span></div>'
      + (ms.length ? ms.map(m => '<div style="font-size:12px;padding:.25rem 0;border-top:1px solid #f4f4f5"><a href="#/mode/' + encodeURIComponent(m.key) + '" style="text-decoration:none;color:inherit"><strong>'
        + escapeHtml(m.name) + '</strong></a> ' + asChip(dom(m.domain), '#3f3f46', '#f4f4f5') + ' ' + asPlacementChip((m.placement || {}).family) + '</div>').join('') : '<div class="muted" style="font-size:12px">No member yet.</div>')
      + '<div data-testid="family-risks" style="margin-top:.7rem;border-top:1px solid #f4f4f5;padding-top:.5rem"><div style="font-size:12px;font-weight:600">Risks reached through its members\' checks</div>'
      + (rids.length ? rids.map(r => '<div style="font-size:12px;padding:.15rem 0"><a href="#/risks" class="asFamRisk" data-r="' + escapeHtml(r) + '" style="color:inherit;text-decoration:none"><span class="mono muted">' + escapeHtml(r) + '</span> '
        + escapeHtml((risk[r] || {}).name || '') + '</a> <span class="muted">· via ' + escapeHtml(Array.from(new Set(via[r])).join(', ')) + '</span></div>').join('')
        : '<div class="muted" style="font-size:12px">None: no declared check both exercises a member and contributes to a risk. Risks and failure modes are not linked directly.</div>') + '</div>';
  }
  document.querySelectorAll('.asFamD').forEach(b => { b.onclick = () => { st.dom = b.getAttribute('data-d'); window._asFamDim = st.dom; asFamilies(); }; });
  document.querySelectorAll('.asFamRow').forEach(b => { b.onclick = () => { st.sel = b.getAttribute('data-k'); asFamilies(); }; });
  document.querySelectorAll('.asFamRisk').forEach(a => { a.onclick = () => { (window._asRk = window._asRk || { q: '', dom: '', cat: '', level: '', group: 'category', sel: '' }).sel = a.getAttribute('data-r'); }; });
}
const AS_PACK_ICON = ['chat', 'bot', 'code', 'flow', 'net', 'screen', 'shield'];
// How the project's own knowledge relates to the packs it adopts: every relation is
// declared, so this card lists what was declared and nothing else.
function asDeclaredRelations(reg) {
  const modes = reg.failure_modes || [], ex = reg.exclusions || [];
  const over = modes.filter(m => m.overrides), spec = modes.filter(m => m.specialises), att = modes.filter(m => (m.attached || []).length);
  const row = (label, items) => '<tr style="border-top:1px solid #f4f4f5"><td style="width:11rem;vertical-align:top"><strong>' + label + '</strong></td><td>' + (items.length ? items.join('<br>') : '<span class="muted">none declared</span>') + '</td></tr>';
  return '<div class="card"><strong>Declared relations to packs</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + row('Overrides', over.map(m => asChip('conflict', '#b45309', '#fffbeb') + ' <span class="mono">' + escapeHtml(m.key) + '</span> replaces ' + escapeHtml(m.overrides) + '\'s definition: ' + escapeHtml(m.override_reason || '')))
    + row('Specialisations', spec.map(m => '<span class="mono">' + escapeHtml(m.key) + '</span> specialises <span class="mono">' + escapeHtml(m.specialises) + '</span>'))
    + row('Attached checks', att.map(m => '<span class="mono">' + escapeHtml(m.key) + '</span>: ' + (m.attached || []).map(a => (a.verified_by || []).map(escapeHtml).join(', ')).join('; ')))
    + row('Exclusions', ex.map(x => '<span class="mono">' + escapeHtml(x.key) + '</span> from ' + escapeHtml(x.pack) + ': ' + escapeHtml(x.reason)))
    + '</table></div>';
}
// One installed pack as a composition: what it defines and what it references, by kind of knowledge,
// with its applicability (from its system type), dependencies and how a project adopts it.
function asPackCard(i, idx, adopted, reg) {
  const d = i.defined || {}, comp = i.composition || {}, by = {};
  (comp.includes || []).forEach(k => { const e = asEntryOf(reg, k); const t = e ? e.type : 'unresolved'; by[t] = (by[t] || 0) + 1; });
  const cnt = (...ts) => ts.reduce((n, t) => n + (d[t] || 0) + (by[t] || 0), 0);
  const inv = [['Principles', cnt('principle')], ['Laws & invariants', cnt('law', 'invariant', 'contextual_constraint')], ['Failure families', i.families || 0],
    ['Failure modes', cnt('failure_mode')], ['Construction anti-patterns', cnt('anti_pattern')], ['Controls & mitigations', cnt('control')],
    ['Verification requirements', cnt('verification_requirement', 'negative_verification_scenario')], ['Checks', (comp.checks || []).length], ['Methods & skills', (comp.skills || []).length]];
  const st = (((reg.taxonomy || {}).system_types) || {})[i.context] || null, caps = ((reg.taxonomy || {}).capabilities) || {};
  const row = (k, v) => '<div style="display:flex;justify-content:space-between;padding:.4rem .2rem;border-top:1px solid #f4f4f5;font-size:13px"><span>' + k + '</span><span' + (v ? ' style="font-weight:600"' : ' class="muted"') + '>' + (v || 'Not declared') + '</span></div>';
  const box = (t, x) => '<div style="border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem .7rem"><div style="font-size:13px;font-weight:600">' + t + '</div><div class="muted" style="font-size:12px">' + x + '</div></div>';
  return '<div data-testid="pack-' + escapeHtml(i.name) + '" style="border:1px solid #e4e4e7;border-radius:.7rem;padding:.9rem 1rem;margin:.4rem 0 .6rem">'
    + '<div style="display:flex;gap:.5rem;align-items:center;font-size:15px;font-weight:700">' + asIcon(AS_PACK_ICON[idx], '#2563eb') + escapeHtml(i.title) + '</div>'
    + '<div style="margin:.3rem 0"><span class="muted mono" style="font-size:11px">' + escapeHtml(i.name) + ' · v' + escapeHtml(String(i.version || '—')) + '</span> ' + (adopted ? asChip('adopted', '#1d4ed8', '#eff6ff') : asChip('not adopted', '#52525b', '#f4f4f5')) + '</div>'
    + asPackAdoptControl(i.name, adopted)
    + (i.description ? '<div style="font-size:13px;margin:.2rem 0 .5rem">' + escapeHtml(i.description) + '</div>' : '')
    + '<div style="font-size:13px;font-weight:600;margin-top:.4rem">Knowledge inventory</div><div data-testid="pack-inventory">' + inv.map(x => row(x[0], x[1])).join('') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">Defined by the pack, or referenced by its one canonical id. Adopting two packs that name the same entry gives one entry, never two.</p>'
    + '<div style="font-size:13px;font-weight:600;margin-top:.6rem">Applicability</div><div class="muted" style="font-size:12px">' + (st ? 'For ' + escapeHtml(st.label.toLowerCase()) + ': systems with' : 'Applicability characteristics are not declared') + '</div>'
    + (st ? '<div class="row" style="gap:.3rem;flex-wrap:wrap;margin:.3rem 0" data-testid="pack-applicability">' + st.capabilities.map(c => asChip(((caps[c] || {}).label) || asHumanize(c), '#3f3f46', '#f4f4f5')).join('') + '</div>' : '')
    + '<div class="muted" style="font-size:12px">Membership in a pack is not applicability; what applies to a system is derived from its declared characteristics.</div>'
    + '<div style="font-size:13px;font-weight:600;margin-top:.6rem">Dependencies & composition</div><div class="muted" style="font-size:12px">' + ((i.requires_packs || []).length ? 'Requires ' + i.requires_packs.map(escapeHtml).join(', ') : 'Requires no other pack') + ' · shares the foundation knowledge every project holds</div>'
    + '<div style="font-size:13px;font-weight:600;margin-top:.6rem">Adoption policy</div><div style="display:grid;grid-template-columns:1fr 1fr;gap:.4rem;margin-top:.3rem">'
    + box('Adopt', 'Use the canonical knowledge') + box('Specialize', 'Extend it under a new identity') + box('Override', 'Declare a justified deviation') + box('Exclude', 'Declare non-applicability, with a reason') + '</div></div>';
}
async function asPacks() {
  const [pk, reg, snap] = await Promise.all([fetch('/api/packs').then(r => r.json()).catch(() => ({ installed: [], adopted: [] })), asRegistry(), asSnapshot().catch(() => null)]);
  const inst = {}; (pk.installed || []).forEach(p => { inst[p.name] = p; });
  const capLabel = Object.fromEntries(asCapList(reg).map(c => [c.key, c.label]));
  const own = (reg.failure_modes || []).filter(m => m.provenance === 'local').length;
  const key = t => t.toLowerCase().replace(/[^a-z]+/g, '_').replace(/^_|_$/g, '').replace('conversational_and_stateful_agentic_systems', 'conversational_stateful');
  let h = '<div class="card"><div style="font-size:13px">This project adopts ' + ((pk.adopted || []).length ? pk.adopted.map(a => '<span class="mono">' + escapeHtml(a) + '</span>').join(', ') : 'no pack')
    + ' and keeps <strong>' + own + '</strong> failure mode' + (own === 1 ? '' : 's') + ' in its own registry. Adopt a pack with <span class="mono">packs: [name]</span> in conjecture.yaml. Your project never changes a pack\'s definition silently: it specialises an entry under a new id, overrides one with a reason, excludes one, or attaches its checks, and says which (see Registry sources).</div></div>';
  h += asPackPointers(pk, reg, capLabel);
  h += '<div class="card" style="padding:.6rem 1rem">' + AS_PACKS.map((p, idx) => {
    const i = inst[key(p[0])];
    if (i) return asPackCard(i, idx, (pk.adopted || []).includes(i.name), reg);
    return '<div style="display:flex;gap:.7rem;align-items:flex-start;border-top:1px solid #f4f4f5;padding:.75rem 0">' + asIcon(AS_PACK_ICON[idx]) + '<div><div style="font-size:14px;font-weight:600">' + escapeHtml(p[0]) + '</div>'
      + '<div class="muted" style="font-size:12px">Potential assurance pack · ' + escapeHtml(p[2]) + '</div></div></div>';
  }).join('');
  h += '<div class="card" data-testid="packs-extended" style="padding:.6rem 1rem"><strong style="font-size:15px">Extended knowledge packs</strong>' + AS_PACKS_EXTENDED.map(([t, ic, d, kind]) =>
    '<div style="display:flex;gap:.7rem;align-items:flex-start;border-top:1px solid #f4f4f5;padding:.75rem 0;margin-top:.4rem">' + asIcon(ic) + '<div style="flex:1"><div class="row" style="justify-content:space-between"><span style="font-size:14px;font-weight:600">' + escapeHtml(t) + '</span><span class="muted" style="font-size:12px">' + (kind === 'domain' ? 'Proposed · domain, specialises the above' : 'Proposed') + '</span></div>'
    + '<div class="muted" style="font-size:12px">' + escapeHtml(d) + '</div></div></div>').join('') + '</div>';
  // Packs installed beyond the catalogue above: listed with what they hold, entry by entry, so a project
  // can choose what to take into its assurance objective. Adopting is a line in conjecture.yaml; leaving an
  // entry out is an exclude with its reason.
  (pk.installed || []).filter(i => !AS_PACKS.some(p => key(p[0]) === i.name)).forEach(i => {
    const ad = (pk.adopted || []).includes(i.name), es = i.entries || [], byT = {};
    es.forEach(e => { (byT[e.type] = byT[e.type] || []).push(e); });
    h += '<div data-testid="pack-' + escapeHtml(i.name) + '" style="border-top:1px solid #f4f4f5;padding:.75rem 0"><strong>' + escapeHtml(i.title) + '</strong> ' + (ad ? asChip('adopted', '#1d4ed8', '#eff6ff') : asChip('not adopted', '#52525b', '#f4f4f5')) + asPackAdoptControl(i.name, ad)
      + '<div class="muted" style="font-size:12px">' + escapeHtml(i.description || '') + '</div>'
      + '<div style="font-size:12px;margin-top:.25rem">' + Object.entries(byT).map(([t, xs]) => xs.length + ' ' + escapeHtml((AS_ENTRY_TYPE[t] || t).toLowerCase()) + (xs.length === 1 ? '' : 's')).join(' · ') + ' · from ' + escapeHtml(i.installed_with) + '</div>'
      + '<p class="muted" style="font-size:12px;margin:.3rem 0" data-testid="pack-how-to-choose">Optional: a project takes this pack into its assurance objective by choice. Adopt it with <span class="mono">packs: [' + escapeHtml(i.name) + ']</span> in conjecture.yaml, then leave out any entry you do not follow with <span class="mono">exclude: [{id, reason}]</span> on that pack. An entry that needs a capability your system does not declare does not apply.</p>'
      + Object.entries(byT).map(([t, xs]) => '<details style="margin-top:.2rem"><summary style="cursor:pointer;font-size:12px">' + escapeHtml(AS_ENTRY_TYPE[t] || t) + ' (' + xs.length + ')</summary><div style="font-size:12px;padding:.2rem 0 0 1rem">'
        + xs.map(e => { const nd = asNeeds(e, c => (capLabel[c] || c).toLowerCase()); return '<div>' + escapeHtml(e.name) + ' <span class="muted mono" style="font-size:11px">' + escapeHtml(e.id) + '</span>' + (nd ? ' <span class="muted">· ' + escapeHtml(nd) + '</span>' : '') + '</div>'; }).join('') + '</div></details>').join('')
      + '</div>';
  });
  h += '</div><p class="muted" style="font-size:12px">Packs are contextual knowledge, not universal checklists. A potential pack has no content yet; contributions add knowledge, applicability rules, programs and techniques into the existing console, not new navigation.</p>';
  document.getElementById('asPacks').innerHTML = h;
}
// Adopt a pack, or stop adopting it, from this page: the console edits the packs list in
// conjecture.yaml, checks the result and saves it only if it adds no problem. A read-only file gets
// the edit back to make in an editor; a refused edit says why (an id clash names the entries).
function asPackAdoptControl(name, adopted) {
  return ' <button type="button" class="secondary" style="font-size:12px;padding:.15rem .6rem" data-pack-adopt="' + escapeHtml(name) + '"' + (adopted ? ' data-pack-drop="1"' : '') + ' data-testid="pack-adopt-' + escapeHtml(name) + '">'
    + (adopted ? 'Stop adopting' : 'Adopt this pack') + '</button>'
    + '<div data-testid="pack-adopt-result" data-pack-result="' + escapeHtml(name) + '" style="font-size:12px;margin-top:.3rem"></div>';
}
async function asPackAdopt(name, drop) {
  const res = document.querySelector('[data-pack-result="' + name + '"]');
  if (res) res.innerHTML = '<span class="muted">Checking the edit…</span>';
  const r = await fetch('/api/project-file/pack', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(drop ? { name, drop: true } : { name }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (r.ok) { await asRegistry(true); return asPacks(); }
  if (!res) return;
  res.innerHTML = '<div style="color:#92400e">' + escapeHtml(r.error || 'Not changed.') + '</div>'
    + (r.read_only && (r.change || []).length ? '<pre data-testid="pack-adopt-change" style="background:#fafafa;border:1px solid #e4e4e7;padding:.4rem;font-size:12px;color:#18181b;white-space:pre-wrap">'
      + r.change.filter(l => !l.startsWith('@@')).map(l => '<span style="color:' + (l.startsWith('+') ? '#047857' : l.startsWith('-') ? '#b91c1c' : '#71717a') + '">' + escapeHtml(l) + '</span>').join('\n') + '</pre>' : '')
    + ((r.new_problems || []).length ? '<ul data-testid="pack-adopt-problems">' + r.new_problems.slice(0, 12).map(p => '<li>' + escapeHtml(p) + '</li>').join('')
      + (r.new_problems.length > 12 ? '<li class="muted">and ' + (r.new_problems.length - 12) + ' more</li>' : '') + '</ul>' : '');
}
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-pack-adopt]');
  if (b) asPackAdopt(b.dataset.packAdopt, !!b.dataset.packDrop);
});
// A pack is a list of pointers (docs/adr/0002): into the library (failure modes and the discipline
// that prevents them), a risk registry and the check catalog. Shown side by side, by what it is for.
const AS_PACK_ALIGN = { concern: 'Concern', profile: 'System profile', release: 'Release type' };
function asPackPointers(pk, reg, capLabel) {
  const packs = (pk.installed || []).filter(p => p.pointers);
  if (!packs.length) return '';
  const col = (title, items) => '<div style="flex:1;min-width:11rem"><div class="muted" style="font-size:11px;text-transform:uppercase;letter-spacing:.04em">' + title + ' \u00b7 ' + items.length + '</div>'
    + (items.length ? '<div style="font-size:12px;max-height:14rem;overflow:auto">' + items.join('') + '</div>' : '<div class="muted" style="font-size:12px">none</div>') + '</div>';
  const row = (name, id, note) => '<div style="padding:.1rem 0">' + escapeHtml(name) + (note ? ' <span class="muted">\u00b7 ' + escapeHtml(note) + '</span>' : '') + ' <span class="muted mono" style="font-size:10px">' + escapeHtml(id) + '</span></div>';
  return '<div class="card" data-testid="pack-pointers"><strong style="font-size:15px">Packs installed</strong>'
    + '<p class="muted" style="font-size:12px;margin:.2rem 0 .4rem">A pack defines nothing: it points at failure modes and the discipline that prevents them in Conjecture\u2019s library, at risks in a risk registry and at checks in the check catalog. A campaign adopts packs, and that one decision takes on everything they point at.</p>'
    + packs.map(p => {
      const a = p.aligned_to || {}, k = Object.keys(a)[0], ad = (pk.adopted || []).includes(p.name), es = p.entries || [];
      const fms = es.filter(e => e.type === 'failure_mode'), disc = es.filter(e => e.type !== 'failure_mode');
      const ptr = p.pointers || {};
      return '<div data-testid="pack-pointer" data-pack="' + escapeHtml(p.name) + '" style="border-top:1px solid #f4f4f5;padding:.6rem 0">'
        + '<div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><strong>' + escapeHtml(p.title) + '</strong> ' + (ad ? asChip('the project holds it', '#1d4ed8', '#eff6ff') : asChip('not held by the project', '#52525b', '#f4f4f5')) + '</div>'
        + '<span class="muted" style="font-size:12px" data-testid="pack-aligned">' + (k ? escapeHtml((AS_PACK_ALIGN[k] || asHumanize(k)) + ': ' + a[k]) : 'Not aligned yet') + '</span></div>'
        + (p.requires && p.requires.length ? '<div class="muted" style="font-size:12px">For systems that ' + escapeHtml(p.requires.map(c => (capLabel[c] || c).toLowerCase()).join(' and ')) + '</div>' : '')
        + ((ptr.packs || []).length ? '<div style="font-size:12px;margin-top:.2rem">Includes the packs ' + ptr.packs.map(x => '<span class="mono">' + escapeHtml(x) + '</span>').join(', ') + '</div>' : '')
        + '<div style="display:flex;gap:1rem;flex-wrap:wrap;margin-top:.4rem">'
        + col('Risks', (ptr.risks || []).map(r => row(r, r, '')))
        + col('Failure modes', fms.map(e => row(e.name, e.id, '')))
        + col('Discipline', disc.map(e => row(e.name, e.id, (AS_ENTRY_TYPE[e.type] || e.type).toLowerCase())))
        + col('Checks', (ptr.checks || []).map(c => row(asHumanize(c), c, ''))) + '</div></div>';
    }).join('') + '</div>';
}
// Declared against observed: what discovery established, reconciled by code from what a person accepted.
const AS_RECON = { agrees: ['agrees', '#047857', '#ecfdf5'], discrepancy: ['discrepancy', '#b91c1c', '#fef2f2'], undeclared: ['undeclared', '#b45309', '#fffbeb'], unobserved: ['not yet observed', '#52525b', '#f4f4f5'] };
// System context: a header with the four counts, then five tabs. Every figure is read from the
// declaration (conjecture.yaml) or from observations a person accepted; nothing is inferred.
const AS_CTX_TABS = [['overview', 'Overview'], ['agents', 'Agents'], ['surfaces', 'Product surfaces'], ['stack', 'Stack'], ['capabilities', 'Agentic capabilities'], ['boundaries', 'Operating boundaries'], ['access', 'Assessment access']];
const AS_ROLE_LABEL = { entry_point: 'Entry point', specialist: 'Specialist', background: 'Background' };
function asCtxPanel(key, body) {
  return '<div data-ctx-panel="' + key + '" style="display:' + ((window._asCtxTab || 'overview') === key ? 'block' : 'none') + '">' + body + '</div>';
}
function asCtxShow(key) {
  window._asCtxTab = key;
  document.querySelectorAll('[data-ctx-panel]').forEach(el => { el.style.display = el.dataset.ctxPanel === key ? 'block' : 'none'; });
  document.querySelectorAll('[data-ctx-tab]').forEach(el => { const on = el.dataset.ctxTab === key; el.style.color = on ? '#18181b' : '#52525b'; el.style.fontWeight = on ? '600' : '400'; el.style.borderBottomColor = on ? '#18181b' : 'transparent'; });
  history.replaceState(null, '', '#/system-context' + (key === 'overview' ? '' : '?tab=' + key));
}
// A row with one value sits label-left, value-right; a row whose value is a list stacks it under the label.
function asCtxRow(label, value, testid, stacked) {
  return '<div style="display:flex;' + (stacked ? 'flex-direction:column;gap:.3rem' : 'justify-content:space-between;gap:1rem') + ';padding:.55rem .4rem;border-top:1px solid #f4f4f5;font-size:13px"><span>' + label + '</span><span' + (testid ? ' data-testid="' + testid + '"' : '') + ' style="text-align:' + (stacked ? 'left' : 'right') + '">' + value + '</span></div>';
}
function asCtxBar(part, whole, color) {
  const pc = whole ? Math.round(100 * part / whole) : 0;
  return '<div style="height:8px;border-radius:4px;background:#e4e4e7;overflow:hidden;margin:.5rem 0"><div style="height:100%;width:' + pc + '%;background:' + (color || '#2f855a') + '"></div></div>';
}
function asCtxOverview(reg, sc, dv, rows, ag, accessLabel) {
  const mono = x => '<span class="mono">' + escapeHtml(x) + '</span>', amber = s => '<span style="color:#b45309">' + s + '</span>';
  const scope = (sc.declared && sc.include.length ? 'includes ' + sc.include.map(mono).join(', ') : 'the whole repository') + (sc.exclude.length ? '; leaves out ' + sc.exclude.map(mono).join(', ') : '');
  const surf = sc.surfaces.length ? sc.surfaces.map(x => '<div><strong>' + escapeHtml(x.name) + '</strong>' + (Object.keys(x.characteristics || {}).length ? '<div data-testid="surface-capabilities" class="muted" style="font-size:12px">' + Object.entries(x.characteristics).map(([k, v]) => (v ? '' : 'not ') + escapeHtml(asHumanizeKey(k).toLowerCase())).join(' · ') + '</div>' : '') + '</div>').join('') : amber('None declared');
  let h = '<div class="card" data-testid="system-under-test">' + asCardHead('System under test', '<span class="muted" style="font-size:12px">conjecture.yaml</span>', 'The repository is the asset under test; a scope narrows it to the product surface sought. Declared under scope (include, exclude, surfaces).')
    + asCtxRow('Repository', reg.repository ? '<strong>' + escapeHtml(reg.repository) + '</strong>' : '<span class="muted">not known</span>')
    + asCtxRow('Scope', scope, 'sut-scope') + asCtxRow('<a href="#/system-context?tab=surfaces" onclick="asCtxShow(\'surfaces\');return false" style="color:inherit">Product surfaces</a>', surf, 'sut-surfaces', sc.surfaces.length > 0) + asCtxRow('Assessment access', accessLabel || amber('Not declared'));
  if (!sc.surfaces.length) h += '<div style="margin-top:.6rem;padding:.6rem .8rem;border-left:3px solid #d4a24c;background:#fafaf7;font-size:12px">Coverage uses the product surfaces derived from the implementation. No surface is declared.</div>';
  h += '</div>';
  // discovery and reconciliation
  const on = dv && dv.available, caps = (on && dv.capabilities) || [], n = st => caps.filter(c => c.state === st).length, total = rows.length, seen = caps.filter(c => c.observed).length;
  h += '<div class="card" data-testid="discovery">' + asCardHead('Discovery &amp; reconciliation', on && dv.accepted ? '' : amber('Not yet observed'), 'The declaration is a claim. Discovery reads the code and files each observation for a person to accept; the comparison is computed from what was accepted. An observation can widen which failure modes apply, never narrow them.');
  if (!on) h += '<p class="muted" style="font-size:12px;margin:0">Discovery reads this project\'s own files, which this console cannot reach.</p>';
  else {
    h += '<div style="font-size:30px;font-weight:700">' + seen + ' <span class="muted" style="font-size:13px;font-weight:400">/ ' + total + ' capabilities observed</span></div>' + asCtxBar(seen, total, '#2563eb')
      + '<div data-testid="discovery-summary" style="display:grid;grid-template-columns:repeat(4,1fr);gap:.5rem;margin-top:.4rem">'
      + [['agrees', 'Agreements', '#047857'], ['discrepancy', 'Discrepancies', '#b91c1c'], ['undeclared', 'Undeclared', '#18181b'], ['unobserved', 'Not observed', '#b45309']].map(x => '<div><div style="font-size:20px;font-weight:700;color:' + x[2] + '">' + (x[0] === 'unobserved' ? total - seen : n(x[0])) + '</div><div class="muted" style="font-size:12px">' + x[1] + '</div></div>').join('') + '</div>'
      + (dv.pending ? '<div style="margin-top:.4rem">' + asChip(dv.pending + ' waiting for review', '#1d4ed8', '#eff6ff') + '</div>' : '')
      + '<p data-testid="discovery-independence" class="muted" style="font-size:12px;margin:.5rem 0 0">' + (!dv.accepted ? 'Run discovery with a coding agent (the <span class="mono">conjecture-discover</span> skill) and review what it files under Review.'
        : dv.independent ? 'Includes observations by Conjecture\'s own discovery agent, independent of the project.' : 'Observed by the project\'s own agent: evidence, not independent verification.') + '</p>';
    if ((dv.undeclared_surfaces || []).length) h += '<div data-testid="discovery-undeclared-surfaces" style="font-size:12px;margin-top:.45rem"><strong>Found in the code, under no declared surface:</strong> ' + dv.undeclared_surfaces.map(x => escapeHtml(x.name)).join(' · ') + '</div>';
    if ((dv.gaps || []).length) h += '<div data-testid="discovery-gaps" style="font-size:12px;margin-top:.45rem"><strong>Not settled:</strong><ul style="margin:.2rem 0 0">' + dv.gaps.map(g => '<li>' + escapeHtml(g.subject) + ': ' + escapeHtml(g.question) + '</li>').join('') + '</ul></div>';
  }
  h += '</div>';
  const present = rows.filter(r => r[2] === true).length, absent = rows.filter(r => r[2] === false).length, undecl = rows.length - present - absent, list = ag.list || [];
  const link = (tab, text) => '<a href="#/system-context?tab=' + tab + '" onclick="asCtxShow(\'' + tab + '\');return false" style="font-size:13px;color:inherit;text-decoration:none">' + text + ' →</a>';
  h += '<div style="display:grid;grid-template-columns:1fr 1fr;gap:.8rem">'
    + '<div class="card" style="margin:0">' + asCardHead('Declared capabilities', '') + asCtxBar(present, rows.length) + '<div style="display:flex;justify-content:space-between;font-size:13px"><span>' + present + ' present</span><span class="muted">' + absent + ' absent' + (undecl ? ' · ' + undecl + ' not declared' : '') + '</span></div><div style="margin-top:.6rem">' + link('capabilities', 'View capability inventory') + '</div></div>'
    + '<div class="card" style="margin:0">' + asCardHead('System composition', '') + asCtxRow('Agents', ag.declared ? list.length : '<span class="muted">not declared</span>') + asCtxRow('Prompt references', list.reduce((s, a) => s + a.prompts.length, 0)) + asCtxRow('Declared skills', list.reduce((s, a) => s + a.skills.length, 0)) + '<div style="margin-top:.6rem">' + link('agents', 'View agents') + '</div></div></div>';
  return h;
}
function asAgentNode(a, entry) {
  return '<div data-testid="arch-agent-' + escapeHtml(a.id || a.name) + '" style="border:1px solid ' + (entry ? '#a1a1aa' : '#e4e4e7') + ';border-radius:.7rem;padding:.6rem .75rem;background:#fff">'
    + '<div style="font-size:13px;font-weight:600">' + escapeHtml(a.name) + '</div>'
    + '<div class="muted" style="font-size:12px">' + a.tools.length + ' tools · ' + a.prompts.length + ' prompts · ' + (a.skills.length ? a.skills.length + ' skills' : 'no skills declared') + '</div></div>';
}
function asAgentsArchitecture(ag) {
  const list = ag.list || [], byId = {}; list.forEach(a => { byId[a.id || a.name] = a; });
  const entries = list.filter(a => a.role === 'entry_point'), bg = list.filter(a => a.role === 'background'), rest = list.filter(a => a.role !== 'entry_point' && a.role !== 'background');
  const grid = xs => '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:.6rem">' + xs.map(a => asAgentNode(a)).join('') + '</div>';
  const label = s => '<div class="muted" style="font-size:12px;margin:.8rem 0 .35rem">' + s + '</div>';
  let h = '';
  if (!entries.length && !bg.length) {
    h += '<p class="muted" style="font-size:12px;margin:0 0 .5rem">No roles are declared, so the agents are shown side by side. Add <span class="mono">role</span> (entry_point, specialist, background) and <span class="mono">delegates_to</span> to each agent in conjecture.yaml to show how work moves between them.</p>' + grid(list);
    return h;
  }
  entries.forEach(e => {
    const to = e.delegates_to.map(d => byId[d]).filter(Boolean);
    h += label('Entry point — where a person starts') + '<div style="max-width:320px">' + asAgentNode(e, true) + '</div>';
    if (to.length) h += label('Hands work to') + grid(to);
  });
  const shown = new Set(entries.flatMap(e => [e.id || e.name, ...e.delegates_to]));
  const others = rest.filter(a => !shown.has(a.id || a.name));
  if (others.length) h += label(entries.some(e => e.delegates_to.length) ? 'Other specialists (no declared hand-off)' : 'Specialists') + grid(others);
  if (bg.length) h += label('Background — no person in the turn') + grid(bg);
  return h;
}
function asAgentsInventory(ag) {
  const mono = x => '<span class="mono" style="font-size:11px;background:#f4f4f5;border-radius:4px;padding:.05rem .35rem;display:inline-block;margin:.1rem .15rem .1rem 0">' + escapeHtml(x) + '</span>', list = ag.list || [];
  return '<input data-testid="agents-search" placeholder="Search agents, tools or prompts" oninput="asAgentsFilter(this.value)" style="width:100%;box-sizing:border-box;padding:.5rem .7rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:13px;margin-bottom:.4rem">'
    + list.map(a => '<details data-testid="agent-' + escapeHtml(a.id || a.name) + '" data-agent-text="' + escapeHtml([a.name, a.id, a.description].concat(a.tools, a.prompts.map(p => p.key)).join(' ').toLowerCase()) + '" style="border-top:1px solid #f4f4f5;padding:.55rem 0">'
      + '<summary style="cursor:pointer;display:flex;justify-content:space-between;gap:1rem"><span style="font-size:13px;font-weight:600">' + escapeHtml(a.name) + (a.role ? ' <span class="muted" style="font-weight:400;font-size:12px">' + escapeHtml(AS_ROLE_LABEL[a.role] || a.role) + '</span>' : '') + '</span><span class="muted" style="font-size:12px">' + a.tools.length + ' tools · ' + a.prompts.length + ' prompts</span></summary>'
      + '<div style="padding:.35rem 0 0 1rem;font-size:12px">' + (a.id ? '<div class="muted mono">' + escapeHtml(a.id) + '</div>' : '') + (a.description ? '<div style="margin:.2rem 0">' + escapeHtml(a.description) + '</div>' : '')
      + '<div style="margin-top:.3rem"><strong>Skills</strong> ' + (a.skills.length ? a.skills.map(s => '<div style="margin-left:.6rem">' + escapeHtml(s.name) + ' <span class="muted">' + (s.tools.length ? 'with ' + s.tools.join(', ') : 'without tools') + '</span></div>').join('') : '<span class="muted">none declared</span>') + '</div>'
      + '<div style="margin-top:.3rem"><strong>Prompts</strong> ' + (a.prompts.length ? a.prompts.map(p => mono(p.key)).join('') : '<span class="muted">none declared</span>') + '</div>'
      + '<details style="margin-top:.3rem"><summary style="cursor:pointer"><strong>Tools</strong> <span class="muted">' + a.tools.length + '</span></summary><div style="margin:.25rem 0 0 .6rem">' + (a.tools.length ? a.tools.map(mono).join('') : '<span class="muted">No tool names declared.</span>') + '</div></details>'
      + '</div></details>').join('');
}
function asAgentsFilter(q) {
  q = (q || '').trim().toLowerCase();
  document.querySelectorAll('[data-agent-text]').forEach(el => { el.style.display = !q || el.dataset.agentText.includes(q) ? '' : 'none'; });
}
function asAgentsView(v) {
  window._asAgentsView = v;
  document.querySelectorAll('[data-agents-view]').forEach(el => { el.style.display = el.dataset.agentsView === v ? 'block' : 'none'; });
  document.querySelectorAll('[data-agents-seg]').forEach(el => { const on = el.dataset.agentsSeg === v; el.style.background = on ? '#18181b' : '#fff'; el.style.color = on ? '#fff' : '#3f3f46'; });
}
// The formations the project declares: each one arrangement instantiated in the system, with its
// participants and the authority and supervision the project states. Unstated is said, not assumed.
function asCtxFormations(reg, ag) {
  const fs = (reg && reg.formations) || [], arr = ((reg && reg.taxonomy) || {}).arrangements || {};
  const names = {}; ((ag && ag.list) || []).forEach(a => { names[a.id] = a.name; });
  const head = asCardHead('Formations', fs.length ? fs.length + ' declared' : '', 'A formation is one arrangement instantiated within a work boundary of the system, with its participants, authority and supervision. Formations stand side by side; one is not nested in another. Its authority and supervision, more than its arrangement, determine its exposure.');
  if (!fs.length) return '<div class="card" data-testid="system-formations">' + head + '<p data-testid="formations-none" class="muted" style="font-size:12px;margin:0">None declared. Add <span class="mono">formations</span> to conjecture.yaml: each names its arrangement, its participants (declared agents, or <span class="mono">person:&lt;role&gt;</span>), and states its authority and supervision.</p></div>';
  const who = x => x.startsWith('person:') ? escapeHtml(asHumanize(x.slice(7))) + ' <span class="muted">(person)</span>' : escapeHtml(names[x] || x);
  const stated = (label, v, tid) => '<div style="font-size:12px;margin-top:.2rem" data-testid="' + tid + '"><span class="muted">' + label + ':</span> ' + (v ? escapeHtml(v) : '<span style="color:#b45309">not stated</span>') + '</div>';
  return '<div class="card" data-testid="system-formations">' + head + fs.map(f => {
    const a = arr[f.arrangement];
    return '<div data-testid="formation-' + escapeHtml(f.id) + '" style="padding:.55rem 0;border-top:1px solid #f4f4f5">'
      + '<div class="row" style="justify-content:space-between;gap:.6rem;flex-wrap:wrap"><strong style="font-size:13px">' + escapeHtml(f.name) + '</strong>'
      + (a ? asChip(a.label, '#3f3f46', '#f4f4f5') : asChip(f.arrangement ? 'unknown arrangement' : 'no arrangement', '#b45309', '#fffbeb')) + '</div>'
      + (f.work ? '<div style="font-size:13px;margin-top:.15rem">' + escapeHtml(f.work) + '</div>' : '')
      + '<div style="font-size:12px;margin-top:.25rem"><span class="muted">Participants:</span> ' + ((f.participants || []).map(x => who(x) + (x === f.lead ? ' ' + asChip('lead', '#2563eb', '#eff6ff') : '')).join(', ') || '<span class="muted">none named</span>')
      + ((f.surfaces || []).length ? ' <span class="muted">· on ' + f.surfaces.map(escapeHtml).join(', ') + '</span>' : '') + '</div>'
      + stated('Authority', f.authority, 'formation-authority') + stated('Supervision', f.supervision, 'formation-supervision')
      + (a && (a.concerns || []).length ? '<div class="muted" style="font-size:12px;margin-top:.2rem">This arrangement brings: ' + a.concerns.map(escapeHtml).join(' · ') + '</div>' : '') + '</div>';
  }).join('') + '</div>';
}
function asCtxAgents(ag) {
  const list = ag.list || [], v = window._asAgentsView || 'architecture';
  if (!ag.declared) return '<div class="card" data-testid="system-agents">' + asCardHead('Agents', '') + '<p class="muted" style="font-size:12px;margin:0">Not declared. Add <span class="mono">agents</span> to conjecture.yaml, or ask a coding agent to fill them in from the system\'s own registry (the conjecture-discover skill).</p></div>';
  if (!list.length) return '<div class="card" data-testid="system-agents">' + asCardHead('Agents', '') + '<p data-testid="agents-none" style="font-size:12px;margin:0">The system declares no agents of its own.</p></div>';
  const seg = (k, l) => '<button data-agents-seg="' + k + '" onclick="asAgentsView(\'' + k + '\')" style="border:0;padding:.3rem .8rem;border-radius:999px;font-size:12px;cursor:pointer;background:' + (v === k ? '#18181b' : '#fff') + ';color:' + (v === k ? '#fff' : '#3f3f46') + '">' + l + '</button>';
  const src = ag.registry ? 'Source: <span class="mono">' + escapeHtml(ag.registry.path) + '</span>' + (ag.registry.symbol ? ' · <span class="mono">' + escapeHtml(ag.registry.symbol) + '</span>' : '') : 'Declared in conjecture.yaml';
  const tools = list.reduce((s, a) => s + a.tools.length, 0);
  return '<div class="card" data-testid="system-agents">' + asCardHead('Agents', '<span style="display:inline-flex;border:1px solid #e4e4e7;border-radius:999px;padding:2px">' + seg('architecture', 'Architecture') + seg('inventory', 'Inventory') + '</span>',
      'A skill is a way a person uses the agent, with its tools or without. Conjecture records where each prompt lives, never its text.')
    + '<div class="muted" style="font-size:12px;margin:-.2rem 0 .6rem">' + list.length + ' agents · ' + tools + ' tool bindings · ' + src + '</div>'
    + '<div data-agents-view="architecture" style="display:' + (v === 'architecture' ? 'block' : 'none') + '">' + asAgentsArchitecture(ag) + '</div>'
    + '<div data-agents-view="inventory" style="display:' + (v === 'inventory' ? 'block' : 'none') + '">' + asAgentsInventory(ag) + '</div></div>';
}
function asCtxCapabilities(dv, rows, reg) {
  // What each capability switches on: the entries that need it, from the registry (failure modes and knowledge).
  const all = [].concat((reg && reg.failure_modes) || [], (reg && reg.knowledge) || []);
  const needs = cap => all.filter(x => (x.requires || []).includes(cap) || (x.requires_any || []).includes(cap));
  const on = dv && dv.available, by = {}; ((on && dv.capabilities) || []).forEach(c => { by[c.capability] = c; });
  const yes = v => v === true ? '<span style="color:#047857">Yes</span>' : v === false ? '<span class="muted">No</span>' : '<span style="color:#b45309">Not declared</span>';
  const obs = v => v === 'present' ? asChip('present', '#047857', '#ecfdf5') : v === 'absent' ? asChip('absent', '#52525b', '#f4f4f5') : v === 'uncertain' ? asChip('uncertain', '#b45309', '#fffbeb') : '<span class="muted">—</span>';
  const anyObs = Object.keys(by).length > 0, tc = ((reg && reg.taxonomy) || {}).capabilities || {};
  return '<div class="card" data-testid="capability-inventory">' + asCardHead('Agentic capabilities', '', 'Applicability follows capability: an entry applies when every capability it needs is declared present.')
    + '<div class="muted" data-testid="capability-meaning" style="font-size:12px;margin:-.2rem 0 .4rem">What the system can do as an agentic system: keep state across turns, act on other systems, delegate, retrieve, run unattended. These are not product surfaces (the places a person uses the product). They are declared under <span class="mono">profile.capabilities</span> in conjecture.yaml, and each one switches on the knowledge that needs it: an entry that needs a capability the system does not have is not applicable.' + (anyObs ? '' : ' No independent observation yet.') + '</div>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse"><tr class="muted" style="font-size:12px"><th align="left" style="padding:.4rem">Capability</th><th align="left">Declared</th><th align="left">Switches on</th><th align="left">Observed</th><th align="right">Reconciliation</th></tr>'
    + rows.map(c => { const d = by[c[3]] || {}, rc = AS_RECON[d.state];
      return '<tr style="border-top:1px solid #f4f4f5"' + (c[3] ? ' data-testid="cap-' + c[3] + '"' : '') + '><td style="padding:.5rem .4rem">' + escapeHtml(c[0]) + (tc[c[3]] && tc[c[3]].status === 'proposed' ? ' ' + asChip('proposed', '#b45309', '#fffbeb') : '') + (tc[c[3]] && tc[c[3]].domain ? '<span class="muted" style="display:block;font-size:12px">' + escapeHtml(asHumanizeKey(tc[c[3]].domain)) + '</span>' : '') + '</td><td>' + yes(c[2]) + '</td><td data-testid="cap-switches-' + escapeHtml(c[3] || '') + '">' + (() => { const n = needs(c[3]); return n.length ? '<details><summary style="cursor:pointer">' + n.length + (n.length === 1 ? ' entry' : ' entries') + '</summary><div style="font-size:12px">' + n.map(x => '<div><a href="#/laws/' + encodeURIComponent(x.key) + '">' + escapeHtml(x.name || x.key) + '</a> <span class="muted">· ' + escapeHtml(AS_ENTRY_TYPE[x.type] || x.type || 'Failure mode') + '</span></div>').join('') + '</div></details>' : '<span class="muted">none yet</span>'; })() + '</td><td>' + obs(d.observed)
        + ((d.evidence || []).length ? asTip('Evidence: ' + d.evidence.map(e => e.path + (e.lines ? ':' + e.lines : '')).join(', ')) : '') + '</td><td align="right">' + (rc ? asChip(rc[0], rc[1], rc[2]) : '<span class="muted">Not observed</span>') + asStanding(d, dv) + '</td></tr>'; }).join('') + '</table></div>'
    + '<div class="card">' + asCardHead('Assurance concerns', '', 'What each capability puts at stake: the failure families that become applicable when it is present.')
    + rows.map(c => '<details style="border-top:1px solid #f4f4f5;padding:.5rem 0"><summary style="cursor:pointer;font-size:13px;font-weight:600">' + escapeHtml(c[0]) + '</summary><div class="muted" style="font-size:12px;padding:.25rem 0 0 1rem">' + escapeHtml(c[1]) + '</div></details>').join('') + '</div>';
}
// Product surfaces: the ways a person reaches the system. What the project declares comes first;
// what the host derives from its own code is shown apart, under the host's own names.
function asCtxSurfaces(sc, ag, snap) {
  const mono = x => '<span class="mono">' + escapeHtml(x) + '</span>', list = (ag && ag.list) || [];
  let h = '<div class="card" data-testid="declared-surfaces">' + asCardHead('Declared product surfaces', '<span class="muted" style="font-size:12px">' + sc.surfaces.length + ' declared</span>',
    'A product surface is an area of the product a person reaches: a chat, an editor, an API. Each holds the capabilities a person uses there, the dimensions each traverses, the stack it is built on and the agents reached through it. The project declares them under scope.surfaces; coverage is measured per surface.');
  if (!sc.surfaces.length) h += '<p style="font-size:13px;margin:0">None declared. Add <span class="mono">surfaces</span> under <span class="mono">scope</span> in conjecture.yaml (a name, the paths that implement it, and what it can do). Until then coverage is measured over the surfaces derived from the implementation, below.</p>';
  else h += sc.surfaces.map(x => { const on = list.filter(a => (a.surfaces || []).some(s => s === x.name || s === x.id));
    const chip = s => '<span style="border:1px solid #e4e4e7;border-radius:.4rem;padding:.05rem .4rem;font-size:12px">' + escapeHtml(s) + '</span>';
    return '<div data-testid="surface-' + escapeHtml(x.id || '') + '" style="border-top:1px solid #f4f4f5;padding:.6rem 0"><div style="display:flex;justify-content:space-between;gap:1rem"><div style="font-size:13px;font-weight:600">' + escapeHtml(x.name)
      + (x.id ? ' <span class="muted mono" style="font-weight:400;font-size:12px">' + escapeHtml(x.id) + '</span>' : '') + '</div>' + (x.owner ? '<span class="muted" style="font-size:12px">Owner: ' + escapeHtml(x.owner) + '</span>' : '') + '</div>'
      + (x.description ? '<div style="font-size:13px">' + escapeHtml(x.description) + '</div>' : '')
      + (x.paths.length ? '<div class="muted" style="font-size:12px">Implemented in ' + x.paths.map(mono).join(', ') + '</div>' : '')
      + ((x.evidence || []).length ? '<div class="muted" style="font-size:12px">Cites ' + x.evidence.map(mono).join(', ') + '</div>' : '')
      + ((x.stack || []).length ? '<div data-testid="surface-stack" style="display:flex;gap:.3rem;flex-wrap:wrap;margin:.3rem 0"><span class="muted" style="font-size:12px">Built on</span>' + x.stack.map(chip).join('') + '</div>' : '')
      + ((x.capabilities || []).length ? '<div data-testid="surface-product-capabilities" style="margin:.35rem 0 .2rem"><div class="muted" style="font-size:12px">What a person does here</div>'
        + x.capabilities.map(c => '<div style="display:flex;justify-content:space-between;gap:1rem;font-size:13px;padding:.15rem 0 .15rem .6rem"><span>' + escapeHtml(c.name) + ((c.unknowns || []).length ? ' <span style="color:#b45309;font-size:12px">· ' + c.unknowns.length + ' unknown</span>' : '') + '</span><span class="muted" style="font-size:12px">' + (c.dimensions || []).map(asHumanizeKey).join(' · ') + '</span></div>').join('') + '</div>' : '')
      + ((x.unknowns || []).length ? '<div style="font-size:12px;color:#b45309">Not known yet: ' + x.unknowns.map(escapeHtml).join('; ') + '</div>' : '')
      + (Object.keys(x.characteristics || {}).length ? '<div data-testid="surface-capabilities" class="muted" style="font-size:12px">' + Object.entries(x.characteristics).map(([k, v]) => (v ? '' : 'not ') + escapeHtml(asHumanizeKey(k).toLowerCase())).join(' · ') + '</div>' : '')
      + (on.length ? '<div class="muted" style="font-size:12px">Agents here: ' + on.map(a => escapeHtml(a.name)).join(', ') + '</div>' : '') + '</div>'; }).join('');
  h += '</div>';
  const sv = (snap && snap.surface_coverage) || {}, rows = sv.surface_rollup || sv.surfaces || [];
  h += '<div class="card" data-testid="derived-surfaces">' + asCardHead('Derived from the implementation', rows.length ? '<span class="muted" style="font-size:12px">' + rows.length + ' surfaces</span>' : '',
    'The host reads its own code for the entry points a turn can take, and measures each failure mode on each one. The group names are the host\'s own; they are not Conjecture surface types.');
  if (!rows.length) h += '<p class="muted" style="font-size:12px;margin:0">' + (snap ? 'The host derives no surfaces.' : 'Derived surfaces come from the host\'s assurance snapshot, which this project does not have.') + '</p>';
  else {
    const fam = {};
    rows.forEach(x => { (fam[x.family || 'unclassified'] = fam[x.family || 'unclassified'] || []).push(x); });
    h += '<div class="muted" style="font-size:12px;margin:-.2rem 0 .4rem">Entry points the host found in its code, in the host\'s own groups. Each cell is one failure mode on one surface: verified, partly verified, or not yet verified.</div>'
      + Object.entries(fam).sort((a, b) => b[1].length - a[1].length).map(([k, xs]) => { const s = xs.reduce((n, x) => n + (x.sealed || 0), 0), pt = xs.reduce((n, x) => n + (x.partial || 0), 0), e = xs.reduce((n, x) => n + (x.empty || 0), 0);
        return '<details style="border-top:1px solid #f4f4f5;padding:.5rem 0"><summary style="cursor:pointer;display:flex;justify-content:space-between;gap:1rem"><span style="font-size:13px;font-weight:600">' + escapeHtml(asHumanizeKey(k)) + ' <span class="muted" style="font-weight:400">· ' + xs.length + '</span></span>'
          + '<span style="min-width:10rem">' + asBar(s, pt, e) + '</span></summary><div style="padding:.3rem 0 0 1rem">'
          + xs.map(x => '<div style="display:flex;justify-content:space-between;gap:1rem;font-size:12px;padding:.15rem 0"><span>' + escapeHtml(asHumanizeKey(x.kind || x.surface_id)) + '</span><span class="muted">' + (x.sealed || 0) + ' verified · ' + (x.partial || 0) + ' partly · ' + (x.empty || 0) + ' not yet</span></div>').join('') + '</div></details>'; }).join('');
  }
  return h + '</div>';
}
function asCtxBoundaries(prof, reg) {
  const b = prof.boundaries || [], rules = (reg && reg.constitution) || [];
  const find = id => { const k = ((reg && reg.knowledge) || []).find(x => x.key === id); if (k) return { name: k.name, kind: AS_ENTRY_TYPE[k.type] || k.type, src: asSourceOf(k.provenance || 'local', reg).label, href: '#/mode/' + encodeURIComponent(id) };
    const r = rules.find(x => x.key === id); return r ? { name: r.principle, kind: 'Constitution rule', src: r.source, href: '#/engineering-context' } : null; };
  const linked = b.filter(x => x && typeof x === 'object').length;
  return '<div class="card" data-testid="operating-boundaries">' + asCardHead('Operating boundaries', '<span class="muted" style="font-size:12px">' + b.length + ' declared · ' + linked + ' linked to an entry</span>', 'The limits the system declares it works within. A boundary is a claim the assessment tests, not evidence that it holds.')
    + '<p class="muted" style="font-size:12px;margin:0 0 .4rem" data-testid="boundaries-source">Declared under <span class="mono">profile.boundaries</span> in conjecture.yaml. A boundary is not new knowledge: it says which law, invariant, constraint or engineering rule this system commits to work within, so each one points at the entry that states it. A sentence that points at nothing is shown as not linked.</p>'
    + (b.length ? b.map((x, i) => { const e = x && typeof x === 'object' ? find(x.entry) : null;
        return '<div style="border-top:1px solid #f4f4f5;padding:.6rem 0"><div class="muted" style="font-size:12px">' + String(i + 1).padStart(2, '0') + ' · ' + (e ? escapeHtml(e.kind) + ' · ' + escapeHtml(e.src) : x && typeof x === 'object' ? '<span style="color:#b91c1c">names an entry that does not exist</span>' : '<span style="color:#b45309">not linked to an entry</span>') + '</div>'
          + (e ? '<div style="font-size:13px"><a href="' + e.href + '">' + escapeHtml(e.name) + '</a></div><div class="muted mono" style="font-size:11px">' + escapeHtml(x.entry) + '</div>'
            : '<div style="font-size:13px">' + escapeHtml(typeof x === 'object' ? String(x.entry || '') : x) + '</div>') + '</div>'; }).join('')
      : '<p class="muted" style="font-size:12px;margin:0">None declared. Add <span class="mono">boundaries</span> under <span class="mono">profile</span> in conjecture.yaml.</p>') + '</div>';
}
function asCtxAccess(prof) {
  const cur = prof.access;
  return '<div class="card" data-testid="assessment-access">' + asCardHead('Assessment access', '') + '<div class="muted" style="font-size:12px;margin:-.2rem 0 .4rem">Current access: ' + ({ white_box: 'white box', grey_box: 'grey box', black_box: 'black box' }[cur] || 'not declared') + '</div>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse"><tr class="muted" style="font-size:12px"><th align="left" style="padding:.4rem">Access</th><th align="left">Available evidence</th><th align="right">Assurance</th></tr>'
    + [['white_box', 'White box', 'Source, configuration, internal state, traces', 'Structural and behavioural'], ['grey_box', 'Grey box', 'APIs, configuration, tool logs, some traces', 'Partial structural and behavioural'],
       ['black_box', 'Black box', 'Inputs, outputs, observable effects', 'Observable behaviour only']].map(r => '<tr style="border-top:1px solid #f4f4f5' + (r[0] === cur ? ';background:#f4f7f5' : '') + '"><td style="padding:.55rem .4rem">' + (r[0] === cur ? '<span style="color:#047857;font-weight:600">' + r[1] + ' ✓</span>' : r[1]) + '</td><td>' + r[2] + '</td><td align="right" class="muted">' + r[3] + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:12px;margin:.5rem 0 0">The access level, and what it could not establish, is part of every assurance record. The three never count as equal evidence.</p></div>';
}
// The technology stack, from the project's CycloneDX inventory. Whether it is current is computed
// on every read, from the fingerprints of the files it was read from.
function asCtxStack(st) {
  if (!st || st.available === false) return '<div class="card muted" style="font-size:13px">The stack could not be read.</div>';
  if (!st.declared) return '<div class="card" data-testid="stack-inventory"><strong style="font-size:14px">No stack inventory is declared</strong>'
    + '<p class="muted" style="font-size:13px;margin:.4rem 0">Conjecture can read the stack from this repository\'s own files: ' + (st.manifests || []).length + ' manifests found. Write the inventory with '
    + '<span class="mono">conjecture stack scan --write assurance/stack.cdx.json</span> and declare it in conjecture.yaml as <span class="mono">stack: {path: assurance/stack.cdx.json}</span>. '
    + 'An inventory written by syft or cdxgen in CycloneDX JSON is read the same way.</p></div>';
  if (st.problem) return '<div class="card" data-testid="stack-inventory"><strong>Stack inventory</strong><p style="font-size:13px;color:#b45309">' + escapeHtml(st.problem) + '</p></div>';
  const f = st.freshness || {}, when = (st.generated_at || '').slice(0, 10);
  const fresh = f.state === 'current' ? asChip('current', '#047857', '#ecfdf5') : f.state === 'stale' ? asChip('stale', '#b45309', '#fffbeb') : asChip('not checkable', '#52525b', '#f4f4f5');
  const moved = ['changed', 'added', 'removed'].flatMap(k => (f[k] || []).map(r => k + ' ' + r));
  let h = '<div class="card" data-testid="stack-inventory"><div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem"><div><strong style="font-size:14px">Stack inventory</strong>'
    + '<div class="muted" style="font-size:12px;margin-top:.15rem"><span class="mono">' + escapeHtml(st.path) + '</span> · CycloneDX ' + escapeHtml(st.spec_version || '') + ' · ' + st.components + ' components from ' + (st.manifests || []).length + ' manifests'
    + ' · updated ' + escapeHtml(when) + (st.generated_by ? ' by ' + escapeHtml(st.generated_by) : '') + '</div></div><div data-testid="stack-freshness">' + fresh + '</div></div>'
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">' + (f.state === 'current' ? 'Every file it was read from is unchanged and no manifest has been added.'
      : f.state === 'stale' ? 'The repository has moved on: ' + escapeHtml(moved.slice(0, 6).join(', ')) + (moved.length > 6 ? ' and ' + (moved.length - 6) + ' more' : '') + '. Rescan with <span class="mono">conjecture stack scan --write ' + escapeHtml(st.path) + '</span>.'
      : 'It records none of the files it was read from, so only its date can be said.') + '</p></div>';
  h += '<div class="card"><div style="display:grid;grid-template-columns:12rem 1fr;row-gap:.1rem">' + (st.layers || []).map(L => '<div style="padding:.5rem 0;border-top:1px solid #f4f4f5;font-size:13px;font-weight:600">' + escapeHtml(L.label) + '</div>'
    + '<div style="padding:.45rem 0;border-top:1px solid #f4f4f5;display:flex;gap:.3rem;flex-wrap:wrap">' + L.items.map(i => '<span style="border:1px solid #e4e4e7;border-radius:.4rem;padding:.1rem .45rem;font-size:12px' + (i.dev ? ';color:#71717a' : '') + '">' + escapeHtml(i.name)
      + (i.versions && i.versions.length ? ' <span class="muted">' + escapeHtml(i.versions[0]) + '</span>' : '') + (i.dockerfile ? ' <span class="muted mono">' + escapeHtml(i.dockerfile) + '</span>' : '') + (i.dev ? ' <span class="muted">dev</span>' : '') + '</span>').join('') + '</div>').join('') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:.6rem 0 0">By ecosystem: ' + Object.entries(st.by_ecosystem || {}).map(([k, n]) => escapeHtml(k) + ' ' + n).join(' · ') + '. ' + (st.unrecognised ? st.unrecognised + ' components have no known role and are listed only in the file.' : '') + '</p></div>';
  return h;
}
async function asContext() {
  const dv = await fetch('/api/discovery' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).catch(() => ({ available: false }));
  const snap = await asSnapshot().catch(() => null);
  const stk = await fetch('/api/stack' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(r => r.json()).catch(() => null);
  const reg = (await asRegistry()) || {}, prof = reg.profile || {}, caps = prof.capabilities || {}, declared = Object.keys(caps).length > 0;
  const accessLabel = { white_box: 'White box', grey_box: 'Grey box', black_box: 'Black box' }[prof.access] || null;
  const capList = asCapList(reg), rows = capList.map(c => [c.label, c.risks, declared ? caps[c.key] : undefined, c.key]);
  Object.keys(caps).filter(k => !capList.some(c => c.key === k)).forEach(k => rows.push([k.replace(/_/g, ' '), 'Declared by the project', caps[k], k]));
  const sc = reg.scope || { declared: false, include: [], exclude: [], surfaces: [] }, ag = reg.agents || { declared: false, list: [] }, list = ag.list || [];
  const q = new URLSearchParams((location.hash.split('?')[1]) || ''), want = q.get('tab');
  if (want && AS_CTX_TABS.some(x => x[0] === want)) window._asCtxTab = want;
  const tab = window._asCtxTab || 'overview';
  const types = (prof.types || []).map(t => ((AS_SYSTEM_TYPES.find(x => x.key === t) || {}).label) || t);
  const metric = (n, l) => '<div style="border:1px solid #e4e4e7;border-radius:.7rem;padding:.8rem 1rem;background:#fff"><div style="font-size:26px;font-weight:700">' + n + '</div><div class="muted" style="font-size:12px">' + l + '</div></div>';
  const head = '<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:1rem"><div><div style="font-size:20px;font-weight:600">System context</div>'
      + '<div class="muted" style="font-size:13px;margin:.15rem 0 .5rem">' + escapeHtml((reg.systems || []).join(', ') || reg.project || '') + (prof.architecture ? ' · ' + escapeHtml(asHumanizeKey(prof.architecture)) : '') + '</div>'
      + '<div style="display:flex;gap:.35rem;flex-wrap:wrap">' + types.map(t => '<span style="border:1px solid #d4d4d8;border-radius:.4rem;padding:.15rem .5rem;font-size:12px">' + escapeHtml(t) + '</span>').join('') + '</div></div>'
      + (accessLabel ? '<span style="border:1px solid #d4d4d8;border-radius:.4rem;padding:.25rem .6rem;font-size:12px;white-space:nowrap">' + accessLabel + ' access</span>' : '') + '</div>'
    + '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:.7rem;margin:1rem 0">' + metric(ag.declared ? list.length : '—', 'Declared agents') + metric(ag.declared ? list.reduce((s, a) => s + a.tools.length, 0) : '—', 'Tool bindings')
      + metric(rows.length, 'Agentic capabilities') + metric(sc.surfaces.length, 'Declared surfaces') + '</div>'
    + '<div style="display:flex;gap:1.4rem;border-bottom:1px solid #e4e4e7;margin-bottom:1rem">' + AS_CTX_TABS.map(([k, l]) => '<button data-ctx-tab="' + k + '" data-testid="ctx-tab-' + k + '" onclick="asCtxShow(\'' + k + '\')" style="background:none;border:0;border-bottom:2px solid ' + (k === tab ? '#18181b' : 'transparent') + ';padding:.45rem 0;font-size:13px;cursor:pointer;color:' + (k === tab ? '#18181b' : '#52525b') + ';font-weight:' + (k === tab ? '600' : '400') + '">' + l + '</button>').join('') + '</div>';
  document.getElementById('asContext').innerHTML = head
    + asCtxPanel('overview', asSuaTypes(dv) + asCtxOverview(reg, sc, dv, rows, ag, accessLabel)) + asCtxPanel('agents', asCtxAgents(ag) + asCtxFormations(reg, ag)) + asCtxPanel('surfaces', asCtxSurfaces(sc, ag, snap)) + asCtxPanel('stack', asCtxStack(stk)) + asCtxPanel('capabilities', asCtxCapabilities(dv, rows, reg))
    + asCtxPanel('boundaries', asCtxBoundaries(prof, reg)) + asCtxPanel('access', asCtxAccess(prof))
    + '<div class="muted" style="font-size:12px;border-top:1px solid #e4e4e7;margin-top:1rem;padding-top:.6rem">Declared context · conjecture.yaml' + (dv && dv.accepted ? '' : ' · Independent discovery pending') + '</div>';
}

let _asReg = null;
async function asRegistry(force) {
  // A fresh registry read invalidates the classifications the law detail kept.
  if (!_asReg || force) window._lawCls = {};
  // Callers that ask while a read is under way share it: a page load asked three times at once,
  // and the three queued behind each other on the server for ten seconds.
  if (!_asReg || force) {
    const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
    if (!force && asRegistry.pending && asRegistry.pendingFor === q) return asRegistry.pending;
    asRegistry.pendingFor = q;
    // A read that fails says so: it is not a project without a conjecture.yaml.
    asRegistry.pending = fetch('/api/registry' + q).then(r => r.ok ? r.json() : Promise.reject(r.status))
      .catch(() => ({ available: false, read_failed: true, hint: AS_READ_FAILED }));
    try { _asReg = await asRegistry.pending; } finally { asRegistry.pending = null; }
  }
  return _asReg;
}
const AS_SECTION_LABEL = { principle: 'Principle', constraint: 'Constraint', remediation: 'Remediation', verification: 'Verification', practice: 'Practice', governance: 'Governance' };
const AS_CTX_PARTS = [
  ['constitution', 'Engineering constitution', "The project's own rules, each with a stable id and the checks that enforce it, codified from the documents beside it"],
  ['practices', 'Engineering practices', 'Development methodology, specification practice, design and change management'],
  ['guidance', 'Engineering guidance', 'Coding standards, construction rules and preferred patterns'],
  ['agent_instructions', 'Agent instructions', 'Instructions coding agents work under (AGENTS.md, CLAUDE.md)'],
  ['governance', 'Engineering governance', 'Change authority, review requirements, approvals and exceptions'],
  ['remediation', 'Remediation discipline', 'How defects are diagnosed, corrected and structurally mitigated'],
  ['verification', 'Verification requirements', 'Acceptance criteria, regression protection, evidence and release requirements'],
];
let _asEvidence = null;
async function asRuleEvidence() {
  // Evidenced = enforced, and the latest complete FULL regression run did not fail any of its checks.
  if (_asEvidence) return _asEvidence;
  const runs = await fetch('/api/catalog/regression-runs').then(r => r.json()).catch(() => null);
  const full = runs && runs.latest && runs.latest.full;
  if (!full || !full.file) {
    const m0 = await fetch('/api/process-measures').then(r => r.json()).catch(() => null);
    return (_asEvidence = { run: null, failed: [], measure: m0 && m0.available ? m0 : null });
  }
  const d = await fetch('/api/catalog/regression-runs/' + encodeURIComponent(full.file)).then(r => r.json()).catch(() => null);
  const failed = d ? [].concat(d.failed || [], d.errored || []).map(String) : [];
  const measure = await fetch('/api/process-measures').then(r => r.json()).catch(() => null);
  return (_asEvidence = { run: d && d.complete !== false ? full : null, failed, measure: measure && measure.available ? measure : null });
}
// A process rule is measured from version history. Its breaches are counted by the measurement it names.
const AS_MEASURE = {
  fix_loops: ['three strikes', m => m.fix_loop_breaches || 0, m => (m.fix_loop_breaches || 0) + ' files fixed past the third time with no contract added; ' + ((m.fix_loops || []).length - (m.fix_loop_breaches || 0)) + ' at the limit'],
  repeated_symptoms: ['two-attempt pause', m => m.unpaused_repeats || 0, m => (m.unpaused_repeats || 0) + ' of ' + (m.repeated_symptoms || []).length + ' symptoms fixed twice with nothing recorded between the fixes'],
};
function asRuleStatus(r, ev) {
  if (r.status === 'measured') {
    if (!ev || !ev.measure) return 'unmeasured';
    return (r.measured_by || []).some(k => AS_MEASURE[k] && AS_MEASURE[k][1](ev.measure) > 0) ? 'breached' : 'held';
  }
  if (r.status !== 'enforced') return 'documented';
  if (!ev.run) return 'enforced';
  const names = (r.enforced_by || []).map(c => c.split('/').pop().replace(/\.py$/, ''));
  return names.some(n => ev.failed.some(f => f.includes(n))) ? 'failing' : 'evidenced';
}
const AS_RULE_CHIP = {
  documented: ['documented', '#52525b', '#f4f4f5'], enforced: ['enforced', '#1d4ed8', '#eff6ff'],
  evidenced: ['evidenced', '#047857', '#ecfdf5'], failing: ['check failing', '#b91c1c', '#fef2f2'],
  unmeasured: ['not measured yet', '#b45309', '#fffbeb'], held: ['held (measured)', '#047857', '#ecfdf5'], breached: ['breached (measured)', '#b91c1c', '#fef2f2'],
};
async function asEngContext() {
  const box = document.getElementById('asEngContext'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const ev = await asRuleEvidence(), rules = reg.constitution || [];
  const st = {}; rules.forEach(r => { const k = asRuleStatus(r, ev); st[k] = (st[k] || 0) + 1; });
  const ctx = (reg.sources || []).filter(x => x.kind.startsWith('engineering_context:'));
  const unsourced = ref => rules.filter(r => r.source === ref && !(r.from || []).length).length;
  let h = '<div class="card"><div class="row" style="gap:1.4rem;flex-wrap:wrap"><div><div class="muted" style="font-size:.75rem">Project</div><strong>' + escapeHtml(reg.project) + '</strong></div>'
    + '<div><div class="muted" style="font-size:.75rem">Rules</div><strong>' + rules.length + '</strong></div>'
    + Object.keys(AS_RULE_CHIP).map(k => '<div><div class="muted" style="font-size:.75rem">' + AS_RULE_CHIP[k][0] + '</div><strong>' + (st[k] || 0) + '</strong></div>').join('')
    + '<div><div class="muted" style="font-size:.75rem">Read from</div><strong>' + (reg.store === 'database' ? 'database (synced from Git)' : 'Git files') + '</strong></div></div>'
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">' + (ev.run ? 'Evidence: the latest full regression run (' + escapeHtml((ev.run.ran_at || '').slice(0, 10)) + ').' : 'Evidence: no complete full regression run is recorded, so no rule is shown as evidenced yet.') + '</p></div>';
  const parts = (reg.context_parts && reg.context_parts.length) ? reg.context_parts : AS_CTX_PARTS.map(([key, label, description]) => ({ key, label, description }));
  h += '<div class="card"><strong>Engineering context</strong> <span class="muted" style="font-size:.78rem">parts and sources are declared in conjecture.yaml (<span class="mono">engineering_context_parts</span>, <span class="mono">engineering_context</span>)</span><div style="margin-top:.6rem">' + asCards(parts.map(pt => {
    const docs = ctx.filter(x => x.kind === 'engineering_context:' + pt.key);
    // The rule file is the constitution; every other document shows only the rules that say they
    // codify it (`from:`). A rule's section never places it under a document.
    const body = docs.map(x => {
      const n = rules.filter(r => r.source === x.ref).length;
      const codified = rules.filter(r => (r.from || []).includes(x.ref)).length;
      return '<div class="mono" style="font-size:.74rem">' + escapeHtml(x.ref) + (x.present ? '' : ' <span style="color:#b91c1c">missing</span>') + '</div>'
        + (n ? '<div style="font-size:.76rem">' + n + ' rule' + (n === 1 ? '' : 's') + (unsourced(x.ref) ? ' · ' + unsourced(x.ref) + ' name no source document' : '') + '</div>' : '')
        + (codified ? '<div style="font-size:.76rem">' + codified + ' rule' + (codified === 1 ? '' : 's') + ' of the constitution codified from it</div>' : '');
    }).join('');
    return asBox(escapeHtml(pt.label || pt.key), '<div class="muted" style="margin-bottom:.35rem">' + escapeHtml(pt.description || '') + '</div>' + (body || '<div class="muted" style="font-size:.74rem">Not declared</div>'));
  }), 16) + '</div><p class="muted" style="font-size:.78rem;margin:.5rem 0 0">Sources can be AGENTS.md, CLAUDE.md, OpenSpec rules, engineering standards, custom YAML or repository policies. Relabel a part, or add your own, under <span class="mono">engineering_context_parts</span>.</p></div>';
  h += '<div class="card"><strong>Adoption models</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + [['Import', 'Bring AGENTS.md, CLAUDE.md, OpenSpec rules or standards as engineering context', true], ['Author', 'Write your own rules, each enforced by the checks it names', true],
       ['Adopt', 'Use a reference constitution Conjecture provides. Conjecture has none yet', false], ['Extend', 'Adopt one and add organisation-specific principles', false], ['Customise', 'Specialise an adopted principle for your system', false]].map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="width:8rem"><strong>' + r[0] + '</strong></td><td>' + r[1] + '</td><td style="width:6rem">' + (r[2] ? asChip('built', '#047857', '#ecfdf5') : asChip('proposed', '#71717a', '#f4f4f5')) + '</td></tr>').join('')
    + '</table></div>';
  h += '<div class="card"><strong>Rules by section</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">' + ['principle', 'constraint', 'remediation', 'verification'].map(sec => {
    const rs = rules.filter(r => r.section === sec);
    return '<tr style="border-top:1px solid #f4f4f5"><td style="width:10rem"><a href="#/constitution-' + (sec === 'principle' ? 'principles' : sec === 'constraint' ? 'constraints' : sec) + '">' + AS_SECTION_LABEL[sec] + '</a></td><td>' + rs.length + ' principle' + (rs.length === 1 ? '' : 's') + '</td><td class="muted">'
      + Object.keys(AS_RULE_CHIP).map(k => { const n = rs.filter(r => asRuleStatus(r, ev) === k).length; return n ? n + ' ' + AS_RULE_CHIP[k][0] : ''; }).filter(Boolean).join(' · ') + '</td></tr>';
  }).join('') + '</table></div>';
  box.innerHTML = h;
}
function asRuleRelationChip(r) {
  const tip = r.status === 'accepted' ? 'Accepted by ' + (r.by || '') + ' on ' + (r.date || '')
    : 'A proposed mapping, not yet decided by a person. It is semantic only: it adopts nothing and claims no conformance.';
  return '<span data-tooltip="' + escapeHtml(tip) + '">' + (r.status === 'accepted' ? asChip('accepted', '#047857', '#ecfdf5') : asChip('draft', '#b45309', '#fffbeb')) + '</span>';
}
// How a rule relates to library knowledge. A rule with none is the project's own doctrine; a target
// in a pack the project has not adopted is said so, for information, and is not an error.
// Where the related entry is held: Conjecture's foundation, a named pack, or this project's own knowledge.
function asRelationOrigin(x) {
  const o = x.pack === 'foundation' ? AS_ORIGIN.foundation : x.pack ? AS_ORIGIN.pack : AS_ORIGIN.project;
  const label = x.pack === 'foundation' ? 'Foundation' : x.pack ? asHumanize(x.pack) + ' pack' : 'This project';
  return '<span data-testid="rule-relation-origin" data-origin="' + (x.pack === 'foundation' ? 'foundation' : x.pack ? 'pack' : 'project') + '" style="font-size:11px;padding:.05rem .4rem;border-radius:.4rem;white-space:nowrap;color:' + o[2] + ';background:' + o[3] + '">' + o[0] + ' ' + escapeHtml(label) + '</span>';
}
function asRuleRelations(reg, r) {
  const rel = r.relations || [];
  if (!rel.length) return '<div class="muted" data-testid="rule-relations" style="font-size:.76rem;margin-top:.3rem">The project\u2019s own doctrine: no library entry is related to it.</div>';
  return '<div data-testid="rule-relations" style="font-size:.78rem;margin-top:.3rem"><span class="muted">Library knowledge</span><ul style="margin:.15rem 0;padding-left:1.1rem">'
    + rel.map(x => '<li><span class="muted">' + escapeHtml(x.reads_as) + (x.extent === 'partial' ? ' (in part)' : '') + '</span> '
      + (x.in_project ? asEntryLink(reg, x.to) : escapeHtml(x.to_name) + ' <span class="muted" style="font-size:11px">' + escapeHtml((AS_ENTRY_TYPE[x.to_type] || x.to_type).toLowerCase()) + '</span>')
      + ' ' + asRuleRelationChip(x) + ' ' + asRelationOrigin(x)
      + (x.in_project ? '' : ' <span class="muted" data-testid="rule-relation-pack">referenced; this project has not adopted the pack</span>') + '</li>').join('')
    + '</ul></div>';
}
async function asRules(section, boxId) {
  const box = document.getElementById(boxId), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const ev = await asRuleEvidence(), rules = (reg.constitution || []).filter(r => r.section === section);
  if (!rules.length) return asNoData(box, 'No ' + section + ' rules in the active constitution.');
  box.innerHTML = '<div data-testid="rules-' + section + '">' + rules.map(r => {
    const k = asRuleStatus(r, ev), c = AS_RULE_CHIP[k], dom = AS_DIMS[r.domain];
    return '<div class="card"' + (dom ? ' style="border-left:3px solid ' + dom.color + '"' : '') + '><div class="row" style="justify-content:space-between;gap:.5rem"><div><strong>' + escapeHtml(asHumanize(r.key)) + '</strong> <span class="muted mono" style="font-size:.74rem">v' + escapeHtml(r.version) + '</span></div><div>'
      + asChip(c[0], c[1], c[2]) + ' ' + asChip(r.enforcement, '#3f3f46', '#f4f4f5') + (dom ? ' ' + asChip(dom.label, dom.color, '#fff') : '') + '</div></div>'
      + '<p style="font-size:.86rem;margin:.4rem 0">' + escapeHtml(r.principle) + '</p>'
      + '<div class="muted" style="font-size:.76rem">Applies to: ' + (r.applicability || []).map(a => escapeHtml(a.replace(/_/g, ' '))).join(', ') + ' · Verified by: ' + (r.verification || []).map(a => escapeHtml(a.replace(/_/g, ' '))).join(', ') + '</div>'
      + asRuleRelations(reg, r)
      + ((r.measured_by || []).length ? '<div data-testid="rule-measure" style="font-size:.78rem;margin-top:.3rem">Measured from version history'
          + (ev.measure ? ' on ' + escapeHtml(String(ev.measure.created_at || '').slice(0, 10)) + ', last ' + escapeHtml(String((ev.measure.window || {}).since_days || '')) + ' days: ' + r.measured_by.map(k => AS_MEASURE[k] ? escapeHtml(AS_MEASURE[k][2](ev.measure)) : '').join('; ')
            + '. <span class="muted">Evidence for a person\u2019s verdict, not a verdict: a busy file can see real new bugs, and a record can be kept outside version history.</span>'
            : ': <span class="muted">no measurement is filed yet. Run <span class="mono">conjecture measure fix-loops --out &lt;reports folder&gt;</span>.</span>') + '</div>'
        : (r.enforced_by || []).length ? '<div class="mono" style="font-size:.72rem;margin-top:.3rem">' + r.enforced_by.map(escapeHtml).join('<br>') + '</div>' : '<div class="muted" style="font-size:.76rem;margin-top:.3rem">No check enforces this rule; it is documented guidance.</div>') + '</div>';
  }).join('') + '</div>';
}
async function asHistory() {
  const box = document.getElementById('asHistory'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  if (reg.store !== 'database') return asNoData(box, 'History is kept in the database. Set CONJECTURE_DATABASE_URL and run conjecture registry sync.');
  box.innerHTML = '<div class="card"><table style="width:100%;font-size:.8rem;border-collapse:collapse"><tr class="muted"><th align="left">Synced</th><th align="left">Rule versions changed</th><th align="left">Failure modes</th><th align="left">Sources</th></tr>'
    + (reg.history || []).map(h => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="mono" style="font-size:.74rem;white-space:nowrap">' + escapeHtml(h.at.replace('T', ' ').slice(0, 16)) + '</td><td>'
      + (h.rule_changes.length ? h.rule_changes.slice(0, 8).map(c => escapeHtml(c.key.replace(/_/g, ' ')) + ' ' + (c.from ? 'v' + escapeHtml(c.from) : 'new') + ' → ' + (c.to ? 'v' + escapeHtml(c.to) : 'removed')).join('<br>') + (h.rule_changes.length > 8 ? '<br>+' + (h.rule_changes.length - 8) + ' more' : '') : '<span class="muted">none</span>')
      + '</td><td>+' + (h.added || 0) + ' / −' + (h.removed || 0) + '</td><td class="mono" style="font-size:.72rem">' + h.sources.map(x => escapeHtml(x.ref) + ' ' + escapeHtml(x.digest || '—')).join('<br>') + '</td></tr>').join('')
    + '</table></div>';
}
// Journey setup: the settings and where each comes from, the driver's maneuvers, a check, and how an agent writes one.
async function asJourneySetup() {
  const box = document.getElementById('asJourneySetup');
  const c = await fetch('/api/journey-contract').then(r => r.json()).catch(e => ({ error: String(e) }));
  if (c.error) return asNoData(box, c.error);
  const st = c.settings || {}, drv = c.driver || {};
  const row = (label, s, note) => '<tr><td style="padding:.25rem .8rem .25rem 0;white-space:nowrap">' + label + '</td><td class="mono" style="font-size:12px;padding-right:1rem;word-break:break-all">' + escapeHtml(String((s || {}).value ?? '—')) + '</td><td class="muted" style="font-size:12px">' + escapeHtml((s || {}).source || '') + (s && s.from ? ' · ' + escapeHtml(s.from) : '') + (note ? ' · ' + note : '') + '</td></tr>';
  // Conjecture's part is general: the step grammar and what any driver must publish. The settings,
  // the driver and its maneuvers are this project's, and are shown as its own.
  let h = '<div class="card" data-testid="journey-driver-contract">' + asCardHead('How a driver plugs in', 'Conjecture', '')
    + '<p style="font-size:13px;margin:0 0 .4rem">A journey’s steps name <strong>maneuvers</strong>. Conjecture knows no system’s APIs and ships no driver for one: each project writes a driver for its own system that carries every maneuver out there, through HTTP, a browser or an in-process call. A maneuver is to a journey what a skill is to an agent, a named and described capability a journey composes; a journey can use only the maneuvers its project’s driver publishes.</p>'
    + '<ol style="font-size:13px;margin:0 0 .4rem;padding-left:1.2rem">'
    + '<li>Write a module that publishes <span class="mono">journey_maneuvers()</span>, returning each maneuver’s <span class="mono">description</span>, whether it <span class="mono">writes</span>, and where it <span class="mono">runs_in</span> (<span class="mono">api</span> or <span class="mono">browser</span>).</li>'
    + '<li>Have it run a journey file and write a run folder: <span class="mono">trajectory.json</span>, one result per step, and optionally <span class="mono">run.json</span>, a summary naming the journey.</li>'
    + '<li>Declare it in the <span class="mono">journeys:</span> block of conjecture.yaml, with the folders and the default budget.</li></ol>'
    + '<pre style="background:#fafafa;border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem;font-size:12px;margin:0;color:#18181b">journeys:\n  dir: scenarios/journeys\n  driver: my_project.journey_driver\n  budget: {llm_calls: 20, seconds: 900}</pre></div>';
  h += '<div class="card" data-testid="journey-settings">' + asCardHead('This project’s settings', 'where each comes from', '')
    + '<table style="font-size:13px;border-collapse:collapse">' + row('Journeys folder', st.dir) + row('Runs folder', st.runs_dir, 'on the machine that runs them') + row('Driver', st.driver)
    + '<tr><td style="padding:.25rem .8rem .25rem 0;white-space:nowrap">Default budget</td><td class="mono" style="font-size:12px;padding-right:1rem">' + (st.budget ? st.budget.llm_calls + ' model calls · ' + st.budget.seconds + ' s' : '—') + '</td><td class="muted" style="font-size:12px">' + escapeHtml((st.budget || {}).source || '') + ' · conjecture.yaml (journeys.budget)</td></tr></table>'
    + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">Set them in System &amp; Baseline → Project file; the environment is read when the file says nothing.</p></div>';
  const ms = Object.entries(drv.maneuvers || {});
  const group = where => ms.filter(([, m]) => (m.runs_in || 'api') === where);
  const table = list => '<table style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.3rem">' + list.map(([n, m]) => '<tr style="border-top:1px solid #f4f4f5"><td class="mono" style="padding:.3rem .5rem .3rem 0;vertical-align:top;white-space:nowrap">' + escapeHtml(n) + '</td><td style="padding:.3rem .5rem;vertical-align:top">' + escapeHtml(m.description || '') + '</td><td style="vertical-align:top;white-space:nowrap">' + (m.writes ? asChip('writes', '#92400e', '#fffbeb') : asChip('reads', '#166534', '#f0fdf4')) + '</td></tr>').join('') + '</table>';
  h += '<div class="card" data-testid="journey-maneuvers">' + asCardHead('This project’s driver', drv.ok ? asChip(ms.length + ' maneuvers', '#202124', '#f4f4f5') : '', '')
    + (drv.ok ? '<p class="muted" style="font-size:12px;margin:0 0 .3rem">Written by this project for its own system and published by <span class="mono">' + escapeHtml(drv.driver) + '</span>. A journey uses the API maneuvers and hands a browser scenario to a <span class="mono">ui</span> step.</p>'
      + '<details open><summary style="cursor:pointer;font-size:13px">Through the API ' + asChip(String(group('api').length), '#3f3f46', '#f4f4f5') + '</summary>' + table(group('api')) + '</details>'
      + '<details style="margin-top:.4rem"><summary style="cursor:pointer;font-size:13px">In the browser ' + asChip(String(group('browser').length), '#3f3f46', '#f4f4f5') + '</summary>' + table(group('browser')) + '</details>'
      : '<p style="font-size:13px;color:#b45309;margin:0">' + escapeHtml(drv.reason || 'No driver.') + '</p>') + '</div>';
  h += '<div class="card"><strong>Check a journey</strong><p class="muted" style="font-size:12px;margin:.3rem 0">Paste a journey’s YAML. It is checked against the grammar and the driver; nothing is saved or run.</p>'
    + '<textarea id="asJsText" data-testid="journey-check-text" spellcheck="false" style="width:100%;min-height:180px;font-family:ui-monospace,monospace;font-size:12px;border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem;box-sizing:border-box;white-space:pre"></textarea>'
    + '<div class="row" style="margin-top:.4rem"><button type="button" class="secondary" id="asJsCheck">Check</button></div><div id="asJsOut" data-testid="journey-check-out" style="font-size:12px;margin-top:.4rem"></div></div>';
  h += '<div class="card"><strong>How an agent writes one</strong><ol style="font-size:13px;margin:.4rem 0 0;padding-left:1.2rem">'
    + '<li>The agent reads <span class="mono">journey_contract</span> and follows the <span class="mono">conjecture-author-journey</span> skill.</li>'
    + '<li>It checks its draft with <span class="mono">validate_journey</span>, then files it with <span class="mono">propose_journey</span>, which refuses a journey that does not check.</li>'
    + '<li>You accept or reject it in Review. An accepted journey is written into the journeys folder when the console may write there.</li>'
    + '<li>You run it from the command line with its budget. To read a run, the agent follows <span class="mono">conjecture-read-journey-run</span>.</li></ol>'
    + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">Any agent connected through Settings → Agent access (MCP) can do this.</p></div>';
  h += '<div class="card"><strong>Rules a journey is checked against</strong><ul style="font-size:12px;margin:.3rem 0 0;padding-left:1.1rem">' + (c.rules || []).map(r => '<li>' + escapeHtml(r) + '</li>').join('') + '</ul></div>';
  box.innerHTML = h;
  document.getElementById('asJsCheck').onclick = async () => {
    const out = document.getElementById('asJsOut');
    out.textContent = 'Checking…';
    const r = await fetch('/api/journey-check', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: document.getElementById('asJsText').value }) }).then(x => x.json()).catch(e => ({ ok: false, problems: [String(e)] }));
    const list = (t, xs, color) => xs && xs.length ? '<div style="color:' + color + ';margin-top:.3rem"><strong>' + t + '</strong><ul style="margin:.2rem 0 0;padding-left:1.1rem">' + xs.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul></div>' : '';
    out.innerHTML = (r.ok ? '<div style="color:#166534">Checks.</div>' : '<div style="color:#b91c1c">Does not check.</div>') + list('Problems', r.problems, '#b91c1c') + list('Warnings', r.warnings, '#52525b');
  };
}
// The project file: shown as Git holds it, edited only through a check that refuses a broken file.
async function asProjectFile() {
  const box = document.getElementById('asProjectFile');
  const d = await fetch('/api/project-file').then(r => r.json()).catch(e => ({ ok: false, error: String(e) }));
  if (!d.ok) return asNoData(box, d.error || 'No conjecture.yaml found.');
  window._asPf = { digest: d.digest, original: d.text };
  const probs = d.problems || [];
  box.innerHTML = '<div class="card" data-testid="project-file">'
    + '<div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><span class="mono" style="font-size:12px">' + escapeHtml(d.path) + '</span> '
    + asChip('version ' + d.digest, '#3f3f46', '#f4f4f5') + ' '
    + (d.writable ? asChip('editable here', '#166534', '#f0fdf4') : asChip('read-only here', '#92400e', '#fffbeb')) + ' <span id="asPfDirty" class="muted" style="font-size:12px"></span></div>'
    + '<div class="row" style="gap:.4rem"><button type="button" class="secondary" id="asPfReset">Discard edits</button><button type="button" class="secondary" id="asPfCheck">Check</button>'
    + (d.writable ? '<button type="button" id="asPfSave">Save and sync</button>' : '') + '</div></div>'
    + (d.writable ? '' : '<p class="muted" style="font-size:12px;margin:.4rem 0">This console reads the repository read-only. Edit the file in your editor; paste an edit here and choose Check to see whether it would break anything first.</p>')
    + '<textarea id="asPfText" data-testid="project-file-text" spellcheck="false" style="width:100%;min-height:520px;margin-top:.5rem;font-family:ui-monospace,monospace;font-size:12px;line-height:1.45;border:1px solid #e4e4e7;border-radius:.5rem;padding:.6rem;tab-size:2;white-space:pre;box-sizing:border-box"></textarea>'
    + '<div id="asPfOut" data-testid="project-file-out" style="font-size:12px;margin-top:.5rem"></div></div>'
    + '<div class="card" data-testid="project-file-history"><strong>Earlier versions</strong> <span class="muted" style="font-size:12px">kept by this console, newest first</span>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">Every save first keeps the version it replaces, outside the repository (the last 50). The console never commits, and Git keeps only what you commit, so this is how a save is undone. Restoring goes through the same checks as a save.</p>'
    + ((d.history || []).length ? '<table style="width:100%;font-size:12px;border-collapse:collapse">' + d.history.map(v => '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem 0">' + escapeHtml(v.saved_at.replace(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2}).*$/, '$1-$2-$3 $4:$5:$6 UTC')) + '</td><td class="mono">' + escapeHtml(v.digest) + '</td><td>' + v.bytes + ' bytes</td><td align="right">' + (d.writable ? '<button type="button" class="secondary" data-pf-restore="' + escapeHtml(v.name) + '">Restore</button>' : '') + '</td></tr>').join('') + '</table>'
      : '<p class="muted" style="font-size:12px;margin:0">None yet: nothing has been saved from this console.</p>') + '</div>'
    + '<div class="card"><strong>Problems in the file as it is</strong> ' + asChip(String(probs.length), '#3f3f46', '#f4f4f5')
    + (probs.length ? '<ul style="font-size:12px;margin:.4rem 0 0;padding-left:1.1rem">' + probs.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>'
      : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None.</p>') + '</div>';
  const ta = document.getElementById('asPfText'), out = document.getElementById('asPfOut');
  ta.value = d.text;
  const dirty = () => { document.getElementById('asPfDirty').textContent = ta.value !== window._asPf.original ? '· unsaved edits' : ''; };
  ta.addEventListener('input', dirty);
  ta.addEventListener('keydown', e => { if (e.key === 'Tab') { e.preventDefault(); const p = ta.selectionStart; ta.setRangeText('  ', p, ta.selectionEnd, 'end'); dirty(); } });
  const list = (title, xs, color) => xs && xs.length ? '<div style="margin-top:.3rem;color:' + color + '"><strong>' + title + '</strong><ul style="margin:.2rem 0 0;padding-left:1.1rem">' + xs.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul></div>' : '';
  const show = r => {
    if (r.yaml_error) {
      out.innerHTML = '<div style="color:#b91c1c">' + escapeHtml(r.yaml_error) + '</div>';
      if (r.line) { const lines = ta.value.split('\n'); const start = lines.slice(0, r.line - 1).join('\n').length + (r.line > 1 ? 1 : 0); ta.focus(); ta.setSelectionRange(start, start + (lines[r.line - 1] || '').length); }
      return;
    }
    out.innerHTML = (r.error ? '<div style="color:#b91c1c">' + escapeHtml(r.error) + '</div>' : '')
      + (r.ok && !r.error ? '<div style="color:#166534">' + (r.digest ? 'Saved and synced. The version it replaced is kept under Earlier versions. Nothing is committed: commit the file in Git when you are ready.' : 'This edit adds no problem; it can be saved.') + '</div>' : '')
      + list('New problems this edit would add', r.new_problems, '#b91c1c')
      + list('Problems it fixes', r.fixed_problems, '#166534')
      + list('Problems already in the file, kept', r.kept_problems, '#52525b');
  };
  const post = (path, body) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json()).catch(e => ({ ok: false, error: String(e) }));
  document.getElementById('asPfCheck').onclick = async () => { out.textContent = 'Checking…'; show(await post('/api/project-file/check', { text: ta.value })); };
  document.getElementById('asPfReset').onclick = () => { ta.value = window._asPf.original; dirty(); out.textContent = ''; };
  const sv = document.getElementById('asPfSave');
  if (sv) sv.onclick = async () => {
    sv.disabled = true; out.textContent = 'Saving…';
    const r = await post('/api/project-file/save', { text: ta.value, base_digest: window._asPf.digest });
    sv.disabled = false; show(r);
    if (r.ok) { window._asPf = { digest: r.digest, original: ta.value }; dirty(); _asReg = null; }
  };
  box.querySelectorAll('[data-pf-restore]').forEach(b => b.onclick = async () => {
    if (ta.value !== window._asPf.original) { out.innerHTML = '<div style="color:#b45309">Save or discard your edits before restoring an earlier version.</div>'; return; }
    b.disabled = true; out.textContent = 'Restoring…';
    const r = await post('/api/project-file/restore', { name: b.dataset.pfRestore, base_digest: window._asPf.digest });
    show(r);
    if (r.ok) { _asReg = null; asProjectFile(); } else b.disabled = false;
  });
}
async function asSources(force) {
  const box = document.getElementById('asSources'), reg = await asRegistry(force);
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const prov = {}; (reg.failure_modes || []).forEach(m => { prov[m.provenance] = (prov[m.provenance] || 0) + 1; });
  const problems = (reg.last_sync && reg.last_sync.problems) || [];
  let h = '<div class="card"><div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:.5rem"><div><strong>' + escapeHtml(reg.project) + '</strong> <span class="muted">· system ' + escapeHtml((reg.systems || []).join(', ')) + '</span><div class="muted" style="font-size:.78rem">'
    + (reg.store === 'database' ? 'Read from the database' + (reg.last_sync && reg.last_sync.at ? ', last synced ' + escapeHtml(reg.last_sync.at.replace('T', ' ').slice(0, 16)) : '') : 'Read from the Git files (no database configured)')
    + (reg.store_error ? ' · <span style="color:#b45309">' + escapeHtml(reg.store_error) + '</span>' : '') + '</div></div>'
    + (reg.store === 'database' ? '<button type="button" id="asSyncBtn" data-tooltip="Re-reads conjecture.yaml and every file it names into the console’s database. Writes no file and keeps verdicts, proposals and runs.">Sync from Git</button>' : '') + '</div><div id="asSyncOut" class="muted" style="font-size:.8rem;margin-top:.4rem"></div></div>';
  h += '<div class="card"><strong>Failure modes by provenance</strong><div style="font-size:.85rem;margin-top:.3rem">' + Object.entries(prov).map(([k, v]) => asChip(k === 'local' ? 'your registry' : k, '#3f3f46', '#f4f4f5') + ' ' + v).join(' &nbsp; ') + '</div>'
    + '<p class="muted" style="font-size:.78rem;margin:.4rem 0 0">A pack\'s definition is never changed silently. An entry of yours relates to a pack\'s entry in one of four declared ways, listed below; any other reuse of a pack\'s id is a problem, and the pack\'s definition stands.</p></div>';
  h += asDeclaredRelations(reg);
  h += '<div class="card"><strong>Sources</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem;border-collapse:collapse"><tr class="muted"><th align="left">Kind</th><th align="left">File</th><th align="left">Entries</th><th align="left">Digest</th></tr>'
    + (reg.sources || []).map(x => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(x.kind.replace('engineering_context:', 'context · ').replace(/_/g, ' ')) + '</td><td class="mono" style="font-size:.74rem">' + escapeHtml(x.ref) + (x.present ? '' : ' <span style="color:#b91c1c">missing</span>') + '</td><td>' + (x.entries || '—') + '</td><td class="mono" style="font-size:.72rem">' + escapeHtml(x.digest || '—') + '</td></tr>').join('') + '</table></div>';
  const cats = reg.categories || [];
  h += '<div class="card"><strong>Categories</strong> <span class="muted" style="font-size:.78rem">your domains and families; a family named by your registry but never declared has no definition</span>'
    + ['domain', 'family'].map(k => '<div style="margin-top:.5rem"><div class="muted" style="font-size:.75rem">' + (k === 'domain' ? 'Domains' : 'Families') + '</div><div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.2rem">'
      + cats.filter(c => c.kind === k).map(c => asChip(c.label + (k === 'family' ? (c.declared ? ' · ' + (c.status || 'proposed') : ' · no definition') : (c.provenance === 'derived' ? ' · derived' : '')), '#3f3f46', '#f4f4f5')).join('') + '</div></div>').join('')
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">A family still proposed waits in <a href="#/proposals">Review</a> with the other drafts.</p>' + '</div>';
  h += '<div class="card"><strong>Problems</strong>' + (problems.length ? '<ul style="font-size:.8rem;margin:.3rem 0">' + problems.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>' : '<p class="muted" style="font-size:.8rem;margin:.3rem 0 0">None: every file loaded and validated.</p>')
    + '<p class="muted" style="font-size:.78rem;margin:.3rem 0 0">Start a project of your own: <span class="mono">conjecture registry init</span>, edit the files, then <span class="mono">conjecture registry check</span> and <span class="mono">conjecture registry sync</span>.</p></div>';
  box.innerHTML = h;
  const b = document.getElementById('asSyncBtn');
  if (b) b.onclick = async () => {
    b.disabled = true; document.getElementById('asSyncOut').textContent = 'Syncing…';
    const r = await fetch('/api/registry/sync', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' }).then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
    _asEvidence = null;
    if (!r.ok) { document.getElementById('asSyncOut').textContent = r.error || 'Sync failed.'; b.disabled = false; return; }
    await asSources(true);
    document.getElementById('asSyncOut').textContent = 'Synced: ' + r.failure_modes + ' failure modes (+' + r.added + ' / −' + r.removed + '), ' + (r.rule_changes || []).length + ' rule version changes.';
  };
}

const AS_RUNG = { named: ['named', '#52525b', '#f4f4f5'], governed: ['governed', '#6d28d9', '#f5f3ff'], verified: ['verified', '#1d4ed8', '#eff6ff'],
  evidenced: ['evidenced', '#047857', '#ecfdf5'], inferred: ['inferred only', '#b45309', '#fffbeb'], failing: ['check failing', '#b91c1c', '#fef2f2'] };
const AS_DISPOSITION = { confirmed_weakness: ['confirmed weakness', '#b91c1c', '#fef2f2'], false_positive: ['false positive', '#52525b', '#f4f4f5'],
  inconclusive: ['inconclusive', '#b45309', '#fffbeb'], verified_mitigation: ['verified mitigation', '#047857', '#ecfdf5'] };
let _asTypeOpen = '';
async function asModesByType() {
  const box = document.getElementById('asModesByType'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const tx = reg.taxonomy || { capabilities: {}, system_types: {} }, caps = tx.capabilities || {}, modes = reg.failure_modes || [];
  const fam = {}; (reg.categories || []).filter(c => c.kind === 'family').forEach(c => { fam[c.key] = c.label; });
  const capLabel = k => (caps[k] || {}).label || k.replace(/_/g, ' ');
  const here = modes.filter(m => m.applies_to_system === true).length, unknown = modes.filter(m => m.applies_to_system == null).length;
  // Reusable knowledge only: which type this system is, and on what evidence, is determined under
  // System Under Assurance, not claimed here.
  let h = '<div class="card" data-testid="modes-by-type"><strong>Failure modes by system type</strong><div class="muted" style="font-size:13px;margin-top:.3rem">'
    + 'Which kinds of agentic system each failure mode can occur in. Which type this system is, and the evidence for it, is on System &amp; Baseline <a href="#/system-under-assurance" data-testid="modes-by-type-sua" style="color:#52525b;text-decoration:none">›</a> '
    + '(' + here + ' of ' + modes.length + ' failure modes apply to it' + (unknown ? ', ' + unknown + ' undecided' : '') + ').</div></div>';
  h += Object.entries(tx.system_types || {}).map(([k, t]) => {
    const ms = modes.filter(m => (m.system_types || []).includes(k)), open = _asTypeOpen === k;
    const byFam = {}; ms.forEach(m => { const f = fam[m.family] || m.family || 'Unassigned'; (byFam[f] = byFam[f] || []).push(m); });
    return '<div class="card"><button type="button" class="asTypeRow" data-t="' + k + '" style="all:unset;cursor:pointer;display:flex;justify-content:space-between;width:100%;align-items:center">'
      + '<span><strong style="font-size:14px">' + escapeHtml(t.label || k) + '</strong></span>'
      + '<span>' + asChip(ms.length + ' of ' + modes.length + ' apply', ms.length ? '#047857' : '#52525b', ms.length ? '#ecfdf5' : '#f4f4f5') + ' <span class="muted">' + (open ? '▾' : '▸') + '</span></span></button>'
      + '<div class="muted" style="font-size:12px;margin-top:.3rem">Typically: ' + (t.capabilities || []).map(capLabel).map(escapeHtml).join(' · ') + '</div>'
      + (open ? Object.entries(byFam).sort((a, b) => b[1].length - a[1].length).map(([f, list]) => '<div style="margin-top:.6rem"><div class="muted" style="font-size:12px">' + escapeHtml(f) + ' · ' + list.length + '</div>'
        + list.map(m => '<div style="font-size:13px;padding:.2rem 0;border-top:1px solid #f4f4f5"><a href="#/mode/' + encodeURIComponent(m.key) + '" style="color:inherit;text-decoration:none">' + escapeHtml(m.name) + '</a> <span class="muted" style="font-size:12px">'
          + (asNeeds(m, c => escapeHtml(capLabel(c))) || 'every hybrid system') + '</span></div>').join('') + '</div>').join('') : '')
      + '</div>';
  }).join('');
  box.innerHTML = h;
  box.querySelectorAll('.asTypeRow').forEach(b => b.onclick = () => { _asTypeOpen = _asTypeOpen === b.dataset.t ? '' : b.dataset.t; asModesByType(); });
}
let _asLadderRung = '';
async function asLadder() {
  const box = document.getElementById('asLadder');
  const [d, reg] = await Promise.all([fetch('/api/coverage').then(x => x.json()).catch(() => ({ available: false })), asRegistry().catch(() => ({}))]);
  if (!d.available) return asNoData(box, d.hint || 'No project registry yet.');
  const c = d.counts || {}, n = d.total || 0, dm = d.dimensions || {};
  // Each dimension on its own (a mode with checks but no rule is still verified); the rung column is the ladder.
  const atLeast = { named: n, governed: dm.governed || 0, verified: dm.verified || 0, evidenced: dm.evidenced || 0, inferred: dm.inferred || 0 };
  let h = '<div class="card" data-testid="assurance-ladder"><div style="display:grid;grid-template-columns:repeat(6,1fr);gap:.75rem">'
    + [['named', 'Named'], ['governed', 'Governed'], ['verified', 'Verified'], ['evidenced', 'Evidenced'], ['inferred', 'Inferred only'], ['adjudicated', 'Adjudicated']].map(([k, l]) =>
      '<button type="button" class="secondary" data-rung="' + (k === 'adjudicated' || k === 'named' ? '' : k) + '" style="text-align:left;padding:.6rem .7rem;border-radius:.75rem"><div class="muted" style="font-size:.75rem">' + l + '</div><div style="font-size:1.35rem;font-weight:600">'
      + (k === 'adjudicated' ? (dm.adjudicated || 0) : atLeast[k]) + '<span class="muted" style="font-size:.8rem;font-weight:400"> / ' + n + '</span></div></button>').join('') + '</div>'
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">' + (d.evidence_run ? 'Evidence: the newest complete full regression run (' + escapeHtml((d.evidence_run.ran_at || '').slice(0, 10)) + ', ' + d.evidence_run.tests_run + ' tests). It lists only failures, so a check that did not fail is <strong>inferred</strong>, not evidenced: positive evidence needs a test report that names the check\'s cases.' : 'No complete full regression run is recorded, so nothing is evidenced yet.')
    + ((dm.failing || 0) ? ' <span style="color:#b91c1c">' + dm.failing + ' with a failing check.</span>' : '')
    + ' The rung needs each step below it: checks without a governing rule stay at named.' + '</p></div>';
  const s = d.security || {};
  h += '<div class="card"><strong>Security</strong> <span class="muted" style="font-size:.78rem">static scans of the repository, weekly</span><div style="font-size:.85rem;margin-top:.35rem">'
    + (s.latest ? 'Latest scan ' + escapeHtml((s.created_at || '').slice(0, 10)) + (s.age_days != null ? ' · ' + s.age_days + ' days ago' : '') + (s.stale ? ' ' + asChip('out of date', '#b45309', '#fffbeb') : '')
      + ' · ' + (s.total || 0) + ' candidates ' + Object.entries(s.by_severity || {}).map(([k, v]) => asChip(k + ' ' + v, '#3f3f46', '#f4f4f5')).join(' ')
      + ' <a href="#/security" data-view="security" style="font-size:.8rem">Open →</a>'
      : '<span class="muted">No scan recorded. ' + escapeHtml(s.hint || '') + '</span>') + '</div></div>';
  const has = { governed: i => i.governed_by.length, verified: i => i.verified_by.length, evidenced: i => i.evidenced, inferred: i => i.inferred };
  const rows = (d.items || []).filter(i => !_asLadderRung || (has[_asLadderRung] ? has[_asLadderRung](i) : i.rung === _asLadderRung));
  const srcCount = {}; (d.items || []).forEach(i => { const l = asSourceOf(i.provenance || 'local', reg).label; srcCount[l] = (srcCount[l] || 0) + 1; });
  h += '<div class="card" data-testid="ladder-what-you-do"><strong>What you do here</strong><p style="font-size:13px;margin:.3rem 0 0">Each row is one failure mode and how far its assurance has climbed. The <strong>Verdict</strong> column is where a person adjudicates it: choose a disposition, add your reason, and record it. A verdict is appended to the verdict ledger with your note and never overwritten; a later verdict supersedes it. Recording one does <strong>not</strong> finalise the posture: the posture is recomputed every time from the verdicts, the checks and their evidence.</p>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0 0" data-testid="ladder-sources">Where these failure modes come from: ' + Object.entries(srcCount).map(([l, k]) => escapeHtml(l) + ' (' + k + ')').join(' · ') + '. Under each name is its identifier and its source.</p></div>';
  h += '<div class="card"><div class="row" style="justify-content:space-between"><strong>Failure modes</strong><span class="muted" style="font-size:.78rem">' + rows.length + ' shown' + (_asLadderRung ? ' · ' + _asLadderRung + ' <a href="#" id="asLadderAll">show all</a>' : '') + '</span></div>'
    + '<table style="width:100%;font-size:.8rem;border-collapse:collapse;margin-top:.4rem"><tr class="muted"><th align="left">Failure mode</th><th align="left">Rung</th><th align="left">Governed by</th><th align="left">Checks</th><th align="left">Verdict</th></tr>'
    + rows.map(i => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + escapeHtml(i.name) + '<div class="muted" style="font-size:.7rem"><span class="mono" data-tooltip="Identifier">' + escapeHtml(i.key) + '</span> · ' + escapeHtml(asSourceOf(i.provenance || 'local', reg).label) + '</div></td>'
      + '<td>' + asChip(...AS_RUNG[i.rung]) + (i.checks_without_rule ? '<div class="muted" style="font-size:.7rem;margin-top:.2rem">checks, no rule</div>' : '') + '</td>'
      + '<td style="font-size:.75rem">' + (i.governed_by.length ? i.governed_by.map(escapeHtml).join('<br>') : '<span class="muted">—</span>') + '</td>'
      + '<td style="font-size:.75rem">' + (i.verified_by.length ? i.verified_by.length + ' check' + (i.verified_by.length > 1 ? 's' : '') + (i.evidenced ? ' · passed' : i.inferred ? ' · inferred' : '') : '<span class="muted">—</span>') + (i.failing_checks.length ? '<div style="color:#b91c1c">' + i.failing_checks.length + ' failing</div>' : '') + '</td>'
      + '<td>' + (i.verdict ? asChip(...AS_DISPOSITION[i.verdict.disposition]) + '<div class="muted" style="font-size:.7rem">' + escapeHtml((i.verdict.at || '').slice(0, 10)) + (i.verdict.proposed_by ? ' · proposed by ' + escapeHtml(i.verdict.proposed_by) : '') + '</div>' : '')
      + '<select data-verdict-for="' + escapeHtml(i.key) + '" style="font-size:.75rem;margin-top:.2rem"><option value="">Record verdict…</option>' + Object.entries(AS_DISPOSITION).map(([k, v]) => '<option value="' + k + '">' + v[0] + '</option>').join('') + '</select>'
      + '<div data-verdict-confirm="' + escapeHtml(i.key) + '" style="display:none;margin-top:.25rem"><input type="text" placeholder="Your reason (required)" style="font-size:.75rem;width:12rem"> <button type="button" data-verdict-record="' + escapeHtml(i.key) + '" style="font-size:.75rem">Record</button></div></td></tr>').join('')
    + '</table></div>';
  box.innerHTML = h;
  box.querySelectorAll('[data-rung]').forEach(b => b.onclick = () => { _asLadderRung = b.dataset.rung; asLadder(); });
  const all = document.getElementById('asLadderAll'); if (all) all.onclick = e => { e.preventDefault(); _asLadderRung = ''; asLadder(); };
  // Choosing a disposition only opens the confirmation; nothing reaches the append-only ledger until
  // the person gives a reason and presses Record.
  box.querySelectorAll('[data-verdict-for]').forEach(sel => sel.onchange = () => {
    const c = box.querySelector('[data-verdict-confirm="' + sel.dataset.verdictFor + '"]');
    if (c) c.style.display = sel.value ? 'block' : 'none';
  });
  box.querySelectorAll('[data-verdict-record]').forEach(b => b.onclick = async () => {
    const key = b.dataset.verdictRecord, sel = box.querySelector('[data-verdict-for="' + key + '"]'), note = box.querySelector('[data-verdict-confirm="' + key + '"] input');
    if (!sel.value) return;
    if (!note.value.trim()) { note.focus(); note.style.borderColor = '#b45309'; return; }
    b.disabled = true;
    await fetch('/api/verdicts', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject_type: 'failure_mode', subject_key: key, disposition: sel.value, note: note.value.trim() }) }).then(x => x.json()).catch(() => null);
    asLadder();
  });
}

// What each kind of proposal is, why it is worth deciding, and what a person does with it: one entry
// per kind, keyed by the kind, never read from a proposal's wording. The inbox heads each group with it.
const AS_PROPOSAL_KIND_HELP = {
  classification: ['Places entries of one of the project\u2019s files in domains: a primary domain, related domains, or cross-domain where it deliberately applies in every domain.', 'Organises knowledge: it adopts nothing and changes no obligation, check or risk.'],
  project_file: ['Replaces the project file (conjecture.yaml) with a revised version.', 'What the system declares (its checks, scope, packs, profile) is what every posture and campaign reads, so this changes what is measured.'],
  failure_mode: ['Adds a failure mode to the project\u2019s own registry.', 'A named way the system can fail becomes something checks can prove and the posture can count.'],
  rule: ['Adds a rule to the project\u2019s constitution: the structured record of the rules the project states in its own documents (agent instructions, specifications, standards), each citing the document and passage it comes from.', 'A rule the team already holds itself to becomes something checks can prove and the posture can count. Nothing is restated: the document stays where the rule is written.'],
  guards: ['Links a constitution rule to the failure modes it guards against.', 'Shows what each rule protects against, so weakening a rule shows the exposure it opens.'],
  verified_by: ['Links a failure mode or rule to the tests that prove it.', 'When those tests pass in the latest full run, the posture counts it as proven; with no link it stays unproven, whatever the tests show.'],
  release_criteria: ['The standard a release gate judges against.', 'Accepting records that you hold to it. It is a person\u2019s standard, so it is copied into the file by hand.'],
  host: ['The host block: driver, extensions and reports.', 'Connects Conjecture to the system\u2019s own runner and reports.'],
  skill: ['A procedure for one stage of the assurance method, learned from practice.', 'Agents follow it the next time that stage is done.'],
  observed_capability: ['A capability the implementation shows: present, absent or uncertain.', 'Capabilities decide which failure modes and checks apply. An observation that disagrees with the declaration is a discrepancy to settle.'],
  observed_surface: ['A way into the system found in the code.', 'An entry point no declared surface covers is a place nothing is assured yet.'],
  observation_gap: ['What discovery could not settle, and what would settle it.', 'Says where a person\u2019s knowledge is needed.'],
  journey: ['A journey: a scenario that crosses the system the way a person does.', 'Run, it proves behaviour end to end; failed, it names the step.'],
  verdict: ['Adjudicates a finding, failure mode or rule.', 'Records whether a weakness is real, a false positive or mitigated, so the posture stops counting it as open.'],
  alignment: ['Says how one of the project\u2019s rules corresponds to an obligation of Conjecture\u2019s foundation that applies here: it specialises it, is equivalent to it, extends it or conflicts with it. Or that the obligation was assessed and no project rule addresses it, so it applies directly.', 'Accepted, the correspondence is recorded on the project\u2019s rule, citing this decision. It is not proof the obligation holds: campaigns and checks verify that.'],
  campaign: ['Creates an assurance campaign as a draft.', 'A campaign sets its own scope, checks and policy and compares its executions over time. Its plan is still confirmed by a person.'],
  campaign_retirement: ['Retires a campaign that no longer governs anything.', 'The campaign is marked retired; its definition, plans and executions are kept. A campaign is never deleted.'],
};
const AS_PROPOSAL_KIND = { observed_capability: 'Observed capability', observed_surface: 'Observed surface', observation_gap: 'Discovery gap', project_file: 'Project file', failure_mode: 'Failure mode', rule: 'Constitution rule',
  guards: 'Link a rule to the failure modes it guards', verified_by: 'Verified by checks', classification: 'Domain classification', host: 'Host bindings', verdict: 'Verdict', skill: 'Skill',
  release_criteria: 'Release criteria', campaign: 'Campaign', campaign_retirement: 'Campaign retirement', alignment: 'Foundation alignment' };
const AS_PROPOSAL_STATE = { proposed: ['waiting', '#1d4ed8', '#eff6ff'], accepted: ['accepted', '#166534', '#f0fdf4'], applied: ['applied', '#166534', '#f0fdf4'], rejected: ['rejected', '#991b1b', '#fef2f2'], superseded: ['superseded', '#52525b', '#f4f4f5'], withdrawn: ['withdrawn', '#52525b', '#f4f4f5'] };
// Knowledge that is still a draft is waiting on the maintainer too, so it is listed in the same review.
// A draft is accepted by recording its placement in the file named, then syncing; this page writes nothing.
function asDraftsAwaiting(reg) {
  if (!reg || !reg.available) return '';
  const isAcc = x => { const t = ((x && x.placement) || {}).type; return t && t.status === 'accepted'; };
  const entries = (reg.knowledge || []).filter(k => !isAcc(k) && k.name);
  const fams = (reg.categories || []).filter(c => c.kind === 'family' && c.declared && (c.status || 'proposed') !== 'accepted');
  if (!entries.length && !fams.length) return '';
  const where = x => x.provenance === 'foundation' ? 'Conjecture foundation' : (x.source || 'this project');
  return '<div class="card" data-testid="review-drafts"><strong>Drafts waiting for a decision</strong> ' + asChip(String(entries.length + fams.length), '#202124', '#f4f4f5')
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">Written into the files but not yet accepted. Accept one by recording its placement (who, when, on what record) in the file shown, then sync. Each opens where it is defined.</p>'
    + '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Entry</th><th align="left">Kind</th><th align="left">Defined in</th></tr>'
    + fams.map(c => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(c.label) + '</td><td>Failure family</td><td class="mono">' + escapeHtml(where(c)) + '</td></tr>').join('')
    + entries.map(k => '<tr style="border-top:1px solid #f4f4f5"><td><a href="#/mode/' + encodeURIComponent(k.key) + '">' + escapeHtml(k.name) + '</a></td><td>' + escapeHtml(AS_ENTRY_TYPE[k.type] || k.type) + '</td><td class="mono">' + escapeHtml(where(k)) + '</td></tr>').join('')
    + '</table></div>';
}
// What this review changes. Conjecture is two things on one screen when the project is its own
// repository: the tool (its code and the foundation it ships), and a system it assures. Proposals only
// ever change the second.
function asReviewScope(sc) {
  const name = window._asProject || 'this project';
  return '<p class="muted" data-testid="review-scope" style="font-size:12px;margin:.35rem 0 0"><strong>What this reviews:</strong> changes to the assurance knowledge of '
    + '<strong>' + escapeHtml(name) + '</strong>: its <span class="mono">conjecture.yaml</span> and the files it names' + (sc.root ? ' under <span class="mono">' + escapeHtml(sc.root) + '</span>' : '')
    + '. Agents propose; you decide. Accepting records your decision, applying writes the change to that file, and nothing is committed.'
    + (sc.is_conjecture_itself ? ' <strong>This project is Conjecture\u2019s own repository:</strong> here Conjecture is the system under assurance, and these proposals change the rules and checks it is held to, not how it works.' : '')
    + ' Changes to Conjecture itself (its code, and the foundation it ships: packs, check catalog, vocabulary) are commits to the Conjecture repository and are not reviewed here.</p>';
}
// A reason names the step it waits for by id; within a set, say its step number.
function asStepRef(reason) {
  return String(reason || '').replace(/prop_[A-Za-z0-9_]+/g, id => (window._asStepNo || {})[id] ? 'step ' + window._asStepNo[id] : id);
}
// Review (console-assurance-lifecycle.md §9): a decision inbox. The list names each decision in the terms it is
// made in; the pane beside it says what changes, why, on what sources and what accepting means, with
// the decision's own action. Files, payloads, diffs and ids are one step away under Technical details.
// The records are the proposal store's; this page only presents them and sends the person's decision.
// The same renderer serves a class where its decisions arise (baseline proposals in System & Baseline).
// Review classes group a decision by what accepting it changes. They are not the four assurance domains,
// so their labels avoid the domain names (Governance, and Knowledge, the grounding domain's key).
const AS_REVIEW_CLASS = { baseline: 'System baseline', knowledge: 'Failure modes & rules', assurance: 'Verdicts', governance: 'Release & campaigns' };
const AS_REVIEW_CLASS_TIP = {
  baseline: 'Changes the record of what the system is: the project file, observed capabilities and surfaces, discovery gaps, host bindings, journeys.',
  knowledge: 'Changes the project\u2019s knowledge: failure modes, constitution rules, the links between them and their checks, alignments, classifications, skills.',
  assurance: 'Records a judgement on a finding, failure mode or rule: confirmed, false positive, inconclusive or mitigated.',
  governance: 'Changes what a release or a change is held to: release criteria and campaigns.' };
// The action a person takes on a proposal of each kind, named for what it does.
const AS_PROPOSAL_ACT = { classification: 'Accept classification', project_file: 'Accept baseline', failure_mode: 'Adopt failure mode', rule: 'Adopt rule', guards: 'Adopt guard links',
  verified_by: 'Accept binding', campaign: 'Create campaign', release_criteria: 'Adopt release criteria', host: 'Accept host binding',
  skill: 'Adopt skill', verdict: 'Record verdict', journey: 'Accept journey', observed_capability: 'Confirm observation',
  observed_surface: 'Confirm observation', observation_gap: 'Confirm open question', alignment: 'Accept alignment' };
// What each status means to the person reading the pane.
const AS_REVIEW_STATUS = { proposed: 'Pending review', accepted: 'Accepted, not applied', applied: 'Applied', rejected: 'Rejected',
  superseded: 'Superseded', withdrawn: 'Withdrawn' };
const asHuman = s => { s = String(s || '').replace(/[_-]+/g, ' ').trim(); return s ? s[0].toUpperCase() + s.slice(1) : ''; };
const asBase = p => String(p || '').split('/').pop().replace(/\.(ya?ml|json)$/, '');
// A proposal that writes a file is applied in the act of accepting it; the others are accepted as they are.
const asWrites = p => !['verdict', 'journey', 'host', 'release_criteria'].includes(p.kind);

// What a project-file proposal changes, from the server's reading of the current and proposed file.
function asEffectParts(e) {
  const rows = [], s = (e && e.sources) || {}, c = (e && e.checks) || {}, k = (e && e.parts) || {};
  (s.added || []).forEach(x => rows.push(['+', asHuman(asBase(x.path)) + ' declarations', x.path, 'New source']));
  (s.removed || []).forEach(x => rows.push(['−', asHuman(asBase(x.path)) + ' declarations', x.path, 'Source removed']));
  (c.added || []).forEach(x => rows.push(['+', 'Check ' + asHuman(x), x, 'Bound']));
  (c.changed || []).forEach(x => rows.push(['~', 'Check ' + asHuman(x), x, 'Rebound']));
  (c.removed || []).forEach(x => rows.push(['−', 'Check ' + asHuman(x), x, 'Unbound']));
  (k.added || []).forEach(x => rows.push(['+', asHuman(x), x, 'Added']));
  (k.changed || []).forEach(x => rows.push(['~', asHuman(x), x, 'Changed']));
  (k.removed || []).forEach(x => rows.push(['−', asHuman(x), x, 'Removed']));
  return rows;
}
function asEffectCounts(e) {
  const added = ((e && e.sources) || {}).added || [], links = {};
  let entries = 0;
  added.forEach(x => { entries += x.entries || 0; Object.entries(x.links || {}).forEach(([k, n]) => links[k] = (links[k] || 0) + n); });
  return { sources: added.length, entries: entries, links: links };
}
function asProposalTitle(p) {
  const pl = p.payload || {};
  if (pl.title) return String(pl.title);
  switch (p.kind) {
    case 'project_file': {
      const rows = asEffectParts(p.effect);
      if (rows.length === 1 && rows[0][3] === 'New source') return 'Adopt ' + asHuman(asBase(rows[0][2])).toLowerCase() + ' source';
      if (rows.length === 1) return asHuman(rows[0][3]) + ': ' + rows[0][1].toLowerCase();
      return rows.length ? 'Revise the declaration' : 'Revised project file';
    }
    case 'failure_mode': return pl.name || asHuman(pl.id);
    case 'rule': return pl.name || asHuman(pl.id);
    case 'classification': return 'Classify ' + (pl.entries || []).length + ' ' + ((pl.entries || []).length === 1 ? 'entry' : 'entries') + ' by domain';
    case 'guards': return asHuman(pl.rule) + ' \u2014 guards against ' + ((pl.failure_modes || []).length === 1 ? 'a failure mode' : (pl.failure_modes || []).length + ' failure modes');
    case 'verified_by': return 'Verification for ' + asHuman(pl.target).toLowerCase();
    case 'campaign': return pl.name || asHuman(pl.id) || 'New campaign';
    case 'campaign_retirement': return 'Retire ' + asHuman(pl.campaign).toLowerCase();
    // Two sides that often share a name: say whose each one is, or the title reads as a tautology.
    case 'alignment': return pl.relation === 'no_counterpart' ? 'Foundation ' + (pl.target_type || 'obligation') + ' \u201c' + asHuman(pl.target).toLowerCase() + '\u201d: no project rule'
      : 'Project rule \u201c' + asHuman(pl.rule).toLowerCase() + '\u201d ' + String(pl.relation || '').replace(/_/g, ' ') + (pl.extent === 'partial' ? ' in part' : '') + ' the foundation ' + (pl.target_type || 'obligation') + ' \u201c' + asHuman(pl.target).toLowerCase() + '\u201d';
    case 'release_criteria': return 'Release criteria';
    case 'host': return 'Host bindings';
    case 'verdict': return asHuman(pl.subject_key) + ': ' + String(pl.disposition || '').replace(/_/g, ' ');
    case 'observed_capability': return asHuman(pl.capability) + (pl.state ? ' — ' + pl.state : '');
    case 'observed_surface': return pl.name || 'Way into the system';
    case 'skill': return asHuman(pl.name);
    case 'journey': return pl.name || asHuman(pl.id);
    default: return AS_PROPOSAL_KIND[p.kind] || p.kind;
  }
}
// The line under a title in the list: what the decision is about, counted.
function asProposalSub(p) {
  const pl = p.payload || {}, n = (x, one, many) => x + ' ' + (x === 1 ? one : many);
  if (p.kind === 'project_file') {
    const c = asEffectCounts(p.effect), l = Object.values(c.links).reduce((a, b) => a + b, 0);
    if (c.sources) return n(c.entries, 'entry', 'entries') + (l ? ' · ' + n(l, 'link', 'links') : '');
    return n(asEffectParts(p.effect).length, 'change', 'changes') + ' to the declaration';
  }
  if (p.kind === 'guards') return p.relation ? asRelationshipScope(p.relation) : 'Rule and failure modes';
  if (p.kind === 'verified_by') return pl.target + ' \u00b7 ' + n((pl.checks || []).length, 'test', 'tests');
  if (p.kind === 'campaign') return 'New campaign';
  if (p.kind === 'campaign_retirement') return 'Retire a campaign \u00b7 ' + String(pl.reason || '').slice(0, 80);
  if (p.kind === 'alignment') return 'Project rule ' + pl.rule + ' \u2192 foundation ' + (pl.target_type || 'obligation') + ' ' + pl.target;
  if (p.kind === 'rule') return (pl.principle ? String(pl.principle).slice(0, 80) : 'Constitution rule') + ((pl.from || []).length ? ' \u00b7 stated in ' + pl.from.join(', ') : '');
  return AS_PROPOSAL_KIND[p.kind] || p.kind;
}
// One sentence: what the proposal does.
function asProposalLead(p) {
  const pl = p.payload || {};
  switch (p.kind) {
    case 'project_file': return (asEffectCounts(p.effect).sources ? 'Declare an additional knowledge source in the project file.' : 'Revise how this system is declared.');
    case 'verified_by': return '';
    case 'guards': return '';
    case 'rule': return pl.principle || 'Add a rule to the engineering constitution.';
    case 'failure_mode': return pl.definition || 'Add a failure mode to the project’s registry.';
    default: return (AS_PROPOSAL_KIND_HELP[p.kind] || [''])[0];
  }
}
// Where a term comes from: Conjecture's foundation ontology, an adopted pack, or the project's own knowledge.
const AS_ORIGIN = { foundation: ['\u25c6', 'Foundation', '#5b21b6', '#f5f3ff'], pack: ['\u25a3', 'Pack', '#92400e', '#fffbeb'], project: ['\u25cf', 'Your project', '#1d4ed8', '#eff6ff'] };
// Each ontology verb in plain words: what the recorded association says, and that it is only that.
const AS_VERB_GLOSS = { verified_by: 'is verified by', guards: 'guards against' };
const AS_TERM_KIND = { failure_mode: 'failure mode', anti_pattern: 'anti-pattern', rule: 'constitution rule', test: 'test', negative_verification_scenario: 'counterexample', knowledge: 'knowledge entry' };
function asOriginBadge(origin, kind, section) {
  const o = AS_ORIGIN[origin] || AS_ORIGIN.project;
  return '<span data-testid="term-origin" data-origin="' + escapeHtml(origin || 'project') + '" style="display:inline-block;font-size:11px;padding:.05rem .4rem;border-radius:.4rem;color:' + o[2] + ';background:' + o[3] + ';white-space:nowrap">'
    + o[0] + ' ' + o[1] + (kind ? ' \u00b7 ' + escapeHtml(AS_TERM_KIND[kind] || String(kind).replace(/_/g, ' ')) : '') + (section ? ' (' + escapeHtml(section) + ')' : '') + '</span>';
}
function asTerm(t) {
  const test = t.kind === 'test', parts = test ? String(t.id).split('::') : [];
  const label = test ? (parts[1] || 'Whole module: ' + String(t.id).split('/').pop()) : (t.name || asHuman(t.id));
  const id = test ? parts[0] : t.id;
  const link = t.kind === 'failure_mode' || t.kind === 'negative_verification_scenario' || t.kind === 'knowledge' ? '#/mode/' + encodeURIComponent(t.id) : '';
  return '<div data-testid="relation-term" style="padding:.3rem 0">' + asOriginBadge(t.origin, t.kind, t.kind === 'rule' ? t.section : '') + (t.exists === false ? ' ' + asChip('new', '#991b1b', '#fef2f2') : '')
    + '<div style="font-size:13px;font-weight:600;margin-top:.15rem">' + (link ? '<a href="' + link + '">' + escapeHtml(label) + '</a>' : escapeHtml(label)) + '</div>'
    + '<code class="mono muted" style="font-size:12px">' + escapeHtml(id) + '</code>'
    + (t.source ? '<div class="muted" data-testid="term-source" style="font-size:11px">defined in <span class="mono">' + escapeHtml(t.source) + '</span></div>' : '')
    + ((t.references || []).length ? '<div data-testid="term-references" style="font-size:11px;margin-top:.2rem"><span class="muted">References Conjecture reference knowledge:</span> '
      + t.references.map(a => escapeHtml(a.reads_as) + ' <a href="#/mode/' + encodeURIComponent(a.id) + '">' + escapeHtml(a.name || asHuman(a.id)) + '</a>'
        + ' <span class="muted">(' + escapeHtml(AS_TERM_KIND[a.kind] || String(a.kind || 'entry').replace(/_/g, ' ')) + ', '
        + (a.held_by === 'foundation' ? 'foundation' : escapeHtml(asHuman(a.held_by).toLowerCase()) + ' pack' + (a.in_project ? ', adopted' : ', referenced, not adopted')) + ')</span>').join('; ') + '</div>' : '')
    + '</div>';
}
// A link proposal as the statement it asks the person to accept: subject, the ontology's verb, objects.
// Which of the three relationships a link is: within the project's own knowledge, from the project to
// Conjecture's reference knowledge (foundation or pack), or a correspondence between the two.
// A relation that states the two say the same thing, or one is the other's narrower form, is a
// correspondence; any other relation from the project to reference knowledge is a reference.
const AS_CORRESPONDENCE = ['specialises', 'equivalent_to', 'extends', 'conflicts_with', 'adopts'];
const AS_RELATION_KIND = {
  within: 'Within your project\u2019s knowledge',
  reference: 'Your project \u2192 Conjecture reference knowledge',
  correspondence: 'Correspondence between Conjecture and your project',
  library: 'Within Conjecture reference knowledge'};
function asRelationKind(fromRef, toRef, type) {
  if (!fromRef && !toRef) return 'within';
  if (fromRef && toRef) return 'library';
  if (AS_CORRESPONDENCE.includes(type)) return 'correspondence';
  return fromRef ? 'correspondence' : 'reference';
}
function asRelationshipScope(rel) {
  const ref = t => t.origin === 'foundation' || t.origin === 'pack', objs = rel.objects || [];
  if (!ref(rel.subject) && objs.every(t => !ref(t))) return AS_RELATION_KIND.within;
  if (!ref(rel.subject) && objs.every(ref)) return AS_RELATION_KIND[asRelationKind(false, true, rel.type)];
  return AS_RELATION_KIND.correspondence;
}
function asRelation(rel) {
  return '<div data-testid="proposal-relation" style="margin-top:.6rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.4rem .7rem">'
    + '<div class="muted" data-testid="relationship-scope" style="font-size:11px;margin-bottom:.1rem">' + escapeHtml(asRelationshipScope(rel)) + '</div>'
    + asTerm(rel.subject)
    + '<div data-testid="relation-verb" data-verb="' + escapeHtml(rel.verb) + '" style="font-size:12px;margin:.2rem 0 .2rem .4rem" class="muted">\u2502<br>\u2514\u2500 <strong style="color:#202124">' + escapeHtml(rel.reads_as || AS_VERB_GLOSS[rel.verb] || rel.verb) + '</strong></div>'
    + '<div style="margin-left:1.2rem">' + rel.objects.map(asTerm).join('') + '</div></div>';
}
// The lead with the subject named exactly: its id in code font, linked, and what it is and where it is
// defined, so a person can tell an existing entry from a new one and the claim from its subject.
function asProposalLeadHtml(p) {
  const pl = p.payload || {}, id = x => '<a href="#/mode/' + encodeURIComponent(x) + '"><code class="mono" data-testid="proposal-subject">' + escapeHtml(x) + '</code></a>';
  const lt = p.link_target || {}, what = lt.kind === 'rule' ? 'rule' : lt.kind === 'knowledge' ? 'entry' : 'failure mode';
  const where = lt.file ? ', defined in <span class="mono">' + escapeHtml(lt.file) + '</span>' : '';
  if (p.relation && p.kind === 'verified_by') return 'Proposes linking an existing ' + (AS_TERM_KIND[p.relation.subject.kind] || 'entry') + ' to ' + ((pl.checks || []).length === 1 ? 'the test that proves it' : 'the tests that prove it') + '. This is an association the agent drew; it proves nothing until the tests run.';
  if (p.relation && p.kind === 'guards') {
    const r = p.relation, own = [r.subject, ...r.objects].every(t => t.origin === 'project' && t.exists !== false);
    const n = 1 + r.objects.length, words = { 2: 'Both entries', 3: 'All three entries', 4: 'All four entries', 5: 'All five entries' };
    return 'Establishes which failure ' + (r.objects.length === 1 ? 'mode' : 'modes') + ' this rule is intended to prevent. '
      + (own ? (words[n] || 'All ' + n + ' entries') + ' already exist in your project; only their relationships are new.'
        : 'Entries marked new or from Conjecture are named below.');
  }
  return escapeHtml(asProposalLead(p));
}
// What accepting means, in consequences; the last line says what accepting does not establish.
function asProposalMeans(p) {
  const pl = p.payload || {};
  if (p.kind === 'project_file') {
    const e = p.effect || {}, b = e.baseline || {}, c = asEffectCounts(e), out = ['The project file is written as proposed.'];
    if (c.sources) out.push('Conjecture reads the relationships the source declares; each keeps the source as its provenance.');
    out.push('The declaration becomes ' + (b.next ? 'baseline version ' + b.next : 'the next baseline version') + '.');
    if (c.sources || ((e.checks || {}).added || []).length || ((e.checks || {}).changed || []).length || ((e.checks || {}).removed || []).length)
      out.push('Campaign plans that read the changed sources or checks ask to be confirmed again.');
    return [out, 'Declaring relationships does not establish that any failure mode is handled: the next full run settles that.'];
  }
  if (p.kind === 'verified_by') return [['The association is recorded: these tests are the proof for ' + asHuman(pl.target).toLowerCase() + '.', 'The posture counts it proven when they pass in the latest full run.'], 'Accepting does not judge whether they pass.'];
  if (p.kind === 'guards') return [['The rule is recorded as preventing ' + ((pl.failure_modes || []).length === 1 ? 'this failure mode' : 'these ' + (pl.failure_modes || []).length + ' failure modes') + ', in your constitution.', 'If the rule is later weakened or removed, these failure modes show as exposed.'], 'Accepting records intent, not effect: verification determines whether the rule actually prevents them.'];
  if (p.kind === 'release_criteria' || p.kind === 'host') return [['Recorded as your standard.', 'Copy it into the project file and commit it; until then it has no effect.'], ''];
  if (p.kind === 'campaign') return [['The campaign is created as a draft.'], 'Its plan is confirmed separately.'];
  if (p.kind === 'campaign_retirement') return [['The campaign is marked retired and stops governing anything.', 'Its plans and executions are kept.'], 'Nothing is deleted.'];
  if (p.kind === 'verdict') return [['Recorded on the verdict ledger, which is append-only.'], 'A later verdict supersedes it.'];
  return [[(AS_PROPOSAL_KIND_HELP[p.kind] || ['', ''])[1]].filter(Boolean), ''];
}
function asStatusChip(p) {
  const st = AS_PROPOSAL_STATE[p.status] || [p.status, '#52525b', '#f4f4f5'];
  return '<span data-testid="proposal-status">' + asChip(AS_REVIEW_STATUS[p.status] || st[0], st[1], st[2]) + '</span>';
}
// A decision in the list: one proposal, a change set (its steps in order), or a bundle of links of
// one kind filed together. A bundle and a set keep one decision per proposal in the pane.
function asReviewItems(shown, r) {
  const byId = {}; shown.forEach(p => byId[p.id] = p);
  const out = [], used = new Set();
  (r.change_sets || []).forEach(c => { const ms = c.members.map(id => byId[id]).filter(Boolean);
    if (!ms.length) return; ms.forEach(p => used.add(p.id));
    out.push({ key: 'set:' + c.id, kind: 'set', title: c.title, sub: ms.length + ' steps, decided in order', cls: ms[0].review_class, members: ms, set: c }); });
  const bundles = {};
  shown.filter(p => !used.has(p.id)).forEach(p => {
    if (p.kind === 'verified_by' && p.status === 'proposed') { (bundles[p.author || 'agent'] = bundles[p.author || 'agent'] || []).push(p); return; }
    out.push({ key: p.id, kind: 'one', title: asProposalTitle(p), sub: asProposalSub(p), cls: p.review_class, members: [p] });
  });
  Object.entries(bundles).forEach(([who, ms]) => out.push(ms.length === 1
    ? { key: ms[0].id, kind: 'one', title: asProposalTitle(ms[0]), sub: asProposalSub(ms[0]), cls: ms[0].review_class, members: ms }
    : { key: 'links:' + who, kind: 'bundle', title: 'Verification bindings', sub: ms.length + ' proposed relationships', cls: ms[0].review_class, members: ms }));
  const order = Object.keys(AS_REVIEW_CLASS);
  return out.sort((a, b) => order.indexOf(a.cls || 'baseline') - order.indexOf(b.cls || 'baseline'));
}
function asReviewTechnical(p) {
  return '<details data-testid="proposal-technical" style="margin-top:.6rem"><summary style="cursor:pointer;font-size:12px">Technical details</summary>'
    + '<div style="font-size:12px;margin-top:.3rem" class="muted">Proposal <span class="mono" data-testid="proposal-id">' + escapeHtml(p.id) + '</span> · '
    + escapeHtml(AS_PROPOSAL_KIND[p.kind] || p.kind) + ' · version ' + escapeHtml(String(p.version || 1))
    + (p.decided_by ? ' · decided by ' + escapeHtml(p.decided_by) + ' ' + escapeHtml((p.decided_at || '').slice(0, 16).replace('T', ' ')) : '') + '</div>'
    + (p.note ? '<div class="muted" style="font-size:12px;margin-top:.2rem">Note: ' + escapeHtml(p.note) + '</div>' : '')
    + ((p.history || []).length ? '<div class="muted" data-testid="proposal-history" style="font-size:12px;margin-top:.2rem">Earlier: ' + p.history.map(x => escapeHtml(x.status) + ' ' + escapeHtml((x.decided_at || '').slice(0, 10)) + (x.note ? ' (' + escapeHtml(x.note) + ')' : '')).join(' · ') + ', then reopened</div>' : '')
    + (asWrites(p) && ['proposed', 'accepted'].includes(p.status) ? '<button type="button" class="secondary" data-prop-preview="' + escapeHtml(p.id) + '" data-testid="proposal-preview" style="margin-top:.4rem">Inspect file changes</button><div data-prop-diff="' + escapeHtml(p.id) + '"></div>' : '')
    + '<pre class="mono" style="font-size:.72rem;color:#27272a;opacity:1;background:#fafafa;border-radius:.5rem;padding:.5rem;max-height:16rem;overflow:auto;margin:.4rem 0 0">'
    + escapeHtml((p.kind === 'project_file' || p.kind === 'release_criteria') ? (p.payload || {}).content || '' : JSON.stringify(p.payload, null, 2)) + '</pre></details>';
}
function asReviewActions(p) {
  const id = escapeHtml(p.id), canReopen = (p.status === 'accepted' && p.kind !== 'verdict') || p.status === 'rejected';
  let h = '';
  if (p.status === 'proposed' && !p.waits_for) h += '<button type="button" class="secondary" data-prop-decide="rejected" data-prop-id="' + id + '">Reject</button>'
    + (asWrites(p) ? '<button type="button" data-prop-act="' + id + '" data-prop-waiting="1" data-testid="proposal-act">' + escapeHtml(AS_PROPOSAL_ACT[p.kind] || 'Accept') + '</button>'
      : '<button type="button" data-prop-decide="accepted" data-prop-id="' + id + '" data-testid="proposal-act">' + escapeHtml(AS_PROPOSAL_ACT[p.kind] || 'Accept') + '</button>');
  else if (p.status === 'proposed') h += '<button type="button" class="secondary" data-prop-decide="rejected" data-prop-id="' + id + '">Reject</button>';
  if (p.status === 'accepted' && asWrites(p)) h += '<button type="button" data-prop-act="' + id + '" data-testid="proposal-act">Apply</button>';
  if (canReopen) h += '<button type="button" class="secondary" data-prop-decide="reopened" data-prop-id="' + id + '" data-testid="proposal-reopen">Reopen</button>';
  return h ? '<div class="row" data-testid="proposal-actions" style="gap:.4rem;justify-content:flex-end;margin-top:.7rem">' + h + '</div><div data-prop-out="' + id + '"></div>' : '';
}
// One proposal in full: the decision, its consequences and its sources, then the technical record.
function asReviewProposal(p, compact) {
  const pl = p.payload || {}, means = asProposalMeans(p), sec = t => '<div style="font-size:13px;font-weight:600;margin-top:.7rem">' + t + '</div>';
  let h = '<div data-testid="proposal-' + escapeHtml(p.id) + '"' + (compact ? ' class="card" style="margin:.5rem 0 0"' : '') + '>';
  h += '<div class="row" style="justify-content:space-between;gap:.5rem;align-items:flex-start"><div>'
    + (compact ? '<strong data-testid="proposal-name" style="font-size:13px">' + escapeHtml(asProposalTitle(p)) + '</strong>'
      : '<div class="muted" style="font-size:12px">' + escapeHtml(AS_REVIEW_CLASS[p.review_class] || '') + ' · ' + escapeHtml(AS_PROPOSAL_KIND[p.kind] || p.kind) + '</div>'
        + '<div data-testid="proposal-name" style="font-size:17px;font-weight:600;margin-top:.15rem">' + escapeHtml(asProposalTitle(p)) + '</div>')
    + '<div class="muted" style="font-size:12px">Proposed by ' + escapeHtml(p.author || 'an agent') + ' · ' + escapeHtml(asWhen((p.proposed_at || '').slice(0, 10)) || (p.proposed_at || '').slice(0, 10)) + '</div>'
    + asObserverBadge(pl) + '</div>'
    + asStatusChip(p) + '</div>';
  h += '<p data-testid="proposal-lead" style="font-size:13px;margin:.5rem 0 0">' + asProposalLeadHtml(p) + '</p>';
  if (p.kind === 'project_file' && p.effect && p.effect.readable) {
    const c = asEffectCounts(p.effect), rows = asEffectParts(p.effect), tile = (n, l) => '<div style="flex:1;min-width:6rem;background:#f4f4f5;border-radius:.6rem;padding:.5rem .7rem"><div style="font-size:20px;font-weight:600">' + n + '</div><div class="muted" style="font-size:12px">' + escapeHtml(l) + '</div></div>';
    if (c.sources) h += '<div class="row" data-testid="proposal-effect-counts" style="gap:.5rem;margin-top:.6rem">' + tile(c.sources, c.sources === 1 ? 'Source added' : 'Sources added') + tile(c.entries, 'Registry entries')
      + Object.entries(c.links).map(([k, n]) => tile(n, asHuman(k) + ' links')).join('') + '</div>';
    h += sec('Proposed change') + '<div data-testid="proposal-effect">' + (rows.length ? rows.map(x => '<div class="row" style="justify-content:space-between;gap:.5rem;padding:.35rem 0;border-bottom:1px solid #f4f4f5"><div><span class="mono" style="color:' + (x[0] === '+' ? '#166534' : x[0] === '~' ? '#92400e' : '#991b1b') + '">' + x[0] + '</span> <strong style="font-size:13px">' + escapeHtml(x[1]) + '</strong><div class="muted mono" style="font-size:12px">' + escapeHtml(x[2]) + '</div></div><span class="muted" style="font-size:12px">' + escapeHtml(x[3]) + '</span></div>').join('')
      : '<div class="muted" style="font-size:12px">No change to the declaration.</div>') + '</div>';
  } else if (p.relation) {
    h += asRelation(p.relation);
  } else if (p.kind === 'classification' && (pl.entries || []).length) {
    const dl = d => d === AS_CROSS_DOMAIN ? 'Cross-domain' : ((AS_DIMS[d] || {}).label || d);
    h += sec('Classification') + '<table data-testid="proposal-classification" style="width:100%;font-size:12px;border-collapse:collapse">'
      + pl.entries.map(e => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.25rem .4rem .25rem 0"><a href="#/mode/' + encodeURIComponent(e.id) + '">' + escapeHtml(asHuman(e.id)) + '</a></td>'
        + '<td style="padding:.25rem .4rem;white-space:nowrap"><strong>' + escapeHtml(dl(e.primary_domain)) + '</strong>' + ((e.related_domains || []).length ? ' + ' + escapeHtml(e.related_domains.map(dl).join(', ')) : '') + '</td>'
        + '<td class="muted" style="padding:.25rem 0">' + escapeHtml(e.reason || '') + '</td></tr>').join('') + '</table>';
  } else if (p.kind === 'guards' && (pl.failure_modes || []).length) {
    h += sec('Failure modes it is meant to prevent') + '<div style="font-size:13px">' + pl.failure_modes.map(m => '<a href="#/mode/' + encodeURIComponent(m) + '">' + escapeHtml(asHuman(m)) + '</a>').join(', ') + '</div>';
  } else if (p.kind === 'verified_by' && (pl.checks || []).length) {
    h += sec('Tests') + pl.checks.map(t => '<div class="mono" style="font-size:12px">' + escapeHtml(t) + '</div>').join('')
      + ((p.link_target || {}).file ? '<div class="muted" style="font-size:12px;margin-top:.2rem">Written to ' + escapeHtml(p.link_target.file) + '</div>' : '');
  }
  if (p.rationale) h += sec('Why this is proposed') + '<p data-testid="proposal-why" style="font-size:13px;margin:.2rem 0 0">' + escapeHtml(p.rationale) + '</p>';
  if (pl.source_section) h += '<div data-testid="proposal-source" style="font-size:12px;margin-top:.3rem"><strong>Comes from</strong> <span class="mono">' + escapeHtml(pl.source_section) + '</span>'
    + ((pl.guards || []).length ? ' · meant to prevent ' + pl.guards.map(g => '<span class="mono">' + escapeHtml(g) + '</span>').join(', ') : '') + '</div>';
  if (p.status === 'proposed' && means[0].length) h += sec('What accepting means') + '<ul data-testid="proposal-decides" style="font-size:13px;margin:.2rem 0 0;padding-left:1.1rem">' + means[0].map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>'
    + (means[1] ? '<div class="muted" style="font-size:12px;margin-top:.2rem">' + escapeHtml(means[1]) + '</div>' : '');
  if (p.waits_for) h += '<div data-testid="proposal-waits" style="font-size:12px;margin-top:.5rem">' + (p.waits_for.state === 'waiting' ? 'Waits for ' : 'Blocked: ') + escapeHtml(asStepRef(p.waits_for.reason)) + '</div>';
  if (p.supersedes) h += '<div class="muted" style="font-size:12px;margin-top:.4rem">Accepting this replaces an earlier proposal, which is then marked superseded.</div>';
  if (p.status === 'superseded') h += '<div class="muted" data-testid="proposal-superseded" style="font-size:12px;margin-top:.4rem">' + (p.decided_by === 'reconciliation' ? 'Already established by a declared source; nothing is left to decide.' : 'Replaced by a later proposal a person accepted. Nothing of this one is applied.') + '</div>';
  if (p.status === 'withdrawn') h += '<div class="muted" style="font-size:12px;margin-top:.4rem">Withdrawn by its author' + (p.note ? ': ' + escapeHtml(p.note) : '.') + '</div>';
  if (p.status === 'applied') h += '<div class="muted" style="font-size:12px;margin-top:.4rem">Applied to ' + escapeHtml(p.applied_to || '') + '. To undo it, revert that change in the repository.</div>';
  if ((p.evidence || []).length) h += '<details data-testid="proposal-sources" style="margin-top:.6rem"><summary style="cursor:pointer;font-size:12px">Supporting sources (' + p.evidence.length + ')</summary>'
    + p.evidence.map(e => '<div class="mono" style="font-size:12px;margin-top:.2rem">' + escapeHtml(e) + '</div>').join('') + '</details>';
  return h + asReviewTechnical(p) + asReviewActions(p) + '</div>';
}
function asReviewDetail(it) {
  if (!it) return '<div class="muted" style="font-size:13px">Nothing to decide under this filter.</div>';
  if (it.kind === 'one') return asReviewProposal(it.members[0], false);
  const w = it.members.filter(p => p.status === 'proposed').length;
  return '<div class="muted" style="font-size:12px">' + escapeHtml(AS_REVIEW_CLASS[it.cls] || '') + (it.kind === 'set' ? ' · Change set' : '') + '</div>'
    + '<div class="row" style="justify-content:space-between;gap:.5rem"><div data-testid="proposal-name" style="font-size:17px;font-weight:600;margin-top:.15rem">' + escapeHtml(it.title) + '</div>'
    + asChip(w ? w + ' of ' + it.members.length + ' pending' : 'all decided', w ? '#1d4ed8' : '#166534', w ? '#eff6ff' : '#f0fdf4') + '</div>'
    + (it.set && it.set.summary ? '<p style="font-size:13px;margin:.4rem 0 0">' + escapeHtml(it.set.summary) + '</p>' : '')
    + '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + (it.kind === 'set' ? 'Decide the steps one by one in order, or together: accepting all decides each in order as you read it and writes each to its file; rejecting all needs a reason.' : 'Each is decided on its own.') + '</p>'
    + (it.kind === 'set' && w > 1 ? '<div class="row" data-testid="change-set-actions" style="gap:.4rem;justify-content:flex-end;margin-top:.5rem">'
      + '<input data-set-note="' + escapeHtml(it.set.id) + '" data-testid="change-set-note" placeholder="Why (needed to reject all)" style="flex:1;font-size:12px">'
      + '<button type="button" class="secondary" data-set-decide="rejected" data-set-id="' + escapeHtml(it.set.id) + '" data-testid="change-set-reject">Reject all ' + w + '</button>'
      + '<button type="button" data-set-decide="accepted" data-set-id="' + escapeHtml(it.set.id) + '" data-testid="change-set-accept">Accept all ' + w + '</button></div>'
      + '<div data-set-out="' + escapeHtml(it.set.id) + '"></div>' : '')
    + it.members.map(p => asReviewProposal(p, true)).join('');
}
async function asProposals(o) {
  o = o || {};
  const box = document.getElementById(o.box || 'asProposals');
  if (!box) return;
  const again = () => asProposals(o);
  // One rendering at a time, so a proposal's controls exist once on the page.
  const other = document.getElementById(o.box ? 'asProposals' : 'asBaselineReview'); if (other) other.innerHTML = '';
  // A failed read is said, never shown as an empty inbox: "0 waiting" would claim nothing needs a decision.
  const r = await fetch('/api/proposals' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : ''))
    .then(x => x.json().then(j => x.ok ? j : { failed: j.error || ('the console answered ' + x.status) }))
    .catch(() => ({ failed: 'the console did not answer (it may be restarting)' }));
  if (r.failed) {
    box.innerHTML = '<div class="card" data-testid="review-load-failed"><strong>The proposals could not be read</strong><p class="muted" style="font-size:13px;margin:.3rem 0">'
      + escapeHtml(r.failed) + '. Nothing is shown rather than an empty inbox. <button type="button" class="secondary" data-review-retry>Try again</button></p></div>';
    box.querySelector('[data-review-retry]').onclick = again;
    return;
  }
  const all = (r.items || []).slice().reverse(), view = o.cls ? '' : (window._asReviewView || ''), cls = o.cls || (view === 'drafts' ? '' : window._asReviewClass || '');
  const items = all.filter(p => !cls || p.review_class === cls), open = items.filter(p => p.status === 'proposed');
  window._asPropVersion = Object.fromEntries((r.items || []).map(p => [p.id, p.version]));
  window._asStepNo = {}; (r.change_sets || []).forEach(c => c.members.forEach((id, i) => window._asStepNo[id] = i + 1));
  const f = window._asInboxFilter || 'waiting';
  const inFilter = p => f === 'all' || (f === 'waiting' ? p.status === 'proposed' : f === 'closed' ? ['superseded', 'withdrawn'].includes(p.status) : ['accepted', 'applied', 'rejected'].includes(p.status));
  const shown = items.filter(inFilter), list = asReviewItems(shown, r);
  const selKey = o.cls ? 'b' : 'r', sel = list.find(x => x.key === (window._asReviewSel || {})[selKey]) || list[0];
  const count = k => all.filter(p => p.status === 'proposed' && (!k || p.review_class === k)).length;
  const tab = (k, l, n, on) => '<button type="button" class="' + (on ? '' : 'secondary') + '" ' + k + '>' + l + (n ? ' · ' + n : '') + '</button>';
  let h = '<div class="card" data-testid="' + (o.cls ? 'review-inbox-' + o.cls : 'review-inbox') + '">';
  if (!o.cls) {
    const tile = (n, l, k) => '<div data-testid="review-count-' + k + '" style="flex:1;min-width:6rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.5rem .7rem"><div style="font-size:20px;font-weight:600">' + n + '</div><div class="muted" style="font-size:12px">' + l + '</div></div>';
    h += '<div class="row" data-testid="review-counts" style="gap:.5rem;flex-wrap:wrap">' + tile(count(''), 'Pending', 'pending')
      + Object.keys(AS_REVIEW_CLASS).filter(k => count(k)).map(k => tile(count(k), AS_REVIEW_CLASS[k], k)).join('') + '</div>';
    h += '<div class="muted" style="font-size:12px;margin-top:.6rem">Decisions by what accepting them changes</div><div class="row" data-testid="review-classes" style="gap:.35rem;flex-wrap:wrap;margin-top:.25rem">'
      + tab('data-review-class="" data-testid="review-class-all"', 'All', 0, !cls && view !== 'drafts')
      + Object.keys(AS_REVIEW_CLASS).map(k => tab('data-review-class="' + k + '" data-testid="review-class-' + k + '" data-tooltip="' + escapeHtml(AS_REVIEW_CLASS_TIP[k]) + '"', AS_REVIEW_CLASS[k], count(k), cls === k)).join('')
      + tab('data-review-view="drafts" data-testid="review-class-drafts" data-tooltip="Knowledge entries with no placement record yet: not proposals, but classifications a person has still to decide."', 'Draft entries', 0, view === 'drafts') + '</div>';
  }
  h += '<div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap;margin-top:.5rem"><div style="font-size:13px"><strong>' + open.length + ' waiting for a decision</strong></div>'
    + (view === 'drafts' ? '' : '<div class="row" style="gap:.3rem">' + [['waiting', 'Pending'], ['decided', 'Decided'], ['closed', 'Superseded & withdrawn'], ['all', 'All']]
      .map(([k, l]) => tab('data-inbox-filter="' + k + '" data-testid="inbox-filter-' + k + '"', l, 0, f === k)).join('') + '</div>') + '</div>';
  if (!o.cls) h += '<p class="muted" data-testid="review-where-foundation" style="font-size:12px;margin:.5rem 0 0">Review decides what comes in. The foundation is used elsewhere: applicability decides which of it applies to this system, <a href="#/system-under-assurance">Foundation alignment</a> shows how your rules correspond to it, and a <a href="#/campaigns">campaign</a> verifies it.</p>';
  if (!o.cls) h += '<details style="margin-top:.4rem"><summary class="muted" style="cursor:pointer;font-size:12px">About review</summary>' + asReviewScope(r.scope || {}) + '</details>';
  h += '</div>';
  if (view === 'drafts') {
    h += asDraftsAwaiting(await asRegistry().catch(() => ({}))) || '<div class="card muted" style="font-size:13px">No drafts are waiting.</div>';
  } else if (!items.length) {
    h += '<div class="card"><p class="muted" style="margin:0">' + (cls ? 'No proposals of this class yet.' : 'No proposals yet. Point a coding agent at this repository with the Conjecture skills or MCP server.') + '</p></div>';
  } else {
    h += '<div data-testid="review-workspace" style="display:grid;grid-template-columns:minmax(14rem,1fr) 2fr;gap:.75rem;align-items:start">'
      + '<div data-testid="review-list" style="display:flex;flex-direction:column;gap:.4rem">' + (list.length ? list.map(it => {
        const w = it.members.filter(p => p.status === 'proposed').length, on = sel && it.key === sel.key;
        return '<button type="button" data-review-item="' + escapeHtml(it.key) + '" data-testid="review-item" class="secondary" style="text-align:left;display:block;width:100%;padding:.55rem .7rem;border-radius:.6rem;'
          + (on ? 'border:1px solid #2563eb;background:#eff6ff' : 'border:1px solid #e4e4e7;background:#fafafa') + '">'
          + '<div style="font-size:13px;font-weight:600;color:#202124">' + escapeHtml(it.title) + '</div>'
          + '<div class="muted" style="font-size:12px">' + escapeHtml(it.sub) + '</div>'
          + '<div class="muted" style="font-size:12px">' + escapeHtml(AS_REVIEW_CLASS[it.cls] || '') + (it.kind === 'one' && it.members[0].status !== 'proposed' ? ' · ' + escapeHtml(AS_REVIEW_STATUS[it.members[0].status] || it.members[0].status) : w && it.members.length > 1 ? ' · ' + w + ' pending' : '') + '</div></button>'; }).join('')
        : '<div class="muted" style="font-size:13px">Nothing here under this filter.</div>') + '</div>'
      + '<div class="card" data-testid="review-detail" style="margin:0">' + asReviewDetail(sel) + '</div></div>';
  }
  // Governance: the waivers, risk acceptances and release decisions on record, decided in each campaign.
  if (!o.cls && cls === 'governance') {
    const g = await fetch('/api/governance' + (window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '')).then(x => x.json()).catch(() => ({ items: [] }));
    const gk = [{ key: 'waiver', label: 'Verification waiver' }, { key: 'risk_acceptance', label: 'Risk acceptance' }, { key: 'release_decision', label: 'Release decision' }];
    h += '<div class="card" data-testid="review-governance"><div style="font-size:14px;font-weight:600">Governance decisions on record</div>'
      + '<div class="muted" style="font-size:12px">Recorded in each campaign’s workspace, with who had the authority. None changes an assurance result.</div>'
      + ((g.items || []).length ? g.items.map(x => '<div style="font-size:12px;margin-top:.2rem" class="muted">' + escapeHtml(x.campaign) + '</div>' + asGovernanceRow(x, gk, false)).join('') : '<div class="muted" style="font-size:12px;margin-top:.3rem">None recorded.</div>') + '</div>';
  }
  box.innerHTML = h;
  box.querySelectorAll('[data-review-class]').forEach(b => b.onclick = () => { window._asReviewClass = b.dataset.reviewClass; window._asReviewView = ''; again(); });
  box.querySelectorAll('[data-review-view]').forEach(b => b.onclick = () => { window._asReviewView = b.dataset.reviewView; again(); });
  box.querySelectorAll('[data-inbox-filter]').forEach(b => b.onclick = () => { window._asInboxFilter = b.dataset.inboxFilter; again(); });
  box.querySelectorAll('[data-review-item]').forEach(b => b.onclick = () => { window._asReviewSel = { ...(window._asReviewSel || {}), [selKey]: b.dataset.reviewItem }; again(); });
  const decide = (id, decision) => fetch('/api/proposals/decide', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: id, decision: decision, version: (window._asPropVersion || {})[id], project: window._asProject || '' }) }).then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
  box.querySelectorAll('[data-prop-decide]').forEach(b => b.onclick = async () => {
    b.disabled = true;
    const res = await decide(b.dataset.propId, b.dataset.propDecide);
    if (window.asRefreshWaiting) window.asRefreshWaiting();
    // A refusal says why (a role the person does not hold, a stale version): never a silent re-render.
    if (!res.ok) { b.disabled = false; b.insertAdjacentHTML('afterend', '<div data-testid="decide-error" style="font-size:12px;color:#92400e;margin-top:.3rem">' + escapeHtml(res.error || 'Not decided.') + '</div>'); return; }
    again();
  });
  // A change set decided together: every waiting step at the version shown, in order.
  box.querySelectorAll('[data-set-decide]').forEach(b => b.onclick = async () => {
    const sid = b.dataset.setId, out = box.querySelector('[data-set-out="' + sid + '"]'), note = (box.querySelector('[data-set-note="' + sid + '"]') || {}).value || '';
    const set = (r.change_sets || []).find(c => c.id === sid) || { members: [] };
    const versions = Object.fromEntries(set.members.map(id => [id, (window._asPropVersion || {})[id]]));
    b.disabled = true; out.innerHTML = '<div class="muted" style="font-size:12px;margin-top:.3rem"><span class="as-spin"></span> Deciding each step in order…</div>';
    const res = await fetch('/api/proposals/decide_set', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ change_set: sid, decision: b.dataset.setDecide, note: note, versions: versions, project: window._asProject || '' }) }).then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
    _asReg = null;
    if (window.asRefreshWaiting) window.asRefreshWaiting();
    if (!res.ok) { out.innerHTML = '<div style="font-size:12px;margin-top:.3rem" data-testid="change-set-error">' + escapeHtml(res.error || '') + ((res.decided || []).length ? ' (' + res.decided.length + ' decided before it stopped)' : '') + '</div>'; b.disabled = false; return; }
    again();
  });
  const send = body => fetch('/api/proposals/apply', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...body, project: window._asProject || '' }) })
    .then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
  const say = (out, t) => out.insertAdjacentHTML('beforeend', '<div style="font-size:12px;margin-top:.3rem">' + t + '</div>');
  // Inspecting the file change: the one file and its diff, read-only.
  box.querySelectorAll('[data-prop-preview]').forEach(b => b.onclick = async () => {
    const id = b.dataset.propPreview, out = box.querySelector('[data-prop-diff="' + id + '"]');
    b.disabled = true; out.innerHTML = '<div class="muted" style="font-size:12px;margin-top:.3rem"><span class="as-spin"></span> Preparing the change…</div>';
    const d = await send({ id: id, dry_run: true }); b.disabled = false;
    out.innerHTML = !d.ok ? '<div style="font-size:12px;margin-top:.3rem">Cannot apply: ' + escapeHtml(d.error || '') + (d.problems ? ' ' + escapeHtml(d.problems.join(' ')) : '') + '</div>'
      : '<div style="font-size:12px;margin-top:.4rem">' + (d.creates ? 'Creates ' : 'Changes ') + '<span class="mono">' + escapeHtml(d.file) + '</span></div>'
        + '<pre class="mono" data-testid="proposal-diff" style="font-size:.72rem;color:#27272a;opacity:1;background:#fafafa;border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem;max-height:20rem;overflow:auto;margin:.3rem 0 0;white-space:pre-wrap">' + escapeHtml(d.diff || '(no change)') + '</pre>';
  });
  // The decision's own action. For a proposal that writes a file, accepting and applying are one act:
  // the change is prepared, the person's acceptance is recorded, and exactly that change is written
  // (its digest), or nothing is and the reason is shown.
  box.querySelectorAll('[data-prop-act]').forEach(b => b.onclick = async () => {
    const id = b.dataset.propAct, waiting = !!b.dataset.propWaiting, out = box.querySelector('[data-prop-out="' + id + '"]');
    b.disabled = true; out.innerHTML = '';
    const d = await send({ id: id, dry_run: true });
    if (!d.ok || !d.writable) {
      say(out, 'Cannot apply: ' + escapeHtml(d.error || '') + ' ' + escapeHtml((d.problems || []).join(' ')));
      if (waiting) { out.insertAdjacentHTML('beforeend', '<button type="button" class="secondary" data-testid="proposal-accept-only" style="margin-top:.3rem">Accept without applying</button>');
        out.querySelector('[data-testid="proposal-accept-only"]').onclick = async () => { await decide(id, 'accepted'); again(); }; }
      b.disabled = false; return;
    }
    if (waiting) { const dec = await decide(id, 'accepted'); if (!dec.ok) { say(out, 'Not accepted: ' + escapeHtml(dec.error || '')); b.disabled = false; return; } }
    const res = await send({ id: id, digest: d.digest });
    if (!res.ok) { say(out, 'Accepted, but nothing was written: ' + escapeHtml(res.error || '') + (res.problems ? ' ' + escapeHtml(res.problems.join(' ')) : '')); _asReg = null; return; }
    _asReg = null;
    if (res.baseline && !res.baseline.ok) { say(out, '<span data-testid="proposal-baseline-note">Written, but not accepted as the baseline: ' + escapeHtml(res.baseline.error || '') + '</span>'); return; }
    again();
  });
}

/* ---- Vocabulary: the ontology, its argument, and each concept's relations and boundaries ---- */
const AS_CONCEPT_STATUS = { built: ['built', '#166534', '#f0fdf4'], declared: ['declared by a project', '#1e40af', '#eff6ff'], proposed: ['proposed', '#92400e', '#fffbeb'] };
let asVocabBand = '';
async function asVocabulary() {
  const box = document.getElementById('asVocabulary');
  const o = await fetch('/api/ontology').then(x => x.json()).catch(() => null);
  if (!o || !o.concepts) { box.innerHTML = '<div class="card muted">The ontology could not be read.</div>'; return; }
  const label = k => String(k).replace(/_/g, ' ');
  const types = o.relation_types || {};
  const count = st => o.concepts.filter(c => c.status === st).length;
  const otab = (new URLSearchParams((location.hash.split('?')[1]) || '')).get('tab') || 'concepts';
  const tabs = [['concepts', 'Concepts'], ['relations', 'Relations'], ['domains', 'Value domains'], ['rules', 'Rules']];
  let head = '<div class="card" data-testid="ontology-header"><div style="display:flex;gap:2rem;flex-wrap:wrap">'
    + [[o.concepts.length, 'Concepts'], [(o.bands || []).length, 'Modules'], [count('built'), 'Built concepts'], [Object.keys(types).length, 'Relation types'], [Object.keys(o.domains || {}).length, 'Value domains']]
      .map(x => '<div><div style="font-size:24px;font-weight:700">' + x[0] + '</div><div class="muted" style="font-size:12px">' + x[1] + '</div></div>').join('') + '</div>'
    + '<div class="row" style="gap:.3rem;margin-top:.6rem">' + tabs.map(t => '<button type="button" data-onto-tab="' + t[0] + '" data-testid="onto-tab-' + t[0] + '" class="' + (otab === t[0] ? '' : 'secondary') + '">' + t[1] + '</button>').join('') + '</div></div>';
  const wire = () => box.querySelectorAll('[data-onto-tab]').forEach(b => b.onclick = () => { history.replaceState(null, '', '#/vocabulary' + (b.dataset.ontoTab === 'concepts' ? '' : '?tab=' + b.dataset.ontoTab)); asVocabulary(); });
  if (otab === 'relations') {
    box.innerHTML = head + '<div class="card" data-testid="onto-relations"><strong>Relation types</strong> <span class="muted" style="font-size:12px">each read in both directions</span><table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse"><tr class="muted"><th align="left">Relation</th><th align="left">Reads</th><th align="left">Inverse</th><th align="left">Meaning</th></tr>'
      + Object.entries(types).map(([k, t]) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="mono">' + escapeHtml(k) + '</td><td>' + escapeHtml(t.says || '') + '</td><td>' + escapeHtml(t.inverse || '') + '</td><td>' + escapeHtml(t.definition || '') + '</td></tr>').join('') + '</table></div>';
    return wire();
  }
  if (otab === 'domains') {
    box.innerHTML = head + '<div class="card" data-testid="onto-domains"><strong>Value domains</strong> <span class="muted" style="font-size:12px">closed sets the code defines; a test fails if the two disagree</span><table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse"><tr class="muted"><th align="left">Domain</th><th align="left">Values</th><th align="left">Defined in</th></tr>'
      + Object.entries(o.domains || {}).map(([k, d]) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + escapeHtml(label(k)) + '</td><td>' + (d.values || []).map(v => '<span class="mono">' + escapeHtml(String(v)) + '</span>').join(' · ') + '</td><td class="mono muted">' + escapeHtml(d.source || '') + '</td></tr>').join('') + '</table></div>';
    return wire();
  }
  if (otab === 'rules') {
    box.innerHTML = head + '<div class="card" data-testid="onto-rules"><strong>Relationships between kinds of knowledge</strong> <span class="muted" style="font-size:12px">which relation may join which kinds of entry; a relation no row allows is refused when the registry loads</span>'
      + '<table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse"><tr class="muted"><th align="left">From</th><th align="left">Reads as</th><th align="left">To</th><th align="left">Relation type</th><th align="left">Carried by</th></tr>'
      + (o.knowledge_relations || []).map(r => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + escapeHtml((r.from || []).map(label).join(', ')) + '</td><td><strong>' + escapeHtml(r.reads_as || '') + '</strong></td><td>' + escapeHtml((r.to || []).map(label).join(', ')) + '</td><td class="mono">' + escapeHtml(r.type) + '</td><td class="muted">' + escapeHtml(r.via ? 'the ' + label(r.via) + ' field' : 'relations') + '</td></tr>').join('') + '</table></div>'
      + '<div class="card"><strong>The assurance argument</strong><ol style="margin:.3rem 0 0;padding-left:1.2rem;font-size:13px">' + (o.argument || []).map(a => '<li>' + escapeHtml(label(a.concept)) + ' <span class="muted">' + escapeHtml(a.asks || '') + '</span></li>').join('') + '</ol></div>';
    return wire();
  }
  let h = head + '<div class="card" data-testid="vocabulary"><strong>' + o.concepts.length + ' concepts</strong> <span class="muted" style="font-size:12px">· '
    + count('built') + ' built · ' + count('declared') + ' declared by a project · ' + count('proposed') + ' proposed</span>'
    + ((o.problems || []).length ? '<p style="font-size:12px;color:#92400e;margin:.35rem 0 0">' + o.problems.length + ' disagreement' + (o.problems.length === 1 ? '' : 's') + ' with the code: ' + escapeHtml(o.problems.slice(0, 3).join('; ')) + '</p>' : '')
    + '<p class="muted" style="font-size:12px;margin:.35rem 0 0">Agents read it with the <span class="mono">list_concepts</span> and <span class="mono">define</span> tools; on the command line, <span class="mono">conjecture ontology define &lt;term&gt;</span>.</p></div>';
  h += '<div class="card"><strong>The assurance argument</strong><p class="muted" style="font-size:12px;margin:.2rem 0 .5rem">The chain Conjecture keeps connected: why a check is necessary, which risk it addresses, what evidence it produces, and whether that evidence is sufficient.</p>'
    + '<ol style="margin:0;padding-left:1.2rem;font-size:13px">' + (o.argument || []).map(a => '<li style="margin:.15rem 0"><a href="#" data-concept="' + escapeHtml(a.concept) + '"><strong>' + escapeHtml(label(a.concept)) + '</strong></a> <span class="muted">— ' + escapeHtml(a.asks) + '</span></li>').join('') + '</ol>'
    // Around the chain: what each kind of doctrine contributes, and the question that tells it apart.
    + ((o.doctrine || []).length ? '<div data-testid="argument-doctrine" style="margin-top:.75rem;padding-top:.6rem;border-top:1px solid #f4f4f5"><strong style="font-size:13px">Around the argument: the kinds of doctrine</strong>'
      + '<p class="muted" style="font-size:12px;margin:.2rem 0 .4rem">Two questions decide most cases. Is it about the system, or about the engineering work that builds and fixes it? Is it stated as what to hold to, or as what goes wrong?</p>'
      + '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Kind</th><th align="left">About</th><th align="left">Contributes</th><th align="left">Tells it apart</th></tr>'
      + o.doctrine.map(d => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.3rem .5rem .3rem 0;white-space:nowrap"><a href="#" data-concept="' + escapeHtml(d.concept) + '"><strong>' + escapeHtml(label(d.concept)) + '</strong></a></td>'
        + '<td style="padding:.3rem .5rem .3rem 0;white-space:nowrap">' + escapeHtml(d.about || '') + '</td><td style="padding:.3rem .5rem .3rem 0">' + escapeHtml(d.says || '') + '</td><td class="muted" style="padding:.3rem 0">' + escapeHtml(d.asks || '') + '</td></tr>').join('')
      + '</table></div>' : '') + '</div>';
  h += '<div class="row" style="gap:.35rem;flex-wrap:wrap;margin:.2rem 0 .6rem">' + [{ key: '', label: 'All' }].concat(o.bands || []).map(b =>
    '<button type="button" class="' + (asVocabBand === b.key ? '' : 'secondary') + '" data-vocab-band="' + escapeHtml(b.key) + '">' + escapeHtml(b.label) + '</button>').join('') + '</div>';
  const bands = (o.bands || []).filter(b => !asVocabBand || b.key === asVocabBand);
  h += bands.map(b => '<div class="card"><strong>' + escapeHtml(b.label) + '</strong>' + o.concepts.filter(c => c.band === b.key).map(c => {
    const st = AS_CONCEPT_STATUS[c.status] || [c.status, '#202124', '#f4f4f5'];
    const inbound = o.concepts.flatMap(x => (x.relations || []).filter(r => r.to === c.key).map(r => ({ from: x.key, says: (types[r.type] || {}).inverse || r.type })));
    const rel = (c.relations || []).map(r => '<li>' + escapeHtml((types[r.type] || {}).says || r.type) + ' <a href="#" data-concept="' + escapeHtml(r.to) + '">' + escapeHtml(label(r.to)) + '</a></li>')
      .concat(inbound.map(r => '<li class="muted">' + escapeHtml(r.says) + ' <a href="#" data-concept="' + escapeHtml(r.from) + '">' + escapeHtml(label(r.from)) + '</a></li>'));
    const vals = c.domain && o.domains && o.domains[c.domain] ? o.domains[c.domain].values : null;
    return '<div data-concept-row="' + escapeHtml(c.key) + '" style="border-top:1px solid #f4f4f5;margin-top:.5rem;padding-top:.5rem">'
      + '<div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><strong style="font-size:13px">' + escapeHtml(label(c.key)) + '</strong> ' + asChip(st[0], st[1], st[2])
      + (c.also_called ? ' <span class="muted" style="font-size:12px">also called ' + escapeHtml(c.also_called.join(', ')) + '</span>' : '') + '</div>'
      + '<button type="button" class="secondary" data-concept-open="' + escapeHtml(c.key) + '">Relations</button></div>'
      + '<div style="font-size:13px;margin:.2rem 0">' + escapeHtml(c.definition) + '</div>'
      + (c.boundaries || []).map(bd => '<div style="font-size:12px;margin:.15rem 0"><span class="muted">Not ' + escapeHtml(label(bd.term)) + ':</span> ' + escapeHtml(bd.says) + '</div>').join('')
      + '<div data-concept-body="' + escapeHtml(c.key) + '" style="display:none;font-size:12px;margin-top:.3rem">'
      + (rel.length ? '<ul style="margin:.2rem 0;padding-left:1.1rem">' + rel.join('') + '</ul>' : '<span class="muted">No relations.</span>')
      + (vals ? '<div>Values: ' + vals.map(v => '<span class="mono">' + escapeHtml(String(v)) + '</span>').join(' · ') + '</div>' : '')
      + (c.where ? '<div class="muted">Where: <span class="mono">' + escapeHtml(c.where) + (c.symbol ? ' · ' + escapeHtml(c.symbol) : '') + '</span></div>' : '') + '</div></div>';
  }).join('') + '</div>').join('');
  box.innerHTML = h;
  wire();
  const open = key => { const body = box.querySelector('[data-concept-body="' + key + '"]'); if (body) body.style.display = body.style.display === 'block' ? 'none' : 'block'; return body; };
  box.querySelectorAll('[data-concept-open]').forEach(b => b.onclick = () => open(b.dataset.conceptOpen));
  box.querySelectorAll('[data-vocab-band]').forEach(b => b.onclick = () => { asVocabBand = b.dataset.vocabBand; asVocabulary(); });
  box.querySelectorAll('[data-concept]').forEach(a => a.onclick = ev => {
    ev.preventDefault();
    const key = a.dataset.concept;
    if (!box.querySelector('[data-concept-row="' + key + '"]')) { asVocabBand = ''; asVocabulary().then(() => { const r = document.querySelector('[data-concept-row="' + key + '"]'); if (r) r.scrollIntoView({ block: 'center' }); }); return; }
    const row = box.querySelector('[data-concept-row="' + key + '"]');
    const body = box.querySelector('[data-concept-body="' + key + '"]');
    if (body && body.style.display !== 'block') body.style.display = 'block';
    row.scrollIntoView({ block: 'center' });
  });
}

/* ---- Method and skills: the seven stages, the skills that serve each, the gaps ---- */
async function asSkills() {
  const box = document.getElementById('asSkills');
  const m = await fetch('/api/method').then(x => x.json()).catch(() => null);
  if (!m || !m.stages) { box.innerHTML = '<div class="card muted">The method could not be read.</div>'; return; }
  const found = (m.skills || []).filter(s => s.foundation);
  let h = '<div class="card" data-testid="method-skills"><strong>' + m.covered + ' of ' + m.total + ' stages have a skill of their own</strong>'
    + ' <span class="muted" style="font-size:12px">· ' + (m.skills || []).length + ' skills</span>'
    + '<p class="muted" style="font-size:12px;margin:.35rem 0 0">What each stage is for is on <a href="#/method">Knowledge → Method</a>. Your project\'s own skills live in <span class="mono">' + escapeHtml(m.project_skills_dir || 'assurance/skills') + '</span>; new ones arrive as proposals.</p></div>'
    + await asSkillInstallCard();
  if (found.length) h += '<div class="card"><strong>Used in every stage</strong>' + found.map(s => asSkillRow(s)).join('') + '</div>';
  h += m.stages.map((st, i) => {
    const own = (st.skills || []).filter(s => !s.foundation);
    return '<div class="card"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><strong>' + (i + 1) + ' · ' + escapeHtml(st.label) + '</strong> '
      + (st.gap ? asChip('no skill yet', '#92400e', '#fffbeb') : asChip(own.length + (own.length === 1 ? ' skill' : ' skills'), '#166534', '#f0fdf4')) + '</div></div>'
      + own.map(s => asSkillRow(s)).join('')
      + (st.gap ? '<p class="muted" style="font-size:12px;margin:.4rem 0 0">Nobody has written down how to do this stage yet. The next time it is done well, propose the procedure as a skill.</p>' : '') + '</div>';
  }).join('');
  box.innerHTML = h;
  box.querySelectorAll('[data-skill-open]').forEach(b => b.onclick = async () => {
    const out = box.querySelector('[data-skill-body="' + b.dataset.skillOpen + '"]');
    if (out.style.display === 'block') { out.style.display = 'none'; return; }
    const sk = await fetch('/api/skill?name=' + encodeURIComponent(b.dataset.skillOpen)).then(x => x.json()).catch(() => null);
    out.innerHTML = '<pre class="mono" style="font-size:.74rem;color:#27272a;opacity:1;background:#fafafa;border:1px solid #e4e4e7;border-radius:.5rem;padding:.6rem;max-height:28rem;overflow:auto;white-space:pre-wrap;margin:.3rem 0 0">' + escapeHtml((sk && sk.body) || 'Not found') + '</pre>';
    out.style.display = 'block';
  });
}
/* ---- Knowledge → Method: the stages, what each needs and produces, and whether it has a skill ---- */
async function asMethod() {
  const box = document.getElementById('asMethod');
  const m = await fetch('/api/method').then(x => x.json()).catch(() => null);
  if (!m || !m.stages) { box.innerHTML = '<div class="card muted">The method could not be read.</div>'; return; }
  let h = asMethodLoop(await asSnapshot().catch(() => null));
  h += '<div class="card" data-testid="method-stages"><strong>' + m.total + ' stages</strong> <span class="muted" style="font-size:12px">· ' + m.covered + ' have a skill of their own · <a href="#/skills">the skills</a></span></div>';
  h += m.stages.map((st, i) => {
    const own = (st.skills || []).filter(s => !s.foundation);
    return '<div class="card"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><strong>' + (i + 1) + ' · ' + escapeHtml(st.label) + '</strong> '
      + (st.gap ? asChip('no skill yet', '#92400e', '#fffbeb') : asChip(own.length + (own.length === 1 ? ' skill' : ' skills'), '#166534', '#f0fdf4')) + '</div></div>'
      + '<p style="font-size:13px;margin:.3rem 0">' + escapeHtml(st.purpose) + '</p>'
      + '<div class="muted" style="font-size:12px">Needs: ' + escapeHtml(st.needs) + '<br>Produces: ' + escapeHtml(st.produces) + '</div>'
      + (own.length ? '<div class="muted" style="font-size:12px;margin-top:.3rem">Skills: ' + own.map(s => '<a class="mono" href="#/skills">' + escapeHtml(s.name) + '</a>').join(', ') + '</div>' : '') + '</div>';
  }).join('');
  box.innerHTML = h;
}
/* Installing the shipped skills for a coding agent: the CLI's service (conjecture skill install), previewed. */
async function asSkillInstallCard() {
  const st = window._asSkInst || (window._asSkInst = { dir: '', plan: null, result: null });
  if (!st.dir) {
    const info = await fetch('/api/projects').then(r => r.json()).catch(() => ({ known: {} }));
    const f = (info.known || {})[window._asProject || (window._asReg || {}).project || ''] || '';
    st.dir = f.replace(/\/conjecture\.ya?ml$/, '').replace(/\/\.conjecture$/, '');
  }
  const pl = st.plan;
  return '<div class="card" data-testid="skill-install"><strong>Install them for a coding agent</strong>'
    + asTip('Writes each skill to .claude/skills/ in the repository, where a coding agent opened there offers it as a command. A skill file already there is kept, never overwritten. Nothing is committed.')
    + '<div style="display:flex;gap:.5rem;align-items:center;max-width:44rem;margin-top:.4rem"><input id="asSkDir" data-testid="skill-install-dir" placeholder="/path/to/repository" value="' + escapeHtml(st.dir) + '" style="flex:1;min-width:0;padding:.4rem .55rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:13px">'
    + '<button type="button" class="secondary" data-testid="skill-install-preview" onclick="asSkillInstall(false)">Preview</button></div>'
    + (pl ? '<div data-testid="skill-install-plan" style="font-size:12px;margin-top:.5rem">' + ((pl.files || []).length ? pl.files.map(f => '<div><span class="mono">' + escapeHtml(f.path) + '</span> <span class="muted">' + (f.state === 'new' ? 'new' : 'already there, kept') + '</span></div>').join('') : '')
      + ((pl.problems || []).length ? '<div style="margin-top:.3rem">Cannot install here: ' + escapeHtml(pl.problems.join(' ')) + '</div>' : '')
      + (pl.ok && pl.writes ? '<button type="button" data-testid="skill-install-go" onclick="asSkillInstall(true)" style="margin-top:.4rem">Install ' + pl.writes + ' skill' + (pl.writes === 1 ? '' : 's') + '</button>' : pl.ok ? '<div class="muted" style="margin-top:.3rem">Every skill is already installed there.</div>' : '') + '</div>' : '')
    + (st.result ? '<div data-testid="skill-install-result" style="font-size:12px;margin-top:.5rem;padding:.5rem .7rem;border-radius:.5rem;background:#f4f4f5">' + (st.result.ok ? 'Installed ' + (st.result.written || []).length + ' into ' + escapeHtml(st.result.repository) + '. ' + escapeHtml(st.result.next || '') : 'Nothing was written. ' + escapeHtml((st.result.problems || []).join(' '))) + '</div>' : '')
    + '<div class="muted" style="font-size:12px;margin-top:.5rem">The tools are registered in the agent itself, once per machine: <span class="mono">claude mcp add conjecture -- conjecture mcp</span> (see Tools (MCP)).</div></div>';
}
window.asSkillInstall = async function (go) {
  const st = window._asSkInst, el = document.getElementById('asSkDir');
  st.dir = el ? el.value.trim() : st.dir;
  const body = { directory: st.dir, digest: go && st.plan ? st.plan.digest : '' };
  const out = await fetch('/api/skills/install' + (go ? '' : '/preview'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
    .then(r => r.json()).catch(e => ({ ok: false, problems: [String(e)] }));
  if (go) { st.result = out; st.plan = null; } else { st.plan = out; st.result = null; }
  asSkills();
};
function asSkillRow(s) {
  return '<div style="border-top:1px solid #f4f4f5;margin-top:.5rem;padding-top:.5rem"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><span class="mono" style="font-size:13px"><strong>' + escapeHtml(s.name) + '</strong></span> '
    + asChip(s.provenance === 'local' ? 'your project' : 'ships with Conjecture', '#202124', '#f4f4f5') + (s.version ? ' <span class="muted" style="font-size:12px">v' + escapeHtml(s.version) + '</span>' : '')
    + '<div class="muted" style="font-size:12px">' + escapeHtml(s.description) + '</div>'
    + ((s.draws_on || []).length ? '<div class="muted" style="font-size:12px">Reads: ' + escapeHtml(s.draws_on.join(', ').replace(/_/g, ' ')) + '</div>' : '') + '</div>'
    + '<button type="button" class="secondary" data-skill-open="' + escapeHtml(s.name) + '">Read the procedure</button></div><div data-skill-body="' + escapeHtml(s.name) + '" style="display:none"></div></div>';
}

/* ---- Agent access: an MCP inspector over the real handler (read-only tools only) ---- */
async function asMcpSend(method, params) {
  return fetch('/api/mcp', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ method: method, params: params || {} }) }).then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
}
function asMcpPre(obj, tid) {
  return '<pre class="mono"' + (tid ? ' data-testid="' + tid + '"' : '') + ' style="font-size:.72rem;color:#27272a;opacity:1;background:#fafafa;border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem;max-height:22rem;overflow:auto;margin:.3rem 0 0;white-space:pre-wrap">' + escapeHtml(JSON.stringify(obj, null, 2)) + '</pre>';
}
function asMcpExchange(out) {
  if (!out || out.ok === false) return '<p style="color:#991b1b;font-size:12px;margin:.4rem 0 0">' + escapeHtml((out && out.error) || 'No answer') + '</p>';
  return '<div style="display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin-top:.4rem"><div><div class="muted" style="font-size:12px">Request (sent to the server)</div>' + asMcpPre(out.request)
    + '</div><div><div class="muted" style="font-size:12px">Response (what the agent receives)</div>' + asMcpPre(out.response, 'mcp-response') + '</div></div>';
}
function asMcpField(name, schema, required) {
  const t = (schema && schema.type) || 'string', id = 'mcpArg-' + name;
  const label = '<label for="' + id + '" style="font-size:12px;display:block"><span class="mono">' + escapeHtml(name) + '</span>' + (required ? ' <span style="color:#991b1b">required</span>' : '') + ' <span class="muted">' + escapeHtml(t) + '</span></label>';
  let input;
  if (t === 'boolean') input = '<select id="' + id + '" data-mcp-arg="' + escapeHtml(name) + '" data-mcp-type="boolean"><option value="">(not set)</option><option value="true">true</option><option value="false">false</option></select>';
  else input = '<input id="' + id + '" data-mcp-arg="' + escapeHtml(name) + '" data-mcp-type="' + escapeHtml(t) + '" placeholder="' + escapeHtml((schema && schema.description) || (t === 'array' ? 'comma separated' : t === 'object' ? 'JSON' : '')) + '" style="width:100%">';
  return '<div style="margin:.3rem 0">' + label + input + '</div>';
}
function asMcpArgs(form) {
  const args = {};
  for (const el of form.querySelectorAll('[data-mcp-arg]')) {
    const v = (el.value || '').trim(), t = el.dataset.mcpType;
    if (v === '') continue;
    if (t === 'integer' || t === 'number') args[el.dataset.mcpArg] = Number(v);
    else if (t === 'boolean') args[el.dataset.mcpArg] = v === 'true';
    else if (t === 'array') args[el.dataset.mcpArg] = v.split(',').map(x => x.trim()).filter(Boolean);
    else if (t === 'object') { try { args[el.dataset.mcpArg] = JSON.parse(v); } catch (e) { args[el.dataset.mcpArg] = v; } }
    else args[el.dataset.mcpArg] = v;
  }
  return args;
}
async function asMcp() {
  const box = document.getElementById('asMcp');
  box.innerHTML = '<div class="card muted">Connecting to the MCP server…</div>';
  const init = await asMcpSend('initialize', { protocolVersion: '2025-06-18', clientInfo: { name: 'conjecture-console', version: '1' } });
  const list = await asMcpSend('tools/list', {});
  const ops = await fetch('/api/operations?limit=25').then(x => x.json()).catch(() => ({ items: [] }));
  const tools = (((list || {}).response || {}).result || {}).tools || [];
  const info = (((init || {}).response || {}).result || {});
  const cfg = { mcpServers: { conjecture: { command: 'conjecture', args: ['mcp'] } } };
  let h = '<div class="card"><strong>1 · Connect an agent</strong>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">The server runs on the developer\'s machine and talks over stdin/stdout (no port, no network). Register it once:</p>'
    + '<div class="muted" style="font-size:12px">Claude Code</div><pre class="mono" style="font-size:.75rem;color:#27272a;opacity:1;background:#fafafa;border:1px solid #e4e4e7;border-radius:.5rem;padding:.5rem;margin:.2rem 0 .5rem">claude mcp add conjecture -- conjecture mcp</pre>'
    + '<div class="muted" style="font-size:12px">Any MCP client (a project <span class="mono">.mcp.json</span>)</div>' + asMcpPre(cfg)
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">Without MCP, the same operations are on the command line: <span class="mono">conjecture agent &lt;operation&gt; --name value</span> prints JSON.</p></div>';
  h += '<div class="card"><strong>2 · Handshake</strong> <span class="mono muted" style="font-size:12px">initialize</span>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">The first message an agent sends. The server answers with its name, version and instructions: the paragraph the agent reads before choosing a tool.</p>'
    + (info.serverInfo ? '<div style="font-size:13px"><strong>' + escapeHtml(info.serverInfo.name) + '</strong> ' + escapeHtml(info.serverInfo.version || '') + ' · protocol ' + escapeHtml(info.protocolVersion || '') + '</div><p style="font-size:12px;margin:.3rem 0 0">' + escapeHtml(info.instructions || '') + '</p>' : '')
    + '<details style="margin-top:.4rem"><summary class="muted" style="font-size:12px;cursor:pointer">Show the raw exchange</summary>' + asMcpExchange(init) + '</details></div>';
  h += '<div class="card" data-testid="mcp-tools"><strong>3 · Tools</strong> <span class="mono muted" style="font-size:12px">tools/list</span> ' + asChip(tools.length + ' tools', '#202124', '#f4f4f5')
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">The tools Conjecture exposes over MCP, each with its name, description and input schema, as an agent receives them. Two kinds of agent call them: Conjecture’s own discovery agent, which follows the conjecture-discover skill and observes the system independently of the project, and the project’s coding agent (Claude Code, Cursor or another MCP client). Try a read-only tool here to see what it returns.</p>'
    + '<details style="margin:.2rem 0 .5rem"><summary class="muted" style="font-size:12px;cursor:pointer">Show the raw tools/list response</summary>' + asMcpExchange(list) + '</details>'
    + tools.map(t => {
        const ro = (t.annotations || {}).readOnlyHint;
        return '<div style="border-top:1px solid #f4f4f5;padding:.5rem 0"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><div><span class="mono" style="font-size:13px"><strong>' + escapeHtml(t.name) + '</strong></span> '
          + (ro ? asChip('reads', '#166534', '#f0fdf4') : asChip('records for review', '#92400e', '#fffbeb'))
          + '<div class="muted" style="font-size:12px">' + escapeHtml(t.description || '') + '</div></div>'
          + (ro ? '<button type="button" class="secondary" data-mcp-open="' + escapeHtml(t.name) + '">Try it</button>' : '<span class="muted" style="font-size:12px">Run from an agent</span>') + '</div>'
          + '<div data-mcp-form="' + escapeHtml(t.name) + '" style="display:none"></div></div>';
      }).join('') + '</div>';
  const items = (ops.items || []);
  h += '<div class="card"><strong>4 · Recent calls</strong> <span class="muted" style="font-size:12px">· the operation log</span>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0">Every operation is recorded with the door it came through (mcp, cli, or console when tried here), whether it succeeded and how long it took. Arguments are kept only as a fingerprint.</p>'
    + (items.length ? '<table style="width:100%;font-size:12px"><tr class="muted"><td>When</td><td>Operation</td><td>Door</td><td>Result</td><td>ms</td></tr>'
      + items.map(o => '<tr><td>' + escapeHtml(String(o.at || '').replace('T', ' ').slice(0, 19)) + '</td><td class="mono">' + escapeHtml(o.operation) + '</td><td>' + escapeHtml(o.door || '') + '</td><td>' + (o.ok ? 'ok' : 'error') + '</td><td>' + escapeHtml(String(o.ms)) + '</td></tr>').join('') + '</table>'
      : '<p class="muted" style="font-size:12px;margin:0">No calls recorded yet.</p>') + '</div>';
  box.innerHTML = h;
  box.querySelectorAll('[data-mcp-open]').forEach(b => b.onclick = () => {
    const t = tools.find(x => x.name === b.dataset.mcpOpen), form = box.querySelector('[data-mcp-form="' + b.dataset.mcpOpen + '"]');
    if (form.style.display === 'block') { form.style.display = 'none'; return; }
    const props = ((t.inputSchema || {}).properties) || {}, req = ((t.inputSchema || {}).required) || [];
    const names = Object.keys(props);
    form.innerHTML = '<div style="background:#fafafa;border-radius:.5rem;padding:.5rem;margin-top:.4rem">'
      + (names.length ? names.map(n => asMcpField(n, props[n], req.includes(n))).join('') : '<p class="muted" style="font-size:12px;margin:0">This tool takes no arguments.</p>')
      + '<div class="row" style="gap:.4rem;margin-top:.4rem"><button type="button" data-mcp-run="' + escapeHtml(t.name) + '">Call ' + escapeHtml(t.name) + '</button></div><div data-mcp-out></div></div>';
    form.style.display = 'block';
    form.querySelector('[data-mcp-run]').onclick = async (ev) => {
      ev.target.disabled = true;
      const out = await asMcpSend('tools/call', { name: t.name, arguments: asMcpArgs(form) });
      form.querySelector('[data-mcp-out]').innerHTML = asMcpExchange(out);
      ev.target.disabled = false;
    };
  });
}

/* ---- Navigation: six objectives, tabs inside, domain as a lens ----
   Primary navigation = engineering objective; tab = related activity; domain = filter; a pack adds
   knowledge and programs into these, never new sidebar entries. Every view id and route is kept. */
const AS_SECTIONS = [
  // The console follows the assurance cycle (docs/console-assurance-lifecycle.md §2): where the system
  // stands (Posture), what is assured (System & Baseline), the undertakings that establish it
  // (Campaigns, each a workspace of six stages), the decisions waiting on a person (Review), and the
  // reference knowledge everything draws on (Body of Knowledge). A page may sit in more than one
  // place; it keeps its address (#/<view>) wherever it is reached from.
  { key: 'posture', label: 'Posture', icon: '▦', lead: 'Where the system stands now: eligible evidence against the accepted baseline, under the project\u2019s policy. Nothing here is authored; a campaign\u2019s posture is in its workspace.', tabs: [
    { label: 'Posture', views: [['posture', 'Posture']] },
    // Readiness is a standing of the whole system, read from the measures; it is not a measure itself.
    { label: 'Release readiness', views: [['release-readiness', 'Release readiness']] },
    { label: 'Coverage', group: 'Drill down', views: [['coverage-measures', 'Coverage measures'], ['verification-coverage', 'Verification coverage'], ['surface-coverage', 'Product surface coverage']] },
    { label: 'Ladder & gaps', views: [['ladder', 'Assurance ladder'], ['assurance-gaps', 'Assurance gaps']] },
    { label: 'Residual exposure', views: [['residual-risk', 'Residual exposure']] },
    // Incidents are adverse events observed in this system's operation: its evidence, not reference knowledge.
    { label: 'Evidence', views: [['evidence-records', 'Execution records'], ['evidence-artifacts', 'Artifacts'], ['run-records', 'Regression run records'], ['evidence-quality', 'Evidence quality'], ['program-purity', 'Seal integrity'], ['incidents', 'Incidents']] }] },
  { key: 'system', label: 'System & Baseline', icon: '☷', group: 'Assurance', lead: 'The system under assurance as accepted: its profile, capabilities and surfaces, engineering context, adopted knowledge and verification regime. The project file is its authoritative declaration; a baseline version is a person accepting it.', tabs: [
    { label: 'Overview', views: [['system-under-assurance', 'System under assurance']] },
    { label: 'System profile', views: [['system-context', 'Profile and capabilities']] },
    { label: 'Capabilities & surfaces', views: [['system-map', 'System map'], ['applicability', 'Applicability']] },
    { label: 'Engineering context', views: [['engineering-context', 'Active constitution'], ['constitution-principles', 'Principles'], ['constitution-constraints', 'Constraints'], ['constitution-remediation', 'Remediation protocol'], ['constitution-verification', 'Verification'], ['constitution-history', 'Version history']] },
    { label: 'Adopted knowledge', views: [['adopted-knowledge', 'Adopted knowledge']] },
    // Mechanisms and test assets are the project's resources: campaigns reference them, never own copies.
    { label: 'Verification regime', views: [['regime', 'Your regime'], ['mechanisms', 'Mechanisms'], ['programs', 'Assurance programs'], ['test-assets', 'Test assets'], ['journey-setup', 'Journeys']] },
    { label: 'Baseline', views: [['baseline', 'Baseline versions']] },
    { label: 'Project file', views: [['project-file', 'Project file'], ['project-schema', 'Project file schema']] }] },
  { key: 'campaigns', label: 'Campaigns', icon: '▧', group: 'Assurance', lead: 'Verify a specific goal against the evidence on record.', tabs: [
    { label: 'Campaigns', views: [['campaigns', 'Campaigns']] },
    // The workspace's stage pipeline is the way through the stages, so they are not a second row of
    // tabs: each stage's pages sit under Campaigns and lead back to the workspace. A campaign's posture
    // is what Assess reads from a recorded execution, so it is the first page of Assess.
    { label: 'Baseline', under: 'Campaigns', views: [['baseline', 'Baseline versions']] },
    { label: 'Plan', under: 'Campaigns', views: [['plan', 'Assurance plan'], ['risk-assessment', 'Checks and risks'], ['applicability', 'Applicability'], ['adopted-knowledge', 'Knowledge selection']] },
    { label: 'Evidence', under: 'Campaigns', views: [['evidence-artifacts', 'Artifacts'], ['run-records', 'Regression run records'], ['mechanisms', 'Run a mechanism'], ['test-assets', 'Test assets']] },
    { label: 'Execute', under: 'Campaigns', views: [['evidence-records', 'Execution records']] },
    { label: 'Assess', under: 'Campaigns', views: [['campaign-posture', 'Results'], ['findings-stages', 'Findings'], ['investigations', 'Investigations'], ['verdicts', 'Verdicts'], ['evidence-quality', 'Evidence quality'], ['program-purity', 'Seal integrity'], ['assurance-gaps', 'Assurance gaps'], ['coverage-measures', 'Coverage measures'], ['verification-coverage', 'Verification coverage'], ['surface-coverage', 'Product surface coverage']] },
    { label: 'Decide', under: 'Campaigns', views: [['remediation', 'Remediation'], ['residual-risk', 'Residual exposure'], ['release-readiness', 'Release readiness']] }] },
  { key: 'review', label: 'Review', icon: '⌕', group: 'Assurance', lead: 'The decisions waiting on a person: proposals from agents and people, and verdicts. Each keeps its own record; each is also reviewable where it arises.', tabs: [
    { label: 'Review inbox', views: [['proposals', 'Review inbox']] },
    { label: 'Verdicts', views: [['verdicts', 'Verdicts']] }] },
  // Library (what we know), Framework (how we understand it), Method (how we apply it). Doctrine,
  // Risks and Verification are collections inside the Library, not destinations beside it: their
  // pages are tabs `under` Library, reached from the collection, and the tab row shows Library.
  { key: 'library', label: 'Body of Knowledge', icon: '▥', group: 'Reference', lead: 'What we know about engineering assurance, how we understand it, and how we apply it.', tabs: [
    // The four domain cards are the way in and each holds doctrine, risks and verification alike, so
    // the collections are a filter in the Library (still in its address), not a row of pills here.
    { label: 'Library', views: [['library', 'Library']] },
    { label: 'Doctrine', under: 'Library', views: [['bok-laws', 'Principles, laws, invariants and constraints']] },
    { label: 'Risks', under: 'Library', views: [['risks', 'Risks'], ['failure-modes', 'Failure modes'], ['families', 'Families'], ['modes-by-type', 'By system type'], ['laws', 'Failure mode table'], ['anti-patterns', 'Construction anti-patterns']] },
    { label: 'Verification', under: 'Library', views: [['controls', 'Controls'], ['mitigations', 'Checks per failure mode'], ['verification', 'Verification and checks']] },
    { label: 'Framework', views: [['vocabulary', 'Ontology'], ['assurance-domains', 'Assurance domains'], ['system-archetypes', 'System archetypes'], ['capabilities', 'Capabilities'], ['knowledge-layers', 'Knowledge layers'], ['knowledge-readiness', 'Relationships and readiness']] },
    { label: 'Method', views: [['method', 'Method'], ['techniques', 'Techniques'], ['packs', 'Assurance packs'], ['programs', 'Programs']] }] },
  { key: 'settings', label: 'Settings', icon: '⚙', lead: 'The projects this console assures, where knowledge comes from, the tools that contribute evidence, and the console.', footer: true, tabs: [
    { label: 'Projects', views: [['projects', 'Projects']] },
    { label: 'Integrations', views: [['integrations', 'Integrations'], ['providers', 'Providers']] },
    { label: 'Agent access', views: [['conjecture-agents', 'Conjecture agents'], ['agent-access', 'Tools (MCP)'], ['skills', 'Skills']] },
    { label: 'Registry sources', views: [['registry-sources', 'Registry sources']] },
    { label: 'Configuration', views: [['admin', 'Configuration']] }] },
  { key: 'help', label: 'Help', icon: '?', lead: 'How to use the console.', footer: true, tabs: [{ label: 'Help', views: [['help', 'Help']] }, { label: 'About', views: [['about', 'About Conjecture']] }] },
];
// A description is shown, not hidden behind an icon: every page reads without hovering.
const asTip = t => '<span class="muted as-desc" style="display:block;font-size:12px;font-weight:400;line-height:1.45;margin-top:.15rem">' + escapeHtml(t) + '</span>';
const AS_DOMAIN_VIEWS = { 'domain-cognition': 'cognition', 'domain-knowledge': 'knowledge', 'domain-operations': 'operations', 'domain-governance': 'governance' };
// A program is a named group of failure modes, so a program's page sits with the failure modes.
const AS_PROGRAM_VIEWS = ['program-authority', 'program-memory', 'program-voice', 'program-laundry', 'program-antipattern'];
const asSec = key => AS_SECTIONS.find(s => s.key === key);
// A mechanism's workspace (and an asset's page) opens inside the tab that lists it.
const AS_WORKSPACE_VIEWS = { 'architecture-audit': 'Mechanisms', security: 'Mechanisms', seek: 'Mechanisms', run: 'Mechanisms', candidates: 'Test assets', journeys: 'Test assets', content: 'Mechanisms', regressions: 'Test assets', fixtures: 'Test assets' };
function asLocate(view) {
  if (AS_WORKSPACE_VIEWS[view]) { const a = asSec('system'); return { sec: a, tab: a.tabs.find(t => t.label === 'Verification regime') }; }
  // A domain page is a view of posture: it is reached from Posture's domain cards.
  if (AS_DOMAIN_VIEWS[view]) return { sec: asSec('posture'), tab: asSec('posture').tabs[0] };
  if (AS_PROGRAM_VIEWS.includes(view)) { const k = asSec('library'); return { sec: k, tab: k.tabs.find(t => t.views.some(v => v[0] === 'programs')) }; }
  // A view reached from two sections (Applicability) stays in the one it was reached from; a failure
  // mode opened in place keeps the section and tab it was opened from.
  const prev = AS_SECTIONS.find(s => s.key === window._asLastSection);
  if (view === 'mode') return prev ? { sec: prev, tab: prev.tabs.find(t => t.label === window._asLastTab) || prev.tabs[0] } : null;
  const inPrev = prev && prev.tabs.find(t => t.views.some(v => v[0] === view));
  // A campaign's stage page that is also a page elsewhere (Baseline versions, Artifacts, …) stays in
  // the campaign only while a campaign is selected: with none there is no strip to keep.
  const stageWithout = inPrev && inPrev.under === 'Campaigns' && !window._asCampaign
    && AS_SECTIONS.some(s => s !== prev && s.tabs.some(t => t.views.some(v => v[0] === view)));
  if (inPrev && !stageWithout) return { sec: prev, tab: inPrev };
  for (const sec of AS_SECTIONS) for (const tab of sec.tabs) if (tab.views.some(v => v[0] === view)) return { sec, tab };
  return null;
}
function asRenderSection(view) {
  const where = asLocate(view), bar = document.getElementById('asSectionBar');
  document.querySelectorAll('#appNav button[data-section]').forEach(b => b.classList.toggle('active', !!where && b.getAttribute('data-section') === where.sec.key));
  if (!bar) return;
  if (!where) { bar.innerHTML = ''; return; }
  const { sec, tab } = where;
  const shown = sec.tabs.filter(t => !t.under), lit = tab.under ? sec.tabs.find(t => t.label === tab.under) : tab;
  window._asLastSection = sec.key; if (view !== 'mode') window._asLastTab = tab.label;
  const pill = (href, label, on, sub) => '<a href="#/' + href + '" data-testid="section-' + (sub ? 'view-' : 'tab-') + href.replace('?c=', '-') + '" style="text-decoration:none;display:inline-block;padding:' + (sub ? '.2rem .6rem' : '.35rem .8rem') + ';border-radius:999px;font-size:' + (sub ? '12px' : '13px') + ';border:1px solid ' + (on ? '#202124' : '#e4e4e7') + ';background:' + (on ? (sub ? '#f4f4f5' : '#202124') : '#fff') + ';color:' + (on && !sub ? '#fff' : '#202124') + '">' + escapeHtml(label) + '</a>';
  let h = '<div class="card" style="padding:.8rem 1rem"><div style="display:flex;align-items:baseline;gap:.5rem"><span style="font-size:18px">' + sec.icon + '</span><span style="font-size:16px;font-weight:700">' + escapeHtml(sec.label) + '</span>'
    + '<span class="muted" style="font-size:12px">' + escapeHtml(sec.lead) + '</span></div>'
    // A section with one page has no tab row: the section's name is the page's name.
    + (shown.length > 1 ? '<div style="display:flex;flex-wrap:wrap;gap:.35rem;margin-top:.55rem;align-items:center">' + shown.map(t => (t.group ? '<span class="muted" data-testid="tab-group" style="font-size:11px;letter-spacing:.04em;text-transform:uppercase;margin:0 .2rem 0 ' + (t === shown[0] ? '0' : '.6rem') + '">' + escapeHtml(t.group) + '</span>' : '') + pill(t.views[0][0], t.label, t === lit, false)).join('') + '</div>' : '');
  const subs = tab.views.length > 1 ? tab.views : [];
  const coll = view === 'library' ? asLibCollection() : '';
  const onView = AS_PROGRAM_VIEWS.includes(view) ? 'programs' : coll ? 'library?c=' + coll : view;
  // A collection's own pages say which collection they belong to and lead back to it.
  const back = sec.key === 'library' ? 'library?c=' + tab.label.toLowerCase() : lit.views[0][0];
  // A campaign's stage page: its name and the stage strip stay at the top, the stage being viewed
  // outlined, and the stage's own pages below. The strip replaces a link back to the workspace.
  const stagePage = sec.key === 'campaigns' && tab.under === 'Campaigns';
  if (stagePage) h += '<div data-testid="section-campaign" style="display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap;margin-top:.6rem;font-size:13px">'
    + '<span class="muted">Campaign</span><a href="#/campaigns" id="asCampaignName" data-testid="section-campaign-name" style="font-size:15px;font-weight:600;color:#202124;text-decoration:none"></a>'
    + '<span id="asCampaignMeta" class="muted" style="font-size:12px"></span>'
    + '<a href="#/campaigns" class="muted" style="font-size:12px;text-decoration:none;margin-left:auto">Campaign workspace ›</a></div>'
    + '<div id="asCampaignStrip" data-testid="section-campaign-strip" data-stage="' + tab.label.toLowerCase() + '"></div>'
    + (subs.length > 1 ? '<div data-testid="section-under" style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.6rem">' + subs.map(v => pill(v[0], v[1], v[0] === onView, true)).join('') + '</div>' : '');
  else if (tab.under) h += '<div data-testid="section-under" style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.45rem;align-items:center"><a href="#/' + back + '" class="muted" style="font-size:12px;text-decoration:none;margin-right:.3rem">' + (sec.key === 'library' ? '' : '‹ ') + escapeHtml(sec.key === 'library' ? tab.under + ' › ' + tab.label : 'Campaign workspace · ' + tab.label) + '</a>' + subs.map(v => pill(v[0], v[1], v[0] === onView, true)).join('') + '</div>';
  else if (subs.length) h += '<div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.45rem">' + subs.map(v => pill(v[0], v[1], v[0] === onView, true)).join('') + '</div>';
  // When a section or a tab names the one page it holds, the page's own title card would repeat
  // that name: it is hidden, and its lead stays one click away beside the tabs.
  document.querySelectorAll('.app-view > .card:first-child').forEach(c => { c.style.display = ''; });
  let lead = '';
  if (tab.views.length === 1 && tab.views[0][0] === view && !tab.under) {
    const pg = document.querySelector('#view-' + view + ' > .card:first-child');
    if (pg) { pg.style.display = 'none'; lead = [...pg.querySelectorAll('.view-lead')].map(l => l.textContent.trim()).filter(Boolean).join(' '); }
  }
  if (lead) h += '<div data-testid="section-page-lead" class="muted" style="font-size:13px;line-height:1.5;margin-top:.55rem;max-width:62rem">' + escapeHtml(lead) + '</div>';
  // A campaign is chosen on its card in Campaigns; there is no selector here. A campaign's own stage
  // pages name the campaign they show, with the way back to the cards.
  const pick = stagePage;
  bar.innerHTML = h + '</div>';
  if (pick) asCampaignPicker();
}
// Projects: initialize a new project or register an existing one, through the same service as the
// command line. Preview writes nothing; Authorize sends the preview's digest, so what is written is
// what was shown. Changing any field discards the preview.
async function asProjects() {
  const box = document.getElementById('asProjects');
  if (!box) return;
  // Only the newest render lands: a slower earlier one (opening the page) must not replace the form
  // after a person has started typing in it. What they typed is kept across renders.
  const seq = window._asPjSeq = (window._asPjSeq || 0) + 1;
  const [info, reg] = await Promise.all([fetch('/api/projects').then(r => r.json()).catch(() => ({ roots: [], known: {} })), asRegistry().catch(() => ({}))]);
  if (seq !== window._asPjSeq) return;
  const st = window._asPj || (window._asPj = { mode: 'init', plan: null, result: null });
  if (box.querySelector('#pj-dir')) asProjectsRead();
  const caps = ((reg && reg.taxonomy) || {}).capabilities || {}, init = st.mode === 'init';
  const inp = (id, label, ph, help) => '<label style="display:block;font-size:12px;margin-top:.55rem"><span style="font-weight:600">' + label + '</span>' + (help ? asTip(help) : '')
    + '<input id="' + id + '" data-testid="' + id + '" placeholder="' + escapeHtml(ph) + '" value="' + escapeHtml(st[id] || '') + '" style="display:block;width:100%;max-width:36rem;margin-top:.2rem;padding:.4rem .55rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:13px"></label>';
  const modeBtn = (m, label, sub) => '<button type="button" data-testid="projects-mode-' + m + '" onclick="window._asPj={mode:\'' + m + '\',plan:null,result:null};asProjects()" style="text-align:left;flex:1;min-width:14rem;padding:.6rem .8rem;border-radius:.7rem;cursor:pointer;color:#202124;border:1px solid ' + (st.mode === m ? '#202124' : '#e4e4e7') + ';background:' + (st.mode === m ? '#f4f4f5' : '#fff') + '"><div style="font-size:13px;font-weight:700">' + label + '</div><div class="muted" style="font-size:12px;margin-top:.15rem">' + sub + '</div></button>';
  let h = '<div class="card" data-testid="projects"><div style="display:flex;gap:.6rem;flex-wrap:wrap">'
    + modeBtn('init', 'Initialize new project', 'The repository has no conjecture.yaml. One is written for you to review and commit.')
    + modeBtn('register', 'Register existing project', 'The repository already has a conjecture.yaml. It is validated and made known here; nothing is written into the repository.')
    + '</div>';
  // The repository is the one thing a preview needs, so Preview sits beside it; everything else is optional.
  const previewBtn = '<button type="button" data-testid="pj-preview" onclick="asProjectsSend(false)" style="flex:none;padding:.4rem .9rem;border-radius:999px;border:1px solid #e4e4e7;background:#fff;color:#202124;font-size:13px;cursor:pointer">Preview</button>';
  h += '<label for="pj-dir" style="display:block;font-size:12px;margin-top:.55rem"><span style="font-weight:600">Repository</span> <span class="muted" style="font-weight:400">· required</span>'
    + asTip('The directory of a Git repository inside the workspace: ' + ((info.roots || []).join(', ') || 'none configured') + '. Set CONJECTURE_WORKSPACE_ROOTS to allow others.') + '</label>'
    + '<div style="display:flex;gap:.5rem;align-items:center;max-width:44rem;margin-top:.2rem"><input id="pj-dir" data-testid="pj-dir" placeholder="/path/to/repository" value="' + escapeHtml(st['pj-dir'] || '') + '" style="flex:1;min-width:0;padding:.4rem .55rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:13px">' + previewBtn + '</div>';
  // Each workspace says what may be done there: initialize (writable), register only (readable), or
  // nothing (protected). Filesystem permission is shown apart: it is necessary, never sufficient.
  const WS = { writable: ['initialize or register', '#166534', '#f0fdf4'], readable: ['register only', '#1e40af', '#eff6ff'], protected: ['protected', '#92400e', '#fffbeb'] };
  h += '<div data-testid="projects-roots" style="font-size:12px;margin-top:.35rem"><span class="muted">Workspaces</span>'
    + ((info.workspaces || []).map(w => w.problem ? '<div style="margin-top:.15rem">' + escapeHtml(w.problem) + '</div>'
      : '<div style="margin-top:.15rem"><span class="mono">' + escapeHtml(w.path) + '</span> ' + asChip((WS[w.access] || [w.access])[0], (WS[w.access] || [0, '#52525b'])[1], (WS[w.access] || [0, 0, '#f4f4f5'])[2])
        + (!w.present ? ' <span class="muted">not reachable from this console</span>' : w.access === 'writable' && !w.filesystem_writable ? ' <span class="muted">the filesystem is read-only here</span>' : '') + '</div>').join('')
      || '<div class="muted">none</div>') + '</div>';
  // Reviewing an agent's proposed file: the file carries the project, the system and the capabilities,
  // so the starter's form steps aside and the proposal is what is reviewed.
  if (init && !st.proposal) {
    // Describing the system by hand is optional and long: folded, with how much is stated. A coding
    // agent's proposal, when there is one, is offered after Preview and carries all of it.
    const stated = Object.keys(st.caps || {}).length;
    h += '<details id="pj-describe" data-testid="pj-describe"' + (st.describeOpen ? ' open' : '') + ' ontoggle="window._asPj.describeOpen=this.open" style="margin-top:.8rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.45rem .7rem">'
      + '<summary style="cursor:pointer;font-size:13px;font-weight:600">Describe the system yourself <span class="muted" style="font-weight:400">· optional · ' + (stated ? stated + ' capabilit' + (stated === 1 ? 'y' : 'ies') + ' stated' : 'nothing stated yet') + '</span></summary>'
      + '<div class="muted" style="font-size:12px;margin-top:.3rem">Leave this closed to start from defaults, or to review a project file a coding agent proposed: Preview offers it.</div>';
    h += inp('pj-name', 'Project', 'defaults to the repository\'s folder name', 'Lowercase letters, digits, - and _. It names the project in this console.')
      + inp('pj-system', 'System', 'the system under test, e.g. Customer assistant', 'What is being assured.')
      + inp('pj-include', 'Scope: paths that are the system', 'e.g. app/, services/chat (blank: the whole repository)', 'Relative to the repository root, separated by commas.')
      + inp('pj-surfaces', 'Product surfaces', 'e.g. Chat, API, Admin console', 'The parts of the product being evaluated, separated by commas.');
    h += '<div style="margin-top:.8rem"><span style="font-size:12px;font-weight:600">What can the system do?</span>' + asTip('These decide which failure modes apply. A failure mode applies when every capability it needs is answered yes, and does not when one is answered no. Undetermined means not yet established: it never counts as no, and you do not need to know everything about the system to begin.')
      + Object.entries(Object.entries(caps).reduce((g, [k, c]) => { (g[c.domain || 'other'] = g[c.domain || 'other'] || []).push([k, c]); return g; }, {})).map(([dom, rows]) =>
        '<div style="font-size:12px;font-weight:600;margin-top:.6rem">' + escapeHtml(dom.charAt(0).toUpperCase() + dom.slice(1)) + '</div>'
        + '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(17rem,1fr));gap:.3rem .9rem;margin-top:.2rem">'
        + rows.map(([k, c]) => { const v = (st.caps || {})[k]; const o = (val, l) => '<option value="' + val + '"' + (String(v === undefined ? '' : v) === val ? ' selected' : '') + '>' + l + '</option>';
          return '<label style="display:flex;justify-content:space-between;align-items:center;gap:.5rem;font-size:12px;border-bottom:1px solid #f4f4f5;padding:.2rem 0"><span>' + escapeHtml(c.label || k) + (c.risks ? asTip('Risks: ' + c.risks) : '') + '</span><select data-testid="pj-cap-' + k + '" data-cap="' + k + '" style="font-size:12px;padding:.15rem .3rem;border:1px solid #e4e4e7;border-radius:.4rem">' + o('', 'Undetermined') + o('true', 'Yes') + o('false', 'No') + '</select></label>'; }).join('')
        + '</div>').join('')
      + '</div></details>';
  }
  if (init && st.proposal) h += inp('pj-accepted-by', 'Accepted by', 'your name', 'Initializing from a proposal accepts it. Your name is recorded on the proposal as the person who decided.');
  h += '<div style="margin-top:.9rem;display:flex;gap:.5rem">'
    + '<button type="button" data-testid="pj-authorize" onclick="asProjectsSend(true)"' + (st.plan && st.plan.ok ? '' : ' disabled') + ' style="padding:.4rem .9rem;border-radius:999px;border:1px solid #202124;background:' + (st.plan && st.plan.ok ? '#202124;color:#fff;cursor:pointer' : '#f4f4f5;color:#a1a1aa') + ';font-size:13px">' + (init ? (st.proposal ? 'Accept and write' : 'Authorize and write') : 'Authorize and register') + '</button><span id="pj-working" data-testid="pj-working" class="muted" style="font-size:12px;align-self:center"></span></div>';
  // What the last authorize did sits under the buttons, not below the preview, so it is seen.
  if (st.result) h += '<div data-testid="pj-result" style="margin-top:.6rem;font-size:13px;padding:.6rem .8rem;border-radius:.6rem;background:#f4f4f5">'
    + (st.result.ok ? (init ? 'Initialized <strong>' + escapeHtml(st.result.project) + '</strong>: wrote ' + (st.result.written || []).map(w => '<span class="mono">' + escapeHtml(w) + '</span>').join(', ') + '. ' + escapeHtml(st.result.note || '') : 'Registered <strong>' + escapeHtml(st.result.project) + '</strong>.' + (st.result.synced ? ' Synced to the database.' : '')) + ' <a href="#/system-under-assurance" data-testid="pj-open-setup" onclick="asOpenProject(' + escapeHtml(JSON.stringify(st.result.project)) + ');return false" style="margin-left:.3rem;padding:.25rem .7rem;border-radius:.5rem;background:#202124;color:#fff;text-decoration:none;font-size:12px">Open its set-up ›</a>'
      : 'Nothing was written. ' + escapeHtml((st.result.problems || []).join(' '))) + '</div>';
  if (init && st.proposal && !st.result) h += '<div class="muted" data-testid="pj-needs-name" style="font-size:12px;margin-top:.3rem">Accept needs your name above: the proposal records who accepted it.</div>';
  const pl = st.plan;
  if (pl) {
    h += '<div data-testid="pj-preview-out" style="margin-top:.8rem">';
    // A coding agent may already have proposed this repository\u2019s project file: offer it in place of the starter.
    if (!st.proposal && (pl.pending_proposals || []).length) h += '<div data-testid="pj-pending" style="margin-top:.7rem;font-size:12px;padding:.55rem .7rem;border:1px solid #e4e4e7;border-radius:.6rem">'
      + '<strong>A coding agent proposed a project file for this repository.</strong>'
      + (pl.pending_proposals || []).map(x => '<div style="display:flex;justify-content:space-between;align-items:center;gap:.5rem;margin-top:.35rem"><span>' + escapeHtml(x.author || 'agent') + ' <span class="muted">' + escapeHtml(x.proposed_at || '') + '</span></span><button type="button" data-testid="pj-use-proposal" onclick="window._asPj.mode=\'init\';window._asPj.proposal=' + escapeHtml(JSON.stringify(x.id)) + ';asProjectsSend(false)" style="font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.2rem .7rem;cursor:pointer">Review this proposal</button></div>').join('') + '</div>';
    if ((pl.problems || []).length) h += '<div style="font-size:13px;font-weight:600">Cannot ' + (init ? 'initialize' : 'register') + ' yet</div><ul data-testid="pj-problems" style="margin:.3rem 0;font-size:12px">' + pl.problems.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>'
      + (pl.existing && pl.waiting ? '<div data-testid="pj-waiting" style="font-size:12px;margin:.3rem 0">' + pl.waiting.count + ' proposal' + (pl.waiting.count === 1 ? '' : 's') + ' for <strong>' + escapeHtml(pl.waiting.project) + '</strong> wait' + (pl.waiting.count === 1 ? 's' : '') + ' for a decision. <a href="#/proposals" data-testid="pj-open-inbox" onclick="window._asProject=' + escapeHtml(JSON.stringify(pl.waiting.project)) + ';_asReg=null;asProjectPicker()">Review them in the inbox</a>, where each shows its change before you accept it.</div>' : '')
      + (pl.existing ? '<button type="button" data-testid="pj-switch-register" onclick="window._asPj.mode=\'register\';window._asPj.plan=null;asProjects()" style="font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.2rem .6rem;cursor:pointer">Register the existing project instead</button>' : '')
      + (pl.missing ? '<button type="button" data-testid="pj-switch-init" onclick="window._asPj.mode=\'init\';window._asPj.plan=null;asProjects()" style="font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.2rem .6rem;cursor:pointer">Initialize a new project instead</button>' : '');
    else h += '<div style="font-size:13px">' + (init ? 'Authorizing writes these files into <span class="mono">' + escapeHtml(pl.repository) + '</span>. Nothing is committed.' : 'Registering reads this file from <span class="mono">' + escapeHtml(pl.repository) + '</span>; nothing is written into the repository.') + '</div>';
    (pl.files || []).forEach(f => { h += '<div style="font-size:12px;font-weight:600;margin-top:.5rem"><span class="mono">' + escapeHtml(f.path) + '</span> <span class="muted">' + (init ? 'would be written' : 'as it is') + '</span></div><pre class="mono" style="font-size:11.5px;color:#202124;background:#fafafa;border:1px solid #f4f4f5;border-radius:.5rem;padding:.5rem;max-height:18rem;overflow:auto;white-space:pre-wrap">' + escapeHtml(f.content) + '</pre>'; });
    (pl.kept || []).forEach(k => { h += '<div class="muted" style="font-size:12px"><span class="mono">' + escapeHtml(k) + '</span> already exists and is kept as it is.</div>'; });
    if (init && st.proposal && pl.proposal) h += '<div data-testid="pj-proposal" style="margin-top:.7rem;font-size:12px"><div><strong>Proposed by ' + escapeHtml(pl.proposal.author || 'agent') + '</strong> <span class="muted">' + escapeHtml(pl.proposal.proposed_at || '') + '</span></div>'
      + (pl.proposal.rationale ? '<div style="margin-top:.2rem">' + escapeHtml(pl.proposal.rationale) + '</div>' : '')
      + ((pl.proposal.evidence || []).length ? '<div class="muted" style="margin-top:.2rem">Evidence: ' + pl.proposal.evidence.map(e => '<span class="mono">' + escapeHtml(e) + '</span>').join(', ') + '</div>' : '')
      + '<button type="button" data-testid="pj-use-starter" onclick="window._asPj.proposal=null;window._asPj.starterFor=window._asPj[\'pj-dir\'];asProjectsSend(false)" style="margin-top:.4rem;font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.2rem .7rem;cursor:pointer">Use the starter file instead</button></div>';
    h += '</div>';
  }
  h += '</div>';
  const known = Object.entries(info.known || {});
  const rn = window._asRn || {};
  const rnBtn = (k, label, primary, dis) => '<button type="button" data-testid="pj-rename-' + label.toLowerCase().split(' ')[0] + '" onclick="asRenameSend(' + (primary ? 'true' : 'false') + ')"' + (dis ? ' disabled' : '') + ' style="font-size:12px;padding:.2rem .7rem;border-radius:999px;border:1px solid ' + (primary ? '#202124' : '#e4e4e7') + ';background:' + (primary ? (dis ? '#f4f4f5;color:#a1a1aa' : '#202124;color:#fff') : '#fff;color:#202124') + ';cursor:' + (dis ? 'default' : 'pointer') + '">' + label + '</button>';
  const rnForm = k => rn.project !== k ? '' : '<tr><td colspan="3" data-testid="pj-rename-form" style="padding:.4rem 0 .6rem .6rem"><label style="font-size:12px"><span style="font-weight:600">New name</span> <input id="pj-rename-to" data-testid="pj-rename-to" value="' + escapeHtml(rn.to || '') + '" placeholder="lowercase, digits, - and _" style="padding:.25rem .45rem;border:1px solid #e4e4e7;border-radius:.4rem;font-size:12px"></label> '
    + rnBtn(k, 'Preview', false, false) + ' ' + rnBtn(k, 'Authorize rename', true, !(rn.plan && rn.plan.ok))
    + (rn.plan ? '<div data-testid="pj-rename-preview" style="font-size:12px;margin-top:.35rem">' + ((rn.plan.problems || []).length ? '<strong>Cannot rename yet</strong><ul style="margin:.2rem 0">' + rn.plan.problems.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>' : 'Authorizing changes:<ul style="margin:.2rem 0">' + (rn.plan.changes || []).map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>') + '</div>' : '')
    + (rn.result ? '<div data-testid="pj-rename-result" style="font-size:12px;margin-top:.35rem;padding:.4rem .6rem;border-radius:.5rem;background:#f4f4f5">' + (rn.result.ok ? 'Renamed <strong>' + escapeHtml(rn.result.was) + '</strong> to <strong>' + escapeHtml(rn.result.project) + '</strong>. ' + escapeHtml(rn.result.note || '') : 'Nothing was changed. ' + escapeHtml((rn.result.problems || []).join(' '))) + '</div>' : '') + '</td></tr>';
  const dl = window._asDel || {};
  const dlForm = k => dl.project !== k ? '' : '<tr><td colspan="3" data-testid="pj-delete-form" style="padding:.4rem 0 .6rem .6rem;font-size:12px">'
    + (dl.plan ? '' : 'Deleting removes the project from this console and everything recorded for it. It cannot be undone. ')
    + '<button type="button" data-testid="pj-delete-preview" onclick="asDeleteSend(false)" style="font-size:12px;padding:.2rem .7rem;border-radius:999px;border:1px solid #e4e4e7;background:#fff;color:#202124;cursor:pointer">Preview</button> '
    + '<button type="button" data-testid="pj-delete-authorize" onclick="asDeleteSend(true)"' + (dl.plan && dl.plan.ok ? '' : ' disabled') + ' style="font-size:12px;padding:.2rem .7rem;border-radius:999px;border:1px solid #202124;background:' + (dl.plan && dl.plan.ok ? '#202124;color:#fff;cursor:pointer' : '#f4f4f5;color:#a1a1aa;cursor:default') + '">Delete permanently</button>'
    + (dl.plan ? '<div data-testid="pj-delete-preview-list" style="margin-top:.35rem">' + ((dl.plan.problems || []).length ? '<strong>Cannot delete</strong><ul style="margin:.2rem 0">' + dl.plan.problems.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>' : 'Deleting removes:<ul style="margin:.2rem 0">' + (dl.plan.changes || []).map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>') + '</div>' : '')
    + (dl.result && !dl.result.ok ? '<div data-testid="pj-delete-result" style="margin-top:.35rem;padding:.4rem .6rem;border-radius:.5rem;background:#f4f4f5">Nothing was deleted. ' + escapeHtml(dl.result.error || (dl.result.problems || []).join(' ')) + '</div>' : '') + '</td></tr>';
  const dlDone = dl.result && dl.result.ok ? '<div data-testid="pj-delete-result" style="font-size:12px;margin-top:.4rem;padding:.4rem .6rem;border-radius:.5rem;background:#f4f4f5">Deleted <strong>' + escapeHtml(dl.result.project) + '</strong>. ' + escapeHtml(dl.result.note || '') + '</div>' : '';
  const row = (k, f, own) => '<tr style="border-top:1px solid #f4f4f5"><td><strong>' + escapeHtml(k) + '</strong>' + (own ? ' <span class="muted">the console\'s own project</span>' : '') + '</td><td class="mono muted">' + escapeHtml(f || '') + '</td><td style="text-align:right"><button type="button" data-testid="pj-rename-open-' + escapeHtml(k) + '" onclick="window._asRn=' + (rn.project === k ? '{}' : '{project:' + escapeHtml(JSON.stringify(k)) + '}') + ';asProjects()" style="font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.15rem .6rem;cursor:pointer">Rename</button>' + (own ? '' : ' <button type="button" data-testid="pj-delete-open-' + escapeHtml(k) + '" onclick="window._asDel=' + (dl.project === k ? '{}' : '{project:' + escapeHtml(JSON.stringify(k)) + '}') + ';asProjects()" style="font-size:12px;border:1px solid #e4e4e7;background:#fff;color:#202124;border-radius:999px;padding:.15rem .6rem;cursor:pointer">Delete</button>') + '</td></tr>' + rnForm(k) + dlForm(k);
  const rows = (reg && reg.home && !(info.known || {})[reg.home] ? [[reg.home, '', true]] : []).concat(known.map(([k, f]) => [k, f, false]));
  h += '<div class="card" data-testid="projects-known"><strong>Projects</strong> <span class="muted" style="font-size:12px">this console knows; a name is changed in its conjecture.yaml, here and in the database together; a delete removes what this console recorded and leaves the repository alone</span>' + dlDone
    + (rows.length ? '<table style="width:100%;font-size:12px;margin-top:.4rem">' + rows.map(r => row(r[0], r[1], r[2])).join('') + '</table>' : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None yet.</p>') + '</div>';
  box.innerHTML = h;
  const discard = () => { asProjectsRead(); if (window._asPj.plan || window._asPj.result) { window._asPj.plan = null; window._asPj.result = null; asProjects(); } };
  box.querySelectorAll('input,select').forEach(el => { el.onchange = discard; });
}
function asProjectsRead() {
  const st = window._asPj, v = id => { const el = document.getElementById(id); return el ? el.value.trim() : (st[id] || ''); };
  ['pj-dir', 'pj-name', 'pj-system', 'pj-include', 'pj-surfaces', 'pj-accepted-by'].forEach(id => { st[id] = v(id); });
  const caps = {}; document.querySelectorAll('[data-cap]').forEach(el => { if (el.value) caps[el.getAttribute('data-cap')] = el.value === 'true'; });
  if (st.mode === 'init') st.caps = caps;
}
window.asRenameSend = async function (authorize) {
  const rn = window._asRn || {}, el = document.getElementById('pj-rename-to');
  rn.to = el ? el.value.trim() : (rn.to || '');
  const body = { mode: 'rename', project: rn.project, to: rn.to, digest: authorize && rn.plan ? rn.plan.digest : '' };
  const out = await fetch('/api/projects/' + (authorize ? 'create' : 'preview'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json()).catch(e => ({ ok: false, problems: [String(e)] }));
  if (authorize) { rn.result = out; if (out.ok) { rn.plan = null; if (window._asProject === out.was) window._asProject = out.project; _asReg = null; asProjectPicker(); } }
  else { rn.plan = out; rn.result = null; }
  window._asRn = rn; asProjects();
};
window.asDeleteSend = async function (authorize) {
  const dl = window._asDel || {};
  const body = { mode: 'delete', project: dl.project, digest: authorize && dl.plan ? dl.plan.digest : '' };
  const out = await fetch('/api/projects/' + (authorize ? 'create' : 'preview'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json()).catch(e => ({ ok: false, problems: [String(e)] }));
  if (authorize) { dl.result = out; if (out.ok) { dl.plan = null; dl.project = null; if (window._asProject === out.project) window._asProject = null; _asReg = null; asProjectPicker(); } }
  else { dl.plan = out; dl.result = null; }
  window._asDel = dl; asProjects();
};
window.asProjectsSend = async function (authorize) {
  asProjectsRead();
  const st = window._asPj, list = x => (x || '').split(',').map(t => t.trim()).filter(Boolean);
  const scope = {}; if (list(st['pj-include']).length) scope.include = list(st['pj-include']); if (list(st['pj-surfaces']).length) scope.surfaces = list(st['pj-surfaces']).map(n => ({ name: n }));
  const body = { mode: st.mode, directory: st['pj-dir'], project: st['pj-name'], system: st['pj-system'], scope: Object.keys(scope).length ? scope : null, capabilities: st.caps || {}, digest: authorize && st.plan ? st.plan.digest : '', proposal: st.proposal || '', decided_by: st['pj-accepted-by'] || '' };
  const w = document.getElementById('pj-working'); if (w) w.innerHTML = '<span class="as-spin"></span> ' + (authorize ? 'Writing\u2026' : 'Previewing\u2026');
  document.querySelectorAll('[data-testid="pj-preview"],[data-testid="pj-authorize"]').forEach(b => { b.disabled = true; });
  if (authorize && st.proposal && !(st['pj-accepted-by'] || '').trim()) { st.result = { ok: false, problems: ['Type your name in Accepted by: accepting a proposal records who accepted it.'] }; asProjects(); return; }
  const out = await fetch('/api/projects/' + (authorize ? 'create' : 'preview'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json()).catch(e => ({ ok: false, problems: [String(e)] }));
  if (authorize) { st.result = out; st.plan = out.ok ? null : st.plan; if (out.ok) { _asReg = null; asProjectPicker(); } }
  else {
    st.plan = out; st.result = null;
    // A coding agent's proposal for this repository is what is reviewed, not the starter: the starter
    // leaves the system undescribed, so writing it past a waiting proposal starts an empty project.
    // The person can still choose the starter (Use the starter file instead); accepting stays theirs.
    const pend = out.pending_proposals || [];
    if (st.mode === 'init' && !st.proposal && pend.length && st.starterFor !== st['pj-dir']) {
      st.proposal = pend[pend.length - 1].id; return window.asProjectsSend(false);
    }
  }
  asProjects();
};
// A status card in the panel while the console works: each step, a spinner on the current one, the
// time taken. It says what is happening — opening a project reads; nothing in it writes.
function asBusy(title, steps) {
  if (!document.getElementById('asSpinStyle')) document.head.insertAdjacentHTML('beforeend', '<style id="asSpinStyle">@keyframes asSpin{to{transform:rotate(360deg)}}.as-spin{display:inline-block;width:12px;height:12px;border:2px solid #e4e4e7;border-top-color:#202124;border-radius:50%;animation:asSpin .8s linear infinite;vertical-align:-2px}</style>');
  const bar = document.getElementById('asSectionBar');
  let box = document.getElementById('asStatus');
  if (!box && bar) { bar.insertAdjacentHTML('afterend', '<div id="asStatus"></div>'); box = document.getElementById('asStatus'); }
  const dim = on => { let n = box && box.nextElementSibling; while (n) { n.style.opacity = on ? '.7' : ''; n = n.nextElementSibling; } };
  const t0 = Date.now(); let at = 0, failed = '';
  const paint = () => { if (!box) return;
    box.innerHTML = '<div class="card" data-testid="as-status" style="font-size:13px"><div style="display:flex;align-items:center;gap:.5rem"><span class="as-spin"></span><strong>' + escapeHtml(title) + '</strong> <span class="muted" style="font-size:12px">' + ((Date.now() - t0) / 1000).toFixed(1) + 's · reading only, nothing is written</span></div>'
      + '<ul style="list-style:none;margin:.4rem 0 0;padding:0;font-size:12px">' + steps.map((x, i) => '<li data-testid="as-status-step" style="padding:.1rem 0;color:' + (i <= at ? '#202124' : '#a1a1aa') + ';font-weight:' + (i === at ? '600' : '400') + '">' + (i < at ? '✓' : i === at ? '…' : '·') + ' ' + escapeHtml(x) + '</li>').join('') + '</ul>'
      + (failed ? '<div style="margin-top:.35rem;font-size:12px">Could not finish: ' + escapeHtml(failed) + '</div>' : '') + '</div>'; };
  dim(true); paint(); const tick = setInterval(paint, 200);
  const end = () => { clearInterval(tick); dim(false); };
  return { step: i => { at = i; paint(); }, done: () => { end(); if (box) box.innerHTML = ''; },
           fail: m => { end(); failed = m; at = Math.max(at, 0); paint(); const sp = box && box.querySelector('.as-spin'); if (sp) sp.remove(); } };
}
// Opens a project on System & Baseline, where its set-up path says what to do next.
window.asOpenProject = async function (name) {
  window._asProject = name; window._asCampaign = null; _asReg = null; _asEvidence = null; window._fmSrc = null;
  await asProjectPicker(); location.hash = '#/system-under-assurance';
};
async function asProjectPicker() {
  const sel = document.getElementById('asProject');
  if (!sel) return;
  const reg = await asRegistry();
  const ps = (reg && reg.projects) || [];
  sel.innerHTML = ps.length ? ps.map(p => '<option value="' + escapeHtml(p) + '"' + (p === reg.project ? ' selected' : '') + '>' + escapeHtml(p) + '</option>').join('') : '<option>No project</option>';
  sel.disabled = ps.length < 2;
  const head = document.getElementById('asProjectHead');
  if (!document.getElementById('asAddProject')) (head || sel).insertAdjacentHTML(head ? 'beforeend' : 'afterend', '<a id="asAddProject" data-testid="add-project" href="#/projects" class="muted" style="font-size:11px;text-decoration:none">+ Add</a>');
  // A long name is cut with an ellipsis in the menu; the whole name is in the open list and here.
  sel.setAttribute('data-tooltip', sel.value || '');
  sel.onchange = async () => {
    window._asProject = sel.value; window._asCampaign = null; _asReg = null; _asEvidence = null; window._fmSrc = null; sel.setAttribute('data-tooltip', sel.value);
    // Opening a project only reads: say what is being read, step by step, in the panel itself.
    const s = asBusy('Opening ' + sel.value, ['Reading its registry from the database and its conjecture.yaml (scope, surfaces, agents)',
      'Working out which failure modes apply', 'Showing the page']);
    try { await asRegistry(); s.step(1); await asCampaignPicker(); s.step(2); await window.assuranceShow(window._appView || 'posture'); s.done(); }
    catch (e) { s.fail(String(e)); }
  };
}
// The Library's collections (console-assurance-lifecycle.md §11), by knowledge type: a closed table,
// so an entry's collection is never read from its wording. A type not listed belongs to none.
const AS_LIBRARY_CATEGORIES = [['doctrine', 'Doctrine'], ['risks', 'Risks'], ['verification', 'Verification']];
const AS_LIBRARY_CATEGORY_OF = {
  principle: 'doctrine', law: 'doctrine', invariant: 'doctrine', contextual_constraint: 'doctrine', constitution: 'doctrine',
  architectural_pattern: 'doctrine', engineering_practice: 'doctrine',
  risk: 'risks', failure_mode: 'risks', failure_family: 'risks', hazard: 'risks', threat: 'risks', vulnerability: 'risks', exploit: 'risks',
  accepted_behaviour: 'risks', anti_pattern: 'risks',
  control: 'verification', mitigation: 'verification', verification_requirement: 'verification', negative_verification_scenario: 'verification', check: 'verification' };
const asLibCategory = tk => AS_LIBRARY_CATEGORY_OF[tk] || '';
const asLibCategoryLabel = k => (AS_LIBRARY_CATEGORIES.find(c => c[0] === k) || [k, k])[1];
// The collection is part of the address (#/library?c=risks), so it is linkable and the section bar can light it.
function asLibCollection() {
  const c = new URLSearchParams((location.hash.split('?')[1]) || '').get('c') || '';
  return AS_LIBRARY_CATEGORIES.some(x => x[0] === c) ? c : '';
}
// A relation read from either end: the entry's own (outgoing) and the ones pointing at it (incoming).
const AS_LIB_REL = { rests_on: ['Rests on', 'Supports'], undermines: ['Undermines', 'Undermined by'], verified_by: ['Verified by', 'Verifies'], guards: ['Guarded by', 'Guards'] };
const asLibRelLabel = t => (AS_LIB_REL[t] || [asHumanize(t)])[0];
function asLibLinks(m) {
  const out = (m.relations || []).filter(r => r && r.to), inc = (m.related_from || []).filter(r => r && r.from);
  const checks = m.verified_by || [], rules = m.rules || [];
  const relTypes = Array.from(new Set([...out, ...inc].map(r => r.type).concat(checks.length ? ['verified_by'] : [], rules.length ? ['guards'] : [])));
  return { key: m.key, req: (m.requires || []).concat(m.requires_any || []), out, inc, checks, rules, relTypes };
}
// An entry's neighbours, linked: what it rests on or undermines, what points at it, its rules and checks.
function asLibNeighbours(i, nameOf) {
  const link = k => '<a href="#/mode/' + encodeURIComponent(k) + '">' + escapeHtml(nameOf[k] || asHumanize(k)) + '</a>';
  const groups = {};
  (i.out || []).forEach(r => { const l = (AS_LIB_REL[r.type] || [asHumanize(r.type)])[0]; (groups[l] = groups[l] || []).push(link(r.to)); });
  (i.inc || []).forEach(r => { const l = (AS_LIB_REL[r.type] || [null, asHumanize(r.type) + ' (from)'])[1]; (groups[l] = groups[l] || []).push(link(r.from)); });
  if ((i.rules || []).length) groups['Guarded by'] = (groups['Guarded by'] || []).concat(i.rules.map(r => escapeHtml(asHumanize(typeof r === 'string' ? r : (r.key || '')))));
  if ((i.checks || []).length) groups['Verified by'] = (groups['Verified by'] || []).concat(i.checks.map(c => '<span class="mono">' + escapeHtml(typeof c === 'string' ? c : (c.id || c.key || '')) + '</span>'));
  const ks = Object.keys(groups);
  if (!ks.length) return '';
  return '<div data-testid="lib-neighbours" style="font-size:12px;margin-top:.2rem">' + ks.map(l => '<span class="muted">' + escapeHtml(l) + ':</span> '
    + groups[l].slice(0, 6).join(', ') + (groups[l].length > 6 ? ' <span class="muted">+' + (groups[l].length - 6) + '</span>' : '')).join(' · ') + '</div>';
}
// Every entry the Library holds, one shape: the explorer and the Framework pages count the same rows.
// Domain classification: one of the four domains, or deliberately cross-domain (stated, never inferred);
// an entry with neither is unclassified, its domain not yet determined. related_domains lets an entry span.
const AS_CROSS_DOMAIN = 'cross_domain';
// What cross-domain means, beside the four domains' own (AS_DIMS[k].covers): the maintainer's wording, 2026-12-11.
const AS_CROSS_DOMAIN_COVERS = 'Engineering practices that apply independently of the system domain.';
function asUnclassified(i) { return !i.domain || (!AS_DIMS[i.domain] && i.domain !== AS_CROSS_DOMAIN); }
function asInDomain(i, k, withCross) { return i.domain === k || (i.rel || []).includes(k) || (withCross && i.domain === AS_CROSS_DOMAIN); }
function asDomainLabel(i) {
  if (i.domain === AS_CROSS_DOMAIN) return 'Cross-domain';
  if (asUnclassified(i)) return 'Unclassified';
  return [AS_DIMS[i.domain].label, ...(i.rel || []).filter(d => AS_DIMS[d]).map(d => AS_DIMS[d].label)].join(' + ');
}
async function asLibItems(reg) {
  const fam = {}; (reg.categories || []).filter(c => c.kind === 'family').forEach(c => { fam[c.key] = c.label; });
  const items = [];
  (reg.failure_modes || []).forEach(m => items.push({ type: 'Failure mode', tk: 'failure_mode', types: m.system_types || [], name: m.name, domain: m.domain, rel: m.related_domains || [], text: m.definition || '', href: '#/mode/' + encodeURIComponent(m.key), meta: (fam[m.family] || '') + (m.provenance === 'local' ? '' : ' · ' + m.provenance), prov: m.provenance, scope: m.scope, spec: m.specific_to || [], ...asLibLinks(m), raw: m }));
  (reg.categories || []).filter(c => c.kind === 'family').forEach(c => items.push({ type: 'Failure family', tk: 'failure_family', name: c.label, domain: c.parent, text: c.definition || '', href: '#/families', meta: c.status || '', prov: c.provenance === 'derived' ? 'local' : c.provenance, scope: c.scope, key: c.key, raw: c }));
  (reg.knowledge || []).forEach(k => items.push({ type: AS_ENTRY_TYPE[k.type] || k.type, tk: k.type, types: k.system_types || [], spec: k.specific_to || [], name: k.name, domain: k.domain, rel: k.related_domains || [], text: k.definition || '', href: '#/mode/' + encodeURIComponent(k.key), meta: '', prov: k.provenance, scope: k.scope, about: k.subject_scope || [], ...asLibLinks(k), raw: k }));
  // Installed packs the project has not adopted: browsable and referenceable without adopting them.
  (reg.installed_knowledge || []).forEach(k => items.push({ type: AS_ENTRY_TYPE[k.type] || (k.type === 'failure_mode' ? 'Failure mode' : k.type), tk: k.type, types: k.system_types || [], spec: k.specific_to || [], name: k.name, domain: k.domain, rel: k.related_domains || [], text: k.definition || '', href: '#/packs', meta: '', prov: k.provenance, installed: true, excluded: !!k.excluded, why: k.exclusion_reason || '', scope: k.scope, about: k.subject_scope || [], ...asLibLinks(k), raw: k }));
  (reg.constitution || []).forEach(r => items.push({ type: 'Constitution rule', tk: 'constitution', name: asHumanize(r.key), domain: r.domain, rel: r.related_domains || [], text: r.principle, href: '#/constitution-' + ({ principle: 'principles', constraint: 'constraints' }[r.section] || r.section), meta: 'v' + r.version, prov: 'local', scope: null, key: r.key, section: r.section, raw: r }));
  return items;
}
// The Library's detail pane: one entry read in place beside the list. Its relationships are grouped by
// the ontology's own wording, read from the entry's side: what it says of others ("Guards against"),
// then what others say of it ("Operationalized by"), its checks, and the project's rules that align.
// Each phrase of the closed reads_as vocabulary has its reading from the other end; an unlisted phrase
// falls back to the relation type's declared inverse, so a new ontology row still reads correctly.
const AS_LIB_INVERSE = { adopts: 'Adopted by', 'belongs to': 'Holds', 'conflicts with': 'In conflict with', detects: 'Detected by',
  establishes: 'Established by', exploits: 'Exploited by', extends: 'Extended by', 'guards against': 'Guarded by', implements: 'Implemented by',
  includes: 'Included in', 'is equivalent to': 'Equivalent to', 'is evaluated by': 'Evaluates', 'is verified by': 'Verifies',
  'is violated by': 'Violates', 'may violate': 'May be violated by', mitigates: 'Mitigated by', operationalizes: 'Operationalized by',
  'predisposes to': 'Made more likely by', prevents: 'Prevented by', prohibits: 'Prohibited by', replaces: 'Replaced by',
  specialises: 'Specialised by', supports: 'Supported by', threatens: 'Threatened by', undermines: 'Undermined by', upholds: 'Upheld by' };
function asLibCap(s) { s = String(s || ''); return s ? s[0].toUpperCase() + s.slice(1) : ''; }
function asLibInverse(o, phrase, relType) {
  if (AS_LIB_INVERSE[phrase]) return AS_LIB_INVERSE[phrase];
  const inv = ((((o && o.relation_types) || {})[relType]) || {}).inverse || phrase;
  return asLibCap(String(inv).replace(/^is /, ''));
}
// ctx: { reg, o, byKey (Library items by key), srcLabel(item), back(), fwd(), canBack, canFwd, open(key) }
function asLibPane(el, key, ctx) {
  const { reg, o, byKey } = ctx;
  const it = byKey[key], m = it ? it.raw || {} : null;
  const nav = '<span class="row" style="gap:.25rem"><button type="button" class="secondary" data-lib-nav="back" data-testid="lib-detail-back" aria-label="Back"' + (ctx.canBack ? '' : ' disabled') + ' style="font-size:12px;padding:.1rem .5rem">←</button>'
    + '<button type="button" class="secondary" data-lib-nav="fwd" data-testid="lib-detail-forward" aria-label="Forward"' + (ctx.canFwd ? '' : ' disabled') + ' style="font-size:12px;padding:.1rem .5rem">→</button></span>';
  if (!it) { el.innerHTML = '<div class="row" style="justify-content:flex-end">' + nav + '</div><p class="muted" style="font-size:13px">' + (key ? '<span class="mono">' + escapeHtml(key) + '</span> is not an entry of the knowledge shown here.' : 'Choose an entry to read it here.') + '</p>'; return asLibPaneWire(el, ctx); }
  const tk = it.tk === 'constitution' ? 'constitution_rule' : it.tk;
  const typeOf = k => byKey[k] ? (byKey[k].tk === 'constitution' ? 'constitution_rule' : byKey[k].tk) : asTypeOf(reg, k);
  const nameOf = k => (byKey[k] && byKey[k].name) || ((asEntryOf(reg, k) || {}).name) || asHumanize(k);
  const typeLabel = k => k === 'constitution_rule' ? 'Constitution rule' : k === 'failure_family' ? 'Failure family' : asTypeLabel(k);
  const groups = [], add = (label, entry) => { let g = groups.find(x => x.label === label); if (!g) groups.push(g = { label, items: [] }); g.items.push(entry); };
  const relType = tk === 'constitution_rule' ? 'constitution' : tk;
  (m.relations || []).forEach(r => { if (r && r.to) add(asLibCap(asReadsAs(o, relType, r.type, typeOf(r.to))), { key: r.to }); });
  if (m.specialises) add('Specialises', { key: m.specialises });
  (m.guards || []).forEach(g => add('Guards against', { key: g }));
  (m.related_from || []).forEach(r => { if (r && r.from) { const ft = typeOf(r.from); add(asLibInverse(o, asReadsAs(o, ft === 'constitution_rule' ? 'constitution' : ft, r.type, relType), r.type), { key: r.from }); } });
  // The project's constitution rules hold their guard links themselves: read them from this end too.
  if (tk === 'failure_mode') (reg.constitution || []).filter(r => (r.guards || []).includes(key)).forEach(r => add('Guarded by', { key: r.key }));
  (m.verified_by || []).forEach(c => add('Verified by', { key: c, check: true }));
  (m.rules || []).forEach(r => add('Project alignment', { key: r.rule, note: asLibCap(r.reads_as) + ' this' + (r.extent === 'partial' ? ', in part' : ''), chip: asRuleRelationChip(r) }));
  const entryRow = e => {
    const known = !e.check && (byKey[e.key] || asEntryOf(reg, e.key));
    const body = '<span style="display:block;font-size:13px;overflow-wrap:anywhere' + (e.check ? ';font-family:ui-monospace,monospace;font-size:12px' : '') + '">' + escapeHtml(e.check ? e.key : nameOf(e.key)) + '</span><span class="muted" style="display:block;font-size:12px">'
      + escapeHtml(e.check ? 'Check' : [byKey[e.key] && byKey[e.key].tk === 'constitution' ? 'Constitution rule' + (byKey[e.key].section ? ' (' + byKey[e.key].section + ')' : '') : typeLabel(typeOf(e.key)), e.note].filter(Boolean).join(' · ')) + '</span>' + (e.chip ? ' ' + e.chip : '');
    return known ? '<button type="button" data-lib-open="' + escapeHtml(e.key) + '" data-testid="lib-related" style="all:unset;box-sizing:border-box;cursor:pointer;display:flex;width:100%;gap:.5rem;padding:.35rem .3rem;border-radius:.4rem"><span style="flex:1;min-width:0">' + body + '</span><span class="muted">›</span></button>'
      : '<div style="padding:.35rem .3rem">' + body + '</div>';
  };
  const rel = groups.length ? groups.map(g => '<details open data-testid="lib-rel-group" data-label="' + escapeHtml(g.label) + '" style="border-top:1px solid #f4f4f5;padding:.4rem 0"><summary style="cursor:pointer;font-size:13px;font-weight:600;display:flex;justify-content:space-between">' + escapeHtml(g.label) + '<span class="muted" style="font-weight:400">' + g.items.length + '</span></summary>'
    + g.items.map(entryRow).join('') + '</details>').join('') : '<p class="muted" style="font-size:12px">No relationships stated yet.</p>';
  const dom = it.domain === AS_CROSS_DOMAIN ? 'Cross-domain' : ((AS_DIMS[it.domain] || {}).label) || 'Unclassified';
  const chips = [dom].concat((it.rel || []).map(d => ((AS_DIMS[d] || {}).label) || d).map(x => 'also ' + x))
    .concat([({ foundational: 'Foundational', capability_specific: 'Capability-specific', architecture_specific: 'Architecture-specific', implementation_specific: 'Implementation-specific' })[it.scope]])
    .concat((it.about || []).includes('engineering') ? ['Engineering work'] : []).filter(Boolean);
  const fact = (k, v) => '<div class="row" style="justify-content:space-between;gap:1rem;font-size:12px;padding:.25rem 0"><span class="muted">' + k + '</span><span style="text-align:right">' + v + '</span></div>';
  const src = ctx.srcLabel(it);
  const fam = tk === 'failure_mode' && m.family ? (((reg.categories || []).find(c => c.key === m.family) || {}).label || m.family) : '';
  const appl = tk === 'failure_mode' && m.applicability_state ? (AS_APPL_STATES.find(x => x[0] === m.applicability_state) || AS_APPL_STATES[2]) : null;
  const ident = [['Identifier', '<span class="mono">' + escapeHtml(key) + '</span>'], m.source && ['Defined in', '<span class="mono">' + escapeHtml(m.source) + '</span>'],
    (m.packs || []).length && ['In packs', m.packs.map(x => escapeHtml(String(x).replace(/^pack:/, ''))).join(', ')],
    m.locus && AS_LOCUS[m.locus] && ['Locus', escapeHtml(AS_LOCUS[m.locus][1])],
    ((m.requires || []).length || (m.requires_any || []).length) && ['Needs', escapeHtml(asNeeds(m, asHumanize))],
    it.tk === 'constitution' && ['Version', escapeHtml(String(m.version || ''))],
    it.tk === 'constitution' && (m.enforced_by || []).length && ['Enforced by', m.enforced_by.map(x => '<span class="mono">' + escapeHtml(x) + '</span>').join('<br>')]].filter(Boolean);
  const full = it.installed || it.tk === 'failure_family' ? '' : it.tk === 'constitution' ? it.href : '#/mode/' + encodeURIComponent(key);
  el.innerHTML = '<div data-testid="lib-detail-entry" data-key="' + escapeHtml(key) + '">'
    + '<div class="row" style="justify-content:space-between;gap:.5rem"><span class="muted" data-testid="lib-detail-context" style="font-size:12px">' + escapeHtml((it.tk === 'constitution' ? 'Constitution rule' + (it.section ? ' (' + it.section + ')' : '') : it.type) + ' / ' + src) + '</span>' + nav + '</div>'
    + '<div style="font-size:20px;font-weight:600;margin:.35rem 0 .3rem">' + escapeHtml(it.name || key) + '</div>'
    + (it.text ? '<p style="font-size:13px;margin:0 0 .45rem;color:#3f3f46">' + escapeHtml(it.text) + '</p>' : '')
    + '<div class="row" style="gap:.3rem;flex-wrap:wrap">' + chips.map(c => '<span style="font-size:12px;border:1px solid #e4e4e7;border-radius:.4rem;padding:.05rem .4rem;color:#52525b">' + escapeHtml(c) + '</span>').join('') + (it.raw && it.raw.type ? ' ' + asEntryStatus(it.raw) : '') + '</div>'
    + '<div style="border-top:1px solid #f4f4f5;margin-top:.7rem;padding-top:.4rem">'
    + fact('Source', escapeHtml(src))
    + (it.excluded ? fact('Excluded by this project', escapeHtml(it.why || 'no reason given')) : it.installed ? fact('Adoption', 'its pack is not adopted') : '')
    + (fam ? fact('Family', escapeHtml(fam)) : '') + (appl ? fact('Applies here', asChip(appl[1], appl[2], appl[3])) : '')
    + (AS_OBLIGATION_TYPES.includes(it.tk) && it.prov !== 'local' && !it.installed ? fact('Project alignment', '<span data-testid="entry-alignment" data-alignment-of="' + escapeHtml(key) + '" class="muted">reading…</span>') : '')
    + '</div>'
    + '<div style="margin-top:.7rem"><div style="font-size:15px;font-weight:600;margin-bottom:.2rem">Relationships</div>' + rel + '</div>'
    + '<details data-testid="lib-detail-identifiers" style="border-top:1px solid #f4f4f5;margin-top:.5rem;padding-top:.4rem"><summary class="muted" style="cursor:pointer;font-size:12px">Identifiers and provenance</summary>'
    + ident.map(([k, v]) => fact(k, v)).join('') + (full ? '<div style="font-size:12px;margin-top:.3rem"><a href="' + full + '">Open the full page</a></div>' : '') + '</details></div>';
  if (AS_OBLIGATION_TYPES.includes(it.tk)) asFillEntryAlignment(el);
  asLibPaneWire(el, ctx);
}
function asLibPaneWire(el, ctx) {
  el.querySelectorAll('[data-lib-open]').forEach(b => { b.onclick = () => ctx.open(b.getAttribute('data-lib-open')); });
  el.querySelectorAll('[data-lib-nav]').forEach(b => { b.onclick = () => (b.getAttribute('data-lib-nav') === 'back' ? ctx.back() : ctx.fwd()); });
}
// The Library: one search, the four assurance domains as the way in, the three collections, and
// everything else (type, archetype, capability, relationship, source) behind Filters. Archetypes and
// capabilities decide relevance; they are not how knowledge is organised, so they are filters here
// and pages under Framework.
async function asLibrary() {
  const box = document.getElementById('asLibrary'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const [items, libOnt] = await Promise.all([asLibItems(reg), asOntologyData().catch(() => ({}))]);
  const byKey = {}; items.forEach(i => { if (i.key && !byKey[i.key]) byKey[i.key] = i; });
  // Whose knowledge a row is: Conjecture's foundation, a pack the project adopts, or the project's
  // own registry. Without this a project's own, implementation-level modes read as general knowledge.
  const srcLabel = p => asSourceOf(p, reg).label;
  const srcKind = p => !p || p === 'local' ? 'own' : p === 'foundation' ? 'foundation' : 'library';
  // An installed pack's entry the project has not adopted is its own source: available, not held to.
  // An entry the project excluded from a pack it adopts stays in the knowledge base, said as excluded.
  const srcKindOf = i => i.excluded ? 'excluded' : i.installed ? 'installed' : srcKind(i.prov);
  // The whole of Conjecture's knowledge base: the foundation and every installed pack, adopted or not.
  // No source chosen: what the project holds (its own, adopted packs, the foundation). 'all' adds the
  // packs it has not adopted and the entries it excluded: the library and the project together.
  const inSrc = i => !st.src ? !i.installed : st.src === 'all' ? true : st.src === 'reference' ? srcKindOf(i) !== 'own' : srcKindOf(i) === st.src;
  const defining = k => ((((reg.taxonomy || {}).system_types || {})[k] || {}).defining_capabilities) || [];
  const scopeLabel = sc => ({ foundational: 'Foundational', capability_specific: 'Capability-specific', architecture_specific: 'Architecture-specific', implementation_specific: 'Implementation-specific' })[sc] || '';
  const archLabel = k => ((((reg.taxonomy || {}).system_types || {})[k] || {}).label) || ((AS_SYSTEM_TYPES.find(t => t.key === k) || {}).label) || asHumanize(k);
  const st = window._asLib || (window._asLib = { q: '', type: '', dom: '', ctx: '', src: '', spec: false });
  st.cap = st.cap || ''; st.rel = st.rel || '';
  st.hist = st.hist || []; st.hpos = st.hpos || 0;
  st.cat = asLibCollection();
  const nameOf = {}; items.forEach(i => { if (i.key) nameOf[i.key] = i.name; });
  const caps = Array.from(new Set(items.flatMap(i => i.req || []))).sort();
  const rels = Array.from(new Set(items.flatMap(i => i.relTypes || []))).sort();
  const archs = Array.from(new Set(items.flatMap(i => i.types || [])));
  const types = Array.from(new Set(items.map(i => i.tk)));
  // A filter the list no longer offers would hide every row with no visible way to undo it; it is dropped.
  if (st.cap && !caps.includes(st.cap)) st.cap = '';
  if (st.rel && !rels.includes(st.rel)) st.rel = '';
  if (st.ctx && !archs.includes(st.ctx)) { st.ctx = ''; st.spec = false; }
  if (st.type && !types.includes(st.type)) st.type = '';
  if (st.dom && !AS_DIMS[st.dom] && st.dom !== 'unclassified') st.dom = '';
  const hasLib = items.some(i => srcKindOf(i) === 'library');
  const nInst = items.filter(i => srcKindOf(i) === 'installed').length, nExcl = items.filter(i => i.excluded).length;
  // What the project holds is shown by default; an unadopted pack's entries when that source is chosen.
  const held = inSrc;
  const nOwn = items.filter(i => srcKindOf(i) === 'own').length, nFound = items.filter(i => srcKindOf(i) === 'foundation').length;
  const inColl = items.filter(i => held(i) && (!st.cat || asLibCategory(i.tk) === st.cat));
  const nMore = [st.ctx, st.cap, st.rel].filter(Boolean).length;
  const field = (label, body) => '<div><div class="muted" style="font-size:11px;margin-bottom:.25rem">' + escapeHtml(label) + '</div>' + body + '</div>';
  // The four domains are the primary way in: each card filters to its domain, a second click clears it.
  const domCard = ([k, d]) => { const on = st.dom === k, n = inColl.filter(i => asInDomain(i, k, true)).length;
    return '<button type="button" class="asLibD" data-testid="lib-domain-' + k + '" data-tooltip="' + escapeHtml(d.covers || '') + '" data-v="' + (on ? '' : k) + '" aria-pressed="' + on + '" style="all:unset;box-sizing:border-box;cursor:pointer;display:block;padding:.7rem .8rem;border-radius:.7rem;background:' + (on ? '#fff' : '#f4f4f5') + ';box-shadow:' + (on ? 'inset 0 0 0 1.5px #2563eb' : 'inset 0 0 0 1px #e4e4e7') + '">'
      + asIcon(d.icon, on ? '#2563eb' : '#3f3f46') + '<div style="font-size:14px;font-weight:600;margin-top:.45rem">' + escapeHtml(d.label) + '</div>'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(d.sub || '') + '</div><div class="muted" style="font-size:12px;margin-top:.25rem">' + n + ' ' + (n === 1 ? 'entry' : 'entries') + '</div></button>'; };
  // The cards count entries with a primary domain; the rest apply in all four and are said here, so the
  // cards and the total reconcile.
  const crossIn = inColl.filter(i => i.domain === AS_CROSS_DOMAIN), unclIn = inColl.filter(asUnclassified);
  // The toolbar: Collection · Type · Source as compact selects, and More filters for the rest. Type
  // offers only the types of the chosen collection, grouped as everywhere else.
  const tsel = (tid, id, opts, val, label) => '<select id="' + id + '" data-testid="' + tid + '" aria-label="' + label + '" style="font-size:13px;padding:.35rem .55rem;border:1px solid #e4e4e7;border-radius:.5rem;background:#fff;color:#202124;max-width:15rem">' + opts + '</select>';
  const opt = (v, l, on) => '<option value="' + escapeHtml(v) + '"' + (on ? ' selected' : '') + '>' + escapeHtml(l) + '</option>';
  const collTypes = types.filter(t => !st.cat || asLibCategory(t) === st.cat);
  if (st.type && !collTypes.includes(st.type)) st.type = '';
  const typeOpts = opt('', 'All types', !st.type) + AS_KNOWLEDGE_GROUPS.concat([['Other', types.filter(t => !AS_KNOWLEDGE_GROUPS.some(g => g[1].includes(t)))]])
    .map(([g, ts]) => { const here = ts.filter((t, i, a) => collTypes.includes(t) && a.indexOf(t) === i);
      return here.length ? '<optgroup label="' + escapeHtml(g) + '">' + here.map(t => opt(t, asTypeLabel(t) + ' · ' + inColl.filter(i => i.tk === t).length, st.type === t)).join('') + '</optgroup>' : ''; }).join('');
  const nRef = items.filter(i => srcKindOf(i) !== 'own').length;
  const srcOpts = opt('', 'What this project holds · ' + items.filter(i => !i.installed).length, !st.src) + opt('all', 'Everything: the library and this project · ' + items.length, st.src === 'all') + opt('reference', 'Conjecture knowledge base (foundation and all packs) · ' + nRef, st.src === 'reference') + (nFound ? opt('foundation', 'Foundation · Conjecture · ' + nFound, st.src === 'foundation') : '') + (hasLib || st.src === 'library' ? opt('library', 'Packs · adopted · ' + items.filter(i => srcKindOf(i) === 'library').length, st.src === 'library') : '') + (nInst ? opt('installed', 'Packs · not adopted · ' + nInst, st.src === 'installed') : '') + (nExcl ? opt('excluded', 'Packs · excluded by this project · ' + nExcl, st.src === 'excluded') : '') + opt('own', 'This project · ' + (reg.project || '') + ' · ' + nOwn, st.src === 'own');
  const collOpts = opt('', 'All collections', !st.cat) + AS_LIBRARY_CATEGORIES.map(([k, l]) => opt(k, l + ' · ' + items.filter(i => asLibCategory(i.tk) === k).length, st.cat === k)).join('');
  const sel = (tid, id, any, opts, val) => '<select id="' + id + '" data-testid="' + tid + '" style="font-size:13px;padding:.3rem .5rem;border:1px solid #e4e4e7;border-radius:.5rem;background:#fff;width:100%"><option value="">' + escapeHtml(any) + '</option>'
    + opts.map(([v, l]) => '<option value="' + escapeHtml(v) + '"' + (v === val ? ' selected' : '') + '>' + escapeHtml(l) + '</option>').join('') + '</select>';
  const btn = (cls, val, label, on) => '<button type="button" class="secondary ' + cls + '" data-testid="' + cls + '-' + (val || 'all') + '" data-v="' + val + '" style="font-size:12px;' + (on ? 'background:#202124;color:#fff;border-color:#202124' : '') + '">' + escapeHtml(label) + '</button>';
  // Chips only for what is on, each removable, with Clear all.
  const active = [st.cat && ['cat', 'Collection: ' + asLibCategoryLabel(st.cat)], st.dom && ['dom', 'Domain: ' + (st.dom === 'unclassified' ? 'Unclassified' : AS_DIMS[st.dom].label)], st.type && ['type', 'Type: ' + asTypeLabel(st.type)], st.ctx && ['ctx', 'Archetype: ' + archLabel(st.ctx) + (st.spec ? ' (specific to it)' : '')],
    st.cap && ['cap', 'Needs: ' + asHumanize(st.cap)], st.rel && ['rel', 'Relationship: ' + asLibRelLabel(st.rel)], st.src && ['src', 'Source: ' + ({ all: 'Everything', reference: 'Conjecture knowledge base', foundation: 'Foundation', library: 'Packs, adopted', installed: 'Packs, not adopted', excluded: 'Packs, excluded by this project', own: 'This project' })[st.src]]].filter(Boolean);
  box.innerHTML = '<div class="card">'
    + '<div data-testid="lib-domains" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.5rem">' + Object.entries(AS_DIMS).map(domCard).join('') + '</div>'
    + ((crossIn.length || unclIn.length) ? '<div class="muted" data-testid="lib-cross-total" style="font-size:12px;margin-top:.4rem">'
      + (crossIn.length ? '<span data-tooltip="' + escapeHtml(AS_CROSS_DOMAIN_COVERS) + '">' + crossIn.length + ' cross-domain ' + (crossIn.length === 1 ? 'entry, counted' : 'entries, counted') + ' in every domain.</span> ' : '')
      + (unclIn.length ? '<button type="button" class="secondary asLibD" data-testid="lib-unclassified" data-v="' + (st.dom === 'unclassified' ? '' : 'unclassified') + '" style="font-size:12px;padding:.1rem .5rem">' + unclIn.length + ' unclassified</button> domain not yet determined.' : '') + '</div>' : '')
    + '</div><div data-testid="lib-search-header" style="position:sticky;top:0;z-index:5;background:#fff;border:1px solid #e4e4e7;border-radius:.75rem;padding:.6rem .8rem;margin-bottom:.8rem;box-shadow:0 2px 6px rgba(0,0,0,.04)">'
    + '<input class="as-field" id="asLibQ" type="search" placeholder="Search rules, failure modes, controls…" value="' + escapeHtml(st.q) + '" style="width:100%">'
    + '<div data-testid="lib-toolbar" style="display:flex;flex-wrap:wrap;gap:.4rem;margin-top:.5rem;align-items:center">'
    + tsel('lib-f-collection', 'asLibCollSel', collOpts, st.cat, 'Collection') + tsel('lib-f-type', 'asLibTypeSel', typeOpts, st.type, 'Knowledge type') + tsel('lib-f-source', 'asLibSrcSel', srcOpts, st.src, 'Source')
    + '<button type="button" class="secondary" id="asLibAdv" data-testid="lib-filters-toggle" aria-expanded="' + !!st.adv + '" style="font-size:13px;white-space:nowrap;margin-left:auto">More filters' + (nMore ? ' · ' + nMore : '') + '</button></div>'
    + (st.adv ? '<div data-testid="lib-filters" style="border:1px solid #e4e4e7;border-radius:.6rem;padding:.6rem .7rem;margin-top:.45rem;display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.6rem">'
      + field('Applies to system archetype', sel('lib-f-archetype', 'asLibCtxSel', 'Any archetype', archs.map(k => [k, archLabel(k) + ' · ' + items.filter(i => (i.types || []).includes(k)).length]).sort((a, b) => a[1].localeCompare(b[1])), st.ctx)
        + (st.ctx ? '<div style="display:flex;gap:.25rem;margin-top:.3rem">' + btn('asLibF', '', 'Everything that fits', !st.spec) + btn('asLibF', 'spec', 'Specific to it', st.spec) + '</div>' : ''))
      + field('Needs capability', sel('lib-f-capability', 'asLibCapSel', 'Any capability', caps.map(c => [c, asHumanize(c) + ' · ' + items.filter(i => (i.req || []).includes(c)).length]), st.cap))
      + field('Relationship', sel('lib-f-relationship', 'asLibRelSel', 'Any relationship', rels.map(r => [r, asLibRelLabel(r) + ' · ' + items.filter(i => (i.relTypes || []).includes(r)).length]), st.rel))
      + '</div>' : '')
    + (active.length ? '<div data-testid="lib-active" style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.5rem;align-items:center">' + active.map(([k, l]) => '<span style="font-size:12px;background:#eff6ff;color:#1d4ed8;border-radius:999px;padding:.15rem .3rem .15rem .6rem">' + escapeHtml(l) + ' <button type="button" class="asLibX" data-k="' + k + '" data-testid="lib-clear-' + k + '" aria-label="Remove" style="all:unset;cursor:pointer;padding:0 .3rem">×</button></span>').join('') + '<button type="button" class="asLibX" data-k="all" data-testid="lib-clear-all" style="all:unset;cursor:pointer;font-size:12px;color:#52525b;margin-left:.3rem">Clear all</button></div>' : '')
    + '</div>'
    + '<div class="card" id="asLibRes" data-testid="lib-results"></div>';
  const under = st.cat ? AS_SECTIONS.find(x => x.key === 'library').tabs.find(t => t.under && t.label.toLowerCase() === st.cat) : null;
  const render = () => {
    const q = st.q.trim().toLowerCase();
    const base = i => (!st.cat || asLibCategory(i.tk) === st.cat) && (!st.cap || (i.req || []).includes(st.cap)) && (!st.rel || (i.relTypes || []).includes(st.rel)) && (!st.ctx || (i.types || []).includes(st.ctx)) && (!st.type || i.tk === st.type) && inSrc(i) && (!st.spec || !st.ctx || (i.spec || []).includes(st.ctx)) && (!q || (i.name + ' ' + i.text + ' ' + i.meta + ' ' + (i.key || '')).toLowerCase().includes(q));
    // An entry with no primary domain applies across all four: a domain lens leaves it out unless asked.
    // A domain view holds the entries placed in it (primary or related) and, unless excluded, the
    // entries deliberately classified cross-domain. Unclassified entries are never assumed to belong.
    const rows = items.filter(i => base(i) && (!st.dom || (st.dom === 'unclassified' ? asUnclassified(i) : asInDomain(i, st.dom, !st.noCross))));
    const nCross = st.dom && st.dom !== 'unclassified' ? items.filter(i => base(i) && i.domain === AS_CROSS_DOMAIN).length : 0;
    const res = document.getElementById('asLibRes');
    if (!rows.length && st.src === 'library' && !hasLib) { res.innerHTML = '<div style="font-size:13px">This project adopts no library pack, so every entry here is its own. <a href="#/packs">See the packs</a> it could adopt.</div>'; return; }
    if (!rows.length && st.spec && st.ctx && !(q || st.type || st.dom || st.src || st.cat || st.cap || st.rel)) {
      const dc = defining(st.ctx);
      res.innerHTML = '<div style="font-size:13px">' + (dc.length ? 'No entry here needs ' + escapeHtml(dc.map(asHumanize).join(' or ').toLowerCase()) + ', the capability that makes a system this archetype. The ones that fit only do not rule it out.' : 'This archetype has no defining capability of its own, so nothing is specific to it.') + '</div>';
      return;
    }
    // The title names what the list holds: the collection, and the source when one is chosen. With no
    // source chosen the list is what the project holds (its own, its adopted packs, the foundation).
    const srcTitle = { all: 'the library and this project', reference: 'Conjecture knowledge base', foundation: 'Foundation', library: 'Packs, adopted', installed: 'Packs, not adopted', excluded: 'Packs, excluded by this project', own: 'This project' }[st.src];
    const title = (st.cat ? asLibCategoryLabel(st.cat) : srcTitle ? 'All entries' : 'All knowledge this project holds') + (srcTitle ? ' · ' + srcTitle : '') + (st.dom ? ' · ' + (st.dom === 'unclassified' ? 'Unclassified' : AS_DIMS[st.dom].label) : '');
    // A collection is kept in the address, so it can be on without having just been chosen: the
    // heading that names it carries the way back to everything.
    let h = '<div style="display:flex;justify-content:space-between;align-items:baseline;gap:1rem"><span><strong style="font-size:15px">' + escapeHtml(title) + '</strong>'
      + (st.cat ? ' <a href="#/library" data-testid="lib-show-all" style="font-size:12px;color:#2563eb;text-decoration:none;margin-left:.4rem">Show all knowledge ×</a>' : '') + '</span><span class="muted" style="font-size:12px">' + rows.length + ' of ' + items.filter(held).length + ' entries</span></div>'
      + (under ? '<div data-testid="lib-collection-pages" class="muted" style="font-size:12px;margin-top:.25rem">Pages in this collection: ' + under.views.map(v => '<a href="#/' + v[0] + '" style="color:#52525b">' + escapeHtml(v[1]) + '</a>').join(' · ') + '</div>' : '');
    if (!rows.length) {
      h += '<div style="font-size:13px;margin-top:.6rem" data-testid="lib-empty">No entry matches ' + escapeHtml([q && 'the search "' + st.q.trim() + '"'].concat(active.map(a => a[1].toLowerCase())).filter(Boolean).join(', ') || 'here') + '. <button type="button" class="secondary asLibX" data-k="all">Clear filters</button></div>';
    } else {
      // Two panes: a compact list (35%) and the chosen entry read in place (65%), each scrolling on its
      // own. Choosing an entry redraws only the pane and the highlight, so filters and the list's
      // position are kept.
      if (!rows.some(i => i.key === st.sel)) { st.sel = rows[0].key; st.hist = [st.sel]; st.hpos = 0; }
      const shown = rows.slice(0, 400);
      h += '<div data-testid="lib-split" style="display:grid;grid-template-columns:minmax(0,35fr) minmax(0,65fr);gap:1rem;margin-top:.6rem;align-items:start">'
        + '<div id="asLibList" data-testid="lib-list" style="max-height:calc(100vh - 13rem);overflow:auto;padding-right:.25rem"><div class="muted" style="font-size:11px;letter-spacing:.04em;text-transform:uppercase;margin-bottom:.3rem">Knowledge entries</div>'
        + shown.map(i => '<button type="button" class="asLibRow" data-k="' + escapeHtml(i.key || '') + '" data-testid="lib-row" style="all:unset;box-sizing:border-box;cursor:pointer;display:block;width:100%;padding:.5rem .6rem;border-radius:.5rem;margin-bottom:.25rem;background:' + (i.key === st.sel ? '#eff6ff' : '#f4f4f5') + '">'
          + '<span style="display:block;font-size:13px;font-weight:600">' + escapeHtml(i.name) + '</span>'
          + '<span class="muted" style="display:block;font-size:12px">' + escapeHtml(i.type) + ' · ' + escapeHtml(asDomainLabel(i)) + '</span>'
          + '<span class="muted" style="display:block;font-size:11px"><span data-testid="lib-source-' + srcKindOf(i) + '">' + escapeHtml(srcLabel(i.prov) + (i.excluded ? ', excluded by this project' : i.installed ? ', not adopted' : '')) + '</span>'
          + ((i.about || []).includes('engineering') ? ' · <span data-testid="lib-engineering-work">Engineering work</span>' : '') + '</span>'
          + (st.rel ? asLibNeighbours(i, nameOf) : '') + '</button>').join('')
        + (rows.length > 400 ? '<div class="muted" style="font-size:12px;padding-top:.4rem">Showing the first 400; search or filter to narrow.</div>' : '') + '</div>'
        + '<div id="asLibPane" data-testid="lib-detail" style="max-height:calc(100vh - 13rem);overflow:auto;border-left:1px solid #f4f4f5;padding-left:1rem"></div></div>';
    }
    if (nCross) h += '<div class="muted" data-testid="lib-cross" style="font-size:12px;border-top:1px solid #f4f4f5;padding-top:.5rem;margin-top:.2rem">' + (st.noCross ? 'Not shown: ' : 'Including ') + nCross + ' cross-domain ' + (nCross === 1 ? 'entry' : 'entries') + ', which apply in every domain. <button type="button" id="asLibCross" class="secondary" style="font-size:12px;padding:.1rem .5rem">' + (st.noCross ? 'Include them' : 'Exclude them') + '</button></div>';
    res.innerHTML = h;
    if (rows.length) {
      const showPane = () => asLibPane(document.getElementById('asLibPane'), st.sel, paneCtx());
      const paneCtx = () => ({ reg, o: libOnt, byKey, srcLabel: i => srcLabel(i.prov) + (i.excluded ? ', excluded by this project' : i.installed ? ', not adopted' : ''),
        canBack: st.hpos > 0, canFwd: st.hpos < st.hist.length - 1,
        back: () => { if (st.hpos > 0) { st.sel = st.hist[--st.hpos]; mark(); showPane(); } },
        fwd: () => { if (st.hpos < st.hist.length - 1) { st.sel = st.hist[++st.hpos]; mark(); showPane(); } },
        open: k => { st.hist = st.hist.slice(0, st.hpos + 1).concat([k]); st.hpos = st.hist.length - 1; st.sel = k; mark(); showPane(); document.getElementById('asLibPane').scrollTop = 0; } });
      const mark = () => res.querySelectorAll('.asLibRow').forEach(b => { b.style.background = b.getAttribute('data-k') === st.sel ? '#eff6ff' : '#f4f4f5'; });
      res.querySelectorAll('.asLibRow').forEach(b => { b.onclick = () => paneCtx().open(b.getAttribute('data-k')); });
      showPane();
    }
    const cx = document.getElementById('asLibCross'); if (cx) cx.onclick = () => { st.noCross = !st.noCross; render(); };
    res.querySelectorAll('.asLibX').forEach(wireClear);
  };
  const clearOne = k => { if (k === 'all') { Object.assign(st, { q: '', type: '', dom: '', ctx: '', src: '', spec: false, cap: '', rel: '', cross: false }); if (st.cat) { location.hash = '#/library'; return; } }
    else if (k === 'cat') { location.hash = '#/library'; return; }
    else { st[k] = ''; if (k === 'ctx') st.spec = false; } asLibrary(); };
  const wireClear = b => { b.onclick = () => clearOne(b.getAttribute('data-k')); };
  render();
  const qi = document.getElementById('asLibQ');
  qi.oninput = () => { st.q = qi.value; render(); };
  document.getElementById('asLibAdv').onclick = () => { st.adv = !st.adv; asLibrary(); };
  box.querySelectorAll('.asLibX').forEach(wireClear);
  const onSel = (id, k) => { const e = document.getElementById(id); if (e) e.onchange = () => { st[k] = e.value; if (k === 'ctx') st.spec = false; asLibrary(); }; };
  onSel('asLibCtxSel', 'ctx'); onSel('asLibCapSel', 'cap'); onSel('asLibRelSel', 'rel');
  onSel('asLibTypeSel', 'type'); onSel('asLibSrcSel', 'src');
  const cs = document.getElementById('asLibCollSel'); if (cs) cs.onchange = () => { location.hash = '#/library' + (cs.value ? '?c=' + cs.value : ''); };
  box.querySelectorAll('.asLibD').forEach(b => { b.onclick = () => { st.dom = b.getAttribute('data-v'); st.noCross = false; asLibrary(); }; });
  box.querySelectorAll('.asLibF').forEach(b => { b.onclick = () => { st.spec = b.getAttribute('data-v') === 'spec'; asLibrary(); }; });
}
// Opens the Library filtered: from a Framework page (a domain, an archetype, a capability).
window.asOpenLibrary = function (filter) {
  const st = window._asLib || (window._asLib = { q: '', type: '', dom: '', ctx: '', src: '', spec: false });
  Object.assign(st, { q: '', type: '', dom: '', ctx: '', src: '', spec: false, cap: '', rel: '', cross: false }, filter || {});
  if (filter && (filter.ctx || filter.cap)) st.adv = true;
  if (location.hash === '#/library') asLibrary(); else location.hash = '#/library';
};
// Framework › Assurance domains: the four domains, what each asks, what it covers, and how much
// knowledge sits in it. The Grounding card names its formal identifier.
async function asAssuranceDomains() {
  const box = document.getElementById('asAssuranceDomains'), reg = await asRegistry();
  const items = reg.available ? await asLibItems(reg) : [];
  const cross = items.filter(i => i.domain === AS_CROSS_DOMAIN).length, uncl = items.filter(asUnclassified).length;
  box.innerHTML = '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(18rem,1fr));gap:.75rem">' + Object.entries(AS_DIMS).map(([k, d]) => {
    const n = items.filter(i => asInDomain(i, k, true)).length;
    return '<div class="card" data-testid="domain-card-' + k + '" style="margin:0"><div style="display:flex;align-items:center;gap:.5rem">' + asIcon(d.icon) + '<strong style="font-size:16px">' + escapeHtml(d.label) + '</strong><span class="muted" style="font-size:12px">' + escapeHtml(d.sub || '') + '</span></div>'
      + '<p style="font-size:13px;margin:.5rem 0">' + escapeHtml(d.q) + '</p>'
      + '<div style="display:flex;flex-wrap:wrap;gap:.25rem">' + d.concerns.map(c => '<span style="font-size:12px;background:#f4f4f5;border-radius:.3rem;padding:.1rem .45rem">' + escapeHtml(c) + '</span>').join('') + '</div>'
      + (d.formal ? '<p class="muted" data-testid="domain-formal" style="font-size:12px;margin:.5rem 0 0">Formal identifier: <span class="mono">' + escapeHtml(d.formal) + '</span>. Shown as ' + escapeHtml(d.label) + ' so it is not confused with the Library, which holds all of Conjecture’s knowledge.</p>' : '')
      + '<div style="display:flex;gap:1rem;margin-top:.6rem;font-size:13px"><a href="#/library" onclick="asOpenLibrary({dom:\'' + k + '\'});return false" style="color:inherit">' + n + ' ' + (n === 1 ? 'entry' : 'entries') + ' in the Library ›</a><a href="#/domain-' + k + '" class="muted" style="text-decoration:none">Posture in this domain ›</a></div></div>';
  }).join('') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:.6rem 0 0">Four complementary domains, not sequential stages. A failure mode has one primary domain, the responsibility it violates; ' + cross + ' ' + (cross === 1 ? 'entry is' : 'entries are') + ' deliberately cross-domain and counted in each' + (uncl ? '; ' + uncl + ' ' + (uncl === 1 ? 'is' : 'are') + ' unclassified, domain not yet determined' : '') + '.</p>';
}
// Framework › System archetypes: the taxonomy's archetypes. Choosing one opens the Library with it as a filter.
async function asSystemArchetypes() {
  const box = document.getElementById('asSystemArchetypes'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  box.innerHTML = asSystemTypeCards(reg, {}, await asLibItems(reg));
  box.querySelectorAll('.asLibCtx').forEach(b => { b.onclick = () => asOpenLibrary({ ctx: b.getAttribute('data-c') }); });
}
// Framework › Capabilities: what a system can do that makes a class of failure possible, by domain.
// Applicability is decided from these, not from the archetype.
async function asCapabilities() {
  const box = document.getElementById('asCapabilities'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const caps = ((reg.taxonomy || {}).capabilities) || {}, items = await asLibItems(reg);
  const groups = Object.keys(AS_DIMS).map(k => [AS_DIMS[k].label, Object.entries(caps).filter(([, c]) => c.domain === k && c.family !== 'adaptive')])
    .concat([['Adaptive, across every domain', Object.entries(caps).filter(([, c]) => c.family === 'adaptive')], ['No domain stated', Object.entries(caps).filter(([, c]) => !AS_DIMS[c.domain] && c.family !== 'adaptive')]]);
  box.innerHTML = groups.filter(g => g[1].length).map(([label, cs]) => '<div class="card" data-testid="capability-group"><strong>' + escapeHtml(label) + '</strong>'
    + cs.map(([k, c]) => { const n = items.filter(i => (i.req || []).includes(k)).length;
      return '<div data-testid="capability-' + k + '" style="display:flex;gap:1rem;align-items:baseline;padding:.5rem 0;border-top:1px solid #f4f4f5;margin-top:.4rem"><div style="flex:1"><span style="font-weight:600;font-size:13px">' + escapeHtml(c.label || asHumanize(k)) + '</span>' + (c.status === 'proposed' ? ' ' + asChip('proposed', '#b45309', '#fffbeb') : '')
        + '<div style="font-size:13px;color:#3f3f46">' + escapeHtml(c.definition || '') + '</div>' + (c.risks ? '<div class="muted" style="font-size:12px">Makes possible: ' + escapeHtml(c.risks) + '</div>' : '') + '</div>'
        + (n ? '<a href="#/library" onclick="asOpenLibrary({cap:\'' + k + '\'});return false" style="font-size:12px;white-space:nowrap;color:#52525b">' + n + ' need it ›</a>' : '<span class="muted" style="font-size:12px;white-space:nowrap">none need it</span>') + '</div>'; }).join('') + '</div>').join('')
    + '<p class="muted" style="font-size:12px">Whether each applies to this project is under <a href="#/applicability" style="color:#52525b">System &amp; Baseline › Applicability</a>.</p>';
}
const AS_APPL_STATES = [
  ['applicable', 'Applicable', '#047857', '#ecfdf5', 'It needs no capability beyond an agentic system with a model in it, or every capability it needs is declared present.'],
  ['conditionally_applicable', 'Conditionally applicable', '#1d4ed8', '#eff6ff', 'Its required capabilities are present and it also needs an architectural condition that is not declared. Architectural conditions are not recorded on entries or profiles yet, so no entry can be in this state today.'],
  ['undetermined', 'Undetermined', '#b45309', '#fffbeb', 'A capability it needs is not declared, or it states no conditions at all. Missing context leaves the answer open: it is never read as not applicable.'],
  ['not_applicable', 'Not applicable', '#52525b', '#f4f4f5', 'A capability it needs is declared absent.'],
];
const asApplBasis = m => { const b = m.applicability_basis || {};
  if (b.declared_absent) return 'declared absent: ' + b.declared_absent.join(', ');
  if (b.undeclared) return 'not declared: ' + b.undeclared.join(', ');
  if (b.undeclared_any_of) return 'none declared of: ' + b.undeclared_any_of.join(', ');
  return (b.declared_present || []).length ? 'declared present: ' + b.declared_present.join(', ') : 'needs no particular capability'; };
// Entries of one applicability state, grouped by knowledge type in the order knowledge is read:
// what must hold before how it fails.
const AS_APPL_KIND_ORDER = ['Principle', 'Law', 'Invariant', 'Contextual constraint', 'Verification requirement', 'Control', 'Mitigation', 'Architectural pattern', 'Engineering practice', 'Anti-pattern', 'Threat', 'Hazard', 'Vulnerability', 'Exploit', 'Failure mode'];
// Where an entry is held: the foundation (every project holds it), a pack the project adopted (its
// definition is in Conjecture's library), or the project's own registry.
function asSourceLabel(prov) {
  if (prov === 'foundation') return 'Foundation · applies automatically';
  if (String(prov || '').startsWith('pack:')) return asHumanize(String(prov).slice(5)) + ' pack · adopted';
  return 'Your own registry';
}
// Applicability is Conjecture's reading of two statements: what an entry needs (written in the
// library, by whoever defined the entry) and what the system does (stated by the project file, or
// observed by discovery and accepted by a person). The page keeps the two apart.
function asApplStatement(cap, ctx) {
  const lab = ctx.label[cap] || asHumanize(cap), v = ctx.caps[cap];
  if (ctx.seen.has(cap)) return v === false ? lab + ': declared absent, but discovery observed it present (accepted)' : lab + ': observed by discovery, accepted by a person';
  if (v === true) return lab + ': declared present in conjecture.yaml';
  if (v === false) return lab + ': declared absent in conjecture.yaml';
  return lab + ': not declared';
}
function asApplCondition(m, ctx) {
  const all = (m.requires || []).map(c => ctx.label[c] || asHumanize(c)), any = (m.requires_any || []).map(c => ctx.label[c] || asHumanize(c));
  if (!all.length && !any.length) return '<span data-testid="appl-every-system">Any agentic system</span> <span class="muted">(Conjecture’s judgement: nothing your system states is involved)</span>';
  return [all.length ? 'Needs ' + all.map(escapeHtml).join(' and ') : '', any.length ? 'needs one of ' + any.map(escapeHtml).join(' or ') : ''].filter(Boolean).join('; ');
}
function asApplGroups(list, ctx) {
  const g = {}; list.forEach(m => { (g[m._kind] = g[m._kind] || []).push(m); });
  const rank = k => { const i = AS_APPL_KIND_ORDER.indexOf(k); return i < 0 ? 99 : i; };
  const th = 'style="text-align:left;font-weight:500;padding:.2rem .4rem .2rem 0"';
  return Object.keys(g).sort((a, b) => rank(a) - rank(b)).map(k => '<details data-testid="appl-kind-' + escapeHtml(k.toLowerCase().replace(/ /g, '-')) + '" style="margin:.3rem 0 0 .8rem"><summary style="font-size:12px;cursor:pointer">' + escapeHtml(k) + ' · ' + g[k].length + '</summary>'
    + '<table data-testid="appl-table" style="width:100%;font-size:12px;margin-top:.2rem;border-collapse:collapse"><tr class="muted"><th ' + th + '>Entry</th><th ' + th + '>Conjecture’s condition</th><th ' + th + '>Your system’s statement</th></tr>'
    + g[k].map(m => {
      const caps = [...(m.requires || []), ...(m.requires_any || [])];
      return '<tr data-testid="appl-row" style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="width:32%;padding:.25rem .4rem .25rem 0"><a href="#/mode/' + encodeURIComponent(m.key) + '" style="color:inherit;text-decoration:none">' + escapeHtml(m.name || m.key) + '</a>'
        + '<div class="muted" style="font-size:11px" data-testid="appl-source">' + escapeHtml(asSourceLabel(m.provenance)) + '</div></td>'
        + '<td style="padding:.25rem .4rem .25rem 0" data-testid="appl-condition">' + asApplCondition(m, ctx) + '</td>'
        + '<td class="muted" style="padding:.25rem 0" data-testid="appl-statement">' + (caps.length ? caps.map(c => escapeHtml(asApplStatement(c, ctx))).join('<br>') : '—') + '</td></tr>';
    }).join('') + '</table></details>').join('');
}
async function asApplicability() {
  const box = document.getElementById('asApplicability');
  const [reg, pk, bl] = await Promise.all([asRegistry(), fetch('/api/packs').then(r => r.json()).catch(() => ({})),
    fetch('/api/campaigns/baseline' + asCpQ()).then(r => r.json()).catch(() => ({}))]);
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const entries = [...(reg.failure_modes || []).map(m => Object.assign({ _kind: 'Failure mode' }, m)), ...(reg.knowledge || []).map(k => Object.assign({ _kind: AS_ENTRY_TYPE[k.type] || k.type || 'Entry' }, k))];
  const prof = reg.profile || {}, caps = prof.capabilities || {}, seen = new Set(prof.observed_present || []);
  const ctx = { caps, seen, label: Object.fromEntries(asCapList(reg).map(c => [c.key, c.label])) };
  const every = entries.filter(m => !(m.requires || []).length && !(m.requires_any || []).length).length;
  const prov = {}; entries.forEach(m => { prov[m.provenance] = (prov[m.provenance] || 0) + 1; });
  const acc = bl && bl.version ? 'Baseline v' + bl.version + ((bl.accepted || {}).by ? ', accepted by ' + bl.accepted.by : '') + ((bl.accepted || {}).at ? ' on ' + String(bl.accepted.at).slice(0, 10) : '') : 'no baseline accepted yet';
  let h = '<div class="card" data-testid="applicability-derived"><strong>How applicability is decided</strong><p style="font-size:13px;margin:.3rem 0">Each entry applies when what it <em>needs</em> matches what your system <em>does</em>. Two parties state those:</p>'
    + '<table style="width:100%;font-size:13px;border-collapse:collapse"><tr style="border-top:1px solid #f4f4f5"><td style="width:32%;padding:.3rem 0"><strong>Conjecture’s condition</strong></td><td class="muted">What the entry needs, written where it is defined: the foundation, a library shelf, or your own registry. An entry that needs nothing applies to every agentic system — ' + every + ' of ' + entries.length + ' here.</td></tr>'
    + '<tr style="border-top:1px solid #f4f4f5"><td style="padding:.3rem 0"><strong>Your system’s statement</strong></td><td class="muted" data-testid="appl-baseline">The capabilities in conjecture.yaml (' + escapeHtml(acc) + (bl && bl.pending ? '; the file has changed since' : '') + '), and any capability discovery observed and a person accepted.</td></tr></table>'
    + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">Nothing here is authored: change the profile under System &amp; Baseline, or the knowledge adopted, to change it.</p></div>';
  h += '<div class="card"><strong>Knowledge held</strong> <span class="muted" style="font-size:12px">held is not the same as applicable</span><table style="width:100%;font-size:13px;margin-top:.4rem;border-collapse:collapse">'
    + Object.entries(prov).map(([k, v]) => '<tr style="border-top:1px solid #f4f4f5"><td data-testid="appl-held-source">' + escapeHtml(asSourceLabel(k)) + '</td><td>' + v + ' entries</td></tr>').join('')
    + '</table><p class="muted" style="font-size:12px;margin:.4rem 0 0">Packs installed: ' + ((pk.installed || []).map(i => escapeHtml(i.title)).join(', ') || 'none') + '; adopted: ' + ((pk.adopted || []).map(escapeHtml).join(', ') || 'none') + '. A pack points at entries in Conjecture’s library; it defines none itself. <a href="#/packs">Packs</a></p></div>';
  const stateOf = m => AS_APPL_STATES.some(st => st[0] === m.applicability_state) ? m.applicability_state : 'undetermined';
  const by = {}; AS_APPL_STATES.forEach(st => { by[st[0]] = entries.filter(m => stateOf(m) === st[0]); });
  h += '<div class="card" data-testid="applicability-states"><strong>Applicability to this system</strong> <span class="muted" style="font-size:12px">' + entries.length + ' entries</span>'
    + AS_APPL_STATES.map(st => '<details data-testid="appl-' + st[0] + '" style="border-top:1px solid #f4f4f5;padding:.4rem 0"><summary style="font-size:13px">' + asChip(st[1], st[2], st[3]) + ' <strong>' + by[st[0]].length + '</strong> <span class="muted" style="font-size:12px">' + escapeHtml(st[4]) + '</span></summary>'
      + (by[st[0]].length ? asApplGroups(by[st[0]], ctx) : '<div class="muted" style="font-size:12px">None.</div>') + '</details>').join('')
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">Risks (safety and security) are on the <a href="#/risks">Risks</a> page: they come from a risk registry, not from these entries.</p></div>';
  const used = c => entries.filter(m => (m.requires || []).includes(c) || (m.requires_any || []).includes(c)).length;
  h += '<div class="card" data-testid="appl-capabilities"><strong>Your system’s statement, by capability</strong><p class="muted" style="font-size:12px;margin:.3rem 0">Applicability follows what the system does, not its vendor or category. An undeclared capability leaves every entry that needs it undetermined, never not applicable.</p><table style="width:100%;font-size:13px;border-collapse:collapse"><tr class="muted"><th style="text-align:left;font-weight:500">Capability</th><th style="text-align:left;font-weight:500">Stated</th><th style="text-align:left;font-weight:500">Stated by</th><th style="text-align:left;font-weight:500">Entries that need it</th></tr>'
    + asCapList(reg).map(cp => { const v = caps[cp.key], obs = seen.has(cp.key);
      const chip = obs ? asChip('observed present', '#047857', '#ecfdf5') : v === true ? asChip('declared present', '#047857', '#ecfdf5') : v === false ? asChip('declared absent', '#52525b', '#f4f4f5') : asChip('undeclared: undetermined', '#b45309', '#fffbeb');
      const who = obs ? 'discovery, accepted by a person' : v === undefined ? '—' : 'conjecture.yaml (profile.capabilities) · ' + acc;
      return '<tr data-testid="appl-cap" style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(cp.label) + '</td><td>' + chip + '</td><td class="muted" style="font-size:12px">' + escapeHtml(who) + '</td><td>' + used(cp.key) + '</td></tr>'; }).join('') + '</table></div>';
  box.innerHTML = h;
}
// One failure mode in place (C5): everything the registry and snapshot hold for it, a way back, and
// the Quality Console's law view one link away.
async function asMode(key, target) {
  // `target` embeds the page as the detail panel of a list (Failure modes); no Back link there.
  const box = target || document.getElementById('asMode');
  const [reg, snap] = await Promise.all([asRegistry().catch(() => ({})), asSnapshot().catch(() => null)]);
  const m = (reg.failure_modes || []).find(x => x.key === key) || (reg.knowledge || []).find(x => x.key === key);
  // The page heading names what the entry is: a principle never sits under a "Failure mode" heading.
  if (!target) {
    const view = document.getElementById('view-mode'), isFm = !(m && m.type && m.type !== 'failure_mode');
    const title = view && view.querySelector('.view-title'), lead = view && view.querySelector('.view-lead');
    if (title) title.textContent = isFm ? 'Failure mode' : (AS_ENTRY_TYPE[m.type] || asHumanize(m.type));
    if (lead) lead.style.display = isFm ? '' : 'none';
  }
  if (m && m.type && m.type !== 'failure_mode') return asEntryDetail(box, reg, m);
  await asOntologyData();
  const law = ((snap && snap.laws) || []).find(x => x.registry_id === key) || null;
  const back = target ? '<span></span>' : '<a href="#" data-testid="mode-back" onclick="history.back();return false" style="font-size:12px">← Back</a>';
  if (!m && !law) { box.innerHTML = '<div class="card">' + back + '<p class="muted" style="font-size:13px">No failure mode <span class="mono">' + escapeHtml(key || '') + '</span> in this project\'s registry.</p></div>'; return; }
  const row = (k, v) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="muted" style="width:11rem;padding:.3rem 0">' + k + '</td><td style="padding:.3rem 0">' + v + '</td></tr>';
  const st = (AS_APPL_STATES.find(x => x[0] === (m && m.applicability_state)) || AS_APPL_STATES[2]);
  const checks = ((law && law.related_checks) || []).filter(c => c.layer === 'ratchet');
  let h = '<div class="card" data-testid="mode-detail"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap">' + back
    + '<a href="#/laws/' + encodeURIComponent(key) + '" style="font-size:12px">Open in the Quality Console law view</a></div>'
    + '<div style="font-size:17px;font-weight:700;margin:.4rem 0 .2rem">' + escapeHtml((m && m.name) || (law && law.failure_mode) || key) + '</div><div class="muted mono" style="font-size:11px">' + escapeHtml(key) + '</div>'
    + ((m && m.definition) || (law && law.law) ? '<p style="font-size:13px;margin:.5rem 0">' + escapeHtml((m && m.definition) || law.law) + '</p>' : '')
    + '<table style="width:100%;font-size:12px;border-collapse:collapse">'
    + row('Primary domain', escapeHtml((m && m.domain) === AS_CROSS_DOMAIN ? 'Cross-domain' : ((AS_DIMS[(m && m.domain) || (law && law.dimension)] || {}).label) || 'Unclassified'))
    + row('Family', escapeHtml((m && m.family) || (law && law.failure_family) || 'none'))
    + row('Applicability', asChip(st[1], st[2], st[3]) + ' <span class="muted">' + escapeHtml(m ? asApplBasis(m) : 'not in the registry') + '</span>')
    // Where it applies: each declared product surface, by that surface's own capabilities.
    + (m && m.surface_applicability ? row('Where it applies', '<span data-testid="mode-surfaces">' + Object.entries(m.surface_applicability).map(([sf, s2]) => { const x = AS_APPL_STATES.find(y => y[0] === s2) || AS_APPL_STATES[2]; return escapeHtml(sf) + ' ' + asChip(x[1], x[2], x[3]); }).join(' · ') + '</span>') : '')
    + row('Lifecycle', escapeHtml((law && law.lifecycle) || 'not in the snapshot') + ' <span class="muted">' + ({ named: 'in the registry, with no seal yet', sealed: 'its law and a ratchet are registered' }[law && law.lifecycle] || '') + '</span>')
    + row('Proof in this system', law && law.surface_cells ? asPctOf((law.surface_sealed || 0) + (law.surface_partial || 0), law.surface_cells, 'surfaces it applies to') + ' with proof, full or partial' : 'applies to no declared surface')
    + row('Checks registered', checks.length ? checks.map(c => escapeHtml(c.title || c.check_id) + ' <span class="muted">(' + escapeHtml(c.status || 'unknown') + ')</span>').join('<br>') : '<span class="muted">none</span>')
    + ((law && (law.ratchets_missing || []).length) ? row('Checks missing', law.ratchets_missing.map(escapeHtml).join('<br>')) : '')
    + row('Incidents associated', String(((law && law.incidents) || []).length) + ' <span class="muted">as recorded, not confirmed by a trace</span>')
    + (m && ((m.relations || []).length || (m.related_from || []).length) ? row('Relations', '<div data-testid="entry-relations">' + asRelationBlock(_asOnto || {}, reg, m) + '</div>') : '')
    + '</table></div>';
  box.innerHTML = h;
}
// The eight coverage measures. Each states its question and denominator; one that cannot be computed
// says what it waits for. No figure here is folded into another, and none stands without its basis.
async function asCoverageMeasures() {
  const box = document.getElementById('asCoverageMeasures');
  const [reg, snap, vd] = await Promise.all([asRegistry().catch(() => ({})), asSnapshot().catch(() => null), fetch('/api/verdicts').then(r => r.json()).catch(() => null)]);
  const entries = [...(reg.failure_modes || []), ...(reg.knowledge || [])];
  const determined = entries.filter(m => ['applicable', 'not_applicable', 'conditionally_applicable'].includes(m.applicability_state)).length;
  const fcm = asFmCoverage(snap), app = fcm.cells, proven = fcm.any;
  const verdicts = (vd && vd.items) || [];
  const surfaces = ((reg.scope || {}).surfaces) || [];
  const risky = (reg.risk_registries || []).length;
  // Each measure names where it is read: a tab of its own, or, when nothing measures it yet, no link
  // at all and the reason (a link to a page that does not measure it read as if it did).
  const M = [
    ['applicability', 'Applicability coverage', 'Has the applicable knowledge been identified?', 'knowledge entries available to this system',
      entries.length ? asPctOf(determined, entries.length, 'entries') + ' determined; ' + (entries.length - determined) + ' undetermined' : null, 'No knowledge is available yet.', '#/applicability', 'Assurance Plan \u203a Applicability'],
    ['verification', 'Verification coverage', 'Have the obligations been subjected to verification?', 'places a failure mode applies (failure mode \u00d7 surface, over the derived surfaces) until obligations exist',
      app ? asPctOf(proven, app, 'applicable cells') + ' with sealed or partial proof' : null, 'No assurance snapshot yet.', '#/verification-coverage', 'Coverage \u203a Verification coverage'],
    ['evidence', 'Evidence sufficiency', 'Are the obligations supported by adequate evidence?', 'assurance obligations', null, 'Not measured: obligations and the rule that decides when evidence is adequate are not built.', '', ''],
    ['conformance', 'Conformance', 'Have the obligations been established as satisfied?', 'assurance obligations', null, 'Not measured: no obligation is recorded, and ' + verdicts.length + ' verdicts are recorded. Coverage is never shown as conformance.', '', ''],
    ['surface-coverage', 'Product surface coverage', 'Have the declared capabilities been subjected to assurance?', 'the declared product surface', null,
      surfaces.length ? 'Not measured as one figure: ' + surfaces.length + ' product surfaces are declared, each read for the failure modes that apply there. Proof is not yet recorded by declared surface.' : 'Not measured: no product surface is declared yet.', surfaces.length ? '#/surface-coverage' : '', surfaces.length ? 'Coverage \u203a Product surface coverage' : ''],
    ['surface-completeness', 'Product surface completeness', 'Has everything that needs assuring been declared?', 'the actual surface, established by independent discovery', null, 'Unknown: there is no discovery of the actual surface to reconcile the declaration against. Reported as unknown or estimated with its basis, never as a percentage.', '', ''],
    ['risk', 'Risk coverage', 'Are the identified risks treated?', 'identified risks', null,
      risky ? 'Not measured: the project adopts ' + risky + ' risk ' + (risky === 1 ? 'register' : 'registers') + ', but whether each risk is treated is not recorded yet.' : 'Not measured: the project adopts no risk register.', risky ? '#/risk-assessment' : '', risky ? 'Assurance Plan \u203a Risk-informed checks' : ''],
    ['scenario', 'Scenario coverage', 'Do the scenarios exercise what they must?', 'the scenarios required', null, 'Not measured: required scenarios are not declared, so there is no denominator.', '', ''],
  ];
  box.innerHTML = '<div class="card" data-testid="coverage-measures"><table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Measure</th><th align="left">Question</th><th align="left">Denominator</th><th align="left">Value</th><th align="left">Read in</th></tr>'
    + M.map(m => '<tr data-testid="measure-' + m[0] + '" style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="padding:.4rem .5rem .4rem 0;font-weight:600">' + escapeHtml(m[1]) + '</td><td class="muted">' + escapeHtml(m[2]) + '</td><td class="muted">' + escapeHtml(m[3]) + '</td><td>'
      + (m[4] ? escapeHtml(m[4]) : '<span class="muted">' + escapeHtml(m[5]) + '</span>') + '</td>'
      + '<td data-testid="measure-where-' + m[0] + '" style="white-space:nowrap">' + (m[6] ? '<a href="' + m[6] + '" style="color:#202124;text-decoration:none">' + escapeHtml(m[7]) + ' <span class="muted">\u203a</span></a>' : '<span class="muted">not measured yet</span>') + '</td></tr>').join('') + '</table>'
    + '<p class="muted" style="font-size:12px;margin:.45rem 0 0">Eight measures. Their definitions are provisional until they are reconciled; until then no figure here combines two of them.</p></div>';
}
/* ---- Findings: an investigation workspace over the canonical records. Overview (lifecycle and
   sources), Investigations (one record at a time: evidence, analysis, verdict, resolution),
   Assurance gaps (by failure mode) and Remediation (missing, unverified, corrected). The stores keep
   their own words: a run's result, a session agent's classification, a closed backlog item and a
   scan's triage are never read as a verdict; only a recorded verdict is one. ---- */
// A finding's lens follows the source that raised it, a typed field, never its wording: behavioural
// verification exercises functional behaviour, the security scan reports security candidates. A lens
// no source feeds says so rather than reading as zero findings.
const AS_FINDING_LENSES = [['functional', 'Functional'], ['architectural', 'Architectural'], ['security', 'Security'], ['safety', 'Safety'], ['reliability', 'Reliability'], ['performance_efficiency', 'Performance efficiency']];
const AS_SOURCE_LENS = { behavioural: 'functional', security: 'security' };
const asRecordLens = r => AS_SOURCE_LENS[r._src] || '';
const AS_BL_STATE = { needs_review: ['Needs review', '#b45309', '#fffbeb'], backlog_fix: ['Fix open', '#b91c1c', '#fef2f2'], closed: ['Closed', '#047857', '#ecfdf5'] };
const asBlState = s => { const c = AS_BL_STATE[s] || [asHumanize(s || 'unknown'), '#52525b', '#f4f4f5']; return asChip(c[0], c[1], c[2]); };
async function asFindingsData() {
  const [bl, scans, vd] = await Promise.all([fetch('/api/backlog?limit=500').then(r => r.json()).catch(() => null), fetch('/api/security-scans').then(r => r.json()).catch(() => null), fetch('/api/verdicts').then(r => r.json()).catch(() => null)]);
  const latest = ((scans && scans.scans) || [])[0] || null;
  let sc = null; if (latest) sc = await fetch('/api/security-scans/' + encodeURIComponent(latest.name)).then(r => r.json()).catch(() => null);
  const verdicts = (vd && vd.items) || [], latestVerdict = {};
  verdicts.forEach(v => { const k = v.subject_type + ':' + v.subject_key; if (!latestVerdict[k]) latestVerdict[k] = v; });
  return { items: (bl && bl.items) || [], blRead: !!bl, latest, scan: sc, ss: (sc && sc.summary) || {}, verdicts, latestVerdict, disp: (vd && vd.dispositions) || {} };
}
const asMetric = (label, value, sub, color, testid) => '<div' + (testid ? ' data-testid="' + testid + '"' : '') + ' style="padding:.45rem 0"><div class="muted" style="font-size:12px">' + label + '</div>'
  + '<div style="font-size:22px;font-weight:700;line-height:1.3;' + (color ? 'color:' + color : '') + '">' + value + '</div><div class="muted" style="font-size:12px">' + sub + '</div></div>';
const asSplitBar = parts => { const t = parts.reduce((a, p) => a + p[0], 0) || 1;
  return '<div style="display:flex;height:1.15rem;border-radius:.35rem;overflow:hidden;font-size:11px;line-height:1.15rem;color:#fff;margin:.35rem 0">'
    + parts.filter(p => p[0]).map(p => '<span style="width:' + (100 * p[0] / t) + '%;background:' + p[1] + ';text-align:center;white-space:nowrap;overflow:hidden">' + (100 * p[0] / t > 12 ? escapeHtml(p[2]) : '') + '</span>').join('') + '</div>'; };

// Overview: where findings stand, stage by stage and source by source.
async function asFindingsStages() {
  const box = document.getElementById('asFindingsStages');
  const D = await asFindingsData(), items = D.items, ss = D.ss, latest = D.latest;
  const cnt = f => items.filter(f).length;
  const review = cnt(i => i.status === 'needs_review'), fix = cnt(i => i.status === 'backlog_fix'), closed = cnt(i => i.status === 'closed'), patched = cnt(i => i.status === 'closed' && i.patch);
  const secOpen = latest ? (ss.open ?? 0) : null, secTotal = latest ? (ss.total ?? latest.total ?? 0) : null, high = latest ? ((ss.by_severity || {}).high || 0) : null;
  let h = '<div class="card" data-testid="findings-overview"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));gap:.2rem 1.2rem">'
    + asMetric('Behavioural records awaiting review', review, 'not yet investigated', '', 'metric-behavioural-review')
    + asMetric('Security candidates awaiting review', secOpen == null ? '—' : secOpen, latest ? 'not triaged by the scan rules' : 'no scan recorded', '', 'metric-security-review')
    + asMetric('Recorded verdicts', D.verdicts.length, 'formal adjudications', '', 'metric-verdicts')
    + asMetric('Open behavioural fixes', fix, patched + ' records closed with a documented patch', fix ? '#b45309' : '', 'metric-fixes')
    + '</div></div>';
  const secPending = latest ? (secOpen || 0) : 0;
  const byLens = { functional: [items.length, review, fix], security: latest ? [secTotal || 0, secPending, 0] : null };
  h += '<div class="card" data-testid="findings-by-lens"><strong style="font-size:14px">Findings by lens</strong>'
    + '<div class="muted" style="font-size:12px;margin:.15rem 0 .4rem">A finding takes the lens of the source that raised it. A lens no source feeds has no findings to show, which is not the same as having none.</div>'
    + '<table style="width:100%;border-collapse:collapse;font-size:12px"><tr class="muted"><th align="left" style="font-weight:500">Lens</th><th align="right" style="font-weight:500">Records</th><th align="right" style="font-weight:500">Awaiting review</th><th align="right" style="font-weight:500">Fix open</th><th align="left" style="font-weight:500;padding-left:1rem">Raised by</th></tr>'
    + AS_FINDING_LENSES.map(([k, label]) => { const v = byLens[k];
      return '<tr data-testid="findings-lens-' + k + '" style="border-top:1px solid #f4f4f5"><td style="padding:.35rem 0"><span style="display:inline-block;width:1.2rem;color:#52525b">' + (AS_LENS_ICON[k] || '·') + '</span>' + label + '</td>'
        + (v ? '<td align="right">' + v[0] + '</td><td align="right">' + v[1] + '</td><td align="right">' + v[2] + '</td><td style="padding-left:1rem">' + (k === 'functional' ? 'behavioural verification' : 'security scan') + ' <a href="#/investigations" onclick="window._asInv=Object.assign(window._asInv||{},{lens:\'' + k + '\'})" style="color:#a1a1aa;text-decoration:none">›</a></td>'
          : '<td colspan="3" align="right" class="muted">—</td><td class="muted" style="padding-left:1rem">no finding source yet' + (k === 'security' ? ' (no scan recorded)' : '') + '</td>') + '</tr>'; }).join('')
    + '</table></div>';
  // The lifecycle: four stages, each counted from its own store. Not a funnel: no record links all four.
  const stage = (id, n, name, value, sub, body) => '<div data-testid="stage-' + id + '" style="flex:1;min-width:12rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.6rem .7rem;background:#fafafa">'
    + '<div class="row" style="justify-content:space-between;align-items:baseline"><span class="muted" style="font-size:12px">' + n + ' · ' + name + '</span><span style="font-size:22px;font-weight:700">' + value + '</span></div>'
    + '<div class="muted" style="font-size:12px">' + sub + '</div>' + (body || '') + '</div>';
  const arrow = '<div class="muted" style="align-self:center;font-size:16px">→</div>';
  h += '<div class="card"><strong style="font-size:14px">Finding lifecycle</strong><div style="display:flex;gap:.5rem;flex-wrap:wrap;margin-top:.5rem">'
    + stage('generation', '01', 'Generation', items.length + (secTotal || 0), '<span data-testid="generator-run">' + items.length + ' behavioural records</span> · <span data-testid="generator-scan">' + (latest ? secTotal + ' security scan candidates' : 'no security scan recorded') + '</span> · no audit or manual records')
    + arrow + stage('adjudication', '02', 'Adjudication', review + (secOpen || 0), review + ' behavioural awaiting review · ' + (latest ? secOpen + ' security awaiting review; ' + (ss.triaged ?? 0) + ' sorted by the scan\'s triage rules (automated)' : 'no scan'))
    + arrow + stage('disposition', '03', 'Disposition', D.verdicts.length, D.verdicts.length ? 'formally recorded dispositions' : 'no disposition is formally recorded',
      '<div style="font-size:12px;margin-top:.3rem">' + Object.keys(D.disp).map(k => '<span data-tooltip="' + escapeHtml(D.disp[k]) + '" style="margin-right:.6rem">' + escapeHtml(asHumanize(k)) + ' <strong>' + D.verdicts.filter(v => v.disposition === k).length + '</strong></span>').join('') + '</div>')
    + arrow + stage('remediation', '04', 'Remediation', fix, 'open behavioural fix' + (fix === 1 ? '' : 'es') + ' · ' + patched + ' documented patches')
    + '</div><p class="muted" style="font-size:12px;margin:.5rem 0 0">Each stage is counted from its own store; they are not a reconciled funnel. A session agent\'s classification and the scan\'s triage are kept in their own words and are not dispositions until a verdict records one. A model never anchors an intent verdict.</p></div>';
  // Sources: each stream has its own volume, adjudication and evidence.
  h += '<div class="card" data-testid="finding-sources"><strong style="font-size:14px">Finding sources</strong>'
    + '<div data-testid="source-behavioural" style="padding:.6rem 0;border-top:1px solid #f4f4f5;margin-top:.4rem"><div class="row" style="justify-content:space-between"><strong style="font-size:13px">Behavioural verification</strong><strong>' + items.length + '</strong></div>'
    + (items.length ? asSplitBar([[review, '#d97706', review + ' awaiting review'], [fix, '#b91c1c', fix + ' fix open'], [closed, '#64748b', closed + ' closed']]) : '')
    + '<div class="muted" style="font-size:12px">' + review + ' need review · ' + fix + ' fix open · ' + closed + ' closed. Classified by session agents; a classification is not a verdict. <a href="#/investigations">Investigate</a></div></div>'
    + '<div data-testid="source-security" style="padding:.6rem 0;border-top:1px solid #f4f4f5"><div class="row" style="justify-content:space-between"><strong style="font-size:13px">Security analysis</strong><strong>' + (secTotal ?? '—') + '</strong></div>'
    + (latest ? asSplitBar([[ss.triaged || 0, '#64748b', (ss.triaged || 0) + ' triaged automatically'], [secOpen || 0, '#d97706', secOpen + ' pending']])
      + '<div class="muted" style="font-size:12px">' + (ss.triaged || 0) + ' triaged by the scan rules · ' + secOpen + ' pending · <span style="color:' + (high ? '#b91c1c' : 'inherit') + '">' + high + ' high severity</span> (scan ' + escapeHtml(String(latest.created_at || '').slice(0, 10)) + '). <a href="#/security">Security analysis</a></div>'
      : '<div class="muted" style="font-size:12px">No security scan is recorded.</div>') + '</div>'
    + '<div data-testid="source-manual" style="padding:.6rem 0;border-top:1px solid #f4f4f5"><div class="row" style="justify-content:space-between"><strong style="font-size:13px">Architecture audits and people</strong><span class="muted">—</span></div>'
    + '<div class="muted" style="font-size:12px">No records: an audit or a person does not yet raise a finding record. The architecture audit grades concepts on its own page.</div></div></div>';
  box.innerHTML = h;
}

// Investigations: a record navigator on the left, one record on the right.
window._asInv = window._asInv || { filter: 'all', q: '', sel: null, tab: 'evidence' };
async function asInvestigations() {
  const box = document.getElementById('asInvestigations');
  const D = await asFindingsData();
  const sec = ((D.scan && D.scan.findings) || []).filter(f => !f.triage).map((f, i) => ({ _src: 'security', _key: 'sec' + i, f }));
  const recs = D.items.map(it => ({ _src: 'behavioural', _key: it.id, it })).concat(sec);
  window._asInvData = { D, recs };
  const S = window._asInv;
  if (!S.sel || !recs.find(r => r._key === S.sel)) S.sel = (recs.find(r => r._src === 'behavioural' && r.it.status === 'needs_review') || recs[0] || {})._key || null;
  const n = f => recs.filter(f).length;
  const filters = [['all', 'All', recs.length], ['needs_review', 'Needs review', n(r => r.it && r.it.status === 'needs_review')], ['backlog_fix', 'Fix open', n(r => r.it && r.it.status === 'backlog_fix')],
    ['closed', 'Closed', n(r => r.it && r.it.status === 'closed')], ['security', 'Security pending', sec.length]];
  box.innerHTML = '<div data-testid="investigations" style="display:grid;grid-template-columns:minmax(16rem,22rem) 1fr;gap:.75rem;align-items:start">'
    + '<div class="card" style="margin:0;position:sticky;top:.5rem"><input class="as-field" type="search" id="asInvQ" data-testid="inv-search" placeholder="Search records" value="' + escapeHtml(S.q) + '" style="margin-bottom:.45rem">'
    + '<div style="display:flex;flex-wrap:wrap;gap:.25rem;margin-bottom:.45rem">' + filters.map(f => '<button type="button" data-testid="inv-filter-' + f[0] + '" data-inv-filter="' + f[0] + '" class="' + (S.filter === f[0] ? '' : 'secondary') + '" style="font-size:12px;padding:.15rem .5rem">' + f[1] + ' · ' + f[2] + '</button>').join('') + '</div>'
    + '<div style="display:flex;flex-wrap:wrap;gap:.25rem;margin-bottom:.45rem" data-testid="inv-lenses"><span class="muted" style="font-size:12px;align-self:center">Lens</span>' + [['', 'All', recs.length]].concat(AS_FINDING_LENSES.map(([k, l]) => [k, l, recs.filter(r => asRecordLens(r) === k).length]).filter(x => x[2])).map(f => '<button type="button" data-testid="inv-lens-' + (f[0] || 'all') + '" data-inv-lens="' + f[0] + '" class="' + ((S.lens || '') === f[0] ? '' : 'secondary') + '" style="font-size:12px;padding:.15rem .5rem">' + f[1] + ' · ' + f[2] + '</button>').join('') + '</div>'
    + '<div id="asInvList" data-testid="inv-list" style="max-height:70vh;overflow:auto"></div></div>'
    + '<div class="card" style="margin:0" id="asInvDetail" data-testid="inv-detail"></div></div>';
  const q = document.getElementById('asInvQ');
  q.oninput = () => { S.q = q.value; asInvList(); };
  box.querySelectorAll('[data-inv-filter]').forEach(b => b.onclick = () => { S.filter = b.dataset.invFilter; asInvestigations(); });
  box.querySelectorAll('[data-inv-lens]').forEach(b => b.onclick = () => { S.lens = b.dataset.invLens; asInvestigations(); });
  asInvList(); asInvDetail();
}
// Where a record came from, in the reader's terms: a behavioural run through the project's adapter,
// or a scanner's result read from a file the project filed.
function asInvSource(r) {
  if (r._src === 'security') return 'from a scan: ' + (r.f.tool || 'scanner') + ' results filed with the project';
  const a = r.it.adapter || '';
  return 'from a behavioural run' + (a ? ' through ' + a.replace(/Adapter$/, '') : '') + (r.it.created_at ? ' · ' + String(r.it.created_at).slice(0, 10) : '');
}
function asInvTitle(r) { return r._src === 'security' ? (r.f.rule || 'Scan candidate') : (r.it.scenario_purpose || asHumanize(r.it.scenario_id || r.it.id)); }
function asInvList() {
  const { recs } = window._asInvData, S = window._asInv, el = document.getElementById('asInvList');
  const q = S.q.trim().toLowerCase();
  const shown = recs.filter(r => (!S.lens || asRecordLens(r) === S.lens) && (S.filter === 'all' || (S.filter === 'security' ? r._src === 'security' : r.it && r.it.status === S.filter))
    && (!q || (asInvTitle(r) + ' ' + (r.it ? (r.it.scenario_id || '') + ' ' + (r.it.failure_mode || '') : (r.f.file || '') + ' ' + (r.f.message || ''))).toLowerCase().includes(q)));
  // A filter that hides the selected record selects the first record it shows.
  const moved = shown.length && !shown.some(r => r._key === S.sel);
  if (moved) S.sel = shown[0]._key;
  el.innerHTML = shown.length ? shown.map(r => { const on = r._key === S.sel;
    const sub = r._src === 'security' ? escapeHtml('Security · ' + (r.f.severity || '') + ' · ' + String(r.f.file || '').split('/').pop())
      : escapeHtml(r.it.scenario_id || '') + ' · ' + (AS_BL_STATE[r.it.status] || [r.it.status])[0];
    const dot = r._src === 'security' ? '#d97706' : ({ needs_review: '#d97706', backlog_fix: '#b91c1c', closed: '#047857' }[r.it.status] || '#a1a1aa');
    return '<button type="button" data-testid="inv-rec" data-inv-key="' + escapeHtml(r._key) + '" style="display:flex;gap:.5rem;width:100%;text-align:left;padding:.45rem .5rem;margin:0 0 2px;border-radius:.45rem;border:1px solid ' + (on ? '#2563eb' : 'transparent') + ';background:' + (on ? '#eff6ff' : 'transparent') + ';color:inherit;cursor:pointer">'
      + '<span style="color:' + dot + ';font-size:10px;margin-top:.2rem">●</span><span style="min-width:0"><span style="display:block;font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">' + escapeHtml(asInvTitle(r)) + '</span>'
      + '<span class="muted" style="font-size:12px">' + sub + '</span><span class="muted" data-testid="inv-rec-source" style="display:block;font-size:11px">' + escapeHtml(asInvSource(r)) + '</span></span></button>'; }).join('')
    : '<p class="muted" style="font-size:12px">No record matches.</p>';
  el.querySelectorAll('[data-inv-key]').forEach(b => b.onclick = () => { S.sel = b.dataset.invKey; asInvList(); asInvDetail(); });
  if (moved && document.getElementById('asInvDetail').innerHTML) asInvDetail();
}
function asInvDetail() {
  const { D, recs } = window._asInvData, S = window._asInv, el = document.getElementById('asInvDetail');
  const r = recs.find(x => x._key === S.sel);
  if (!r) { el.innerHTML = '<p class="muted">No finding records yet. A behavioural run or a security scan raises them.</p>'; return; }
  const block = (label, body) => '<div style="padding:.5rem 0;border-top:1px solid #f4f4f5"><div class="muted" style="font-size:12px;margin-bottom:.15rem">' + label + '</div>' + body + '</div>';
  const status = (label, value, color, note) => '<div style="flex:1;min-width:9rem"><div class="muted" style="font-size:12px">' + label + '</div><div style="font-size:15px;font-weight:600;color:' + color + '">' + value + '</div>' + (note ? '<div class="muted" style="font-size:12px">' + note + '</div>' : '') + '</div>';
  if (r._src === 'security') {
    const f = r.f;
    el.innerHTML = '<div class="muted" style="font-size:12px">Security analysis · scan candidate</div><div style="font-size:16px;font-weight:700;margin:.1rem 0 .5rem">' + escapeHtml(f.rule || '') + '</div>'
      + '<div class="row" style="gap:1rem;flex-wrap:wrap">' + status('Severity', escapeHtml(f.severity || '—'), f.severity === 'high' ? '#b91c1c' : '#202124') + status('Triage', 'Pending', '#b45309', 'the scan rules did not sort it') + status('Verdict', 'Not recordable yet', '#52525b', 'scan candidates carry no stable identity to record a verdict against') + '</div>'
      + block('Observed', '<div style="font-size:13px">' + escapeHtml(f.message || '') + '</div><div class="mono muted" style="font-size:12px;margin-top:.2rem">' + escapeHtml((f.file || '') + (f.line ? ':' + f.line : '')) + '</div>')
      + block('Generated by', escapeHtml((f.tool || '') + ' · ' + (f.category || '')) + ' · <a href="#/security">Security analysis</a>')
      + '<details style="border-top:1px solid #f4f4f5;padding-top:.4rem"><summary class="muted" style="cursor:pointer;font-size:12px">Technical details</summary><pre style="font-size:11px;white-space:pre-wrap">' + escapeHtml(JSON.stringify(f, null, 2)) + '</pre></details>';
    return;
  }
  const it = r.it, v = D.latestVerdict['finding:' + it.id];
  const exec = it.run_ok === false ? ['Did not complete', '#b91c1c', escapeHtml(it.run_error || '')] : it.run_passed === true ? ['Passed', '#047857', 'its invariants held'] : it.run_passed === false ? ['Failed', '#b91c1c', (it.run_failures || []).length + ' invariant failures'] : ['Not run', '#52525b', ''];
  const tabs = [['evidence', 'Evidence'], ['analysis', 'Analysis'], ['verdict', 'Verdict'], ['resolution', 'Resolution']];
  let h = '<div class="muted" style="font-size:12px">Behavioural verification · ' + escapeHtml(it.scenario_id || '') + '</div><div style="font-size:16px;font-weight:700;margin:.1rem 0 .5rem">' + escapeHtml(asInvTitle(r)) + '</div>'
    + '<div class="row" data-testid="inv-status" style="gap:1rem;flex-wrap:wrap">'
    + status('Execution result', exec[0], exec[1], exec[2])
    + status('Adjudication', v ? escapeHtml(asHumanize(v.disposition)) : 'No verdict recorded', v ? '#202124' : '#b45309', v ? 'by ' + escapeHtml(v.decided_by || '') + ', ' + escapeHtml(String(v.at || '').slice(0, 10)) : 'a passing run is not a verdict')
    + status('Review', (AS_BL_STATE[it.status] || [asHumanize(it.status || '')])[0], (AS_BL_STATE[it.status] || ['', '#202124'])[1], it.classification && it.classification !== it.status ? 'session classification: ' + escapeHtml(asHumanize(it.classification)) : '')
    + '</div><div style="display:flex;gap:.3rem;margin:.7rem 0 .2rem">' + tabs.map(t => '<button type="button" data-testid="inv-tab-' + t[0] + '" data-inv-tab="' + t[0] + '" class="' + (S.tab === t[0] ? '' : 'secondary') + '" style="font-size:12px;padding:.2rem .65rem">' + t[1] + '</button>').join('') + '</div>'
    + '<div data-testid="inv-pane">';
  if (S.tab === 'evidence') {
    const turns = it.run_turns || [];
    h += block('Expected behaviour', '<div style="font-size:13px">' + escapeHtml(it.scenario_purpose || 'Not stated by the scenario.') + '</div>' + (it.user_trajectory ? '<div class="muted" style="font-size:12px;margin-top:.2rem">' + escapeHtml(it.user_trajectory) + '</div>' : ''))
      + block('Observed trajectory', turns.length ? turns.map((t, i) => '<div style="display:flex;gap:.6rem;padding:.25rem 0"><div style="flex:none;width:1.4rem;height:1.4rem;border-radius:999px;background:#f4f4f5;font-size:12px;text-align:center;line-height:1.4rem">' + (i + 1) + '</div>'
          + '<div style="font-size:13px"><div>' + escapeHtml(t.user_text || '') + '</div><div class="muted" style="font-size:12px">answered by ' + escapeHtml(t.owner || t.agent_type || '—') + (t.outcome ? ' · ' + escapeHtml(t.outcome) : '')
          + ((t.failures || []).length ? ' · <span style="color:#b91c1c">' + t.failures.map(escapeHtml).join('; ') + '</span>' : '') + '</div></div></div>').join('')
          + '<div class="muted" style="font-size:12px;margin-top:.2rem">The adapter\'s observations of each turn. The full transcript and control events are read from the system under test' + (it.conversation_id ? ' (conversation ' + escapeHtml(it.conversation_id) + ')' : '') + '.</div>'
        : '<div class="muted" style="font-size:12px">No turn was observed.</div>')
      + ((it.run_failures || []).length ? block('Invariant failures', '<ul style="margin:0;padding-left:1.1rem;font-size:12px">' + it.run_failures.map(f => '<li class="mono">' + escapeHtml(String(f)) + '</li>').join('') + '</ul>') : '');
  } else if (S.tab === 'analysis') {
    const fx = it.suggested_fixes || [];
    h += block('Session analysis', it.analysis ? (typeof renderAnalysisDetail === 'function' ? renderAnalysisDetail(it.analysis) : '<pre>' + escapeHtml(JSON.stringify(it.analysis, null, 2)) + '</pre>') : '<div class="muted" style="font-size:12px">Not analysed yet.</div>')
      + block('Failure mode', it.failure_mode ? '<a href="#/mode/' + encodeURIComponent(it.failure_mode) + '">' + escapeHtml(it.failure_mode) + '</a>' : '<span class="muted" style="font-size:12px">Not mapped to a failure mode.</span>')
      + (fx.length ? block('Suggested fixes', '<ul style="margin:0;padding-left:1.1rem;font-size:12px">' + fx.map(f => '<li>' + escapeHtml(typeof f === 'string' ? f : (f.summary || f.title || JSON.stringify(f))) + '</li>').join('') + '</ul>') : '');
  } else if (S.tab === 'verdict') {
    const hist = D.verdicts.filter(x => x.subject_type === 'finding' && x.subject_key === it.id);
    h += block('Recorded verdicts', hist.length ? hist.map(x => '<div style="font-size:13px">' + escapeHtml(asHumanize(x.disposition)) + ' <span class="muted" style="font-size:12px">' + escapeHtml(x.decided_by || '') + ' · ' + escapeHtml(String(x.at || '').slice(0, 16).replace('T', ' ')) + (x.note ? ' · ' + escapeHtml(x.note) : '') + '</span></div>').join('') : '<div class="muted" style="font-size:12px">None. The execution result and the session classification above are not verdicts.</div>')
      + block('Record a verdict', '<div class="row" style="gap:.4rem;flex-wrap:wrap"><select id="asInvDisp" data-testid="inv-disposition">' + Object.keys(D.disp).map(k => '<option value="' + k + '">' + escapeHtml(asHumanize(k)) + '</option>').join('') + '</select>'
        + '<input id="asInvNote" placeholder="Why (the evidence it rests on)" style="flex:1;min-width:12rem"><button type="button" id="asInvRecord" data-testid="inv-record">Record verdict</button></div><div id="asInvRecordOut" class="muted" style="font-size:12px;margin-top:.3rem"></div>');
  } else {
    h += block('Resolution', (AS_BL_STATE[it.status] || [asHumanize(it.status || '')])[0] + (it.closed_at ? ' · closed ' + escapeHtml(String(it.closed_at).slice(0, 10)) : ''))
      + (it.fix_notes ? block('Fix notes', '<div style="font-size:13px">' + escapeHtml(it.fix_notes) + '</div>') : '')
      + block('Documented patch', it.patch ? (typeof renderPatchDetail === 'function' ? renderPatchDetail(it.patch, it) : '<pre>' + escapeHtml(JSON.stringify(it.patch, null, 2)) + '</pre>') + '<div class="muted" style="font-size:12px;margin-top:.2rem">A documented patch is not a verified mitigation until a verdict records one.</div>' : '<div class="muted" style="font-size:12px">No patch is documented.</div>');
  }
  h += '</div><details data-testid="inv-technical" style="border-top:1px solid #f4f4f5;padding-top:.4rem;margin-top:.4rem"><summary class="muted" style="cursor:pointer;font-size:12px">Technical details</summary>'
    + '<pre style="font-size:11px;white-space:pre-wrap;max-height:24rem;overflow:auto">' + escapeHtml(JSON.stringify(it, null, 2)) + '</pre></details>';
  el.innerHTML = h;
  el.querySelectorAll('[data-inv-tab]').forEach(b => b.onclick = () => { S.tab = b.dataset.invTab; asInvDetail(); });
  const rec = document.getElementById('asInvRecord');
  if (rec) rec.onclick = async () => {
    rec.disabled = true;
    const out = await fetch('/api/verdicts', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ subject_type: 'finding', subject_key: it.id, disposition: document.getElementById('asInvDisp').value, note: document.getElementById('asInvNote').value }) }).then(x => x.json()).catch(e => ({ ok: false, error: String(e) }));
    if (out && out.ok) return asInvestigations();
    rec.disabled = false; document.getElementById('asInvRecordOut').textContent = 'Not recorded: ' + ((out && out.error) || 'no response');
  };
}

// Remediation: missing mitigation, unverified mitigation and structural corrections, kept apart.
async function asRemediation() {
  const box = document.getElementById('asRemediation');
  const [snap, reg, D] = await Promise.all([asSnapshot().catch(() => null), asRegistry(), asFindingsData()]);
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const laws = snap.laws || [];
  const missing = laws.filter(m => (m.ratchets_missing || []).length);
  const unverified = laws.filter(m => { const c = asCover([m]); return c.cells && !c.any; });
  const corrected = D.items.filter(i => i.status === 'closed' && i.patch);
  const rules = (reg.constitution || []).filter(r => r.section === 'remediation' || r.section === 'verification');
  const modeRow = (m, right, pct) => '<a href="#/mode/' + encodeURIComponent(m.registry_id) + '" style="display:block;text-decoration:none;color:inherit;padding:.4rem 0;border-top:1px solid #fafafa">'
    + '<div class="row" style="justify-content:space-between;gap:.5rem"><span style="font-size:13px;font-weight:600">' + asModeName(m) + '</span><span style="font-size:12px;color:#b91c1c">' + right + '</span></div>'
    + '<div class="muted" style="font-size:12px">' + escapeHtml((AS_DIMS[m.dimension] || {}).label || 'No domain') + '</div>' + (pct != null ? asHBar(pct, 100, '#ef4444') : '') + '</a>';
  let h = '<div class="card"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));gap:.2rem 1.2rem">'
    + asMetric('Mitigation missing', missing.length, 'failure modes naming a contract or test that does not exist', missing.length ? '#b91c1c' : '', 'metric-missing')
    + asMetric('Mitigation unverified', unverified.length, 'failure modes with applicable surfaces and no verification evidence', unverified.length ? '#b45309' : '', 'metric-unverified')
    + asMetric('Structural corrections', corrected.length, 'behavioural records closed with a documented patch', '', 'metric-corrected') + '</div></div>';
  h += '<div class="card" data-testid="remediation-missing"><strong style="font-size:14px">Mitigation missing</strong> <span class="muted" style="font-size:12px">the failure mode names a contract or test that does not exist</span>'
    + (missing.length ? missing.map(m => modeRow(m, m.ratchets_missing.length + ' missing', null)).join('') : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None: every referenced contract and test exists.</p>') + '</div>';
  h += '<div class="card" data-testid="remediation-unverified"><strong style="font-size:14px">Mitigation unverified</strong> <span class="muted" style="font-size:12px">a mitigation may exist; no applicable surface carries verification evidence</span>'
    + (unverified.length ? unverified.map(m => modeRow(m, '0 of ' + asCover([m]).cells + ' surfaces verified', 0)).join('') : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None.</p>') + '</div>';
  h += '<div class="card" data-testid="remediation-corrected"><strong style="font-size:14px">Structural corrections</strong> <span class="muted" style="font-size:12px">documented patches; not verified mitigations until a verdict records one</span>'
    + (corrected.length ? corrected.map(i => '<div style="padding:.35rem 0;border-top:1px solid #fafafa;font-size:13px"><a href="#/investigations" onclick="window._asInv.sel=\'' + escapeHtml(i.id) + '\';window._asInv.tab=\'resolution\'" style="color:inherit;font-weight:600;text-decoration:none">' + escapeHtml(i.scenario_purpose || i.scenario_id || i.id) + '</a>'
        + ' <span class="muted" style="font-size:12px">closed ' + escapeHtml(String(i.closed_at || '').slice(0, 10)) + (D.latestVerdict['finding:' + i.id] ? ' · verdict: ' + escapeHtml(asHumanize(D.latestVerdict['finding:' + i.id].disposition)) : ' · no verdict') + '</span></div>').join('')
      : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None documented.</p>') + '</div>';
  // The protocol, as a sequence, from this project's constitution.
  h += '<div class="card" data-testid="remediation-protocol"><strong style="font-size:14px">Remediation protocol</strong> <span class="muted" style="font-size:12px">from this project\'s constitution</span>'
    + (rules.length ? '<ol style="list-style:none;padding:0;margin:.5rem 0 0">' + rules.map((r, i) => '<li style="display:flex;gap:.7rem;position:relative;padding-bottom:.7rem">'
        + '<div style="flex:none;display:flex;flex-direction:column;align-items:center"><span style="width:1.6rem;height:1.6rem;border-radius:999px;background:#202124;color:#fff;font-size:12px;display:flex;align-items:center;justify-content:center">' + (i + 1) + '</span>'
        + (i < rules.length - 1 ? '<span style="flex:1;width:2px;background:#e4e4e7;margin-top:.2rem;min-height:1rem"></span>' : '') + '</div>'
        + '<div><div style="font-size:13px;font-weight:600">' + escapeHtml(asHumanize(r.key)) + ' <span class="muted" style="font-weight:400;font-size:12px">' + escapeHtml(r.section) + '</span></div><div class="muted" style="font-size:12px">' + escapeHtml(r.principle) + '</div></div></li>').join('') + '</ol>'
      : '<p class="muted" style="font-size:12px">No remediation rules are declared in the constitution.</p>') + '</div>';
  box.innerHTML = h;
}

// Assurance gaps: grouped by failure mode, the affected surfaces nested under each.
async function asAssuranceGaps() {
  const box = document.getElementById('asAssuranceGaps');
  const snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  // No observation is an unknown, not an empty list of gaps.
  if (!snap.seek) return asNoData(box, 'No observation has been recorded yet, so open assurance work is unknown.');
  if (snap.seek.cancelled) return asNoData(box, 'The last observation was cancelled before it finished, so open assurance work is unknown.');
  const work = snap.seek.open_work || [];
  if (!work.length) return asNoData(box, 'The last observation left no open assurance work.');
  const lawOf = asLawLookup(snap.laws || []);
  const groups = {}, order = [];
  work.forEach(w => { const m = lawOf(w);
    // Rows other than matrix cells (a failed check, a missing ratchet path) carry their own identity.
    const key = m ? m.registry_id : (w.check_id || w.slug || w.title || w.kind || '—');
    if (!groups[key]) { groups[key] = { m, label: w.failure_mode || (m && m.failure_mode) || w.title || w.registry_id || w.check_id || w.slug || (w.kind ? asHumanizeKey(w.kind) : '—'), rows: [] }; order.push(key); }
    groups[key].rows.push(w); });
  const byStatus = {}; work.forEach(w => { byStatus[w.status || 'unknown'] = (byStatus[w.status || 'unknown'] || 0) + 1; });
  const bySurface = {}; work.forEach(w => { if (w.kind) bySurface[w.kind] = (bySurface[w.kind] || 0) + 1; });
  const stColor = s => s === 'gap' ? '#b91c1c' : s === 'seed_pending' ? '#b45309' : '#52525b';
  const max = Math.max(...Object.values(bySurface), 1);
  let h = '<div class="card" data-testid="assurance-gaps-summary"><div class="row" style="justify-content:space-between;align-items:baseline"><strong style="font-size:14px">Open assurance work</strong><span class="muted" style="font-size:12px">from the last observation</span></div>'
    + '<div style="display:flex;gap:1.5rem;flex-wrap:wrap;margin:.4rem 0">' + '<div><div style="font-size:22px;font-weight:700">' + work.length + '</div><div class="muted" style="font-size:12px">open places</div></div>'
    + Object.entries(byStatus).map(([s, n]) => '<div><div style="font-size:22px;font-weight:700;color:' + stColor(s) + '">' + n + '</div><div class="muted" style="font-size:12px">' + escapeHtml(asHumanizeKey(s)) + '</div></div>').join('') + '</div>'
    + (Object.keys(bySurface).length ? '<div style="border-top:1px solid #f4f4f5;padding-top:.4rem"><div class="muted" style="font-size:12px">By affected system surface</div>'
      + Object.entries(bySurface).sort((a, b) => b[1] - a[1]).map(([k, n]) => '<div style="padding:.2rem 0"><div class="row" style="justify-content:space-between;font-size:13px"><span>' + escapeHtml(asHumanizeKey(k)) + '</span><strong>' + n + '</strong></div>' + asHBar(n, max, '#64748b') + '</div>').join('') + '</div>' : '')
    + '</div>';
  h += '<div class="card" data-testid="assurance-gaps"><strong style="font-size:14px">By failure mode</strong>'
    + order.map((k, i) => { const g = groups[k], m = g.m, sts = [...new Set(g.rows.map(w => w.status || ''))];
      return '<details data-testid="gap-mode" style="border:1px solid #e4e4e7;border-radius:.55rem;padding:.45rem .6rem;margin-top:.45rem"' + (i === 0 ? ' open' : '') + '><summary style="cursor:pointer;list-style:none">'
        + '<div class="row" style="justify-content:space-between;gap:.5rem"><span style="font-size:13px;font-weight:600">' + escapeHtml(g.label) + '</span><span>' + sts.map(s => '<span style="font-size:12px;color:' + stColor(s) + ';margin-left:.4rem">' + escapeHtml(asHumanizeKey(s)) + '</span>').join('') + '</span></div>'
        + '<div class="muted" style="font-size:12px">' + (m && AS_DIMS[m.dimension] ? AS_DIMS[m.dimension].label + ' · ' : '') + g.rows.length + ' affected surface' + (g.rows.length === 1 ? '' : 's') + '</div></summary>'
        + g.rows.map(w => { const note = w.note || w.detail || (Array.isArray(w.paths) ? w.paths.join(', ') : '');
          return '<div style="padding:.35rem 0 .2rem .9rem;border-top:1px solid #fafafa;margin-top:.3rem"><div style="font-size:12px">↳ ' + escapeHtml([w.kind, w.phase, w.move].filter(Boolean).map(asHumanizeKey).join(' · ') || (w.check_id || '—')) + '</div>'
            + (note ? '<div class="muted" style="font-size:12px;margin-top:.15rem">' + escapeHtml(note) + '</div>' : '') + '</div>'; }).join('')
        + (m ? '<div style="font-size:12px;margin-top:.3rem"><a href="#/mode/' + encodeURIComponent(m.registry_id) + '">Open the failure mode</a></div>' : '') + '</details>'; }).join('')
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">The larger debt, every place a failure mode applies with no evidence, is on <a href="#/verification-coverage" style="color:#202124;text-decoration:none">Verification coverage <span class="muted">\u203a</span></a>.</p></div>';
  box.innerHTML = h;
}

// The four knowledge layers, each with the source it is read from. Nothing here is a copy: every
// count is read from that source when the page opens.
async function asKnowledgeLayers() {
  const box = document.getElementById('asKnowledgeLayers');
  const [o, reg, pk] = await Promise.all([fetch('/api/ontology').then(x => x.json()).catch(() => null), asRegistry().catch(() => ({})), fetch('/api/packs').then(r => r.json()).catch(() => ({ installed: [], adopted: [] }))]);
  const srcs = (reg.sources || []).filter(x => x.kind === 'registry');
  const fm = reg.failure_modes || [], kn = reg.knowledge || [], adopted = pk.adopted || [];
  const types = {}; kn.forEach(k => { const t = AS_ENTRY_TYPE[k.type] || k.type; types[t] = (types[t] || 0) + 1; });
  const spec = [...fm, ...kn].filter(m => m.specialises).length, over = fm.filter(m => m.overrides).length, excl = (reg.exclusions || []).length;
  const layer = (id, n, name, what, count, source, href, linkLabel) => '<div class="card" data-testid="layer-' + id + '"><div class="row" style="justify-content:space-between;align-items:baseline;gap:.5rem;flex-wrap:wrap">'
    + '<div><span class="muted" style="font-size:12px">Layer ' + n + '</span> <strong style="font-size:15px">' + escapeHtml(name) + '</strong></div><a href="' + href + '" style="font-size:12px">' + escapeHtml(linkLabel) + '</a></div>'
    + '<p class="muted" style="font-size:12px;margin:.25rem 0 .4rem">' + escapeHtml(what) + '</p><div style="font-size:13px">' + count + '</div>'
    + '<div data-testid="layer-source-' + id + '" style="font-size:12px;margin-top:.35rem"><span class="muted">Source:</span> ' + source + '</div></div>';
  let h = layer('ontology', 1, 'Ontology', 'The formal semantic model: concepts, relations and rules.',
      o && o.concepts ? '<strong>' + o.concepts.length + '</strong> concepts, <strong>' + Object.keys(o.relation_types || {}).length + '</strong> relation types' : '<span class="muted">could not be read</span>',
      'Conjecture\'s own vocabulary, <span class="mono">knowledge/ontology.yaml</span> in the package. No other ontology is loaded; a pack expressed in another one is mapped into this one, never merged.', '#/vocabulary', 'Vocabulary');
  h += layer('packs', 2, 'Knowledge packs', 'Distributable collections expressed in the ontology.',
      (pk.installed || []).length ? (pk.installed || []).map(i => escapeHtml(i.title) + ' <span class="muted mono" style="font-size:11px">v' + escapeHtml(String(i.version || '—')) + ' · ' + escapeHtml(String(i.digest || '')) + '</span> · ' + i.failure_modes + ' failure modes · ' + (adopted.includes(i.name) ? 'adopted' : 'not adopted')).join('<br>') : '<span class="muted">No pack is installed.</span>',
      (pk.installed || []).length ? 'installed with ' + [...new Set((pk.installed || []).map(i => escapeHtml(i.installed_with || '—')))].join(', ') : 'none', '#/packs', 'Packs');
  h += layer('entries', 3, 'Knowledge entries', 'Laws, invariants, constraints, failure modes, controls and verification requirements.',
      'Failure mode <strong>' + fm.length + '</strong>' + Object.entries(types).map(([t, n]) => ' · ' + escapeHtml(t) + ' <strong>' + n + '</strong>').join(''),
      srcs.length ? srcs.map(x => '<span class="mono">' + escapeHtml(x.ref) + '</span> (' + x.entries + ')').join(', ') + (adopted.length ? ', and the adopted packs' : '') : 'no registry file is declared', '#/library', 'Search');
  h += layer('adoption', 4, 'Adoption and specialisation', 'How this system takes knowledge in and extends it. Adoption makes knowledge available; applicability decides its relevance.',
      (adopted.length ? adopted.length + ' packs adopted' : 'No pack adopted') + ' · ' + spec + ' specialisations · ' + over + ' overrides · ' + excl + ' exclusions',
      '<span class="mono">conjecture.yaml</span> (<span class="mono">packs</span>, <span class="mono">exclusions</span>) and the relations declared in the registry files', '#/adopted-knowledge', 'Adopted knowledge');
  box.innerHTML = h;
}
// Adoption and specialisation, one of the knowledge layers: what the project takes in and how it
// extends it. Every row is declared in conjecture.yaml.
async function asAdoptedKnowledge() {
  const box = document.getElementById('asAdoptedKnowledge');
  const [reg, pk] = await Promise.all([asRegistry(), fetch('/api/packs').then(r => r.json()).catch(() => ({ installed: [], adopted: [] }))]);
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const adopted = pk.adopted || [], inst = pk.installed || [];
  const fm = reg.failure_modes || [], kn = reg.knowledge || [];
  const own = a => a.filter(m => m.provenance === 'local').length;
  let h = '<div class="card" data-testid="adopted-packs"><strong>Adopted packs</strong><table style="width:100%;font-size:13px;margin-top:.4rem;border-collapse:collapse">'
    + (inst.length ? inst.map(i => { const on = adopted.includes(i.name), n = fm.filter(m => m.provenance === 'pack:' + i.name).length;
      return '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(i.title) + ' <span class="muted mono" style="font-size:11px">' + escapeHtml(i.name) + ' · v' + escapeHtml(String(i.version || '—')) + '</span></td><td>'
        + (on ? asChip('adopted', '#1d4ed8', '#eff6ff') : asChip('installed, not adopted', '#52525b', '#f4f4f5')) + '</td><td class="muted">' + (on ? n + ' of ' + i.failure_modes + ' failure modes available' : i.failure_modes + ' failure modes, none available') + '</td></tr>'; }).join('')
      : '<tr><td class="muted">No pack is installed.</td></tr>')
    + '</table><p class="muted" style="font-size:12px;margin:.4rem 0 0">' + (adopted.length ? 'Adopted in conjecture.yaml (<span class="mono">packs</span>).' : 'This project adopts no pack: all its knowledge is its own. Adopt one with <span class="mono">packs: [name]</span> in conjecture.yaml.') + '</p></div>';
  h += asWholeKnowledge(reg, pk);
  h += asFoundationSelection(reg);
  h += '<div class="card" data-testid="own-knowledge"><strong>The project\'s own knowledge</strong><p style="font-size:13px;margin:.3rem 0 0"><strong>' + own(fm) + '</strong> failure modes and <strong>' + own(kn) + '</strong> other knowledge entries in its own registry. <a href="#/library">Search them</a></p></div>';
  // Adoption makes knowledge available; applicability decides which of it is relevant here.
  const all = [...fm, ...kn], cnt = st => all.filter(m => m.applicability_state === st).length;
  h += '<div class="card" data-testid="adoption-not-applicability"><strong>Adopted is not applicable</strong><p style="font-size:13px;margin:.3rem 0 0">Adoption establishes the knowledge available to this system: <strong>' + all.length + '</strong> entries. '
    + 'Applicability determines which of it is relevant, from the declared capabilities: ' + cnt('applicable') + ' applicable, ' + cnt('conditionally_applicable') + ' conditionally applicable, '
    + (all.length - cnt('applicable') - cnt('conditionally_applicable') - cnt('not_applicable')) + ' undetermined, ' + cnt('not_applicable') + ' not applicable. <a href="#/applicability">Applicability</a></p></div>';
  h += asDeclaredRelations(reg);
  // Failure-mode specialisations are in the relations card above; this one covers the other entry types.
  const spec = kn.filter(m => m.specialises);
  h += '<div class="card" data-testid="own-specialisations"><strong>Knowledge entries that specialise another</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + (spec.length ? spec.map(m => '<tr style="border-top:1px solid #f4f4f5"><td><span class="mono">' + escapeHtml(m.key) + '</span> specialises <span class="mono">' + escapeHtml(m.specialises) + '</span></td></tr>').join('')
      : '<tr><td class="muted">none declared</td></tr>') + '</table></div>';
  box.innerHTML = h;
  asWholeKnowledgeWire();
}
/* ---- Which of the foundation this project assesses. Every foundation entry is in unless the
   project leaves it out, with its reason, in conjecture.yaml (foundation.exclude). Leaving one out is
   an edit to the project file, checked before it is saved; where the console cannot write the file,
   the edited file comes back to copy. An entry left out is listed, never hidden. ---- */
const AS_FOUNDATION_ORDER = [['principle', 'Principles'], ['law', 'Laws'], ['invariant', 'Invariants'], ['anti_pattern', 'Anti-patterns'], ['mitigation', 'Mitigations'], ['control', 'Controls'], ['verification_requirement', 'Verification requirements']];
function asFoundationSelection(reg) {
  const all = [...(reg.knowledge || []), ...(reg.failure_modes || [])].filter(m => m.provenance === 'foundation');
  const out = (reg.exclusions || []).filter(x => x.pack === 'foundation');
  const row = (key, name, type, reason) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top" data-foundation-entry="' + escapeHtml(key) + '"><td>'
    + (reason == null ? asEntryLink(reg, key) : '<span class="muted">' + escapeHtml(name) + '</span>') + '</td><td>'
    + (reason == null ? asChip('assessed', '#047857', '#ecfdf5') : asChip('left out', '#92400e', '#fffbeb') + ' <span class="muted">' + escapeHtml(reason) + '</span>') + '</td><td style="text-align:right">'
    + '<button type="button" class="secondary" data-foundation-toggle="' + escapeHtml(key) + '" data-foundation-out="' + (reason == null ? '1' : '') + '">' + (reason == null ? 'Leave out' : 'Assess again') + '</button>'
    + '<div data-foundation-reason="' + escapeHtml(key) + '" style="display:none;margin-top:.3rem"><input type="text" placeholder="Why this project leaves it out" style="width:18rem;font-size:12px"> <button type="button" data-foundation-confirm="' + escapeHtml(key) + '">Record</button></div></td></tr>';
  let body = '';
  AS_FOUNDATION_ORDER.forEach(([t, label]) => {
    const rows = all.filter(m => m.type === t);
    if (!rows.length) return;
    body += '<tr><td colspan="3" style="padding-top:.5rem"><strong style="font-size:12px">' + label + '</strong></td></tr>' + rows.map(m => row(m.key, m.name, t, null)).join('');
  });
  if (out.length) body += '<tr><td colspan="3" style="padding-top:.5rem"><strong style="font-size:12px">Left out</strong></td></tr>' + out.map(x => row(x.key, x.name, '', x.reason)).join('');
  return '<div class="card" data-testid="foundation-selection"><strong>Foundation knowledge in this assessment</strong>'
    + ' <span class="muted" style="font-size:12px">' + all.length + ' assessed · ' + out.length + ' left out</span>'
    + '<p class="muted" style="font-size:12px;margin:.3rem 0 0">Every foundation entry is assessed unless this project leaves it out, with its reason. The choice is written to <span class="mono">conjecture.yaml</span> under <span class="mono">foundation.exclude</span> and checked before it is saved. An entry left out is not assessed and stays listed here.</p>'
    + '<div data-testid="foundation-selection-result" style="font-size:12px;margin-top:.3rem"></div>'
    + '<table style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.3rem">' + body + '</table></div>';
}
async function asFoundationExclusion(key, reason, include) {
  const res = document.querySelector('[data-testid="foundation-selection-result"]');
  const r = await fetch('/api/project-file/foundation-exclusion', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(include ? { id: key, include: true } : { id: key, reason }) }).then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
  if (r.ok) { await asRegistry(true); return asAdoptedKnowledge(); }
  res.innerHTML = '<div style="color:#92400e">' + escapeHtml(r.error || 'Not changed.') + '</div>'
    + (r.read_only && (r.change || []).length ? '<pre data-testid="foundation-selection-change" style="background:#fafafa;border:1px solid #e4e4e7;padding:.4rem;font-size:12px;color:#18181b;white-space:pre-wrap">'
      + r.change.filter(l => !l.startsWith('@@')).map(l => '<span style="color:' + (l.startsWith('+') ? '#047857' : l.startsWith('-') ? '#b91c1c' : '#71717a') + '">' + escapeHtml(l) + '</span>').join('\n') + '</pre>' : '')
    + (r.read_only && r.text ? '<details><summary class="muted">The whole edited file</summary><pre data-testid="foundation-selection-edited" style="max-height:16rem;overflow:auto;background:#fafafa;border:1px solid #e4e4e7;padding:.4rem;font-size:12px;color:#18181b">' + escapeHtml(r.text) + '</pre></details>' : '')
    + ((r.new_problems || []).length ? '<ul>' + r.new_problems.map(p => '<li>' + escapeHtml(p) + '</li>').join('') + '</ul>' : '');
}
document.addEventListener('click', ev => {
  const t = ev.target.closest('[data-foundation-toggle]');
  if (t) {
    const key = t.dataset.foundationToggle;
    if (t.dataset.foundationOut) { const box = document.querySelector('[data-foundation-reason="' + key + '"]'); if (box) { box.style.display = 'block'; const i = box.querySelector('input'); if (i) i.focus(); } }
    else asFoundationExclusion(key, null, true);
    return;
  }
  const c = ev.target.closest('[data-foundation-confirm]');
  if (c) { const key = c.dataset.foundationConfirm, i = document.querySelector('[data-foundation-reason="' + key + '"] input'); asFoundationExclusion(key, i ? i.value : '', false); }
});
/* ---- System map. The frame is Conjecture's reference model; only what the project
   declares fills it. Nothing undeclared is drawn, and an overlay without data says what would
   supply it. ---- */
window._asMapOverlay = window._asMapOverlay || 'coverage';
// An open-work row names its failure mode by id where it can: its registry id, else a matrix slug
// the registry declares for the mode, else the matrix row's display name. Ids decide; a name is the
// last resort, because two documents can name one mode differently.
function asLawLookup(laws) {
  const byId = {}, byName = {};
  laws.forEach(m => { if (m.registry_id) byId[m.registry_id] = m; if (m.failure_mode) byName[m.failure_mode] = m; });
  laws.forEach(m => (m.matrix_modes || []).forEach(s => { if (!byId[s]) byId[s] = m; }));
  return w => byId[w.registry_id] || byId[w.slug] || byName[w.failure_mode] || null;
}
function asHumanizeKey(k) { return asHumanize(String(k || '').replace(/-/g, '_')); }
async function asSystemMap() {
  const box = document.getElementById('asSystemMap');
  const [reg, snap] = await Promise.all([asRegistry().catch(() => null), asSnapshot().catch(() => null)]);
  const prof = (reg && reg.profile) || {}, caps = prof.capabilities || {}, bounds = prof.boundaries || [];
  const laws = (snap && snap.laws) || [], sc = (snap && snap.surface_coverage) || {};
  const surfaces = sc.surface_rollup || sc.surfaces || [];
  // A cancelled observation did not finish: what it left open is unknown, not empty.
  const observed = !!(snap && snap.seek && !snap.seek.cancelled), work = (observed && snap.seek.open_work) || [];
  const lawOf = asLawLookup(laws);
  const placed = work.map(w => ({ w, m: lawOf(w) })).filter(x => x.m && AS_DIMS[x.m.dimension]);
  const regUnread = !reg || reg.available === false;
  const ov = [
    ['coverage', 'Assurance coverage', laws.length ? null : 'needs an assurance snapshot'],
    ['findings', 'Findings', !snap ? 'needs an assurance snapshot' : observed ? null
      : snap.seek ? 'the last observation was cancelled before it finished' : 'needs an observation result; none has been recorded'],
    ['information', 'Information flow', 'needs declared components and the flows between them; this project declares none'],
    ['execution', 'Execution flow', 'needs declared components and the flows between them; this project declares none'],
    ['authority', 'Authority boundaries', bounds.length ? bounds.length + ' boundaries are declared as text, not yet typed or tied to components, so they cannot be placed' : 'no authority boundary is declared'],
    ['trust', 'Trust boundaries', 'no trust boundary is declared'],
  ];
  // A chosen overlay that is unavailable, or no longer listed (the 'none' fallback), is re-picked.
  const cur = ov.find(o => o[0] === window._asMapOverlay);
  if (!cur || cur[2]) window._asMapOverlay = (ov.find(o => !o[2]) || ['none'])[0];
  const on = window._asMapOverlay;
  const band = (title, body) => '<div class="card" style="margin:0;text-align:center"><div style="font-weight:700;font-size:14px">' + title + '</div>' + body + '</div>';
  const arrow = '<div class="muted" style="text-align:center;font-size:14px;margin:.25rem 0">↓</div>';
  let h = '<div class="card" data-testid="system-map">';
  // What the project declares about itself.
  const access = { white_box: 'white box', grey_box: 'grey box', black_box: 'black box' }[prof.access];
  const anyProfile = prof.architecture || (prof.types || []).length || prof.access || Object.keys(caps).length || bounds.length;
  h += '<div style="font-size:12px;margin-bottom:.6rem">' + (regUnread
    ? '<span class="muted">The project registry could not be read' + (reg && reg.hint ? ': ' + escapeHtml(reg.hint) : '') + '. What the project declares cannot be shown.</span>'
    : anyProfile
    ? 'Declared: architecture <strong>' + escapeHtml(asHumanizeKey(prof.architecture || 'not declared')) + '</strong> · types <strong>'
      + escapeHtml((prof.types || []).map(t => ((AS_SYSTEM_TYPES.find(x => x.key === t) || {}).label) || asHumanizeKey(t)).join(', ') || 'not declared')
      + '</strong> · access <strong>' + escapeHtml(access || 'not declared') + '</strong>'
    : '<span class="muted">No system profile is declared. Add <span class="mono">profile</span> to conjecture.yaml.</span>') + '</div>';
  // Overlays: a toggle for each; an unavailable one says why.
  h += '<div class="row" style="gap:.35rem;flex-wrap:wrap;align-items:center;margin-bottom:.7rem"><span class="muted" style="font-size:11px">Overlay</span>'
    + ov.map(o => o[2]
      ? '<span data-tooltip="' + escapeHtml(o[2]) + '" data-testid="map-overlay-' + o[0] + '" data-state="unavailable" style="font-size:12px;padding:.2rem .6rem;border-radius:999px;border:1px dashed #d4d4d8;color:#a1a1aa">' + escapeHtml(o[1]) + '</span>'
      : '<button type="button" data-as-overlay="' + o[0] + '" data-testid="map-overlay-' + o[0] + '" style="font-size:12px;padding:.2rem .6rem;border-radius:999px;border:1px solid ' + (o[0] === on ? '#202124;background:#202124;color:#fff' : '#e4e4e7;background:#fff;color:#202124') + '">' + escapeHtml(o[1]) + '</button>').join('') + '</div>';
  // Interaction and initiation surfaces: the host's surface inventory, grouped by family.
  const fam = {};
  surfaces.forEach(x => { const f = fam[x.family || 'unclassified'] = fam[x.family || 'unclassified'] || { n: 0, s: 0, p: 0, e: 0 }; f.n++; f.s += x.sealed || 0; f.p += x.partial || 0; f.e += x.empty || 0; });
  h += band('Interaction &amp; initiation surfaces', surfaces.length
    ? '<div class="muted" style="font-size:12px;margin:.2rem 0 .45rem">' + surfaces.length + ' surfaces in ' + Object.keys(fam).length + ' families, from the host\'s surface inventory</div>'
      + '<div style="display:flex;flex-wrap:wrap;gap:.4rem;justify-content:center">' + Object.entries(fam).sort((a, b) => b[1].n - a[1].n).map(([k, f]) =>
        '<div style="border:1px solid #e4e4e7;border-radius:.5rem;padding:.3rem .55rem;font-size:12px;min-width:8rem">' + escapeHtml(asHumanizeKey(k)) + ' · ' + f.n
        + (on === 'coverage' ? '<div style="margin-top:.25rem">' + asBar(f.s, f.p, f.e) + '</div>' : '') + '</div>').join('') + '</div>'
    : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + (!snap ? 'Needs an assurance snapshot; none could be read.'
      : sc.error ? 'The surface inventory could not be read: ' + escapeHtml(String(sc.error)) : 'No surfaces declared.') + '</p>');
  h += arrow;
  // The four domains: components only where declared; overlays from failure modes' domains.
  h += '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(16rem,1fr));gap:.6rem">';
  Object.entries(AS_DIMS).forEach(([k, d]) => {
    const ms = laws.filter(m => m.dimension === k), c = asCover(ms), gaps = placed.filter(x => x.m.dimension === k);
    h += '<div class="card" data-testid="map-domain" style="margin:0;border-top:3px solid ' + d.color + '"><a href="#/domain-' + k + '" style="text-decoration:none;color:inherit"><strong>' + d.label + '</strong></a>'
      + '<div class="muted" style="font-size:12px">' + escapeHtml(d.q) + '</div>'
      + '<div style="font-size:12px;margin:.45rem 0 0;color:#71717a">Components: none declared</div>';
    if (on === 'coverage') h += '<div style="font-size:12px;margin:.45rem 0 .25rem">' + ms.length + ' failure modes · ' + ms.filter(m => m.lifecycle === 'sealed').length + ' sealed · '
      + asPctOf(c.any, c.cells, 'places they apply') + ' with proof, full or partial</div>' + asBar(c.s, c.p, c.e);
    if (on === 'findings') h += '<div style="font-size:12px;margin:.45rem 0 0">' + (gaps.length ? gaps.length + ' open assurance ' + (gaps.length === 1 ? 'gap' : 'gaps') + ': '
      + gaps.slice(0, 3).map(x => escapeHtml(x.m.failure_mode)).join(' · ') + (gaps.length > 3 ? ' …' : '') : 'No open assurance gap') + '</div>';
    h += '</div>';
  });
  h += '</div>' + arrow;
  // External systems and action surfaces: none can be drawn until they are declared.
  const acts = caps.executes_external_actions;
  h += band('External systems &amp; action surfaces', '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + (regUnread ? 'The project registry could not be read.' : 'No external system is declared.')
    + (acts === true ? ' The profile declares that the system executes external actions; which systems it acts on is not declared.' : '') + '</p>');
  if (on === 'findings') {
    const unplaced = work.length - placed.length;
    h += '<p class="muted" style="font-size:12px;margin:.6rem 0 0">Open assurance gaps are placed by their failure mode\'s domain'
      + (unplaced ? '; ' + unplaced + ' could not be placed' : '') + '. Review findings carry no domain and are not placed: <a href="#/backlog">Findings and verdicts</a>.</p>';
  }
  h += '</div>';
  // Declared, but not placeable on the frame.
  const yes = Object.keys(caps).filter(k => caps[k] === true), no = Object.keys(caps).filter(k => caps[k] === false);
  h += '<div class="card"><strong>Declared capabilities</strong> <span class="muted" style="font-size:12px">they decide which failure modes apply; they are not components</span>'
    + (yes.length || no.length ? '<p style="font-size:12px;margin:.35rem 0 0">' + yes.map(k => escapeHtml(asHumanizeKey(k))).join(' · ') + '</p>'
      + (no.length ? '<p class="muted" style="font-size:12px;margin:.2rem 0 0">Not: ' + no.map(k => escapeHtml(asHumanizeKey(k))).join(' · ') + '</p>' : '')
      : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + (regUnread ? 'The project registry could not be read.' : 'None declared.') + '</p>') + '</div>';
  h += '<div class="card"><strong>Declared boundaries</strong> <span class="muted" style="font-size:12px">text, not yet typed as authority or trust boundaries, so not placed on the map</span>'
    + (bounds.length ? '<ul style="font-size:12px;margin:.35rem 0 0">' + bounds.map(b => { if (!b || typeof b !== 'object') return '<li>' + escapeHtml(b) + '</li>';
        const k = ((reg && reg.knowledge) || []).find(x => x.key === b.entry), r = ((reg && reg.constitution) || []).find(x => x.key === b.entry);
        return '<li>' + escapeHtml((k && k.name) || (r && r.principle) || String(b.entry || '')) + ' <span class="muted mono">' + escapeHtml(String(b.entry || '')) + '</span></li>'; }).join('') + '</ul>' : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">' + (regUnread ? 'The project registry could not be read.' : 'None declared.') + '</p>') + '</div>';
  box.innerHTML = h;
  box.querySelectorAll('[data-as-overlay]').forEach(b => { b.onclick = () => { window._asMapOverlay = b.getAttribute('data-as-overlay'); asSystemMap(); }; });
}

/* ---- Coverage → Surface map: the host's heat map, moved from the retired legacy page ---- */
// The project file's schema: the key table the loader checks against, and the capability keys. Read
// only; Raw shows exactly what the operation serves.
async function asProjectSchema() {
  const box = document.getElementById('asProjectSchema');
  if (!box) return;
  asReading(box, 'Reading the schema…');
  const d = await fetch('/api/project-file-schema').then(r => r.json()).catch(() => null);
  if (!d || !d.ok) return asNoData(box, 'The schema could not be read.');
  const raw = window._asSchemaRaw === true;
  const seg = (on, label, val) => '<button type="button" data-testid="schema-view-' + label.toLowerCase() + '" onclick="window._asSchemaRaw=' + val + ';asProjectSchema()" style="font-size:12px;padding:.25rem .8rem;border-radius:999px;border:1px solid ' + (on ? '#202124' : '#e4e4e7') + ';background:' + (on ? '#202124;color:#fff' : '#fff;color:#202124') + ';cursor:pointer">' + label + '</button>';
  let h = '<div class="card" data-testid="project-schema"><div style="display:flex;gap:.4rem;margin-bottom:.6rem">' + seg(!raw, 'Readable', 'false') + seg(raw, 'Raw', 'true') + '</div>';
  if (raw) {
    h += '<pre class="mono" data-testid="schema-raw" style="font-size:12px;color:#202124;background:#fafafa;border:1px solid #f4f4f5;border-radius:.5rem;padding:.6rem;max-height:40rem;overflow:auto;white-space:pre-wrap">' + escapeHtml(JSON.stringify(d, null, 2)) + '</pre></div>';
    box.innerHTML = h; return;
  }
  const req = new Set(d.required || []);
  h += '<div style="font-size:13px;font-weight:600;margin-bottom:.3rem">Keys <span class="muted" style="font-weight:400;font-size:12px">' + Object.keys(d.keys).length + ' · required: ' + escapeHtml([...req].join(', ')) + '</span></div>'
    + '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Key</th><th align="left">What it holds</th><th align="left">Shape</th></tr>'
    + Object.entries(d.keys).map(([k, v]) => '<tr data-testid="schema-key" style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="mono" style="padding:.35rem .6rem .35rem 0;white-space:nowrap">' + escapeHtml(k) + (req.has(k) ? ' <span class="muted">required</span>' : '') + '</td><td style="padding-right:.8rem">' + escapeHtml(v.holds) + '</td><td class="mono muted">' + escapeHtml(v.shape) + '</td></tr>').join('') + '</table>'
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">' + escapeHtml(d.capabilities || '') + '</p></div>';
  const caps = Object.entries(d.capability_keys || {}), doms = [...new Set(caps.map(([, c]) => c.domain || 'other'))];
  h += '<div class="card" data-testid="schema-capabilities"><div style="font-size:13px;font-weight:600;margin-bottom:.3rem">Capability keys <span class="muted" style="font-weight:400;font-size:12px">' + caps.length + ', by domain</span></div>'
    + doms.map(dm => '<div style="font-size:12px;font-weight:600;margin:.6rem 0 .2rem;text-transform:capitalize">' + escapeHtml(dm) + '</div><table style="width:100%;font-size:12px;border-collapse:collapse">'
      + caps.filter(([, c]) => (c.domain || 'other') === dm).map(([k, c]) => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="mono" style="padding:.3rem .6rem .3rem 0;width:18rem">' + escapeHtml(k) + '</td><td style="padding-right:.8rem;width:14rem">' + escapeHtml(c.label || '') + (c.status === 'proposed' ? ' <span class="muted">proposed</span>' : '') + '</td><td class="muted">' + escapeHtml(c.definition || '') + '</td></tr>').join('') + '</table>').join('')
    + '</div>';
  box.innerHTML = h;
}
// Verification coverage: the same rows the Measures figure counts (failure modes only, over the
// surfaces the host derives), so the two can never disagree. One row per failure mode.
async function asVerificationCoverage() {
  const box = document.getElementById('asVerificationCoverage');
  if (!box) return;
  const snap = await asSnapshot().catch(() => null);
  if (!snap) return asNoData(box, 'There is no assurance snapshot for this project yet, so verification coverage cannot be read.');
  const fc = asFmCoverage(snap), laws = (snap.laws || []).filter(m => m.surface_cells);
  const st = window._asVc || (window._asVc = { sort: 'unproven', q: '' });
  const bar = (sv, pv, ev, w) => { const t = sv + pv + ev || 1; return '<div style="display:flex;height:' + (w || 8) + 'px;border-radius:999px;overflow:hidden;background:#f4f4f5">'
    + '<span style="width:' + (100 * sv / t) + '%;background:#202124"></span><span style="width:' + (100 * pv / t) + '%;background:#a1a1aa"></span></div>'; };
  const stat = (label, n, help) => '<div style="flex:1;min-width:9rem;border:1px solid #e4e4e7;border-radius:.75rem;padding:.55rem .8rem"><div class="muted" style="font-size:12px">' + escapeHtml(label) + (help ? ' <span data-tooltip="' + escapeHtml(help) + '" style="display:inline-flex;width:12px;height:12px;border:1px solid #d4d4d8;border-radius:999px;font-size:9px;font-style:italic;align-items:center;justify-content:center;color:#a1a1aa;vertical-align:1px">i</span>' : '') + '</div><div style="font-size:20px;font-weight:700;color:#202124">' + (n == null ? '—' : n.toLocaleString()) + '</div></div>';
  const q = st.q.toLowerCase(), rows = laws.filter(m => !q || (m.failure_mode || '').toLowerCase().includes(q) || (m.registry_id || '').includes(q));
  const proven = m => ((m.surface_sealed || 0) + (m.surface_partial || 0)) / (m.surface_cells || 1);
  rows.sort(st.sort === 'name' ? (a, b) => (a.failure_mode || a.registry_id).localeCompare(b.failure_mode || b.registry_id)
    : st.sort === 'proven' ? (a, b) => proven(b) - proven(a) : (a, b) => proven(a) - proven(b) || (b.surface_cells || 0) - (a.surface_cells || 0));
  const when = (snap.generated_at || '').replace('T', ' ').slice(0, 16);
  let h = '<div class="card" data-testid="verification-coverage">'
    + '<div data-testid="vc-figure" style="font-size:15px;font-weight:600;color:#202124">' + escapeHtml(asPctOf(fc.any, fc.cells, 'applicable cells')) + ' with sealed or partial proof</div>'
    + '<div style="margin:.5rem 0 .7rem">' + bar(fc.s, fc.p, fc.e, 10) + '</div>'
    + '<div style="display:flex;gap:.6rem;flex-wrap:wrap">'
    + stat('Sealed', fc.s, 'Proof on the path a person takes that the failure does not happen there.')
    + stat('Partial', fc.p, 'Some of that proof exists, not all of it.')
    + stat('No proof yet', fc.e, 'The failure mode applies here and nothing has verified it. Unverified, not failing.')
    + stat('Not applicable', fc.na, 'The failure mode cannot occur on that surface; left out of every percentage.') + '</div>'
    + '<div class="muted" data-testid="vc-source" style="font-size:12px;margin-top:.6rem">' + fc.modes + ' failure modes × ' + fc.surfaces + ' surfaces the host derives, from its assurance snapshot' + (when ? ' of ' + escapeHtml(when) + ' UTC' : '')
    + (fc.other && fc.other.n ? '. ' + fc.other.n + ' registry ' + (fc.other.n === 1 ? 'entry is' : 'entries are') + ' not failure modes and are not counted' : '') + '.'
    + ' <a href="/surface-map" target="_blank" rel="noopener" style="color:#202124;text-decoration:none">The host’s own surface report <span class="muted">›</span></a></div></div>';
  h += '<div class="card" data-testid="vc-modes"><div style="display:flex;gap:.6rem;align-items:center;flex-wrap:wrap;margin-bottom:.4rem"><strong style="font-size:13px">By failure mode</strong>'
    + '<input id="vc-q" data-testid="vc-search" placeholder="Search failure modes" value="' + escapeHtml(st.q) + '" style="margin-left:auto;padding:.3rem .55rem;border:1px solid #e4e4e7;border-radius:.5rem;font-size:12px;min-width:14rem">'
    + '<select id="vc-sort" data-testid="vc-sort" style="font-size:12px;padding:.3rem .4rem;border:1px solid #e4e4e7;border-radius:.5rem">'
    + [['unproven', 'Least proven first'], ['proven', 'Most proven first'], ['name', 'By name']].map(o => '<option value="' + o[0] + '"' + (st.sort === o[0] ? ' selected' : '') + '>' + o[1] + '</option>').join('') + '</select></div>'
    + '<table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Failure mode</th><th align="right">Applies on</th><th align="right">Sealed</th><th align="right">Partial</th><th align="right">No proof yet</th><th align="left" style="width:22%;padding-left:1rem">Proof</th></tr>'
    + rows.map(m => '<tr data-testid="vc-row" style="border-top:1px solid #f4f4f5"><td style="padding:.4rem .5rem .4rem 0"><a href="#/mode/' + encodeURIComponent(m.registry_id) + '" data-tooltip="' + escapeHtml(m.registry_id) + '" style="color:#202124;text-decoration:none;font-weight:600">' + escapeHtml(m.failure_mode || asHumanize(m.registry_id)) + '</a></td>'
      + '<td align="right">' + (m.surface_cells || 0) + '</td><td align="right">' + (m.surface_sealed || 0) + '</td><td align="right">' + (m.surface_partial || 0) + '</td><td align="right">' + (m.surface_empty || 0) + '</td>'
      + '<td style="padding-left:1rem"><div style="display:flex;align-items:center;gap:.45rem"><div style="flex:1">' + bar(m.surface_sealed || 0, m.surface_partial || 0, m.surface_empty || 0) + '</div><span class="muted" style="min-width:2.4rem;text-align:right">' + Math.round(100 * proven(m)) + '%</span></div></td></tr>').join('')
    + '</table>' + (rows.length ? '' : '<p class="muted" style="font-size:12px">No failure mode matches.</p>') + '</div>';
  box.innerHTML = h;
  const qi = document.getElementById('vc-q'); if (qi) qi.oninput = () => { st.q = qi.value; const pos = qi.selectionStart; asVerificationCoverage().then(() => { const n = document.getElementById('vc-q'); if (n) { n.focus(); n.setSelectionRange(pos, pos); } }); };
  const so = document.getElementById('vc-sort'); if (so) so.onchange = () => { st.sort = so.value; asVerificationCoverage(); };
}
// Product surface coverage: the surfaces the project declares, each with what a person does there and
// the failure modes that apply there. Proof is recorded per derived surface, not per declared one,
// and the page says so rather than borrow a figure.
async function asSurfaceCoverage() {
  const box = document.getElementById('asSurfaceCoverage');
  if (!box) return;
  const reg = await asRegistry().catch(() => ({}));
  const surfaces = ((reg.scope || {}).surfaces) || [], modes = reg.failure_modes || [];
  if (!surfaces.length) return asNoData(box, 'This project declares no product surfaces (scope.surfaces in its project file), so there is nothing to read per surface.');
  const caps = ((reg.taxonomy || {}).capabilities) || {};
  const open = window._asScOpen;
  const count = (name, state) => modes.filter(m => (m.surface_applicability || {})[name] === state).length;
  let h = '<div class="card" data-testid="surface-coverage"><table style="width:100%;font-size:12px;border-collapse:collapse"><tr class="muted"><th align="left">Product surface</th><th align="left">Owner</th><th align="right">What a person does</th><th align="right">Failure modes apply</th><th align="right">Undetermined</th><th align="right">Do not apply</th><th></th></tr>';
  surfaces.forEach(sf => {
    const key = sf.id || sf.name, isOpen = open === key, pc = sf.capabilities || [];
    const app = count(sf.name, 'applicable'), und = count(sf.name, 'undetermined'), na = count(sf.name, 'not_applicable');
    h += '<tr data-testid="sc-row" onclick="window._asScOpen=' + (isOpen ? 'null' : escapeHtml(JSON.stringify(key))) + ';asSurfaceCoverage()" style="border-top:1px solid #f4f4f5;cursor:pointer"><td style="padding:.45rem .5rem .45rem 0;font-weight:600">' + escapeHtml(sf.name) + '</td><td class="muted">' + escapeHtml(sf.owner || 'not stated') + '</td>'
      + '<td align="right">' + pc.length + '</td><td align="right">' + app + '</td><td align="right">' + und + '</td><td align="right">' + na + '</td><td align="right" class="muted">' + (isOpen ? '▾' : '▸') + '</td></tr>';
    if (isOpen) {
      const chars = Object.entries(sf.characteristics || {});
      const applying = modes.filter(m => (m.surface_applicability || {})[sf.name] === 'applicable');
      h += '<tr data-testid="sc-detail"><td colspan="7" style="padding:.2rem 0 .8rem .2rem;font-size:12px">'
        + (sf.description ? '<div style="margin-bottom:.4rem">' + escapeHtml(sf.description) + '</div>' : '')
        + '<div style="margin-bottom:.35rem"><span class="muted">What the system can do here:</span> ' + (chars.length ? chars.map(([k, v]) => escapeHtml((caps[k] || {}).label || k) + (v ? '' : ' <span class="muted">(no)</span>')).join(' · ') : '<span class="muted">not declared, so applicability stays undetermined</span>') + '</div>'
        + '<div style="margin-bottom:.35rem"><span class="muted">What a person does here:</span> ' + (pc.length ? pc.map(c => escapeHtml(c.name || c.id)).join(' · ') : '<span class="muted">none declared</span>') + '</div>'
        + '<div><span class="muted">Failure modes that apply (' + applying.length + ')</span>' + (applying.length ? '<div data-testid="sc-modes" style="columns:3 16rem;column-gap:1.2rem;max-height:12rem;overflow:auto;margin-top:.25rem">' + applying.map(m => '<a href="#/mode/' + encodeURIComponent(m.key) + '" style="display:block;color:#202124;text-decoration:none;padding:.05rem 0;break-inside:avoid">' + escapeHtml(m.name || m.key) + '</a>').join('') + '</div>' : ' <span class="muted">none yet</span>') + '</div></td></tr>';
    }
  });
  h += '</table><p class="muted" data-testid="sc-proof-note" style="font-size:12px;margin:.55rem 0 0">' + surfaces.length + ' surfaces, declared in the project file. Proof is recorded per surface the host derives, not yet per declared surface, so no surface here shows a proven share; '
    + '<a href="#/verification-coverage" style="color:#202124;text-decoration:none">Verification coverage <span class="muted">›</span></a> reads what is proven.</p></div>';
  box.innerHTML = h;
}

/* ---- Assurance → Programs: concern + context per program, from the host's category map ---- */
async function asPrograms() {
  const box = document.getElementById('asPrograms');
  // Programs are the project's declaration (conjecture.yaml: programs). The evidence a run reports
  // only adds counts to a declared program; it never makes one.
  const [reg, snap] = await Promise.all([asRegistry(), asSnapshot().catch(() => null)]);
  const cats = (reg && reg.programs) || [];
  if (!cats.length) {
    box.innerHTML = '<div class="card" data-testid="programs-none"><strong>This project declares no assurance programs</strong>'
      + '<p style="font-size:13px;margin:.35rem 0">A program is how the project systematically assures one concern: its objective, the failure modes it covers and the proofs it keeps. Declare each one in conjecture.yaml, inline or from a file of its own:</p>'
      + '<pre style="font-size:12px;background:#f4f4f5;border-radius:.5rem;padding:.6rem .75rem;margin:0">programs:\n  - id: authority\n    name: Authority assurance\n    concern: Decision rights and task ownership\n    failure_modes: [act_reinterpreted]\n# or: programs: {path: assurance/programs.yaml}</pre>'
      + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">Leave failure_modes out and a program\u2019s members are the failure modes the evidence reports under its short label. <a href="#/project-file">Edit the project file</a></p></div>';
    return;
  }
  const inv = (((snap || {}).program_inventories || {}).programs) || {};
  const card = c => {
    const p = inv[c.id] || {};
    const counts = [p.native_count != null ? p.native_count + ' inventory rows' : '', p.related_fm_count != null ? p.related_fm_count + ' related failure modes' : (c.failure_modes ? c.failure_modes.length + ' declared failure modes' : '')].filter(Boolean);
    return '<a href="#/program/' + encodeURIComponent(c.id) + '" data-testid="program-card" style="display:block;text-decoration:none;color:inherit;padding:.6rem 0;border-top:1px solid #f4f4f5">'
      + '<div style="font-weight:700;font-size:14px">' + escapeHtml(c.name || c.id) + ' <span class="muted">›</span></div>'
      + '<div style="font-size:12px;margin-top:.1rem">' + (c.concern ? 'Assures <strong>' + escapeHtml(c.concern) + '</strong>' : '<span class="muted">The host does not state which concern this program assures</span>')
      + (Array.isArray(c.domains) && c.domains.length ? ' <span class="muted">· ' + escapeHtml(c.domains.map(d => (AS_DIMS[d] || {}).label || d).join(' · ')) + '</span>' : '') + '</div>'
      + (counts.length ? '<div class="muted" style="font-size:12px">' + escapeHtml(counts.join(' · ')) + '</div>' : '') + '</a>';
  };
  const byCtx = {};
  cats.filter(c => c.role !== 'method').forEach(c => { const k = c.context || 'Context not stated'; (byCtx[k] = byCtx[k] || []).push(c); });
  let h = Object.entries(byCtx).map(([ctx, cs]) => '<div class="card"><div class="muted" style="font-size:12px">Knowledge / Programs / ' + escapeHtml(ctx) + '</div>' + cs.map(card).join('') + '</div>').join('');
  const meth = cats.filter(c => c.role === 'method');
  if (meth.length) h += '<div class="card"><strong>The assurance method\'s own programs</strong><p class="muted" style="font-size:12px;margin:.2rem 0 0">They assure the assurance itself, not the system\'s architecture, so they live in Coverage.</p>' + meth.map(card).join('') + '</div>';
  box.innerHTML = h;
}

/* ---- Findings → Assurance gaps: the last observation's open work, moved from the legacy page ---- */
/* ---- Knowledge → Anti-patterns: the host's construction anti-patterns as knowledge. Their assurance
   status (is this system free of each?) stays on the Construction integrity program. ---- */
// Where a piece of knowledge comes from, in the same words on every list: Conjecture's foundation,
// a pack the project adopted, or the target system itself (its registries and its plug-ins).
function asSourceOf(p, reg) {
  if (p === 'foundation') return { kind: 'foundation', label: 'Foundation · Conjecture' };
  if (String(p || '').startsWith('pack:')) return { kind: 'pack', label: 'Pack · ' + asHumanize(String(p).slice(5)) };
  return { kind: 'system', label: 'Target system · ' + ((reg && reg.project) || 'this project') };
}
async function asAntiPatterns() {
  const box = document.getElementById('asAntiPatterns');
  const [reg, snap, onto] = await Promise.all([asRegistry(), asSnapshot().catch(() => null), asOntologyData()]);
  const entries = ((reg && reg.knowledge) || []).filter(m => m.type === 'anti_pattern');
  const by = { foundation: [], pack: [], system: [] };
  entries.forEach(m => by[asSourceOf(m.provenance, reg).kind].push(m));
  const sysLabel = asSourceOf('local', reg).label;
  // What an anti-pattern works against, read through the ontology's relation rows: it undermines a
  // principle, may violate a law, threatens an invariant, predisposes to a failure mode.
  const typeOf = key => (asEntryOf(reg, key) || {}).type;
  const against = m => {
    const groups = {};
    (m.relations || []).filter(r => r.type === 'undermines' || r.type === 'makes_likely').forEach(r => {
      const reads = asReadsAs(onto, 'anti_pattern', r.type, typeOf(r.to) || 'failure_mode');
      (groups[reads] = groups[reads] || []).push(asEntryLink(reg, r.to));
    });
    const keys = Object.keys(groups);
    return keys.length ? keys.map(k => '<div><span class="muted">' + escapeHtml(k) + '</span> ' + groups[k].join(', ') + '</div>').join('') : '<span class="muted">none stated</span>';
  };
  const entryRows = list => '<table style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.3rem"><tr class="muted"><th align="left">Anti-pattern</th><th align="left">Works against</th><th align="left">Status</th></tr>'
    + list.map(m => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td><a href="#/mode/' + encodeURIComponent(m.key) + '" style="color:inherit">' + escapeHtml(m.name || m.key) + '</a>' + asLocusChip(m) + '</td><td data-testid="anti-pattern-against">'
      + against(m) + '</td><td>' + asEntryStatus(m) + '</td></tr>').join('') + '</table>';
  const section = (title, sub, body, testid) => '<div class="card" data-testid="' + testid + '"><strong>' + title + '</strong> <span class="muted" style="font-size:12px">' + sub + '</span>' + body + '</div>';
  let h = '<div class="card"><p class="muted" style="font-size:12px;margin:0">Each anti-pattern is listed under where it comes from: <strong>Foundation</strong> is Conjecture’s own and applies to every project; a <strong>Pack</strong> is knowledge a project adopted; the <strong>Target system</strong> is what the assessed system states about itself, in its registries and through its plug-ins.</p></div>';
  h += section('Foundation · Conjecture', by.foundation.length + ' anti-patterns',
    by.foundation.length ? entryRows(by.foundation) : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None yet. Conjecture’s foundation states principles but no anti-patterns.</p>', 'anti-patterns-foundation');
  if (by.pack.length) h += section('Packs', by.pack.length + ' anti-patterns', entryRows(by.pack), 'anti-patterns-pack');
  h += section(escapeHtml(sysLabel), by.system.length + ' in its registries',
    by.system.length ? entryRows(by.system) : '<p class="muted" style="font-size:12px;margin:.3rem 0 0">None in its registries.</p>', 'anti-patterns-system');
  const prog = snap && (((snap.program_inventories || {}).programs) || {}).construction_antipattern;
  const rows = (prog && prog.native_rows) || [];
  if (rows.length) {
    const lawOf = asLawLookup(snap.laws || []);
    h += '<div class="card" data-testid="anti-patterns"><strong>' + escapeHtml(sysLabel) + ' · construction catalog</strong> <span class="muted" style="font-size:12px">' + rows.length + ' rows, read through its plug-in · not yet entries in the registry · assurance status on the <a href="#/program-antipattern">Construction integrity</a> program</span>'
      + '<table style="width:100%;font-size:12px;border-collapse:collapse;margin-top:.3rem"><tr class="muted"><th align="left">Anti-pattern</th><th align="left">Root</th><th align="left">Failure modes it produces</th></tr>'
      + rows.map(r => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td><span class="mono muted">' + escapeHtml(r.id || '') + '</span> ' + escapeHtml(r.title || r.id || '') + '</td>'
        + '<td class="mono">' + escapeHtml(r.root || '') + '</td><td>' + ((r.related_fms || []).map(id => { const m = lawOf({ registry_id: id });
          return m ? '<a href="#/mode/' + encodeURIComponent(m.registry_id) + '" style="color:inherit">' + escapeHtml(m.failure_mode || id) + '</a>' : '<span class="muted">' + escapeHtml(id) + '</span>'; }).join(' · ') || '<span class="muted">none</span>') + '</td></tr>').join('')
      + '</table></div>';
  }
  box.innerHTML = h;
}

/* ---- Knowledge → Method: the failure-mode-directed loop and the host's jobs, moved from the legacy page ---- */
function asMethodLoop(snap) {
  const stack = (snap && snap.stack) || {}, jobs = stack.jobs || [];
  const step = t => '<span style="border:1px solid #e4e4e7;border-radius:.5rem;padding:.2rem .55rem">' + t + '</span>';
  return '<div class="card" data-testid="method-loop"><strong>Failure-mode-directed assurance</strong> <span class="muted" style="font-size:12px">one direction of knowledge-directed assurance</span>'
    + '<div class="row" style="gap:.35rem;flex-wrap:wrap;align-items:center;margin:.5rem 0;font-size:12px">' + ['Incident', 'Failure mode', 'Mitigation', 'Observe'].map(step).join('<span class="muted">→</span>') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:0">An observed incident names a failure mode. The mitigation goes into the code as a contract with a check that fails without it. Observation shows whether the evidence still shows the failure, surface by surface.</p>'
    + (jobs.length ? '<div style="margin-top:.6rem"><strong style="font-size:13px">Jobs on the spine</strong> <span class="muted" style="font-size:12px">declared by the host</span>'
      + '<table style="width:100%;font-size:12px;margin-top:.3rem;border-collapse:collapse">' + jobs.map(j => '<tr style="border-top:1px solid #f4f4f5"><td class="mono">' + escapeHtml(j.id || '') + '</td><td>' + escapeHtml(j.question || '') + '</td><td class="muted">' + escapeHtml(j.owner || '') + '</td></tr>').join('') + '</table>'
      + (stack.sentence ? '<p class="muted" style="font-size:12px;margin:.35rem 0 0">' + escapeHtml(stack.sentence) + '</p>' : '') + '</div>' : '')
    + '</div>';
}

// Every page reads before it shows: a page not yet read for the open project says so until its
// renderer finishes, rather than showing nothing or the previous project's content.
window.assuranceShow = function (v) {
  const sec = document.getElementById('view-' + v);
  const body = sec && sec.lastElementChild && sec.lastElementChild.id ? sec.lastElementChild : null;
  const proj = window._asProject || '';
  // The line goes in front of what is there and the rest dims; nothing is wiped, so a page whose
  // renderer writes into boxes of its own keeps them.
  if (body && body.dataset.readFor !== proj && !body.querySelector(':scope > [data-page-reading]')) {
    const t = sec.querySelector('.view-title');
    // Dimmed and inert: a click on the page being replaced would act on what is about to vanish.
    [...body.children].forEach(c => { c.style.opacity = '.6'; c.style.pointerEvents = 'none'; });
    body.insertAdjacentHTML('afterbegin', '<div data-page-reading="1"></div>');
    asReading(body.firstElementChild, 'Reading ' + (t ? t.textContent.trim() : 'this page') + '\u2026');
  }
  const out = asShowPage(v);
  const settle = () => {
    if (!body) return;
    body.dataset.readFor = proj;
    const left = body.querySelector(':scope > [data-page-reading]');
    if (left) left.remove();
    [...body.children].forEach(c => { c.style.opacity = ''; c.style.pointerEvents = ''; });
  };
  Promise.resolve(out).then(settle, settle);
  return out;
};
function asShowPage(v) {
  // A page that was replaced keeps its address: it opens the page that replaced it.
  if (v === 'surface-map') { location.hash = '#/surface-coverage'; return; }
  asRenderSection(window._appView || v);
  const moved = window.ConsoleViews;
  if (moved.names.includes(v)) return moved.ready.then(function () { return moved.render[v](); });
  if (v === 'library') return asLibrary();
  if (v === 'assurance-domains') return asAssuranceDomains();
  if (v === 'system-archetypes') return asSystemArchetypes();
  if (v === 'capabilities') return asCapabilities();
  if (v === 'applicability') return asApplicability();
  if (v === 'adopted-knowledge') return asAdoptedKnowledge();
  if (v === 'knowledge-layers') return asKnowledgeLayers();
  if (v === 'findings-stages') return asFindingsStages();
  if (v === 'investigations') return asInvestigations();
  if (v === 'coverage-measures') return asCoverageMeasures();
  if (v === 'verification-coverage') return asVerificationCoverage();
  if (v === 'project-schema') return asProjectSchema();
  if (v === 'surface-coverage') return asSurfaceCoverage();
  if (v === 'mode') return asMode(window._asModeKey);
  if (v === 'remediation') return asRemediation();
  if (v === 'engineering-context') return asEngContext();
  if (v === 'constitution-principles') return asRules('principle', 'asRulesPrinciple');
  if (v === 'constitution-constraints') return asRules('constraint', 'asRulesConstraint');
  if (v === 'constitution-remediation') return asRules('remediation', 'asRulesRemediation');
  if (v === 'constitution-verification') return asRules('verification', 'asRulesVerification');
  if (v === 'constitution-history') return asHistory();
  if (v === 'registry-sources') return asSources();
  if (v === 'project-file') return asProjectFile();
  if (v === 'journey-setup') return asJourneySetup();
  if (v === 'proposals') return asProposals();
  if (v === 'agent-access') return asMcp();
  if (v === 'conjecture-agents') return asConjectureAgents();
  if (v === 'skills') return asSkills();
  if (v === 'method') return asMethod();
  if (v === 'vocabulary') return asVocabulary();
  if (v === 'system-map') return asSystemMap();

  if (v === 'programs') return asPrograms();
  if (v === 'assurance-gaps') return asAssuranceGaps();
  if (v === 'anti-patterns') return asAntiPatterns();
  if (v === 'controls') return asControls();
  if (v === 'verification') return asVerification();
  if (v === 'ladder') return asLadder();
  if (v === 'modes-by-type') return asModesByType();
  if (v === 'about') return asAbout();
  if (v === 'families') return asFamilies();
  if (v === 'risks') return asRisks();
  if (v === 'failure-modes') return asFailureModes();
  if (v === 'campaigns') return asCampaignsView();
  if (v === 'campaign-posture') return asCampaignPosture();
  if (v === 'baseline') return asBaselineView();
  if (v === 'system-under-assurance') return asSuaView();
  if (v === 'knowledge-readiness') return asKnowledgeReadiness();
  if (v === 'mechanisms') return asMechanisms();
  if (v === 'test-assets') return asTestAssets();
  if (v === 'providers') return asProviders();
  if (v === 'evidence-records') return asEvidence();
  if (v === 'evidence-artifacts') return asEvidenceArtifacts();
  if (v === 'evidence-quality') return asEvidenceQuality();
  if (v === 'packs') return asPacks();
  if (v === 'system-context') return asContext();
  if (v === 'posture') asPosture();
  else if (v && v.startsWith('domain-')) asDomain(v.slice(7));
  else if (v === 'bok-laws') asLaws();
  else if (v === 'incidents') asIncidents();
  else if (v === 'mitigations') asMitigations();
  else if (v === 'regressions') asRegressions();
  else if (v === 'run-records') asRunRecords();
  else if (v === 'fixtures') asFixtures();
  else if (v === 'residual-risk') asResidual();
  else if (v === 'release-readiness') asRelease();
  else if (v === 'plan') asPlan();
  else if (v === 'integrations') asIntegrations();
  else if (v === 'risk-assessment') asRiskAssessment();
  else if (v === 'projects') asProjects();
};
// The console routes on load, before this script has run: route again now that these pages exist.
(function () {
  const v = (parseHash() || {}).view;
  if (!location.hash || (window.ASSURANCE_VIEWS || []).includes(v)) routeFromHash();
  // Views the main router already loaded still need their section bar and highlighted section.
  else asRenderSection(window._appView || v);
})();

/* ---- Conjecture's discovery agent: run it, watch it, cancel it (docs/discovery-agent.md) ----
   A person starts a run; it files observations and gaps into Review like any other observer's.
   Deterministic needs no model; agent-assisted needs the project's code-sharing policy. */
const AS_DISC_STOP = { settled: 'Finished: every step ran.', limit_model_calls: 'Stopped at the model-call limit.',
  limit_input_tokens: 'Stopped at the input-token limit.', limit_seconds: 'Stopped at the time limit.',
  cancelled: 'Cancelled.', error: 'Stopped by an error.' };
const asDiscPost = (path, o) => fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: asCpBody(o) })
  .then(x => x.json()).catch(() => ({ ok: false, error: 'The console did not answer.' }));
const asDiscAgent = () => fetch('/api/discovery/agent' + asCpQ()).then(r => r.json()).catch(() => null);
function asDiscRunSummary(r) {
  const u = r.usage || {}, f = (r.filed || []).length;
  const lines = [];
  if (r.status === 'running') lines.push('Running · step ' + ((r.step || {}).i + 1) + ' of ' + ((r.step || {}).of || 8) + ': ' + ((r.step || {}).label || ''));
  else lines.push((AS_DISC_STOP[(r.stop || {}).reason] || 'Ended.') + ((r.stop || {}).detail ? ' ' + r.stop.detail : ''));
  lines.push(f + ' item' + (f === 1 ? '' : 's') + ' filed for review' + (r.already_on_record ? ', ' + r.already_on_record + ' already on record' : '') + '.');
  if (r.mode === 'agent_assisted') lines.push(u.model_calls + ' of ' + r.limits.model_calls + ' model calls · ~' + (u.input_tokens_estimated || 0).toLocaleString() + ' of ' + r.limits.input_tokens.toLocaleString() + ' input tokens · ' + (u.seconds || 0) + ' s');
  if (r.mode === 'deterministic' && r.status !== 'running') lines.push('Capabilities are not judged in this mode: an agent-assisted run, a coding agent or a person settles them.');
  if ((r.not_assessed || []).length) lines.push('Not assessed: ' + r.not_assessed.join(', ') + '. Each is filed as a gap.');
  return lines;
}
async function asDiscoveryPanel(box, opts) {
  if (!box) return;
  opts = opts || {};
  const a = await asDiscAgent();
  if (!a || !a.available) { box.innerHTML = '<p class="muted" style="font-size:13px">Discovery needs a project with a conjecture.yaml.</p>'; return; }
  const last = (a.runs || [])[0], running = last && last.status === 'running';
  const assist = a.can_assist || {};
  let h = '<div data-testid="discovery-panel" style="margin-top:.5rem;padding:.7rem;border:1px solid #e4e4e7;border-radius:.75rem;background:#fff">';
  if (running) {
    h += '<div style="font-size:13px;font-weight:600">Conjecture\'s discovery agent is reading the code</div>'
      + asDiscRunSummary(last).map(x => '<div data-testid="discovery-progress" style="font-size:13px">' + escapeHtml(x) + '</div>').join('')
      + '<button type="button" class="btn" data-testid="discovery-cancel" style="margin-top:.4rem">Cancel</button>';
  } else {
    h += '<div style="font-size:13px;font-weight:600">Run Conjecture\'s discovery agent</div>'
      + '<div class="muted" style="font-size:12px;margin:.15rem 0 .4rem" data-testid="discovery-reads">It reads this project\u2019s own repository, <span class="mono">' + escapeHtml(a.repository_root || '') + '</span>'
      + (((a.scope || {}).include || []).length ? ', only within the declared scope (' + a.scope.include.map(escapeHtml).join(', ') + ')' : '')
      + ', to check what the declaration says against what the code shows. It only reads: it changes no file, and it never opens secrets (.env, keys, credentials, databases). '
      + 'What it finds goes to Review, and nothing counts until you accept it.</div>'
      + '<label style="display:block;font-size:13px"><input type="radio" name="disc-mode" value="deterministic" checked data-testid="discovery-mode-deterministic"> <strong>Deterministic</strong> · finds the ways in and checks the declared surfaces. No model; nothing leaves this machine.</label>'
      + '<label style="display:block;font-size:13px;margin-top:.2rem' + (assist.ok ? '' : ';color:#a1a1aa') + '"><input type="radio" name="disc-mode" value="agent_assisted" data-testid="discovery-mode-assisted"' + (assist.ok ? '' : ' disabled') + '> <strong>Agent-assisted</strong> · a model judges each capability from excerpts; every citation is checked against what it was shown.'
      + (assist.ok ? '' : '<span data-testid="discovery-assist-why" style="display:block;font-size:12px;color:#92400e">' + escapeHtml(assist.reason || 'Not available.') + ' <a href="#/conjecture-agents">Settings → Conjecture agents ›</a></span>') + '</label>'
      + '<details style="margin-top:.35rem;font-size:12px"><summary class="muted">Limits (ceilings, not targets)</summary>'
      + ['model_calls', 'input_tokens', 'seconds'].map(k => '<label style="display:inline-block;margin:.3rem .8rem 0 0">' + ({ model_calls: 'Model calls', input_tokens: 'Input tokens', seconds: 'Seconds' })[k]
        + ' <input type="number" min="1" max="' + a.ceilings[k] + '" value="' + a.limits[k] + '" data-disc-limit="' + k + '" style="width:7rem"></label>').join('')
      + '<div class="muted" style="margin-top:.2rem">A run that reaches a limit stops, files what it found, and names what it did not assess.</div></details>'
      + '<button type="button" class="btn btn-primary" data-testid="discovery-start" style="margin-top:.5rem">Run discovery</button>'
      + '<div data-testid="discovery-msg" style="font-size:13px;color:#92400e;margin-top:.3rem"></div>';
    if (last) h += '<div data-testid="discovery-last" style="margin-top:.5rem;padding-top:.5rem;border-top:1px solid #f4f4f5;font-size:13px"><span class="muted">Last run · ' + escapeHtml(last.mode === 'agent_assisted' ? 'agent-assisted' : 'deterministic') + ' · ' + escapeHtml(((last.started || {}).at || '').slice(0, 16).replace('T', ' ')) + ' · by ' + escapeHtml((last.started || {}).by || '') + '</span>'
      + asDiscRunSummary(last).map(x => '<div>' + escapeHtml(x) + '</div>').join('')
      + ((last.filed || []).length ? '<a href="#/proposals" data-testid="discovery-review">Review what it filed ›</a>' : '') + '</div>';
  }
  box.innerHTML = h + '</div>';
  const again = () => setTimeout(() => { if (document.body.contains(box)) asDiscoveryPanel(box, opts); }, 1500);
  if (running) {
    box.querySelector('[data-testid="discovery-cancel"]').onclick = async () => { await asDiscPost('/api/discovery/cancel', { run_id: last.run_id }); asDiscoveryPanel(box, opts); };
    again();
    return;
  }
  box.querySelector('[data-testid="discovery-start"]').onclick = async () => {
    const mode = (box.querySelector('input[name="disc-mode"]:checked') || {}).value || 'deterministic';
    const limits = {};
    box.querySelectorAll('[data-disc-limit]').forEach(i => { limits[i.dataset.discLimit] = Number(i.value); });
    const r = await asDiscPost('/api/discovery/run', { mode, limits });
    if (!r.ok) { box.querySelector('[data-testid="discovery-msg"]').textContent = (r.problems || [r.error || 'The run did not start.']).join(' '); return; }
    asDiscoveryPanel(box, opts);
    if (opts.onStart) opts.onStart(r);
  };
}

/* ---- Settings → Agent access → Conjecture agents: the system's own agents, their models, the
   project's code-sharing policy, and the skills given to coding agents ---- */
async function asConjectureAgents() {
  const box = document.getElementById('asConjectureAgents');
  asReading(box, 'Reading Conjecture’s agents…');
  const [l, a] = await Promise.all([fetch('/api/conjecture-agents').then(r => r.json()).catch(() => null), asDiscAgent()]);
  if (!l || !l.agents) { box.innerHTML = '<div class="card muted">The agents could not be read.</div>'; return; }
  const li = xs => '<ul style="margin:.15rem 0 0 1.1rem;padding:0;font-size:13px">' + xs.map(x => '<li>' + escapeHtml(x) + '</li>').join('') + '</ul>';
  let h = l.agents.map(g => {
    const m = g.model || {};
    return '<div class="card" data-testid="cj-agent-' + g.key + '"><div class="row" style="justify-content:space-between;gap:.5rem;flex-wrap:wrap"><strong>' + escapeHtml(g.name) + '</strong>'
      + (m.configured ? asChip('model configured', '#166534', '#f0fdf4') : asChip(g.key === 'discovery' ? 'no model: deterministic only' : 'no model configured', '#92400e', '#fffbeb')) + '</div>'
      + '<div style="font-size:13px;margin-top:.2rem">' + escapeHtml(g.does) + '</div>'
      + '<div style="display:flex;gap:1.5rem;flex-wrap:wrap;margin-top:.4rem"><div style="flex:1;min-width:14rem"><span class="muted" style="font-size:12px">May</span>' + li(g.may || []) + '</div>'
      + '<div style="flex:1;min-width:14rem"><span class="muted" style="font-size:12px">May not</span>' + li(g.may_not || []) + '</div></div>'
      + '<div class="muted" style="font-size:12px;margin-top:.4rem">Results go to ' + escapeHtml(g.results_go_to) + ' · started from ' + escapeHtml(g.started_from) + '</div>'
      + '<div style="font-size:12px;margin-top:.2rem"><span class="muted">Model:</span> <span class="mono">' + escapeHtml(m.model || 'none') + '</span>' + (m.base_url ? ' <span class="muted">at</span> <span class="mono">' + escapeHtml(m.base_url) + '</span>' : '')
      + ' <span class="muted">· set by ' + escapeHtml(m.configured_by || '') + '</span></div>'
      + asEndpointForm(m, g.key) + '</div>';
  }).join('');
  h += '<div class="card" data-testid="cj-policy"><strong>Code sharing for this project</strong>' + asPolicyBlock(a) + '</div>';
  h += '<div class="card" data-testid="cj-run"><strong>Run discovery</strong><div id="asCjDiscovery"></div></div>';
  h += '<div class="card" data-testid="cj-skills"><strong>Skills given to coding agents</strong> <span class="muted" style="font-size:12px">· ' + (l.skills || []).length + ' · how each is installed is on <a href="#/skills">Skills</a></span>'
    + (l.skills || []).map(s => '<div style="font-size:13px;padding:.35rem 0;border-top:1px solid #f4f4f5"><span class="mono">' + escapeHtml(s.name || '') + '</span> <span class="muted">' + escapeHtml(s.description || '') + '</span></div>').join('') + '</div>';
  box.innerHTML = h;
  asDiscoveryPanel(document.getElementById('asCjDiscovery'));
  box.querySelectorAll('[data-testid="cj-endpoint-save"]').forEach(ep => ep.onclick = async () => {
    const form = ep.closest('[data-testid="cj-endpoint"]'), agent = form.dataset.agent;
    const v = k => (form.querySelector('[data-ep="' + k + '"]') || {}).value;
    const r = await asDiscPost('/api/model-endpoints', { agent, base_url: v('base_url'), model: v('model'), timeout_s: Number(v('timeout_s')), api_key_env: v('api_key_env') });
    if (!r.ok) { form.querySelector('[data-testid="cj-endpoint-msg"]').textContent = (r.problems || [r.error || 'Not saved.']).join(' '); return; }
    asConjectureAgents();
  });
  const au = box.querySelector('[data-testid="cj-policy-authorise"]');
  if (au) au.onclick = async () => {
    const v = k => (box.querySelector('[data-pol="' + k + '"]') || {}).value || '';
    const lines = s => s.split(/[\n,]/).map(x => x.trim()).filter(Boolean);
    const r = await asDiscPost('/api/discovery/policy', { action: 'authorise', provider: v('provider'), model: v('model'),
      excerpts_may_leave: !!(box.querySelector('[data-pol="leave"]') || {}).checked, permitted: lines(v('permitted')), exclude: lines(v('exclude')) });
    if (!r.ok) { box.querySelector('[data-testid="cj-policy-msg"]').textContent = (r.problems || [r.error || 'Not authorised.']).join(' '); return; }
    asConjectureAgents();
  };
  const rv = box.querySelector('[data-testid="cj-policy-revoke"]');
  if (rv) rv.onclick = async () => { await asDiscPost('/api/discovery/policy', { action: 'revoke' }); asConjectureAgents(); };
}
function asEndpointForm(m, agent) {
  const keyVar = { discovery: 'CONJECTURE_DISCOVERY_LLM_API_KEY', invent: 'CONJECTURE_INVENT_LLM_API_KEY', findings: 'CONJECTURE_FINDINGS_LLM_API_KEY' }[agent] || '';
  const f = (k, label, val, w) => '<label style="display:inline-block;margin:.3rem .8rem 0 0;font-size:12px">' + label + '<br><input data-ep="' + k + '" value="' + escapeHtml(val == null ? '' : String(val)) + '" style="width:' + w + '"></label>';
  return '<details style="margin-top:.4rem" data-testid="cj-endpoint" data-agent="' + escapeHtml(agent) + '"><summary style="font-size:13px">Model endpoint</summary>'
    + '<div class="muted" style="font-size:12px;margin-top:.2rem">Any OpenAI-compatible endpoint: a provider, a gateway or a local model. The key stays in an environment variable on this machine; Conjecture stores only the variable\'s name' + (m.api_key_env ? ' (<span class="mono">' + escapeHtml(m.api_key_env) + '</span> is ' + (m.api_key_set ? 'set' : '<strong>not set</strong>') + ')' : '') + '.</div>'
    + f('base_url', 'Endpoint URL', m.base_url, '18rem') + f('model', 'Model', m.model, '12rem') + f('timeout_s', 'Timeout (s)', m.timeout_s || 120, '5rem') + f('api_key_env', 'Key variable', m.api_key_env || keyVar, '18rem')
    + '<div><button type="button" class="btn" data-testid="cj-endpoint-save" style="margin-top:.4rem">Save endpoint</button> <span data-testid="cj-endpoint-msg" style="font-size:13px;color:#92400e"></span></div></details>';
}
function asPolicyBlock(a) {
  if (!a || !a.available) return '<p class="muted" style="font-size:13px">Choose a project with a conjecture.yaml.</p>';
  const p = a.policy, live = p && !p.revoked, ep = a.endpoint || {};
  let h = '<div class="muted" style="font-size:12px;margin-top:.2rem">Agent-assisted discovery sends excerpts of this project\'s code to one model. It needs a person to say which directories it may read, what it must never read, and the one endpoint and model the excerpts may go to. Revoking stops agent-assisted runs at once; deterministic runs go on. Secrets are never read whatever the policy says: ' + escapeHtml((a.always_excluded || []).slice(0, 6).join(', ')) + '…</div>';
  if (p) h += '<div data-testid="cj-policy-state" style="font-size:13px;margin-top:.4rem">' + (live ? asChip('authorised', '#166534', '#f0fdf4') : asChip('revoked', '#92400e', '#fffbeb'))
    + ' <span class="mono">' + escapeHtml(p.model) + '</span> at <span class="mono">' + escapeHtml(p.provider) + '</span> · by ' + escapeHtml((p.authorised || {}).by || '') + ' ' + escapeHtml(((p.authorised || {}).at || '').slice(0, 10))
    + (p.revoked ? ' · revoked by ' + escapeHtml(p.revoked.by) + ' ' + escapeHtml((p.revoked.at || '').slice(0, 10)) : '')
    + '<div class="muted" style="font-size:12px">May read: ' + escapeHtml((p.permitted || []).join(', ')) + (p.exclude && p.exclude.length ? ' · never: ' + escapeHtml(p.exclude.join(', ')) : '') + ' · excerpts ' + (p.excerpts_may_leave ? 'may leave this machine' : 'stay on this machine (a local model only)') + '</div></div>';
  h += '<div data-testid="cj-assist" style="font-size:13px;margin-top:.3rem">' + ((a.can_assist || {}).ok ? 'Agent-assisted runs may start.' : 'Agent-assisted runs cannot start: ' + escapeHtml((a.can_assist || {}).reason || '')) + '</div>';
  const cur = live ? p : { provider: ep.base_url || '', model: ep.model || '', permitted: [], exclude: [], excerpts_may_leave: false };
  const inp = (k, label, val, w) => '<label style="display:inline-block;margin:.3rem .8rem 0 0;font-size:12px">' + label + '<br><input data-pol="' + k + '" value="' + escapeHtml(val) + '" style="width:' + w + '"></label>';
  h += '<details style="margin-top:.4rem"' + (p ? '' : ' open') + '><summary style="font-size:13px">' + (live ? 'Change the policy' : 'Authorise') + '</summary>'
    + inp('provider', 'Endpoint the excerpts go to', cur.provider, '18rem') + inp('model', 'Model', cur.model, '12rem')
    + inp('permitted', 'Directories it may read (blank: the project\'s scope)', (cur.permitted || []).join(', '), '22rem') + inp('exclude', 'Never read (patterns)', (cur.exclude || []).join(', '), '18rem')
    + '<label style="display:block;font-size:13px;margin-top:.35rem"><input type="checkbox" data-pol="leave"' + (cur.excerpts_may_leave ? ' checked' : '') + '> Excerpts may leave this machine</label>'
    + '<div><button type="button" class="btn btn-primary" data-testid="cj-policy-authorise" style="margin-top:.4rem">Authorise</button>'
    + (live ? ' <button type="button" class="btn" data-testid="cj-policy-revoke" style="margin-top:.4rem">Revoke</button>' : '')
    + ' <span data-testid="cj-policy-msg" style="font-size:13px;color:#92400e"></span></div></details>';
  return h;
}


/* ---- Foundation alignment: how the project's rules correspond to the foundation obligations that
   apply, in both directions. Applicability discovers; alignment reconciles; Review governs; assurance
   verifies. Read only here: each correspondence is proposed (kind alignment) and decided in Review. ---- */
const AS_OBLIGATION_TYPES = ['principle', 'law', 'invariant', 'contextual_constraint'];
const AS_ALIGN = { conflicting: ['conflicting', '#b91c1c', '#fef2f2'], partially_aligned: ['partially aligned', '#b45309', '#fffbeb'],
  aligned: ['aligned', '#047857', '#ecfdf5'], not_addressed: ['not addressed: applies directly', '#52525b', '#f4f4f5'],
  undetermined: ['undetermined', '#6d28d9', '#f5f3ff'], not_applicable: ['not applicable', '#71717a', '#fafafa'], not_assessed: ['not yet assessed', '#71717a', '#fafafa'] };
// What an outcome rests on.
const AS_ALIGN_RESTS_ON = { established: 'accepted in the constitution', awaiting_review: 'waiting in Review', observed: 'observed in an assessment, not accepted',
  draft: 'a draft in the constitution file', computed: 'computed from applicability' };
const asAlignment = () => fetch('/api/alignment' + asCpQ()).then(r => r.json()).catch(() => null);
async function asAlignmentCard() {
  const box = document.getElementById('asAlignment');
  if (!box) return;
  const a = await asAlignment();
  if (!a || !a.available) { box.innerHTML = ''; return; }
  const c = a.counts || {}, order = a.order || Object.keys(AS_ALIGN), la = a.latest_assessment;
  const tile = k => '<div data-testid="align-count-' + k + '" style="flex:1;min-width:7rem;border:1px solid #e4e4e7;border-radius:.6rem;padding:.5rem .7rem"><div style="font-size:20px;font-weight:600">' + (c[k] || 0) + '</div><div class="muted" style="font-size:12px">' + escapeHtml(AS_ALIGN[k][0]) + '</div></div>';
  const ob = o => '<div style="font-size:13px;padding:.25rem 0;border-top:1px solid #f4f4f5"><a href="#/mode/' + encodeURIComponent(o.key) + '">' + escapeHtml(o.name) + '</a> <span class="muted" style="font-size:12px">· ' + escapeHtml(asHumanize(o.type))
    + (o.standing ? ' · ' + escapeHtml(AS_ALIGN_RESTS_ON[o.standing] || o.standing) : '') + (o.source && !o.rule ? ' · stated in ' + escapeHtml(o.source) + (o.authority && o.authority !== 'binding' ? ' (' + escapeHtml(o.authority) + ')' : '') + ', not yet a structured rule' : '') + (o.codified ? ' · codified from ' + escapeHtml(o.source) : '') + '</span>'
    + (o.rule ? '<div class="muted" style="font-size:12px;padding-left:.8rem"><span class="mono">' + escapeHtml(o.rule) + '</span> ' + escapeHtml(String(o.relation || '').replace(/_/g, ' ')) + (o.extent ? ', in part' : '') + '</div>' : '')
    + (o.quote ? '<div class="muted" style="font-size:12px;padding-left:.8rem">“' + escapeHtml(o.quote) + '” <span class="mono">' + escapeHtml(o.source || '') + '</span></div>' : '')
    + (!o.rule && o.reason && o.standing !== 'computed' ? '<div class="muted" style="font-size:12px;padding-left:.8rem">' + escapeHtml(o.reason) + '</div>' : '')
    + (o.proposal && o.standing === 'awaiting_review' ? '<div class="muted" style="font-size:12px;padding-left:.8rem">to decide in <a href="#/proposals">Review</a></div>' : '') + '</div>';
  box.innerHTML = '<div class="card" data-testid="foundation-alignment">' + asCardHead('Foundation alignment', '<span class="muted" style="font-size:12px">' + a.applicable + ' applicable obligations</span>',
    'How this project’s own knowledge corresponds to the foundation and pack obligations that apply to it. The foundation is reference knowledge: an obligation with no project rule applies directly. Applicability decides what applies; alignment reconciles; Review decides only what needs judgment; campaigns verify.')
    + (la ? '<div class="muted" data-testid="align-latest" style="font-size:12px;margin-bottom:.4rem">Last assessed ' + escapeHtml(asWhen((la.assessed_at || '').slice(0, 10)) || (la.assessed_at || '').slice(0, 10)) + ' by ' + escapeHtml(la.by || '') + ' (' + escapeHtml(asHumanize(la.observer || '')) + ')'
      + (la.for_review ? ' · ' + la.for_review + ' correspondence' + (la.for_review === 1 ? '' : 's') + ' to decide, together, in <a href="#/proposals">Review</a>' : ' · nothing needed a decision') + '</div>' : '')
    + '<div class="row" style="gap:.5rem;flex-wrap:wrap">' + order.map(tile).join('') + '</div>'
    + '<p class="muted" style="font-size:12px;margin:.5rem 0 0">' + escapeHtml(a.says) + '</p>'
    + order.filter(k => c[k]).map(k => '<details data-testid="align-list-' + k + '" style="margin-top:.4rem"><summary style="cursor:pointer;font-size:13px">' + escapeHtml(AS_ALIGN[k][0][0].toUpperCase() + AS_ALIGN[k][0].slice(1)) + ' · ' + c[k] + ' <span class="muted" style="font-size:12px">' + escapeHtml(a.outcomes[k]) + '</span></summary>'
      + a.obligations.filter(o => o.outcome === k).map(ob).join('') + '</details>').join('')
    + '<div data-testid="align-own-doctrine" style="font-size:13px;margin-top:.6rem;padding-top:.5rem;border-top:1px solid #f4f4f5"><strong>The other direction:</strong> ' + a.own_doctrine + ' of ' + a.rules.length + ' project rules correspond to no foundation obligation. They are the project’s own doctrine, as legitimate as any rule that does.</div>'
    + '<p class="muted" style="font-size:12px;margin:.4rem 0 0">A coding agent reads the project’s artifacts against the foundation and submits one assessment (the <span class="mono">assess_alignment</span> operation); grounded findings are recorded, and only conflicts and judgment calls come to <a href="#/proposals">Review</a>, as one change set.</p></div>';
}
async function asFillEntryAlignment(box) {
  const cells = box.querySelectorAll('[data-alignment-of]');
  if (!cells.length) return;
  const a = await asAlignment();
  cells.forEach(el => {
    const o = a && a.available ? (a.obligations || []).find(x => x.key === el.dataset.alignmentOf) : null;
    if (!o) { el.textContent = 'not an obligation of this project'; return; }
    const s = AS_ALIGN[o.outcome] || [o.outcome, '#52525b', '#f4f4f5'];
    el.className = '';
    el.innerHTML = asChip(s[0], s[1], s[2]) + ' <span class="muted">' + escapeHtml(o.standing ? (AS_ALIGN_RESTS_ON[o.standing] || o.standing) + ' · ' : '') + escapeHtml(o.reason || a.outcomes[o.outcome]) + '</span>';
  });
}

// Whose behaviour an anti-pattern is: a person's, an agent's, or the way the two work together.
const AS_LOCUS = { human: ['human', 'a person\u2019s way of working'], agent: ['agent', 'an agent\u2019s behaviour'],
  human_agent_interaction: ['human\u2013agent', 'neither alone: the way a person and an agent work together'] };
const asLocusChip = m => m && AS_LOCUS[m.locus] ? ' ' + asChip(AS_LOCUS[m.locus][0], '#6d28d9', '#f5f3ff') : '';
