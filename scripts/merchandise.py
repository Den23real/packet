"""Presentation of the public price sheet. Counts are examples, never minimum orders."""
import re
from html import escape

from thumbnails import thumbnail


def enrich(item):
    name = item['name']
    item['picture'] = thumbnail(item['category'], name, item['group'])
    counts = re.findall(r'(?<![\d.,])(\d+)\s*шт\.', name)
    if item['unit'] == 'шт.' and len(counts) == 1 and 1 < int(counts[0]) <= 999999:
        item['count'] = int(counts[0])
    fields = {}
    dimension = re.search(r'\d+(?:,\d+)?(?:\s*(?:см|мм)?\s*[×хx]\s*\d+(?:,\d+)?){1,2}', name)
    if dimension:
        fields['Размер'] = re.sub(r'\s*[×хx]\s*', ' × ', dimension[0])
    for key, pattern in [('Объём', r'(\d+)\s*(мл|л)\b'), ('Толщина', r'(\d+)\s*(мкр?м?)\b'),
                         ('Количество', r'(\d+)\s*(шт)\.')]:
        value = re.search(pattern, name, re.I)
        if value:
            fields[key] = value[1] + ' ' + ('мкм' if key == 'Толщина' else value[2])
    material = re.search(r'\b(ПНД|ПВД|ПП)\b', name, re.I)
    if material:
        fields['Материал'] = material[0].upper()
    handle = {'die': 'Вырубная', 'loop': 'Петлевая', 'handle': 'Пластиковая'}
    if item['category'] == 'bags' and item['picture'] in handle and 'ручк' in item['group'].lower():
        fields['Ручка'] = handle[item['picture']]
    item['fields'] = fields
    if item.get('count'):
        title = re.sub(r' · \d+ шт\.$', '', name)
        if item['category'] == 'mayka':
            # Leave ambiguous warehouse codes in the full name and order.
            title = re.sub(r'\s+\d+(?:,\d+)?т\s*$', '', title)
            title = re.sub(r'\s*\((\d+)мкр?\)\s*', r' · \1 мкм · ', title)
            title = re.sub(r'(?<=\d)\+(?=\d)', ' + ', title)
        item['title'] = title


def price_description(item):
    name = escape(item['name'])
    count = item.get('count')
    if not count:
        return f'<h3>{name}</h3>'
    if item['cents'] is None:
        return f'<h3>{name}</h3>'
    total = item['cents'] * count
    amount = str(total // 100) + (f',{total % 100:02}' if total % 100 else '')
    title = escape(item['title'])
    return (f'<h3>{title}</h3><span class="pack-example">За {count} шт. ≈ {amount} ₽</span>'
            f'<details class="source-name"><summary>Название в прайсе</summary><p>{name}</p></details>')


# These are requested characteristics, subject to availability.
options = {
    'Стаканы и чашки': ['100 мл', '180 мл', '200 мл', '500 мл'],
    'Рюмки и фужеры': ['50 мл', '100 мл'],
    'Бытовые пакеты': ['20 л', '30 л', '60 л'],
    '«Крепыш» для дома': ['30 л', '60 л'],
    '«Крепыш» для организаций': ['120 л', '180 л', '240 л'],
    'Столовые приборы': ['Вилки', 'Ножи', 'Чайные ложки', 'Столовые ложки', 'Размешиватели', 'Трубочки'],
    'Контейнеры с крышкой': ['125 мл', '250 мл', '500 мл', '750 мл', '1000 мл'],
    'Тарелки и миски': ['Тарелки', 'Миски'],
    'Бумажные салфетки': ['Однослойные', 'Двухслойные', 'Трёхслойные'],
    'Алюминиевая фольга': ['30 см × 5 м', '30 см × 10 м', '30 см × 25 м'],
    'Zip-lock с замком': ['4 × 6', '8 × 12', '10 × 15', '20 × 30', '25 × 35'],
    'Перчатки и бахилы': ['Перчатки', 'Бахилы'],
}


def variant_input(key, index, title):
    uid = f'option-{key}-{index}'
    values = ''.join(f'<option value="{value}"></option>' for value in options.get(title, []))
    hint = 'Объём и назначение' if title == 'Стаканы и чашки' else 'Размер, тип или цвет'
    return (f'<label class="variant" hidden>{hint}<input type="text" list="{uid}" maxlength="80" '
            f'placeholder="Уточнить у продавца" aria-label="{hint} — {escape(title)}"></label>'
            f'<datalist id="{uid}">{values}</datalist>')
