/* 15-minute idle sign-out with a warning countdown and server keep-alive.
   The server middleware enforces the same limit; this script mirrors it in
   the browser so the owner is warned before the session is flushed. */
(function () {
  'use strict';

  var body = document.body;
  if (!body || !body.classList.contains('dashboard-body')) return;
  var timeout = parseInt(body.getAttribute('data-idle-timeout'), 10);
  if (!timeout || timeout < 30) return;

  var WARNING = Math.min(60, Math.max(20, Math.floor(timeout / 5)));
  var lastActivity = Date.now();
  var warned = false;
  var dialog = null;
  var countdownNode = null;
  var timerId = null;

  function I() {
    return window.I18N || { t: function (key) { return key; }, localizeDigits: String };
  }

  function t(key, vars) {
    return I().t ? I().t(key, vars) : key;
  }

  function digits(value) {
    return I().localizeDigits ? I().localizeDigits(value) : String(value);
  }

  function csrfToken() {
    var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
  }

  function ping() {
    if (!window.fetch) return;
    try {
      fetch(window.location.href, {
        method: 'HEAD',
        credentials: 'same-origin',
        cache: 'no-store'
      });
    } catch (e) {
      /* keep-alive is best effort */
    }
  }

  function signOut() {
    var form = document.createElement('form');
    form.method = 'post';
    form.action = '/accounts/logout/';
    var token = document.createElement('input');
    token.type = 'hidden';
    token.name = 'csrfmiddlewaretoken';
    token.value = csrfToken();
    form.appendChild(token);
    document.body.appendChild(form);
    form.submit();
  }

  function buildDialog() {
    dialog = document.createElement('div');
    dialog.className = 'idle-backdrop';
    dialog.hidden = true;
    dialog.innerHTML =
      '<div class="idle-dialog" role="alertdialog" aria-modal="true" aria-labelledby="idle-title" aria-describedby="idle-text">' +
      '<div class="idle-icon"><svg class="icon icon-lg" aria-hidden="true"><use href="#i-clock"/></svg></div>' +
      '<h2 id="idle-title">' + t('signoutWarning') + '</h2>' +
      '<p id="idle-text" data-idle-text></p>' +
      '<div class="idle-actions">' +
      '<button type="button" class="btn btn-primary" data-idle-stay>' + t('staySignedIn') + '</button>' +
      '<button type="button" class="btn btn-ghost" data-idle-out>' + t('signoutNow') + '</button>' +
      '</div></div>';
    document.body.appendChild(dialog);
    countdownNode = dialog.querySelector('[data-idle-text]');

    dialog.querySelector('[data-idle-stay]').addEventListener('click', function () {
      lastActivity = Date.now();
      warned = false;
      dialog.hidden = true;
      ping();
    });
    dialog.querySelector('[data-idle-out]').addEventListener('click', signOut);
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && !dialog.hidden) {
        lastActivity = Date.now();
        warned = false;
        dialog.hidden = true;
        ping();
      }
    });
  }

  function showWarning(remaining) {
    if (!dialog) buildDialog();
    warned = true;
    dialog.hidden = false;
    countdownNode.textContent = t('signoutCountdown', { seconds: digits(Math.max(0, Math.ceil(remaining))) });
    var stay = dialog.querySelector('[data-idle-stay]');
    if (stay) stay.focus();
  }

  function tick() {
    var elapsed = (Date.now() - lastActivity) / 1000;
    var remaining = timeout - elapsed;
    if (remaining <= 0) {
      window.clearInterval(timerId);
      signOut();
      return;
    }
    if (remaining <= WARNING) {
      if (!warned) showWarning(remaining);
      else if (countdownNode) {
        countdownNode.textContent = t('signoutCountdown', { seconds: digits(Math.ceil(remaining)) });
      }
    } else if (warned) {
      warned = false;
      if (dialog) dialog.hidden = true;
    }
  }

  function activity() {
    if (warned) return;
    lastActivity = Date.now();
  }

  ['pointerdown', 'keydown', 'wheel', 'touchstart', 'focusin'].forEach(function (eventName) {
    document.addEventListener(eventName, activity, { passive: true });
  });

  // Refresh the server-side timestamp while the tab stays active, so a long
  // read does not invalidate the session behind the browser's back.
  window.setInterval(function () {
    if (document.hidden) return;
    var elapsed = (Date.now() - lastActivity) / 1000;
    if (elapsed < 120) ping();
  }, 240000);

  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) {
      var elapsed = (Date.now() - lastActivity) / 1000;
      if (elapsed <= timeout) lastActivity = Date.now();
    }
  });

  timerId = window.setInterval(tick, 1000);
  tick();
})();
