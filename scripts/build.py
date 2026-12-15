"""Generate the static storefront. Run python3 scripts/build.py from any directory."""
from pathlib import Path
from html import escape
import json

from icons import icon
from products import products
from pricing import load
from thumbnails import thumbnail
from hashlib import sha256

root = Path(__file__).resolve().parents[1]
store = json.loads((root / 'scripts/store.json').read_text())
origin = store['url']
header = (root / 'partials/header.html').read_text().strip()
footer = (root / 'partials/footer.html').read_text().strip()
urls = []
catalog = {row[0]: row for row in products}
source, conditions, prices = load(root / 'price')
print(f'{source.name} — {conditions}, позиций: {len(prices)}')
for product in prices.values():
    product['picture'] = thumbnail(product['category'], product['name'], product['group'])
price_data = json.dumps(dict(conditions=conditions, items=prices, categories={k: v[2] for k, v in catalog.items()}), ensure_ascii=False)
styles_revision = sha256((root / 'css/style.css').read_bytes()).hexdigest()[:12]
shop_revision = sha256((root / 'js/shop.js').read_bytes()).hexdigest()[:12]
revision = sha256(price_data.encode()).hexdigest()[:12]
(root / 'js/prices.js').write_text('window.priceList = ' + price_data + ';\n')
coords = store['geo']
center = f"{coords['longitude']},{coords['latitude']}"
destination = f"{coords['latitude']},{coords['longitude']}"
arrow = icon('arrow')
phone = '<a class="btn outline" href="tel:+74732222005">' + icon('phone') + 'Позвонить</a>'
route = f'<a class="link" href="{store["hasMap"]}" target="_blank" rel="noopener">Открыть в Яндекс Картах {icon("up")}</a>'
to_catalog = f'<a class="btn dark" href="catalog.html">Выбрать товары {arrow}</a>'


def price_link(label='Цены и заказ', style='outline'):
    return f'<a class="btn {style}" href="price.html">{icon("file")}{label}</a>'


def page(slug, name, title, description, body, product=None):
    url = origin + (slug + '.html' if slug != 'index' else '')
    urls.append(url)
    cover = 'shopfloor' if slug == 'catalog' else product or 'storefront'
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
  <script src="js/shop.js?v={shop_revision}" defer></script>
</head>
<body>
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


price_notice = '<strong>Цены на сайте примерные.</strong> Точные цены подтвердим при согласовании заказа.'

dialogs = f'''
<div class="sr-only" role="status" id="cart-status"></div>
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
  <div id="filled" hidden>
    <div id="basket">
      <p>Проверьте количество. На следующем шаге можно заказать доставку.</p>
      <div id="selection"></div>
      <p class="terms">{escape(conditions)}. Наличие уточните при заказе.</p>
      <div class="cart-actions">
        <div class="bill"><b>Предварительно</b><strong id="sum"></strong></div>
        <p class="terms">{price_notice}</p>
        <p id="unpriced"></p>
        <div class="actions"><button id="checkout" class="btn dark">Оформить заказ {arrow}</button><button class="btn outline" id="continue">Продолжить выбор</button></div>
      </div>
    </div>
    <div id="review" hidden>
      <button class="link" id="back">← Изменить корзину</button>
      <div class="order-summary">
        <p id="summary"></p>
        <p class="terms">{price_notice}</p>
        <details id="order-details"><summary>Состав заказа {icon("plus")}</summary><ul id="order-lines"></ul></details>
      </div>
      <div class="delivery-option">
        <label><input id="delivery-request" type="checkbox" aria-describedby="delivery-hint">Нужна доставка {icon('truck')}</label>
        <p id="delivery-hint">Стоимость и срок доставки согласуем отдельно.</p>
        <p id="delivery-instructions" hidden>При звонке назовите адрес или укажите его в комментарии к заказу. Доставка в сумму товаров не входит.</p>
      </div>
      <h3>Позвонить в магазин</h3>
      <p>Назовите товары и количество. Пн–Пт 9:00–18:00, Сб 9:00–14:00.</p>
      <a class="phone" href="tel:+74732222005">{icon("phone")}+7 (473) 222-20-05</a>
      <h3>Или заказать по почте</h3>
      <label for="notes">Комментарий к заказу</label>
      <textarea id="notes" rows="2" maxlength="800" placeholder="Например, нужен счёт для организации"></textarea>
      <p id="mail-hint"></p>
      <div class="actions"><a class="btn dark" id="compose" href="mailto:pakety@intercon.ru">{icon('mail')}Открыть почту</a>
      <button class="btn dark" id="show-text" hidden>Показать текст заказа</button>
      <button class="btn outline" id="copy">Скопировать заказ</button></div>
      <p>Адрес магазина — <strong>pakety@intercon.ru</strong></p>
      <textarea aria-label="Текст для копирования" id="manual" hidden readonly rows="6"></textarea>
    </div>
  </div>
  <p role="status" id="feedback"></p>
</dialog>
<dialog id="finder" aria-labelledby="find-title">
  <form method="dialog"><button class="tool" aria-label="Закрыть">{icon("close")}</button></form>
  <h2 id="find-title">Поиск по каталогу</h2>
  <form action="catalog.html" class="searchbar">{icon("search")}<input type="search" name="q" aria-label="Название или размер" placeholder="Название или размер" maxlength="100" autofocus>
  <button class="btn dark">Найти</button></form>
  <p>Например, «zip-lock», «мешки 120 л» или «пергамент».</p>
</dialog>'''


def intro(heading, text):
    return f'<div class="intro"><h1>{heading}</h1><p>{text}</p></div>'


def heading(text, label='Весь каталог', href='catalog.html'):
    return f'<div class="section-head"><h2>{text}</h2><a class="link" href="{href}">{label} {arrow}</a></div>'


def miniature(picture):
    return f'<img class="mini" src="img/items/{picture}.webp" width="160" height="160" alt="" loading="lazy">'


def add(title, uid=''):
    return (f'<button hidden class="add" data-add="{escape(title)}" data-id="{uid}" '
            f'aria-label="В корзину — {escape(title)}">{icon("cart")}<span>В корзину</span></button>')


fallback = '''<p class="order-fallback">Закажите по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>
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
        rubles = str(cents // 100) + (f',{cents%100:02}' if cents % 100 else '')
        caption = catalog[category][2] if category in catalog else group
        if category == 'bags' and 'ручкой' in group:
            caption = group
        rows.append(f"""<div class="sku" data-category="{category}">
  <div class="item-info">{miniature(item['picture'])}<div><small>{escape(caption)}</small><h3>{escape(name)}</h3></div></div>
  <strong>{rubles} ₽ <small>/ {escape(item['unit'])}</small></strong>
  {add(name,uid)}
</div>""")
    if not rows:
        return ''
    options = ''.join(f'<option value="{k}">{v[2]}</option>' for k,v in catalog.items()
                      if any(row['category']==k for row in prices.values()))
    if any(row['category']=='other' for row in prices.values()):
        options += '<option value="other">Другие товары</option>'
    groups = '' if key else f'<select aria-label="Категория"><option value="">Все категории</option>{options}</select>'
    title = '<h2>Цены и заказ</h2>' if key else '<h2 class="sr-only">Позиции прайса</h2>'
    search_label = 'Поиск в категории' if key else 'Поиск по прайсу'
    placeholder = 'Поиск в категории' if key else 'Товар, марка или размер'
    return f"""<section class="pricelist" id="prices">
{title}
<p class="terms">{escape(conditions)}</p>
<p>{price_notice} Уточните наличие и минимальную партию.</p>
{fallback}
<div class="price-tools" hidden>
  <label class="searchbar">{icon("search")}<input type="search" aria-label="{search_label}" placeholder="{placeholder}" maxlength="100"></label>{groups}
</div>
<div class="search-status"><p role="status" class="matches"></p><button class="clear-prices" hidden>Сбросить фильтры</button></div>
<div class="no-matches" hidden><a class="link" href="catalog.html">Искать во всём каталоге {arrow}</a>
<a href="tel:+74732222005">Уточнить по телефону</a></div>
<div class="price-rows">{''.join(rows)}</div>
<button class="btn outline more" hidden>Показать ещё</button>
</section>"""


def tiles(keys, detailed=False):
    items = []
    for index, key in enumerate(keys):
        _, slug, name, description, advice, variants = catalog[key]
        tile_name = 'Плёнка и фольга' if key == 'film' else name
        loading = 'eager' if index < 4 else 'lazy'
        keywords = ' '.join(title+' '+text for title,text in variants)
        priced = [row for row in prices.values() if row['category'] == key]
        target, label = ('prices','Цены и заказ') if priced else ('tableware','Выбрать товар')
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


store_details = f'''
  <div><h2>Магазин в Воронеже</h2><p>Ленинский проспект, 73а<br>Остановка «Гвардейская»</p>{route}</div>
  <div><h3>Часы работы</h3><p>Пн–Пт с 9:00 до 18:00 без перерыва<br>Суббота с 9:00 до 14:00<br>Воскресенье — выходной</p></div>
  <div><h3>Телефон и почта</h3><p><a class="phone" href="tel:+74732222005">+7 (473) 222-20-05</a><br><a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a><br><a href="mailto:alekkryu@yandex.ru">alekkryu@yandex.ru</a></p></div>
'''
shop = f'<section class="store split">{store_details}</section>'
city_shop = f'''<section class="city-store">
  <img class="panorama" src="img/shop/voronezh.webp" srcset="img/shop/voronezh-small.webp 1008w, img/shop/voronezh.webp 2172w" sizes="(max-width: 760px) 95vw, 90vw" width="2172" height="724" loading="lazy" alt="Воронеж в иллюстрации — Котёнок с улицы Лизюкова и ворона, Северный мост и пирамида на площади Славы">
  <div class="store split">{store_details}</div>
</section>'''

entrance = '''<section class="entrance">
  <img src="img/shop/storefront-small.webp" width="768" height="512" loading="lazy" alt="Иллюстрация входа в магазин UПАКOVKA слева от проезда во двор">
  <div><h2>Как найти вход</h2><p>Ищите красную вывеску UПАКOVKA слева от проезда во двор. Под ней — белые ворота и лестница вниз в магазин.</p></div>
</section>'''

cta = f'''<section class="cta"><div><h2>Как заказать</h2>
<p>Добавьте товары в корзину и оформите заказ по почте или позвоните в магазин.</p></div>
<div class="actions">{price_link(style='dark')}{phone}</div></section>'''

audiences = [
    ('shop', 'Магазинам', 'Для фасовки весовых товаров и выдачи покупок на кассе.', 'fasovka mayka film tape'),
    ('cafe', 'Кафе и пекарням', 'Для готовых обедов, выпечки и напитков навынос.', 'containers cups paper film'),
    ('office', 'Организациям', 'Для уборки офиса, кухни и хозяйственных нужд.', 'musor household paper kitchen'),
    ('retail', 'Для дома', 'Для хранения продуктов, пикника и праздника.', 'fasovka cups musor gift')
]
picks = '<section id="for-business"><h2>Подборки по задачам</h2><div class="picks">' + ''.join(
    f'<div id="{key}"><h3>{name}</h3><p>{text}</p>{links(keys)}</div>' for key,name,text,keys in audiences) + '</div></section>'

common = faq([
    ('Можно купить в розницу?', 'Да, магазин работает с частными покупателями и организациями. Позвоните, чтобы уточнить, продаётся ли выбранный товар поштучно или упаковкой.'),
    ('Можно заказать доставку?', 'Да. При оформлении отметьте «Нужна доставка» и укажите адрес в комментарии или сообщите его по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>. Стоимость и срок доставки согласуем отдельно.'),
    ('Как узнать стоимость партии?', f'{price_notice} Добавьте товары в корзину, выберите количество и нажмите «Оформить заказ». Также можно отправить собственный список на <a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>.'),
    ('Можно заказать пакеты по своим размерам?', 'Для нестандартных пакетов ПВД минимальный заказ — 300 кг одного типоразмера. Сообщите ширину, высоту и толщину плёнки. Срок и возможность изготовления уточните у магазина.')
])

hero = f'''<section class="hero">
  <div class="hero-copy">
    <a class="location" href="contacts.html#map">{icon("pin")}Магазин в Воронеже с 2001 года {icon("up")}</a>
    <h1>Упаковка для<br><span>бизнеса и дома</span></h1>
    <p>Пакеты, одноразовая посуда и хозтовары <br>оптом и в розницу</p>
    <div class="actions">{to_catalog}{price_link()}</div>
    <a class="link delivery-link" href="delivery.html#delivery">{icon("truck")}Можно заказать доставку {arrow}</a>
  </div>
  <div class="scene">
    <img src="img/shop/storefront.webp" srcset="img/shop/storefront-small.webp 768w, img/shop/storefront.webp 1536w" sizes="(max-width: 760px) 95vw, 55vw" width="1536" height="1024" fetchpriority="high" alt="Вход под вывеской UПАКOVKA на Ленинском проспекте, 73а">
  </div>
</section>'''
order_guide = f'''<section class="guide">
  <h2>Как сделать заказ</h2>
  <div><b>1</b><span>Выберите товар <a href="price.html#prices">в прайсе</a> или <a href="catalog.html">каталоге</a></span></div>
  <div><b>2</b><span>Добавьте в корзину и укажите количество</span></div>
  <div><b>3</b><span>Отправьте заказ по почте или <a href="tel:+74732222005">позвоните</a></span></div>
</section>'''
price_guide = f'''<details class="quick-guide"><summary>Как сделать заказ {icon("plus")}</summary>
<p>Добавьте товары в корзину, укажите количество и нажмите «Оформить заказ». Если нужна <a href="delivery.html#delivery">доставка</a>, отметьте её при оформлении. Затем позвоните в магазин или отправьте список из своей почты.</p></details>'''
page('price','Цены и заказ','Цены на упаковку в Воронеже — прайс и заказ',
     'Выберите упаковку по размеру и фасовке. Цены на сайте примерные. Точные цены подтвердим при согласовании заказа.',
     '<h1>Цены и заказ</h1>' + price_guide + price_rows() +
     '<section><h2>Не нашли нужный товар?</h2><p>Другие варианты есть в <a href="catalog.html">каталоге</a>. Уточните цену по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>.</p></section>')

page('index', 'Главная', 'Упаковка, пакеты и одноразовая посуда в Воронеже оптом и в розницу',
     'Магазин упаковки в Воронеже с 2001 года. Пакеты, контейнеры, посуда, плёнка и хозтовары для бизнеса и дома. Ленинский проспект, 73а.',
     hero + '<section class="popular">' + heading('Популярные категории') + tiles(list(catalog)[:8]) + '</section>' + order_guide + picks + city_shop + common)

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
     'Выберите пакеты, упаковку для еды, одноразовую посуду, плёнку, скотч и хозяйственные товары. Соберите заказ в корзине.',
     catalog_hero
     + fallback + filters + '<div class="listing"><h2 class="sr-only">Категории товаров</h2>' + tiles(catalog,True) + '</div>' + picks + cta)

photos = {'mayka': ('mayka',285,267), 'containers': ('containers',298,256), 'musor': ('musor',280,244),
          'fasovka': ('fasovka',300,222), 'film': ('film',270,185), 'tape': ('tape',270,250),
          'bags': ('gift',250,398), 'paper': ('household',283,310)}
for key, slug, name, description, advice, variants in products:
    price_block = price_rows(key)
    target = '#prices' if price_block else '#tableware'
    label = 'Цены и заказ' if price_block else 'Выбрать товар'
    rows = ''.join(
        f'<div><div class="item-info">{miniature(thumbnail(key,title))}'
        f'<div><h3>{title}</h3><p>{text}</p></div></div>{add(name+" — "+title)}</div>\n'
        for title, text in variants)
    photo = ''
    if key in photos:
        file,w,h = photos[key]
        photo = f'<figure><img src="img/products/{file}.jpg" width="{w}" height="{h}" loading="lazy" alt="{name} — пример из ассортимента"><figcaption>Образец из каталога магазина</figcaption></figure>'
    extra = ''
    if key == 'cups':
        extra = '<div id="containers"><h3>Контейнеры и пищевые вёдра</h3><p>Упаковка для салатов на 125–1000 мл, тортницы и вёдра с контрольным замком.</p>' + links('containers') + '</div>'
    related = next((keys for _,_,_,keys in audiences if key in keys.split()), 'mayka fasovka gift tape')
    related = [k for k in related.split() if k != key][:3]
    archive = ' Часть примеров взята из прайса от 22.01.2025.' if key in ('mayka','musor','fasovka','bags','film','containers','household') else ''
    body = f'''<section class="product">
  <img src="img/shop/{key}.webp" alt="" width="504" height="504">
  <div><h1>{name}</h1><p>{description}</p>
  <div class="actions"><a class="btn dark" href="{target}">{label} {arrow}</a>{phone}</div></div>
</section>
{price_block}
<section class="spec" id="tableware">
  <div><h2>Подбор по типу</h2><p>Добавьте вариант в корзину, чтобы уточнить цену и размер.{archive} Уточните наличие перед покупкой.</p>
  {'' if price_block else fallback}<div class="rows">{rows}{extra}</div></div>
  <aside class="box"><h3>Как выбрать</h3><p>{advice}</p>{photo}</aside>
</section>
{cta}
<section>{heading('Смотрите также')}<div class="related">{links(' '.join(related))}</div></section>'''
    page(slug, name, name+' в Воронеже оптом и в розницу', description+' Запросите цены и наличие в Воронеже.', body,key)

steps = blocks([
    ('01. Выберите товары', 'Найдите товары в <a href="price.html">прайсе</a> или <a href="catalog.html">каталоге</a>. Нажмите «В корзину». Для покупки в розницу можно сразу позвонить и уточнить количество штук в упаковке.'),
    ('02. Оформите заказ', 'В корзине укажите количество и нажмите «Оформить заказ». Позвоните в магазин или откройте письмо со списком товаров и отправьте его из своей почты.'),
    ('03. Согласуйте оплату', 'Доступен наличный и безналичный расчёт согласно договору. Если нужен счёт, уточните у магазина необходимые документы и реквизиты.'),
    ('04. Получите заказ', 'Заберите покупку в магазине на Ленинском проспекте, 73а или закажите доставку. Перед поездкой в магазин уточните, готов ли заказ.')
])
delivery_info = f'''<section id="delivery" class="box delivery-info">
  <h2>{icon("truck")}Доставка заказа</h2>
  <p>При оформлении отметьте «Нужна доставка». Укажите адрес и желаемую дату в комментарии к заказу или сообщите их по телефону <a href="tel:+74732222005">+7 (473) 222-20-05</a>.</p>
  <p>Проверим, можем ли доставить заказ по вашему адресу, и согласуем стоимость и срок. Доставка в сумму товаров не входит.</p>
</section>'''
page('delivery','Как купить','Как купить упаковку в Воронеже — заказ, оплата и доставка',
     'Как заказать доставку упаковки, согласовать стоимость и срок или забрать покупку в магазине на Ленинском проспекте, 73а.',
     intro('Как купить упаковку','Покупки в розницу и оптом с доставкой или самовывозом из магазина на Ленинском проспекте, 73а. Для подбора замены возьмите с собой образец или запишите его размеры.') + delivery_info
     + steps + cta + common + shop)

page('business','Для бизнеса','Упаковка для бизнеса в Воронеже — оптовые закупки',
     'Подбор упаковки для магазинов, кафе, офисов и организаций. Заказ нестандартных пакетов ПВД, запрос оптового прайса и условия расчёта.',
     intro('Упаковка для бизнеса','Соберите список для закупки или пришлите свою спецификацию на <a class="link" href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>. Для расчёта <a href="delivery.html#delivery">доставки</a> укажите объём партии, адрес и желаемую дату получения.')
     + f'<div class="actions">{price_link("Мелкооптовые цены","dark")}{phone}</div>' + picks
     + blocks([('Пакеты по вашим размерам','Нестандартные пакеты ПВД — от 300 кг одного типоразмера. Для расчёта укажите ширину, высоту, толщину плёнки и назначение. Срок изготовления согласуется отдельно.'),
               ('Расчёт и документы','Наличный и безналичный расчёт согласно договору. Уточните условия скидки на ваш объём, необходимые реквизиты для счёта и способ получения товара.')]) + shop)

page('about','О нас','О магазине «Упаковка» в Воронеже — ИП Крюков А.М.',
     'Магазин упаковочных материалов на левом берегу Воронежа. С 2001 года работаем с организациями и частными покупателями Центрального Черноземья.',
     intro('О магазине «Упаковка»','С 2001 года ИП Крюков А.М. работает с покупателями Воронежа и Центрально-Чернозёмного региона. В магазине на левом берегу можно купить упаковку в розницу и подобрать партию для организации.')
     + blocks([('Для торговли и общепита','Пакеты для фасовки и выдачи покупок, пищевая плёнка, контейнеры с крышками и посуда для кафе. Принимаем заказы на нестандартные пакеты ПВД от 300 кг одного типоразмера.'),
               ('Для дома и офиса','Мусорные мешки нашей марки «Крепыш» производятся в Воронеже. Также в ассортименте бумажная продукция, хозяйственные сумки, посуда для кухни и подарочная упаковка.')])
     + '<section>' + heading('В ассортименте') + tiles(['bags','containers','musor','gift']) + '</section>' + city_shop)
page('contacts','Контакты','Контакты магазина «Упаковка» — Воронеж, Ленинский проспект, 73а',
     'Телефон +7 (473) 222-20-05, почта, режим работы и схема проезда к магазину ИП Крюков А.М. в Воронеже. Остановка «Гвардейская».',
     '<h1>Контакты</h1>' + shop + f'''
<div class="actions">{phone}{price_link(style='dark')}</div>
<section id="map"><h2>Как добраться</h2>
<p>Воронеж, Ленинский проспект, 73а · Остановка «Гвардейская»</p>
<iframe src="https://yandex.ru/map-widget/v1/?ll={center}&amp;z=18&amp;pt={center},pm2rdm" width="1000" height="480" loading="lazy" title="Магазин упаковки на Яндекс Картах" allowfullscreen></iframe>
<div class="actions"><a class="btn dark" href="https://yandex.ru/maps/?rtext=~{destination}" target="_blank" rel="noopener">{icon("pin")}Построить маршрут</a>{route}</div></section>{entrance}''')

(root / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                  + ''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls) + '</urlset>\n')
