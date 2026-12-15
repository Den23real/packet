"""Generate the static storefront. Run python3 scripts/build.py from any directory."""
from pathlib import Path
from html import escape
import json

from icons import icon
from products import products

root = Path(__file__).resolve().parents[1]
store = json.loads((root / 'scripts/store.json').read_text())
origin = store['url']
header = (root / 'partials/header.html').read_text().strip()
footer = (root / 'partials/footer.html').read_text().strip()
urls = []
catalog = {row[0]: row for row in products}
arrow = icon('arrow')
phone = '<a class="btn outline" href="tel:+74732222005">' + icon('phone') + 'Позвонить</a>'
route = f'<a class="link" href="{store["hasMap"]}" target="_blank" rel="noopener">Открыть в Яндекс Картах {icon("up")}</a>'
to_catalog = f'<a class="btn dark" href="catalog.html">Перейти в каталог {arrow}</a>'


def request(label='Запросить прайс', style='outline'):
    return f'<a class="btn {style}" href="mailto:pakety@intercon.ru?subject=Запрос%20прайса" data-request>{icon("file")}{label}</a>'


def page(slug, name, title, description, body, product=None):
    url = origin + (slug + '.html' if slug != 'index' else '')
    urls.append(url)
    image = origin + 'img/shop/' + (product or 'hero') + '.webp'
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
  <link rel="stylesheet" href="css/style.css">
  <script type="application/ld+json">
{schema}
  </script>
  <script src="js/header-nav.js" defer></script>
  <script src="js/shop.js" defer></script>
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


dialogs = f'''
<button type="button" class="btn dark floating" data-request hidden>{icon("bookmark")} Открыть запрос <strong id="total"></strong></button>
<dialog id="quote" aria-labelledby="quote-title">
  <form method="dialog"><button class="tool" aria-label="Закрыть">{icon("close")}</button></form>
  <h2 id="quote-title">Запросить прайс</h2>
  <p>Добавьте позиции из <a class="link" href="catalog.html">каталога</a> или напишите, что вам нужно. Можно запросить общий прайс без списка.</p>
  <div id="selection"></div>
  <label for="notes">Комментарий к запросу</label>
  <textarea id="notes" rows="3" maxlength="800" placeholder="Например, нужны стаканы 200 мл, 10 упаковок для кафе"></textarea>
  <p>Откроется черновик письма на <strong>pakety@intercon.ru</strong>. Проверьте и отправьте его в почтовом приложении.</p>
  <div class="actions"><a class="btn dark" id="compose" href="mailto:pakety@intercon.ru">{icon('mail')}Подготовить письмо</a>
  <button class="btn outline" id="copy">Скопировать текст</button></div>
  <p role="status" id="feedback"></p>
  <textarea aria-label="Текст для копирования" id="manual" hidden readonly rows="6"></textarea>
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


def add(title):
    return f'<button hidden class="add" data-add="{escape(title)}" aria-label="Добавить в запрос — {escape(title)}">{icon("plus")}<span>В запрос</span></button>'


def tiles(keys, detailed=False):
    items = []
    for index, key in enumerate(keys):
        _, slug, name, description, advice, variants = catalog[key]
        tile_name = 'Плёнка и фольга' if key == 'film' else name
        loading = 'eager' if index < 4 else 'lazy'
        keywords = ' '.join(title+' '+text for title,text in variants)
        info = f'<p>{description}</p>{add(name)}' if detailed else ''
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
        f'<div class="box"><h3>{q}</h3><p>{a}</p></div>' for q,a in rows) + '</div>'


shop = f'''<section class="store split">
  <div><h2>Магазин в Воронеже</h2><p>Ленинский проспект, 73а<br>Остановка «Гвардейская»</p>{route}</div>
  <div><h3>Часы работы</h3><p>Пн–Пт с 9:00 до 18:00 без перерыва<br>Суббота с 9:00 до 14:00<br>Воскресенье — выходной</p></div>
  <div><h3>Телефон и почта</h3><p><a class="phone" href="tel:+74732222005">+7 (473) 222-20-05</a><br><a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a><br><a href="mailto:alekkryu@yandex.ru">alekkryu@yandex.ru</a></p></div>
</section>'''

cta = f'''<section class="cta"><div><h2>Уточните цены и наличие</h2>
<p>Укажите размеры и количество или позвоните в магазин.</p></div>
<div class="actions">{request(style='dark')}{phone}</div></section>'''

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
    ('Как узнать стоимость партии?', 'Добавьте нужные товары в запрос, укажите количество и подготовьте письмо. Также можно отправить собственный список на <a href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>.'),
    ('Можно заказать пакеты по своим размерам?', 'Для нестандартных пакетов ПВД минимальный заказ — 300 кг одного типоразмера. Сообщите ширину, высоту и толщину плёнки. Срок и возможность изготовления уточните у магазина.')
])

hero = f'''<section class="hero">
  <div class="hero-copy">
    <h1>Упаковка для<br>бизнеса и <span>дома<svg viewBox="0 0 170 16" aria-hidden="true"><path d="M4 13 Q83 -1 165 9" stroke="#ffbf00" stroke-width="7" stroke-linecap="round" fill="none"/></svg></span></h1>
    <p>Пакеты, одноразовая посуда и хозтовары <br>оптом и в розницу в Воронеже</p>
    <div class="actions">{to_catalog}{request()}</div>
  </div>
  <div class="scene">
    <img src="img/shop/hero.webp" srcset="img/shop/hero-small.webp 768w, img/shop/hero.webp 1536w" sizes="(max-width: 760px) 95vw, 52vw" width="1536" height="1024" fetchpriority="high" alt="Пакет с улыбкой, стаканы, контейнеры, мешки в рулонах и скотч">
    <div class="seal">с <strong>2001</strong> года</div>
  </div>
</section>'''
page('index', 'Главная', 'Упаковка, пакеты и одноразовая посуда в Воронеже оптом и в розницу',
     'Магазин упаковки в Воронеже с 2001 года. Пакеты, контейнеры, посуда, плёнка и хозтовары для бизнеса и дома. Ленинский проспект, 73а.',
     hero + '<section class="popular">' + heading('Популярные категории') + tiles(list(catalog)[:8]) + '</section>' + picks + shop + common)

filters = f'''<div id="search" hidden>
<label class="searchbar">{icon("search")}<input type="search" placeholder="Название товара, материал или размер" aria-label="Поиск в каталоге"></label>
<div class="filters"><button aria-pressed="true" data-filter="">Все товары</button>''' + ''.join(
    f'<button aria-pressed="false" data-filter="{keys}">{name}</button>' for _,name,_,keys in audiences) + '''</div>
<div class="results" role="status"></div><button id="reset" hidden>Сбросить фильтры</button></div>'''
page('catalog','Каталог','Каталог упаковки в Воронеже — опт и розница',
     'Выберите пакеты, упаковку для еды, одноразовую посуду, плёнку, скотч и хозяйственные товары. Соберите список для запроса цен.',
     intro('Каталог товаров','Выберите категорию, чтобы посмотреть размеры и варианты фасовки. Наличие и цены уточняйте в магазине.')
     + filters + '<div class="listing">' + tiles(catalog,True) + '</div>' + picks + cta)

photos = {'mayka': ('mayka',285,267), 'containers': ('containers',298,256), 'musor': ('musor',280,244),
          'fasovka': ('fasovka',300,222), 'film': ('film',270,185), 'tape': ('tape',270,250),
          'bags': ('gift',250,398), 'paper': ('household',283,310)}
for key, slug, name, description, advice, variants in products:
    rows = ''.join(f'<div><div><h3>{title}</h3><p>{text}</p></div>{add(name+" — "+title)}</div>\n' for title,text in variants)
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
  <div class="actions">{add(name)}{phone}</div></div>
</section>
<section class="spec" id="tableware">
  <div><h2>Варианты для заказа</h2><p>Размеры и фасовка приведены для ориентира.{archive} Уточните наличие перед покупкой.</p>
  <div class="rows">{rows}{extra}</div></div>
  <aside class="box"><h3>Как выбрать</h3><p>{advice}</p>{photo}</aside>
</section>
{cta}
<section>{heading('Смотрите также')}<div class="related">{links(' '.join(related))}</div></section>'''
    page(slug, name, name+' в Воронеже оптом и в розницу', description+' Запросите цены и наличие в Воронеже.', body,key)

steps = blocks([
    ('01. Выберите товары', 'Откройте категорию и добавьте варианты в запрос. Для покупки в розницу можно сразу позвонить и уточнить количество штук в упаковке.'),
    ('02. Запросите цены', 'Укажите размеры, объём и количество. Откройте список по значку закладки, подготовьте письмо и отправьте его из своей почты.'),
    ('03. Согласуйте оплату', 'Доступен наличный и безналичный расчёт согласно договору. Если нужен счёт, уточните у магазина необходимые документы и реквизиты.'),
    ('04. Уточните получение', 'Перед поездкой подтвердите наличие и стоимость. Возможность доставки по вашему адресу, стоимость и сроки согласуйте отдельно.')
])
page('delivery','Как купить','Как купить упаковку в Воронеже — заказ, оплата и получение',
     'Как уточнить цену и наличие, запросить счёт и купить упаковку в магазине на Ленинском проспекте, 73а.',
     intro('Как купить упаковку','Покупки в розницу и оптом на Ленинском проспекте, 73а. Для подбора замены возьмите с собой образец или запишите его размеры.')
     + steps + cta + common + shop)

page('business','Для бизнеса','Упаковка для бизнеса в Воронеже — оптовые закупки',
     'Подбор упаковки для магазинов, кафе, офисов и организаций. Заказ нестандартных пакетов ПВД, запрос оптового прайса и условия расчёта.',
     intro('Упаковка для бизнеса','Соберите список для закупки или пришлите свою спецификацию на <a class="link" href="mailto:pakety@intercon.ru">pakety@intercon.ru</a>. Укажите объём партии, город и желаемую дату получения.')
     + f'<div class="actions">{request("Запросить оптовый прайс","dark")}{phone}</div>' + picks
     + blocks([('Пакеты по вашим размерам','Нестандартные пакеты ПВД — от 300 кг одного типоразмера. Для расчёта укажите ширину, высоту, толщину плёнки и назначение. Срок изготовления согласуется отдельно.'),
               ('Расчёт и документы','Наличный и безналичный расчёт согласно договору. Уточните условия скидки на ваш объём, необходимые реквизиты для счёта и способ получения товара.')]) + shop)

page('about','О нас','О магазине «Упаковка» в Воронеже — ИП Крюков А.М.',
     'Магазин упаковочных материалов на левом берегу Воронежа. С 2001 года работаем с организациями и частными покупателями Центрального Черноземья.',
     intro('О магазине «Упаковка»','С 2001 года ИП Крюков А.М. работает с покупателями Воронежа и Центрально-Чернозёмного региона. В магазине на левом берегу можно купить упаковку в розницу и подобрать партию для организации.')
     + blocks([('Для торговли и общепита','Пакеты для фасовки и выдачи покупок, пищевая плёнка, контейнеры с крышками и посуда для кафе. Принимаем заказы на нестандартные пакеты ПВД от 300 кг одного типоразмера.'),
               ('Для дома и офиса','Мусорные мешки нашей марки «Крепыш» производятся в Воронеже. Также в ассортименте бумажная продукция, хозяйственные сумки, посуда для кухни и подарочная упаковка.')])
     + '<section>' + heading('В ассортименте') + tiles(['bags','containers','musor','gift']) + '</section>' + shop)
page('contacts','Контакты','Контакты магазина «Упаковка» — Воронеж, Ленинский проспект, 73а',
     'Телефон +7 (473) 222-20-05, почта, режим работы и схема проезда к магазину ИП Крюков А.М. в Воронеже. Остановка «Гвардейская».',
     '<h1>Контакты</h1>' + shop + f'''
<div class="actions">{phone}{request(style='dark')}</div>
<section><h2>Как добраться</h2>
<p>Остановка «Гвардейская», Ленинский проспект, 73а. Перед поездкой в праздничный день уточните часы работы по телефону.</p>
<iframe src="https://yandex.ru/map-widget/v1/?oid=47439059897&amp;ol=biz" width="1000" height="380" loading="lazy" title="Магазин упаковки на Яндекс Картах" allowfullscreen></iframe>
{route}</section>''')

(root / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                  + ''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls) + '</urlset>\n')
