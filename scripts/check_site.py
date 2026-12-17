"""Check static pages, local links and SEO metadata without third-party packages."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
errors = []

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.frames = []
        self.ids = []
        self.refs = []
        self.metas = {}
        self.canonical = []
        self.h1 = 0
        self.title = ''
        self.json_texts = []
        self.stack = []
        self.capture = None
        self.buffer = ''
        self.feed(path.read_text())
        self.close()
        if self.stack:
            errors.append(f'{path.name}: unclosed elements {self.stack}')

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'iframe':
            self.frames.append(a.get('src') or '')
        if tag not in VOID:
            self.stack.append(tag)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'html' and a.get('lang') != 'ru':
            errors.append(f'{self.path.name}: expected lang=ru')
        if tag == 'h1':
            self.h1 += 1
        if tag == 'title' or (tag == 'script' and a.get('type') == 'application/ld+json'):
            self.capture = tag
            self.buffer = ''
        if tag == 'meta':
            self.metas[a.get('name', a.get('property'))] = a.get('content')
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical.append(a.get('href'))
        if tag == 'img' and not all(k in a for k in ['alt', 'width', 'height']):
            errors.append(f'{self.path.name}: image needs alt/width/height')
        for key in ['href', 'src', 'data-include']:
            if a.get(key):
                self.refs.append(a[key])

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            errors.append(f'{self.path.name}: unexpected closing {tag}, stack={self.stack[-3:]}')
        else:
            self.stack.pop()
        if self.capture == tag:
            if tag == 'title':
                self.title = self.buffer
            else:
                self.json_texts.append(self.buffer)
            self.capture = None

    def handle_data(self, text):
        if self.capture:
            self.buffer += text

pages = {p.name: Page(p) for p in ROOT.glob('*.html')}
base = urlsplit(pages['index.html'].canonical[0])
origin = base.scheme+'://'+base.netloc
canonicals = set()
stores = []
for name, page in pages.items():
    def check(ok, message):
        if not ok:
            errors.append(f'{name}: {message}')
    check(page.h1 == 1, 'expected exactly one H1')
    check(bool(page.title), 'missing title')
    check(bool(page.metas.get('description')), 'missing description')
    check(len(page.canonical) == 1, 'expected one canonical URL')
    check(not [x for x,n in Counter(page.ids).items() if n > 1], 'duplicate IDs')
    if len(page.canonical) == 1:
        expected = origin+('/' if name == 'index.html' else '/'+name)
        check(page.canonical[0] == expected, 'canonical does not match page')
        check(page.metas.get('og:url') == expected, 'Open Graph URL differs from canonical')
        canonicals.add(expected)
    check(page.metas.get('og:title') == page.title, 'Open Graph title differs from title')
    for key in ['og:description','og:image','og:image:alt','twitter:card','twitter:image']:
        check(bool(page.metas.get(key)), 'missing '+key)
    raw = page.path.read_text()
    check('href="privacy.html"' in raw and 'href="contacts.html#seller"' in raw
          and 'href="delivery.html#returns"' in raw, 'missing customer information')
    check(len(page.frames) == (1 if name == 'contacts.html' else 0)
          and all(src.startswith('https://yandex.ru/map-widget/v1/?') for src in page.frames),
          'expected only the Yandex map on contacts')
    check('http://upakovka-vrn.ru' not in raw, 'insecure site URL')
    check('Оформить заказ' not in raw, 'catalogue must request a quote')
    for placeholder in ['example.com', 'denis@mail.ru', 'https://t.me/"', 'https://wa.me/"']:
        check(placeholder not in raw, 'placeholder '+placeholder)
    for text in page.json_texts:
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f'{name}: invalid JSON-LD: {exc}')
            continue
        check(data.get('@context') == 'https://schema.org', 'wrong JSON-LD context')
        graph = data.get('@graph', [])
        store = next((x for x in graph if x.get('@type') == 'Store'), None)
        check(store is not None, 'missing Store')
        if store:
            stores.append(store)
            check(store['email'] in raw.split('</head>')[1], 'store email not visible')
            check(store['address']['streetAddress'] in raw.split('</head>')[1], 'store address not visible')
        crumbs = [x for x in graph if x.get('@type') == 'BreadcrumbList']
        check(name == 'index.html' or len(crumbs) == 1, 'missing breadcrumbs')
        for c in crumbs:
            items = c['itemListElement']
            check([x['position'] for x in items] == list(range(1,len(items)+1)), 'invalid breadcrumb positions')
            check(items[-1]['item'] == page.canonical[0], 'breadcrumb URL differs from canonical')
    check(bool(page.json_texts), 'missing JSON-LD')
    for ref in page.refs + [page.metas.get('og:image','')]:
        parsed = urlsplit(ref)
        if parsed.scheme in ['mailto','tel'] or (parsed.netloc and parsed.netloc != base.netloc):
            continue
        rel = unquote(parsed.path).lstrip('/') or name
        if parsed.netloc and parsed.path in ('','/'):
            rel = 'index.html'
        target = ROOT / rel
        check(target.is_file(), 'broken local URL '+ref)
        if parsed.fragment and rel in pages:
            check(parsed.fragment in pages[rel].ids, 'missing anchor '+ref)
    for part in ['header','footer']:
        check((ROOT/f'partials/{part}.html').read_text().strip() in raw, f'{part} fallback differs from partial')

for key, values in [('title',[p.title for p in pages.values()]),('description',[p.metas.get('description') for p in pages.values()])]:
    if len(values) != len(set(values)):
        errors.append('Duplicate '+key)
if any(store != stores[0] for store in stores):
    errors.append('Store data differs between pages')
ns = {'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
sitemap = {n.text for n in ET.parse(ROOT/'sitemap.xml').findall('s:url/s:loc',ns)}
if sitemap != canonicals:
    errors.append('Sitemap and canonical pages differ')
if f'Sitemap: {origin}/sitemap.xml' not in (ROOT/'robots.txt').read_text():
    errors.append('robots.txt sitemap origin mismatch')
css = (ROOT/'css/style.css').read_text()
for ref in re.findall(r'url\(["\']?([^"\')]+)',css):
    if not (ROOT/'css'/ref).is_file():
        errors.append('Missing CSS image '+ref)
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PASS: {len(pages)} pages; HTML nesting, local links and anchors, images, unique metadata, JSON-LD, sitemap, static header/footer.')

# Only send public assets to the web root. Cart suggestions also load icons by name.
if sys.argv[1:2] == ['--stage']:
    output = Path(sys.argv[2])
    output.mkdir(exist_ok=False)
    public = set(pages) | {'robots.txt', 'sitemap.xml', 'favicon.svg', 'css/style.css',
                           'js/header-nav.js', 'js/prices.js', 'js/shop.js', 'js/search.js',
                           'fonts/Manrope-LICENSE.txt', 'fonts/manrope-cyrillic-wght-normal.woff2',
                           'fonts/manrope-latin-wght-normal.woff2', 'img/logo.svg'}
    public.update(f'img/items/{p.name}' for p in (ROOT / 'img/items').glob('*.webp'))
    for page in pages.values():
        public.update(re.findall(r'img/shop/[a-z-]+\.(?:webp|png)', page.path.read_text()))
    for name in sorted(public):
        source = ROOT / name
        if source.resolve() != source or not source.is_file():
            raise SystemExit(f'Unexpected public file: {name}')
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(f'PASS: {len(public)} public files staged in {output}')
