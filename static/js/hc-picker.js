/* HandyControl-inspired date, time and datetime picker.
   Native, dependency-free, locale-aware (Jalali in FA, Gregorian in EN).
   The hidden input always carries ISO Gregorian for the server. */
(function (global) {
  'use strict';

  var I = function () {
    return global.I18N || {};
  };

  function pad2(n) {
    return (n < 10 ? '0' : '') + n;
  }

  function isFa() {
    return global.I18N ? global.I18N.isFa() : document.documentElement.lang === 'fa';
  }

  function localize(value) {
    return isFa() && global.I18N ? global.I18N.faDigits(value) : String(value);
  }

  function ascii(value) {
    return global.I18N ? global.I18N.toAsciiDigits(value) : String(value);
  }

  function modeOf(field) {
    return field.getAttribute('data-picker') || 'date';
  }

  function todayState() {
    var now = new Date();
    return {
      gy: now.getFullYear(),
      gm: now.getMonth() + 1,
      gd: now.getDate(),
      h: now.getHours(),
      mi: now.getMinutes(),
      s: now.getSeconds()
    };
  }

  function cloneState(state) {
    return {
      gy: state.gy,
      gm: state.gm,
      gd: state.gd,
      h: state.h,
      mi: state.mi,
      s: state.s
    };
  }

  function parseISO(value, mode) {
    if (!value) return null;
    value = String(value).trim();
    if (mode === 'time') {
      var tm = value.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
      if (!tm) return null;
      var now = new Date();
      return {
        gy: now.getFullYear(),
        gm: now.getMonth() + 1,
        gd: now.getDate(),
        h: +tm[1],
        mi: +tm[2],
        s: +(tm[3] || 0)
      };
    }
    var match = value.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?/);
    if (!match) return null;
    return {
      gy: +match[1],
      gm: +match[2],
      gd: +match[3],
      h: +(match[4] || 0),
      mi: +(match[5] || 0),
      s: +(match[6] || 0)
    };
  }

  function toISO(state, mode) {
    if (mode === 'time') {
      return pad2(state.h) + ':' + pad2(state.mi) + ':' + pad2(state.s);
    }
    var date = state.gy + '-' + pad2(state.gm) + '-' + pad2(state.gd);
    if (mode === 'datetime') {
      return date + 'T' + pad2(state.h) + ':' + pad2(state.mi) + ':' + pad2(state.s);
    }
    return date;
  }

  function formatValue(state, mode) {
    if (!state) return '';
    var dateText;
    if (isFa()) {
      try {
        var j = global.Jalaali.toJalaali(state.gy, state.gm, state.gd);
        dateText = localize(j.jy + '/' + pad2(j.jm) + '/' + pad2(j.jd));
      } catch (e) {
        dateText = state.gy + '/' + pad2(state.gm) + '/' + pad2(state.gd);
      }
    } else {
      dateText = state.gy + '-' + pad2(state.gm) + '-' + pad2(state.gd);
    }
    if (mode === 'date') return dateText;
    var timeText = localize(pad2(state.h) + ':' + pad2(state.mi) + ':' + pad2(state.s));
    if (mode === 'time') return timeText;
    return dateText + ' ' + localize(pad2(state.h) + ':' + pad2(state.mi));
  }

  function parseTyped(text, mode) {
    text = ascii(text).trim();
    if (!text) return null;
    if (mode === 'time') {
      var tm = text.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
      if (!tm) return null;
      var now = new Date();
      return validTime({
        gy: now.getFullYear(),
        gm: now.getMonth() + 1,
        gd: now.getDate(),
        h: +tm[1],
        mi: +tm[2],
        s: +(tm[3] || 0)
      });
    }
    var parts = text.split(/\s+/);
    var datePart = parts[0].replace(/[.\-]/g, '/');
    var timePart = parts[1] || '';
    var dm = datePart.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
    if (!dm) return null;
    var y = +dm[1];
    var mo = +dm[2];
    var d = +dm[3];
    var gregorian;
    if (isFa()) {
      if (mo < 1 || mo > 12) return null;
      if (d < 1 || d > global.Jalaali.jalaaliMonthLength(y, mo)) return null;
      gregorian = global.Jalaali.toGregorian(y, mo, d);
    } else {
      if (mo < 1 || mo > 12) return null;
      var probe = new Date(y, mo - 1, d);
      if (probe.getFullYear() !== y || probe.getMonth() !== mo - 1 || probe.getDate() !== d) {
        return null;
      }
      gregorian = { gy: y, gm: mo, gd: d };
    }
    var state = {
      gy: gregorian.gy,
      gm: gregorian.gm,
      gd: gregorian.gd,
      h: 0,
      mi: 0,
      s: 0
    };
    if (mode === 'datetime' && timePart) {
      var hm = timePart.match(/^(\d{1,2}):(\d{2})(?::(\d{2}))?$/);
      if (!hm) return null;
      state.h = +hm[1];
      state.mi = +hm[2];
      state.s = +(hm[3] || 0);
    }
    return validTime(state);
  }

  function validTime(state) {
    if (state.h < 0 || state.h > 23) return null;
    if (state.mi < 0 || state.mi > 59) return null;
    if (state.s < 0 || state.s > 59) return null;
    return state;
  }

  function icon(name, cls) {
    return (
      '<svg class="icon ' + (cls || '') + '" aria-hidden="true"><use href="#i-' + name + '"/></svg>'
    );
  }

  function buildPopover(field, mode) {
    var pop = document.createElement('div');
    pop.className = 'hc-popover';
    pop.setAttribute('data-mode', mode);
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-modal', 'false');
    pop.hidden = true;

    var panels = document.createElement('div');
    panels.className = 'hc-panels';

    var calendar = document.createElement('div');
    calendar.className = 'hc-calendar-panel';
    if (mode === 'time') calendar.hidden = true;
    var prevIcon = isFa() ? 'chevron-right' : 'chevron-left';
    var nextIcon = isFa() ? 'chevron-left' : 'chevron-right';
    calendar.innerHTML =
      '<div class="hc-head">' +
      '<button type="button" class="hc-nav" data-hc-prev aria-label="' + I().t('prevMonth') + '">' +
      icon(prevIcon) +
      '</button>' +
      '<div class="hc-title" data-hc-title></div>' +
      '<button type="button" class="hc-nav" data-hc-next aria-label="' + I().t('nextMonth') + '">' +
      icon(nextIcon) +
      '</button>' +
      '</div>' +
      '<div class="hc-weekdays" data-hc-weekdays></div>' +
      '<div class="hc-grid" data-hc-grid role="grid"></div>' +
      '<div class="hc-cal-footer"><button type="button" class="hc-today-btn" data-hc-today>' +
      I().t('today') +
      '</button></div>';

    var clock = document.createElement('div');
    clock.className = 'hc-clock-panel';
    clock.innerHTML =
      '<div class="hc-clock-title">' + I().t('selectTime') + '</div>' +
      '<div class="hc-clock">' +
      stepper('h', 'hours') +
      '<span class="hc-colon">:</span>' +
      stepper('mi', 'minutes') +
      '<span class="hc-colon">:</span>' +
      stepper('s', 'seconds') +
      '</div>' +
      '<div class="hc-clock-hint">' + (isFa() ? '۲۴ ساعته' : '24-hour') + '</div>';

    if (mode === 'date') clock.hidden = true;
    panels.appendChild(calendar);
    panels.appendChild(clock);
    pop.appendChild(panels);

    var footer = document.createElement('div');
    footer.className = 'hc-footer';
    footer.innerHTML =
      '<button type="button" class="hc-btn hc-btn-text" data-hc-clear>' + I().t('clear') + '</button>' +
      '<div class="hc-footer-actions">' +
      '<button type="button" class="hc-btn" data-hc-cancel>' + I().t('cancel') + '</button>' +
      '<button type="button" class="hc-btn hc-btn-primary" data-hc-ok>' + I().t('ok') + '</button>' +
      '</div>';
    pop.appendChild(footer);
    return pop;
  }

  function stepper(unit, label) {
    return (
      '<div class="hc-stepper" data-hc-unit="' + unit + '">' +
      '<button type="button" class="hc-step-btn" data-hc-step="1" aria-label="' + label + ' +">' +
      icon('chevron-up') +
      '</button>' +
      '<input type="text" class="hc-step-input" inputmode="numeric" maxlength="2" aria-label="' + label + '">' +
      '<button type="button" class="hc-step-btn" data-hc-step="-1" aria-label="' + label + ' -">' +
      icon('chevron-down') +
      '</button>' +
      '</div>'
    );
  }

  function Picker(field) {
    this.field = field;
    this.mode = modeOf(field);
    this.visible = field.querySelector('.hc-visible');
    this.hidden = field.querySelector('[data-hc-value]');
    this.pop = null;
    this.state = null;
    this.committed = null;
    this.view = null;
    this.open = false;

    var iso = this.hidden ? this.hidden.value : '';
    this.state = parseISO(iso, this.mode);
    if (this.state) {
      this.visible.value = formatValue(this.state, this.mode);
    } else if (iso) {
      this.visible.value = iso;
    }
    this.bind();
  }

  Picker.prototype.bind = function () {
    var self = this;
    this.visible.addEventListener('focus', function () {
      if (!self.open) self.show();
    });
    this.visible.addEventListener('click', function () {
      if (!self.open) self.show();
    });
    this.visible.addEventListener('input', function () {
      var parsed = parseTyped(self.visible.value, self.mode);
      if (parsed) {
        self.visible.classList.remove('is-invalid');
        self.state = parsed;
        self.hidden.value = toISO(parsed, self.mode);
      } else {
        self.visible.classList.add('is-invalid');
      }
    });
    this.visible.addEventListener('keydown', function (event) {
      if (event.key === 'Enter') {
        event.preventDefault();
        var parsed = parseTyped(self.visible.value, self.mode);
        if (parsed) {
          self.state = parsed;
          self.apply();
          self.hide();
        } else if (self.visible.value.trim() === '') {
          self.hidden.value = '';
          self.visible.classList.remove('is-invalid');
          self.hide();
        }
      } else if (event.key === 'ArrowDown' && !self.open) {
        event.preventDefault();
        self.show();
      }
    });
    var trigger = this.field.querySelector('.hc-trigger');
    if (trigger) {
      trigger.addEventListener('click', function (event) {
        event.preventDefault();
        if (self.open) self.hide();
        else self.show();
      });
    }
  };

  Picker.prototype.ensurePopover = function () {
    if (this.pop) return;
    var self = this;
    this.pop = buildPopover(this.field, this.mode);
    document.body.appendChild(this.pop);

    this.pop.querySelector('[data-hc-prev]').addEventListener('click', function () {
      self.stepMonth(-1);
    });
    this.pop.querySelector('[data-hc-next]').addEventListener('click', function () {
      self.stepMonth(1);
    });
    this.pop.querySelector('[data-hc-today]').addEventListener('click', function () {
      var now = todayState();
      if (self.mode === 'time') {
        self.state = now;
      } else {
        self.state.gy = now.gy;
        self.state.gm = now.gm;
        self.state.gd = now.gd;
        if (self.mode === 'datetime') {
          self.state.h = now.h;
          self.state.mi = now.mi;
          self.state.s = now.s;
        }
      }
      self.syncView();
      self.render();
    });
    this.pop.querySelector('[data-hc-clear]').addEventListener('click', function () {
      self.state = todayState();
      self.hidden.value = '';
      self.visible.value = '';
      self.visible.classList.remove('is-invalid');
      self.dispatchChange();
      self.hide();
    });
    this.pop.querySelector('[data-hc-cancel]').addEventListener('click', function () {
      self.cancel();
    });
    this.pop.querySelector('[data-hc-ok]').addEventListener('click', function () {
      self.apply();
      self.hide();
    });

    this.pop.querySelectorAll('[data-hc-unit]').forEach(function (unitEl) {
      var unit = unitEl.getAttribute('data-hc-unit');
      var input = unitEl.querySelector('input');
      var step = unitEl.querySelector('[data-hc-step="1"]');
      var down = unitEl.querySelector('[data-hc-step="-1"]');
      function bump(delta) {
        var max = unit === 'h' ? 23 : 59;
        var current = parseInt(ascii(input.value), 10);
        if (isNaN(current)) current = 0;
        current = (current + delta + (max + 1)) % (max + 1);
        input.value = localize(pad2(current));
        self.state[unit] = current;
        self.renderCalendarMeta();
      }
      step.addEventListener('click', function () {
        bump(1);
      });
      down.addEventListener('click', function () {
        bump(-1);
      });
      input.addEventListener('change', function () {
        var value = parseInt(ascii(input.value), 10);
        if (isNaN(value)) value = 0;
        value = Math.max(0, Math.min(unit === 'h' ? 23 : 59, value));
        input.value = localize(pad2(value));
        self.state[unit] = value;
      });
      input.addEventListener('keydown', function (event) {
        if (event.key === 'ArrowUp') {
          event.preventDefault();
          bump(1);
        } else if (event.key === 'ArrowDown') {
          event.preventDefault();
          bump(-1);
        }
      });
    });

    this.pop.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') {
        event.preventDefault();
        self.cancel();
      }
    });

    document.addEventListener('pointerdown', function (event) {
      if (!self.open) return;
      if (self.pop.contains(event.target) || self.field.contains(event.target)) return;
      self.cancel();
    });

    window.addEventListener('resize', function () {
      if (self.open) self.position();
    });
    window.addEventListener('scroll', function () {
      if (self.open) self.position();
    }, true);
  };

  Picker.prototype.syncView = function () {
    if (this.mode === 'time') return;
    if (isFa()) {
      var j = global.Jalaali.toJalaali(this.state.gy, this.state.gm, this.state.gd);
      this.view = { year: j.jy, month: j.jm };
    } else {
      this.view = { year: this.state.gy, month: this.state.gm };
    }
  };

  Picker.prototype.show = function () {
    this.ensurePopover();
    var iso = this.hidden.value;
    var parsed = parseISO(iso, this.mode);
    if (parsed) this.state = parsed;
    else if (!this.state) this.state = todayState();
    this.committed = cloneState(this.state);
    this.syncView();
    this.render();
    this.pop.hidden = false;
    this.open = true;
    this.field.classList.add('is-open');
    this.position();
    var selected = this.pop.querySelector('.hc-day.is-selected');
    if (selected) selected.focus({ preventScroll: true });
    else {
      var first = this.pop.querySelector('.hc-step-input');
      if (first) first.focus({ preventScroll: true });
    }
  };

  Picker.prototype.hide = function () {
    if (this.pop) this.pop.hidden = true;
    this.open = false;
    this.field.classList.remove('is-open');
  };

  Picker.prototype.cancel = function () {
    var iso = this.hidden.value;
    var parsed = parseISO(iso, this.mode);
    if (parsed) {
      this.state = parsed;
      this.visible.value = formatValue(parsed, this.mode);
      this.visible.classList.remove('is-invalid');
    } else {
      this.state = todayState();
      this.visible.value = '';
      this.visible.classList.remove('is-invalid');
    }
    this.hide();
  };

  Picker.prototype.apply = function () {
    if (!this.state) this.state = todayState();
    this.hidden.value = toISO(this.state, this.mode);
    this.visible.value = formatValue(this.state, this.mode);
    this.visible.classList.remove('is-invalid');
    this.dispatchChange();
  };

  Picker.prototype.dispatchChange = function () {
    this.hidden.dispatchEvent(new Event('change', { bubbles: true }));
    this.hidden.dispatchEvent(new CustomEvent('hc:change', { bubbles: true, detail: { value: this.hidden.value } }));
  };

  Picker.prototype.position = function () {
    if (!this.pop) return;
    var rect = this.field.getBoundingClientRect();
    var width = this.pop.offsetWidth;
    var height = this.pop.offsetHeight;
    var left = rect.left;
    if (isFa()) left = rect.right - width;
    left = Math.min(Math.max(8, left), window.innerWidth - width - 8);
    var top = rect.bottom + 6;
    if (top + height > window.innerHeight - 8) {
      top = rect.top - height - 6;
    }
    if (top < 8) top = 8;
    this.pop.style.left = left + 'px';
    this.pop.style.top = top + 'px';
  };

  Picker.prototype.stepMonth = function (delta) {
    if (!this.view) this.syncView();
    var month = this.view.month + delta;
    var year = this.view.year;
    if (month > 12) {
      month = 1;
      year += 1;
    } else if (month < 1) {
      month = 12;
      year -= 1;
    }
    this.view = { year: year, month: month };
    this.renderCalendar();
  };

  Picker.prototype.render = function () {
    if (!this.pop) return;
    if (this.mode !== 'time') {
      this.syncView();
      this.renderCalendar();
    }
    this.renderClock();
  };

  Picker.prototype.renderCalendar = function () {
    if (this.mode === 'time') return;
    var title = this.pop.querySelector('[data-hc-title]');
    var weekdays = this.pop.querySelector('[data-hc-weekdays]');
    var grid = this.pop.querySelector('[data-hc-grid]');
    var fa = isFa();
    var year = this.view.year;
    var month = this.view.month;
    var monthNames = fa ? I().monthsFa || [] : I().monthsEn || [];
    title.textContent = fa
      ? localize(year) + ' ' + monthNames[month - 1]
      : monthNames[month - 1] + ' ' + year;

    var shortDays = I().weekdaysShort || [];
    weekdays.innerHTML = shortDays
      .map(function (day) {
        return '<span>' + day + '</span>';
      })
      .join('');

    var first, daysInMonth, offset;
    if (fa) {
      daysInMonth = global.Jalaali.jalaaliMonthLength(year, month);
      first = global.Jalaali.toGregorian(year, month, 1);
    } else {
      daysInMonth = new Date(year, month, 0).getDate();
      first = { gy: year, gm: month, gd: 1 };
    }
    var firstWeekday = new Date(first.gy, first.gm - 1, first.gd).getDay();
    offset = (firstWeekday + 1) % 7;

    var now = todayState();
    var selectedJ = null;
    if (fa) {
      selectedJ = global.Jalaali.toJalaali(this.state.gy, this.state.gm, this.state.gd);
    }
    var html = '';
    for (var i = 0; i < 42; i += 1) {
      var dayNum = i - offset + 1;
      if (dayNum < 1 || dayNum > daysInMonth) {
        html += '<span class="hc-day is-outside" aria-hidden="true"></span>';
        continue;
      }
      var isSelected = fa
        ? selectedJ.jy === year && selectedJ.jm === month && selectedJ.jd === dayNum
        : this.state.gy === year && this.state.gm === month && this.state.gd === dayNum;
      var isToday = fa
        ? (function () {
            var t = global.Jalaali.toJalaali(now.gy, now.gm, now.gd);
            return t.jy === year && t.jm === month && t.jd === dayNum;
          })()
        : now.gy === year && now.gm === month && now.gd === dayNum;
      html +=
        '<button type="button" class="hc-day' +
        (isSelected ? ' is-selected' : '') +
        (isToday ? ' is-today' : '') +
        '" data-hc-day="' + dayNum + '" role="gridcell" aria-selected="' +
        (isSelected ? 'true' : 'false') +
        '">' +
        localize(dayNum) +
        '</button>';
    }
    grid.innerHTML = html;
    var self = this;
    grid.querySelectorAll('[data-hc-day]').forEach(function (button) {
      button.addEventListener('click', function () {
        var day = +button.getAttribute('data-hc-day');
        if (fa) {
          var gregorian = global.Jalaali.toGregorian(year, month, day);
          self.state.gy = gregorian.gy;
          self.state.gm = gregorian.gm;
          self.state.gd = gregorian.gd;
        } else {
          self.state.gy = year;
          self.state.gm = month;
          self.state.gd = day;
        }
        self.renderCalendar();
      });
    });
  };

  Picker.prototype.renderClock = function () {
    var self = this;
    this.pop.querySelectorAll('[data-hc-unit]').forEach(function (unitEl) {
      var unit = unitEl.getAttribute('data-hc-unit');
      var input = unitEl.querySelector('input');
      input.value = localize(pad2(self.state[unit] || 0));
    });
  };

  Picker.prototype.renderCalendarMeta = function () {
    // Handled by renderClock for time changes; calendar highlight stays.
  };

  var pickers = [];

  function initField(field) {
    if (field.getAttribute('data-hc-init') === '1') return;
    field.setAttribute('data-hc-init', '1');
    pickers.push(new Picker(field));
  }

  function initAll(root) {
    (root || document).querySelectorAll('[data-picker]').forEach(initField);
  }

  global.HCPicker = {
    initAll: initAll,
    formatValue: function (iso, mode) {
      var state = parseISO(iso, mode);
      return state ? formatValue(state, mode) : '';
    },
    parseTyped: parseTyped,
    toISO: toISO
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () {
      initAll();
    });
  } else {
    initAll();
  }
})(window);
