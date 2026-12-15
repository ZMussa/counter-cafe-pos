import argparse
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent
def database_path():
    configured = os.environ.get('CAFE_DB')
    if configured:
        return Path(configured).expanduser().resolve()
    legacy = ROOT / 'cafe.sqlite3'
    return legacy if legacy.is_file() else ROOT / 'data' / 'cafe.sqlite3'


MENU = [
    ('Espresso','Coffee',5500,'☕',{'Coffee beans':18}),
    ('Americano','Coffee',6500,'☕',{'Coffee beans':18}),
    ('Cappuccino','Coffee',8500,'☕',{'Coffee beans':18,'Milk':160}),
    ('Flat white','Coffee',9500,'☕',{'Coffee beans':18,'Milk':140}),
    ('Spanish latte','Coffee',10500,'☕',{'Coffee beans':18,'Milk':180,'Condensed milk':30}),
    ('Iced latte','Cold drinks',9500,'🧊',{'Coffee beans':18,'Milk':180}),
    ('Iced V60','Cold drinks',11000,'🧊',{'Coffee beans':22}),
    ('Iced matcha','Cold drinks',12000,'🍵',{'Matcha':4,'Milk':180}),
    ('Butter croissant','Bakery',6500,'🥐',{'Croissants':1}),
    ('Chocolate cookie','Bakery',5500,'🍪',{'Cookies':1}),
]

def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def digest(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 240000).hex()

def initialize(manager_password, cashier_password):
    with closing(connect()) as db, db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS ticket(id INTEGER PRIMARY KEY, created INTEGER, table_name TEXT, cart TEXT, sale_id INTEGER REFERENCES sale, dismissed INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS account(username TEXT PRIMARY KEY, role TEXT, salt TEXT, hash TEXT);
        CREATE TABLE IF NOT EXISTS session(token TEXT PRIMARY KEY, username TEXT REFERENCES account, expires INTEGER);
        CREATE TABLE IF NOT EXISTS stock(name TEXT PRIMARY KEY, unit TEXT, qty INTEGER, low INTEGER);
        CREATE TABLE IF NOT EXISTS product(id INTEGER PRIMARY KEY, name TEXT, category TEXT, price INTEGER, icon TEXT, recipe TEXT, active INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sale(id INTEGER PRIMARY KEY, request TEXT UNIQUE, cashier TEXT, created INTEGER, total INTEGER, method TEXT, tender INTEGER, service TEXT, note TEXT, lines TEXT);
        CREATE TABLE IF NOT EXISTS movement(id INTEGER PRIMARY KEY, name TEXT REFERENCES stock, delta INTEGER, reason TEXT, actor TEXT, created INTEGER);
        """)
        if db.execute('SELECT 1 FROM account LIMIT 1').fetchone():
            return
        for username, password in [('manager',manager_password),('cashier',cashier_password)]:
            salt = secrets.token_hex(16)
            db.execute('INSERT INTO account VALUES (?,?,?,?)',(username,username,salt,digest(password,salt)))
        db.executemany('INSERT INTO stock VALUES (?,?,?,?)',[
            ('Coffee beans','g',3000,500),('Milk','ml',8000,1000),
            ('Condensed milk','g',900,150),('Matcha','g',200,40),
            ('Croissants','pcs',24,5),('Cookies','pcs',24,5)])
        db.executemany('INSERT INTO product(name,category,price,icon,recipe) VALUES (?,?,?,?,?)',
                       [(n,c,p,i,json.dumps(r)) for n,c,p,i,r in MENU])

def require(condition, message):
    if not condition:
        raise ValueError(message)

def order(row):
    result = dict(row)
    result.pop('request')
    result['lines'] = json.loads(result['lines'])
    return result

def checkout(db, user, data):
    key = data.get('request')
    require(isinstance(key,str) and 1 <= len(key) <= 100,'Invalid checkout reference.')
    prior = db.execute('SELECT * FROM sale WHERE request=? AND cashier=?',(key,user)).fetchone()
    if prior:
        return order(prior)
    ticket_id = data.get('ticket')
    if ticket_id is not None:
        ticket = db.execute('SELECT * FROM ticket WHERE id=? AND sale_id IS NULL AND dismissed=0',(ticket_id,)).fetchone()
        require(ticket is not None,'This table order has already been closed.')
        data = dict(data,cart=json.loads(ticket['cart']),service='Dine in',note='Table '+ticket['table_name'])
    method, service = data.get('method'), data.get('service')
    require(method in ('Cash','Card','Wallet') and service in ('Dine in','Takeaway'),'Select a payment method and order type.')
    cart = data.get('cart')
    require(isinstance(cart,dict) and 1 <= len(cart) <= 100,'Add an item first.')
    lines, ingredients, total = [], {}, 0
    for product, quantity in cart.items():
        require(product.isdigit() and type(quantity) is int and 1 <= quantity <= 99,'Invalid item quantity.')
        item = db.execute('SELECT * FROM product WHERE id=? AND active=1',(product,)).fetchone()
        require(item is not None,'An item is no longer on the menu.')
        for name, amount in json.loads(item['recipe']).items():
            ingredients[name] = ingredients.get(name,0) + amount * quantity
        lines.append({'name':item['name'],'qty':quantity,'price':item['price']})
        total += item['price'] * quantity
    tender = data.get('tender') if method == 'Cash' else total
    require(type(tender) is int and total <= tender <= 100000000,'Enter enough cash to cover the total.')
    for name, amount in ingredients.items():
        updated = db.execute('UPDATE stock SET qty=qty-? WHERE name=? AND qty>=?',(amount,name,amount))
        require(updated.rowcount == 1,f'Insufficient stock for {name}.')
    now = int(time.time())
    sale = db.execute('INSERT INTO sale(request,cashier,created,total,method,tender,service,note,lines) VALUES (?,?,?,?,?,?,?,?,?)',
                      (key,user,now,total,method,tender,service,str(data.get('note',''))[:160],json.dumps(lines)))
    db.executemany('INSERT INTO movement(name,delta,reason,actor,created) VALUES (?,?,?,?,?)',
                   [(name,-amount,f'Sale #{sale.lastrowid}',user,now) for name,amount in ingredients.items()])
    if ticket_id is not None:
        db.execute('UPDATE ticket SET sale_id=? WHERE id=?',(sale.lastrowid,ticket_id))
    return order(db.execute('SELECT * FROM sale WHERE id=?',(sale.lastrowid,)).fetchone())

def settings(db):
    return dict(db.execute('SELECT key,value FROM settings'))

def submit_ticket(db, data):
    require(settings(db).get('ordering') == '1','Table ordering is currently closed.')
    table = str(data.get('table','')).strip()
    cart = data.get('cart')
    require(table.isascii() and table.isdigit() and 1 <= int(table) <= 99,'Enter a table number from 1 to 99.')
    require(isinstance(cart,dict) and 0 < len(cart) <= 30,'Add at least one item.')
    for item, qty in cart.items():
        require(item.isdigit() and type(qty) is int and 1 <= qty <= 20,'Invalid item quantity.')
        require(db.execute('SELECT 1 FROM product WHERE id=? AND active=1',(item,)).fetchone(),'An item is no longer available.')
    return db.execute('INSERT INTO ticket(created,table_name,cart) VALUES (?,?,?)',(int(time.time()),str(int(table)),json.dumps(cart))).lastrowid

class Handler(BaseHTTPRequestHandler):
    def send(self, status, payload, cookie=None):
        html = isinstance(payload,bytes)
        body = payload if html else json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8' if html else 'application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        if cookie is not None:
            self.send_header('Set-Cookie',cookie)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/':
            self.send(200,(ROOT/'index.html').read_bytes())
        elif urlsplit(self.path).path == '/menu':
            self.send(200,(ROOT/'menu.html').read_bytes())
        else:
            self.api(False)

    def do_POST(self):
        self.api(True)

    def api(self, write):
        try:
            with closing(connect()) as db, db:
                data = {}
                if write:
                    require(self.headers.get_content_type() == 'application/json','Use JSON.')
                    length = int(self.headers.get('Content-Length','0'))
                    require(0 < length <= 32000,'Invalid request size.')
                    data = json.loads(self.rfile.read(length))
                    require(isinstance(data,dict),'Invalid request.')
                target = urlsplit(self.path)
                path = target.path
                if not write and path == '/api/public-menu':
                    profile = settings(db)
                    products = [dict(r) for r in db.execute('SELECT id,name,category,price,icon FROM product WHERE active=1 ORDER BY id')]
                    return self.send(200,{'products':products,'profile':{k:profile.get(k,'') for k in ('name','instagram','facebook','ordering')}})
                if write and path == '/api/table-order':
                    db.execute('BEGIN IMMEDIATE')
                    ticket = submit_ticket(db,data)
                    db.commit()
                    return self.send(200,{'id':ticket})
                cookie = SimpleCookie(self.headers.get('Cookie',''))
                token = cookie['cafe'].value if 'cafe' in cookie else ''
                if write and path == '/api/login':
                    username = str(data.get('username','')).strip().lower()
                    password = data.get('password')
                    account = db.execute('SELECT * FROM account WHERE username=?',(username,)).fetchone()
                    if not isinstance(password,str) or len(password)>256 or not account or not hmac.compare_digest(digest(password,account['salt']),account['hash']):
                        return self.send(401,{'error':'Check your username and password.'})
                    token = secrets.token_urlsafe(32)
                    db.execute('DELETE FROM session WHERE expires<? OR token=?',(int(time.time()),cookie['cafe'].value if 'cafe' in cookie else ''))
                    db.execute('INSERT INTO session VALUES (?,?,?)',(token,username,int(time.time())+43200))
                    db.commit()
                    return self.send(200,{'ok':True},f'cafe={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200')
                account = db.execute('SELECT a.username,a.role FROM account a JOIN session s ON s.username=a.username WHERE s.token=? AND s.expires>?',(token,int(time.time()))).fetchone()
                if not account:
                    return self.send(401,{'error':'Sign in to continue.'})
                user, role = account
                manager = role == 'manager'
                if not write and path == '/api/qr':
                    if not manager:
                        return self.send(403,{'error':'Manager access required.'})
                    url = parse_qs(target.query).get('url',[''])[0]
                    parts = urlsplit(url)
                    require(parts.scheme in ('https','http') and parts.hostname and parts.path == '/menu' and len(url) <= 500,'Invalid menu URL.')
                    try:
                        import qrcode
                        from qrcode.image.svg import SvgPathFillImage
                    except ImportError:
                        return self.send(503,{'error':'Install requirements.txt to enable QR downloads.'})
                    from io import BytesIO
                    image = qrcode.make(url,image_factory=SvgPathFillImage)
                    buffer = BytesIO()
                    image.save(buffer)
                    body = buffer.getvalue()
                    self.send_response(200)
                    self.send_header('Content-Type','image/svg+xml')
                    self.send_header('Content-Disposition','attachment; filename="cafe-menu-qr.svg"')
                    self.send_header('Content-Length',str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if write and path == '/api/logout':
                    db.execute('DELETE FROM session WHERE token=?',(token,))
                    db.commit()
                    return self.send(200,{'ok':True},'cafe=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
                if not write and path == '/api/state':
                    db.execute('BEGIN')
                    products = [dict(row) for row in db.execute('SELECT * FROM product ORDER BY id')]
                    for item in products:
                        item['recipe'] = json.loads(item['recipe']) if manager else {}
                    response = {'user':user,'role':role,'products':[p for p in products if manager or p['active']],
                                'sales':[order(r) for r in db.execute('SELECT * FROM sale WHERE ? OR cashier=? ORDER BY id DESC',(manager,user))],
                                'profile':settings(db) if manager else {},
                                'tickets':[dict(r,cart=json.loads(r['cart'])) for r in db.execute('SELECT * FROM ticket WHERE sale_id IS NULL AND dismissed=0 ORDER BY id')],
                                'stock':[dict(r) for r in db.execute('SELECT * FROM stock ORDER BY name')] if manager else [],
                                'movements':[dict(r) for r in db.execute('SELECT * FROM movement ORDER BY id DESC LIMIT 80')] if manager else []}
                    return self.send(200,response)
                if write and path == '/api/sale':
                    db.execute('BEGIN IMMEDIATE')
                    receipt = checkout(db,user,data)
                    db.commit()
                    return self.send(200,receipt)
                if write and path == '/api/dismiss-ticket':
                    db.execute('UPDATE ticket SET dismissed=1 WHERE id=? AND sale_id IS NULL',(data.get('id'),))
                    db.commit()
                    return self.send(200,{'ok':True})
                if write and path == '/api/profile':
                    if not manager:
                        return self.send(403,{'error':'Manager access required.'})
                    profile = {'name':str(data.get('name','')).strip()[:80], 'ordering':'1' if data.get('ordering') == '1' else '0'}
                    for field in ('instagram','facebook','finedine'):
                        value = str(data.get(field,'')).strip()
                        url = urlsplit(value)
                        require(not value or (url.scheme == 'https' and url.hostname and not url.username and not url.password and len(value) <= 500),'Use a full HTTPS link.')
                        profile[field] = value
                    db.executemany('INSERT OR REPLACE INTO settings VALUES (?,?)',profile.items())
                    db.commit()
                    return self.send(200,{'ok':True})
                if write and path in ('/api/stock','/api/product','/api/ingredient'):
                    if not manager:
                        return self.send(403,{'error':'Manager access required.'})
                    db.execute('BEGIN IMMEDIATE')
                    if path == '/api/stock':
                        name, delta, reason = data.get('name'), data.get('delta'), str(data.get('reason','')).strip()
                        require(type(delta) is int and 0 < abs(delta) <= 10000000 and 0 < len(reason) <= 100,'Enter a whole-unit adjustment and a reason.')
                        changed = db.execute('UPDATE stock SET qty=qty+? WHERE name=? AND qty+?>=0',(delta,name,delta))
                        require(changed.rowcount == 1,'Stock cannot go below zero.')
                        db.execute('INSERT INTO movement(name,delta,reason,actor,created) VALUES (?,?,?,?,?)',(name,delta,reason,user,int(time.time())))
                    elif path == '/api/ingredient':
                        name = str(data.get('name','')).strip()
                        unit, low = data.get('unit'), data.get('low')
                        require(0 < len(name) <= 60 and unit in ('g','ml','pcs') and type(low) is int and 0 <= low <= 10000000,'Enter a name, unit and low-stock threshold.')
                        require(not db.execute('SELECT 1 FROM stock WHERE name=? COLLATE NOCASE',(name,)).fetchone(),'An ingredient already uses that name.')
                        db.execute('INSERT INTO stock VALUES (?,?,0,?)',(name,unit,low))
                    else:
                        name, category = str(data.get('name','')).strip(), str(data.get('category','')).strip()
                        price, recipe, item_id = data.get('price'), data.get('recipe'), data.get('id')
                        require(0 < len(name) <= 60 and 0 < len(category) <= 30 and type(price) is int and 0 < price <= 1000000,'Enter a name, category and valid price.')
                        available = {r[0] for r in db.execute('SELECT name FROM stock')}
                        require(isinstance(recipe,dict) and all(k in available and type(v) is int and 0 < v <= 100000 for k,v in recipe.items()),'Invalid recipe quantity.')
                        fields = (name,category,price,json.dumps(recipe),int(bool(data.get('active'))))
                        if item_id is None:
                            db.execute("INSERT INTO product(name,category,price,recipe,active,icon) VALUES (?,?,?,?,?,'☕')",fields)
                        else:
                            require(db.execute('UPDATE product SET name=?,category=?,price=?,recipe=?,active=? WHERE id=?',(*fields,item_id)).rowcount==1,'Menu item not found.')
                    db.commit()
                    return self.send(200,{'ok':True})
                self.send(404,{'error':'Page not found.'})
        except (ValueError,TypeError,AttributeError,sqlite3.IntegrityError) as error:
            self.send(400,{'error':str(error)})
        except sqlite3.OperationalError:
            self.send(503,{'error':'The database is busy. Try again.'})

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8765)
    parser.add_argument('--host',default='127.0.0.1')
    args = parser.parse_args()
    DB = database_path()
    manager_password = os.environ.get('CAFE_MANAGER_PASSWORD','')
    cashier_password = os.environ.get('CAFE_CASHIER_PASSWORD','')
    if not Path(DB).exists():
        if min(len(manager_password),len(cashier_password)) < 8 or manager_password == cashier_password:
            parser.error('Set distinct CAFE_MANAGER_PASSWORD and CAFE_CASHIER_PASSWORD values of at least eight characters before first launch.')
    DB.parent.mkdir(parents=True, exist_ok=True)
    initialize(manager_password,cashier_password)
    print(f'Café POS listening on http://{args.host}:{args.port}',flush=True)
    ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
