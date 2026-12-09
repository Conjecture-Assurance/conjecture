// The console's module entry (ADR 0001, stage B). Views move here one area at a time; until the
// last one has, the classic scripts route to them through one bridge: window.ConsoleViews, which
// boot.js declares with the names of the views that live here.
import { render as verdicts } from './views/evidence/verdicts.js';

/** @type {Record<string, () => Promise<void>>} */
const views = { verdicts };

const bridge = /** @type {any} */ (window).ConsoleViews;
Object.assign(bridge.render, views);
bridge.loaded();
