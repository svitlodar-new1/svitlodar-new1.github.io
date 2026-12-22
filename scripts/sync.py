#!/usr/bin/env python3
"""Оновлення залишків і цін на сайті однією командою.

Що потрібно покласти в папку sync\\ :
  ao.xls  і  le.xls     — свіжі вигрузки залишків з 1С (Луцьк АО і Луцьк ЛЕ), 1С перезаписує їх щодня
  serviceAccount.json   — ключ Firebase (Налаштування проєкту → Облікові записи служби → Створити ключ). НЕ передавайте його нікому!
У папці data\\ лежать Asfora.xlsx та filter_світлодар.json (стара вигрузка сайту, змінюється рідко).
Запуск:  python scripts\\sync.py          (лише залишки й ціни; швидко; це робить sync_stock.bat)
         python scripts\\sync.py --pages  (ще й перебудувати сторінки товарів; це робить update_catalog.bat)
         python scripts\\sync.py --dry    (лише зібрати каталог, нічого не відправляти)
Потрібно: pip install openpyxl xlrd firebase-admin pillow"""
import sys, os, json, time, subprocess, glob
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
dry = '--dry' in sys.argv
pages = '--pages' in sys.argv
import re
def find(folder, name):
    for ext in ('.xls', '.xlsx'):
        f = os.path.join(BASE, folder, name + ext)
        if os.path.exists(f): return f
    sys.exit(f'Не знайдено файл {folder}\\{name}.xls (або .xlsx)')
ao, le = find('sync', 'ao'), find('sync', 'le')
asf = find('data', 'Asfora')
sb = os.path.join(BASE, 'data', 'filter_світлодар.json')
out = os.path.join(BASE, 'products.json')
cmd = [sys.executable, os.path.join(BASE, 'scripts', 'build_catalog.py'), ao, le, asf, out] + ([sb] if os.path.exists(sb) else [])
try: _old = json.load(open(out, encoding='utf-8'))
except Exception: _old = []
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stdout.strip()); 
if r.returncode: sys.exit('Помилка збирання каталогу:\n' + r.stderr[-1500:])
new = json.load(open(out, encoding='utf-8'))
# якщо в картки змінилась адреса (змінилась назва) — стара адреса перенаправляється на нову
_mp = os.path.join(BASE, 'data', 'merged_slugs.json')
_red = json.load(open(_mp, encoding='utf-8')) if os.path.exists(_mp) else {}
_cur = {v['c'].strip(): p['u'] for p in new for v in p['v']}
_live = {p['u'] for p in new}
for p in _old:
    for v in p['v']:
        t = _cur.get(v['c'].strip())
        if t and p['u'] not in _live and p['u'] != t: _red.setdefault(p['u'], t); break
for k in list(_red):
    t, n = _red[k], 0
    while t in _red and n < 10: t = _red[t]; n += 1
    if k in _live or t not in _live: _red.pop(k)
    else: _red[k] = t
json.dump(_red, open(_mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
# фото з 1С: якщо в public\\img лежить файл з іменем артикулу або коду 1С, використовуємо його замість зовнішніх посилань
imgdir = os.path.join(BASE, 'public', 'img')
fname = lambda x: re.sub(r'[^\w.-]', '_', str(x))
loc = 0
for p in new:
    for v in p['v']:
        for k in (v.get('s'), v.get('c')):
            if k and os.path.exists(os.path.join(imgdir, fname(k) + '.jpg')):
                v['i'] = '/img/' + fname(k) + '.jpg'; loc += 1
                if not p.get('image') or p['image'].startswith('http'): p['image'] = v['i']
                break
print(f'Фото з папки public\\img прив’язано до варіантів: {loc}')
# додаткові посилання на фото: data/photos_extra.json {код 1С: посилання}; наповнюється скриптом import_photo_links.py
xf = os.path.join(BASE, 'data', 'photos_extra.json')
if os.path.exists(xf):
    extra, n = json.load(open(xf, encoding='utf-8')), 0
    for p in new:
        for v in p['v']:
            if v['c'] in extra and not v.get('i'):
                v['i'] = extra[v['c']]; n += 1
                if not p.get('image'): p['image'] = v['i']
    print(f'Додаткових фото за посиланнями: {n}')
json.dump(new, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
if pages: subprocess.run([sys.executable, os.path.join(BASE, 'scripts', 'make_product_pages.py')])   # сторінки товарів і sitemap
if dry: sys.exit(f'Пробний запуск: зібрано {len(new)} позицій, на сайт нічого не відправлено.')

import firebase_admin
from firebase_admin import credentials, firestore
key = os.path.join(BASE, 'sync', 'serviceAccount.json')
if not os.path.exists(key): sys.exit('Немає sync\\serviceAccount.json (ключ Firebase).')
firebase_admin.initialize_app(credentials.Certificate(key))
db = firestore.client()
meta = db.collection('catalog').document('meta').get()
old_parts = meta.to_dict().get('parts', 0) if meta.exists else 0
existing = []
for i in range(old_parts):
    d = db.collection('catalog').document(f'c{i}').get()
    if d.exists: existing += d.to_dict().get('items', [])
ex = {p['id']: p for p in existing}
base_n = len([e for e in existing if not str(e.get('id', '')).startswith('n')])
if base_n and len(new) < 0.7 * base_n and '--force' not in sys.argv:   # захист від битого або неповного файлу
    sys.exit(f'Зупинено: у новому каталозі {len(new)} позицій, на сайті {base_n}. Схоже, вигрузка з 1С неповна. Перевірте файли (щоб все одно оновити: --force).')
for p in new:   # зберігаємо фото й опис, додані вручну в адмінці
    e = ex.get(p['id'])
    if e:
        for k in ('image', 'desc'):
            if not p.get(k) and e.get(k): p[k] = e[k]
items = new + [e for e in existing if str(e.get('id', '')).startswith('n')]   # позиції, створені вручну в адмінці
chunks, cur, size = [], [], 0
for p in items:
    sz = len(json.dumps(p, ensure_ascii=False).encode('utf-8'))
    if size + sz > 600000 and cur: chunks.append(cur); cur, size = [], 0
    cur.append(p); size += sz
if cur: chunks.append(cur)
for i, c in enumerate(chunks): db.collection('catalog').document(f'c{i}').set({'items': c})
for i in range(len(chunks), old_parts): db.collection('catalog').document(f'c{i}').delete()
db.collection('catalog').document('meta').set({'version': int(time.time() * 1000), 'parts': len(chunks)})
print(f'Готово: на сайт відправлено {len(items)} позицій у {len(chunks)} частинах.')
