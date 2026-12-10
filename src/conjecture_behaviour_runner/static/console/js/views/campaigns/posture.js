// Campaigns → Posture: the selected campaign's posture. The same evaluator as the standing posture,
// read through the campaign's confirmed plan: its scope, its knowledge selection and its policy
// (docs/console-assurance-lifecycle.md §3). Beside it, the standing posture, so a campaign with its
// own targets and one with the system's are told apart; below, each execution against the one
// before. Read only: a campaign is edited, confirmed and executed in Campaigns.
import { getJson } from '../../lib/api.js';
import { when } from '../../lib/format.js';
import { html } from '../../lib/html.js';

/**
 * @typedef {{ established?: number, failed?: number, unproven?: number }} Assurance
 * @typedef {{ required?: number, eligible?: number, outstanding?: number }} Evidence
 * @typedef {{ before?: any, after?: any }} Pair
 */

const RIGOR = { strict: 'Strict', standard: 'Standard', routine: 'Routine' };
/** @param {string | null | undefined} c */
const commit = c => c ? html`<span class="mono">${c.slice(0, 7)}</span>` : html`<span class="muted">no commit recorded</span>`;
/** @param {number | null | undefined} n @param {number | null | undefined} d */
const pct = (n, d) => d ? Math.round(100 * (n || 0) / d) + '%' : '—';
/** @param {unknown} v */
const none = v => v === null || v === undefined;
/** @param {unknown[] | undefined} xs */
const n = xs => (xs || []).length;

/** @param {string} label @param {unknown} value @param {string} testid @param {string} [tone] */
function figure(label, value, testid, tone) {
  return html`<div data-testid="${testid}"><div class="muted c-caption">${label}</div><div class="c-figure${tone ? ' c-' + tone : ''}">${value ?? '—'}</div></div>`;
}

/** The selected campaign: chosen in Campaigns, kept per project. */
function selected() {
  const w = /** @type {any} */ (window), project = w._asProject || '';
  if (!none(w._asCampaign)) return String(w._asCampaign);
  return localStorage.getItem('conjecture.campaign' + (project ? ':' + project : '')) || '';
}

/** @param {any} c @param {any} d */
function identity(c, d) {
  const v = (c.plan_versions || []).slice(-1)[0], base = v && v.baseline ? 'Baseline v' + v.baseline.version : 'no baseline recorded';
  const plan = c.plan_confirmed ? 'Plan v' + c.plan_version + ' confirmed by ' + c.plan_confirmed.by : 'Plan v' + c.plan_version + ' not confirmed';
  return html`${plan} · ${base} · target commit ${commit(d.target_revision)} · ${RIGOR[/** @type {'strict'} */ ((c.policy || {}).rigor)] || 'policy not set'} policy`;
}

/** @param {any} c @param {any} d */
function current(c, d) {
  const ob = d.obligations || {}, /** @type {Assurance} */ a = ob.assurance || {}, /** @type {Evidence} */ e = ob.evidence || {};
  const acc = c.acceptance || {}, failing = n(ob.failing_checks);
  const est = ob.included ? Math.round(100 * (a.established || 0) / ob.included) : null;
  const accLine = none(acc.established_min_pct) ? html`<span class="muted">No acceptance criteria stated.</span>`
    : html`Acceptance: at least ${acc.established_min_pct}% established${acc.no_failing_checks ? ' and no failing check' : ''}. Now ${none(est) ? '—' : est + '%'}${failing ? ', ' + failing + ' failing' : ''}: <strong data-testid="campaign-posture-acceptance">${(!none(est) && est >= acc.established_min_pct && !(acc.no_failing_checks && failing)) ? 'met' : 'not met'}</strong>.`;
  return html`<div class="card" data-testid="campaign-posture">
    <div class="c-row"><div><strong class="c-title">${c.name}</strong>
      <div class="muted c-caption" data-testid="campaign-posture-identity">${identity(c, d)}</div></div>
      <span class="c-chip${c.plan_confirmed ? ' c-good' : ''}">${c.plan_confirmed ? 'plan confirmed' : 'plan not confirmed'}</span></div>
    <div class="c-figures">${figure('Established', a.established || 0, 'campaign-posture-established', 'good')}${figure('Failed', a.failed || 0, 'campaign-posture-failed', a.failed ? 'bad' : '')}${figure('Unproven', a.unproven || 0, 'campaign-posture-unproven')}</div>
    <div class="muted c-caption">${e.eligible || 0} of ${e.required || 0} obligations with eligible evidence · ${e.outstanding || 0} outstanding · verification coverage ${pct(ob.covered, ob.included)} · ${failing} failing check${failing === 1 ? '' : 's'}</div>
    <div class="c-definition">${ob.included || 0} obligations included of ${ob.in_scope || 0} in scope${n(ob.left_out_by_campaign) ? html` · ${n(ob.left_out_by_campaign)} left out by this campaign` : ''}. ${accLine}</div>
    ${c.plan_confirmed ? '' : html`<div class="c-divided c-definition">Its plan is not confirmed, so this is what the plan would show now; an execution needs a confirmed plan. <a href="#/campaigns">Confirm it in Campaigns</a></div>`}
  </div>`;
}

/** @param {any} d @param {any} st */
function besideStanding(d, st) {
  const ob = d.obligations || {}, a = ob.assurance || {}, e = ob.evidence || {};
  if (!st || !st.ok) return html`<div class="card" data-testid="campaign-vs-standing"><p class="muted c-empty">The standing posture could not be read, so it is not shown beside this campaign.</p></div>`;
  const sa = st.assurance || {}, se = st.evidence || {};
  /** @type {[string, unknown, unknown][]} */
  const rows = [['Obligations required', e.required, se.required], ['Established', a.established, sa.established], ['Failed', a.failed, sa.failed], ['Unproven', a.unproven, sa.unproven]];
  const same = rows.every(r => (r[1] || 0) === (r[2] || 0));
  return html`<div class="card" data-testid="campaign-vs-standing"><strong class="c-title">Beside the standing posture</strong>
    <div class="muted c-caption">The standing posture is the whole accepted baseline under the project's policy; this campaign reads its own plan's scope and policy.${same ? ' Here the two agree.' : ''}</div>
    <table class="c-table"><thead><tr class="muted"><th></th><th>This campaign</th><th>Standing posture</th></tr></thead>
    <tbody>${rows.map(r => html`<tr><td>${r[0]}</td><td>${r[1] ?? 0}</td><td>${r[2] ?? 0}</td></tr>`)}</tbody></table>
    <div class="c-divided muted c-caption"><a href="#/posture">Standing posture</a></div></div>`;
}

/** @param {string} label @param {string[] | undefined} keys @param {string} testid */
function keysRow(label, keys, testid) {
  return html`<tr data-testid="${testid}"><td>${label}</td><td>${n(keys)}${n(keys) ? html` <span class="muted mono">${(keys || []).slice(0, 8).join(', ')}${n(keys) > 8 ? ' …' : ''}</span>` : ''}</td></tr>`;
}

/** @param {any[]} ex */
function history(ex) {
  if (!ex.length) return html`<div class="card" data-testid="campaign-posture-history"><strong class="c-title">Executions</strong>
    <p class="muted c-empty">No execution recorded yet. An execution reads the evidence on record through the confirmed plan and names the commit it ran on; the second one is compared with the first. <a href="#/campaigns">Execute in Campaigns</a></p></div>`;
  const a = ex[0], b = ex[1], cmp = a.compared;
  /** @param {any} x */
  const sys = x => (x.system || {}).commit;
  /** @type {Pair} */
  const ep = cmp ? cmp.established_pct : {};
  const before = b ? html`<div data-testid="campaign-posture-before">${figure('Before · ' + when(b.started_at), none(ep.before) ? '—' : ep.before + '%', 'campaign-posture-before-pct')}<div class="muted c-caption">commit ${commit(sys(b))} · plan v${b.plan_version}</div></div>` : '';
  const after = html`<div data-testid="campaign-posture-after">${figure((b ? 'After · ' : 'Latest · ') + when(a.started_at), none((a.posture || {}).established_pct) ? '—' : a.posture.established_pct + '%', 'campaign-posture-after-pct')}<div class="muted c-caption">commit ${commit(sys(a))} · plan v${a.plan_version}</div></div>`;
  const drift = cmp && !none(ep.before) && !none(ep.after) ? ep.after - ep.before : null;
  return html`<div class="card" data-testid="campaign-posture-history"><strong class="c-title">Executions</strong>
    <div class="muted c-caption">Share of included obligations established, each execution against the one before.</div>
    <div class="c-figures">${before}${after}${b ? figure('Change', none(drift) ? '—' : (drift > 0 ? '+' : '') + drift + ' pp', 'campaign-posture-drift', !none(drift) && drift < 0 ? 'bad' : '') : ''}</div>
    ${cmp ? html`<table class="c-table" data-testid="campaign-posture-compared"><tbody>
      ${keysRow('Newly established', cmp.newly_established, 'cmp-newly-established')}
      ${keysRow('No longer established', cmp.no_longer_established, 'cmp-no-longer-established')}
      ${keysRow('Newly failing checks', cmp.newly_failing_checks, 'cmp-newly-failing')}
      ${keysRow('Evidence no longer fresh enough', cmp.newly_stale_checks, 'cmp-newly-stale')}
      ${keysRow('Coverage gained', cmp.coverage_gained, 'cmp-coverage-gained')}
      ${keysRow('Coverage lost', cmp.coverage_lost, 'cmp-coverage-lost')}
      <tr><td>Code</td><td data-testid="cmp-code">${cmp.code_changed ? 'a different commit' : 'the same commit'}</td></tr>
      <tr><td>Plan</td><td>${cmp.plan_changed ? 'changed between them' : 'the same version'}</td></tr>
      <tr><td>Baseline</td><td>${none(cmp.baseline_changed) ? 'not recorded' : cmp.baseline_changed ? 'the declaration changed' : 'the same declaration'}</td></tr>
      <tr><td>Knowledge</td><td>${none(cmp.knowledge_changed) ? 'not recorded' : cmp.knowledge_changed ? 'packs or registries changed' : 'the same'}</td></tr>
    </tbody></table>` : html`<p class="muted c-empty">One execution: the comparison starts with the next.</p>`}
    <table class="c-table c-divided" data-testid="campaign-posture-executions"><thead><tr class="muted"><th>Executed</th><th>Plan</th><th>Commit</th><th>Established</th><th>Acceptance</th></tr></thead>
    <tbody>${ex.map(x => html`<tr><td>${when(x.started_at)}</td><td>v${x.plan_version}</td><td>${commit(sys(x))}</td><td>${none((x.posture || {}).established_pct) ? '—' : x.posture.established_pct + '%'}</td><td>${String((x.posture || {}).acceptance || 'not stated').replace('_', ' ')}</td></tr>`)}</tbody></table></div>`;
}

/** @returns {Promise<void>} */
export async function render() {
  const box = /** @type {HTMLElement} */ (document.getElementById('asCampaignPosture'));
  const project = /** @type {any} */ (window)._asProject || '', q = project ? '?project=' + encodeURIComponent(project) : '';
  const cid = selected();
  if (!cid) {
    box.innerHTML = html`<div class="card" data-testid="needs-campaign"><strong class="c-title">No campaign selected</strong>
      <p class="muted c-empty">A campaign's posture is its plan's scope and policy judged against the evidence on record. Select a campaign above, or create one in <a href="#/campaigns">Campaigns</a>.</p></div>`.value;
    return;
  }
  box.innerHTML = html`<div class="card muted c-definition" data-testid="as-reading">Reading the campaign's posture…</div>`.value;
  let d, st = null;
  try {
    [d, st] = await Promise.all([getJson('/api/campaigns/' + encodeURIComponent(cid) + q), getJson('/api/posture/standing' + q).catch(() => null)]);
  } catch (e) {
    box.innerHTML = html`<div class="card"><p class="muted c-empty">The campaign could not be read: ${e instanceof Error ? e.message : ''}</p></div>`.value;
    return;
  }
  box.innerHTML = html`${current(d.campaign, d)}${besideStanding(d, st)}${history(d.executions || [])}`.value;
}
