(function () {
  // The session is a cookie; a request made after it ends answers 401 and the page goes to sign in.
  const _fetch = window.fetch.bind(window);
  window.fetch = function () {
    return _fetch.apply(null, arguments).then(function (r) {
      if (r.status === 401) { location.href = '/login'; }
      return r;
    });
  };
  _fetch('/api/auth/me').then(function (r) { return r.ok ? r.json() : null; }).then(function (me) {
    if (!me || !me.username) return;
    document.getElementById('signedInAs').textContent = 'Signed in as ' + me.username;
    document.getElementById('signedIn').hidden = false;
    if (me.initial_password) document.getElementById('initialPassword').hidden = false;
    window._asMe = me;
    // A decision is the signed-in person's (the server records them, whatever is typed): every
    // "Your name" field, on any screen rendered now or later, is filled with them and hidden.
    const fill = function (root) {
      const sel = 'input[placeholder="Your name"]';
      const els = root.querySelectorAll ? Array.from(root.querySelectorAll(sel)) : [];
      if (root.matches && root.matches(sel)) els.push(root);
      els.forEach(function (el) {
        if (el.dataset.me) return;
        el.dataset.me = '1'; el.value = me.username; el.readOnly = true; el.style.display = 'none';
      });
    };
    fill(document);
    new MutationObserver(function (ms) { ms.forEach(function (m) { m.addedNodes.forEach(fill); }); })
      .observe(document.body, { childList: true, subtree: true });
  }).catch(function () {});
})();
// ── Redesign 11-12 (product design language) ──
// 1. Native title= tooltips become the styled data-tooltip, including on rows rendered later.
(function () {
  function convert(root) {
    (root.querySelectorAll ? root.querySelectorAll('[title]') : []).forEach(el => {
      if (el.tagName === 'IFRAME' || el.closest('svg')) return;
      const t = el.getAttribute('title');
      if (t && !el.hasAttribute('data-tooltip')) el.setAttribute('data-tooltip', t);
      if (t && !el.hasAttribute('aria-label') && !el.textContent.trim()) el.setAttribute('aria-label', t);
      el.removeAttribute('title');
    });
  }
  // 2. Each screen's explanation folds behind one ⓘ beside its title.
  function foldLeads(root) {
    (root.querySelectorAll ? root.querySelectorAll('.view-lead:not([data-folded])') : []).forEach(lead => {
      lead.setAttribute('data-folded', '1');
      lead.classList.add('folded');
      const scope = lead.closest('.card') || lead.parentElement;
      const title = scope && scope.querySelector('.view-title');
      // One ⓘ per screen title: further explanation paragraphs of the same card join it.
      const existing = title && title.querySelector(':scope > .info-dot');
      if (existing) { existing._leads.push(lead); return; }
      const dot = document.createElement('span');
      dot.className = 'info-dot'; dot.textContent = 'i'; dot.setAttribute('role', 'button');
      dot._leads = [lead];
      dot.setAttribute('aria-label', 'What this screen is'); dot.tabIndex = 0;
      const toggle = () => { dot.classList.toggle('on'); dot._leads.forEach(l => l.classList.toggle('folded', !dot.classList.contains('on'))); };
      dot.onclick = toggle; dot.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } };
      (title || lead.parentElement).appendChild(dot);
    });
  }
  function apply(root) { convert(root); foldLeads(root); }
  document.addEventListener('DOMContentLoaded', () => {
    apply(document);
    new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.nodeType === 1) apply(n.parentElement || n); })))
      .observe(document.body, { childList: true, subtree: true });
  });
})();

// What waits for the signed-in person, announced wherever they are: the count on Review in the
// navigation (decisions in Review, and verification requests addressed to them).
(function () {
  function refresh() {
    const btn = document.querySelector('button[data-view="proposals"][data-section="review"]');
    if (!btn) return;
    const q = window._asProject ? '?project=' + encodeURIComponent(window._asProject) : '';
    fetch('/api/waiting' + q).then(function (r) { return r.ok ? r.json() : null; }).then(function (w) {
      if (!w) return;
      let b = btn.querySelector('.nav-badge');
      const n = (w.review || {}).count || 0, mine = w.for_you || 0;
      if (!n && !mine) { if (b) b.remove(); return; }
      if (!b) { b = document.createElement('span'); b.className = 'nav-badge'; b.setAttribute('data-testid', 'nav-review-count'); btn.appendChild(b); }
      b.textContent = String(n + ((w.requests || []).length || 0));
      b.dataset.tooltip = n + ' decision' + (n === 1 ? '' : 's') + ' waiting in Review' + ((w.review || {}).yours ? ' (yours to make)' : '')
        + ((w.requests || []).length ? '; ' + w.requests.length + ' verification request' + (w.requests.length === 1 ? '' : 's') + ' addressed to you' : '');
    }).catch(function () {});
  }
  window.asRefreshWaiting = refresh;
  window.addEventListener('hashchange', function () { setTimeout(refresh, 300); });
  document.addEventListener('DOMContentLoaded', refresh);
  setTimeout(refresh, 800);
  setInterval(refresh, 60000);
})();
