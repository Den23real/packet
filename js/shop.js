(() => {
  const select = selector => document.querySelector(selector);
  const current = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav a, .header-inner .catalog').forEach(link => {
    if (link.getAttribute('href') === current) link.setAttribute('aria-current', 'page');
  });

  // Match a complete measurement, so "20 л" never suggests "120 л".
  const aliases = new Map([
    ['майки', 'майка'], ['мусорные', 'мусор'], ['мусора', 'мусор'],
    ['мусорный', 'мусор'], ['мешок', 'мешки'], ['пакеты', 'пакет'],
    ['фасовка', 'фасов'], ['фасовочные', 'фасов'], ['фасовочный', 'фасов']
  ]);
  const words = value => (value.toLowerCase().replaceAll('ё', 'е')
    .replace(/(\d),(?=\d)/g, '$1.')
    .replace(/(\d)\s*(см|мм|м)?\s*[xх×*]\s*(?=\d)/g, '$1$2x')
    .replace(/(\d)\s+(?=(?:мл|л|см|мм|мкм|м|шт|кг)(?![а-я]))/g, '$1')
    .replace(/зип[ -]?лок|zip[ -]?lock/g, 'ziplock')
    .match(/[а-яa-z0-9]+(?:\.\d+[а-яa-z0-9]*)*/g) || [])
    .map(word => aliases.get(word) || word);
  const matches = (tokens, terms) => terms.every(term => tokens.some(token =>
    /\d/.test(term) ? token === term || (/^\d+(?:\.\d+)?(?:x\d+(?:\.\d+)?)*$/.test(term) &&
      token.replace(/[а-я]+(?=x|$)/g, '') === term) : token.includes(term)));

  const quote = select('#quote');
  if (!quote.showModal || !window.priceList) return;
  const {items: prices, conditions, categories} = window.priceList;
  function priceWords(item) {
    // The film category also contains parchment and foil. Match the actual material.
    const category = item.category === 'film' ?
      (/стрейч/i.test(item.name) ? 'пленка' : '') : categories[item.category];
    return [...words(category || ''), ...words(item.name), ...words(item.unit)];
  }
  const params = new URLSearchParams(location.search);
  const initialQuery = (params.get('q') || '').slice(0, 100);
  const queryLink = (path, query, target) =>
    path + (query ? '?q=' + encodeURIComponent(query) : '') + '#' + target;
  function syncSearch(query, category) {
    if (location.protocol === 'file:') return;
    const url = new URL(location.href);
    for (const [key, value] of [['q', query], ['group', category]]) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    if (url.href !== location.href) history.replaceState(history.state, '', url);
  }

  const search = select('#search');
  select('[data-search]').addEventListener('click', event => {
    event.preventDefault();
    if (search) {
      search.scrollIntoView();
      search.querySelector('input').focus();
    } else select('#finder').showModal();
  });

  if (search) {
    const input = search.querySelector('input');
    const filters = [...search.querySelectorAll('[data-filter]')];
    const reset = select('#reset');
    const cards = [...document.querySelectorAll('[data-words]')].map(card => {
      const link = card.querySelector('.link');
      return {
        card, link, path: card.querySelector('.tile').getAttribute('href'),
        label: link.firstChild.textContent,
        text: words([card.querySelector('h3').textContent,
          card.querySelector('p').textContent, card.dataset.words].join(' ')),
        rows: Object.values(prices).filter(item => item.category === card.id).map(priceWords)
      };
    });
    let group = filters.find(btn => btn.dataset.filter === params.get('group'))?.dataset.filter || '';
    function filter() {
      const query = input.value.trim();
      const terms = words(query);
      let count = 0;
      cards.forEach(({card, text, rows, link, label, path}) => {
        const priced = rows.some(row => matches(row, terms));
        card.hidden = Boolean(group && !group.split(' ').includes(card.id)) ||
          !(priced || matches(text, terms));
        if (card.hidden) return;
        count++;
        link.href = queryLink(path, priced ? query : '', priced ? 'prices' : 'tableware');
        link.firstChild.textContent = query && !priced ? 'Уточнить цену ' : label;
        card.querySelector('.tile').href = query ? link.href : path;
      });
      filters.forEach(btn => btn.setAttribute('aria-pressed', btn.dataset.filter === group));
      select('.results').textContent = count ? 'Категорий найдено: ' + count :
        'Совпадений нет. Попробуйте другое название или уточните наличие.';
      select('#ask-store').hidden = !!count;
      select('#price-search').hidden = !query;
      select('#price-search').href = queryLink('price.html', query, 'prices');
      reset.hidden = !group && !query;
      syncSearch(query, group);
    }
    input.value = initialQuery;
    input.addEventListener('input', filter);
    filters.forEach(btn => btn.addEventListener('click', () => {
      group = btn.dataset.filter;
      filter();
    }));
    reset.addEventListener('click', () => {
      group = input.value = '';
      filter();
      input.focus();
    });
    search.hidden = false;
    filter();
  }

  const priceTools = select('.price-tools');
  if (priceTools) {
    const input = priceTools.querySelector('input');
    const group = priceTools.querySelector('select');
    const more = select('.more');
    const reset = select('.clear-prices');
    const empty = select('.no-matches');
    const rows = [...document.querySelectorAll('.sku')].map(row => {
      const item = prices[row.querySelector('.add').dataset.id];
      return {row, text: item ? priceWords(item) : words(row.textContent)};
    });
    let count = 12;
    function filter(restart) {
      if (restart) count = 12;
      const query = input.value.trim();
      const terms = words(query);
      let found = 0;
      rows.forEach(({row, text}) => {
        const match = (!group?.value || row.dataset.category === group.value) && matches(text, terms);
        if (match) found++;
        row.hidden = !match || found > count;
      });
      more.hidden = found <= count;
      reset.hidden = !query && !group?.value;
      empty.hidden = !!found;
      empty.querySelector('a').href = queryLink('catalog.html', query, 'search');
      select('.matches').textContent = found ? 'Показано ' + Math.min(found, count) + ' из ' + found :
        'По этим параметрам цен нет.';
      syncSearch(query, group?.value);
    }
    input.value = initialQuery;
    if (group) {
      group.value = params.get('group') || '';
      if (!group.value) group.value = '';
    }
    reset.addEventListener('click', () => {
      input.value = '';
      if (group) group.value = '';
      filter(true);
      input.focus();
    });
    input.addEventListener('input', () => filter(true));
    group?.addEventListener('change', () => filter(true));
    more.addEventListener('click', () => {
      const visibleCount = document.querySelectorAll('.sku:not([hidden])').length;
      count += 24;
      filter(false);
      const firstNew = document.querySelectorAll('.sku:not([hidden])')[visibleCount];
      firstNew?.querySelector('button').focus({preventScroll: true});
    });
    priceTools.hidden = false;
    filter(true);
  }

  const storageKey = 'upakovka.cart.v2';
  const draftKey = storageKey + '.notes';
  const deliveryKey = storageKey + '.delivery';
  const delivery = select('#delivery-request');
  const lines = select('#selection');
  const notes = select('#notes');
  const feedback = select('#feedback');
  const manual = select('#manual');
  const counter = select('#counter');
  const buttons = [...document.querySelectorAll('[data-add]')];
  const keyOf = button => button.dataset.id || button.dataset.add;
  const money = cents => (cents / 100).toLocaleString('ru-RU', {
    minimumFractionDigits: cents % 100 ? 2 : 0, maximumFractionDigits: 2
  }) + ' ₽';
  const plurals = new Intl.PluralRules('ru');
  function quantityUnit(unit, qty) {
    if (unit !== 'рулон' && unit !== 'набор') return unit;
    return unit + ({one:'', few:'а', many:'ов'}[plurals.select(qty)] || '');
  }
  let items = new Map();
  function saveDraft() {
    try {
      if (items.size && notes.value) sessionStorage.setItem(draftKey, notes.value);
      else sessionStorage.removeItem(draftKey);
      if (items.size && delivery.checked) sessionStorage.setItem(deliveryKey, 'yes');
      else sessionStorage.removeItem(deliveryKey);
    } catch {
      feedback.textContent = 'Параметры заказа доступны только на этой странице.';
    }
  }

  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify([...items]));
      return true;
    } catch {
      feedback.textContent = 'Хранение в браузере недоступно. Скопируйте заказ перед переходом на другую страницу.';
      return false;
    }
  }

  function restore() {
    try {
      const data = JSON.parse(localStorage.getItem(storageKey) || '[]');
      items = new Map(data.filter(([key, row]) =>
        typeof key === 'string' && typeof row.name === 'string' &&
        Number.isInteger(row.qty) && row.qty > 0 && row.qty <= 999999));
    } catch {
      items = new Map();
    }
    try {
      notes.value = sessionStorage.getItem(draftKey) || '';
      delivery.checked = sessionStorage.getItem(deliveryKey) === 'yes';
    } catch {
      notes.value = '';
      delivery.checked = false;
    }
    update();
  }

  function update() {
    if (!items.size && (notes.value || delivery.checked)) {
      notes.value = '';
      delivery.checked = false;
      saveDraft();
    }
    counter.textContent = items.size;
    counter.hidden = !items.size;
    select('#total').textContent = items.size;
    select('.floating').hidden = !items.size;
    buttons.forEach(button => {
      const selected = items.has(keyOf(button));
      if (button.dataset.id && !prices[button.dataset.id]) {
        button.hidden = true;
        return;
      }
      if (!button.hidden && button.classList.contains('chosen') === selected) return;
      button.hidden = false;
      button.classList.toggle('chosen', selected);
      button.setAttribute('aria-label', (selected ? 'В корзине. Открыть корзину — ' : 'В корзину — ') + button.dataset.add);
      button.querySelector('span').textContent = selected ? 'В корзине' : 'В корзину';
    });
  }

  // Never reuse a saved price. Look up the current row on every page.
  function totals() {
    if (lines.querySelector('input:invalid')) {
      select('#sum').textContent = '—';
      select('#unpriced').textContent = 'Проверьте количество в отмеченных строках.';
      return;
    }
    let cents = 0, unknown = 0;
    for (const [key, row] of items) {
      const sku = prices[key];
      if (sku) cents += sku.cents * row.qty;
      else unknown++;
    }
    select('#sum').textContent = cents ? money(cents) : 'По запросу';
    select('#unpriced').textContent = unknown ? 'Без цены — ' + unknown +
      '. В сумму входят только товары с ценой.' : '';
    select('#summary').textContent = 'Позиций — ' + items.size + '. ' +
      (cents ? 'Предварительно — ' + money(cents).replace(' ₽', '\u00a0₽') + '. ' + select('#unpriced').textContent :
        'Стоимость уточнит магазин.');
  }

  function render() {
    select('#empty').hidden = !!items.size;
    select('#filled').hidden = !items.size;
    lines.replaceChildren();
    for (const [key, row] of items) {
      const sku = prices[key];
      const line = select('#cart-line').content.firstElementChild.cloneNode(true);
      const name = sku?.name || row.name;
      const unit = sku?.unit || row.unit || 'шт.';
      line.querySelector('strong').textContent = name;
      const picture = sku?.picture || row.picture;
      if (/^[a-z]+$/.test(picture || '')) line.querySelector('.mini').src = 'img/items/' + picture + '.webp';
      const remove = line.querySelector('.remove');
      remove.setAttribute('aria-label', 'Удалить — ' + name);
      remove.addEventListener('click', () => {
        const neighbor = line.nextElementSibling || line.previousElementSibling;
        items.delete(key);
        line.remove();
        save();
        update();
        if (items.size) totals();
        else render();
        (neighbor?.querySelector('.remove') || select('#empty a')).focus();
      });
      const qty = line.querySelector('input');
      const error = line.querySelector('.quantity-error');
      error.id = 'qty-error-' + lines.childElementCount;
      qty.setAttribute('aria-label', 'Количество — ' + name);
      line.querySelector('small').textContent = sku ? money(sku.cents) + ' / ' + unit :
        (row.unit ? 'Нет в новом прайсе · уточнить' : 'Цена по запросу');
      const minus = line.querySelector('.minus');
      const plus = line.querySelector('.plus');
      function paint() {
        const valid = qty.validity.valid;
        qty.setAttribute('aria-invalid', !valid);
        if (valid) qty.removeAttribute('aria-describedby');
        else qty.setAttribute('aria-describedby', error.id);
        line.querySelector('.unit').textContent = valid ? quantityUnit(unit, row.qty) : unit;
        error.hidden = valid;
        minus.disabled = !valid || row.qty <= 1;
        plus.disabled = !valid || row.qty >= 999999;
        line.querySelector('b').textContent = !valid ? '—' : sku ? money(sku.cents * row.qty) : 'Уточнить';
      }
      qty.value = row.qty;
      function change() {
        if (qty.validity.valid) {
          row.qty = qty.valueAsNumber;
          save();
        }
        paint();
        totals();
      }
      qty.addEventListener('input', change);
      minus.addEventListener('click', () => { qty.stepDown(); change(); });
      plus.addEventListener('click', () => { qty.stepUp(); change(); });
      paint();
      lines.append(line);
    }
    totals();
  }

  function orderLines() {
    return [...items].map(([key, row]) => {
      const sku = prices[key];
      return (sku?.name || row.name) + ' — ' + row.qty + ' ' + quantityUnit(sku?.unit || row.unit || 'шт.', row.qty) +
        (sku ? ' × ' + money(sku.cents) + ' = ' + money(sku.cents * row.qty) : ' (уточнить цену)');
    });
  }
  function body() {
    return ['Здравствуйте! Прошу подтвердить точные цены при согласовании заказа.',
      ...orderLines().map(line => '• ' + line), conditions,
      [...items.keys()].some(key => prices[key]) ? 'Предварительно по позициям с ценой — ' + select('#sum').textContent : '',
      delivery.checked ? 'Нужна доставка. Уточните стоимость и срок.' : '',
      notes.value.trim()].filter(Boolean).join('\r\n');
  }

  function changed() {
    select('#delivery-instructions').hidden = !delivery.checked;
    notes.placeholder = delivery.checked ? 'Адрес и желаемая дата доставки' : 'Например, нужен счёт для организации';
    manual.hidden = true;
    manual.value = '';
    feedback.textContent = '';
    const compose = select('#compose');
    const href = 'mailto:pakety@intercon.ru?subject=' + encodeURIComponent('Заказ упаковки') +
      '&body=' + encodeURIComponent(body());
    compose.hidden = href.length > 2000;
    if (compose.hidden) compose.removeAttribute('href');
    else compose.href = href;
    select('#show-text').hidden = !compose.hidden;
    select('#mail-hint').textContent = compose.hidden ?
      'Для длинного заказа скопируйте текст, вставьте его в письмо и отправьте в магазин.' :
      'Откройте готовое письмо, проверьте его и нажмите «Отправить» в вашей почте.';
  }
  function stage(review) {
    if (review) {
      select('#order-lines').replaceChildren(...orderLines().map(text => {
        const line = document.createElement('li');
        line.textContent = text;
        return line;
      }));
      select('#order-details').open = items.size <= 3;
      changed();
    } else {
      feedback.textContent = '';
      select('#compose').removeAttribute('href');
      manual.value = '';
      select('#order-lines').replaceChildren();
    }
    select('#basket').hidden = review;
    select('#review').hidden = !review;
    select('#quote-title').textContent = review ? 'Оформление заказа' : 'Корзина';
    quote.scrollTop = 0;
    if (quote.open) (review ? select('#back') : select('#checkout')).focus({preventScroll:true});
  }
  function openCart() {
    stage(false);
    render();
    quote.showModal();
    quote.scrollTop = 0;
  }
  buttons.forEach(button => button.addEventListener('click', () => {
    const key = keyOf(button);
    if (items.has(key)) return openCart();
    const picture = button.parentElement.querySelector('.mini').getAttribute('src').split('/').pop().split('.')[0];
    items.set(key, {name:button.dataset.add, unit:prices[key]?.unit, picture, qty:1});
    update();
    select('#cart-status').textContent = 'В корзине позиций — ' + items.size + '. Добавлено — ' + button.dataset.add;
    if (!save()) {
      const warning = feedback.textContent;
      openCart();
      feedback.textContent = warning;
    }
  }));
  document.querySelectorAll('[data-request]').forEach(button => button.addEventListener('click', openCart));
  select('.cart-button').hidden = false;
  select('#checkout').addEventListener('click', () => {
    const invalid = lines.querySelector('input:invalid');
    if (invalid) {
      invalid.focus();
      invalid.scrollIntoView({block:'center'});
      return;
    }
    stage(true);
  });
  select('#continue').addEventListener('click', () => quote.close());
  select('#back').addEventListener('click', () => stage(false));
  function updateDraft() {
    changed();
    saveDraft();
  }
  notes.addEventListener('input', updateDraft);
  delivery.addEventListener('change', updateDraft);
  function showText(message) {
    feedback.textContent = message;
    manual.value = body();
    manual.hidden = false;
    manual.select();
    manual.scrollIntoView({block:'nearest'});
  }
  select('#show-text').addEventListener('click', () => {
    showText('Скопируйте текст и отправьте на pakety@intercon.ru.');
  });
  select('#compose').addEventListener('click', () => {
    feedback.textContent = 'Если почта не открылась, скопируйте заказ.';
  });
  select('#copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(body());
      feedback.textContent = 'Заказ скопирован. Вставьте его в письмо на pakety@intercon.ru.';
    } catch {
      showText('Скопируйте выделенный текст и вставьте в письмо на pakety@intercon.ru.');
    }
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted) {
      restore();
      if (quote.open) { stage(false); render(); }
    }
  });
  window.addEventListener('storage', event => {
    if (event.key === storageKey || event.key === null) {
      restore();
      if (quote.open) { stage(false); render(); }
    }
  });
  restore();
  document.body.classList.add('shop-ready');
})();
