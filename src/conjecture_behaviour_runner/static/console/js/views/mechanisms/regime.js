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

const KIND = { check: 'Check', failure_mode: 'Failure mode', rule: 'Rule' };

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
      ${d.home ? 'This project\'s results come from its own run catalog.' : html`A project hands its results over with <span class="mono">conjecture evidence record</span>.`}</p></div>`.value;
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
    ${d.named_not_run && d.named_not_run.length ? html`<p data-testid="regime-absent"><strong>${d.named_not_run.length}</strong> tests named in the project did not run:
      ${d.named_not_run.map((/** @type {{module:string}} */ x) => html`<span class="mono">${x.module}</span> `)}</p>` : ''}
    <table class="c-table"><thead><tr class="muted"><th>Test module</th><th>Outcome</th><th>Tests</th><th>Mapped to</th></tr></thead>
      <tbody>${[...mapped, ...unmapped].map(row)}</tbody></table>
  </div>`.value;
}
