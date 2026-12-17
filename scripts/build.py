"""Generate the static storefront. Run python3 scripts/build.py from any directory."""
from datetime import date, datetime
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path

from icons import icon
from legal import privacy, returns, seller_details
from merchandise import enrich, price_description, variant_input
from pricing import load
from products import products
from thumbnails import thumbnail

root = Path(__file__).resolve().parents[1]
store = json.loads((root / 'scripts/store.json').read_text())
registration = store.pop('registration')
ogrnip = registration['ogrnip']
if (len(ogrnip) != 15 or not ogrnip.isdecimal() or not ogrnip.startswith('3')
        or int(ogrnip[:-1]) % 13 % 10 != int(ogrnip[-1])):
    raise ValueError('Проверьте ОГРНИП в store.json по выписке ЕГРИП. Номер отдельной записи ГРН не подходит.')
origin = store['url']
header = (root / 'partials/header.html').read_text().strip()
footer = (root / 'partials/footer.html').read_text().strip()
urls = []
catalog = {row[0]: row for row in products}
source, conditions, prices = load(root / 'price')
print(f'{source.name} — {conditions}, позиций: {len(prices)}')
issued = datetime.strptime(conditions.split(' · ')[-1], '%d.%m.%Y').date()
stale = not 0 <= (date.today() - issued).days <= 90
if stale:
    print('::warning::Дата прайса вне последних 90 дней. Публикуем ассортимент без сумм.')
    conditions = 'Цены по запросу'
    for product in prices.values():
        product['cents'] = None
direct = os.getenv('SHOP_DIRECT') == '1'
metrics = os.getenv('SHOP_METRICS') == '1'
for product in prices.values():
    enrich(product)
price_data = json.dumps({
    'conditions': conditions, 'items': prices,
    'sections': {key: values[1:4] for key, values in catalog.items()},
    'categories': {key: values[2] for key, values in catalog.items()}
}, ensure_ascii=False)
search_revision = sha256((root / 'js/search.js').read_bytes()).hexdigest()[:12]
styles_revision = sha256((root / 'css/style.css').read_bytes()).hexdigest()[:12]
shop_revision = sha256((root / 'js/shop.js').read_bytes()).hexdigest()[:12]
revision = sha256(price_data.encode()).hexdigest()[:12]
(root / 'js/prices.js').write_text('window.priceList = ' + price_data + ';\n')
coords = store['geo']
destination = f"{coords['latitude']},{coords['longitude']}"
arrow = icon('arrow')
phone = '<a class="btn outline" href="tel:+74732222005">' + icon('phone') + 'Позвонить</a>'
route = f'<a class="link" href="{store["hasMap"]}" target="_blank" rel="noopener noreferrer">Открыть в Яндекс Картах {icon("up")}</a>'
gis_link = f'<a class="link" href="https://go.2gis.com/q3J7Y" target="_blank" rel="noopener noreferrer">Открыть в 2ГИС {icon("up")}</a>'
to_catalog = f'<a class="btn dark" href="catalog.html">Перейти в каталог {arrow}</a>'


def price_link(label='Цены и расчёт', style='outline'):
    return f'<a class="btn {style}" href="price.html">{icon("file")}{label}</a>'


def page(slug, name, title, description, body, product=None):
    url = origin + (slug + '.html' if slug != 'index' else '')
    urls.append(url)
    cover = {'catalog': 'shopfloor', 'price': 'counter', 'business': 'business',
             'delivery': 'delivery', 'contacts': 'contacts'}.get(slug, product or 'storefront')
    image = origin + 'img/shop/' + cover + '.webp'
    title, description = escape(title), escape(description)
    site = {'@type': 'WebSite', '@id': origin + '#website', 'name': store['name'],
            'url': origin, 'inLanguage': 'ru', 'publisher': {'@id': store['@id']}}
    graph = [store, site, {
        '@type': 'CollectionPage' if slug == 'catalog' else 'WebPage',
        'name': title, 'url': url, 'inLanguage': 'ru',
        'about': {'@id': store['@id']}, 'isPartOf': {'@id': site['@id']}
    }]
    crumbs = ''
    if slug != 'index':
        trail = [('Главная', 'index.html')]
        if product:
            trail.append(('Каталог', 'catalog.html'))
        crumbs = '<nav class="crumbs" aria-label="Хлебные крошки">' + ''.join(
            f'<a href="{href}">{text}</a><span aria-hidden="true">/</span>' for text, href in trail) + name + '</nav>'
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': text, 'item': origin + (href if i > 1 else '')}
            for i, (text, href) in enumerate(trail + [(name, slug + '.html')], 1)]})
    if slug == 'catalog':
        graph.append({'@type':'ItemList', 'itemListElement': [
            {'@type':'ListItem','position':i,'name':item[2],'url':origin + item[1] + '.html'}
            for i,item in enumerate(products, 1)]})
    schema = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False, indent=2)
    (root / (slug + '.html')).write_text(f'''<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="referrer" content="no-referrer">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <link rel="canonical" href="{url}">
  <meta name="theme-color" content="#ffffff">
  <meta name="robots" content="index, follow, max-image-preview:large">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="ru_RU">
  <meta property="og:site_name" content="Упаковка">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{image}">
  <meta property="og:image:alt" content="Упаковка в Воронеже — {name}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{description}">
  <meta name="twitter:image" content="{image}">
  <link rel="icon" href="favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="img/shop/apple-touch-icon.png">
  <link rel="stylesheet" href="css/style.css?v={styles_revision}">
  <script type="application/ld+json">
{schema}
  </script>
  <script src="js/header-nav.js" defer></script>
  <script src="js/prices.js?v={revision}" defer></script>
  <script src="js/search.js?v={search_revision}" defer></script>
  <script src="js/shop.js?v={shop_revision}" defer></script>
</head>
<body data-orders="{'api' if direct else 'email'}" data-metrics="{int(metrics)}">
<a class="skip" href="#main">К содержанию</a>
{header}
<main id="main" class="container">
{crumbs}
{body}
</main>
{footer}
{dialogs}
</body>
</html>
''')


price_notice = 'Уточним наличие, количество и цену. Запрос не резервирует товар.'
privacy_link = '<a class="link" href="privacy.html" target="_blank" rel="noopener noreferrer">Как мы обрабатываем данные</a>'

dialogs = f'''
<nav class="mobile-dock" hidden aria-label="Быстрые действия">
  <a href="index.html">{icon('home')}Главная</a><a href="catalog.html">{icon('grid')}Каталог</a>
  <button data-search>{icon('search')}Поиск</button><button data-request>{icon('cart')}Корзина <b id="dock-count" hidden></b></button>
</nav>
<div class="cart-notice" hidden><span role="status" id="cart-status"></span><button data-request>В корзину →</button></div>
<button type="button" class="btn dark floating" data-request hidden>{icon("cart")} Открыть корзину <strong id="total"></strong></button>
<template id="cart-line">
  <div class="cart-line">
    <div class="item-info"><img class="mini" src="img/items/parcel.webp" alt="" width="160" height="160"><strong></strong></div><button class="tool remove">{icon("close")}</button>
    <small></small>
    <div class="line-amount"><div class="quant"><button class="minus" aria-label="Уменьшить количество">−</button>
    <input required type="number" inputmode="numeric" min="1" max="999999" step="1">
    <button class="plus" aria-label="Увеличить количество">+</button><span class="unit"></span></div>
    <b></b></div><small class="quantity-error" hidden>Введите целое число от 1 до 999 999.</small>
  </div>
</template>
<dialog id="quote" aria-labelledby="quote-title">
  <form method="dialog"><button class="tool" aria-label="Закрыть">{icon("close")}</button></form>
  <h2 id="quote-title">Корзина</h2>
  <div id="empty"><p>Здесь появятся выбранные товары. Откройте цены и нажмите «В корзину» рядом с нужным размером.</p>
    <div class="actions">{price_link("Выбрать товары","dark")}{phone}</div></div>
  <details id="lists"><summary>Мои списки закупок {icon('plus')}</summary>
    <p>Списки хранятся в этом браузере. Не указывайте личные данные в названии. {privacy_link}</p>
    <form id="save-list"><input required maxlength="45" placeholder="Например, для офиса" aria-label="Название списка"><button class="link">Сохранить</button></form>
    <div id="saved-lists"></div>
  </details>
  <div id="filled" hidden>
    <div id="basket">
      <p>Корзина служит для запроса расчёта. Розничная покупка — после осмотра в магазине.</p>
      <div id="selection"></div>
      <p class="terms">{escape(conditions)}.</p>
      <div id="extras" hidden></div>
      <div class="cart-actions">
        <div class="bill"><b>Стоимость</b><strong id="sum"></strong></div>
        <p class="terms">{price_notice}</p>
        <p id="unpriced"></p>
        <div class="actions"><button id="checkout" class="btn dark">Запросить расчёт {arrow}</button><button class="btn outline" id="continue">Продолжить выбор</button></div>
      </div>
    </div>
    <div id="review" hidden>
      <button class="link" id="back">← Изменить корзину</button>
      <div class="order-summary">
        <p id="summary"></p>
        <p class="terms">{price_notice}</p>
        <details id="order-details"><summary>Список товаров {icon("plus")}</summary><ul id="order-lines"></ul></details>
      </div>
      <div class="channels"><a href="tel:+74732222005">{icon('phone')}Позвонить</a><button type="button" id="write">{icon('mail')}Написать</button></div>
      <p class="terms">Розничная покупка — после осмотра в магазине. {privacy_link}</p>
      <fieldset class="receipt"><legend>Способ получения</legend>
        <label><input type="radio" name="receive" id="pickup" checked>Самовывоз</label>
        <label><input type="radio" name="receive" id="delivery-request">Нужна доставка</label>
      </fieldset>
      <p id="pickup-hint">Воронеж, Ленинский проспект, 73а</p>
      <div id="delivery-instructions" hidden>
        <p>Доставка оплачивается отдельно. Стоимость и срок согласуем с вами.</p>
        <label>Город или район<input id="address" maxlength="100" autocomplete="off" placeholder="Без улицы и номера дома"></label>
        <label>Желаемая дата (необязательно)<input type="date" id="delivery-date"></label>
        <p id="date-error" hidden><span id="date-message" role="alert">Выберите сегодняшнюю или более позднюю дату.</span> <button type="button" id="clear-date">Убрать дату</button></p>
      </div>
      <a class="phone" href="tel:+74732222005">{icon("phone")}+7 (473) 222-20-05</a>
      <p class="terms">Можно позвонить и назвать товары. Пн–Пт 9:00–18:00, Сб 9:00–14:00.</p>
      <label for="notes">Комментарий к запросу</label>
      <textarea id="notes" rows="2" maxlength="800" placeholder="Например, нужен счёт для организации"></textarea>
      <form class="send-request" id="send-cart" hidden>
        <label>Имя (необязательно)<input name="name" autocomplete="name" maxlength="80"></label>
        <label>Телефон или почта<input name="contact" maxlength="150" required></label>
        <button class="btn dark">Отправить запрос</button>
        <p role="status"></p>
      </form>
      <p id="mail-hint"></p>
      <div class="actions"><a class="btn dark" id="compose" href="mailto:pakety@intercon.ru">{icon('mail')}Открыть почту</a>
      <button class="btn dark" id="show-text" hidden>Показать текст запроса</button>
      <button class="btn outline" id="copy">Скопировать запрос</button></div>
      <p>Адрес магазина — <strong>pakety@intercon.ru</strong></p>
      <textarea aria-label="Текст для копирования" id="manual" hidden readonly rows="6"></textarea>
    </div>
  </div>
  <div id="accepted" hidden><h3></h3><p>Магазин свяжется с вами для согласования стоимости и наличия.</p></div>
  <p role="status" id="feedback"></p>
</dialog>
<dialog id="finder" aria-labelledby="find-title">
  <form method="dialog"><button class="tool" aria-label="Закрыть">{icon("close")}</button></form>
  <h2 id="find-title">Поиск по каталогу</h2>
  <form action="catalog.html" class="searchbar">{icon("search")}<input type="search" name="q" aria-label="Название или размер" placeholder="Товар или размер" maxlength="100" enterkeyhint="search" autofocus>
  <button class="btn dark">Найти</button></form>
  <div class="suggestions" aria-live="polite"></div>
  <p>Например, «zip-lock», «мешки 120 л» или «пергамент».</p>
</dialog>'''


def heading(text, label='Весь каталог', href='catalog.html'):
    return f'<div class="section-head"><h2>{text}</h2><a class="link" href="{href}">{label} {arrow}</a></div>'


def miniature(picture):
    return f'<img class="mini" src="img/items/{picture}.webp" width="160" height="160" alt="" loading="lazy">'


def add(title, uid=''):
    return (f'<button hidden class="add" data-add="{escape(title)}" data-id="{uid}" '
            f'aria-label="В корзину — {escape(title)}">{icon("cart")}<span>В корзину</span></button>')


fallback = '''<p class="order-fallback">Уточните цену по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>
или напишите на <a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>. Укажите название и количество.</p>'''


def price_rows(key=None):
    rows = []
    for uid, item in prices.items():
        category = item['category']
        if key and key != category:
            continue
        name = item['name']
        group = item['group'].capitalize()
        cents = item['cents']
        amount = 'По запросу' if cents is None else str(cents // 100) + (f',{cents%100:02}' if cents % 100 else '') + ' ₽'
        caption = catalog[category][2] if category in catalog else group
        if category == 'bags' and 'ручкой' in group:
            caption = group
        rows.append(f"""<div class="sku" data-category="{category}">
  <div class="item-info">{miniature(item['picture'])}<div><small>{escape(caption)}</small>{price_description(item)}</div></div>
  <strong>{amount} <small>/ {escape(item['unit'])}</small></strong>
  {add(name,uid)}
</div>""")
    if not rows:
        return ''
    options = ''.join(f'<option value="{k}">{v[2]}</option>' for k,v in catalog.items()
                      if any(row['category']==k for row in prices.values()))
    if any(row['category']=='other' for row in prices.values()):
        options += '<option value="other">Другие товары</option>'
    groups = '' if key else f'<select aria-label="Категория"><option value="">Все категории</option>{options}</select>'
    title = '<h2>Цены и расчёт</h2>' if key else '<h2 class="sr-only">Позиции прайса</h2>'
    search_label = 'Поиск в категории' if key else 'Поиск по прайсу'
    placeholder = 'Поиск в категории' if key else 'Товар, марка или размер'
    return f"""<section class="pricelist" id="prices">
{title}
<p class="terms">{escape(conditions)}</p>
<p>{price_notice} {('<a href="mailto:pakety@intercon.ru?subject=Прайс">Запросить свежий прайс</a> · ' if stale else '')}Розничная покупка — после осмотра в магазине.</p>
{fallback}
<div class="price-tools" hidden>
  <label class="searchbar">{icon("search")}<input type="search" aria-label="{search_label}" placeholder="{placeholder}" maxlength="100"></label>{groups}
</div>
<div class="facets" hidden></div>
<div class="search-status"><p role="status" class="matches"></p><button class="clear-prices" hidden>Сбросить фильтры</button></div>
<div class="no-matches" hidden><a class="link" href="catalog.html">Искать во всём каталоге {arrow}</a>
<a href="tel:+74732222005">Уточнить по телефону</a></div>
<details id="comparison" hidden><summary>Сравнить товары</summary><div></div></details>
<div class="price-rows">{''.join(rows)}</div>
<button class="btn outline more" hidden>Показать ещё</button>
</section>"""


def tiles(keys, detailed=False):
    items = []
    for index, key in enumerate(keys):
        _, slug, name, description, advice, variants = catalog[key]
        tile_name = 'Плёнка и фольга' if key == 'film' else name
        loading = 'eager' if index < 4 else 'lazy'
        keywords = name+' '+' '.join(title+' '+text for title,text in variants)
        priced = [row for row in prices.values() if row['category'] == key]
        target, label = ('prices','Цены и расчёт') if priced else ('tableware','Выбрать товар')
        info = f'<p>{description}</p><a class="link" href="{slug}.html#{target}">{label} {arrow}</a>' if detailed else ''
        search = f' data-words="{escape(keywords)}"' if detailed else ''
        items.append(f'''<article class="card"{search} id="{key}">
  <a class="tile {key}" href="{slug}.html">
    <h3>{tile_name}</h3><span>{icon("up")}</span>
    <img src="img/shop/{key}.webp" width="504" height="504" loading="{loading}" decoding="async" alt="">
  </a>{info}
</article>''')
    return '<div class="card-grid">' + '\n'.join(items) + '</div>'


def links(keys):
    return ''.join(f'<a href="{catalog[k][1]}.html">{catalog[k][2]} {icon("up")}</a>' for k in keys.split())


def faq(rows):
    return '<section class="faq"><h2>Частые вопросы</h2>' + ''.join(
        f'<details><summary>{q}{icon("plus")}</summary><p>{a}</p></details>' for q,a in rows) + '</section>'


def blocks(rows):
    return '<div class="blocks">' + ''.join(
        f'<div class="box"><h2>{q}</h2><p>{a}</p></div>' for q,a in rows) + '</div>'


shop_address = 'Ленинский проспект, 73а<br>Остановка «Гвардейская»'
shop_hours = 'Пн–Пт с 9:00 до 18:00 без перерыва<br>Суббота с 9:00 до 14:00<br>Воскресенье — выходной'
store_details = f'''
  <div><h2>Магазин в Воронеже</h2><p>{shop_address}</p><div class="map-links">{route}{gis_link}</div></div>
  <div><h3>Часы работы</h3><p>{shop_hours}</p></div>
  <div><h3>Телефон и почта</h3><p><a class="phone" href="tel:+74732222005">+7 (473) 222-20-05</a><br><a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a></p></div>
'''
shop = f'<section class="store split">{store_details}</section>'
cta = f'''<section class="cta"><div><h2>Как узнать цену</h2>
<p>Добавьте товары в корзину и отправьте список по почте или позвоните в магазин.</p></div>
<div class="actions">{price_link(style='dark')}{phone}</div></section>'''

audiences = [
    ('shop', 'Магазинам', 'Для фасовки весовых товаров и выдачи покупок на кассе.', 'fasovka mayka film tape'),
    ('cafe', 'Кафе и пекарням', 'Для готовых обедов, выпечки и напитков навынос.', 'containers cups paper film'),
    ('office', 'Организациям', 'Для уборки офиса, кухни и хозяйственных нужд.', 'musor household paper kitchen'),
    ('retail', 'Для дома', 'Для хранения продуктов, пикника и праздника.', 'fasovka cups musor gift paper containers tape household kitchen film')
]


def audience_card(key, name, text, keys):
    picture = ''
    if key in ('shop', 'cafe', 'office'):
        picture = f'<img src="img/shop/pick-{key}.webp" width="640" height="320" alt="" loading="lazy" decoding="async">'
    return f'<div id="{key}"><h3>{name}</h3><p>{text}</p>{picture}{links(keys)}</div>'


picks = '<section id="for-business"><h2>Подборки по задачам</h2><div class="picks">' + ''.join(
    audience_card(*row) for row in audiences) + '</div></section>'

common = faq([
    ('Можно купить в розницу?', 'Да, магазин работает с частными покупателями и организациями. Позвоните, чтобы уточнить, продаётся ли выбранный товар поштучно или упаковкой.'),
    ('Как узнать стоимость доставки?', 'Отметьте «Нужна доставка» и укажите город или район. Стоимость и срок уточним отдельно.'),
    ('Как узнать стоимость партии?', f'{price_notice} Добавьте товары в корзину, выберите количество и нажмите «Запросить расчёт». Также можно отправить собственный список на <a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>.'),
    ('Можно заказать пакеты по своим размерам?', 'Для нестандартных пакетов ПВД минимальный заказ — 300 кг одного типоразмера. Сообщите ширину, высоту и толщину плёнки. Срок и возможность изготовления уточните у магазина.')
])

reviews = f'''<section class="reviews">
  <h2>Отзывы покупателей</h2>
  <p>Посмотрите оценки и поделитесь впечатлениями о магазине в Воронеже.</p>
  <div class="map-links">
    <a class="link" href="{store['hasMap']}reviews/" target="_blank" rel="noopener noreferrer">Отзывы на Яндекс Картах {icon('up')}</a>
    {gis_link}
  </div>
</section>'''
gallery_link = f'<a class="link" href="{store["hasMap"]}gallery/" target="_blank" rel="noopener noreferrer">Фотографии на Яндекс Картах {icon("up")}</a>'
shopfloor_image = '<img src="img/shop/shopfloor-small.webp" width="768" height="350" loading="lazy" alt="Рисунок торгового зала">'
def delivery_image(attributes):
    return f'<img src="img/shop/delivery.webp" srcset="img/shop/delivery-small.webp 768w, img/shop/delivery.webp 1536w" sizes="(max-width: 760px) calc(100vw - 32px), (max-width: 1511px) 50vw, 762px" width="1536" height="1024" {attributes} alt="Стойка с цветными рулонами и пачками фасовочных пакетов в торговом зале">'


gallery = f'''<section class="shop-photos"><h2>Вход и торговый зал</h2>
  <div><figure><img src="img/shop/storefront-small.webp" width="768" height="512" loading="lazy" alt="Рисунок входа в магазин"><figcaption>Вход с Ленинского проспекта</figcaption></figure>
  <figure>{shopfloor_image}
    {delivery_image('loading="lazy"')}
    <figcaption>Пакеты в торговом зале</figcaption></figure></div>
  {gallery_link}
</section>'''

storefront_scene = '''<div class="scene">
    <img src="img/shop/storefront.webp" srcset="img/shop/storefront-small.webp 768w, img/shop/storefront.webp 1536w" sizes="(max-width: 760px) 95vw, 55vw" width="1536" height="1024" fetchpriority="high" alt="Вход под вывеской UПАКOVKA на Ленинском проспекте, 73а">
  </div>'''
hero = f'''<section class="hero">
  <div class="hero-copy">
    <a class="location" href="contacts.html#map">{icon("pin")}Магазин в Воронеже с 2001 года {icon("up")}</a>
    <h1>Упаковка для<br><span>бизнеса и дома</span></h1>
    <p>Пакеты, одноразовая посуда и хозтовары <br>оптом и в розницу</p>
    <div class="actions">{to_catalog}{price_link("Узнать цены")}</div>
    <a class="link delivery-link" href="delivery.html#delivery">{icon("truck")}Доставка {arrow}</a>
    <a class="link pickup-link" href="contacts.html#map">{icon("pin")}Самовывоз</a>
  </div>
  {storefront_scene}
</section>'''
kits = '''<section class="kits"><h2>Подобрать товары для задачи</h2>
  <p>Выберите задачу и отметьте нужные товары. Размеры, наличие и цены согласуем с вами.</p>
  <div class="kit-options"></div><div class="kit-items"></div>
  <noscript><a href="catalog.html">Открыть каталог</a></noscript></section>'''
order_guide = f'''<section class="guide">
  <h2>Как запросить расчёт</h2>
  <div><b>1</b><span>Выберите товар <a href="price.html#prices">в прайсе</a> или <a href="catalog.html">каталоге</a></span></div>
  <div><b>2</b><span>Добавьте в корзину и укажите количество</span></div>
  <div><b>3</b><span>Отправьте список по почте или <a href="tel:+74732222005">позвоните</a></span></div>
</section>'''
price_guide = f'''<details class="quick-guide"><summary>Как запросить расчёт {icon("plus")}</summary>
<p>Добавьте товары в корзину, укажите количество и нажмите «Запросить расчёт». Если нужна <a href="delivery.html#delivery">доставка</a>, отметьте её в запросе. Затем позвоните в магазин или отправьте список из своей почты.</p></details>'''
price_hero = f'''<div class="price-hero">
  <h1>Цены <span>и расчёт</span></h1>
  <div class="scene">
    <img src="img/shop/counter.webp" srcset="img/shop/counter-small.webp 768w, img/shop/counter.webp 1536w"
         sizes="(max-width: 760px) 57vw, (max-width: 1511px) 50vw, 762px" width="1536" height="700"
         fetchpriority="high" alt="Бумажные стаканы, контейнеры, крафтовый пакет и калькулятор на прилавке">
  </div>
  {price_guide}
</div>'''
page('price','Цены и расчёт','Цены на упаковку в Воронеже — прайс и расчёт',
     'Выберите упаковку по размеру и фасовке. Запросите расчёт стоимости и уточните наличие.',
     price_hero + price_rows() +
     '<section><h2>Не нашли нужный товар?</h2><p>Другие варианты есть в <a href="catalog.html">каталоге</a>. Уточните цену по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>.</p></section>')

page('index', 'Главная', 'Упаковка, пакеты и одноразовая посуда в Воронеже оптом и в розницу',
     'Магазин упаковки в Воронеже с 2001 года. Пакеты, контейнеры, посуда, плёнка и хозтовары для бизнеса и дома. Ленинский проспект, 73а.',
     hero + '<section class="popular">' + heading('Популярные категории') + tiles(list(catalog)[:8]) + '</section>' + order_guide + kits + picks + shop + reviews + common)

catalog_hero = '''<section class="hero catalog-hero">
  <div class="hero-copy">
    <h1>Каталог <span>товаров</span></h1>
    <p>Выберите категорию или найдите товар по размеру <a href="price.html#prices">в прайсе</a>.</p>
  </div>
  <div class="scene">
    <img src="img/shop/shopfloor.webp" srcset="img/shop/shopfloor-small.webp 768w, img/shop/shopfloor.webp 1536w" sizes="(max-width: 760px) calc(100vw - 32px), (max-width: 1511px) 50vw, 762px" width="1536" height="700" fetchpriority="high" alt="Торговый зал магазина «Упаковка» в Воронеже с витриной и рядами подарочных пакетов">
  </div>
</section>'''
filters = f'''<div id="search" hidden>
<label class="searchbar">{icon("search")}<input type="search" placeholder="Товар, материал или размер" aria-label="Поиск в каталоге" maxlength="100"></label>
<div class="filters"><button aria-pressed="true" data-filter="">Все товары</button>''' + ''.join(
    f'<button aria-pressed="false" data-filter="{keys}">{name}</button>' for _,name,_,keys in audiences) + '''</div>
<div class="results" role="status"></div><div class="search-links"><a id="price-search" class="link" href="price.html" hidden>Искать в прайсе →</a><button id="reset" hidden>Сбросить фильтры</button>
<a id="ask-store" href="tel:+74732222005" hidden>Позвонить в магазин</a></div></div>'''
page('catalog','Каталог','Каталог упаковки в Воронеже — опт и розница',
     'Выберите пакеты, упаковку для еды, одноразовую посуду, плёнку, скотч и хозяйственные товары. Соберите список в корзине.',
     catalog_hero
     + fallback + filters + '<div class="listing"><h2 class="sr-only">Категории товаров</h2>' + tiles(catalog,True) + '</div>' + kits + picks + cta)

complements = {
    'mayka':'fasovka bags tape', 'cups':'paper containers gift', 'musor':'household paper tape',
    'containers':'cups mayka film', 'fasovka':'mayka film tape', 'film':'containers fasovka kitchen',
    'tape':'fasovka bags film', 'household':'musor paper kitchen', 'bags':'gift tape mayka',
    'paper':'cups household musor', 'kitchen':'film containers paper', 'gift':'bags tape cups'
}
for key, slug, name, description, advice, variants in products:
    price_block = price_rows(key)
    target = '#prices' if price_block else '#tableware'
    label = 'Цены и расчёт' if price_block else 'Выбрать товар'
    rows = ''.join(
        f'<div><div class="item-info">{miniature(thumbnail(key,title))}'
        f'<div><h3>{title}</h3><p>{text}</p>{variant_input(key,i,title)}</div></div>{add(name+" — "+title)}</div>\n'
        for i, (title, text) in enumerate(variants))
    extra = ''
    if key == 'cups':
        extra = '<div id="containers"><h3>Контейнеры и пищевые вёдра</h3><p>Упаковка для салатов на 125–1000 мл, тортницы и вёдра с контрольным замком.</p>' + links('containers') + '</div>'
    related = complements[key]
    related = [k for k in related.split() if k != key][:3]
    archive = f' Примеры из прайса от {issued:%d.%m.%Y}.' if stale and price_block else ''
    body = f'''<section class="product">
  <img src="img/shop/{key}.webp" alt="" width="504" height="504">
  <div><h1>{name}</h1><p>{description}</p>
  <div class="actions"><a class="btn dark" href="{target}">{label} {arrow}</a>{phone}</div></div>
</section>
{price_block}
<section class="spec" id="tableware">
  <div><h2>Подбор по типу</h2><p>Укажите нужный вариант и добавьте его в корзину. Цена по запросу.{archive} Уточните наличие перед покупкой.</p>
  {'' if price_block else fallback}<div class="rows">{rows}{extra}</div></div>
  <aside class="box"><h3>Как выбрать</h3><p>{advice}</p></aside>
</section>
{cta}
<section>{heading('Что ещё может пригодиться')}<div class="related">{links(' '.join(related))}</div></section>'''
    page(slug, name, name+' в Воронеже оптом и в розницу', description+' Запросите цены и наличие в Воронеже.', body,key)

steps = blocks([
    ('01. Выберите товары', 'Найдите товары в <a href="price.html">прайсе</a> или <a href="catalog.html">каталоге</a>. Нажмите «В корзину». Для покупки в розницу можно сразу позвонить и уточнить количество штук в упаковке.'),
    ('02. Запросите расчёт', 'В корзине укажите количество и нажмите «Запросить расчёт». Позвоните в магазин или откройте письмо со списком товаров и отправьте его из своей почты.'),
    ('03. Проверьте товар и цену', 'В магазине до покупки осмотрите товар, уточните итоговую цену и ознакомьтесь с информацией об изготовителе и подтверждении соответствия. Возможна наличная и безналичная оплата.'),
    ('04. Получите заказ', 'Заберите покупку в магазине на Ленинском проспекте, 73а или закажите доставку. Перед поездкой в магазин уточните, готов ли заказ.')
])
delivery_hero = f'''<section class="hero delivery-hero">
  <div class="hero-copy">
    <h1>Как купить <span>упаковку</span></h1>
    <p>Сайт служит для подбора товаров и запроса расчёта. Дистанционной продажи нет. Покупки в розницу оформляем после осмотра товара в магазине на Ленинском проспекте, 73а.</p>
  </div>
  <div class="scene">
    {delivery_image('fetchpriority="high"')}
  </div>
</section>'''
delivery_info = f'''<section id="delivery" class="box delivery-info">
  <h2>{icon("truck")}Доставка заказа</h2>
  <p>При запросе расчёта отметьте «Нужна доставка». Укажите город или район и желаемую дату в полях доставки или сообщите их по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>.</p>
  <p>Проверим, можем ли доставить заказ по вашему адресу, и согласуем стоимость и срок. Доставка в сумму товаров не входит.</p>
</section>'''
page('delivery','Как купить','Как купить упаковку в Воронеже — заказ, оплата и доставка',
     'Как заказать доставку упаковки, согласовать стоимость и срок или забрать покупку в магазине на Ленинском проспекте, 73а.',
     delivery_hero + delivery_info + steps + cta + returns + common + shop)

page('business','Для бизнеса','Упаковка для бизнеса в Воронеже — оптовые закупки',
     'Подбор упаковки для магазинов, кафе, офисов и организаций. Заказ нестандартных пакетов ПВД, запрос оптового прайса и условия расчёта.',
     f'''<section class="hero business-hero">
       <div class="hero-copy">
         <h1>Упаковка <span>для бизнеса</span></h1>
         <p>Соберите список для закупки или пришлите свою спецификацию на <a class="link" href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>. Для расчёта <a href="delivery.html#delivery">доставки</a> укажите объём партии, город или район и желаемую дату получения.</p>
         <div class="actions"><a class="btn dark" href="#proposal">Запросить предложение {arrow}</a>{price_link("Узнать цены")}{phone}</div>
       </div>
       <div class="scene">
         <img src="img/shop/business.webp" srcset="img/shop/business-small.webp 768w, img/shop/business.webp 1536w" sizes="(max-width: 760px) calc(100vw - 32px), (max-width: 1511px) 50vw, 762px" width="1536" height="1024" fetchpriority="high" alt="Коробка со стаканами и контейнерами на фоне витрины с одноразовой посудой">
       </div>
     </section>
     <section class="box proposal" id="proposal"><h2>Расчёт партии и счёт для организации</h2>
     <p>Укажите товары, количество и город. Можно вставить строки из Excel или приложить спецификацию к письму. Не включайте в список и файлы персональные данные третьих лиц.</p>
     <p>{privacy_link}</p>
     <form id="send-business" class="send-request" hidden>
       <label>Список закупки<textarea name="goods" maxlength="8000" rows="4" placeholder="Например, 500 стаканов по 200 мл"></textarea></label>
       <label>Организация или имя (необязательно)<input name="name" maxlength="80" autocomplete="organization"></label>
       <label>Телефон или почта<input name="contact" maxlength="150"></label>
       <label hidden>Спецификация XLSX до 1 МБ<input type="file" name="file" accept=".xlsx"></label>
       <div class="actions"><button type="submit" class="btn dark" hidden>Отправить запрос</button>
       <a class="btn outline" href="mailto:pakety@intercon.ru?subject=Прайс">Запросить прайс</a>
       <a class="btn outline" id="business-mail" href="mailto:pakety@intercon.ru?subject=Предложение">Подготовить письмо</a>
       <button class="link" id="business-copy" type="button" hidden>Скопировать запрос</button></div>
       <p role="status"></p><textarea hidden readonly aria-label="Текст запроса"></textarea>
     </form></section>''' + kits + picks
     + blocks([('Пакеты по вашим размерам','Нестандартные пакеты ПВД — от 300 кг одного типоразмера. Для расчёта укажите ширину, высоту, толщину плёнки и назначение. Срок изготовления согласуется отдельно.'),
               ('Расчёт и документы','Наличный и безналичный расчёт согласно договору. Уточните условия скидки на ваш объём, необходимые реквизиты для счёта и способ получения товара.')]) + shop)

seller_name = escape(store['legalName'])
about_hero = f'''<section class="hero">
  <div class="hero-copy">
    <h1>О магазине <span>«Упаковка»</span></h1>
    <p>С 2001 года {seller_name} работает с покупателями Воронежа и Центрально-Чернозёмного региона. В магазине на левом берегу можно купить упаковку в розницу и подобрать партию для организации.</p>
  </div>
  {storefront_scene}
</section>'''
shopfloor = f'''<section class="entrance">
  {shopfloor_image}
  <div><h2>Торговый зал</h2><p>{gallery_link}</p></div>
</section>'''
page('about','О нас','О магазине «Упаковка» в Воронеже — ' + store['legalName'],
     'Магазин упаковочных материалов на левом берегу Воронежа. С 2001 года работаем с организациями и частными покупателями Центрального Черноземья.',
     about_hero
     + blocks([('Для торговли и общепита','Пакеты для фасовки и выдачи покупок, пищевая плёнка, контейнеры с крышками и посуда для кафе. Принимаем заказы на нестандартные пакеты ПВД от 300 кг одного типоразмера.'),
               ('Для дома и офиса','В магазине есть мусорные мешки «Крепыш». Также в ассортименте бумажная продукция, хозяйственные сумки, посуда для кухни и подарочная упаковка.')])
     + '<section>' + heading('В ассортименте') + tiles(['bags','containers','musor','gift']) + '</section>' + shopfloor + shop + reviews)
directions = f'<a class="btn dark" href="https://yandex.ru/maps/?rtext=~{destination}" target="_blank" rel="noopener noreferrer">{icon("pin")}Построить маршрут</a>'
contacts_hero = f'''<section class="hero contacts-hero">
  <div class="hero-copy">
    <h1>Контакты</h1>
    <div class="contact-details">
      <a href="{store['hasMap']}" target="_blank" rel="noopener noreferrer">{icon('pin')}<span>Воронеж, {shop_address}</span></a>
      <div>{icon('clock')}<span>{shop_hours}</span></div>
      <a href="tel:+74732222005">{icon('phone')}+7 (473) 222-20-05</a>
      <a href="mailto:{store['email']}">{icon('mail')}{store['email']}</a>
    </div>
    <div class="actions">{directions}<a class="link" href="#map">Как добраться</a></div>
  </div>
  <div class="scene">
    <img src="img/shop/contacts.webp" srcset="img/shop/contacts-small.webp 768w, img/shop/contacts.webp 1536w" sizes="(max-width: 760px) calc(100vw - 32px), (max-width: 1511px) 50vw, 762px" width="1536" height="1024" fetchpriority="high" alt="Зимний вид на вход в магазин «Упаковка» под красной вывеской слева от арки">
  </div>
</section>'''
page('contacts','Контакты','Контакты магазина «Упаковка» — Воронеж, Ленинский проспект, 73а',
     'Телефон +7 (473) 222-20-05, почта, режим работы и схема проезда к магазину «Упаковка» в Воронеже. Остановка «Гвардейская».',
     contacts_hero + seller_details(store, registration) + f'''
<div class="actions">{phone}{price_link(style='dark')}</div>
<section id="map"><h2>Как добраться</h2>
<p>Воронеж, Ленинский проспект, 73а · Остановка «Гвардейская». Ищите красную вывеску «Упаковка» слева от арки. Вход по лестнице вниз.</p>
<div id="map-preview" hidden>
  <p id="map-note">При открытии карты браузер передаст Яндексу ваш IP-адрес. Яндекс может использовать файлы cookie.</p>
  <button type="button" class="btn" aria-describedby="map-note" data-center="{coords['longitude']},{coords['latitude']}">Показать карту</button>
</div>
<div class="actions">{directions}<div class="map-links">{route}{gis_link}</div></div></section>{gallery}{reviews}''')

page('privacy', 'Персональные данные', 'Политика обработки персональных данных — магазин «Упаковка»',
     'Как магазин «Упаковка» обрабатывает запросы покупателей, какие данные сохраняет браузер и как обратиться к оператору.',
     privacy(store, direct, metrics))

(root / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                  + ''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls) + '</urlset>\n')
