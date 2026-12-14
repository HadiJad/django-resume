/* Excel-like table filters, client-side sorting and pagination.
   The server renders the full (capped) result set; this script narrows it
   instantly without extra requests, mirroring spreadsheet filter popovers. */
(function () {
  'use strict';

  var table = document.querySelector('[data-table]');
  if (!table) return;

  var configNode = document.getElementById(table.getAttribute('data-config') || 'table-config');
  var config = {};
  if (configNode) {
    try {
      config = JSON.parse(configNode.textContent);
    } catch (e) {
      config = {};
    }
  }

  var columns = config.columns || [];
  var distinct = config.distinct || {};
  var pageSize = config.pageSize || 15;
  var tbody = table.tBodies[0];
  if (!tbody) return;

  var rows = Array.prototype.slice.call(tbody.querySelectorAll('tr[data-row]'));
  var emptyRow = tbody.querySelector('.empty-row');
  var noMatchRow = tbody.querySelector('.no-match-row');
  var countNode = document.querySelector('[data-table-count]');
  var filterCountNode = document.querySelector('[data-filter-count]');
  var paginationNode = document.querySelector('[data-pagination]');
  var clearAllButton = document.querySelector('[data-clear-all]');

  function I() {
    return window.I18N || { t: function (key) { return key; }, localizeDigits: String };
  }

  function digits(value) {
    return I().localizeDigits ? I().localizeDigits(value) : String(value);
  }

  function t(key, vars) {
    return I().t ? I().t(key, vars) : key;
  }

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  var columnByKey = {};
  columns.forEach(function (column) {
    columnByKey[column.key] = column;
  });

  var rowData = rows.map(function (tr) {
    var cells = {};
    tr.querySelectorAll('td[data-col]').forEach(function (td) {
      cells[td.getAttribute('data-col')] = {
        text: (td.textContent || '').trim(),
        value: td.getAttribute('data-value') || '',
        type: td.getAttribute('data-type') || 'text',
        node: td
      };
    });
    return { tr: tr, cells: cells };
  });

  var filters = {};
  var sortKey = null;
  var sortDir = null;
  var page = 1;
  var openUI = null;

  function allowedValues(key) {
    return (distinct[key] || []).slice();
  }

  function blankFilter(column) {
    return {
      key: column.key,
      type: column.type,
      selected: null,
      contains: '',
      operator: '',
      number: '',
      number2: '',
      from: '',
      to: ''
    };
  }

  function activeCount() {
    return Object.keys(filters).filter(function (key) {
      return filterIsActive(filters[key]);
    }).length;
  }

  function filterIsActive(filter) {
    if (!filter) return false;
    if (filter.selected !== null) return true;
    if ((filter.contains || '').trim() !== '') return true;
    if ((filter.number || '') !== '' || (filter.number2 || '') !== '') return true;
    if (filter.from || filter.to) return true;
    return false;
  }

  function asNumber(value) {
    var parsed = parseFloat(String(value).replace(/,/g, ''));
    return isNaN(parsed) ? null : parsed;
  }

  function matchNumber(value, filter) {
    var left = asNumber(value);
    var right = asNumber(filter.number);
    if (left === null || right === null) return false;
    if (filter.operator === 'between') {
      var upper = asNumber(filter.number2);
      if (upper === null) return false;
      var low = Math.min(right, upper);
      var high = Math.max(right, upper);
      return left >= low && left <= high;
    }
    switch (filter.operator) {
      case '!=':
        return left !== right;
      case '>':
        return left > right;
      case '>=':
        return left >= right;
      case '<':
        return left < right;
      case '<=':
        return left <= right;
      default:
        return left === right;
    }
  }

  function matchDate(value, filter, type) {
    if (!value) return false;
    var key = value;
    var from = filter.from;
    var to = filter.to;
    if (type === 'date') {
      key = value.slice(0, 10);
      from = from ? from.slice(0, 10) : from;
      to = to ? to.slice(0, 10) : to;
    }
    if (from && key < from) return false;
    if (to && key > to) return false;
    return true;
  }

  function matchesRow(data) {
    return Object.keys(filters).every(function (key) {
      var filter = filters[key];
      if (!filterIsActive(filter)) return true;
      var cell = data.cells[key];
      if (!cell) return false;
      if (filter.type === 'number') {
        return filter.number === '' || matchNumber(cell.value, filter);
      }
      if (filter.type === 'date' || filter.type === 'time' || filter.type === 'datetime') {
        return matchDate(cell.value, filter, filter.type);
      }
      if (filter.selected !== null && !filter.selected[cell.value]) return false;
      var needle = (filter.contains || '').trim().toLowerCase();
      if (needle) {
        var haystack = cell.text.toLowerCase();
        var other = cell.value.toLowerCase();
        if (filter.operator === 'equals') {
          if (haystack !== needle && other !== needle) return false;
        } else if (filter.operator === 'startsWith') {
          if (haystack.indexOf(needle) !== 0 && other.indexOf(needle) !== 0) return false;
        } else if (haystack.indexOf(needle) === -1 && other.indexOf(needle) === -1) {
          return false;
        }
      }
      return true;
    });
  }

  function sortValue(type, value) {
    if (type === 'number') {
      var number = asNumber(value);
      return number === null ? -Infinity : number;
    }
    return String(value == null ? '' : value).toLowerCase();
  }

  function compare(a, b) {
    var column = columnByKey[sortKey];
    var type = column ? column.type : 'text';
    var left = sortValue(type, a.cells[sortKey] ? a.cells[sortKey].value : '');
    var right = sortValue(type, b.cells[sortKey] ? b.cells[sortKey].value : '');
    var result;
    if (typeof left === 'number' && typeof right === 'number') {
      result = left - right;
    } else {
      result = String(left).localeCompare(String(right), undefined, { numeric: true, sensitivity: 'base' });
    }
    return sortDir === 'desc' ? -result : result;
  }

  function totalPages(count) {
    return Math.max(1, Math.ceil(count / pageSize));
  }

  function render() {
    var filtered = rowData.filter(matchesRow);
    if (sortKey) filtered = filtered.slice().sort(compare);

    var pages = totalPages(filtered.length);
    if (page > pages) page = pages;

    var start = (page - 1) * pageSize;
    var end = start + pageSize;

    filtered.forEach(function (data, index) {
      data.tr.hidden = index < start || index >= end;
      tbody.insertBefore(data.tr, noMatchRow || emptyRow || null);
    });

    rows.forEach(function (tr) {
      if (!filtered.some(function (data) { return data.tr === tr; })) tr.hidden = true;
    });

    if (noMatchRow) noMatchRow.hidden = filtered.length !== 0;
    if (emptyRow) emptyRow.hidden = rows.length !== 0;

    if (countNode) {
      countNode.textContent = t('showingRows', {
        shown: digits(filtered.length),
        total: digits(rows.length)
      });
    }

    var count = activeCount();
    if (filterCountNode) {
      filterCountNode.hidden = count === 0;
      filterCountNode.textContent = digits(count);
      filterCountNode.setAttribute('aria-label', t('activeFilters') + ': ' + digits(count));
    }

    renderPagination(pages, filtered.length);
    updateHeaders();
  }

  function renderPagination(pages, count) {
    if (!paginationNode) return;
    paginationNode.textContent = '';
    if (count === 0) return;

    function button(label, targetPage, options) {
      options = options || {};
      var node = document.createElement('button');
      node.type = 'button';
      node.className = 'page-btn' + (options.current ? ' is-current' : '');
      node.textContent = label;
      if (options.disabled) node.disabled = true;
      if (options.current) node.setAttribute('aria-current', 'page');
      if (!options.disabled && !options.current) {
        node.addEventListener('click', function () {
          page = targetPage;
          render();
          scrollToTop();
        });
      }
      paginationNode.appendChild(node);
      return node;
    }

    button(t('previous'), page - 1, { disabled: page <= 1 });

    var windowPages = [];
    var i;
    for (i = 1; i <= pages; i += 1) {
      if (pages <= 7 || i === 1 || i === pages || Math.abs(i - page) <= 1) {
        windowPages.push(i);
      } else if (windowPages[windowPages.length - 1] !== '…') {
        windowPages.push('…');
      }
    }
    windowPages.forEach(function (item) {
      if (item === '…') {
        var dots = document.createElement('span');
        dots.className = 'page-info';
        dots.textContent = '…';
        paginationNode.appendChild(dots);
      } else {
        button(digits(item), item, { current: item === page });
      }
    });

    button(t('next'), page + 1, { disabled: page >= pages });

    var info = document.createElement('span');
    info.className = 'page-info';
    info.textContent = t('page') + ' ' + digits(page) + ' ' + t('of') + ' ' + digits(pages);
    paginationNode.appendChild(info);
  }

  function scrollToTop() {
    var panel = table.closest('.table-panel');
    if (panel && panel.getBoundingClientRect().top < 0) {
      panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function updateHeaders() {
    table.querySelectorAll('th[data-col]').forEach(function (th) {
      var key = th.getAttribute('data-col');
      th.classList.toggle('has-filter', filterIsActive(filters[key]));
      if (sortKey === key) th.setAttribute('data-sort-dir', sortDir);
      else th.removeAttribute('data-sort-dir');
    });
  }

  function closePopover(commit) {
    if (!openUI) return;
    if (commit) readPopover(openUI);
    openUI.pop.hidden = true;
    openUI.thn.classList.remove('is-filter-open');
    var toggle = openUI.thn.querySelector('[data-filter-toggle]');
    if (toggle) toggle.setAttribute('aria-expanded', 'false');
    openUI = null;
  }

  function positionPopover(ui) {
    var rect = ui.toggle.getBoundingClientRect();
    var width = ui.pop.offsetWidth;
    var height = ui.pop.offsetHeight;
    var rtl = document.documentElement.dir === 'rtl';
    var left = rtl ? rect.right - width : rect.left;
    left = Math.min(Math.max(8, left), window.innerWidth - width - 8);
    var top = rect.bottom + 6;
    if (top + height > window.innerHeight - 8) {
      top = Math.max(8, rect.top - height - 6);
    }
    ui.pop.style.left = left + 'px';
    ui.pop.style.top = top + 'px';
  }

  function buildValueList(ui, filter) {
    var key = ui.column.key;
    var list = ui.pop.querySelector('[data-filter-values]');
    if (!list) return;
    var values = allowedValues(key);
    var search = (ui.pop.querySelector('[data-filter-search]') || {}).value || '';
    search = search.trim().toLowerCase();
    list.textContent = '';

    var visible = values.filter(function (item) {
      return !search || String(item.label).toLowerCase().indexOf(search) !== -1 || String(item.value).toLowerCase().indexOf(search) !== -1;
    });

    if (!visible.length) {
      var empty = document.createElement('div');
      empty.className = 'filter-empty';
      empty.textContent = t('noResults');
      list.appendChild(empty);
      return;
    }

    visible.forEach(function (item) {
      var label = document.createElement('label');
      label.className = 'filter-value';
      var input = document.createElement('input');
      input.type = 'checkbox';
      input.value = item.value;
      input.checked = ui.checked === null || !!ui.checked[item.value];
      input.addEventListener('change', function () {
        if (ui.checked === null) {
          ui.checked = {};
          allValues(key).forEach(function (value) {
            ui.checked[value] = true;
          });
        }
        if (input.checked) ui.checked[item.value] = true;
        else delete ui.checked[item.value];
      });
      var span = document.createElement('span');
      span.textContent = item.label || t('blank');
      label.appendChild(input);
      label.appendChild(span);
      list.appendChild(label);
    });
  }

  function allValues(key) {
    return allowedValues(key).map(function (item) {
      return item.value;
    });
  }

  function selectedFromBoxes(ui) {
    if (ui.checked === null) return null;
    return Object.keys(ui.checked);
  }

  function readPopover(ui) {
    var filter = blankFilter(ui.column);
    var type = ui.column.type;
    if (type === 'number') {
      var op = ui.pop.querySelector('[data-filter-operator]');
      var num = ui.pop.querySelector('[data-filter-number]');
      var num2 = ui.pop.querySelector('[data-filter-number-2]');
      filter.operator = op ? op.value : '=';
      filter.number = num ? num.value.trim() : '';
      filter.number2 = num2 ? num2.value.trim() : '';
    } else if (type === 'date' || type === 'time' || type === 'datetime') {
      var from = ui.pop.querySelector('[data-filter-from]');
      var to = ui.pop.querySelector('[data-filter-to]');
      filter.from = from ? from.value : '';
      filter.to = to ? to.value : '';
    } else {
      var textOp = ui.pop.querySelector('[data-filter-text-op]');
      var contains = ui.pop.querySelector('[data-filter-contains]');
      filter.operator = textOp ? textOp.value : 'contains';
      filter.contains = contains ? contains.value.trim() : '';
      var selected = selectedFromBoxes(ui);
      var everything = allValues(ui.column.key);
      var allChecked = everything.length > 0 && selected !== null && everything.every(function (value) {
        return selected.indexOf(value) !== -1;
      });
      filter.selected = allChecked && !filter.contains ? null : selected;
    }

    if (filterIsActive(filter)) filters[ui.column.key] = filter;
    else delete filters[ui.column.key];
    page = 1;
    render();
  }

  function buildPopover(ui) {
    var column = ui.column;
    var pop = ui.pop;
    pop.textContent = '';
    var type = column.type;
    var html = '<div class="filter-title">' + esc(column.label) + '</div>';

    if (type === 'number') {
      html +=
        '<div class="filter-section">' +
        '<label>' + esc(t('filter')) + '</label>' +
        '<select data-filter-operator>' +
        '<option value="=">= ' + esc(t('equals')) + '</option>' +
        '<option value="!=">≠ ' + esc(t('notEquals')) + '</option>' +
        '<option value=">">&gt; ' + esc(t('greaterThan')) + '</option>' +
        '<option value=">=">≥</option>' +
        '<option value="<">&lt; ' + esc(t('lessThan')) + '</option>' +
        '<option value="<=">≤</option>' +
        '<option value="between">' + esc(t('between')) + '</option>' +
        '</select></div>' +
        '<div class="filter-section"><label>' + esc(t('filter')) + '</label>' +
        '<input type="number" step="any" data-filter-number inputmode="decimal" dir="ltr"></div>' +
        '<div class="filter-section" data-between hidden><label>' + esc(t('to')) + '</label>' +
        '<input type="number" step="any" data-filter-number-2 inputmode="decimal" dir="ltr"></div>';
    } else if (type === 'date' || type === 'time' || type === 'datetime') {
      var mode = type === 'datetime' ? 'datetime' : type;
      html +=
        '<div class="filter-section">' +
        '<div class="range-fields">' +
        '<div class="field"><label>' + esc(t('from')) + '</label>' + pickerMarkup('from', mode) + '</div>' +
        '<div class="field"><label>' + esc(t('to')) + '</label>' + pickerMarkup('to', mode) + '</div>' +
        '</div></div>';
    } else {
      html +=
        '<div class="filter-section">' +
        '<label>' + esc(t('searchValues')) + '</label>' +
        '<input type="search" data-filter-search autocomplete="off"></div>' +
        '<div class="filter-values" data-filter-values></div>' +
        '<div class="filter-actions">' +
        '<button type="button" class="hc-btn hc-btn-text" data-filter-all>' + esc(t('selectAll')) + '</button>' +
        '<button type="button" class="hc-btn hc-btn-text" data-filter-none>' + esc(t('none')) + '</button>' +
        '</div>';
      if (type !== 'choice' && type !== 'bool') {
        html +=
          '<div class="filter-section"><label>' + esc(t('filter')) + '</label>' +
          '<select data-filter-text-op>' +
          '<option value="contains">' + esc(t('contains')) + '</option>' +
          '<option value="equals">' + esc(t('equals')) + '</option>' +
          '<option value="startsWith">' + esc(t('startsWith')) + '</option>' +
          '</select></div>' +
          '<div class="filter-section"><label>' + esc(t('contains')) + '</label>' +
          '<input type="search" data-filter-contains autocomplete="off"></div>';
      }
    }

    html +=
      '<div class="filter-actions">' +
      '<button type="button" class="hc-btn hc-btn-text" data-filter-clear>× ' + esc(t('clearFilter')) + '</button>' +
      '<button type="button" class="hc-btn hc-btn-primary" data-filter-apply>' + esc(t('apply')) + '</button>' +
      '</div>';
    pop.innerHTML = html;

    var search = pop.querySelector('[data-filter-search]');
    if (search) {
      search.addEventListener('input', function () {
        buildValueList(ui);
      });
    }
    var all = pop.querySelector('[data-filter-all]');
    if (all) {
      all.addEventListener('click', function () {
        ui.checked = null;
        pop.querySelectorAll('[data-filter-values] input[type="checkbox"]').forEach(function (box) {
          box.checked = true;
        });
      });
    }
    var none = pop.querySelector('[data-filter-none]');
    if (none) {
      none.addEventListener('click', function () {
        ui.checked = {};
        pop.querySelectorAll('[data-filter-values] input[type="checkbox"]').forEach(function (box) {
          box.checked = false;
        });
      });
    }
    var numberOperator = pop.querySelector('[data-filter-operator]');
    var betweenSection = pop.querySelector('[data-between]');
    if (numberOperator && betweenSection) {
      numberOperator.addEventListener('change', function () {
        betweenSection.hidden = numberOperator.value !== 'between';
      });
    }
    pop.querySelector('[data-filter-clear]').addEventListener('click', function () {
      clearColumn(ui.column.key);
      syncPopover(ui);
      page = 1;
      render();
      closePopover(false);
    });
    pop.querySelector('[data-filter-apply]').addEventListener('click', function () {
      closePopover(true);
    });
  }

  function pickerMarkup(name, mode) {
    var icon = mode === 'time' ? 'clock' : 'calendar';
    return (
      '<div class="hc-field" data-picker="' + mode + '">' +
      '<input type="text" class="hc-visible" autocomplete="off" aria-label="' + esc(t(mode === 'time' ? 'selectTime' : 'selectDate')) + '">' +
      '<input type="hidden" class="hc-value" data-filter-' + name + ' value="">' +
      '<button type="button" class="hc-trigger" tabindex="-1" aria-label="' + esc(t('selectDate')) + '">' +
      '<svg class="icon icon-sm" aria-hidden="true"><use href="#i-' + icon + '"/></svg>' +
      '</button></div>'
    );
  }

  function syncPopover(ui) {
    var filter = filters[ui.column.key] || blankFilter(ui.column);
    var type = ui.column.type;
    if (type === 'number') {
      var op = ui.pop.querySelector('[data-filter-operator]');
      var num = ui.pop.querySelector('[data-filter-number]');
      var num2 = ui.pop.querySelector('[data-filter-number-2]');
      var between = ui.pop.querySelector('[data-between]');
      if (op) op.value = filter.operator || '=';
      if (num) num.value = filter.number || '';
      if (num2) num2.value = filter.number2 || '';
      if (between) between.hidden = (filter.operator || '=') !== 'between';
    } else if (type === 'date' || type === 'time' || type === 'datetime') {
      [['from', filter.from], ['to', filter.to]].forEach(function (pair) {
        var hidden = ui.pop.querySelector('[data-filter-' + pair[0] + ']');
        if (!hidden) return;
        hidden.value = pair[1] || '';
        var field = hidden.closest('.hc-field');
        var visible = field ? field.querySelector('.hc-visible') : null;
        if (visible) {
          visible.value = pair[1] && window.HCPicker
            ? window.HCPicker.formatValue(pair[1], type)
            : '';
        }
      });
    } else {
      var textOp = ui.pop.querySelector('[data-filter-text-op]');
      if (textOp) textOp.value = filter.operator || 'contains';
      var contains = ui.pop.querySelector('[data-filter-contains]');
      if (contains) contains.value = filter.contains || '';
      var search = ui.pop.querySelector('[data-filter-search]');
      if (search) search.value = '';
      ui.checked = filter.selected === null ? null : {};
      if (filter.selected !== null) {
        filter.selected.forEach(function (value) {
          ui.checked[value] = true;
        });
      }
      buildValueList(ui);
    }
  }

  function clearColumn(key) {
    delete filters[key];
    page = 1;
  }

  function openPopover(thn) {
    var key = thn.getAttribute('data-col');
    var column = columnByKey[key];
    if (!column) return;
    if (openUI) {
      if (openUI.thn === thn) {
        closePopover(false);
        return;
      }
      closePopover(false);
    }
    var pop = thn.querySelector('[data-filter-popover]');
    var toggle = thn.querySelector('[data-filter-toggle]');
    if (!pop) return;
    var ui = { thn: thn, pop: pop, toggle: toggle, column: column };

    if (!thn.getAttribute('data-filter-built')) {
      buildPopover(ui);
      thn.setAttribute('data-filter-built', '1');
      if (window.HCPicker) window.HCPicker.initAll(pop);
    }
    syncPopover(ui);

    openUI = ui;
    pop.hidden = false;
    thn.classList.add('is-filter-open');
    if (toggle) toggle.setAttribute('aria-expanded', 'true');
    positionPopover(ui);
  }

  table.querySelectorAll('[data-filter-toggle]').forEach(function (toggle) {
    toggle.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      openPopover(toggle.closest('th'));
    });
  });

  table.querySelectorAll('[data-sort]').forEach(function (button) {
    button.addEventListener('click', function () {
      var thn = button.closest('th');
      var key = thn.getAttribute('data-col');
      if (sortKey !== key) {
        sortKey = key;
        sortDir = 'asc';
      } else if (sortDir === 'asc') {
        sortDir = 'desc';
      } else {
        sortKey = null;
        sortDir = null;
      }
      page = 1;
      render();
    });
  });

  if (clearAllButton) {
    clearAllButton.addEventListener('click', function () {
      filters = {};
      page = 1;
      if (openUI) closePopover(false);
      render();
    });
  }

  document.addEventListener('pointerdown', function (event) {
    if (!openUI) return;
    if (openUI.pop.contains(event.target) || openUI.thn.contains(event.target)) return;
    if (event.target.closest && event.target.closest('.hc-popover')) return;
    closePopover(false);
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && openUI) closePopover(false);
  });

  window.addEventListener('resize', function () {
    if (openUI) positionPopover(openUI);
  });
  window.addEventListener('scroll', function () {
    if (openUI) closePopover(false);
  }, true);

  render();
})();
