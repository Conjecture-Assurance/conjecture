// Evidence → Verdicts: the dispositions a verdict can take and every verdict recorded.
import { getJson } from '../../lib/api.js';
import { humanize, when } from '../../lib/format.js';
import { html } from '../../lib/html.js';

/**
 * @typedef {{ subject_type?: string, subject_key?: string, disposition?: string, note?: string,
 *             decided_by?: string, proposed_by?: string, at?: string }} Verdict
 */

/** @param {Verdict} v */
function row(v) {
  return html`<tr>
    <td>${humanize(v.subject_type)} · <span class="mono">${v.subject_key || ''}</span>${v.note ? html`<div class="muted">${v.note}</div>` : ''}</td>
    <td>${humanize(v.disposition)}</td>
    <td>${v.decided_by || ''}${v.proposed_by ? html` <span class="muted">(proposed by ${v.proposed_by})</span>` : ''}</td>
    <td class="muted">${when(v.at)}</td></tr>`;
}

/** @returns {Promise<void>} */
export async function render() {
  const box = /** @type {HTMLElement} */ (document.getElementById('asVerdicts'));
  let d;
  try {
    d = await getJson('/api/verdicts');
  } catch (e) {
    box.innerHTML = html`<div class="card"><p class="muted">The verdict record could not be read.</p></div>`.value;
    return;
  }
  /** @type {Record<string, string>} */
  const disp = d.dispositions || {};
  /** @type {Verdict[]} */
  const items = d.items || [];
  box.innerHTML = html`<div class="card" data-testid="verdicts">
    <div class="muted c-caption">A verdict is one of four dispositions:</div>
    ${Object.entries(disp).map(([k, v]) => html`<div class="c-definition"><strong>${humanize(k)}</strong> <span class="muted">${v}</span></div>`)}
    <div class="c-divided">${items.length
      ? html`<table class="c-table"><thead><tr class="muted"><th>Subject</th><th>Disposition</th><th>Decided by</th><th>When</th></tr></thead>
          <tbody>${items.map(row)}</tbody></table>`
      : html`<p class="muted c-empty">No verdict recorded yet. Record one in the <a href="#/ladder">Assurance ladder</a> (its Verdict column, one row per failure mode), or accept a verdict proposal in <a href="#/proposals">Review</a>.</p>`}
    </div></div>`.value;
}
