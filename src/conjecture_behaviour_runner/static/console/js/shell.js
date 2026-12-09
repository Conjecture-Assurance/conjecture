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
