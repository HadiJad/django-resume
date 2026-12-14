/* Small UI behaviours: mobile nav, menus, toasts, upload previews, confirmations. */
(function () {
  'use strict';

  function closeMenus(except) {
    document.querySelectorAll('details.menu[open]').forEach(function (menu) {
      if (menu !== except) menu.removeAttribute('open');
    });
  }

  function initNav() {
    var navbar = document.querySelector('[data-navbar]');
    var toggle = document.querySelector('[data-nav-toggle]');
    if (!navbar || !toggle) return;
    toggle.addEventListener('click', function () {
      var open = navbar.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  function initMenus() {
    document.addEventListener('click', function (event) {
      var menu = event.target.closest('details.menu');
      closeMenus(menu);
    });
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') closeMenus(null);
    });
  }

  function initToasts() {
    document.querySelectorAll('.toast').forEach(function (toast) {
      var close = toast.querySelector('[data-toast-close]');
      function hide() {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(6px)';
        setTimeout(function () {
          toast.remove();
        }, 180);
      }
      if (close) close.addEventListener('click', hide);
      setTimeout(hide, 7000);
    });
  }

  function initPreviews() {
    document.querySelectorAll('input[type="file"][data-preview]').forEach(function (input) {
      var targetId = input.getAttribute('data-preview');
      var image = document.getElementById(targetId);
      input.addEventListener('change', function () {
        var file = input.files && input.files[0];
        if (!file || !image) return;
        if (!/^image\//.test(file.type)) return;
        var url = URL.createObjectURL(file);
        image.src = url;
        image.hidden = false;
        image.addEventListener('load', function () {
          URL.revokeObjectURL(url);
        }, { once: true });
      });
    });
  }

  function initConfirm() {
    document.querySelectorAll('[data-confirm]').forEach(function (form) {
      form.addEventListener('submit', function (event) {
        var message = form.getAttribute('data-confirm');
        if (message && !window.confirm(message)) {
          event.preventDefault();
        }
      });
    });
  }

  function initCopy() {
    document.querySelectorAll('[data-copy]').forEach(function (button) {
      button.addEventListener('click', function () {
        var selector = button.getAttribute('data-copy');
        var source = document.querySelector(selector);
        if (!source) return;
        var text = source.value || source.textContent;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text);
        }
        if (window.I18N) {
          button.textContent = window.I18N.t('copied');
        }
      });
    });
  }

  function init() {
    initNav();
    initMenus();
    initToasts();
    initPreviews();
    initConfirm();
    initCopy();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
