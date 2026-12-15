import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import xlrd
from openpyxl import Workbook

from pricing import load, parse


def example(value, title='Прайс-лист на 12 февраля 2026 г.'):
    return [[title], ['Номенклатура, Упаковка', 'Мелкооптовые ПАТЕНТ'],
            ['', 'руб.'], ['', 'Не включает НДС'], ['', 'Цена'],
            ['МЕШКИ МУСОРНЫЕ'], ['Мешки 120л, рул', value]]


class ImportTests(unittest.TestCase):
    def test_xls_error_is_not_a_price(self):
        sheet = [[xlrd.sheet.Cell(xlrd.XL_CELL_TEXT, value) for value in row]
                 for row in example('')]
        with tempfile.TemporaryDirectory() as folder, patch('xlrd.open_workbook') as book:
            (Path(folder) / 'prices.xls').touch()
            book.return_value.sheets.return_value = [sheet]
            sheet[-1][-1] = xlrd.sheet.Cell(xlrd.XL_CELL_ERROR, 7)
            with self.assertRaisesRegex(ValueError, 'prices.xls: Строка 7: Некорректная цена'):
                load(folder)
            sheet[-1][-1] = xlrd.sheet.Cell(xlrd.XL_CELL_NUMBER, 7)
            self.assertEqual(next(iter(load(folder)[2].values()))['cents'], 700)

    def test_numeric_and_comma(self):
        for value in (0.15, '0,15'):
            issued, terms, items = parse(example(value))
            self.assertEqual(issued.isoformat(), '2026-02-12')
            self.assertIn('без НДС', terms)
            row = next(iter(items.values()))
            self.assertEqual((row['unit'], row['cents'], row['category']), ('рулон',15,'musor'))

    def test_bad_price_or_duplicates(self):
        for value in (None, '', '???', 0, -5, 0.003):
            with self.assertRaises(ValueError):
                parse(example(value))
        with self.assertRaises(ValueError):
            parse(example(1) + [['Мешки 120л, рул', 2]])

    def test_newest_xlsx(self):
        with tempfile.TemporaryDirectory() as folder:
            for day, cost in ((15, '15,98'), (12, 12)):
                book = Workbook()
                for row in example(cost, f'Прайс на {day}.12.2026'):
                    book.active.append(row)
                book.save(Path(folder) / f'{day}.xlsx')
            path, terms, items = load(folder)
            self.assertEqual(path.name, '15.xlsx')
            self.assertEqual(next(iter(items.values()))['cents'],1598)
            self.assertEqual(list(items),list(parse(example(12))[2]))

    def test_unmapped_groups_and_mixed_units(self):
        _, _, items = parse(example(1) + [['Новая группа'], ['Товар, с запятой, кг', 15]])
        self.assertEqual(list(items.values())[-1]['category'], 'other')
        self.assertEqual(list(items.values())[-1]['unit'], 'кг')


if __name__ == '__main__':
    unittest.main()
