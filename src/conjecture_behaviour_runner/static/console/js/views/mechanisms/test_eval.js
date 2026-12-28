// Checks and risks → Test & Eval: how the project's own tests are started, whether its engine is
// running, and a Run button per check. The console starts nothing: Run files a request, and the
// engine a person started in the project's folder takes it. The checks themselves are drawn by the
// risk assessment view, which leaves a slot per check and says when it has drawn them.
import { getJson, postJson } from '../../lib/api.js';
import { when } from '../../lib/format.js';
import { html } from '../../lib/html.js';

/**
 * @typedef {{ state: string, request: string, requested: {by: string, at: string, agent?: boolean}, outcome?: string, why?: string,
 *   basis?: string, dirty?: boolean, commit?: string, record?: string, tests_run?: number, failures?: number,
 *   ended_at?: string, seconds: number, stop?: object }} Run
 * @typedef {{ entry: string | null, can_run: boolean, why: string, run: Run | null }} Check
 * @typedef {{ id: string, command: string[], seconds: number, digest: string, accepted: {by: string, at: string} | null, changed: boolean }} Entry
 * @typedef {{ available: boolean, entries: Entry[], engine: {connected: boolean, start: string}, checks: Record<string, Check>, states: Record<string, string> }} View
 */

const POLL_MS = 1500;
let timer = 0;
/** What was going on when last read, to notice a run ending. @type {Set<string>} */
let going = new Set();
/** A refusal, shown where the person pressed. @type {Record<string, string>} */
let said = {};

const project = () => /** @type {any} */ (window)._asProject || '';
/** @param {Check} c */
const live = c => !!c.run && (c.run.state === 'queued' || c.run.state === 'running');

/** Whose run it is, said when an agent asked for it. @param {Run} r */
const asker = r => (r.requested.agent ? html` · asked for by the agent ${r.requested.by}` : '');

/** @param {Run} r */
function result(r) {
  if (r.state !== 'finished') return html`${r.state === 'stopped' ? 'Stopped' : 'Could not run'}, so this check is as it was. ${r.why || ''}`;
  const n = r.tests_run || 0;
  const what = r.outcome === 'passed' ? 'Passed' : r.outcome === 'failed' ? 'Failed' : 'Showed nothing either way';
  return html`${what} · ${n} test${n === 1 ? '' : 's'}${r.failures ? html`, ${r.failures} failed` : ''}${r.outcome === 'inconclusive' ? html` · ${r.basis}` : ''}`;
}

/** @param {string} id @param {Check} c @param {View} v */
function line(id, c, v) {
  const r = c.run;
  const wrong = said[id] ? html`<span data-testid="te-said" style="color:#92400e">${said[id]}</span>` : '';
  if (live(c) && r) {
    const waits = !v.engine.connected ? 'The engine is not running. Start it again to go on.' : r.stop ? 'Stopping…' : v.states[r.state] + '…';
    return html`<span data-testid="te-state">${waits}</span><span class="muted">${asker(r)}</span> ${r.stop ? '' : html`<button type="button" class="secondary" data-te-stop="${r.request}" data-te-for="${id}">Stop</button>`} ${wrong}`;
  }
  const last = r ? html`<span data-testid="te-last" class="muted"><strong>Last run</strong> ${when(r.ended_at)} · ${result(r)}${
    r.state === 'finished' && r.dirty ? html` · <strong data-testid="te-working-copy">your working copy</strong>, with uncommitted changes, so it does not count as evidence` : ''}${
    r.state === 'finished' && !r.dirty && r.commit ? html` · commit <span class="mono">${r.commit.slice(0, 8)}</span>` : ''}${asker(r)}</span>` : '';
  // A button only where pressing it works; the card above says what is missing.
  return html`${c.can_run ? html`<button type="button" class="secondary" data-te-run="${id}" data-testid="te-run-${id}">Run</button> ` : ''}${last} ${wrong}`;
}

/** @param {View} v */
function card(v) {
  const head = html`<div class="view-title" style="font-size:14px">Test &amp; Eval</div>`;
  if (!v.entries.length) {
    return html`${head}<div class="muted" data-testid="te-undeclared">This project does not say how its tests are started, so none can be run from here. It says so under <span class="mono">test_eval</span> in <span class="mono">conjecture.yaml</span>.</div>`;
  }
  const engine = v.engine.connected
    ? html`<div data-testid="te-engine">The engine is running. Press Run on a check below.</div>`
    : html`<div data-testid="te-engine">No engine is running, so nothing can be run from here. To start it, in a terminal:<div class="mono" style="margin:.3rem 0;padding:.4rem .6rem;background:#f4f4f5;border-radius:.4rem">${v.engine.start}</div></div>`;
  const reasons = [...new Set(Object.values(v.checks).filter(c => !c.entry).map(c => c.why))];
  return html`${head}${engine}
    ${v.entries.map(e => html`<div data-testid="te-entry-${e.id}" style="border-top:1px solid #f4f4f5;margin-top:.5rem;padding-top:.5rem">
      <div><strong>${e.id}</strong> <span class="muted">stops after ${e.seconds} seconds · ${e.accepted ? 'accepted by ' + e.accepted.by + ', ' + when(e.accepted.at) : e.changed ? 'changed since it was accepted' : 'not accepted yet'}</span></div>
      <div class="mono" style="font-size:12px;overflow-wrap:anywhere">${e.command.map(a => (/[\s"']/.test(a) ? JSON.stringify(a) : a)).join(' ')}</div>
      ${e.accepted ? '' : html`<div style="margin-top:.4rem"><button type="button" data-te-accept="${e.id}" data-digest="${e.digest}">Accept this command</button>
        <span class="muted">It will run on the engine's machine, in the project's folder.</span> ${said[e.id] ? html`<span data-testid="te-said" style="color:#92400e">${said[e.id]}</span>` : ''}</div>`}
    </div>`)}
    ${reasons.filter(w => !/accepted yet/.test(w)).map(w => html`<div class="muted" style="margin-top:.4rem">${w}</div>`)}`;
}

/** @param {string} action @param {string} at @param {Record<string, string>} body */
async function send(action, at, body) {
  try {
    await postJson('/api/test-eval/' + action, { ...body, project: project() });
    delete said[at];
  } catch (e) {
    said = { ...said, [at]: e instanceof Error ? e.message : String(e) };
  }
  await draw();
}

/** Read the state and fill the slots the risk assessment view left. @returns {Promise<void>} */
async function draw() {
  clearTimeout(timer);
  const box = /** @type {HTMLElement | null} */ (document.querySelector('[data-te-card]'));
  if (!box || !box.offsetParent) return;  // the view is not on the page any more
  const of = project();
  /** @type {View} */
  let v;
  try {
    v = await getJson('/api/test-eval' + (of ? '?project=' + encodeURIComponent(of) : ''));
  } catch (e) {
    box.innerHTML = html`<p class="muted">What can be run could not be read.</p>`.value;
    timer = window.setTimeout(draw, POLL_MS * 4);
    return;
  }
  if (!box.isConnected || of !== project()) return;
  if (!v.available) { box.innerHTML = ''; return; }
  box.innerHTML = card(v).value;
  /** @type {Set<string>} */
  const now = new Set();
  document.querySelectorAll('[data-te-check]').forEach(el => {
    const id = /** @type {HTMLElement} */ (el).dataset.teCheck || '', c = v.checks[id];
    el.innerHTML = c ? line(id, c, v).value : '';
    if (c && c.run && live(c)) now.add(c.run.request);
  });
  const ended = [...going].some(r => !now.has(r));
  going = now;
  if (ended) document.dispatchEvent(new CustomEvent('conjecture:run-ended'));  // the checks' standing may have changed
  else if (v.entries.length) timer = window.setTimeout(draw, now.size ? POLL_MS : POLL_MS * 4);  // an engine may start or stop
}

/** @returns {void} */
export function start() {
  document.addEventListener('conjecture:checks-drawn', () => { void draw(); });
  document.addEventListener('click', ev => {
    const b = /** @type {HTMLButtonElement | null} */ (/** @type {HTMLElement} */ (ev.target).closest('[data-te-run],[data-te-stop],[data-te-accept]'));
    if (!b) return;
    b.disabled = true;
    const d = b.dataset;
    if (d.teRun) void send('run', d.teRun, { check: d.teRun });
    else if (d.teStop) void send('stop', d.teFor || '', { request: d.teStop });
    else if (d.teAccept) void send('accept', d.teAccept, { entry: d.teAccept, digest: d.digest || '' });
  });
  void draw();  // the checks may have been drawn before this module loaded
}
