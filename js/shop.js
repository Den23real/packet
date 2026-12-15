(() => {
  const select = selector => document.querySelector(selector);
  const current = location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav a, .header-inner .catalog').forEach(link => {
    if (link.getAttribute('href') === current) link.setAttribute('aria-current', 'page');
  });

  // Search the rendered categories and their examples, including Cyrillic units.
  const search = select('#search');
  if (search) {
    const input = search.querySelector('input');
    const filters = [...search.querySelectorAll('[data-filter]')];
    const reset = select('#reset');
    const normalize = value => value.toLowerCase().replaceAll('ё', 'е')
      .replace(/(\d)\s*[xх×*]\s*(?=\d)/g, '$1x')
      .replace(/(\d)\s+(?=мл|л|см|мм|мкм)/g, '$1')
      .replace(/зип[ -]?лок|zip[ -]?lock/g, 'ziplock')
      .replace(/[^а-яa-z0-9]+/g, ' ').trim();
    const cards = [...document.querySelectorAll('[data-words]')].map(card => ({
      card, text: normalize([card.querySelector('h3').textContent,
        card.querySelector('p').textContent, card.dataset.words].join(' '))
    }));
    let group = '';
    function filter() {
      const terms = normalize(input.value).split(' ');
      let count = 0;
      cards.forEach(({card, text}) => {
        card.hidden = Boolean(group && !group.split(' ').includes(card.id)) ||
          !terms.every(term => text.includes(term));
        if (!card.hidden) count++;
      });
      filters.forEach(btn => btn.setAttribute('aria-pressed', btn.dataset.filter === group));
      select('.results').textContent = count ? 'Категорий найдено: ' + count :
        'Совпадений нет. Попробуйте другое название или позвоните в магазин.';
      reset.hidden = !group && !input.value;
    }
    input.value = new URLSearchParams(location.search).get('q') || '';
    input.addEventListener('input', filter);
    filters.forEach(btn => btn.addEventListener('click', () => {
      group = btn.dataset.filter;
      filter();
    }));
    reset.addEventListener('click', () => {
      group = input.value = '';
      if (location.search && location.protocol !== 'file:') history.replaceState(null, '', location.pathname);
      filter();
      input.focus();
    });
    search.hidden = false;
    filter();
  }

  const quote = select('#quote');
  if (!quote.showModal) return;
  select('[data-search]').addEventListener('click', event => {
    event.preventDefault();
    if (search) {
      search.scrollIntoView();
      search.querySelector('input').focus();
    } else select('#finder').showModal();
  });

  const storageKey = 'upakovka.quote.v1';
  const lines = select('#selection');
  const notes = select('#notes');
  const feedback = select('#feedback');
  const manual = select('#manual');
  const counter = select('#counter');
  const buttons = [...document.querySelectorAll('[data-add]')];
  let items = new Map();

  function save() {
    try {
      localStorage.setItem(storageKey, JSON.stringify([...items]));
      return true;
    } catch {
      feedback.textContent = 'Хранение в браузере недоступно. Скопируйте запрос перед переходом на другую страницу.';
      return false;
    }
  }

  function update() {
    counter.textContent = items.size;
    counter.hidden = !items.size;
    select('#total').textContent = items.size;
    select('.floating').hidden = !items.size;
    buttons.forEach(button => {
      const name = button.dataset.add;
      const chosen = items.has(name);
      button.hidden = false;
      button.setAttribute('aria-pressed', chosen);
      button.setAttribute('aria-label', (chosen ? 'Убрать из запроса — ' : 'Добавить в запрос — ') + name);
      button.querySelector('span').textContent = chosen ? 'В запросе' : 'В запрос';
    });
  }

  function restore() {
    try {
      items = new Map(JSON.parse(localStorage.getItem(storageKey) || '[]'));
    } catch {
      items = new Map();
    }
    update();
  }

  function body() {
    const goods = [...items].map(([name, qty]) => '• ' + name + (qty ? ', ' + qty : ''));
    return ['Здравствуйте!', goods.length || notes.value.trim() ?
      'Подскажите, пожалуйста, цены и наличие.' : 'Пришлите, пожалуйста, актуальный прайс-лист.',
      ...goods, notes.value.trim()].join('\r\n').trim();
  }

  function changed() {
    manual.hidden = true;
    feedback.textContent = '';
  }

  function render() {
    changed();
    lines.replaceChildren();
    for (const [name, qty] of items) {
      const row = document.createElement('div');
      row.className = 'line';
      const label = document.createElement('strong');
      label.textContent = name;
      const remove = document.createElement('button');
      remove.className = 'tool';
      remove.setAttribute('aria-label', 'Убрать из запроса — ' + name);
      remove.append(quote.querySelector('svg').cloneNode(true));
      remove.addEventListener('click', () => {
        items.delete(name);
        update();
        render();
        save();
        (lines.querySelector('button') || notes).focus();
      });
      const amount = document.createElement('input');
      amount.placeholder = 'Размер и количество';
      amount.maxLength = 100;
      amount.value = qty;
      amount.setAttribute('aria-label', amount.placeholder + ' — ' + name);
      amount.addEventListener('input', () => {
        items.set(name, amount.value);
        changed();
        save();
      });
      row.append(label, remove, amount);
      lines.append(row);
    }
  }

  buttons.forEach(button => button.addEventListener('click', () => {
    const name = button.dataset.add;
    if (items.has(name)) items.delete(name);
    else items.set(name, '');
    update();
    if (!save() && items.size) {
      const message = feedback.textContent;
      render();
      quote.showModal();
      feedback.textContent = message;
    }
  }));
  document.querySelectorAll('[data-request]').forEach(link => link.addEventListener('click', event => {
    event.preventDefault();
    render();
    quote.showModal();
  }));
  notes.addEventListener('input', changed);
  function showText(message) {
    feedback.textContent = message;
    manual.value = body();
    manual.hidden = false;
    manual.select();
  }
  select('#compose').addEventListener('click', event => {
    const href = 'mailto:pakety@intercon.ru?subject=' + encodeURIComponent('Запрос прайса') +
      '&body=' + encodeURIComponent(body());
    if (href.length > 2000) {
      event.preventDefault();
      showText('Для длинного запроса скопируйте текст и отправьте на pakety@intercon.ru.');
    } else {
      event.currentTarget.href = href;
      feedback.textContent = 'Если почта не открылась, скопируйте текст запроса.';
    }
  });
  select('#copy').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(body());
      feedback.textContent = 'Текст скопирован. Вставьте его в письмо на pakety@intercon.ru.';
    } catch {
      showText('Скопируйте выделенный текст и вставьте в письмо на pakety@intercon.ru.');
    }
  });
  window.addEventListener('pageshow', restore);
  window.addEventListener('storage', event => {
    if (event.key === storageKey) {
      restore();
      if (quote.open) render();
    }
  });
  restore();
})();
