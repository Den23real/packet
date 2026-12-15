"""Read the shop's Excel export. Validate before generating any public files."""
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path
import re

MONTHS = 'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()
UNITS = {'шт': 'шт.', 'упак': 'упак.', 'рул': 'рулон', 'кг': 'кг', 'рулон': 'рулон',
         'упаковка': 'упак.', 'компл': 'компл.', 'пач': 'пач.', 'м': 'м', 'набор': 'набор'}
GROUPS = {
    'мешки мусорные': 'musor', 'пакет майка': 'mayka', 'пакет пвд': 'fasovka',
    'пакет пнд': 'fasovka', 'пакеты с вырубной ручкой': 'bags',
    'пакеты с петлевой ручкой': 'bags', 'пакеты с пластиковой ручкой': 'bags',
    'пленка пищевая': 'film', 'одноразовая посуда': 'cups', 'контейнеры': 'containers',
    'хозтовары': 'household', 'скотч': 'tape', 'клейкие ленты': 'tape',
    'салфетки и бумага': 'paper', 'подарочная упаковка': 'gift', 'посуда для кухни': 'kitchen'
}


def category(group, name):
    """The original export puts unrelated products under film and rubbish bags."""
    group = group.lower().replace('ё', 'е').translate(str.maketrans('', '', '"«»'))
    if group == 'мешки мусорные' and re.search('стирки|защитная', name, re.I):
        return 'household'
    if group == 'пленка пищевая':
        for pattern, key in [('маффин|форма алюмин', 'containers'), ('лист бумаж', 'paper'),
                             ('коврик', 'kitchen'), ('крафт|ручками', 'bags'),
                             ('пакет бумажный', 'fasovka')]:
            if re.search(pattern, name, re.I):
                return key
    return GROUPS.get(group, 'other')


def clean(value):
    return ' '.join(str(value).replace('¶', ' ').split()) if value is not None else ''


def display_name(name):
    """Expand unambiguous warehouse abbreviations, retaining measurements and codes."""
    for pattern, replacement in [
        (r'\bМеш мус\b', 'Мешки для мусора'), (r'^Май ', 'Пакет «майка» '),
        (r'^Фас пнд ', 'Фасовочный пакет ПНД '), (r'^ВУР ', 'С вырубной ручкой '),
        (r'^ПТЛ ', 'С петлевой ручкой '), (r'с пл\.?(?: )?руч\.?', 'с пластиковой ручкой '),
        (r'(?<=\d)л\b', ' л'), (r'(?<=\d)шт\b', ' шт.'),
        (r'(?<=\d) *[xх*] *(?=\d)', ' × '),
        (r' */ *(?=\d+ шт)', ' · '),
    ]:
        name = re.sub(pattern, replacement, name, flags=re.I)
    return clean(name)


def read_table(path):
    if path.suffix.lower() == '.xls':
        import xlrd
        book = xlrd.open_workbook(str(path))
        # row_values loses the cell type. An Excel error code can look like a price.
        sheets = [[[xlrd.error_text_from_code.get(cell.value, '#ERROR!')
                    if cell.ctype == xlrd.XL_CELL_ERROR else cell.value for cell in row]
                   for row in sheet] for sheet in book.sheets()]
    else:
        import openpyxl
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            sheets = [list(sheet.values) for sheet in book.worksheets]
        finally:
            book.close()
    tables = [sheet for sheet in sheets if any('номенклатура' in clean(v).lower()
                                               for row in sheet[:20] for v in row)]
    if len(tables) != 1:
        raise ValueError('Ожидается один лист с заголовком «Номенклатура, Упаковка»')
    return tables[0]


def parse_date(title):
    match = re.search(r'(\d{1,2})[ .\-/]+([а-я]+|\d{1,2})[ .\-/]+(\d{4})', title.lower())
    if not match:
        raise ValueError('Нет даты прайса в заголовке')
    day, month, year = match.groups()
    return date(int(year), int(month) if month.isdigit() else MONTHS.index(month)+1, int(day))


def cost(value):
    try:
        amount = Decimal(clean(value).replace(' ', '').replace(',', '.'))
    except InvalidOperation as error:
        raise ValueError('Некорректная цена') from error
    if not amount.is_finite() or not 0 < amount <= 10_000_000 or amount*100 != int(amount*100):
        raise ValueError('Нужна положительная цена с точностью до копейки')
    return int(amount*100)


def parse(rows):
    header, title = next((i, j) for i, row in enumerate(rows[:20]) for j, v in enumerate(row)
                         if 'номенклатура' in clean(v).lower())
    issued = parse_date(' '.join(clean(v) for row in rows[:header] for v in row))
    columns = [(i, j) for i, row in enumerate(rows[header:header+8], header)
               for j, v in enumerate(row) if clean(v).lower() == 'цена']
    if len(columns) != 1:
        raise ValueError('Ожидается одна колонка «Цена»')
    start, column = columns[0]
    terms = [clean(row[column]) for row in rows[header:start] if len(row) > column and clean(row[column])]
    if not any(t.lower() in ('руб.', 'руб', '₽', 'rub') for t in terms):
        raise ValueError('Не найдена валюта руб.')
    label = terms[0]
    if label.lower().startswith('мелкооптов'):
        label = 'Мелкооптовые цены'
    tax = next((t for t in terms if 'ндс' in t.lower()), '')
    if tax.lower() == 'не включает ндс':
        tax = 'без НДС'
    conditions = ' · '.join(filter(None, [label, tax, issued.strftime('%d.%m.%Y')]))
    items = {}
    group = ''
    for line, row in enumerate(rows[start+1:], start+2):
        name = clean(row[title]) if title < len(row) else ''
        raw = row[column] if column < len(row) else None
        if not name and not clean(raw):
            continue
        if name and not clean(raw) and ',' not in name:
            group = name
            continue
        name, _, suffix = name.rpartition(',')
        name = name.strip()
        unit = UNITS.get(suffix.strip().lower().rstrip('.'))
        if not group or not name or not unit:
            raise ValueError(f'Строка {line}: проверьте раздел, название и единицу после последней запятой')
        try:
            cents = cost(raw)
        except ValueError as error:
            raise ValueError(f'Строка {line}: {error}') from error
        uid = sha256(f'{group}|{name}|{unit}'.encode()).hexdigest()[:20]
        if uid in items:
            raise ValueError(f'Строка {line}: повтор позиции {name}')
        items[uid] = dict(name=display_name(name), unit=unit, cents=cents, group=group,
                          category=category(group, name))
    if not items:
        raise ValueError('Нет товаров с ценами')
    return issued, conditions, items


def load(directory):
    exports = {}
    for path in sorted(Path(directory).iterdir()):
        if path.name.startswith(('~$', '.')) or path.suffix.lower() not in ('.xls', '.xlsx'):
            continue
        try:
            issued, conditions, items = parse(read_table(path))
        except Exception as error:
            raise ValueError(f'{path.name}: {error}') from error
        if issued in exports:
            raise ValueError(f'Два прайса от {issued}, оставьте один файл за эту дату')
        exports[issued] = (path, conditions, items)
    if not exports:
        raise ValueError('Добавьте .xls или .xlsx в папку price')
    return exports[max(exports)]
