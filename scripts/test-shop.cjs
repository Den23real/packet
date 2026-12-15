// Browser regression cases for the sample price-paket.xls. Never sends a real order.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const playwright = require('playwright-core');
const root = path.resolve(__dirname, '..');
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

async function run(browser) {
  const page = await browser.newPage({viewport: {width: 390, height: 844}});
  page.setDefaultTimeout(5000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.context().route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.fulfill({body: ''});
    const file = path.resolve(root, url.pathname.slice(1) || 'index.html');
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) {
      errors.push(url.pathname);
      return route.fulfill({status: 404});
    }
    return route.fulfill({path: file});
  });
  const go = file => page.goto(origin + '/' + file);
  const query = page.locator('.price-tools input');
  const results = page.locator('.sku:visible');
  const quantity = page.locator('.quant input').first();
  const click = selector => page.locator(selector).click();
  const snapshot = async name => {
    if (process.env.QA_DIR) await page.screenshot({path: path.join(process.env.QA_DIR, name + '.png')});
  };

  if (process.argv.includes('--full')) await checkPages(page);
  const notice = 'Цены на сайте примерные. Точные цены подтвердим при согласовании заказа.';
  await go('index.html');
  await click('.delivery-link');
  await page.waitForURL(/delivery.html#delivery$/);
  assert.match(await page.innerText('#delivery'), /Нужна доставка/);
  await go('price.html');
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
  await page.fill('#search input', 'zip-lock 4х6');
  await click('#fasovka .link');
  await page.waitForURL(/pakety-fasovka.html.*#prices/);
  assert((await page.innerText('#prices')).includes(notice));
  assert.equal(await query.inputValue(), 'zip-lock 4х6');
  assert.equal(await results.count(), 1);
  assert.match(await results.innerText(), /4 × 6/);
  await click('[data-search]');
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
  await click('.floating');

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
  assert.equal(await page.innerText('#sum'), '134 ₽');
  await click('#checkout');
  assert.match(await page.innerText('#review'), /КРЕПЫШ.*2 рулона.*134 ₽/);
  assert((await page.innerText('#review')).includes(notice));
  const mailBody = async () => new URL(await page.getAttribute('#compose', 'href')).searchParams.get('body');
  assert(!await page.isChecked('#delivery-request'));
  assert.doesNotMatch(await mailBody(), /Нужна доставка/);
  await click('#delivery-request');
  assert(await page.isVisible('#delivery-instructions'));
  assert.match(await mailBody(), /Нужна доставка/);
  await page.fill('#notes', 'Воронеж, тестовый адрес');
  assert.match(await mailBody(), /тестовый адрес/);
  assert.equal(await page.textContent('#sum'), '134 ₽');
  await snapshot('delivery-request');
  await page.fill('#notes', 'Нужен счёт');
  await page.keyboard.press('Escape');
  await go('odnorazovaya-posuda.html');
  await page.locator('.rows .add').first().click();
  await click('.floating');
  await click('#checkout');
  assert.equal(await page.inputValue('#notes'), 'Нужен счёт');
  assert(await page.isChecked('#delivery-request'));
  await click('#delivery-request');
  assert.doesNotMatch(await mailBody(), /Нужна доставка/);
  assert.match(await page.innerText('#summary'), /Без цены — 1/);
  const draft = new URL(await page.getAttribute('#compose', 'href')).searchParams.get('body');
  assert(draft.includes('точные цены при согласовании заказа'));
  for (const part of ['Нужен счёт', '134 ₽', 'уточнить цену', 'КРЕПЫШ']) assert(draft.includes(part));
  await snapshot('review');
  await click('#delivery-request');
  await page.fill('#notes', 'Я'.repeat(650));
  assert.equal(await page.getAttribute('#compose', 'href'), null);
  await click('#show-text');
  assert((await page.inputValue('#manual')).includes('Я'.repeat(650)));
  assert.match(await page.inputValue('#manual'), /Нужна доставка/);
  await click('#delivery-request');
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
