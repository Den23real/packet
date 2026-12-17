(() => {
  const select = selector => document.querySelector(selector);
  const current = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav a, .header-inner .catalog, .mobile-dock a').forEach(link => {
    if (link.getAttribute('href') === current) link.setAttribute('aria-current', 'page');
  });

  const preview = select('#map-preview');
  if (preview) {
    const button = preview.querySelector('button');
    button.addEventListener('click', () => {
      const center = button.dataset.center;
      const frame = document.createElement('iframe');
      frame.title = 'Магазин упаковки на Яндекс Картах';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'no-referrer';
      frame.src = `https://yandex.ru/map-widget/v1/?ll=${center}&z=18&pt=${center},pm2rdm`;
      preview.replaceWith(frame);
      frame.focus({preventScroll: true});
      frame.scrollIntoView({block: 'center'});
    });
    preview.hidden = false;
  }

  const quote = select('#quote');
  if (!quote.showModal || !window.priceList) return;
  const {items: prices, conditions} = window.priceList;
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
  const address = select('#address');
  const date = select('#delivery-date');
  const shopDay = new Intl.DateTimeFormat('sv-SE', {timeZone:'Europe/Moscow'});
  const pickup = select('#pickup');
  const notice = select('.cart-notice');
  let toastTimer;
  if (document.body.dataset.metrics === '1' && window.isSecureContext && navigator.doNotTrack !== '1') {
    document.addEventListener('store:action', ({detail}) => {
      const action = detail.action === 'search' && !detail.count ? 'empty_search' : detail.action;
      const view = matchMedia('(max-width:760px)').matches ? 'mobile' : 'desktop';
      fetch('/api/orders', {method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({action,view}),referrerPolicy:'no-referrer',credentials:'omit',
        keepalive:true}).catch(() => {});
    });
  }
  const track = (action, count) => document.dispatchEvent(new CustomEvent('store:action', {
    detail: {action, count, page: current}
  }));
  function notify(message) {
    clearTimeout(toastTimer);
    notice.hidden = false;
    select('#cart-status').textContent = message;
    toastTimer = setTimeout(() => { notice.hidden = true; }, 3500);
  }
  const variant = button => button.parentElement.querySelector('.variant input')?.value.trim();
  const keyOf = button => button.dataset.id || [button.dataset.add, variant(button)].filter(Boolean).join(' · ');
  function validateDate() {
    date.min = shopDay.format(new Date());
    const valid = !delivery.checked || date.validity.valid;
    date.setAttribute('aria-invalid', String(!valid));
    if (valid) date.removeAttribute('aria-describedby');
    else date.setAttribute('aria-describedby','date-message');
    select('#date-error').hidden = valid;
    return valid;
  }
  // The dialog may have been left open overnight.
  function readyToSend() {
    if (validateDate()) return true;
    changed();
    date.focus();
    date.scrollIntoView({block:'center'});
    return false;
  }
  function syncDelivery() {
    pickup.checked = !delivery.checked;
    select('#delivery-instructions').hidden = !delivery.checked;
    select('#pickup-hint').hidden = delivery.checked;
    if (!delivery.checked) address.value = date.value = '';
    validateDate();
  }
  function clearDraft() {
    delivery.checked = false;
    notes.value = '';
    syncDelivery();
    saveDraft();
  }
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
      if (items.size && delivery.checked) sessionStorage.setItem(deliveryKey + '.details', JSON.stringify([address.value,date.validity.valid ? date.value : '']));
      else sessionStorage.removeItem(deliveryKey + '.details');
    } catch {
      feedback.textContent = 'Параметры запроса доступны только на этой странице.';
    }
  }

  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify([...items]));
      return true;
    } catch {
      feedback.textContent = 'Хранение в браузере недоступно. Скопируйте запрос перед переходом на другую страницу.';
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
      [address.value, date.value] = JSON.parse(sessionStorage.getItem(deliveryKey + '.details') || '["",""]');
    } catch {
      notes.value = '';
      delivery.checked = false;
    }
    syncDelivery();
    update();
  }

  function update() {
    if (!items.size) {
      clearDraft();
      select('#send-cart').reset();
    }
    select('#dock-count').hidden = !items.size;
    select('#dock-count').textContent = items.size;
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
      if (sku?.cents != null) cents += sku.cents * row.qty;
      else unknown++;
    }
    select('#sum').textContent = cents ? money(cents) : 'По запросу';
    select('#unpriced').textContent = unknown && cents ? 'Без цены — ' + unknown + '. Эти позиции в сумму не входят.' : '';
    const amount = money(cents).replace(' ₽', '\u00a0₽');
    select('#summary').textContent = 'Позиций — ' + items.size + '. ' +
      (!cents ? 'Стоимость уточнит магазин.' : unknown ?
        'Сумма по товарам с ценой ≈ ' + amount + '. Без цены — ' + unknown + '.' :
        'Предварительно — ' + amount + '.');
  }

  function suggestExtras() {
    const target = select('#extras');
    target.replaceChildren();
    const pairs = {cup:'paper',plates:'paper',container:'mayka',tray:'mayka',vest:'fasovka',
      roll:'mayka',gift:'bags',refuse:'household',stretch:'containers',napkins:'cups'};
    const selected = new Set([...items].map(([key,row]) => prices[key]?.category ||
      ({napkins:'paper',cup:'cups',vest:'mayka',container:'containers'})[row.picture]));
    const next = new Set([...items.values()].map(row => pairs[row.picture]).filter(k => k && !selected.has(k)));
    target.hidden = !next.size;
    if (!next.size) return;
    target.append('Может пригодиться');
    for (const id of [...next].slice(0,2)) {
      const [path, name] = window.priceList.sections[id];
      const link = document.createElement('a');
      link.textContent = name + ' →';
      link.href = path + '.html';
      target.append(link);
    }
  }

  function render() {
    select('#empty').hidden = !!items.size;
    select('#filled').hidden = !items.size;
    select('#save-list').hidden = !items.size;
    showLists();
    suggestExtras();
    lines.replaceChildren();
    for (const [key, row] of items) {
      const sku = prices[key];
      const line = select('#cart-line').content.firstElementChild.cloneNode(true);
      const name = sku?.name || row.name;
      const unit = sku?.unit || row.unit || 'шт.';
      line.querySelector('strong').textContent = sku?.title || name;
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
        if (items.size) { totals(); suggestExtras(); }
        else render();
        (neighbor?.querySelector('.remove') || select('#empty a')).focus();
      });
      const qty = line.querySelector('input');
      const error = line.querySelector('.quantity-error');
      error.id = 'qty-error-' + lines.childElementCount;
      qty.setAttribute('aria-label', 'Количество — ' + name);
      line.querySelector('small').textContent = sku?.cents != null ? money(sku.cents) + ' / ' + unit :
        (!sku && row.unit ? 'Нет в новом прайсе · уточнить' : 'Цена по запросу');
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
        line.querySelector('b').textContent = !valid ? '—' : sku?.cents != null ? money(sku.cents * row.qty) : 'Уточнить';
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
      if (sku?.count) {
        const batch = document.createElement('button');
        batch.className = 'batch';
        batch.textContent = 'Указать ' + sku.count + ' шт.' + (sku.cents == null ? '' : ' · ' + money(sku.cents * sku.count));
        batch.onclick = () => { qty.value = sku.count; change(); };
        line.append(batch);
      }
      paint();
      lines.append(line);
    }
    totals();
  }

  function orderLines() {
    return [...items].map(([key, row]) => {
      const sku = prices[key];
      return (sku?.name || row.name) + ' — ' + row.qty + ' ' + quantityUnit(sku?.unit || row.unit || 'шт.', row.qty) +
        (sku?.cents != null ? ' × ' + money(sku.cents) + ' = ' + money(sku.cents * row.qty) : ' (уточнить цену)');
    });
  }
  function body() {
    return ['Здравствуйте! Прошу уточнить наличие и рассчитать стоимость товаров.',
      ...orderLines().map(line => '• ' + line), conditions,
      [...items.keys()].some(key => prices[key]?.cents != null) ? 'Предварительно по позициям с ценой — ' + select('#sum').textContent : '',
      delivery.checked ? 'Нужна доставка. Уточните стоимость и срок.' : 'Самовывоз',
      delivery.checked && address.value.trim() ? 'Город или район — ' + address.value.trim() : '',
      delivery.checked && date.value && date.validity.valid ? 'Желаемая дата — ' + date.value.split('-').reverse().join('.') : '',
      notes.value.trim()].filter(Boolean).join('\r\n');
  }

  function changed() {
    syncDelivery();
    manual.hidden = true;
    manual.value = '';
    feedback.textContent = '';
    const compose = select('#compose');
    const invalidDate = delivery.checked && !date.validity.valid;
    select('#copy').disabled = invalidDate;
    if (invalidDate) {
      compose.hidden = select('#show-text').hidden = true;
      compose.removeAttribute('href');
      select('#mail-hint').textContent = 'Чтобы отправить запрос, исправьте или уберите дату доставки.';
      return;
    }
    const href = 'mailto:pakety@intercon.ru?subject=' + encodeURIComponent('Расчёт стоимости упаковки') +
      '&body=' + encodeURIComponent(body());
    compose.hidden = href.length > 2000;
    if (compose.hidden) compose.removeAttribute('href');
    else compose.href = href;
    select('#show-text').hidden = !compose.hidden;
    select('#mail-hint').textContent = compose.hidden ?
      'Для длинного запроса скопируйте текст, вставьте его в письмо и отправьте в магазин.' :
      'Откройте готовое письмо, проверьте его и нажмите «Отправить» в вашей почте.';
  }
  function stage(review) {
    if (review) {
      select('#order-lines').replaceChildren(...orderLines().map(text => {
        const line = document.createElement('li');
        line.textContent = text;
        return line;
      }));
      select('#order-details').open = items.size <= 2;
      changed();
    } else {
      feedback.textContent = '';
      select('#compose').removeAttribute('href');
      manual.value = '';
      select('#order-lines').replaceChildren();
    }
    select('#lists').hidden = review;
    select('#basket').hidden = review;
    select('#review').hidden = !review;
    select('#quote-title').textContent = review ? 'Запрос расчёта' : 'Корзина';
    quote.scrollTop = 0;
    if (quote.open) (review ? select('#back') : select('#checkout')).focus({preventScroll:true});
  }
  function openCart() {
    notice.hidden = true;
    select('#accepted').hidden = true;
    select('#lists').open = false;
    track('cart', items.size);
    stage(false);
    render();
    quote.showModal();
    quote.scrollTop = 0;
  }
  buttons.forEach(button => button.addEventListener('click', () => {
    const key = keyOf(button);
    if (items.has(key)) return openCart();
    const picture = button.parentElement.querySelector('.mini').getAttribute('src').split('/').pop().split('.')[0];
    items.set(key, {name:button.dataset.id ? button.dataset.add : key, unit:prices[key]?.unit, picture, qty:1});
    update();
    track('add',items.size);
    notify('Добавлено · в корзине ' + items.size);
    if (!save()) {
      const warning = feedback.textContent;
      openCart();
      feedback.textContent = warning;
    }
  }));
  document.querySelectorAll('.variant input').forEach(field => field.addEventListener('input',update));
  select('.mobile-dock').hidden = false;
  document.querySelectorAll('[data-request]').forEach(button => button.addEventListener('click', openCart));
  select('.cart-button').hidden = false;
  select('#checkout').addEventListener('click', () => {
    const invalid = lines.querySelector('input:invalid');
    if (invalid) {
      invalid.focus();
      invalid.scrollIntoView({block:'center'});
      return;
    }
    track('checkout',items.size);
    stage(true);
  });
  select('#write').onclick = () => {
    if (!readyToSend()) return;
    const action = select('#compose').hidden ? select('#show-text') : select('#compose');
    action.focus({preventScroll:true});
    action.scrollIntoView({block:'center'});
  };
  select('#continue').addEventListener('click', () => quote.close());
  select('#back').addEventListener('click', () => stage(false));
  function updateDraft() {
    changed();
    saveDraft();
  }
  notes.addEventListener('input', updateDraft);
  [delivery, pickup].forEach(field => field.addEventListener('change',() => {
    updateDraft();
    if (delivery.checked) track('delivery',items.size);
  }));
  [address, date].forEach(field => field.addEventListener('input',updateDraft));
  select('#clear-date').onclick = () => {
    date.value = '';
    updateDraft();
    date.focus();
  };
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden && quote.open && !select('#review').hidden && delivery.checked &&
        date.min !== shopDay.format(new Date())) updateDraft();
  });
  function showText(message) {
    feedback.textContent = message;
    manual.value = body();
    manual.hidden = false;
    manual.select();
    manual.scrollIntoView({block:'nearest'});
  }
  select('#show-text').addEventListener('click', () => {
    if (!readyToSend()) return;
    showText('Скопируйте текст и отправьте на pakety@intercon.ru.');
  });
  select('#compose').addEventListener('click', event => {
    if (!readyToSend()) return event.preventDefault();
    track('mail',items.size);
    feedback.textContent = 'Если почта не открылась, скопируйте запрос.';
  });
  select('#copy').addEventListener('click', async () => {
    if (!readyToSend()) return;
    try {
      await navigator.clipboard.writeText(body());
      track('copy',items.size);
      feedback.textContent = 'Запрос скопирован. Вставьте его в письмо на pakety@intercon.ru.';
    } catch {
      showText('Скопируйте выделенный текст и вставьте в письмо на pakety@intercon.ru.');
    }
  });
  // Only product rows belong to a reusable list. Never save contacts or prices here.
  const listKey = storageKey + '.lists';
  function readLists() {
    try {
      const entries = JSON.parse(localStorage.getItem(listKey) || '[]');
      return new Map(entries.filter(([title, rows]) =>
        typeof title === 'string' && Array.isArray(rows) && rows.every(([id,row]) =>
          typeof id === 'string' && typeof row.name === 'string' &&
          Number.isInteger(row.qty) && row.qty > 0 && row.qty <= 999999)));
    } catch { return null; }
  }
  async function editList(title, rows) {
    // Keep the existing storage format and serialize updates from different tabs.
    function write() {
      const latest = readLists();
      if (!latest) {
        feedback.textContent = 'Не удалось прочитать списки в браузере.';
        return false;
      }
      if (latest.has(title)) {
        const action = rows ? 'Обновить' : 'Удалить';
        if (!confirm(action + ' список «' + title + '»?')) return false;
      }
      if (rows) latest.set(title,rows);
      else latest.delete(title);
      localStorage.setItem(listKey,JSON.stringify([...latest]));
      return true;
    }
    try {
      return navigator.locks ? await navigator.locks.request(listKey,write) : write();
    } catch {
      feedback.textContent = 'Не удалось сохранить изменения в браузере.';
      return false;
    }
  }
  function showLists() {
    const lists = readLists() || new Map();
    const target = select('#saved-lists');
    target.replaceChildren();
    select('#lists').hidden = !items.size && !lists.size;
    for (const [title, rows] of lists) {
      const row = document.createElement('div');
      const load = document.createElement('button');
      load.textContent = 'Добавить «' + title + '» (' + rows.length + ')';
      load.onclick = () => {
        if (lines.querySelector('input:invalid')) return lines.querySelector('input:invalid').focus();
        for (const [id, item] of rows) if (!items.has(id)) items.set(id, {...item});
        const stored = save();
        update();
        render();
        if (stored) feedback.textContent = 'Список добавлен. Количество ранее выбранных товаров сохранено.';
        select('#lists').open = false;
        track('repeat',rows.length);
      };
      const remove = document.createElement('button');
      remove.textContent = 'Удалить';
      remove.setAttribute('aria-label','Удалить список ' + title);
      remove.onclick = async () => {
        if (await editList(title,null)) showLists();
      };
      row.append(load,remove);
      target.append(row);
    }
  }
  select('#save-list').onsubmit = async event => {
    event.preventDefault();
    const input = event.target.querySelector('input');
    const title = input.value.trim();
    if (!title || !items.size) return;
    if (lines.querySelector('input:invalid')) return lines.querySelector('input:invalid').focus();
    const rows = [...items].map(([id,row]) => [id, {...row}]);
    if (!(await editList(title,rows))) return;
    if (input.value.trim() === title) input.value = '';
    showLists();
    feedback.textContent = 'Список сохранён в этом браузере.';
  };

  const kits = select('.kits');
  if (kits) {
    const bundles = {
      'Для кофейни': [['Стаканы для кофе','cup'],['Размешиватели','forks'],['Бумажные салфетки','napkins']],
      'Для доставки еды': [['Контейнеры с крышкой','container'],['Столовые приборы','forks'],['Пакеты с ручками','handle']],
      'Для пикника': [['Тарелки','plates'],['Стаканы','cup'],['Вилки','forks'],['Мешки для мусора','refuse']],
      'Для офиса': [['Бумажные полотенца','towels'],['Мешки для мусора','refuse'],['Перчатки','gloves']],
      'Для кондитера': [['Тортницы','cake'],['Пергамент','parchment'],['Упаковка для маффинов','container']],
      'Для подарка': [['Подарочные пакеты','gift'],['Упаковочная лента','ribbon']],
      'Для отправки': [['Упаковочный скотч','tape'],['Стрейч-плёнка','stretch'],['Пакеты с клапаном','envelope']]
    };
    const products = kits.querySelector('.kit-items');
    for (const [title, goods] of Object.entries(bundles)) {
      const button = document.createElement('button');
      button.textContent = title;
      button.setAttribute('aria-pressed','false');
      kits.querySelector('.kit-options').append(button);
      button.onclick = () => {
        for (const other of kits.querySelectorAll('.kit-options button')) other.setAttribute('aria-pressed',other === button);
        products.replaceChildren();
        const fields = goods.map(([name,picture]) => {
          const label = document.createElement('label');
          const input = document.createElement('input');
          input.type = 'checkbox';
          const image = new Image(40,40);
          image.alt = '';
          image.src = 'img/items/' + picture + '.webp';
          label.append(input,image,name);
          products.append(label);
          return {input,name,picture};
        });
        const add = document.createElement('button');
        add.className = 'btn dark';
        add.textContent = 'Добавить выбранное';
        add.disabled = true;
        products.onchange = () => { add.disabled = !fields.some(f => f.input.checked); };
        add.onclick = () => {
          for (const {input,name,picture} of fields) {
            if (!input.checked) continue;
            const key = name + ' · ' + title;
            if (!items.has(key)) items.set(key,{name:key,qty:1,picture});
          }
          update();
          openCart();
          save();
          track('kit',items.size);
        };
        products.append(add);
      };
    }
  }
  const business = select('#send-business');
  if (business) {
    business.hidden = false;
    const mail = select('#business-mail');
    mail.onclick = () => track('proposal_mail',0);
    const copy = select('#business-copy');
    const text = business.querySelector('[readonly]');
    const message = () => ['Здравствуйте! Прошу подготовить коммерческое предложение.',
      ...['goods','name','contact'].map(key => business.elements[key].value.trim())].filter(Boolean).join('\r\n');
    function refresh() {
      const href = 'mailto:pakety@intercon.ru?subject=' + encodeURIComponent('Запрос предложения') +
        '&body=' + encodeURIComponent(message());
      mail.hidden = href.length > 2000;
      if (mail.hidden) mail.removeAttribute('href');
      else mail.href = href;
      text.hidden = true;
      business.querySelector('[role=status]').textContent = mail.hidden ?
        'Скопируйте запрос и отправьте на pakety@intercon.ru.' : 'В почтовом приложении прикрепите файл к письму и нажмите «Отправить».';
    }
    business.addEventListener('input',refresh);
    copy.hidden = false;
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(message());
        business.querySelector('[role=status]').textContent = 'Скопировано. Вставьте в письмо на pakety@intercon.ru.';
      } catch {
        text.value = message();
        text.hidden = false;
        text.select();
      }
    };
    refresh();
  }

  const direct = document.body.dataset.orders === 'api' && window.isSecureContext;
  function enableSending(form, isCart) {
    form.hidden = false;
    const name = form.elements.namedItem('name');
    const {contact, file, goods} = form.elements;
    contact.required = true;
    const button = form.querySelector('button[type=submit],button:not([type])');
    const status = form.querySelector('[role=status]');
    button.hidden = false;
    if (file) {
      file.closest('label').hidden = false;
      file.closest('label').append(' Один лист, до 500 строк и 20 столбцов. Магазин получит значения ячеек.');
    }
    form.onsubmit = async event => {
      event.preventDefault();
      if (button.disabled) return;
      if (isCart && !readyToSend()) return;
      const source = file?.files[0];
      if (!isCart && !goods.value.trim() && !source) {
        status.textContent = 'Укажите товары или приложите спецификацию.';
        return;
      }
      if (source && (source.size > 1048576 || !/\.xlsx$/i.test(source.name))) {
        status.textContent = 'Выберите файл XLSX размером до 1 МБ.';
        return;
      }
      const payload = {name:name.value,contact:contact.value,
        body:isCart ? body() : 'Запрос коммерческого предложения\n' + goods.value.trim()};
      button.disabled = true;
      status.textContent = 'Отправляем заявку…';
      try {
        if (source) {
          payload.file = await new Promise((resolve,reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.onerror = reject;
            reader.readAsDataURL(source);
          });
        }
        const reply = await fetch('/api/orders', {method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify(payload),signal:AbortSignal.timeout(25000)});
        const result = await reply.json();
        if (!reply.ok || !/^[0-9A-F]{10}$/.test(result.number)) {
          status.textContent = result.error || 'Отправку подтвердить не удалось. Позвоните в магазин или отправьте письмо.';
          return;
        }
        track(isCart ? 'submitted' : 'proposal',isCart ? items.size : 0);
        const receipt = 'Заявка №' + result.number + ' передана в почту магазина.';
        if (isCart) {
          if (payload.body === body()) {
            items.clear();
            save();
            update();
            clearDraft();
            form.reset();
            stage(false);
            render();
            select('#empty').hidden = true;
            select('#accepted').hidden = false;
            select('#accepted h3').textContent = receipt;
            status.textContent = '';
          } else {
            feedback.textContent = receipt + ' Изменения после отправки остались в корзине.';
          }
        } else {
          form.reset();
          form.dispatchEvent(new Event('input'));
          status.textContent = receipt;
        }
      } catch {
        status.textContent = 'Отправку подтвердить не удалось. Уточните по телефону или отправьте письмо.';
      } finally { button.disabled = false; }
    };
  }
  if (business) business.onsubmit = event => event.preventDefault();
  if (direct) {
    enableSending(select('#send-cart'),true);
    if (business) enableSending(business,false);
  }
  for (const link of document.querySelectorAll('a[href^="tel:"]')) {
    link.addEventListener('click', () => track('phone', items.size));
  }
  window.addEventListener('pageshow', event => {
    if (event.persisted) {
      restore();
      if (quote.open) { stage(false); render(); }
    }
  });
  window.addEventListener('storage', event => {
    if (event.key === listKey && quote.open && select('#review').hidden) showLists();
    if (event.key === storageKey || event.key === null) {
      restore();
      if (quote.open) { stage(false); render(); }
    }
  });
  restore();
  document.body.classList.add('shop-ready');
})();
