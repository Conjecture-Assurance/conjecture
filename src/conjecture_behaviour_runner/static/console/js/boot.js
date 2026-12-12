// Loaded first, in <head>. The views the router knows on the very first load, and the values only
// the server knows (GET /api/console/bootstrap), which fill every [data-boot] slot on the page.
window.ASSURANCE_VIEWS = ['posture', 'domain-cognition', 'domain-knowledge', 'domain-operations', 'domain-governance', 'bok-laws', 'incidents', 'run-records', 'mitigations', 'regressions', 'fixtures', 'residual-risk', 'release-readiness', 'integrations', 'risk-assessment', 'about', 'families', 'packs', 'system-context', 'engineering-context', 'constitution-principles', 'constitution-constraints', 'constitution-remediation', 'constitution-verification', 'constitution-history', 'registry-sources', 'library', 'applicability', 'adopted-knowledge', 'knowledge-layers', 'findings-stages', 'investigations', 'coverage-measures', 'mode', 'remediation', 'proposals', 'ladder', 'modes-by-type', 'agent-access', 'conjecture-agents', 'skills', 'method', 'vocabulary', 'projects', 'system-map', 'surface-map', 'verification-coverage', 'surface-coverage', 'programs', 'assurance-gaps', 'anti-patterns', 'controls', 'verification', 'project-file', 'project-schema', 'journey-setup', 'plan', 'risks', 'failure-modes', 'campaigns', 'system-under-assurance', 'verdicts', 'knowledge-readiness', 'mechanisms', 'test-assets', 'providers', 'evidence-records', 'evidence-artifacts', 'evidence-quality', 'regime', 'baseline', 'campaign-posture', 'assurance-domains', 'system-archetypes', 'capabilities'];
window.CONSOLE_BOOT = {};
// Stage B bridge (ADR 0001): the views that have moved to ES modules (js/main.js registers them).
// Modules run after the classic scripts, so a view named here waits for them. Removed when the
// last view has moved.
window.ConsoleViews = (function () {
  let loaded;
  const ready = new Promise(function (resolve) { loaded = resolve; });
  return { names: ['verdicts', 'regime'], render: {}, ready: ready, loaded: loaded };
})();
window.bootValue = function (key) {
  const v = window.CONSOLE_BOOT[key];
  return v === undefined || v === null ? '' : String(v);
};
window.consoleBooted = fetch('/api/console/bootstrap', { credentials: 'same-origin' })
  .then(function (r) { return r.ok ? r.json() : {}; })
  .catch(function () { return {}; })
  .then(function (b) {
    Object.assign(window.CONSOLE_BOOT, b);
    window._sessionAgentLabel = b.session_agent_label;
    const fill = function () {
      document.querySelectorAll('[data-boot]').forEach(function (el) { el.textContent = window.bootValue(el.dataset.boot); });
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fill); else fill();
    return window.CONSOLE_BOOT;
  });
