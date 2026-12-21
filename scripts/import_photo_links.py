#!/usr/bin/env python3
"""Додає посилання на фото з Excel-файлу в data/photos_extra.json (їх підхоплює sync.py).
Файл має містити в кожному рядку посилання на фото (https://...) і поруч ідентифікатор товару:
артикул, код 1С, штрихкод або точну назву. Приклад колонок: «Артикул | Фото».
Запуск:  python scripts/import_photo_links.py файл.xlsx"""
import sys, os, re, json
import openpyxl
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) < 2: sys.exit(__doc__)
P = json.load(open(os.path.join(BASE, 'products.json'), encoding='utf-8'))
D = json.load(open(os.path.join(BASE, 'details.json'), encoding='utf-8')) if os.path.exists(os.path.join(BASE, 'details.json')) else {}
n = lambda s: re.sub(r'[^0-9a-zа-яіїєґ]', '', str(s).lower())
key = {}
for p in P:
    for v in p['v']:
        for k in (v.get('s'), v['c'], (D.get(p['id'], {}).get('vs', {}).get(v['c'], {}) or {}).get('b'), p['name']):
            if k and len(n(k)) >= 5: key.setdefault(n(k), set()).add(v['c'])
        key.setdefault(n(p['name']), set()).add(v['c'])
f = os.path.join(BASE, 'data', 'photos_extra.json')
res = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
added = skipped = 0
for r in openpyxl.load_workbook(sys.argv[1], read_only=True).active.iter_rows(values_only=True):
    cells = [str(x).strip() for x in r if x not in (None, '')]
    url = next((c for c in cells if c.lower().startswith('http')), None)
    if not url: continue
    codes = set()
    for c in cells:
        if c != url and n(c) in key: codes |= key[n(c)]
    if not codes: skipped += 1; continue
    for c in codes: res[c] = url
    added += 1
json.dump(res, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'Додано посилань: {added}, рядків без збігу з товаром: {skipped}. Усього в data/photos_extra.json: {len(res)}')
