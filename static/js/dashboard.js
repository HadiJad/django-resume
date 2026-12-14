/* Dashboard shell interactions: off-canvas sidebar, form conveniences. */
(function () {
  'use strict';

  function initSidebar() {
    var sidebar = document.querySelector('[data-sidebar]');
    var toggle = document.querySelector('[data-sidebar-toggle]');
    var backdrop = document.querySelector('[data-sidebar-backdrop]');
    if (!sidebar || !toggle) return;

    function setOpen(open) {
      sidebar.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (backdrop) backdrop.classList.toggle('is-open', open);
      document.body.classList.toggle('sidebar-open', open);
    }

    toggle.addEventListener('click', function () {
      setOpen(!sidebar.classList.contains('is-open'));
    });
    if (backdrop) {
      backdrop.addEventListener('click', function () {
        setOpen(false);
      });
    }
    sidebar.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        if (window.innerWidth <= 1024) setOpen(false);
      });
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') setOpen(false);
    });
    window.addEventListener('resize', function () {
      if (window.innerWidth > 1024) setOpen(false);
    });
  }

  function initCharCounters() {
    document.querySelectorAll('textarea[maxlength]').forEach(function (area) {
      var counter = document.createElement('div');
      counter.className = 'help char-count';
      function update() {
        counter.textContent = area.value.length + ' / ' + area.getAttribute('maxlength');
        if (window.I18N) counter.textContent = window.I18N.faDigits(counter.textContent);
      }
      area.addEventListener('input', update);
      area.parentNode.insertBefore(counter, area.nextSibling);
      update();
    });
  }

  function initDirtyGuard() {
    var form = document.querySelector('form.record-form');
    if (!form) return;
    var dirty = false;
    form.addEventListener('input', function () {
      dirty = true;
    });
    form.addEventListener('change', function () {
      dirty = true;
    });
    form.addEventListener('submit', function () {
      dirty = false;
    });
    window.addEventListener('beforeunload', function (event) {
      if (!dirty) return;
      event.preventDefault();
      event.returnValue = '';
    });
  }

  function init() {
    initSidebar();
    initCharCounters();
    initDirtyGuard();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
