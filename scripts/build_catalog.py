#!/usr/bin/env python3
"""Збирає products.json з вигрузок залишків (xlsx) і Asfora, об'єднуючи позиції з різним
струмом/потужністю/кольором тощо в одну позицію з вибором варіантів.
Використання: python3 build_catalog.py ao.xlsx le.xlsx Asfora.xlsx products.json
(.xls спершу конвертуйте: soffice --headless --convert-to xlsx файл.xls)"""
import sys, os, re, json, hashlib, collections
from openpyxl import load_workbook

AO, LE, ASF, OUT = sys.argv[1:5]
SB = sys.argv[5] if len(sys.argv) > 5 else None
L = 'A-Za-zА-Яа-яІіЇїЄєҐґ'
NB = rf'(?<![{L}0-9.,])'
NA = rf'(?![{L}0-9])'
NBW = rf'(?:(?<![{L}0-9.,])|(?<=[xхXХ*]))'
CYR2LAT = str.maketrans('ВСВсв', 'BCBcb')
BREAKER = re.compile(r'авт|диф|\b[1-4]\s?P\b|^[1-4]\s?пол', re.I)
COLORS = r'(біл\w*|чорн\w*|сір\w*|антрацит\w*|графіт\w*|сталь|алюміній|червон\w*|жовт\w*|син\w*|зелен\w*|коричнев\w*|беж\w*|срібл\w*|золот\w*|крем\w*|бронз\w*|шампан\w*|перлин\w*|помаранч\w*|прозор\w*|мідь|слонов\w+ кістк\w*)'
OPTS = ['Струм', 'Характеристика', 'Відключаюча здатність', 'Струм витоку', 'Потужність', 'Напруга', 'Жили', 'Переріз',
        'Діаметр', 'Розмір', 'Довжина', 'Кількість постів', 'Колір', 'Виробник', 'Версія']

def num(x): return str(x).replace('.', ',')
RULES = [  # (атрибут, regex, форматер, лише для автоматів)
    ('Струм витоку', re.compile(rf'{NB}(\d+)\s?(?:mA|мА){NA}', re.I), lambda m: f'{m[1]} мА', False),
    ('Відключаюча здатність', re.compile(rf'{NB}(\d+(?:[.,]\d+)?)\s?[kкKК][АAаa]{NA}'), lambda m: f'{num(m[1])} кА', False),
    ('Потужність', re.compile(rf'{NBW}(\d+(?:[.,]\d+)?)\s?(?:W|Вт){NA}', re.I), lambda m: f'{num(m[1])} Вт', False),
    ('Напруга', re.compile(rf'{NB}(\d{{2,3}}(?:[.,]\d+)?)\s?(?:V|В){NA}'), lambda m: f'{num(m[1])} В', False),
    ('Переріз', re.compile(rf'{NB}(\d+\s?[xхХX×]\s?\d+(?:[.,]\d+)?)(?![{L}\d])'), lambda m: re.sub(r'\s|[xXХ×]', lambda k: '' if k[0].isspace() else 'х', m[1]), False),
    ('Розмір', re.compile(rf'{NB}(\d+\*\d+(?:\*\d+)?)(?:\s?(?:mm|мм))?{NA}'), lambda m: m[1].replace('*', '×'), False),
    ('Розмір', re.compile(rf'{NB}(\d+(?:[.,]\d+)?)\s?(?:мм|mm){NA}', re.I), lambda m: f'{num(m[1])} мм', False),
    ('Діаметр', re.compile(rf'(?<![{L}0-9])[dDдД]\s?(\d+(?:[.,]\d+)?){NA}'), lambda m: f'{num(m[1])} мм', False),
    ('Довжина', re.compile(rf'(?<![{L}0-9])L\s?(\d{{2,5}}){NA}'), lambda m: f'{m[1]} мм', False),
    ('Довжина', re.compile(rf'{NB}(\d+(?:[.,]\d+)?)\s?м{NA}'), lambda m: f'{num(m[1])} м', 'not_breaker'),
    ('Кількість постів', re.compile(rf'(?<![{L}0-9])(\d)-а{NA}', re.I), lambda m: f'{m[1]}-пост', False),
]
CURVE = re.compile(rf'(?<![{L}0-9])([BCDВСD])\s?(\d{{1,3}})(?:\s?[АA])?(?![0-9{L}])')
AMPS = re.compile(rf'{NB}(\d{{1,4}}(?:[.,]\d+)?)\s?[АA]{NA}')
COLOR = re.compile(rf'(?<![{L}]){COLORS}(?![{L}])', re.I)

def mask(text, breaker):
    """Повертає (маска з {Атрибут}, {атрибут: значення}, {атрибут: оригінальний текст})."""
    attrs, raw, s = {}, {}, text
    def sub(attr, m, val, ph=None):
        nonlocal s
        attrs[attr] = val; raw[attr] = m.group(0)
        s = s[:m.start()] + (ph or '{%s}' % attr) + s[m.end():]
    if breaker:
        m = CURVE.search(s)
        if m:
            attrs['Характеристика'] = m[1].translate(CYR2LAT).upper(); raw['Характеристика'] = m[1]
            attrs['Струм'] = f'{m[2]} А'; raw['Струм'] = m[0][len(m[1]):].strip()
            s = s[:m.start()] + '{Характеристика} {Струм}' + s[m.end():]
    for attr, rx, fmt, only in RULES:
        if attr in attrs or (only == 'not_breaker' and breaker): continue
        m = rx.search(s)
        if m: sub(attr, m, fmt(m))
    if 'Струм' not in attrs:
        m = AMPS.search(s)
        if m: sub('Струм', m, f'{num(m[1])} А')
    m = COLOR.search(s)
    if m: sub('Колір', m, m[0].lower())
    return s, attrs, raw

BRANDS = {'DELUX': 'DELUX', 'SCHNEIDER': 'Schneider Electric', 'MONO ELECTRIC': 'Mono Electric', 'АСКО': 'АСКО', 'CHINT': 'CHINT',
    'HAGER': 'Hager', 'APRO': 'APRO', 'OSRAM': 'OSRAM', 'PHILIPS': 'Philips', 'NEOMAX': 'NEOMAX', 'LUXE CUBE': 'LUXE CUBE',
    'VIDEX': 'VIDEX', 'СКІМ': 'СКІМ', 'ДКС': 'ДКС', 'УЕА': 'УЕА', 'MAGNUM': 'Magnum', 'LIDER': 'LIDER', 'LEDVANCE': 'Ledvance',
    'VIOLUX': 'Violux', 'FERON': 'FERON', 'СЕНДЗІМІРА': 'Сендзіміра', 'WAGO': 'WAGO', 'ELEKTRO': 'Elektro', 'EATON': 'EATON',
    'КОПОС': 'Копос', 'ETI': 'ETI', 'НІК': 'НІК', 'BORSAN': 'Borsan', 'ELMAR': 'Elmar', 'DIGITOP': 'DigiTop', 'ARIA': 'ARIA',
    'ELBI': 'ELBI', 'VEGA': 'VEGA', 'ABB': 'ABB', 'LUXEL': 'LUXEL', 'TAKEL': 'TAKEL', 'LOGIK POWER': 'LOGIK POWER', 'SIGNIFY': 'Signify'}
TYPES = {'викл': ('Вимикач', 'Вимикачі'), 'перемикач': ('Перемикач', 'Вимикачі'), 'роз': ('Розетка', 'Розетки та вилки'),
    'розетка': ('Розетка', 'Розетки та вилки'), 'вилка': ('Вилка', 'Розетки та вилки'), 'подовжувач': ('Подовжувач', 'Розетки та вилки'),
    'сил.роз.': ('Силова розетка', 'Розетки та вилки'), 'вилка переносна': ('Вилка переносна', 'Розетки та вилки'),
    'кабель': ('Кабель', 'Кабель і провід'), 'дата-каб.': ('Дата-кабель', 'Кабель і провід'),
    'лед.лампа': ('LED лампа', 'Лампи'), 'лампа галог': ('Галогенна лампа', 'Лампи'), 'лампа люм.сп': ('Люмінесцентна лампа', 'Лампи'),
    'лампа люм': ('Люмінесцентна лампа', 'Лампи'), 'лампа эн.сбер': ('Енергозберігаюча лампа', 'Лампи'), 'стартер': ('Стартер', 'Лампи'),
    'баласт': ('Баласт', 'Лампи'), 'лед.св': ('LED світильник', 'Світильники'), 'лед.св.офісний': ('LED світильник офісний', 'Світильники'),
    'св.': ('Світильник', 'Світильники'), 'св.точеч': ('Точковий світильник', 'Світильники'), 'св.настен': ('Настінний світильник', 'Світильники'),
    'св.сад-пар': ('Садово-парковий світильник', 'Світильники'), 'св.спец': ('Світильник спец.', 'Світильники'),
    'лед.прожектор': ('LED прожектор', 'Світильники'), 'лед.прожектор трек': ('LED прожектор трековий', 'Світильники'),
    'лед.св.настол': ('Настільний LED світильник', 'Світильники'), 'лед.св.меб': ('Меблевий LED світильник', 'Світильники'),
    'лед.пра': ('Драйвер LED', 'Світильники'), 'ел.рамка': ('Рамка', 'Рамки'), 'крепеж': ('Кріплення', 'Кріплення'),
    'держатель': ('Тримач', 'Кріплення'), 'клем': ('Клема', 'Клеми та арматура'), 'сіп-арматура': ('СІП-арматура', 'Клеми та арматура'),
    'сип-арматура': ('СІП-арматура', 'Клеми та арматура'), 'кор.монтаж': ('Монтажна коробка', 'Щити та коробки'),
    'щит пласт': ('Щит пластиковий', 'Щити та коробки'), 'щит мет': ('Щит металевий', 'Щити та коробки'),
    '1пол': ('1-пол.', 'Автоматичні вимикачі'), '2пол': ('2-пол.', 'Автоматичні вимикачі'), '3пол': ('3-пол.', 'Автоматичні вимикачі'),
    '4пол': ('4-пол.', 'Автоматичні вимикачі'), 'авт': ('Автоматичний вимикач', 'Автоматичні вимикачі'),
    'сил.авт': ('Силовий автомат', 'Автоматичні вимикачі'), 'дифавт': ('Диф. автомат', 'Автоматика та захист'),
    'дифреле': ('Диф. реле', 'Автоматика та захист'), 'контактор': ('Контактор', 'Автоматика та захист'), 'реле': ('Реле', 'Автоматика та захист'),
    'трубка термозб': ('Трубка термозбіжна', 'Ізоляція та гофра'), 'ізострічка': ('Ізострічка', 'Ізоляція та гофра'),
    'гоф.тр': ('Гофротруба', 'Ізоляція та гофра'), 'гоф.кр': ('Гофра кріплення', 'Ізоляція та гофра'),
    'лот.мет': ('Лоток металевий', 'Лотки та кабель-канали'), 'каб.кан': ('Кабель-канал', 'Лотки та кабель-канали'),
    'эл.акс': ('Електроаксесуар', 'Аксесуари'), 'лед.акс': ('LED аксесуар', 'Аксесуари'), 'др.свет.акс': ('Аксесуар для освітлення', 'Аксесуари'),
    'эл.уст.изд': ('Електровиріб', 'Аксесуари'), 'електролічильник': ('Електролічильник', 'Лічильники'),
    'батарейка лужна': ('Батарейка', 'Батарейки'), 'бат.': ('Батарейка', 'Батарейки'), 'дат. руху': ('Датчик руху', 'Датчики'),
    'дат.руху': ('Датчик руху', 'Датчики'), 'гірлянда зовніш.': ('Гірлянда зовнішня', 'Гірлянди'), 'мет.рук': ('Металорукав', 'Ізоляція та гофра'),
    'шина нульова': ('Шина нульова', 'Клеми та арматура')}
KW = [(r'наконечник|гільз|клем|затискач|рейк[аи] dін|шина нульов|ізолятор', 'Клеми та арматура'),
      (r'гофр|ізострічк|термозб|трубка|ізоляц', 'Ізоляція та гофра'), (r'лоток|кабель-канал|короб ?\d|канал кабельн', 'Лотки та кабель-канали'),
      (r'рамка', 'Рамки'), (r'батарейк|елемент живлення|акумулятор', 'Батарейки'), (r'датчик|дат\.', 'Датчики'), (r'лічильник', 'Лічильники'),
      (r'гірлянд', 'Гірлянди'), (r'щит|бокс|коробк|шафа', 'Щити та коробки'),
      (r'кабел|провод|провід|швп|ввг|пвс|пв-3|шнур', 'Кабель і провід'), (r'лампа|лампочк|led\b|лед\.', 'Лампи'),
      (r'світильник|світ-к|прожектор|ліхтар|люстра|бра\b|стрічка світлодіодна', 'Світильники'),
      (r'контактор|реле|диференц|дифавт|диф\.|пускач|захисту|запобіжник|розрядник|узо\b', 'Автоматика та захист'),
      (r'автомат|вимикач|перемикач', 'Вимикачі'), (r'розетк|вилка|подовжувач|перехідник|трійник', 'Розетки та вилки'),
      (r'шайба|гвинт|шуруп|дюбель|болт|гайка|анкер|бур\b|хомут|стрічка монтажна|кріплен|саморіз|кронштейн|тримач|скоба|стяжка', 'Кріплення')]

MOBILE = {'Дата-кабелі', 'Зарядні пристрої', 'Автотримачі', 'Навушники та аудіо'}
def recat(cat, src):
    """Мобільні аксесуари виділяємо окремо; «Аксесуари» розкладаємо по відповідних розділах."""
    t = src.lower()
    mob = re.search(r'дата-?каб|luxe ?cube|мереж\w* адаптер.*usb|2usb|usb.*адаптер|power ?bank|павербанк|зарядн\w* пристр\w* для (телеф|смартф)|навушн|наушн', t)
    if mob:
        if re.search(r'автодерж|автотримач|тримач.*(торпед|авто|телеф)|автотрим', t): return 'Автотримачі'
        if re.search(r'навушн|наушн|аудио?каб|aux|гарнітур', t): return 'Навушники та аудіо'
        if re.search(r'заряд|автопорт|адаптер|бездротов|power ?bank|павербанк', t): return 'Зарядні пристрої'
        return 'Дата-кабелі'
    if cat != 'Аксесуари': return cat
    if re.search(r'сверл|свердл|коронк|sds', t): return 'Інструмент та оснастка'
    if re.search(r'кнопк|перемикач на \d|контакт np2|рамка np2|пост \d|пост.*команд', t): return 'Кнопки та пости керування'
    if re.search(r'din-?рейк|dіn|dін', t): return 'Щити та коробки'
    if re.search(r'сальник|наконечник|шина|клема|міст|виводи|пластина бокова', t): return 'Клеми та арматура'
    if re.search(r'термоусад|трубка', t): return 'Ізоляція та гофра'
    if re.search(r'заглушка', t): return 'Рамки'
    if re.search(r'коробк', t): return 'Щити та коробки'
    if re.search(r'пвс|провод\+вилка', t): return 'Кабель і провід'
    if re.search(r'освітлен|led|драйвер|шинопровід|підвіс|пульт|наклейка|кронштейн', t): return 'Аксесуари для освітлення'
    return 'Інше'
PRETTY = [(r'(?i)^дата-каб\.порт\.заряд\.устр\.?', 'Зарядний пристрій'), (r'(?i)^дата-каб\.автодерж\.?', 'Автотримач'),
          (r'(?i)^дата-каб\.аудиокаб\.?', 'Аудіокабель'), (r'(?i)^дата-каб\.', 'Дата-кабель '), (r'(?i)наушн\.', 'навушники'),
          (r'(?i)автодерж\.', 'автотримач'), (r'(?i)аудиокаб\.', 'аудіокабель'), (r'(?i)автопорт\.адапт(?:ер)?\.?', 'автомобільний адаптер')]
def pretty(text, cat=None):
    text = text.replace('_', ' ')
    for a, b in PRETTY: text = re.sub(a, b, text)
    if cat in ('Зарядні пристрої', 'Автотримачі', 'Навушники та аудіо'): text = re.sub(r'(?i)^дата-кабель\s*', '', text)
    text = re.sub(r'\s\d{7,}\s*$', '', text)
    text = re.sub(r'\s+', ' ', text).strip(' ,;-')
    return text[:1].upper() + text[1:]

def f(x): return float(x) if isinstance(x, (int, float)) else None
def norm_key(s): return re.sub(r'[^0-9a-zа-яіїєґ{}]', '', s.lower())

def split_name(full, code):
    segs = [x.strip() for x in full.split('_')]
    prefix = brand = None
    if len(segs) > 1 and len(segs[0]) <= 26:
        prefix = segs.pop(0)
    for i, sg in enumerate(segs[:3]):
        if sg.upper() in BRANDS: brand = BRANDS[sg.upper()]; segs.pop(i); break
    rest = ' '.join(x for x in segs if x)
    if code and len(code) >= 4: rest = re.sub(re.escape(code), '', rest, flags=re.I)
    if not brand:
        for k, v in BRANDS.items():
            if len(k) >= 3 and re.search(rf'(?<![{L}]){re.escape(k)}(?![{L}])', full, re.I): brand = v; break
    return prefix, brand, re.sub(r'\s+', ' ', rest).strip()

def category_for(prefix, full):
    if prefix and prefix.lower() in TYPES: return TYPES[prefix.lower()]
    cat = 'Інше'
    for rx, c in KW:
        if re.search(rx, full, re.I): cat = c; break
    return (prefix.capitalize() if prefix else None), cat

# ---- читання вигрузок ----
def load(path):
    if path.lower().endswith('.xls'):   # старий формат Excel (вигрузки 1С): потрібен pip install xlrd
        import xlrd
        sh = xlrd.open_workbook(path).sheet_by_index(0); out = []
        for i in range(sh.nrows):
            row = sh.row_values(i)
            if len(row) > 2 and row[2] not in ('', None): out.append(tuple(None if c == '' else c for c in row))
        return out
    return [r for r in load_workbook(path, data_only=True).active.iter_rows(values_only=True) if r[2] is not None]
stock = {}
for place, path in (('АО', AO), ('ЛЕ', LE)):
    for r in load(path):
        k = str(r[0]).strip()
        e = stock.setdefault(k, {'name': str(r[2]).strip(), 'sku': str(r[1]).strip() if r[1] not in (None, '---') else '', 'prices': {}, 'q': {}})
        avail = r[6] if r[6] is not None else (r[4] or 0) - (r[5] or 0)
        e['q'][place] = max(0, avail or 0)
        if f(r[7]): e['prices'][place] = round(f(r[7]), 2)
asf = {}
for ws in load_workbook(ASF, data_only=True, read_only=True):
    rows = ws.iter_rows(values_only=True); hdr = [h.strip() if isinstance(h, str) else '' for h in next(rows)]
    for r in rows:
        if not r[0]: continue
        asf[str(r[0]).strip().upper()] = {'name': str(r[1]).strip(), 'image': str(r[2] or '').strip(), 'cat': ws.title, 'price': f(r[3]),
            'desc': '', 'bc': str(r[4]).strip() if len(r) > 4 and r[4] else '',
            'spec': [(hdr[i], str(v).strip()) for i, v in enumerate(r) if i not in {0, 1, 2, 3, 4, 6} and i < len(hdr) and hdr[i] and v not in (None, '')]}

# ---- рядки-варіанти ----
sbn = lambda x: re.sub(r'[^0-9a-zа-яіїєґ]', '', str(x).lower())
sb_code, sb_sku = {}, {}
if SB:
    for x in json.load(open(SB, encoding='utf-8'))['data']:
        sb_code[str(x['internalId']).strip()] = x
        for part in re.split(r'[/,;]', str(x.get('vendorCode') or '')):
            if sbn(part): sb_sku.setdefault(sbn(part), x)
def sb_img(x):
    for u in (x.get('previewURL'), x.get('originalURL')):
        if u and str(u).startswith('http'): return u
    return ''
# «Ф2» у назві 1С: у назві й виробнику її не показуємо; якщо є така сама позиція без Ф2, береться більша ціна (див. postprocess.py)
CASH_RX = re.compile(r'(?<![A-Za-zА-Яа-яІіЇїЄє0-9])[ФфFf]\s?2(?![A-Za-zА-Яа-яІіЇїЄє0-9])')
sb_used = set()
rows, used = [], set()
NOPRICE = []
_hf = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'hidden_codes.json')
HIDDEN = {k for k in json.load(open(_hf, encoding='utf-8')) if k != '_'} if os.path.exists(_hf) else set()
for code, e in stock.items():
    if code in HIDDEN: continue   # сховано за рішенням власника (data/hidden_codes.json)
    sku = e['sku'].upper(); a = asf.get(sku)
    if a: used.add(sku)
    sb = sb_code.get(code) or (sb_sku.get(sbn(e['sku'])) if e['sku'] else None)
    if sb: sb_used.add(str(sb['internalId']).strip())
    # ціна: для кодів, що є в обох файлах, береться ціна «АО» (за рішенням власника); якщо її немає, то «ЛЕ»
    price = e['prices'].get('АО') or e['prices'].get('ЛЕ') or (a and a['price'] and round(a['price'], 2)) or 0
    if not price:   # позиції без ціни на сайт не потрапляють, доки в 1С не буде вказано ціну
        NOPRICE.append((code, e['name'])); continue
    rows.append({'c': code, 'pao': e['prices'].get('АО'), 'ple': e['prices'].get('ЛЕ'), 's': e['sku'], 'p': price, 'l': e['q'], 'q': sum(e['q'].values()), 'src': re.sub(r'\s{2,}', ' ', CASH_RX.sub(' ', e['name'])).strip(' _'), 'a': a, 'img': sb_img(sb) if sb else '', 'bc': (sb or {}).get('barcode') or '', 'un': (sb or {}).get('units') or '', 'cash': bool(CASH_RX.search(e['name']))})
for sku, a in asf.items():
    if sku in used: continue
    sb = sb_sku.get(sbn(sku)); price = round(a['price'], 2) if a['price'] else 0
    if sb:
        sb_used.add(str(sb['internalId']).strip())
        price = round(float(sb['price']), 2) or price
    rows.append({'c': sku, 's': sku, 'p': price, 'l': {}, 'q': None, 'src': a['name'], 'a': a, 'img': ''})
# товари, які є на старому сайті, але відсутні у вигрузках залишків: «під замовлення»
extra = 0
for code, x in sb_code.items():
    if code in sb_used or code in stock or not str(x.get('name') or '').strip(): continue
    rows.append({'c': code, 's': str(x.get('vendorCode') or '').strip(), 'p': round(float(x.get('price') or 0), 2), 'l': {}, 'q': None,
                 'src': str(x['name']).strip(), 'a': None, 'img': sb_img(x), 'sbonly': True, 'bc': x.get('barcode') or '', 'un': x.get('units') or ''}); extra += 1
if SB: print(f'Зі старого сайту додано товарів, яких не було у вигрузках: {extra}')
# за вказівкою власника: у каталозі лише те, що є у вигрузках залишків 1С (навіть з нульовим залишком); решту видаляємо.
# Щоб знову показувати товари «під замовлення» зі старого сайту та каталогу Asfora — поставте ONLY_IN_EXPORTS = False
ONLY_IN_EXPORTS = True
if ONLY_IN_EXPORTS:
    _n = len(rows); rows = [r for r in rows if r['q'] is not None]
    print(f'Видалено позицій, яких немає у вигрузках залишків: {_n - len(rows)}')

CAB_NOISE = re.compile(r"\b(?:силов\w*|провід|провод|установ\w*\.?|з.єдн\.?|соед\.?|шнур|гнучк\w*|гибк\w*|негорюч\w*\.?|димоневиділяюч\w*)(?=\W|$)", re.I)
CAB_PROD = re.compile(r"(?<![\w])(ЕЛІТКАБЕЛЬ|ЗЗКМ|ЗЗЦМ|ЮКК|ІнтерЕлектро|ПК|Elkond)(?![\w])", re.I)
CAB_SUF = {'нг', 'нгд', 'нд', 'ls', '(ls)', 'нг-нд', 'нг-ls', 'нгд-ls', '-нд', '(нд)', 'ls(нд)'}
CAB_SEC = re.compile(r"(\d+)\s?[xхХX]\s?(\d+(?:[.,]\d+)?)(?:\s?\+\s?(\d+)\s?[xхХX]\s?(\d+(?:[.,]\d+)?))?")
def cable_parse(src):
    """Кабель/провід: розкладає на марку, жили, переріз, виробник, колір. None, якщо не вдалося."""
    if re.search(r'барабан|utp|awg|\bcat\d', src, re.I): return None
    text = re.sub(r'(?i)^кабель_', '', src).replace('_', ' ')
    text = re.sub(r'(?i)\bкабель\b', ' ', text)
    text = CASH_RX.sub(' ', text)   # «Ф2» — це не виробник, а ознака «тільки готівка»; вона виставляється окремо
    attrs = {}
    prod = [m.upper() for m in CAB_PROD.findall(text)]
    if prod:
        names = {'ЕЛІТКАБЕЛЬ': 'Еліткабель', 'ІНТЕРЕЛЕКТРО': 'ІнтерЕлектро', 'ELKOND': 'Elkond'}
        attrs['Виробник'] = ', '.join(names.get(x, x) for x in dict.fromkeys(prod))
        text = CAB_PROD.sub(' ', text)
    text = CAB_NOISE.sub(' ', text)
    if re.search(r'(?<![\w])ж/з(?![\w])', text, re.I): attrs['Колір'] = 'жовто-зелений'; text = re.sub(r'(?i)(?<![\w])ж/з(?![\w])', ' ', text)
    m = COLOR.search(text)
    if m and 'Колір' not in attrs: attrs['Колір'] = m[0].lower(); text = text[:m.start()] + ' ' + text[m.end():]
    m = CAB_SEC.search(text)
    sec = None
    if m:
        f2 = lambda x: x.replace('.', ',')
        attrs['Жили'] = m[1] + (f'+{m[3]}' if m[3] else '')
        attrs['Переріз'] = f2(m[2]) + (f'+{f2(m[4])}' if m[4] else '') + ' мм²'
        text = text[:m.start()] + ' ' + text[m.end():]
    toks = text.split()
    if not toks: return None
    mark = [toks.pop(0)]
    while toks and toks[0].lower() in CAB_SUF: mark.append(toks.pop(0))
    if not m:
        if not re.match(r'(?i)^(пв|кг|пгв|ппв)', mark[0]): return None
        rest = ' '.join(toks); n = re.search(r'(?<![\w.,/])(\d+(?:[.,]\d+)?)(?![\w/])', rest)
        if not n: return None
        attrs['Переріз'] = n[1].replace('.', ',') + ' мм²'; toks = (rest[:n.start()] + ' ' + rest[n.end():]).split()
    qual = [t for t in toks if re.search(r'\w', t)]
    mk = ' '.join(mark)
    key = 'cable|' + norm_key(mk) + '|' + '|'.join(sorted(norm_key(q) for q in qual))
    return key, ' '.join(['Кабель', mk] + qual), attrs

groups = collections.defaultdict(list)
for r in rows:
    a = r['a']
    if a:
        prefix, brand, rest = None, 'Schneider Electric', re.sub(r'\s+', ' ', re.sub(re.escape(r['s']), '', a['name'], flags=re.I)).strip()
        typ, cat = None, recat({'Розетки': 'Розетки та вилки'}.get(a['cat'], a['cat']), a['name'])
    else:
        prefix, brand, rest = split_name(r['src'], r['s'])
        typ, cat = category_for(prefix, r['src'])
        if r.get('sbonly') and not (prefix and prefix.lower() in TYPES):
            prefix = None; typ = None; cat = category_for(None, r['src'])[1]
            brand = brand or split_name(r['src'], r['s'])[1]
            rest = re.sub(r'\s+', ' ', r['src'].replace('_', ' ')).strip()
    if not a:
        cat = recat(cat, r['src'])
        if cat in MOBILE: rest = pretty(r['src'], cat); typ = None
    cab = None if a or cat in MOBILE or not (prefix and prefix.lower() == 'кабель') else cable_parse(r['src'])
    if cab:
        r.update(typ=None, brand='', cat='Кабель і провід', masked=cab[1], attrs=cab[2], raw={}, nocase=True)
        groups[cab[0]].append(r); continue
    breaker = bool(BREAKER.search(r['src']))
    masked, attrs, raw = mask(rest, breaker)
    r.update(typ=typ, brand=brand, cat=cat, masked=masked, attrs=attrs, raw=raw)
    groups[norm_key(f'{cat}|{brand}|{typ}|{masked}')].append(r)

# кабель: ціна «АО»; якщо в «АО» і «ЛЕ» ціни різні — береться більша (за рішенням власника)
CABLE_DIFF = []
for r in rows:
    if r.get('cat') == 'Кабель і провід' and r.get('pao') and r.get('ple') and r['pao'] != r['ple']:
        CABLE_DIFF.append((r['c'], r['src'], r['pao'], r['ple'])); r['p'] = max(r['pao'], r['ple'])
print(f'Кабель: розбіжностей АО/ЛЕ {len(CABLE_DIFF)} (взято більшу ціну)')

def normcase(s):
    letters = [c for c in s if c.isalpha()]
    if not letters or sum(c.isupper() for c in letters) / len(letters) < 0.6: return s
    out = [t if re.search(r'[A-Za-z0-9]', t) else t.lower() for t in s.split()]
    r = ' '.join(out); return r[:1].upper() + r[1:]

def title(r, group):
    s = r['masked']
    for attr, txt in r['raw'].items():
        const = len({g['attrs'].get(attr) for g in group}) == 1 and all(attr in g['attrs'] for g in group)
        s = s.replace('{%s}' % attr, txt if const else '')
    s = re.sub(r'\{[^}]+\}', '', s)
    s = re.sub(r'\s+([,.;)])', r'\1', s); s = re.sub(r'([,;])\s*(?=[,;])', '', s); s = re.sub(r'\(\s*\)', '', s)
    s = re.sub(r'\s+', ' ', s).strip(' ,;-_')
    s = s if r.get('nocase') else normcase(s)
    parts = [r['typ'], r['brand'] if r['brand'] and r['brand'].lower() not in s.lower() else None, s]
    return re.sub(r'\s+', ' ', ' '.join(p for p in parts if p)).strip() or r['src']

TR = dict(zip('абвгґдежзийклмнопрстуфцчшьыэ', ['a','b','v','h','g','d','e','zh','z','y','i','k','l','m','n','o','p','r','s','t','u','f','ts','ch','sh','','y','e']))
TR.update({'є': 'ie', 'і': 'i', 'ї': 'i', 'х': 'kh', 'щ': 'shch', 'ю': 'iu', 'я': 'ia', 'ъ': ''})
def slug(name, pid):
    t = ''.join(TR.get(c, c) for c in name.lower())
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:70].strip('-')
    return (t + '-' + pid[-6:]).strip('-')
ASF_DESC = 'Серія Schneider Electric Asfora: простий і витончений дизайн виробів, який ідеально підійде під будь-який інтер’єр. Власний вишуканий стиль, висока якість, естетичний зовнішній вигляд.'
products, details = [], {}
def emit(group, key):
    first = group[0]
    varying = [o for o in OPTS if len({g['attrs'].get(o) for g in group}) > 1]
    img = next((g['a']['image'] for g in group if g['a'] and g['a']['image']), '') or next((g['img'] for g in group if g.get('img')), '')
    desc = ''
    vs = []
    for g in sorted(group, key=lambda g: [float(re.sub(r'[^\d,]', '', g['attrs'].get(o, '0')).replace(',', '.') or 0) if o not in ('Колір', 'Характеристика', 'Виробник', 'Версія') else 0 for o in varying] + [g['attrs'].get('Колір', ''), g['attrs'].get('Характеристика', '')]):
        v = {'c': g['c'], 's': g['s'], 'p': g['p'], 'q': g['q'], 'l': g['l'], 'a': {o: g['attrs'].get(o, 'Не вказано') for o in varying}}
        if g.get('cash'): v['cash'] = 1
        gi = (g['a'] and g['a']['image']) or g.get('img')
        if gi and len(group) > 1: v['i'] = gi
        vs.append(v)
    pid = 'g' + hashlib.md5(key.encode()).hexdigest()[:9]; nm = title(first, group)
    products.append({'id': pid, 'u': slug(nm, pid), 'name': nm, 'brand': first['brand'] or '',
        'category': first['cat'], 'desc': desc, 'image': img, 'opts': varying, 'v': vs})
    vd = {}
    for g in group:
        d = {}
        bc = (g['a'] and g['a'].get('bc')) or g.get('bc')
        if bc: d['b'] = str(bc).strip()
        if g['a'] and g['a'].get('spec'): d['sp'] = g['a']['spec']
        if g.get('un'): d['u'] = g['un']
        if d: vd[g['c']] = d
    details[pid] = {'d': ASF_DESC if any(g['a'] for g in group) else '',
                    'cs': [[o, first['attrs'][o]] for o in OPTS if o not in varying and o in first['attrs']], 'vs': vd}

# Одиночні позиції з однаковою назвою в одній категорії теж зводимо в одну (вибір «Версія»)
buckets = collections.defaultdict(list)
for key, group in list(groups.items()):
    if len(group) == 1:
        buckets[norm_key(group[0]['cat'] + '|' + title(group[0], group))].append(key)
for bk, keys in buckets.items():
    if len(keys) > 1:
        merged = [g for k in keys for g in groups.pop(k)]
        groups['merge|' + bk] = merged

def version_labels(ms):
    """Підписи для позицій з однаковими параметрами: артикул; якщо однаковий - чим відрізняються назви в 1С; інакше код 1С"""
    skus = [(m['s'] or '').strip() for m in ms]
    if all(skus) and len({x.upper() for x in skus}) == len(skus): return ['Арт. ' + x for x in skus]
    tk = [re.findall(r'[\w.,/+*-]+', m['src']) for m in ms]
    common = set.intersection(*[{t.lower().strip('.,') for t in x} for x in tk])
    labs = [' '.join(t.strip('.,') for t in x if t.lower().strip('.,') not in common and t.strip('.,'))[:40] for x in tk]
    if all(labs) and len({l.lower() for l in labs}) == len(labs): return labs
    return ['Код ' + m['c'].strip() for m in ms]

multi = single = 0
for key, group in groups.items():
    if len(group) > 1 and group[0]['cat'] == 'Гірлянди':   # гірлянди: кожна окремою позицією
        for g in group: emit([g], key + g['c']); single += 1
        continue
    if len(group) > 1:
        cnt = collections.Counter(tuple(sorted(g['attrs'].items())) for g in group)
        if max(cnt.values()) > 1:   # однакові набори параметрів: розрізняємо «Варіант 1/2…»
            byt = collections.defaultdict(list)
            for g in group: byt[tuple(sorted(g['attrs'].items()))].append(g)
            for ms in byt.values():
                if len(ms) > 1:
                    for g, lab in zip(ms, version_labels(ms)): g['attrs']['Версія'] = lab
        emit(group, key); multi += 1
    else:
        emit(group, key + group[0]['c']); single += 1

# однакові id/назви не повинні конфліктувати
ids = collections.Counter(p['id'] for p in products); assert max(ids.values()) == 1
# доповнення зі старого сайту: фото, описи, характеристики (data/salesbox_extra.json) та посилання на фото (data/photos_extra.json)
_dd = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
_xf, _pf = os.path.join(_dd, 'salesbox_extra.json'), os.path.join(_dd, 'photos_extra.json')
X = json.load(open(_xf, encoding='utf-8')) if os.path.exists(_xf) else {}
PX = json.load(open(_pf, encoding='utf-8')) if os.path.exists(_pf) else {}
_st = collections.Counter()
for p in products:
    dd = details.setdefault(p['id'], {'d': '', 'cs': [], 'vs': {}})
    texts = collections.Counter()
    for v in p['v']:
        c = v['c'].strip(); x = X.get(c, {})
        pic = PX.get(c) or x.get('p')
        if pic and not v.get('i') and not p.get('image'):
            v['i'] = pic; p['image'] = pic; _st['photo'] += 1
        if x.get('d'): texts[x['d']] += 1
        vd = dd['vs'].setdefault(c, {}) if (x.get('sp') or x.get('b')) else dd['vs'].get(c, {})
        if x.get('b') and not vd.get('b'): vd['b'] = x['b']
        if x.get('sp') and not vd.get('sp'): vd['sp'] = x['sp']; _st['spec'] += 1
    if texts and not dd.get('d') and not p.get('desc'):
        dd['d'] = texts.most_common(1)[0][0]; _st['desc'] += 1
print('Зі старого сайту додано:', dict(_st))
# бренд за назвою для позицій, де 1С його не вказує (лише безпечні, однозначні збіги)
_BR = [(r'(?<![A-Za-z])(?:PRO-|AP-)?UEA(?![A-Za-z])|(?<![А-Яа-яІіЇїЄє])УЕА(?![А-Яа-яІіЇїЄє])', 'УЕА'), (r'ENERGIO', 'ENERGIO'), (r'SICAME', 'SICAME'),
    (r'PLANK', 'PLANK'), (r'ЕЛЕКТРО-К', 'Електро-К'), (r'(?<![A-Za-z])SEZ(?![A-Za-z])', 'SEZ'), (r'Nilson', 'Nilson'), (r'BOROFONE', 'Borofone'),
    (r'ZUBR', 'ZUBR'), (r'Horoz', 'Horoz'), (r'(?<![A-Za-z])ORNO(?![A-Za-z])', 'ORNO'), (r'Marel', 'Marel'), (r'ZIPLEX', 'ZIPLEX'),
    (r'ETITEC', 'ETI'), (r'SYLVANIA', 'Sylvania'), (r'SUNDY', 'SUNDY'), (r'(?<![A-Za-z])Deye(?![A-Za-z])', 'Deye'), (r'NIMBOT', 'NIMBOT'),
    (r'TOSUNLUX', 'TOSUNlux'), (r'SINOTIMER', 'SINOTIMER'), (r'Білмакс', 'Білмакс'), (r'(?<![A-Za-z])ACKO(?![A-Za-z])', 'АСКО')]
_nb = 0
for _p in products:
    if not _p['brand']:
        for _rx, _b in _BR:
            if re.search(_rx, _p['name'], re.I if _b not in ('УЕА',) else 0):
                _p['brand'] = _b; _nb += 1; break
print('Бренд визначено за назвою:', _nb)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import postprocess
postprocess.run(products, details)   # підрозділи як на старому сайті та об'єднання дублів
json.dump(products, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(details, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'details.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'Без ціни (приховано): {len(NOPRICE)}')
print(f'Позицій: {len(products)} (з вибором варіантів: {multi}, окремих: {single}); варіантів усього: {len(rows)}')
