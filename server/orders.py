"""Mount this WSGI application at /api/orders behind the shop's HTTPS proxy."""
import base64
import hashlib
from contextlib import closing
import io
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
import zipfile
from email.message import EmailMessage
from pathlib import Path


def specification(encoded):
    """Only take readable values from the first sheet. Never forward the uploaded file."""
    import openpyxl
    data = base64.b64decode(encoded, validate=True)
    if len(data) > 1024 * 1024:
        raise ValueError
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if len(archive.infolist()) > 120 or sum(f.file_size for f in archive.infolist()) > 6000000:
            raise ValueError
        if any(f.filename.lower().endswith('.bin') for f in archive.infolist()):
            raise ValueError
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
    try:
        if len(book.worksheets) != 1:
            raise ValueError
        sheet = book.worksheets[0]
        if (sheet.max_row or 0) > 500 or (sheet.max_column or 0) > 20:
            raise ValueError
        rows = []
        for i, row in enumerate(sheet.values):
            if i >= 500 or len(row) > 20:
                raise ValueError
            line = ' | '.join(str(v) if v is not None else '' for v in row).strip(' |')
            if line:
                rows.append(line)
        result = '\n'.join(rows)
        if not result or len(result) > 50000:
            raise ValueError
        return result
    finally:
        book.close()


def deliver(number, text):
    msg = EmailMessage()
    msg['From'] = os.environ['SHOP_FROM']
    msg['To'] = os.environ['SHOP_INBOX']
    msg['Subject'] = 'Упаковка · заявка ' + number
    msg.set_content(text)
    with smtplib.SMTP_SSL(os.environ['SMTP_HOST'], int(os.getenv('SMTP_PORT', '465')),
                          timeout=12, context=ssl.create_default_context()) as server:
        server.login(os.environ['SMTP_USER'], os.environ['SMTP_PASSWORD'])
        server.send_message(msg)


def record_action(data):
    actions = {'search','empty_search','add','cart','checkout','delivery','kit','repeat',
               'phone','mail','copy','proposal_mail','submitted','proposal'}
    if os.getenv('SHOP_METRICS') != '1' or data.keys() != {'action','view'}:
        return '403 Forbidden', {}
    if data['action'] not in actions or data['view'] not in {'desktop','mobile'}:
        raise ValueError
    with closing(sqlite3.connect(Path(os.environ['SHOP_STATE']) / 'events.sqlite3')) as db:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS daily (day TEXT, action TEXT, view TEXT, hits INTEGER, PRIMARY KEY(day,action,view))')
            db.execute("INSERT INTO daily VALUES(date('now','+3 hours'),?,?,1) ON CONFLICT DO UPDATE SET hits=hits+1",
                       (data['action'],data['view']))
    return '200 OK', {}


def submit(env):
    origin = os.environ['SHOP_ORIGIN']
    if not origin.startswith('https://') or env.get('HTTP_ORIGIN') != origin:
        return '403 Forbidden', {}
    if env.get('REQUEST_METHOD') != 'POST' or env.get('CONTENT_TYPE','').split(';')[0] != 'application/json':
        return '400 Bad Request', {}
    size = int(env.get('CONTENT_LENGTH') or 0)
    if not 0 < size <= 1600000:
        return '413 Payload Too Large', {}
    data = json.loads(env['wsgi.input'].read(size))
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise ValueError
    if 'action' in data:
        return record_action(data)
    if os.getenv('SHOP_DIRECT') != '1':
        return '403 Forbidden', {}
    name, contact, body = (data.get(key, '').strip() for key in ('name','contact','body'))
    if not (len(name) <= 80 and 0 < len(body) <= 70000 and len(contact) <= 150):
        raise ValueError
    if not (re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',contact) or
            (re.fullmatch(r'[+() 0-9-]+',contact) and 7 <= len(re.sub(r'\D','',contact)) <= 15)):
        return '422 Unprocessable Entity', {'error':'Проверьте телефон или почту.'}
    if any(c in name + contact for c in '\n\r'):
        raise ValueError
    # Keep only short-lived hashes and receipt numbers outside the web root.
    now = int(time.time())
    remote = hashlib.sha256(env['REMOTE_ADDR'].encode()).hexdigest()
    digest = hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()
    db = sqlite3.connect(Path(os.environ['SHOP_STATE']) / 'requests.sqlite3', timeout=5)
    try:
        db.execute('CREATE TABLE IF NOT EXISTS requests (token TEXT PRIMARY KEY, ip TEXT, ts INTEGER, num TEXT, sent INTEGER)')
        with db:
            db.execute('DELETE FROM requests WHERE ts < ?', (now-600,))
            known = db.execute('SELECT num, sent FROM requests WHERE token=?', (digest,)).fetchone()
            if known:
                if known[1]:
                    return '200 OK', {'number': known[0]}
                return '409 Conflict', {'error':'Запрос ещё обрабатывается. Повторите проверку позже.'}
            if db.execute('SELECT count(*) FROM requests WHERE ip=?', (remote,)).fetchone()[0] >= 6:
                return '429 Too Many Requests', {'error':'Слишком много заявок. Попробуйте позже или позвоните.'}
            number = secrets.token_hex(5).upper()
            db.execute('INSERT INTO requests VALUES (?,?,?,?,0)',(digest,remote,now,number))
        try:
            if data.get('file'):
                try:
                    body += '\n\nСпецификация\n' + specification(data['file'])
                except Exception:
                    raise ValueError('xlsx') from None
            deliver(number, f'{name}\n{contact}\n\n{body}')
        except Exception:
            with db:
                db.execute('DELETE FROM requests WHERE token=?',(digest,))
            raise
        with db:
            db.execute('UPDATE requests SET sent=1 WHERE token=?',(digest,))
        return '201 Created', {'number':number}
    finally:
        db.close()


def application(environ, start_response):
    try:
        status, reply = submit(environ)
    except ValueError as exc:
        status = '400 Bad Request'
        reply = {'error':'Проверьте файл XLSX или вставьте строки вручную.' if str(exc) == 'xlsx' else 'Проверьте поля заявки.'}
    except Exception:
        status, reply = '503 Service Unavailable', {}
    start_response(status, [('Content-Type','application/json; charset=utf-8'), ('Cache-Control','no-store')])
    return [json.dumps(reply, ensure_ascii=False).encode()]
