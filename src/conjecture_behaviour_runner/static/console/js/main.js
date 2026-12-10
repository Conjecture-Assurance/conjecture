// The console's module entry (ADR 0001, stage B). Views move here one area at a time; until the
// last one has, the classic scripts route to them through one bridge: window.ConsoleViews, which
// boot.js declares with the names of the views that live here.
import { render as regime } from './views/mechanisms/regime.js';
import { render as verdicts } from './views/evidence/verdicts.js';
import { render as campaignPosture } from './views/campaigns/posture.js';

/** @type {Record<string, () => Promise<void>>} */
const views = { verdicts, regime, 'campaign-posture': campaignPosture };

const bridge = /** @type {any} */ (window).ConsoleViews;
Object.assign(bridge.render, views);
bridge.loaded();
