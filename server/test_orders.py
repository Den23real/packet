import base64
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import openpyxl
import orders


class Requests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, SHOP_STATE=folder.name, SHOP_ORIGIN='https://shop.test', SHOP_DIRECT='1')
        env.start()
        self.addCleanup(env.stop)
        delivery = patch('orders.deliver')
        self.mail = delivery.start()
        self.addCleanup(delivery.stop)

    def send(self, **fields):
        raw = json.dumps(dict({'name':'Анна','contact':'sales@example.com','body':'Стаканы 200 мл'}, **fields)).encode()
        env = dict(HTTP_ORIGIN='https://shop.test', REQUEST_METHOD='POST', CONTENT_TYPE='application/json',
                   CONTENT_LENGTH=str(len(raw)), REMOTE_ADDR='127.0.0.1')
        env['wsgi.input'] = io.BytesIO(raw)
        statuses = []
        response = orders.application(env, lambda status, headers: statuses.append(int(status[:3])))
        return statuses[0], json.loads(response[0])

    @patch.dict(os.environ, SHOP_METRICS='1')
    def test_aggregate(self):
        self.assertEqual(orders.record_action({'action':'add','view':'mobile'})[0],'200 OK')
        self.assertEqual(orders.record_action({'action':'add','view':'mobile','name':'Test'})[0],'403 Forbidden')
        self.mail.assert_not_called()

    def test_contact_without_name(self):
        self.assertEqual(self.send(name='')[0], 201)
        self.assertEqual(self.send(name='',contact='')[0], 422)

    def test_duplicates(self):
        code, first = self.send()
        self.assertEqual(code,201)
        self.assertEqual(self.send(),(200,first))
        self.mail.assert_called_once()

    @patch.dict(os.environ, SHOP_DIRECT='0', SHOP_METRICS='1')
    def test_metrics_only(self):
        self.assertEqual(self.send()[0], 403)
        self.mail.assert_not_called()

    def test_rate_limit(self):
        for i in range(6):
            self.assertEqual(self.send(body=str(i))[0], 201)
        self.assertEqual(self.send(body='7')[0], 429)
        self.assertEqual(self.send(body='0')[0], 200)
        self.assertEqual(self.mail.call_count, 6)

    def test_failure_and_retry(self):
        self.mail.side_effect = OSError()
        self.assertEqual(self.send(), (503,{}))
        self.mail.side_effect = None
        self.assertEqual(self.send()[0],201)

    def test_validation(self):
        self.assertEqual(self.send(contact='123')[0],422)
        self.assertEqual(self.send(file='broken')[0],400)
        self.mail.assert_not_called()

    def test_sheet(self):
        book = openpyxl.Workbook()
        book.active.append(['Стаканы',50])
        data = io.BytesIO()
        book.save(data)
        self.assertEqual(self.send(file=base64.b64encode(data.getvalue()).decode())[0],201)
        self.assertIn('Стаканы | 50',self.mail.call_args.args[1])


if __name__ == '__main__':
    unittest.main()
