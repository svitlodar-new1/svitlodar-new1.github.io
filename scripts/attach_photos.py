#!/usr/bin/env python3
"""Прив'язує фото з 1С до товарів.
Використання:  python scripts/attach_photos.py ПАПКА_З_ФОТО [products.json]
ПАПКА може бути:
  а) просто папка з файлами, названими за артикулом або кодом 1С (напр. MCN116.jpg, 97007189.png);
  б) вигрузка 1С «Обмін з сайтом» (є файл import.xml і папка import_files): фото беруться за <Артикул>.
Результат: фото (до 900 px, JPEG) у public/img, а в products.json проставлені посилання на них.
Потрібно: pip install pillow"""
import sys, os, re, json, glob
import xml.etree.ElementTree as ET
from PIL import Image

src = sys.argv[1]; pj = sys.argv[2] if len(sys.argv) > 2 else 'products.json'
out = os.path.join(os.path.dirname(os.path.abspath(pj)), 'public', 'img'); os.makedirs(out, exist_ok=True)
norm = lambda s: re.sub(r'[^0-9a-zа-яіїєґ]', '', str(s).lower())
fname = lambda s: re.sub(r'[^\w.-]', '_', str(s))
P = json.load(open(pj, encoding='utf-8'))
idx = {}
for p in P:
    for v in p['v']:
        for k in (v.get('s'), v.get('c')):
            if k: idx.setdefault(norm(k), []).append((p, v))

pairs = []   # (ключ, шлях до файлу)
EXT = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif')
xmls = glob.glob(os.path.join(src, '**', 'import*.xml'), recursive=True)
for x in xmls:   # CommerceML
    base = os.path.dirname(x)
    for el in ET.parse(x).getroot().iter():
        if el.tag.split('}')[-1] != 'Товар': continue
        ch = {c.tag.split('}')[-1]: [] for c in el}
        for c in el: ch[c.tag.split('}')[-1]].append((c.text or '').strip())
        key = (ch.get('Артикул') or [''])[0]
        for pic in ch.get('Картинка', [])[:1]:
            f = os.path.join(base, pic)
            if key and os.path.exists(f): pairs.append((key, f))
for f in glob.glob(os.path.join(src, '**', '*'), recursive=True):
    if f.lower().endswith(EXT) and 'import_files' not in f.replace('\\', '/'):
        pairs.append((os.path.splitext(os.path.basename(f))[0], f))

done = set(); matched = 0; unmatched = []
for key, f in pairs:
    hit = idx.get(norm(key))
    if not hit: unmatched.append(os.path.basename(f)); continue
    try: im = Image.open(f).convert('RGB')
    except Exception: unmatched.append(os.path.basename(f)); continue
    im.thumbnail((900, 900))
    name = fname(hit[0][1].get('s') or hit[0][1]['c']) + '.jpg'
    if name not in done:
        im.save(os.path.join(out, name), 'JPEG', quality=84, optimize=True); done.add(name)
    for p, v in hit:
        v['i'] = '/img/' + name
        if not p.get('image'): p['image'] = '/img/' + name
    matched += 1
json.dump(P, open(pj, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'Знайдено файлів: {len(pairs)}, прив\'язано до товарів: {matched}, без пари: {len(unmatched)}')
if unmatched: print('Без пари (перші 15):', ', '.join(unmatched[:15]))
