"""Engineering-assurance pages of the console: posture, the four architectural domains, the body of
knowledge, regressions and fixtures, residual risk, release readiness and integrations.

The console is organised around what an engineering team wants to understand, assess, verify and
improve — the architectural reference model, assurance disciplines and continuous-assurance
lifecycle — rather than around how Conjecture was built. Existing views keep their routes; these
pages are lenses over the same evidence (the quality snapshot, scans, eval reports, inventories),
not new test systems.

Honesty rule: a page shows only what evidence exists. A capability with no evidence source says
so ("not assessed", "roadmap"); nothing illustrative is drawn as a finding.

Injected into ``ui_server._html_page``: ``SECTIONS_HTML`` before ``</main>``, ``SCRIPT`` before
``</body>``.
"""
from __future__ import annotations

# Pages this module owns (hash routes). ui_server's router accepts them.
VIEWS = (
    "posture", "domain-cognition", "domain-knowledge", "domain-operations", "domain-governance",
    "bok-laws", "incidents", "mitigations", "regressions", "fixtures", "residual-risk",
    "release-readiness", "integrations", "about", "families", "packs", "system-context",
    "engineering-context", "constitution-principles", "constitution-constraints", "constitution-remediation",
    "constitution-verification", "constitution-history", "registry-sources",
)


def _page(view: str, title: str, lead: str, body_id: str, extra: str = "") -> str:
    return f"""
  <section class="app-view" id="view-{view}" data-view="{view}">
  <div class="card">
    <div class="view-title">{title}</div>
    <p class="view-lead" style="margin:0">{lead}</p>
    {extra}
  </div>
  <div id="{body_id}"></div>
  </section>"""


SECTIONS_HTML = "\n".join([
    _page("posture", "Assurance posture",
          "<strong>What justified confidence do we have in this system?</strong> The failure modes we "
          "know, how many are sealed, how much of the applicable surface is proven, what is open, and "
          "where the next assurance work is. Coverage is over <em>applicable</em> surface × mode cells "
          "only — a mode that cannot occur on a surface is not counted as a gap.",
          "asPosture"),
    _page("domain-cognition", "Cognition assurance",
          "<strong>How does the system reason?</strong> Cognitive responsibilities, reasoning and agent "
          "patterns, model and prompt integrity, and how a model's proposal hardens into an "
          "authoritative act. Below: the failure modes placed in this domain, with their seal and "
          "surface coverage.",
          "asDomain-cognition"),
    _page("domain-knowledge", "Knowledge assurance",
          "<strong>What does the system know?</strong> Epistemic and situational grounding, memory and "
          "hydration, semantic fidelity, provenance and lineage — what the system holds as true right "
          "now, and whether each step sees it.",
          "asDomain-knowledge"),
    _page("domain-operations", "Operations assurance",
          "<strong>How does the system perform work?</strong> Execution and orchestration, state and "
          "continuity, delivery of each act, transaction and side-effect integrity, resilience.",
          "asDomain-operations"),
    _page("domain-governance", "Governance assurance",
          "<strong>Under what boundaries does it operate?</strong> Who has the authority to act on a "
          "turn, and — for agents — responsibility, autonomy, supervision, access and behaviour. "
          "Governance conformance compares four forms: required, configured, enforced, observed.",
          "asDomain-governance"),
    _page("bok-laws", "Laws and invariants",
          "<strong>The principles and laws the system is assured against.</strong> The principles are "
          "the methodology; each failure mode states the law it breaks, grouped here by architectural "
          "domain.",
          "asLaws"),
    _page("incidents", "Incidents",
          "<strong>Where each failure mode was first seen.</strong> The recorded incidents behind each "
          "mode (up to five per mode, from the registry). An incident is evidence that a mode is real; "
          "it is the start of failure-mode-directed assurance, not the end.",
          "asIncidents"),
    _page("mitigations", "Mitigation patterns",
          "<strong>What holds each failure mode closed.</strong> The contracts and regression tests "
          "(ratchets) registered against each mode, and whether each still passes in the latest seek "
          "battery. A mode with no mitigation listed is not sealed, whatever its label says.",
          "asMitigations"),
    _page("regressions", "Regressions",
          "<strong>The regression suite and how its runs went.</strong> Two kinds of run: "
          "<strong>scoped</strong> (before every push — the always-on set plus the tests matching the "
          "changed paths; any failure blocks) and <strong>full</strong> (every test; nightly in CI, "
          "rarely on a laptop; compared with the baseline). Below the runs: every test file, what it "
          "says it protects, and the failure modes it names.",
          "asRegressions"),
    _page("fixtures", "Fixtures",
          "<strong>Everything a test or harness replays instead of calling the live system.</strong> "
          "Recorded data, frozen conversations, eval case files, journeys and UI scenarios — each with "
          "its own description, the code that uses it, and the failure modes it names. A fixture with "
          "no description is listed as such.",
          "asFixtures"),
    _page("residual-risk", "Residual risk",
          "<strong>What remains unproven or exposed.</strong> Failure modes named but not sealed, "
          "applicable surface cells with no proof (per domain), open security candidates and findings "
          "still waiting for a verdict.",
          "asResidual"),
    _page("release-readiness", "Release readiness",
          "<strong>Is there enough evidence to release?</strong> Not built yet. This page will combine "
          "the latest scoped and full regression runs, open critical findings, seal regressions, "
          "model-eval regressions against the last release and governance conformance into one "
          "release verdict with its evidence. Until then it lists the inputs that exist.",
          "asRelease"),
    _page("integrations", "Evidence integrations",
          "<strong>Evidence providers are replaceable; the laws, failure classification and assurance "
          "judgements are not.</strong> Category-first and vendor-independent: each row says which "
          "tool contributes evidence today, and which are roadmap.",
          "asIntegrations"),
    _page("about", "About Conjecture",
          "<strong>Open-source Agentic Engineering Assurance.</strong> Correct answers are not sufficient "
          "evidence of a correct system.",
          "asAbout"),
    _page("families", "Risk and failure families",
          "<strong>Generalised ways agentic systems fail.</strong> A family is what carries across "
          "architectures; each named failure mode below it keeps its exact, contextual definition and its "
          "tests. Families are drafted for review; filter by architectural domain.",
          "asFamilies"),
    _page("packs", "Assurance packs",
          "<strong>Contextual collections of knowledge.</strong> A pack holds the laws, failure modes, "
          "applicability rules, anti-patterns, mitigation patterns, assessment criteria and proof techniques "
          "for one kind of agentic system. It requires no particular architecture.",
          "asPacks"),
    _page("system-context", "System context",
          "<strong>What applies to the system being assessed.</strong> Its architecture profile, its "
          "capabilities, its operating boundaries and how much of it we can see decide which knowledge "
          "applies. Applicability follows capability, not vendor or product category.",
          "asContext"),
    _page("engineering-context", "Active constitution",
          "<strong>How we have chosen to engineer this system.</strong> The engineering context is the "
          "adopting organisation's own: its constitution, practices, guidance, governance, remediation "
          "discipline and verification requirements. Conjecture applies it and imposes none. Each rule is "
          "documented, enforced (a check exists) or evidenced (the check ran and passed).",
          "asEngContext"),
    _page("constitution-principles", "Principles and doctrine",
          "<strong>The principles this organisation operates under.</strong> Normative within its scope, "
          "versioned, each with the checks that enforce it.", "asRulesPrinciple"),
    _page("constitution-constraints", "Engineering constraints",
          "<strong>Construction rules chosen for this system.</strong> A known anti-pattern in the library "
          "becomes a constraint only when the constitution adopts it.", "asRulesConstraint"),
    _page("constitution-remediation", "Remediation protocol",
          "<strong>How defects are diagnosed, corrected and structurally mitigated here.</strong> The "
          "patching note on a diagnostic is drawn from these rules.", "asRulesRemediation"),
    _page("constitution-verification", "Verification requirements",
          "<strong>What counts as proof here.</strong> Acceptance, regression protection and evidence "
          "requirements.", "asRulesVerification"),
    _page("constitution-history", "Version history",
          "<strong>How the constitution and the registry changed.</strong> Every sync from Git is recorded: "
          "rule versions that moved, and the digest of each source file.", "asHistory"),
    _page("registry-sources", "Registry sources",
          "<strong>Where this project's knowledge comes from.</strong> Git owns the declarative files "
          "(conjecture.yaml, registries, categories, constitution); the database holds the applied copy. "
          "Every failure mode and category carries its provenance: a library pack, your own registry, or "
          "derived from it.", "asSources"),
])


SCRIPT = r"""
<script>
/* ---- Engineering assurance pages (assurance_console.py) ---- */

const AS_DIMS = {
  cognition: {label: 'Cognition', q: 'How does the system reason?', color: '#2563eb',
    concerns: ['Cognitive responsibilities', 'Reasoning and agent patterns', 'Model and prompt integrity',
               'Cognitive fidelity', 'Probabilistic-to-deterministic transitions', 'Progressive authority hardening']},
  knowledge: {label: 'Knowledge', q: 'What does the system know?', color: '#0d9488',
    concerns: ['Epistemic grounding', 'Situational grounding', 'Memory and hydration', 'Semantic fidelity',
               'Knowledge provenance', 'Information lineage']},
  operations: {label: 'Operations', q: 'How does the system perform work?', color: '#52525b',
    concerns: ['Execution and orchestration', 'State and continuity', 'Coordination and concurrency',
               'Resilience and recovery', 'Transaction and side-effect integrity', 'Time, space and resource economics']},
  governance: {label: 'Governance', q: 'Under what boundaries does it operate?', color: '#7c3aed',
    concerns: ['Identity and accountability', 'Responsibility and delegated authority', 'Autonomy and discretion',
               'Supervision and escalation', 'Access and exposure', 'Behaviour and operating boundaries']},
};
const AS_PRINCIPLES = [
  ['Hybrid architectural integrity', 'Probabilistic and deterministic components operate under coherent system laws.'],
  ['Cognitive responsibility', 'Each cognitive component has a defined intellectual responsibility.'],
  ['Progressive authority hardening', 'Probabilistic interpretations pass validation and authorisation before authoritative commitment.'],
  ['Separation of grounding', 'World knowledge and present operational state need distinct authority models.'],
  ['State-over-narrative verification', 'Plausible conversational output is not proof of correct system state.'],
  ['Structural remediation', 'Repair the architectural cause, not the observed symptom.'],
  ['Failure-mode-directed assurance', 'Expand verification from a known failure into related execution spaces.'],
  ['Evidence-based adjudication', 'Findings are interpreted before remediation.'],
  ['Honest sealing', 'Assurance claims never exceed the supporting evidence.'],
  ['Continuous hardening', 'Incidents strengthen the architecture and its assurance coverage over time.'],
];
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
  ['Observability and tracing', 'MLflow · LangSmith · OpenTelemetry', 'partial', 'MLflow receives a summary of every eval report; tracing is not adopted.'],
  ['Model and agent evaluation', 'DeepEval · MLflow Evaluate', 'built', 'DeepEval judges answer faithfulness and relevancy in content evals.'],
  ['Simulation and scenario testing', 'Collinear AI · custom environments', 'roadmap', 'Not integrated. Scenario geometry runs on the built-in stub.'],
  ['Regression and integration testing', 'pytest · Playwright', 'built', 'The regression suite (scoped and full) and the headless UI driver.'],
  ['Security and vulnerability analysis', 'Semgrep · Bandit · pip-audit · npm audit · gitleaks · osv-scanner', 'built', 'Run in their own container; candidates are triaged before a fix.'],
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
  if (window._qcSnapshot) return window._qcSnapshot;
  const d = await loadQualitySnapshot({ rebuild: false });
  return d.snapshot || null;
}
function asCover(modes) {
  let s = 0, p = 0, e = 0;
  modes.forEach(m => { s += m.surface_sealed || 0; p += m.surface_partial || 0; e += m.surface_empty || 0; });
  return {s, p, e, any: s + p, cells: s + p + e};
}
function asModeName(m) {
  // The friendly name is what a reader sees; the stable id stays available on hover.
  return '<strong data-tooltip="' + escapeHtml(m.registry_id) + '">' + escapeHtml(m.failure_mode || asHumanize(m.registry_id)) + '</strong>';
}
function asHumanize(id) { const t = String(id || '').replace(/_/g, ' ').trim(); return t ? t[0].toUpperCase() + t.slice(1) : ''; }
window._asModeNames = window._asModeNames || {};
window.asModeLabel = function (id) { return window._asModeNames[id] || asHumanize(id); };
window._asPatchNote = window._asPatchNote || null;
// Engineering guidance resolved from the ACTIVE engineering context (spec §25): the remediation and
// verification rules of the project's own constitution, never a fixed text of ours.
(async function asLoadContextGuidance() {
  const reg = await asRegistry().catch(() => null);
  if (!reg || !reg.available) return;
  (reg.failure_modes || []).forEach(m => { window._asModeNames[m.key] = m.name; });
  const rules = (reg.constitution || []).filter(r => r.section === 'remediation' || r.section === 'verification');
  if (!rules.length) return;
  const src = Array.from(new Set(rules.map(r => r.source))).join(', ');
  window._asPatchNote = 'From ' + src + ': ' + rules.map(r => asHumanize(r.key)).join(' · ');
  const el = document.getElementById('homePatchShort');
  if (el) el.textContent = window._asPatchNote;
  document.querySelectorAll('[data-as-mode]').forEach(e => { e.textContent = window.asModeLabel(e.getAttribute('data-as-mode')); });
})();
function asNoData(box, msg) { box.innerHTML = '<div class="card"><p class="muted">' + escapeHtml(msg) + '</p></div>'; }

async function asPosture() {
  const box = document.getElementById('asPosture');
  const snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet. The host builds it (Bot0: python -m regression_suite.conjecture_expansion console_snapshot).');
  const laws = snap.laws || [], sc = (snap.surface_coverage || {}).summary || {};
  const sealed = laws.filter(m => m.lifecycle === 'sealed').length;
  const app = sc.applicable_cells || 0;
  let sec = null;
  try { sec = ((await (await fetch('/api/security-scans')).json()).scans || [])[0] || null; } catch (e) {}
  const high = sec && sec.summary ? (sec.summary.high || 0) : null;
  let h = '<div class="row" style="gap:.75rem;flex-wrap:wrap;margin:.75rem 0">'
    + asTile('Named failure modes', laws.length, 'in the registry')
    + asTile('Lifecycle sealed', sealed + '/' + laws.length, 'law + ratchet registered')
    + asTile('Surface coverage', asPct((sc.sealed || 0) + (sc.partial || 0), app), 'sealed or partial, of ' + app.toLocaleString() + ' applicable cells')
    + asTile('Open high-severity', high === null ? '—' : high, sec ? 'security candidates, scan ' + escapeHtml((sec.created_at || '').slice(0, 10)) : 'no security scan yet', high > 0)
    + '</div>';
  h += '<div class="card"><strong>Architectural domains</strong><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:.6rem;margin-top:.6rem">';
  Object.entries(AS_DIMS).forEach(([k, d]) => {
    const ms = laws.filter(m => m.dimension === k), c = asCover(ms);
    h += '<a href="#/domain-' + k + '" style="text-decoration:none;color:inherit"><div class="card" style="margin:0;border-top:3px solid ' + d.color + '">'
      + '<div style="font-weight:700">' + d.label + '</div><div class="muted" style="font-size:.78rem">' + d.q + '</div>'
      + '<div style="font-size:.8rem;margin:.4rem 0">' + ms.length + ' failure modes · ' + ms.filter(m => m.lifecycle === 'sealed').length + ' sealed · '
      + asPct(c.any, c.cells) + ' surface coverage</div>' + asBar(c.s, c.p, c.e) + '</div></a>';
  });
  const undim = laws.filter(m => !AS_DIMS[m.dimension]).length;
  h += '</div>' + (undim ? '<p class="muted" style="font-size:.75rem">' + undim + ' failure modes have no domain yet.</p>' : '') + '</div>';
  h += '<div class="card"><div class="row" style="justify-content:space-between"><strong>Surface × law coverage</strong><span class="muted" style="font-size:.78rem">'
    + (sc.not_applicable || 0).toLocaleString() + ' of ' + (sc.cells || 0).toLocaleString() + ' cells are not applicable and not counted</span></div>'
    + '<div style="margin:.6rem 0">' + asBar(sc.sealed || 0, sc.partial || 0, sc.empty || 0) + '</div>'
    + '<div class="row" style="justify-content:space-between;font-size:.8rem"><span>' + (sc.sealed || 0) + ' sealed</span><span>' + (sc.partial || 0)
    + ' partial</span><span style="color:#b91c1c">' + (sc.empty || 0).toLocaleString() + ' unproven</span></div>'
    + '<p class="muted" style="font-size:.75rem;margin:.4rem 0 0"><a href="#/program/surface_law_coverage">Open the coverage board</a></p></div>';
  const pri = laws.filter(m => (m.surface_cells || 0) > 0).sort((a, b) => (a.surface_any_pct || 0) - (b.surface_any_pct || 0)).slice(0, 5);
  h += '<div class="card"><strong>Priority assurance work</strong><p class="muted" style="font-size:.75rem;margin:.2rem 0 .4rem">The failure modes with the lowest share of their applicable surfaces proven.</p>';
  pri.forEach(m => {
    h += '<a href="#/laws/' + encodeURIComponent(m.registry_id) + '" style="display:block;text-decoration:none;color:inherit;padding:.4rem 0;border-top:1px solid #f4f4f5">'
      + asModeName(m) + '<div class="muted" style="font-size:.75rem">' + escapeHtml((AS_DIMS[m.dimension] || {}).label || 'No domain') + ' · '
      + (m.surface_any_pct ?? 0) + '% of ' + m.surface_cells + ' applicable surfaces proven · ' + escapeHtml(m.lifecycle || '') + '</div></a>';
  });
  h += '</div><div class="card"><strong>Evidence ecosystem</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem">'
    + AS_INTEGRATIONS.map(r => '<tr><td>' + escapeHtml(r[0]) + '</td><td class="muted">' + escapeHtml(r[1]) + '</td><td>' + asStatus(r[2]) + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:.75rem;margin:.4rem 0 0">Snapshot ' + escapeHtml((snap.generated_at || '').replace('T', ' ').slice(0, 16)) + ' UTC.</p></div>';
  box.innerHTML = h;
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
  h += '<div class="card"><strong>Failure modes</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem;border-collapse:collapse">'
    + '<tr class="muted"><th align="left">Failure mode</th><th align="left">Seal</th><th align="left">Surfaces proven</th><th align="left">Mitigations</th><th align="left">Incidents</th></tr>'
    + ms.sort((a, b) => (a.surface_any_pct || 0) - (b.surface_any_pct || 0)).map(m => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td><a href="#/laws/' + encodeURIComponent(m.registry_id)
      + '" style="text-decoration:none;color:inherit">' + asModeName(m) + '</a></td><td>' + asLife(m.lifecycle) + '</td><td>'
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

async function asLaws() {
  const box = document.getElementById('asLaws');
  const snap = await asSnapshot();
  let h = '<div class="card"><strong>Principles</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + AS_PRINCIPLES.map(p => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td style="width:16rem"><strong>' + escapeHtml(p[0]) + '</strong></td><td>' + escapeHtml(p[1]) + '</td></tr>').join('') + '</table></div>';
  if (snap) Object.entries(AS_DIMS).forEach(([k, d]) => {
    const ms = (snap.laws || []).filter(m => m.dimension === k);
    if (!ms.length) return;
    h += '<div class="card"><strong>' + d.label + '</strong> <span class="muted" style="font-size:.78rem">' + d.q + '</span>'
      + ms.map(m => '<div style="border-top:1px solid #f4f4f5;padding:.35rem 0;font-size:.8rem">' + asModeName(m) + '<div>' + escapeHtml(m.law || '') + '</div></div>').join('') + '</div>';
  });
  box.innerHTML = h;
}
async function asIncidents() {
  const box = document.getElementById('asIncidents'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const ms = (snap.laws || []).filter(m => (m.incidents || []).length);
  box.innerHTML = '<div class="card"><table style="width:100%;font-size:.8rem;border-collapse:collapse"><tr class="muted"><th align="left">Failure mode</th><th align="left">Domain</th><th align="left">Incidents</th></tr>'
    + ms.map(m => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td>' + asModeName(m) + '</td><td>' + escapeHtml((AS_DIMS[m.dimension] || {}).label || '—')
      + '</td><td class="mono" style="font-size:.74rem">' + m.incidents.map(escapeHtml).join('<br>') + '</td></tr>').join('') + '</table>'
    + '<p class="muted" style="font-size:.75rem">' + ms.length + ' of ' + (snap.laws || []).length + ' failure modes have a recorded incident.</p></div>';
}
async function asMitigations() {
  const box = document.getElementById('asMitigations'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const ok = s => s === 'pass' ? asChip('holds', '#047857', '#ecfdf5') : asChip(s || 'unknown', '#b91c1c', '#fef2f2');
  const laws = snap.laws || [], held = laws.filter(m => (m.related_checks || []).some(c => c.layer === 'ratchet')).length;
  box.innerHTML = '<p class="muted" style="font-size:.82rem">' + laws.length + ' failure modes · ' + held + ' with a mitigation registered</p>' + laws.map(m => {
    const checks = (m.related_checks || []).filter(c => c.layer === 'ratchet');
    return '<details class="card" style="padding:.6rem .9rem"><summary>' + asModeName(m) + ' · ' + checks.length + ' mitigation' + (checks.length === 1 ? '' : 's')
      + ((m.ratchets_missing || []).length ? ' · <span style="color:#b91c1c">' + m.ratchets_missing.length + ' missing</span>' : '') + '</summary>'
      + (checks.length ? '<ul style="font-size:.8rem;margin:.4rem 0">' + checks.map(c => '<li>' + ok(c.status) + ' ' + escapeHtml(c.title || c.check_id) + '</li>').join('') + '</ul>'
        : '<p class="muted" style="font-size:.8rem">No mitigation registered.</p>') + '</details>';
  }).join('');
}
async function asRegressions() {
  const box = document.getElementById('asRegressions');
  const [runs, inv] = await Promise.all([fetch('/api/catalog/regression-runs').then(r => r.json()), fetch('/api/catalog/regressions').then(r => r.json())]);
  const runRow = r => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(r.mode || '?') + '</td><td>' + escapeHtml(r.source || '') + '</td><td class="mono" style="font-size:.74rem">'
    + escapeHtml((r.ran_at || '').replace('T', ' ').slice(0, 16)) + '</td><td>' + (r.tests_run ?? '—') + '</td><td>'
    + ((r.failures || 0) + (r.errors || 0) ? '<span style="color:#b91c1c">' + ((r.failures || 0) + (r.errors || 0)) + '</span>' : (r.complete === false ? '<span class="muted">incomplete</span>' : '0'))
    + '</td><td>' + (r.mode === 'full' && r.baseline != null ? r.baseline : '—') + '</td><td class="mono" style="font-size:.74rem">' + escapeHtml(r.commit || '') + '</td></tr>';
  let h = '<div class="card"><strong>Runs</strong>';
  if (!(runs.items || []).length) h += '<p class="muted" style="font-size:.8rem">No run recorded yet. Every push records its scoped run here; nightly full runs are pulled from CI.</p>';
  else h += '<table style="width:100%;font-size:.8rem;border-collapse:collapse;margin-top:.4rem"><tr class="muted"><th align="left">Mode</th><th align="left">Where</th><th align="left">When</th><th align="left">Tests</th><th align="left">Failed</th><th align="left">Baseline</th><th align="left">Commit</th></tr>'
    + runs.items.slice(0, 30).map(runRow).join('') + '</table>';
  h += '</div>';
  if (!inv.available) { box.innerHTML = h + '<div class="card"><p class="muted">' + escapeHtml(inv.hint || inv.error || 'No inventory.') + '</p></div>'; return; }
  const items = inv.items || [];
  h += '<div class="card"><div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:.5rem"><strong>Inventory</strong><span class="muted" style="font-size:.78rem">'
    + inv.files.toLocaleString() + ' files · ' + inv.tests.toLocaleString() + ' tests · ' + (inv.always_scoped || []).length + ' always on in scoped runs · '
    + items.filter(i => (i.failure_modes || []).length).length + ' name a failure mode · generated ' + escapeHtml((inv.generated_at || '').slice(0, 16).replace('T', ' ')) + '</span></div>'
    + '<input id="asRegQ" placeholder="Filter by file, description or failure mode" style="width:100%;margin:.5rem 0" />'
    + '<label style="font-size:.8rem"><input type="checkbox" id="asRegAlways"> always on in scoped runs</label> '
    + '<label style="font-size:.8rem"><input type="checkbox" id="asRegModes"> names a failure mode</label><div id="asRegTable"></div></div>';
  box.innerHTML = h;
  const draw = () => {
    const q = (document.getElementById('asRegQ').value || '').toLowerCase();
    const al = document.getElementById('asRegAlways').checked, fm = document.getElementById('asRegModes').checked;
    const rows = items.filter(i => (!al || i.always_scoped) && (!fm || (i.failure_modes || []).length)
      && (!q || (i.file + ' ' + (i.description || '') + ' ' + (i.failure_modes || []).join(' ')).toLowerCase().includes(q)));
    document.getElementById('asRegTable').innerHTML = '<p class="muted" style="font-size:.75rem">' + rows.length + ' shown' + (rows.length > 300 ? ' (first 300)' : '') + '</p>'
      + '<table style="width:100%;font-size:.78rem;border-collapse:collapse">' + rows.slice(0, 300).map(i => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td class="mono" style="font-size:.72rem;width:22rem">'
        + escapeHtml(i.file.replace(/^regression_suite\//, '')) + (i.always_scoped ? ' ' + asChip('always on', '#1d4ed8', '#eff6ff') : '') + '</td><td>' + i.tests + '</td><td>'
        + escapeHtml(i.description || '') + ((i.failure_modes || []).length ? '<div>' + i.failure_modes.map(m => asChip(m, '#7c2d12', '#fff7ed')).join(' ') + '</div>' : '') + '</td></tr>').join('') + '</table>';
  };
  ['asRegQ', 'asRegAlways', 'asRegModes'].forEach(id => { document.getElementById(id).oninput = draw; document.getElementById(id).onchange = draw; });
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
      + '<div class="muted" style="font-size:.72rem;margin-top:.2rem">' + ((i.used_by || []).length ? 'Used by ' + i.used_by.length + ': ' + i.used_by.slice(0, 4).map(u => escapeHtml(u.replace(/^regression_suite\//, ''))).join(', ') + (i.used_by.length > 4 ? ', …' : '')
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
  h += '<div class="card"><strong>Unproven applicable surface, by domain</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem">'
    + Object.entries(AS_DIMS).map(([k, d]) => { const c = asCover(laws.filter(m => m.dimension === k));
      return '<tr style="border-top:1px solid #f4f4f5"><td style="width:9rem">' + d.label + '</td><td style="width:40%">' + asBar(c.s, c.p, c.e) + '</td><td>' + c.e + ' unproven of ' + c.cells + '</td></tr>'; }).join('')
    + '</table></div>';
  if (named.length) h += '<div class="card"><strong>Named, not sealed</strong>' + named.map(m => '<div style="border-top:1px solid #f4f4f5;padding:.35rem 0;font-size:.8rem"><a href="#/laws/'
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
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">No release verdict is computed: a verdict needs a stated rule for each input, which is not defined yet.</p></div>';
}
function asIntegrations() {
  document.getElementById('asIntegrations').innerHTML = '<div class="card"><table style="width:100%;font-size:.82rem;border-collapse:collapse">'
    + '<tr class="muted"><th align="left">Category</th><th align="left">Providers</th><th align="left">Status</th><th align="left">With us</th></tr>'
    + AS_INTEGRATIONS.map(r => '<tr style="border-top:1px solid #f4f4f5;vertical-align:top"><td><strong>' + escapeHtml(r[0]) + '</strong></td><td>' + escapeHtml(r[1]) + '</td><td>'
      + asStatus(r[2]) + '</td><td class="muted">' + escapeHtml(r[3]) + '</td></tr>').join('') + '</table></div>';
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
const AS_CAPS = [
  ['Maintains persistent task state', 'State corruption, lost continuity, stale state', true],
  ['Conversational interaction', 'Turn ownership, intent drift, context loss', true],
  ['Modifies source code', 'Unauthorised mutation, architectural regression', false],
  ['Executes external actions', 'Side-effect integrity, authorisation, idempotency', true],
  ['Delegates to other agents', 'Authority propagation, delegation limits', true],
  ['Retrieves external knowledge', 'Grounding, provenance, information leakage', true],
  ['Runs asynchronously', 'Cancellation, re-attachment, orphaned execution', true],
  ['Operates autonomously', 'Goal drift, resource containment, supervision', null],
  ['Uses computer interfaces', 'Action verification, interface ambiguity', false],
  ['Operates across tenants', 'Isolation, identity and access enforcement', true],
];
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
  let h = '<div class="card"><p style="font-size:.95rem;line-height:1.55;margin:0">Conjecture is an extensible methodology, engineering knowledge library and supporting '
    + 'assurance platform for systems that combine <strong>probabilistic cognition</strong> with <strong>deterministic execution</strong>. It provides reusable architectural '
    + 'principles, engineering risk patterns, failure modes, construction anti-patterns, mitigation strategies and verification techniques across Cognition, Knowledge, '
    + 'Operations and Governance.</p><p style="font-size:.9rem;line-height:1.55">Rather than prescribing a single architecture or a universal checklist, Conjecture builds a '
    + '<strong>contextual assurance registry</strong> for each system: the risks, invariants, controls and evidence that apply to it, given its architecture, capabilities, '
    + 'operating boundaries and the evidence available. Through architectural assessment, behavioural verification, evidence-based verdicts and systematic coverage, '
    + 'engineering teams progressively harden their systems and establish justified confidence in them.</p>'
    + '<p style="font-size:1rem;font-weight:700;margin:.5rem 0 0">Correct answers are not sufficient evidence of a correct system.</p></div>';
  h += '<div class="card"><strong>What it assures</strong> <span class="muted mono" style="font-size:.8rem">AI = f(Cognition, Knowledge, Operations, Governance)</span><div style="margin-top:.6rem">'
    + asCards(Object.values(AS_DIMS).map(d => asBox(d.label, '<div class="muted" style="margin-bottom:.3rem">' + d.q + '</div>' + d.concerns.map(escapeHtml).join(' · '), d.color))) + '</div></div>';
  h += '<div class="card"><strong>The questions it answers</strong><ol style="font-size:.85rem;margin:.4rem 0 0;line-height:1.6">'
    + ['Is the system architecturally sound?', 'Are its responsibilities, authority and operating boundaries explicit and enforced?', 'Does it behave as intended, beyond producing correct answers?',
       'Do we understand how and why it fails?', 'Are failures structurally mitigated and protected against recurrence?', 'Is our assurance comprehensive across the applicable execution surfaces?',
       'Does that assurance remain valid as the system evolves?'].map(q => '<li>' + q + '</li>').join('') + '</ol></div>';
  const flow = (t, sub, c) => '<div style="border:1px solid #e4e4e7;border-radius:.6rem;padding:.6rem .8rem;text-align:center' + (c ? ';border-top:3px solid ' + c : '') + '"><div style="font-weight:700">' + t + '</div><div class="muted" style="font-size:.78rem">' + sub + '</div></div>';
  const arrow = '<div class="muted" style="text-align:center">↓</div>';
  h += '<div class="card"><strong>How it works</strong><div style="max-width:40rem;margin:.6rem auto 0;display:grid;gap:.3rem">'
    + flow('Open engineering knowledge library', 'Principles · architectural patterns · risks · failure modes · anti-patterns · mitigation patterns · assessment criteria · verification techniques', '#2563eb') + arrow
    + flow('Contextual assurance packs', 'Conversational · coding · autonomous · workflows · multi-agent · computer-use') + arrow
    + flow('System context and applicability', 'Architecture · capabilities · boundaries · risk · evidence access') + arrow
    + flow('System assurance registry', 'Applicable risks · failure modes · controls · incidents · evidence · verdicts · coverage', '#0d9488') + arrow
    + flow('Continuous assurance', 'Discover · assess · prove · adjudicate · harden. Validated discoveries enrich the open library.') + '</div></div>';
  h += '<div class="card"><strong>The reference model</strong><div style="margin-top:.6rem">' + asCards([
      asBox('1 · Architectural reference model', 'What we assure: the four domains, cross-cutting properties and governance.'),
      asBox('2 · Engineering assurance framework', 'How we establish confidence: architecture and behavioural assurance, static and dynamic techniques, the tool ecosystem.'),
      asBox('3 · Continuous assurance lifecycle', 'How we sustain it: failure modes, evidence, verdicts, hardening and coverage.')]) + '</div></div>';
  h += '<div class="card"><strong>Where it sits</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + [['Agent engineering platforms', 'Build agentic systems'], ['Agent orchestration platforms', 'Execute agentic systems'], ['Observability platforms', 'Observe agentic systems'],
       ['Evaluation platforms', 'Measure AI performance'], ['Conjecture', 'Assure the engineering integrity of agentic systems']]
      .map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="width:16rem">' + (r[0] === 'Conjecture' ? '<strong>' + r[0] + '</strong>' : r[0]) + '</td><td>' + r[1] + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:.78rem;margin:.4rem 0 0">Conjecture assesses the engineering stack; it does not replace it. Evaluation, observability, simulation, security and testing tools contribute evidence (see Integrations).</p></div>';
  h += '<div class="card"><strong>Open source</strong><p style="font-size:.85rem;margin:.3rem 0">Conjecture is open source under the MIT licence: '
    + '<a href="https://github.com/walidnegm/conjecture-behaviour-runner" target="_blank" rel="noopener">github.com/walidnegm/conjecture-behaviour-runner</a>. '
    + 'The methodology, the console and the report formats are public. The first assurance pack, <em>conversational and stateful agentic systems</em>'
    + (n ? ' (' + n + ' named failure modes)' : '') + ', comes from building a stateful conversational multi-agent platform; its failure modes are contextual, '
    + 'not universal laws. Other builders can contribute failure modes, packs and probes from coding, autonomous, computer-use and distributed systems.</p>'
    + '<p class="muted" style="font-size:.78rem;margin:0">Built: the methodology, the conversational pack, multi-turn proof, model evals, journeys, regressions, security scans, verdicts, coverage. '
    + 'Roadmap: the other packs, governance conformance, separating the library from per-system registries, the contribution schemas.</p></div>';
  document.getElementById('asAbout').innerHTML = h;
}
async function asFamilies() {
  const box = document.getElementById('asFamilies'), snap = await asSnapshot();
  if (!snap) return asNoData(box, 'No assurance snapshot yet.');
  const laws = snap.laws || [], want = window._asFamDim || '';
  const reg = await asRegistry(), famLabel = {}, famOf = {};
  (reg.categories || []).filter(c => c.kind === 'family').forEach(c => { famLabel[c.key] = c.label; });
  (reg.failure_modes || []).forEach(m => { if (m.family) famOf[m.key] = famLabel[m.family] || m.family; });
  laws.forEach(m => { if (famOf[m.registry_id]) m.failure_family = famOf[m.registry_id]; });
  let h = '<div class="card"><div class="row" style="gap:.35rem;flex-wrap:wrap"><button type="button" class="secondary asFamD" data-d="">All domains</button>'
    + Object.entries(AS_DIMS).map(([k, d]) => '<button type="button" class="secondary asFamD" data-d="' + k + '">' + d.label + '</button>').join('') + '</div></div>';
  Object.entries(AS_DIMS).forEach(([k, d]) => {
    if (want && want !== k) return;
    const fams = {};
    laws.filter(m => m.dimension === k).forEach(m => { (fams[m.failure_family || 'Unassigned'] = fams[m.failure_family || 'Unassigned'] || []).push(m); });
    Object.entries(fams).forEach(([f, ms]) => {
      const c = asCover(ms);
      h += '<div class="card" style="border-left:3px solid ' + d.color + '"><div class="row" style="justify-content:space-between"><div><strong>' + escapeHtml(f) + '</strong> <span class="muted" style="font-size:.78rem">'
        + d.label + '</span></div><span class="muted" style="font-size:.78rem">' + ms.length + ' failure mode' + (ms.length === 1 ? '' : 's') + ' · ' + asPct(c.any, c.cells) + ' surface coverage</span></div>'
        + ms.map(m => '<div style="font-size:.8rem;padding:.25rem 0;border-top:1px solid #f4f4f5"><a href="#/laws/' + encodeURIComponent(m.registry_id) + '" style="text-decoration:none;color:inherit">'
          + asModeName(m) + '</a> ' + asChip((m.context || 'no context').replace(/_/g, ' '), '#3f3f46', '#f4f4f5') + '</div>').join('') + '</div>';
    });
  });
  box.innerHTML = h;
  document.querySelectorAll('.asFamD').forEach(b => { b.onclick = () => { window._asFamDim = b.getAttribute('data-d'); asFamilies(); }; });
}
async function asPacks() {
  const [pk, reg] = await Promise.all([fetch('/api/packs').then(r => r.json()).catch(() => ({ installed: [], adopted: [] })), asRegistry()]);
  const inst = {}; (pk.installed || []).forEach(p => { inst[p.name] = p; });
  const own = (reg.failure_modes || []).filter(m => m.provenance === 'local').length;
  const key = t => t.toLowerCase().replace(/[^a-z]+/g, '_').replace(/^_|_$/g, '').replace('conversational_and_stateful_agentic_systems', 'conversational_stateful');
  let h = '<div class="card"><strong>This project</strong><p style="font-size:.82rem;margin:.3rem 0 0">Adopts: ' + ((pk.adopted || []).length ? pk.adopted.map(a => '<span class="mono">' + escapeHtml(a) + '</span>').join(', ') : 'no pack')
    + ' · its own registry: <strong>' + own + '</strong> failure mode' + (own === 1 ? '' : 's') + '. Adopt a pack with <span class="mono">packs: [name]</span> in conjecture.yaml; an entry in your own registry with the same id overrides the pack.</p></div>';
  h += AS_PACKS.map(p => {
    const i = inst[key(p[0])], status = i ? 'built' : p[1];
    return '<div class="card"><div class="row" style="justify-content:space-between"><strong>' + escapeHtml(p[0]) + '</strong>' + asStatus(status) + '</div><div class="muted" style="font-size:.8rem">' + escapeHtml(p[2]) + '</div>'
      + (i ? '<div style="font-size:.82rem;margin-top:.4rem">Installed as <span class="mono">' + escapeHtml(i.name) + '</span> · ' + i.failure_modes + ' failure modes · version ' + escapeHtml(String(i.version || '—'))
        + ((pk.adopted || []).includes(i.name) ? ' · ' + asChip('adopted', '#047857', '#ecfdf5') : '') + '</div>' : '') + '</div>';
  }).join('');
  (pk.installed || []).filter(i => !AS_PACKS.some(p => key(p[0]) === i.name)).forEach(i => {
    h += '<div class="card"><div class="row" style="justify-content:space-between"><strong>' + escapeHtml(i.title) + '</strong>' + asStatus('built') + '</div><div style="font-size:.82rem">' + i.failure_modes + ' failure modes · from ' + escapeHtml(i.installed_with) + '</div></div>';
  });
  h += '<p class="muted" style="font-size:.78rem">A proposed pack has no content yet. Packs are contextual knowledge, not universal checklists.</p>';
  document.getElementById('asPacks').innerHTML = h;
}
const AS_CAP_KEYS = {
  persistent_task_state: 'Maintains persistent task state', conversational_interaction: 'Conversational interaction', modifies_source_code: 'Modifies source code',
  executes_external_actions: 'Executes external actions', delegates_to_other_agents: 'Delegates to other agents', retrieves_external_knowledge: 'Retrieves external knowledge',
  runs_asynchronously: 'Runs asynchronously', operates_autonomously: 'Operates autonomously', uses_computer_interfaces: 'Uses computer interfaces', operates_across_tenants: 'Operates across tenants',
};
async function asContext() {
  const reg = await asRegistry(), prof = (reg && reg.profile) || {}, caps = prof.capabilities || {}, declared = Object.keys(caps).length > 0;
  const yes = v => v === true ? asChip('yes', '#047857', '#ecfdf5') : v === false ? asChip('no', '#52525b', '#f4f4f5') : asChip('not declared', '#b45309', '#fffbeb');
  const access = { white_box: 'white box', grey_box: 'grey box', black_box: 'black box' }[prof.access] || null;
  const rows = AS_CAPS.map(c => { const key = Object.keys(AS_CAP_KEYS).find(k => AS_CAP_KEYS[k] === c[0]); return [c[0], c[1], declared ? caps[key] : undefined]; });
  Object.keys(caps).filter(k => !AS_CAP_KEYS[k]).forEach(k => rows.push([k.replace(/_/g, ' '), 'Declared by the project', caps[k]]));
  document.getElementById('asContext').innerHTML = '<div class="card"><strong>Assessed system</strong> <span class="muted">' + escapeHtml((reg.systems || []).join(', ') || '—') + '</span><p style="font-size:.82rem;margin:.3rem 0">'
    + (declared ? 'Architecture: <strong>' + escapeHtml((prof.architecture || 'not declared').replace(/_/g, ' ')) + '</strong>. Access: <strong>' + (access || 'not declared') + '</strong>. Declared in conjecture.yaml (<span class="mono">profile</span>).'
      : 'No profile is declared. Add <span class="mono">profile</span> (architecture, access, capabilities, boundaries) to conjecture.yaml.') + '</p></div>'
    + '<div class="card"><strong>Capability inventory</strong> <span class="muted" style="font-size:.78rem">applicability follows capability</span><table style="width:100%;font-size:.82rem;margin-top:.4rem;border-collapse:collapse">'
    + '<tr class="muted"><th align="left">Capability</th><th align="left">Applies</th><th align="left">Assurance concerns</th></tr>'
    + rows.map(c => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(c[0]) + '</td><td>' + yes(c[2]) + '</td><td class="muted">' + escapeHtml(c[1]) + '</td></tr>').join('') + '</table></div>'
    + '<div class="card"><strong>Operating boundaries</strong>' + ((prof.boundaries || []).length ? '<ul style="font-size:.82rem;margin:.4rem 0">' + prof.boundaries.map(b => '<li>' + escapeHtml(b) + '</li>').join('') + '</ul>'
      : '<p class="muted" style="font-size:.8rem;margin:.3rem 0 0">None declared.</p>') + '</div>'
    + '<div class="card"><strong>Assessment access</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + [['White box', 'Source, configuration, internal state, traces', 'Structural and behavioural'], ['Grey box', 'APIs, configuration, tool logs, some traces', 'Partial structural and behavioural'],
       ['Black box', 'Inputs, outputs, observable effects', 'Observable behaviour only']].map(r => '<tr style="border-top:1px solid #f4f4f5"><td><strong>' + r[0] + '</strong></td><td>' + r[1] + '</td><td class="muted">' + r[2] + '</td></tr>').join('')
    + '</table><p class="muted" style="font-size:.78rem;margin:.4rem 0 0">The access level, and what it could not establish, is part of every assurance record. The three never count as equal evidence.</p></div>';
}

let _asReg = null;
async function asRegistry(force) {
  if (!_asReg || force) _asReg = await fetch('/api/registry').then(r => r.json()).catch(() => ({ available: false }));
  return _asReg;
}
const AS_SECTION_LABEL = { principle: 'Principle', constraint: 'Constraint', remediation: 'Remediation', verification: 'Verification', practice: 'Practice', governance: 'Governance' };
const AS_CTX_PARTS = [
  ['constitution', 'Engineering constitution', 'Principles, doctrine, architectural laws and non-negotiable constraints'],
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
  if (!full || !full.file) return (_asEvidence = { run: null, failed: [] });
  const d = await fetch('/api/catalog/regression-runs/' + encodeURIComponent(full.file)).then(r => r.json()).catch(() => null);
  const failed = d ? [].concat(d.failed || [], d.errored || []).map(String) : [];
  return (_asEvidence = { run: d && d.complete !== false ? full : null, failed });
}
function asRuleStatus(r, ev) {
  if (r.status !== 'enforced') return 'documented';
  if (!ev.run) return 'enforced';
  const names = (r.enforced_by || []).map(c => c.split('/').pop().replace(/\.py$/, ''));
  return names.some(n => ev.failed.some(f => f.includes(n))) ? 'failing' : 'evidenced';
}
const AS_RULE_CHIP = {
  documented: ['documented', '#52525b', '#f4f4f5'], enforced: ['enforced', '#1d4ed8', '#eff6ff'],
  evidenced: ['evidenced', '#047857', '#ecfdf5'], failing: ['check failing', '#b91c1c', '#fef2f2'],
};
async function asEngContext() {
  const box = document.getElementById('asEngContext'), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const ev = await asRuleEvidence(), rules = reg.constitution || [];
  const st = {}; rules.forEach(r => { const k = asRuleStatus(r, ev); st[k] = (st[k] || 0) + 1; });
  const ctx = (reg.sources || []).filter(x => x.kind.startsWith('engineering_context:'));
  let h = '<div class="card"><div class="row" style="gap:1.4rem;flex-wrap:wrap"><div><div class="muted" style="font-size:.75rem">Project</div><strong>' + escapeHtml(reg.project) + '</strong></div>'
    + '<div><div class="muted" style="font-size:.75rem">Rules</div><strong>' + rules.length + '</strong></div>'
    + Object.keys(AS_RULE_CHIP).map(k => '<div><div class="muted" style="font-size:.75rem">' + AS_RULE_CHIP[k][0] + '</div><strong>' + (st[k] || 0) + '</strong></div>').join('')
    + '<div><div class="muted" style="font-size:.75rem">Read from</div><strong>' + (reg.store === 'database' ? 'database (synced from Git)' : 'Git files') + '</strong></div></div>'
    + '<p class="muted" style="font-size:.78rem;margin:.5rem 0 0">' + (ev.run ? 'Evidence: the latest full regression run (' + escapeHtml((ev.run.ran_at || '').slice(0, 10)) + ').' : 'Evidence: no complete full regression run is recorded, so no rule is shown as evidenced yet.') + '</p></div>';
  const parts = (reg.context_parts && reg.context_parts.length) ? reg.context_parts : AS_CTX_PARTS.map(([key, label, description]) => ({ key, label, description }));
  h += '<div class="card"><strong>Engineering context</strong> <span class="muted" style="font-size:.78rem">parts and sources are declared in conjecture.yaml (<span class="mono">engineering_context_parts</span>, <span class="mono">engineering_context</span>)</span><div style="margin-top:.6rem">' + asCards(parts.map(pt => {
    const docs = ctx.filter(x => x.kind === 'engineering_context:' + pt.key);
    const rs = pt.rule_section ? rules.filter(r => r.section === pt.rule_section) : [];
    const page = { principle: 'constitution-principles', constraint: 'constitution-constraints', remediation: 'constitution-remediation', verification: 'constitution-verification' }[pt.rule_section];
    const body = docs.map(x => '<div class="mono" style="font-size:.74rem">' + escapeHtml(x.ref) + (x.entries ? ' · ' + x.entries + ' rules' : '') + (x.present ? '' : ' <span style="color:#b91c1c">missing</span>') + '</div>').join('')
      + (rs.length ? '<div style="font-size:.76rem">' + (page ? '<a href="#/' + page + '">' : '') + rs.length + ' constitution rule' + (rs.length === 1 ? '' : 's') + (page ? '</a>' : '') + '</div>' : '');
    return asBox(escapeHtml(pt.label || pt.key), '<div class="muted" style="margin-bottom:.35rem">' + escapeHtml(pt.description || '') + '</div>' + (body || '<div class="muted" style="font-size:.74rem">Not declared</div>'));
  }), 16) + '</div><p class="muted" style="font-size:.78rem;margin:.5rem 0 0">Sources can be AGENTS.md, CLAUDE.md, OpenSpec rules, engineering standards, custom YAML or repository policies. Relabel a part, or add your own, under <span class="mono">engineering_context_parts</span>.</p></div>';
  h += '<div class="card"><strong>Adoption models</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">'
    + [['Adopt', 'Use a reference constitution Conjecture provides'], ['Extend', 'Adopt one and add organisation-specific principles'], ['Customise', 'Modify principles and their applicability'],
       ['Import', 'Bring AGENTS.md, CLAUDE.md, OpenSpec rules or standards'], ['Author', 'Define a new constitution']].map(r => '<tr style="border-top:1px solid #f4f4f5"><td style="width:8rem"><strong>' + r[0] + '</strong></td><td>' + r[1] + '</td></tr>').join('')
    + '</table></div>';
  h += '<div class="card"><strong>Rules by section</strong><table style="width:100%;font-size:.82rem;margin-top:.4rem">' + ['principle', 'constraint', 'remediation', 'verification'].map(sec => {
    const rs = rules.filter(r => r.section === sec);
    return '<tr style="border-top:1px solid #f4f4f5"><td style="width:10rem"><a href="#/constitution-' + (sec === 'principle' ? 'principles' : sec === 'constraint' ? 'constraints' : sec) + '">' + AS_SECTION_LABEL[sec] + '</a></td><td>' + rs.length + ' rule' + (rs.length === 1 ? '' : 's') + '</td><td class="muted">'
      + Object.keys(AS_RULE_CHIP).map(k => { const n = rs.filter(r => asRuleStatus(r, ev) === k).length; return n ? n + ' ' + AS_RULE_CHIP[k][0] : ''; }).filter(Boolean).join(' · ') + '</td></tr>';
  }).join('') + '</table></div>';
  box.innerHTML = h;
}
async function asRules(section, boxId) {
  const box = document.getElementById(boxId), reg = await asRegistry();
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const ev = await asRuleEvidence(), rules = (reg.constitution || []).filter(r => r.section === section);
  if (!rules.length) return asNoData(box, 'No ' + section + ' rules in the active constitution.');
  box.innerHTML = rules.map(r => {
    const k = asRuleStatus(r, ev), c = AS_RULE_CHIP[k], dom = AS_DIMS[r.domain];
    return '<div class="card"' + (dom ? ' style="border-left:3px solid ' + dom.color + '"' : '') + '><div class="row" style="justify-content:space-between;gap:.5rem"><div><strong>' + escapeHtml(r.key.replace(/_/g, ' ')) + '</strong> <span class="muted mono" style="font-size:.74rem">v' + escapeHtml(r.version) + '</span></div><div>'
      + asChip(c[0], c[1], c[2]) + ' ' + asChip(r.enforcement, '#3f3f46', '#f4f4f5') + (dom ? ' ' + asChip(dom.label, dom.color, '#fff') : '') + '</div></div>'
      + '<p style="font-size:.86rem;margin:.4rem 0">' + escapeHtml(r.principle) + '</p>'
      + '<div class="muted" style="font-size:.76rem">Applies to: ' + (r.applicability || []).map(a => escapeHtml(a.replace(/_/g, ' '))).join(', ') + ' · Verified by: ' + (r.verification || []).map(a => escapeHtml(a.replace(/_/g, ' '))).join(', ') + '</div>'
      + ((r.enforced_by || []).length ? '<div class="mono" style="font-size:.72rem;margin-top:.3rem">' + r.enforced_by.map(escapeHtml).join('<br>') + '</div>' : '<div class="muted" style="font-size:.76rem;margin-top:.3rem">No check enforces this rule; it is documented guidance.</div>') + '</div>';
  }).join('');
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
async function asSources(force) {
  const box = document.getElementById('asSources'), reg = await asRegistry(force);
  if (!reg.available) return asNoData(box, reg.hint || 'No conjecture.yaml found.');
  const prov = {}; (reg.failure_modes || []).forEach(m => { prov[m.provenance] = (prov[m.provenance] || 0) + 1; });
  const problems = (reg.last_sync && reg.last_sync.problems) || [];
  let h = '<div class="card"><div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:.5rem"><div><strong>' + escapeHtml(reg.project) + '</strong> <span class="muted">· system ' + escapeHtml((reg.systems || []).join(', ')) + '</span><div class="muted" style="font-size:.78rem">'
    + (reg.store === 'database' ? 'Read from the database' + (reg.last_sync && reg.last_sync.at ? ', last synced ' + escapeHtml(reg.last_sync.at.replace('T', ' ').slice(0, 16)) : '') : 'Read from the Git files (no database configured)')
    + (reg.store_error ? ' · <span style="color:#b45309">' + escapeHtml(reg.store_error) + '</span>' : '') + '</div></div>'
    + (reg.store === 'database' ? '<button type="button" id="asSyncBtn">Sync from Git</button>' : '') + '</div><div id="asSyncOut" class="muted" style="font-size:.8rem;margin-top:.4rem"></div></div>';
  h += '<div class="card"><strong>Failure modes by provenance</strong><div style="font-size:.85rem;margin-top:.3rem">' + Object.entries(prov).map(([k, v]) => asChip(k === 'local' ? 'your registry' : k, '#3f3f46', '#f4f4f5') + ' ' + v).join(' &nbsp; ') + '</div>'
    + '<p class="muted" style="font-size:.78rem;margin:.4rem 0 0">A local entry with the same id as a pack entry overrides the pack and is marked as an override.</p></div>';
  h += '<div class="card"><strong>Sources</strong><table style="width:100%;font-size:.8rem;margin-top:.4rem;border-collapse:collapse"><tr class="muted"><th align="left">Kind</th><th align="left">File</th><th align="left">Entries</th><th align="left">Digest</th></tr>'
    + (reg.sources || []).map(x => '<tr style="border-top:1px solid #f4f4f5"><td>' + escapeHtml(x.kind.replace('engineering_context:', 'context · ').replace(/_/g, ' ')) + '</td><td class="mono" style="font-size:.74rem">' + escapeHtml(x.ref) + (x.present ? '' : ' <span style="color:#b91c1c">missing</span>') + '</td><td>' + (x.entries || '—') + '</td><td class="mono" style="font-size:.72rem">' + escapeHtml(x.digest || '—') + '</td></tr>').join('') + '</table></div>';
  const cats = reg.categories || [];
  h += '<div class="card"><strong>Categories</strong> <span class="muted" style="font-size:.78rem">your domains and families; derived ones come from the values in your registry</span>'
    + ['domain', 'family'].map(k => '<div style="margin-top:.5rem"><div class="muted" style="font-size:.75rem">' + (k === 'domain' ? 'Domains' : 'Families') + '</div><div style="display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.2rem">'
      + cats.filter(c => c.kind === k).map(c => asChip(c.label + (c.provenance === 'derived' ? ' · derived' : ''), '#3f3f46', '#f4f4f5')).join('') + '</div></div>').join('') + '</div>';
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

window.assuranceShow = function (v) {
  if (v === 'engineering-context') return asEngContext();
  if (v === 'constitution-principles') return asRules('principle', 'asRulesPrinciple');
  if (v === 'constitution-constraints') return asRules('constraint', 'asRulesConstraint');
  if (v === 'constitution-remediation') return asRules('remediation', 'asRulesRemediation');
  if (v === 'constitution-verification') return asRules('verification', 'asRulesVerification');
  if (v === 'constitution-history') return asHistory();
  if (v === 'registry-sources') return asSources();
  if (v === 'about') return asAbout();
  if (v === 'families') return asFamilies();
  if (v === 'packs') return asPacks();
  if (v === 'system-context') return asContext();
  if (v === 'posture') asPosture();
  else if (v && v.startsWith('domain-')) asDomain(v.slice(7));
  else if (v === 'bok-laws') asLaws();
  else if (v === 'incidents') asIncidents();
  else if (v === 'mitigations') asMitigations();
  else if (v === 'regressions') asRegressions();
  else if (v === 'fixtures') asFixtures();
  else if (v === 'residual-risk') asResidual();
  else if (v === 'release-readiness') asRelease();
  else if (v === 'integrations') asIntegrations();
};
// The console routes on load, before this script has run: route again now that these pages exist.
(function () {
  const v = (parseHash() || {}).view;
  if (!location.hash || (window.ASSURANCE_VIEWS || []).includes(v)) routeFromHash();
})();
</script>
"""
# Defined in <head>, so the router knows these pages on the very first load.
HEAD_SCRIPT = "<script>window.ASSURANCE_VIEWS = %VIEWS%;</script>"
HEAD_SCRIPT = HEAD_SCRIPT.replace("%VIEWS%", "[" + ", ".join(f"'{v}'" for v in VIEWS) + "]")


NAV_HTML = """
      <div class="side-group"><div class="side-label">Overview</div>
        <button type="button" data-view="about" data-tooltip="What Conjecture is, the open-source project, and what it assures">About Conjecture</button>
        <button type="button" data-view="posture" data-tooltip="What justified confidence we have: modes, seals, coverage, open risk">Assurance posture</button>
        <button type="button" data-view="home" data-tooltip="Surfaces × failure modes: where each law is proven">System map</button>
      </div>
      <div class="side-group"><div class="side-label">System context</div>
        <button type="button" data-view="system-context" data-tooltip="Architecture profile, capability inventory, operating boundaries, assessment access">Profile and capabilities</button>
      </div>
      <div class="side-group"><div class="side-label">Engineering context</div>
        <button type="button" data-view="engineering-context" data-tooltip="The constitution and engineering context this system is built under">Active constitution</button>
        <button type="button" data-view="constitution-principles" data-tooltip="Versioned principles, each with its checks">Principles and doctrine</button>
        <button type="button" data-view="constitution-constraints" data-tooltip="Construction rules this constitution adopts">Engineering constraints</button>
        <button type="button" data-view="constitution-remediation" data-tooltip="How defects are diagnosed and corrected here">Remediation protocol</button>
        <button type="button" data-view="constitution-verification" data-tooltip="What counts as proof here">Verification requirements</button>
        <button type="button" data-view="constitution-history" data-tooltip="Every sync from Git: rule versions and source digests">Version history</button>
      </div>
      <div class="side-group"><div class="side-label">Knowledge library</div>
        <button type="button" data-view="bok-laws" data-tooltip="Principles, and the law each failure mode breaks">Laws and invariants</button>
        <button type="button" data-view="families" data-tooltip="Generalised families above the named failure modes">Risk and failure families</button>
        <button type="button" data-view="laws" data-tooltip="Named, context-specific failure modes">Failure modes</button>
        <button type="button" data-view="program-antipattern" data-tooltip="Known construction weaknesses">Anti-patterns</button>
        <button type="button" data-view="program-laundry" data-tooltip="Deterministic overreach: meaning decided by phrase lists">Phrase laundry</button>
        <button type="button" data-view="mitigations" data-tooltip="The contracts and tests that hold each mode closed">Mitigation patterns</button>
        <button type="button" data-view="incidents" data-tooltip="Observed failures behind each mode">Incident library</button>
        <button type="button" data-view="packs" data-tooltip="Contextual collections of knowledge and probes">Assurance packs</button>
      </div>
      <div class="side-group"><div class="side-label">Assurance</div>
        <div class="muted" style="font-size:10.5px;padding:.25rem .55rem 0">Architecture assessment</div>
        <button type="button" data-view="architecture-audit" data-tooltip="Static audit of a hybrid multi-agent architecture">Architecture audit</button>
        <button type="button" data-view="domain-cognition" data-tooltip="How the system reasons">Cognition</button>
        <button type="button" data-view="domain-knowledge" data-tooltip="What the system knows: grounding, memory, hydration">Knowledge</button>
        <button type="button" data-view="domain-operations" data-tooltip="How the system performs work: execution, continuity, delivery">Operations</button>
        <button type="button" data-view="domain-governance" data-tooltip="Under what boundaries it operates: authority, supervision, access">Governance</button>
        <div class="muted" style="font-size:10.5px;padding:.4rem .55rem 0">Behavioural verification</div>
        <button type="button" data-view="seek" data-tooltip="The evidence battery: joins, ratchets, live state audit">Observe</button>
        <button type="button" data-view="candidates" data-tooltip="Author multi-turn proof from incidents">Behavioural proof</button>
        <button type="button" data-view="run" data-tooltip="Run multi-turn proof">Proof runner</button>
        <button type="button" data-view="journeys" data-tooltip="Multi-step runs through the product, step by step">Journeys</button>
        <div class="muted" style="font-size:10.5px;padding:.4rem .55rem 0">Evidence and evaluations</div>
        <button type="button" data-view="content" data-tooltip="A case file scored against a chosen model">Model and agent evals</button>
        <button type="button" data-view="regressions" data-tooltip="Scoped and full regression runs, and the test inventory">Regressions</button>
        <button type="button" data-view="fixtures" data-tooltip="What the tests and harnesses replay">Fixtures</button>
        <button type="button" data-view="security" data-tooltip="Static security scan, triaged before a fix">Security</button>
        <button type="button" data-view="techniques" data-tooltip="Static and dynamic assurance techniques">Techniques</button>
      </div>
      <div class="side-group"><div class="side-label">Continuous assurance</div>
        <button type="button" data-view="backlog" data-tooltip="Evidence-based adjudication of every finding">Verdict</button>
        <button type="button" data-view="program-purity" data-tooltip="Seal-grade scoreboards: how the system is progressively hardened">Progressive hardening</button>
        <button type="button" data-view="program-surface" data-tooltip="Where each failure mode is still unproven">Coverage</button>
        <button type="button" data-view="residual-risk" data-tooltip="What remains unproven or exposed">Residual risk</button>
        <button type="button" data-view="release-readiness" data-tooltip="Is there enough evidence to release? (roadmap)">Release readiness</button>
      </div>
      <div class="side-group"><div class="side-label">Administration</div>
        <button type="button" data-view="registry-sources" data-tooltip="conjecture.yaml, its files, provenance, categories; sync from Git">Registry sources</button>
        <button type="button" data-view="integrations" data-tooltip="Evidence providers by category">Integrations</button>
        <button type="button" data-view="admin" data-tooltip="Console configuration and storage">Configuration</button>
        <button type="button" data-view="demo">Demo</button>
        <button type="button" data-view="help">Help</button>
      </div>
"""
