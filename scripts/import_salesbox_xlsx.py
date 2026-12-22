#!/usr/bin/env python3
"""Імпорт повної вигрузки зі старого сайту (Excel із колонками id, name, description, pictures, barcode, vendorCode…)
у data/salesbox_extra.json. Далі build_catalog.py (його викликає sync.py) бере звідти фото, описи й характеристики.
id у файлі = код 1С. Запуск:  python scripts/import_salesbox_xlsx.py фото.xlsx"""
import sys, os, re, json
import openpyxl
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) < 2: sys.exit(__doc__)
rows = list(openpyxl.load_workbook(sys.argv[1], read_only=True).active.iter_rows(values_only=True))
HDR = ['id', 'available', 'availableStatus', 'name', 'description', 'price', 'discount', 'url', 'barcode', 'vendorCode', 'units', 'minCount', 'step', 'externalId', 'modifierId', 'stockType', 'parentId', 'isGrouped', 'allowNegativeStock', 'special', 'isService', 'isFixedStep', 'isTop', 'addToCartAutomatically', 'pictures', 'video', 'categories', 'wholeSales', 'stocksCount']
if str(rows[0][0]).strip().isdigit():   # файл без рядка заголовків — беремо стандартний порядок колонок SalesBox
    rows = [HDR] + rows
H = rows[0]; ix = {h: i for i, h in enumerate(H)}
oldcat = {}
SP = re.compile(r'(?:^|\s)([А-ЯІЇЄҐA-Z][^:\n]{1,48}?):\s')
def specs(d):
    ms = list(SP.finditer(d)); out = []
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(d)
        k, v = m.group(1).strip(), d[m.end():end].strip(' ;,\n')
        if k and v and len(v) <= 120: out.append([k, v])
    return out[:30]
res = {}; kinds = {'text': 0, 'spec': 0}; pics = 0
for r in rows[1:]:
    g = lambda c: (str(r[ix[c]]).strip() if c in ix and r[ix[c]] not in (None, '') else '')
    code, name, d = g('id'), g('name'), g('description')
    if not code: continue
    x = {}
    pic = g('pictures')
    if pic.lower().startswith('http'): x['p'] = pic.split()[0]; pics += 1
    if d:
        if len(SP.findall(d)) >= 3: x['sp'] = specs(d); kinds['spec'] += 1
        elif len(d) >= 45 and not re.fullmatch(r'[\d\s.,/-]+', d) and d.lower()[:30] != name.lower()[:30]: x['d'] = d[:3000]; kinds['text'] += 1
    if g('categories'): oldcat[code] = g('categories')
    if g('barcode'): x['b'] = g('barcode')
    if x: res[code] = x
json.dump(res, open(os.path.join(BASE, 'data', 'salesbox_extra.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(oldcat, open(os.path.join(BASE, 'data', 'old_categories.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'Розділів старого сайту: {len(oldcat)}; ' + f'Товарів: {len(res)}; фото: {pics}; описів: {kinds["text"]}; наборів характеристик: {kinds["spec"]}')
