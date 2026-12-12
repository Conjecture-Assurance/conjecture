// Assurance Mechanisms → Your regime: the system's own tests in Conjecture's terms. Every test
// module of the latest recorded run, its outcome, and what it is mapped to. Read only: a mapping is
// changed by a proposal, never here.
import { getJson } from '../../lib/api.js';
import { humanize, when } from '../../lib/format.js';
import { html } from '../../lib/html.js';

/**
 * @typedef {{ kind: string, id?: string, name?: string, lens?: string, ref?: string }} Mapping
 * @typedef {{ module: string, state: string, tests: number, mapped_to: Mapping[] }} Module
 */

const KIND = { check: 'Check', failure_mode: 'Failure mode', rule: 'Rule', knowledge: 'Knowledge' };

/** @param {Mapping} m */
function mapping(m) {
  const href = m.kind === 'failure_mode' ? '#/mode/' + encodeURIComponent(m.id || '') : m.kind === 'rule' ? '#/engineering-context' : '#/risk-assessment';
  return html`<div><span class="muted">${/** @type {Record<string,string>} */ (KIND)[m.kind] || humanize(m.kind)}</span> <a href="${href}">${m.name || m.id || ''}</a></div>`;
}

/** @param {Module} m */
function row(m) {
  return html`<tr data-mapped="${m.mapped_to.length ? 'yes' : 'no'}">
    <td class="mono">${m.module}</td>
    <td>${humanize(m.state)}</td>
    <td class="muted">${m.tests}</td>
    <td>${m.mapped_to.length ? m.mapped_to.map(mapping) : html`<span class="muted">Mapped to nothing</span>`}</td></tr>`;
}

/**
 * Declared verification against executed verification: every test the project names as proving
 * something, and whether the latest run executed it. The gap is the point: a project can declare a
 * test as proof that its runs never execute.
 * @param {any} ex
 */
function execution(ex) {
  if (!ex || !ex.declared) return '';
  const gaps = /** @type {Array<{ref:string,state:string,basis:string,declared_by:Array<{kind:string,id:string}>}>} */ (ex.not_executed_refs || []);
  const label = /** @type {Record<string,string>} */ ({ not_executed: 'Not executed', skipped: 'Skipped', cannot_tell: 'Cannot tell' });
  return html`<div data-testid="regime-execution" style="margin:.5rem 0">
    <p><strong>${ex.executed} of ${ex.declared}</strong> tests the project declares as verification were executed in ${ex.run || 'the latest run'}${
      ex.not_executed ? html` · <strong data-testid="regime-not-executed">${ex.not_executed}</strong> were not executed` : ''}${
      ex.skipped ? html` · ${ex.skipped} only skipped` : ''}${ex.cannot_tell ? html` · ${ex.cannot_tell} the run record cannot answer` : ''}.</p>
    ${gaps.length ? html`<details><summary class="muted">What is declared and not executed (${gaps.length})</summary>
      <table class="c-table"><thead><tr class="muted"><th>Declared test</th><th>State</th><th>Why</th><th>Declared as proof of</th></tr></thead><tbody>
      ${gaps.map(g => html`<tr><td class="mono">${g.ref}</td><td>${label[g.state] || humanize(g.state)}</td><td class="muted">${g.basis}</td>
        <td>${g.declared_by.map(b => html`<div><span class="muted">${/** @type {Record<string,string>} */ (KIND)[b.kind] || humanize(b.kind)}</span> ${b.id}</div>`)}</td></tr>`)}
      </tbody></table></details>` : ''}
  </div>`;
}

/** @returns {Promise<void>} */
export async function render() {
  const box = /** @type {HTMLElement} */ (document.getElementById('asRegime'));
  const project = /** @type {any} */ (window)._asProject || '';
  let d;
  try {
    d = await getJson('/api/regime' + (project ? '?project=' + encodeURIComponent(project) : ''));
  } catch (e) {
    box.innerHTML = html`<div class="card"><p class="muted">The regime could not be read.</p></div>`.value;
    return;
  }
  if (!d.available) {
    box.innerHTML = html`<div class="card" data-testid="regime"><p class="muted c-empty">No regime to show: ${d.reason || 'nothing is recorded'}.
      ${d.home ? 'This project\'s results come from its own run catalog.' : html`A project hands its results over with <span class="mono">conjecture evidence record</span>.`}</p>
      ${execution(d.execution)}</div>`.value;
    return;
  }
  const c = d.counts, r = d.run || {};
  /** @type {Module[]} */
  const mods = d.modules || [];
  const unmapped = mods.filter(m => !m.mapped_to.length), mapped = mods.filter(m => m.mapped_to.length);
  box.innerHTML = html`<div class="card" data-testid="regime">
    <div class="muted c-caption">From ${r.name || 'the latest run'} · ${when(r.ran_at)}${r.commit ? html` · <span class="mono">${String(r.commit).slice(0, 10)}</span>` : ''}</div>
    <p data-testid="regime-counts"><strong>${c.mapped} of ${c.modules}</strong> test modules are mapped to a check, failure mode or rule
      (${c.tests_mapped} of ${c.tests} tests). ${c.unmapped} are mapped to nothing.</p>
    <p class="muted">A module mapped to nothing tests something Conjecture does not name yet, or something that is not about assurance.
      An agent can propose a mapping for it (<span class="mono">test_regime</span>); a person decides in the Review inbox.</p>
    ${execution(d.execution)}
    ${d.named_not_run && d.named_not_run.length ? html`<p data-testid="regime-absent"><strong>${d.named_not_run.length}</strong> tests named in the project did not run:
      ${d.named_not_run.map((/** @type {{module:string}} */ x) => html`<span class="mono">${x.module}</span> `)}</p>` : ''}
    <table class="c-table"><thead><tr class="muted"><th>Test module</th><th>Outcome</th><th>Tests</th><th>Mapped to</th></tr></thead>
      <tbody>${[...mapped, ...unmapped].map(row)}</tbody></table>
  </div>`.value;
}
