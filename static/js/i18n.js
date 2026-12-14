/* Locale data, Persian digits and shared formatting helpers. */
(function (global) {
  'use strict';

  var data = {};
  var el = document.getElementById('i18n-data');
  if (el) {
    try {
      data = JSON.parse(el.textContent);
    } catch (e) {
      data = {};
    }
  }

  var FA_DIGITS = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];

  function isFa() {
    return data.lang === 'fa' || document.documentElement.lang === 'fa';
  }

  function faDigits(value) {
    return String(value == null ? '' : value).replace(/[0-9]/g, function (d) {
      return FA_DIGITS[+d];
    });
  }

  function toAsciiDigits(value) {
    return String(value == null ? '' : value)
      .replace(/[۰-۹]/g, function (d) {
        return String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d));
      })
      .replace(/[٠-٩]/g, function (d) {
        return String('٠١٢٣٤٥٦٧٨٩'.indexOf(d));
      });
  }

  function localizeDigits(value) {
    return isFa() ? faDigits(value) : String(value == null ? '' : value);
  }

  function t(key, vars) {
    var value = data[key] != null ? data[key] : key;
    if (vars) {
      Object.keys(vars).forEach(function (name) {
        value = value.replace(new RegExp('\\{' + name + '\\}', 'g'), String(vars[name]));
      });
    }
    return value;
  }

  function pad2(n) {
    return (n < 10 ? '0' : '') + n;
  }

  function formatDateParts(gy, gm, gd, options) {
    options = options || {};
    var lang = isFa() ? 'fa' : 'en';
    var numeric;
    if (lang === 'fa') {
      var j;
      try {
        j = global.Jalaali.toJalaali(gy, gm, gd);
      } catch (e) {
        j = { jy: gy - 621, jm: gm, jd: gd };
      }
      numeric = faDigits(j.jy) + '/' + faDigits(pad2(j.jm)) + '/' + faDigits(pad2(j.jd));
      if (options.withWeekday) {
        numeric = numeric + ' ' + weekdayName(gy, gm, gd, 'long');
      }
      return numeric;
    }
    numeric = gy + '/' + pad2(gm) + '/' + pad2(gd);
    if (options.withWeekday) {
      numeric = weekdayName(gy, gm, gd, 'short') + ' ' + numeric;
    }
    return numeric;
  }

  function weekdayName(gy, gm, gd, style) {
    var date = new Date(gy, gm - 1, gd, 12, 0, 0);
    var key = style === 'long' ? 'weekdays' : 'weekdaysShort';
    // JS Sunday = 0; the configured lists start on Saturday.
    var index = (date.getDay() + 1) % 7;
    var list = data[key] || [];
    return list[index] || date.toDateString();
  }

  function monthName(jm, calendar) {
    if (calendar === 'fa') {
      return (data.monthsFa || [])[jm - 1] || '';
    }
    return (data.monthsEn || [])[jm - 1] || '';
  }

  var SKIP_TAGS = { SCRIPT: 1, STYLE: 1, TEXTAREA: 1, INPUT: 1, SELECT: 1, OPTION: 1, CODE: 1 };

  function applyFaDigits(root) {
    if (!isFa() || !root) return;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        var parent = node.parentElement;
        if (!parent) return NodeFilter.FILTER_REJECT;
        if (SKIP_TAGS[parent.tagName]) return NodeFilter.FILTER_REJECT;
        if (parent.closest('[data-no-fa-digits], .email, .url, .ltr')) {
          return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var nodes = [];
    var current;
    while ((current = walker.nextNode())) nodes.push(current);
    nodes.forEach(function (node) {
      var converted = faDigits(node.nodeValue);
      if (converted !== node.nodeValue) node.nodeValue = converted;
    });
  }

  function init() {
    document.documentElement.setAttribute('data-lang', isFa() ? 'fa' : 'en');
    if (isFa()) applyFaDigits(document.body);
  }

  global.I18N = {
    data: data,
    isFa: isFa,
    t: t,
    faDigits: faDigits,
    toAsciiDigits: toAsciiDigits,
    localizeDigits: localizeDigits,
    formatDateParts: formatDateParts,
    weekdayName: weekdayName,
    monthName: monthName,
    applyFaDigits: applyFaDigits,
    pad2: pad2
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window);
