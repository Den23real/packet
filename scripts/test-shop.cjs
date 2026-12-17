// Browser regression cases for the sample price-paket.xls. Never sends a real order.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const playwright = require('playwright-core');
const root = process.env.SHOP_TEST_ROOT || path.resolve(__dirname, '..');
const origin = 'http://localhost:8230';
const engine = process.argv[2] || 'chromium';

async function checkPages(page) {
  const widths = [320, 360, 390, 430, 570, 600, 760, 768, 930, 1024, 1101, 1260, 1440, 1920];
  const pages = fs.readdirSync(root).filter(file => file.endsWith('.html'));
  const axe = require('axe-core');
  for (const file of pages) {
    await page.goto(origin + '/' + file);
    await page.evaluate(() => Promise.all([document.fonts.ready, ...Array.from(document.images, img => {
      img.loading = 'eager';
      return img.decode();
    })]));
    await page.addScriptTag({content: axe.source});
    for (const width of widths) {
      await page.setViewportSize({width, height: 900});
      const failures = await page.evaluate(() => {
        const issues = [];
        if (document.documentElement.scrollWidth > innerWidth) issues.push('page overflow');
        for (const node of document.querySelectorAll('h1,h2:not(.sr-only),h3,.btn,.nav a,.add,.brand,.phone')) {
          if (node.clientWidth && node.scrollWidth > node.clientWidth + 2) issues.push(node.outerHTML.slice(0, 100));
        }
        return issues;
      });
      assert.deepEqual(failures, [], file + ' ' + width + 'px ' + failures.join(', '));
      if (width === 390 || width === 1440) {
        const violations = await page.evaluate(async () => {
          const tags = ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'];
          const report = await axe.run({runOnly: {type: 'tag', values: tags}});
          return report.violations.map(rule => [rule.id, rule.nodes[0].target]);
        });
        assert.deepEqual(violations, [], file + ' ' + width + 'px ' + JSON.stringify(violations));
      }
    }
  }
  console.log(engine, 'PASS', pages.length * widths.length, 'layouts and', pages.length * 2, 'axe scans');
  await page.setViewportSize({width: 390, height: 844});
}

async function checkPriceNames(page) {
  const rows = page.locator('.sku');
  const size = await rows.count();
  assert(size > 0);
  // WebKit throttles history.replaceState after 100 changes in a single document.
  for (let start = 0; start < size; start += 75) {
    if (start) await page.goto(origin + '/price.html');
    const missing = await rows.evaluateAll((nodes, offset) => {
      const input = document.querySelector('.price-tools input');
      const more = document.querySelector('.more');
      return nodes.slice(offset, offset + 75).filter(row => {
        input.value = row.querySelector('h3').textContent.slice(0, input.maxLength);
        input.dispatchEvent(new Event('input', {bubbles:true}));
        for (let n = 0; row.hidden && !more.hidden && n < nodes.length; n += 24) more.click();
        return row.hidden;
      }).map(row => row.querySelector('h3').textContent);
    },start);
    assert.deepEqual(missing, []);
  }
  await page.goto(origin + '/price.html');
  console.log(engine, 'PASS', size, 'product names');
}

async function checkSavedLists(page) {
  const other = await page.context().newPage();
  other.setDefaultTimeout(5000);
  try {
    await other.goto(origin + '/index.html');
    await other.click('.cart-button');
    await other.click('#lists summary');
    await page.click('#lists summary');
    const save = async (tab, title) => {
      await tab.fill('#save-list input',title);
      await tab.click('#save-list button');
    };
    await save(page,'Кофейня');
    await other.getByText('Добавить «Кофейня»', {exact:false}).waitFor();
    await save(other,'Офис');
    await page.getByText('Добавить «Офис»', {exact:false}).waitFor();
    await other.reload();
    await other.click('.cart-button');
    await other.click('#lists summary');
    assert.equal(await other.locator('#saved-lists>div').count(),2);
    const prompt = other.waitForEvent('dialog');
    const overwrite = save(other,'Кофейня');
    const question = await prompt;
    assert.match(question.message(), /Обновить список/);
    await question.dismiss();
    await overwrite;
    other.once('dialog', dialog => dialog.accept());
    await other.getByRole('button',{name:'Удалить список Офис'}).click();
    await page.getByText('Добавить «Офис»', {exact:false}).waitFor({state:'detached'});
    assert.match(await page.innerText('#saved-lists'), /Кофейня/);
  } finally { await other.close(); }
}

async function run(browser) {
  const context = await browser.newContext({viewport: {width: 390, height: 844}});
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.context().route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) {
      errors.push('Unexpected request to ' + url.origin);
      return route.fulfill({body: ''});
    }
    const file = path.resolve(root, url.pathname.slice(1) || 'index.html');
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) {
      errors.push(url.pathname);
      return route.fulfill({status: 404});
    }
    return route.fulfill({path: file});
  });
  const go = file => page.goto(origin + '/' + file);
  const query = page.locator('.price-tools input');
  const mailBody = async () => new URL(await page.getAttribute('#compose', 'href')).searchParams.get('body');
  const results = page.locator('.sku:visible');
  const quantity = page.locator('.quant input').first();
  const click = selector => page.locator(selector).click();
  const snapshot = async name => {
    if (process.env.QA_DIR) await page.screenshot({path: path.join(process.env.QA_DIR, name + '.png')});
  };

  if (process.argv.includes('--full')) await checkPages(page);
  const notice = 'Уточним наличие, количество и цену. Запрос не резервирует товар.';
  await go('contacts.html');
  assert.equal(await page.locator('#map iframe').count(), 0);
  const widget = 'https://yandex.ru/map-widget/v1/**';
  await page.route(widget, route => route.fulfill({contentType:'text/html', body:'Map'}));
  const [request] = await Promise.all([page.waitForRequest(widget), click('#map-preview button')]);
  const params = new URL(request.url()).searchParams;
  assert.equal(params.get('pt'), '39.240414,51.65315,pm2rdm');
  assert.equal(params.get('z'), '18');
  assert(await page.isVisible('#map iframe'));
  assert(await page.isVisible('#map .map-links'));
  await page.unroute(widget);
  assert(await page.isVisible('#seller'));
  await click('footer a[href="privacy.html"]');
  assert.match(await page.innerText('main'), /Политика обработки персональных данных/);
  await click('footer a[href="delivery.html#returns"]');
  assert.match(await page.innerText('#returns'), /14 дней/);
  await go('index.html');
  await click('.mobile-dock [data-search]');
  const finder = page.locator('#finder input');
  await finder.fill('стаканы 200 мл');
  for (const width of [320,360,375,381,390,430,760,761]) {
    await page.setViewportSize({width,height:740});
    assert(await finder.evaluate(el => el.clientWidth >= 150 && el.scrollWidth <= el.clientWidth),
      'Search text clipped at ' + width);
  }
  await page.setViewportSize({width:390,height:844});
  await snapshot('finder');
  await click('#finder .tool');
  await click('.delivery-link');
  await page.waitForURL(/delivery.html#delivery$/);
  assert.match(await page.innerText('#delivery'), /Нужна доставка/);
  await go('price.html');
  if (process.argv.includes('--full')) await checkPriceNames(page);
  assert((await page.innerText('#prices')).includes(notice));
  await page.evaluate(() => document.fonts.ready);
  const button = await results.first().locator('.add').boundingBox();
  assert(button.y + button.height <= 844, 'First price action below fold');
  for (const text of ['майки', 'мусорные мешки', 'фасовка', '0,38х5', 'ЗИП ЛОК 4×6']) {
    await query.fill(text);
    assert(await results.count(), text);
  }
  await query.fill('фольга 30x10');
  assert.equal(await results.count(), 2);
  await query.fill('плёнка');
  assert.doesNotMatch((await results.locator('h3').allTextContents()).join(' '), /пергамент|фольга/i);
  await query.fill('20 л');
  assert.equal(await results.count(), 0);
  assert(await page.isVisible('.no-matches a[href^="tel:"]'));
  await click('.no-matches .link');
  await page.waitForURL(/catalog.html.*#search/);
  assert.match(await page.getAttribute('#musor .link', 'href'), /#tableware$/);
  await click('#musor .link');
  await page.waitForURL(/meshki-musornye.html.*#tableware/);
  assert.equal(await page.locator('.variant input').first().inputValue(),'20 л');
  await page.locator('.rows .add').first().click();
  await click('.cart-button');
  await click('#checkout');
  assert.match(await mailBody(),/Бытовые пакеты · 20 л/);
  await click('#back');
  await click('.remove');
  await go('catalog.html');
  await page.fill('#search input', 'zip-lock 4х6');
  await click('#fasovka .link');
  await page.waitForURL(/pakety-fasovka.html.*#prices/);
  assert((await page.innerText('#prices')).includes(notice));
  assert.equal(await query.inputValue(), 'zip-lock 4х6');
  assert.equal(await results.count(), 1);
  assert.match(await results.innerText(), /4 × 6/);
  await click('header [data-search]');
  await page.fill('#finder input', 'крепыш 120л');
  await click('#finder .btn');
  await page.waitForURL(/catalog.html\?q=/);
  await click('#price-search');
  await page.waitForURL(/price.html.*#prices/);
  await query.fill('крепыш 120 л');
  await page.selectOption('.price-tools select', 'musor');
  await page.reload();
  assert.equal(await query.inputValue(), 'крепыш 120 л');
  assert.equal(await page.inputValue('.price-tools select'), 'musor');
  await click('.clear-prices');
  assert.equal(new URL(page.url()).search, '');
  await query.fill('крепыш 120 л');
  await click('.sku:visible .add');
  await click('.mobile-dock [data-request]');

  for (const value of ['0', '-1', '1.5', '1000000', '']) {
    await quantity.fill(value);
    await click('#checkout');
    assert.equal(await quantity.inputValue(), value);
    assert.equal(await quantity.getAttribute('aria-invalid'), 'true');
    assert(await page.isVisible('.quantity-error'));
    assert.equal(await page.innerText('#sum'), '—');
    assert(!await page.isVisible('#review'));
    assert(await quantity.evaluate(field => field === document.activeElement));
  }
  await snapshot('invalid');
  await quantity.fill('999999');
  assert(await page.isDisabled('.plus'));
  for (const width of [320, 366, 375, 390, 430, 768]) {
    await page.setViewportSize({width, height: 844});
    assert(await page.locator('#quote').evaluate(dialog => dialog.scrollWidth <= dialog.clientWidth), 'Cart overflow ' + width);
  }
  await page.setViewportSize({width: 390, height: 844});
  await quantity.fill('2');
  assert((await page.innerText('.cart-actions')).includes(notice));
  assert.equal(await page.innerText('#sum'), 'По запросу');
  await click('#checkout');
  assert.match(await page.innerText('#review'), /КРЕПЫШ.*2 рулона.*уточнить цену/);
  assert((await page.innerText('#review')).includes(notice));
  assert(!await page.isChecked('#delivery-request'));
  assert.doesNotMatch(await mailBody(), /Нужна доставка/);
  await click('#delivery-request');
  assert(await page.isVisible('#delivery-instructions'));
  assert.match(await mailBody(), /Нужна доставка/);
  await page.fill('#address', 'Воронеж, тестовый адрес');
  const today = await page.getAttribute('#delivery-date','min');
  assert.equal(today, new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Moscow'}).format(new Date()));
  await page.fill('#delivery-date','2020-01-02');
  assert(await page.isVisible('#date-error'));
  assert(await page.isDisabled('#copy'));
  assert.equal(await page.getAttribute('#compose','href'),null);
  await click('#clear-date');
  assert.doesNotMatch(await mailBody(), /Желаемая дата/);
  // Simulate a draft restored from an earlier day.
  await page.evaluate(() => sessionStorage.setItem('upakovka.cart.v2.delivery.details',
    JSON.stringify(['Воронеж, тестовый адрес','2020-01-02'])));
  await page.reload();
  await click('.cart-button');
  await click('#checkout');
  assert(await page.isVisible('#date-error'));
  assert.equal(await page.getAttribute('#compose','href'),null);
  await page.fill('#delivery-date',today);
  assert((await mailBody()).includes(today.split('-').reverse().join('.')));
  assert.match(await mailBody(), /тестовый адрес/);
  assert.equal(await page.textContent('#sum'), 'По запросу');
  await snapshot('delivery-request');
  await page.fill('#notes', 'Нужен счёт');
  await page.keyboard.press('Escape');
  await go('odnorazovaya-posuda.html');
  await page.locator('.rows .add').first().click();
  await click('.mobile-dock [data-request]');
  await click('#checkout');
  assert.equal(await page.inputValue('#notes'), 'Нужен счёт');
  assert(await page.isChecked('#delivery-request'));
  assert.equal(await page.inputValue('#address'),'Воронеж, тестовый адрес');
  await click('#pickup');
  assert.doesNotMatch(await mailBody(), /тестовый адрес|Желаемая дата/);
  assert.doesNotMatch(await mailBody(), /Нужна доставка/);
  assert.match(await page.innerText('#summary'), /Стоимость уточнит магазин/);
  const draft = new URL(await page.getAttribute('#compose', 'href')).searchParams.get('body');
  assert(draft.includes('уточнить наличие и рассчитать стоимость товаров'));
  for (const part of ['Нужен счёт', 'уточнить цену', 'КРЕПЫШ']) assert(draft.includes(part));
  assert.doesNotMatch(draft, /₽|НДС|NaN/);
  assert(await page.isVisible('#review a[href="privacy.html"]'));
  await snapshot('review');
  await click('#write');
  assert(await page.locator('#compose').evaluate(node => node === document.activeElement));
  await click('#delivery-request');
  await page.fill('#notes', 'Я'.repeat(650));
  assert.equal(await page.getAttribute('#compose', 'href'), null);
  await click('#write');
  assert(await page.locator('#show-text').evaluate(node => node === document.activeElement));
  await click('#show-text');
  assert((await page.inputValue('#manual')).includes('Я'.repeat(650)));
  assert.match(await page.inputValue('#manual'), /Нужна доставка/);
  await click('#pickup');
  assert(!await page.isVisible('#manual'));
  await page.fill('#notes', 'Счёт');
  assert(await page.isVisible('#compose'));
  assert(!await page.isVisible('#manual'));
  await click('#delivery-request');
  await click('#back');
  await quantity.fill('0');
  await page.locator('.remove').last().click();
  assert(await page.locator('.remove').evaluate(button => button === document.activeElement));
  assert.equal(await quantity.inputValue(), '0');
  await click('.remove');
  assert(await page.isVisible('#empty'));
  assert.equal(await page.inputValue('#notes'), '');
  assert(!await page.isChecked('#delivery-request'));
  await go('catalog.html');
  for (const [q,key] of [
    ['стаканчики','cups'],['одноразовые стаканы','cups'],['стаканы для кофе','cups'],
    ['кофе','cups'],['скотч','tape'],['салфетки','paper'],['фольга','film'],
    ['контейнер 500 мл','containers'],['коробки для торта','containers'],['пищевая пленка','film']
  ]) {
    await page.fill('#search input',q);
    assert(await page.isVisible('#'+key), q);
    if (['скотч','кофе'].includes(q)) assert.equal(await page.locator('.listing .card:visible').count(),1);
  }
  await page.fill('#search input','стаканы 200 мл');
  await click('#cups .link');
  await page.waitForURL(/posuda.html.*#tableware/);
  const option = page.locator('.variant input').first();
  assert.equal(await option.inputValue(),'200 мл');
  await snapshot('cups');
  await page.locator('.rows .add').first().click();
  await option.fill('500 мл');
  await page.locator('.rows .add').first().click();
  await click('.mobile-dock [data-request]');
  assert.equal(await page.locator('.cart-line').count(),2);
  await quantity.fill('50');
  await checkSavedLists(page);
  await click('#checkout');
  assert.match(await mailBody(),/200 мл — 50 шт/);
  assert.match(await mailBody(),/500 мл — 1 шт/);
  await click('#back');
  await page.locator('.remove').first().click();
  await click('.remove');
  await page.keyboard.press('Escape');
  await go('index.html');
  await click('.mobile-dock [data-request]');
  await click('#lists summary');
  await page.locator('#saved-lists button').first().click();
  assert.equal(await quantity.inputValue(),'50');
  await page.locator('.remove').first().click();
  await click('.remove');
  await page.keyboard.press('Escape');
  await click('.kit-options button:first-child');
  assert(await page.locator('.kit-items button').isDisabled());
  await page.locator('.kit-items input').first().check();
  await click('.kit-items button');
  assert.equal(await page.locator('.cart-line').count(),1);
  await click('.remove');
  await page.keyboard.press('Escape');
  await go('price.html');
  await page.selectOption('.price-tools select','mayka');
  await page.selectOption('.facets [aria-label="Толщина"]','13 мкм');
  const expected = await results.locator('h3').allTextContents();
  assert(expected.length);
  await page.selectOption('.facets [aria-label="Толщина"]','');
  for (const text of ['13 мкм','13мкм','13мк','13 мкр']) {
    await query.fill(text);
    assert.deepEqual(await results.locator('h3').allTextContents(),expected);
  }
  await click('.clear-prices');
  await query.fill('Скотч Фешн');
  assert.match(await results.innerText(), /Скотч Фешн/);
  for (const q of ['скотч','кофе','салфетки']) {
    await query.fill(q);
    assert.equal(await results.count(),0);
  }
  await query.fill('пакеты 60 л');
  assert.equal(await results.count(),4);
  await click('.clear-prices');
  await page.selectOption('.price-tools select','musor');
  await page.selectOption('.facets [aria-label="Объём"]','60 л');
  assert.equal(await results.count(),4);
  await results.nth(0).locator('.compare input').check();
  await results.nth(1).locator('.compare input').check();
  await click('#comparison summary');
  assert.equal(await page.locator('#comparison article').count(),2);
  await go('price.html?q=майка+сердце+27х47');
  assert.match(await results.innerText(),/По запросу/);
  assert.doesNotMatch(await results.innerText(), /₽|NaN/);
  await snapshot('pack');
  await click('.sku:visible .add');
  await click('.mobile-dock [data-request]');
  await click('.batch');
  assert.equal(await quantity.inputValue(),'100');
  assert.equal(await page.innerText('#sum'),'По запросу');
  await snapshot('basket');
  await page.keyboard.press('Escape');
  // A fresh sheet must restore amounts, including for previously saved rows.
  const priceScript = '**/js/prices.js*';
  await page.route(priceScript, route => route.fulfill({contentType:'application/javascript',
    body:fs.readFileSync(path.join(root,'js/prices.js'),'utf8') +
      '\nfor (const item of Object.values(window.priceList.items)) item.cents = 135;'}));
  await go('index.html');
  await click('.mobile-dock [data-request]');
  assert.equal(await page.innerText('#sum'), '135 ₽');
  await click('#checkout');
  assert.match(await mailBody(), /135 ₽/);
  await page.unroute(priceScript);
  // Simulate deployment configuration and a failed request followed by an acknowledgement.
  let fail = true;
  await page.route('**/api/orders', route => {
    const data = route.request().postDataJSON();
    assert(data.contact && data.body);
    return route.fulfill({status:fail ? 503 : 201,json:fail ? {} : {number:'ABC1234567'}});
  });
  await page.route(/\/(business|index)\.html$/, route => {
    const html = fs.readFileSync(path.join(root,new URL(route.request().url()).pathname.slice(1)),'utf8');
    return route.fulfill({contentType:'text/html',body:html.replace('data-orders="email"', 'data-orders="api"')});
  });
  await go('index.html');
  await click('.mobile-dock [data-request]');
  await click('#checkout');
  assert(!await page.locator('#send-cart input[name=name]').evaluate(input => input.required));
  await page.fill('#send-cart input[name=contact]','test@example.org');
  await click('#delivery-request');
  await page.fill('#delivery-date','2020-01-02');
  await click('#send-cart button');
  assert(await page.isVisible('#date-error'));
  assert.equal(await page.innerText('#send-cart [role=status]'),'');
  await click('#clear-date');
  await click('#send-cart button');
  await page.waitForFunction(()=>document.querySelector('#send-cart [role=status]').textContent.includes('не удалось'));
  assert.equal(await page.innerText('#sum'),'По запросу');
  fail = false;
  await click('#send-cart button');
  await page.locator('#accepted').waitFor();
  assert.match(await page.innerText('#accepted'), /ABC1234567/);
  await go('business.html');
  await page.fill('[name=goods]','Счёт за 50 стаканов');
  await page.fill('#send-business input[name=name]','Тест');
  await page.fill('#send-business input[name=contact]','test@example.org');
  await click('#send-business button[type=submit]');
  await page.waitForFunction(()=>document.querySelector('#send-business [role=status]').textContent.includes('ABC1234567'));
  console.log(engine,'PASS intent, distinct sizes, repeat purchase, bundles, comparison, unit pricing, simulated submissions');
  await page.route('**/js/prices.js*', route => route.fulfill({contentType:'application/javascript', body:''}));
  await go('price.html');
  assert(await page.isVisible('.order-fallback a[href^="tel:"]'));
  assert(!await page.isVisible('.cart-button'));
  assert.deepEqual(errors, []);
  console.log(engine, 'PASS search, filters, invalid quantities, totals, order review, notes, manual draft, fallback');
}

(async () => {
  const browser = await playwright[engine].launch(engine === 'chromium' ? {channel:'chrome'} : {});
  try { await run(browser); } finally { await browser.close(); }
})().catch(error => {console.error(error); process.exitCode = 1;});
