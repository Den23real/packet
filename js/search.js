(() => {
  const select = selector => document.querySelector(selector);
  // Match a complete measurement, so "20 л" never suggests "120 л".
  const aliases = new Map([
    ['майки', 'майка'], ['мешок', 'мешки'],
    ['фасовка', 'фасов'], ['фасовочные', 'фасов'], ['фасовочный', 'фасов']
  ]);
  const synonyms = {
    стакан: 'стакан стаканы стаканчики стаканчик стаканов стакнаы',
    одноразов: 'одноразовый одноразовые одноразовая одноразовых',
    контейнер: 'контейнеры контейнеров контейнера контенер контейнер',
    пакет: 'пакетики пакетик пакетов пакеты покеты пакетты',
    салфет: 'салфетка салфетки салфеток салфеточки',
    пищев: 'пищевая пищевой пищевую пищевые пищевых',
    пленк: 'пленка пленку пленки пленочка пленнка',
    торт: 'торта тортов торты тортницы тортница',
    крышк: 'крышка крышкой крышками крышки',
    зам: 'застежка застежкой замок замком',
    ziplock: 'зип зиплок zip зиплоки зиппакеты',
    мешки: 'мешков мешочки',
    кофе: 'кофейные кофейный',
    ручк: 'ручка ручки ручкой ручками',
    скотч: 'скоч скотча скотчи',
    тарелк: 'тарелок тарелки тарелка тарелочки',
    короб: 'коробки коробка коробок',
    мусор: 'мусорных мусорного мусорка мусорный мусорные мусора',
  };
  Object.entries(synonyms).forEach(([base, values]) => {
    for (const word of values.split(' ')) aliases.set(word, base);
  });
  const words = value => (value.toLowerCase().replaceAll('ё', 'е')
    .replace(/(\d),(?=\d)/g, '$1.')
    .replace(/(\d)\s*(см|мм|м)?\s*[xх×*]\s*(?=\d)/g, '$1$2x')
    .replace(/(\d)\s*(литр(?:а|ов)?|миллилитр(?:а|ов)?)(?![а-я])/g, (_, n, u) => n + (u.startsWith('м') ? 'мл' : 'л'))
    .replace(/(\d)\s*мк[рм]?(?![а-я])/g, '$1мкм')
    .replace(/(\d)\s+(?=(?:мл|л|см|мм|мкм|м|шт|кг)(?![а-я]))/g, '$1')
    .replace(/зип[ -]?лок|zip[ -]?lock/g, 'ziplock')
    .match(/[а-яa-z0-9]+(?:\.\d+[а-яa-z0-9]*)*/g) || [])
    .filter(word => !['для','с','в','на','и','из','по'].includes(word))
    .map(word => aliases.get(word) || word);
  const numberMatch = (token, term) => token === term ||
    (/^\d+(?:\.\d+)?(?:x\d+(?:\.\d+)?)*$/.test(term) && token.replace(/[а-я]+(?=x|$)/g, '') === term);
  const matches = (tokens, terms) => terms.every(term => tokens.some(token =>
    /\d/.test(term) ? numberMatch(token, term) : token.startsWith(term)));
  const extra = {
    cups:'стаканчики одноразовые стаканы кофе', containers:'коробка торт контейнер крышка',
    musor:'пакеты для мусора', fasovka:'зип замок', tape:'скотч', film:'пищевая пленка'
  };
  // Only disambiguate a single generic word. Both also occur in printed bag designs.
  function relevantCategory(key, terms) {
    if (terms.length !== 1) return true;
    if (terms[0] === 'скотч') return key === 'tape';
    if (terms[0] === 'кофе') return key !== 'bags';
    return true;
  }
  function categoryMatch(key, tokens, terms) {
    if (!relevantCategory(key, terms)) return false;
    return matches(tokens, terms.filter(term => {
      if (key !== 'containers' || !/^\d+мл$/.test(term)) return true;
      const ml = parseInt(term);
      return ml < 125 || ml > 1000;
    }));
  }
  const quote = select('#quote');
  if (!quote.showModal || !window.priceList) return;
  const {items: prices, categories} = window.priceList;
  function priceWords(item) {
    const synonyms = {zip:'пакеты с замком зип', refuse:'пакеты мешки для мусора',
      sack:'пакеты мешки для мусора', stretch:'пленка', cake:'коробка торт'};
    const label = ['bags','fasovka','mayka'].includes(item.category) ? categories[item.category] : '';
    return words([label, item.name, item.fields?.['Толщина'], synonyms[item.picture], item.unit].join(' '));
  }
  function itemMatch(item, tokens, terms) {
    if (!relevantCategory(item.category, terms)) return false;
    if (terms.includes('пакет') && terms.some(t => /^\d+л$/.test(t)) && item.category !== 'musor') return false;
    return matches(tokens, terms);
  }
  const indexed = Object.values(prices).map(item => ({item, text:priceWords(item)}));
  let searchTimer;
  function reportSearch(query, count) {
    clearTimeout(searchTimer);
    if (!query) return;
    searchTimer = setTimeout(() => {
      document.dispatchEvent(new CustomEvent('store:action', {
        detail:{action:'search', page:location.pathname.split('/').pop(), count}
      }));
    }, 650);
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
  document.querySelectorAll('[data-search]').forEach(trigger => trigger.addEventListener('click', event => {
    event.preventDefault();
    if (search) {
      search.scrollIntoView();
      search.querySelector('input').focus();
    } else select('#finder').showModal();
  }));

  const finder = select('#finder input');
  finder.addEventListener('input', () => {
    const terms = words(finder.value);
    const results = select('.suggestions');
    results.replaceChildren();
    if (!terms.length) return;
    for (const [key, [path, title, description]] of Object.entries(window.priceList.sections)) {
      const priced = indexed.some(({item,text}) => item.category === key && itemMatch(item,text,terms));
      if (!priced && !categoryMatch(key, words([title,description,extra[key]].join(' ')),terms)) continue;
      const link = document.createElement('a');
      link.href = queryLink(path + '.html', finder.value.trim(), priced ? 'prices' : 'tableware');
      const img = document.createElement('img');
      img.alt = '';
      img.src = 'img/shop/' + key + '.webp';
      link.append(img, title);
      results.append(link);
      if (results.childElementCount === 4) break;
    }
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
          card.querySelector('p').textContent, card.dataset.words, extra[card.id]].join(' ')),
        rows: indexed.filter(({item}) => item.category === card.id)
      };
    });
    let group = filters.find(btn => btn.dataset.filter === params.get('group'))?.dataset.filter || '';
    function filter() {
      const query = input.value.trim();
      const terms = words(query);
      let count = 0;
      cards.forEach(({card, text, rows, link, label, path}) => {
        const priced = rows.some(({item,text}) => itemMatch(item,text,terms));
        card.hidden = Boolean(group && !group.split(' ').includes(card.id)) ||
          !(priced || categoryMatch(card.id, text, terms));
        if (card.hidden) return;
        count++;
        link.href = queryLink(path, query, priced ? 'prices' : 'tableware');
        link.firstChild.textContent = query && !priced ? 'Уточнить цену ' : label;
        card.querySelector('.tile').href = query ? link.href : path;
      });
      filters.forEach(btn => btn.setAttribute('aria-pressed', btn.dataset.filter === group));
      select('.results').textContent = count ? 'Категорий найдено: ' + count :
        'Совпадений нет. Попробуйте другое название или уточните наличие.';
      select('#ask-store').hidden = !!count;
      select('#price-search').hidden = !query || !indexed.some(({item,text}) => itemMatch(item,text,terms));
      select('#price-search').href = queryLink('price.html', query, 'prices');
      reset.hidden = !group && !query;
      reportSearch(query,count);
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

  // Keep the requested characteristic when the exact variant has no price row.
  const variants = [...document.querySelectorAll('.variant input')];
  for (const field of variants) field.parentElement.hidden = false;
  if (variants.length && location.hash === '#tableware' && initialQuery) {
    const terms = words(initialQuery);
    const ranked = variants.map(field => {
      const info = field.closest('.item-info');
      const title = info.querySelector('h3').textContent;
      const tokens = words(title + ' ' + (title === 'Тортницы' ? 'коробка' : ''));
      // Read fields separately: textContent of the parent joins "пакеты" and "20 л".
      const description = words(info.querySelector('p').textContent);
      const option = [...(field.list?.options || [])].find(o =>
        terms.some(t => /\d/.test(t) && words(o.value).includes(t)));
      const score = terms.filter(t => matches(tokens, [t])).length * 3 +
        terms.filter(t => matches(description, [t])).length + (option ? 2 : 0);
      return {field, score, option};
    }).sort((a,b) => b.score - a.score);
    const best = ranked[0];
    if (best.score > 0) {
      const {option} = best;
      best.field.value = option && !terms.some(t => ['кофе','горяч','холод'].some(prefix => t.startsWith(prefix))) ?
        option.value : initialQuery.slice(0,80);
      best.field.closest('.rows>div').classList.add('matched-variant');
      best.field.closest('.rows').prepend(best.field.closest('.rows>div'));
    }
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
      return {row, item, text: item ? priceWords(item) : words(row.textContent)};
    });
    const facets = select('.facets');
    const choices = new Map();
    function makeFacets() {
      choices.clear();
      facets.replaceChildren();
      const sets = new Map();
      if (!group || group.value) {
        for (const {row,item} of rows) {
          if (group && row.dataset.category !== group.value) continue;
          for (const [name,value] of Object.entries(item?.fields || {})) {
            if (!sets.has(name)) sets.set(name,new Set());
            sets.get(name).add(value);
          }
        }
      }
      for (const [name, values] of sets) {
        if (values.size < 2) continue;
        const field = document.createElement('select');
        field.setAttribute('aria-label',name);
        field.add(new Option(name,''));
        for (const value of [...values].sort((a,b) => a.localeCompare(b,'ru',{numeric:true}))) {
          field.add(new Option(value,value));
        }
        field.addEventListener('change', () => filter(true));
        choices.set(name,field);
        facets.append(field);
      }
      facets.hidden = !choices.size;
    }
    const comparison = select('#comparison');
    const chosen = new Map();
    function showComparison() {
      comparison.hidden = !chosen.size;
      comparison.querySelector('summary').textContent = 'Сравнить товары · ' + chosen.size + ' из 3';
      const grid = comparison.querySelector('div');
      grid.replaceChildren();
      for (const [toggle,item] of chosen) {
        const card = document.createElement('article');
        const title = document.createElement('h3');
        title.textContent = item.name;
        const price = document.createElement('b');
        price.textContent = item.cents == null ? 'Цена по запросу · ' + item.unit : (item.cents/100).toLocaleString('ru-RU') + ' ₽ / ' + item.unit;
        card.append(title,price);
        for (const [field,value] of Object.entries(item.fields)) {
          const line = document.createElement('p');
          line.textContent = field + ' · ' + value;
          card.append(line);
        }
        const remove = document.createElement('button');
        remove.textContent = 'Убрать';
        remove.onclick = () => { toggle.checked = false; chosen.delete(toggle); showComparison(); };
        card.append(remove);
        grid.append(card);
      }
      for (const input of document.querySelectorAll('.compare input')) {
        input.disabled = chosen.size === 3 && !input.checked;
      }
    }
    for (const {row,item} of rows) {
      if (!item) continue;
      const label = document.createElement('label');
      label.className = 'compare';
      const toggle = document.createElement('input');
      toggle.type = 'checkbox';
      toggle.setAttribute('aria-label','Сравнить — ' + item.name);
      toggle.onchange = () => {
        if (toggle.checked) chosen.set(toggle,item);
        else chosen.delete(toggle);
        showComparison();
      };
      label.append(toggle,'Сравнить');
      row.querySelector('.item-info>div').append(label);
    }
    let count = 12;
    function filter(restart) {
      if (restart) count = 12;
      const query = input.value.trim();
      const terms = words(query);
      let found = 0;
      rows.forEach(({row, item, text}) => {
        const match = (!group?.value || row.dataset.category === group.value) &&
          [...choices].every(([key,field]) => !field.value || item?.fields?.[key] === field.value) &&
          (item ? itemMatch(item,text,terms) : matches(text,terms));
        if (match) found++;
        row.hidden = !match || found > count;
      });
      more.hidden = found <= count;
      reset.hidden = !query && !group?.value && ![...choices.values()].some(field => field.value);
      empty.hidden = !!found;
      empty.querySelector('a').href = queryLink('catalog.html', query, 'search');
      select('.matches').textContent = found ? 'Показано ' + Math.min(found, count) + ' из ' + found :
        'По этим параметрам цен нет.';
      reportSearch(query,found);
      if (location.hash !== '#tableware' || query) syncSearch(query, group?.value);
    }
    input.value = location.hash === '#tableware' ? '' : initialQuery;
    if (group) {
      group.value = params.get('group') || '';
      if (!group.value) group.value = '';
    }
    reset.addEventListener('click', () => {
      input.value = '';
      if (group) group.value = '';
      makeFacets();
      filter(true);
      input.focus();
    });
    input.addEventListener('input', () => filter(true));
    makeFacets();
    group?.addEventListener('change', () => { makeFacets(); filter(true); });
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

})();
