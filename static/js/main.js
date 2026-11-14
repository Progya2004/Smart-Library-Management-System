// main.js — Global JavaScript for Smart Library Management System

// ── Auto-dismiss alerts ───────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function () {

  // Auto-close alerts after 5 seconds
  document.querySelectorAll('.alert').forEach(function (alert) {
    setTimeout(function () { fadeOut(alert); }, 5000);
    var closeBtn = alert.querySelector('.alert-close');
    if (closeBtn) closeBtn.addEventListener('click', function () { fadeOut(alert); });
  });

  // ── Mobile sidebar toggle ───────────────────────────────────────────────────
  var toggleBtn = document.getElementById('sidebar-toggle');
  var sidebar   = document.getElementById('sidebar');
  var overlay   = document.getElementById('sidebar-overlay');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', function () {
      sidebar.classList.toggle('open');
      if (overlay) overlay.classList.toggle('open');
    });
  }
  if (overlay) {
    overlay.addEventListener('click', function () {
      sidebar.classList.remove('open');
      overlay.classList.remove('open');
    });
  }

  // ── Confirm dialogs for destructive actions ──────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(function (el) {
    el.addEventListener('click', function (e) {
      var msg = el.getAttribute('data-confirm') || 'Are you sure?';
      if (!confirm(msg)) e.preventDefault();
    });
  });

  // ── Confirm-submit forms (delete forms) ─────────────────────────────────────
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      var msg = form.getAttribute('data-confirm') || 'Are you sure?';
      if (!confirm(msg)) e.preventDefault();
    });
  });

  // ── Active nav link highlight ─────────────────────────────────────────────
  var currentPath = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(function (link) {
    var href = link.getAttribute('href');
    if (href && href !== '/' && currentPath.startsWith(href)) {
      link.classList.add('active');
    }
  });
});

function fadeOut(el) {
  el.style.transition = 'opacity 0.4s';
  el.style.opacity = '0';
  setTimeout(function () { el.remove(); }, 400);
}
