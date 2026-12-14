/* Global clock/calendar bar, localized with Intl and a Jalaali fallback. */
(function () {
  'use strict';

  function two(n) {
    return (n < 10 ? '0' : '') + n;
  }

  function dateLabel(now) {
    var lang = window.I18N && window.I18N.isFa() ? 'fa' : 'en';
    var gy = now.getFullYear();
    var gm = now.getMonth() + 1;
    var gd = now.getDate();

    if (lang === 'fa') {
      var parts = null;
      try {
        var fmt = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit',
          numberingSystem: 'latn'
        });
        parts = fmt.formatToParts(now);
      } catch (e) {
        parts = null;
      }
      var y, m, d;
      if (parts) {
        parts.forEach(function (part) {
          if (part.type === 'year') y = part.value;
          if (part.type === 'month') m = part.value;
          if (part.type === 'day') d = part.value;
        });
      }
      if (!y || !m || !d) {
        var j = window.Jalaali.toJalaali(gy, gm, gd);
        y = j.jy;
        m = two(j.jm);
        d = two(j.jd);
      }
      var weekday = window.I18N.weekdayName(gy, gm, gd, 'long');
      return window.I18N.faDigits(y) + '/' + window.I18N.faDigits(m) + '/' +
        window.I18N.faDigits(d) + ' ' + weekday;
    }

    var shortWeekday = window.I18N.weekdayName(gy, gm, gd, 'short');
    return shortWeekday + ' ' + gy + '/' + two(gm) + '/' + two(gd);
  }

  function timeLabel(now) {
    var text = two(now.getHours()) + ':' + two(now.getMinutes()) + ':' + two(now.getSeconds());
    return window.I18N && window.I18N.isFa() ? window.I18N.faDigits(text) : text;
  }

  function tick() {
    var now = new Date();
    var dateEl = document.querySelector('[data-clock-date]');
    var timeEl = document.querySelector('[data-clock-time]');
    if (dateEl) dateEl.textContent = dateLabel(now);
    if (timeEl) timeEl.textContent = timeLabel(now);
  }

  function init() {
    if (!window.I18N) {
      return;
    }
    tick();
    setInterval(tick, 1000);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
  window.Clock = { tick: tick };
})();
