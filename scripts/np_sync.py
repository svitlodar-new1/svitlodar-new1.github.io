#!/usr/bin/env python3
"""Завантажує з Нової пошти ВСІ відділення й поштомати України (усі міста, селища, села)
і створює файли для сайту: public/np/idx.json (список населених пунктів) та public/np/<N>.json (відділення по областях).
Покупець на сайті вводить назву міста чи села, обирає зі списку й далі обирає відділення.

Ключ API: new.novaposhta.ua -> Налаштування -> Безпека -> Мої ключі API -> Створити ключ.
Ключ потрібен лише цьому скрипту на вашому комп'ютері, на сайт він не потрапляє.
Запуск:  python scripts\\np_sync.py ВАШ_КЛЮЧ      (або покладіть ключ у data\\np_key.txt)
Далі:    firebase deploy --only hosting
Оновлюйте раз на 1–2 місяці. Триває кілька хвилин."""
import sys, os, json, time, collections, urllib.request, shutil
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
kf = os.path.join(BASE, 'data', 'np_key.txt')
key = sys.argv[1] if len(sys.argv) > 1 else (open(kf).read().strip() if os.path.exists(kf) else os.environ.get('NP_API_KEY', ''))
if not key: print('Ключ не вказано: пробуємо без ключа (довідники НП часто доступні й так).')

def api(model, method, props):
    body = json.dumps({'apiKey': key, 'modelName': model, 'calledMethod': method, 'methodProperties': props}).encode()
    rq = urllib.request.Request('https://api.novaposhta.ua/v2.0/json/', body, {'Content-Type': 'application/json'})
    last = None
    for t in range(4):
        try:
            r = json.load(urllib.request.urlopen(rq, timeout=120))
            if not r.get('success'):
                sys.exit(f"Помилка API {model}/{method}: {r.get('errors') or r.get('errorCodes')}\n"
                         + ("Схоже, Нова пошта вимагає ключ API. Додайте його: GitHub → Settings → Secrets and variables → Actions → New repository secret, ім'я NP_API_KEY." if not key else "Перевірте, що ключ API Нової пошти правильний і діючий."))
            return r['data']
        except OSError as e:
            last = e; time.sleep(3)
    sys.exit(f'Немає зв’язку з api.novaposhta.ua: {last}')

rows, page = [], 1
while True:
    d = api('Address', 'getWarehouses', {'Page': str(page), 'Limit': '500', 'Language': 'UA'})
    rows += d
    print(f'  сторінка {page}: усього {len(rows)}', end='\r')
    if len(d) < 500: break
    page += 1
print(f'\nОтримано відділень і поштоматів: {len(rows)}')

g = lambda w, *ks: next((str(w[k]).strip() for k in ks if w.get(k)), '')
sett = {}   # ключ населеного пункту -> дані
for w in rows:
    st = g(w, 'WarehouseStatus')
    if st and st not in ('Working', 'Opening'): continue
    ref = g(w, 'SettlementRef', 'CityRef')
    name = g(w, 'SettlementDescription', 'CityDescription')
    desc = g(w, 'Description')
    if not ref or not name or not desc: continue
    s = sett.setdefault(ref, {'n': name, 'a': g(w, 'SettlementAreaDescription'), 'r': g(w, 'SettlementRegionsDescription'), 'w': []})
    s['w'].append(desc)
cnt = collections.Counter(s['n'] for s in sett.values())
areas = sorted({s['a'] or 'Інше' for s in sett.values()})
aidx = {a: i for i, a in enumerate(areas)}
def label(s):
    if cnt[s['n']] == 1: return s['n']
    return f"{s['n']} ({', '.join(x for x in [(s['r'] + ' р-н') if s['r'] else '', (s['a'] + ' обл.') if s['a'] and not s['a'].endswith('Крим') else s['a']] if x)})"
out = os.path.join(BASE, 'public', 'np'); shutil.rmtree(out, ignore_errors=True); os.makedirs(out, exist_ok=True)
idx, per = [], collections.defaultdict(dict)
for ref, s in sorted(sett.items(), key=lambda kv: -len(kv[1]['w'])):   # великі міста першими
    a = aidx[s['a'] or 'Інше']
    idx.append([label(s), a, ref]); per[a][ref] = sorted(s['w'], key=lambda t: (len(t.split(':')[0]), t))
json.dump(idx, open(os.path.join(out, 'idx.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(areas, open(os.path.join(out, 'areas.json'), 'w', encoding='utf-8'), ensure_ascii=False)   # назви областей за номерами з idx.json
for a, d in per.items(): json.dump(d, open(os.path.join(out, f'{a}.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
old = os.path.join(BASE, 'public', 'np.json')
if os.path.exists(old): os.remove(old)
mb = sum(os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)) / 1e6
print(f'Готово: {len(idx)} населених пунктів, {sum(len(s["w"]) for s in sett.values())} відділень/поштоматів, {len(areas)} областей, {mb:.1f} МБ -> public\\np')
