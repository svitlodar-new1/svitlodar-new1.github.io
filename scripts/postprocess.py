#!/usr/bin/env python3
"""Постобробка каталогу: підрозділи (як на старому сайті) та об'єднання дублів.
Викликається з build_catalog.py; окремо: python scripts/postprocess.py products.json details.json"""
import sys, os, re, json, collections
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, 'data')

def _load(name, default):
    p = os.path.join(DATA, name)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else default

def norm(n): return re.sub(r'[^a-zа-яіїє0-9]+', '', str(n).lower())
def toks(n): return {t for t in re.findall(r'[a-zа-яіїє]{3,}', str(n).lower())}

# ключові слова для товарів, які лишились у «Інше» і яких немає у вигрузці старого сайту: (регулярка, розділ, підвид)
KW = [
 (r'обмежувач перенапруг|узип', 'Автоматика та захист', 'Захист від перенапруги'),
 (r'стабілізатор напруг', 'Автоматика та захист', 'Стабілізатори напруги'),
 (r'шина з.єднувальна|гребін', 'Клеми та арматура', "Шини з'єднувальні (гребінки)"),
 (r'коуш|гільз', 'Клеми та арматура', 'Наконечники кабельні'),
 (r'блок живлення|драйвер', 'Світильники', 'Блоки живлення'),
 (r'патрон', 'Аксесуари для освітлення', 'Патрони'),
 (r'нічник', 'Світильники', 'Нічники'),
 (r'оповіщувач|сповіщувач|сирен', 'Датчики', 'Сигналізація та оповіщувачі'),
 (r'тройник|трійник|колодка|подовжувач|подовж', 'Розетки та вилки', 'Подовжувачі та трійники'),
 (r'коронк|бур |ніж |зубило|маркер|олів|свердл|фреза|пилка|викрутк|кусачк|плоскогуб', 'Інструмент та оснастка', 'Ручний інструмент і оснастка'),
 (r'шпильк|смуга оцинк|гачок|болт|гайк|шайб|шуруп|саморіз|анкер', 'Кріплення', 'Метизи та кріпильні вироби'),
 (r'труба|гофр', 'Лотки та кабель-канали', 'Труби та гофра'),
]
def keyword_fix(products):
    n = 0
    for p in products:
        if p['category'] != 'Інше' or (p.get('sub') and p['sub'] != 'Аксесуари та різне'): continue
        nm = p['name'].lower() + ' '
        for rx, cat, sub in KW:
            if re.search(rx, nm):
                p['category'], p['sub'], p['_kw'] = cat, sub, sub; n += 1; break
    return n

# ---------- 1. підрозділи ----------
def assign_subs(products):
    subs, old = _load('subcategories.json', {}), _load('old_categories.json', {})
    done = 0
    for p in products:
        votes = collections.Counter(old[v['c'].strip()] for v in p['v'] if v['c'].strip() in old and old[v['c'].strip()] in subs)
        p.pop('sub', None)
        if not votes: continue
        cat, sub = subs[votes.most_common(1)[0][0]]
        if cat: p['category'] = cat
        p['sub'] = sub; p['_k'] = 1; done += 1
    # решту — за схожістю назв із вже розкладеними (лише впевнені випадки)
    ref = collections.defaultdict(list)
    for p in products:
        if p.get('_k'): ref[p['category']].append((toks(p['name']), p['sub']))
    guess = 0
    for p in products:
        if p.get('_k') or p['category'] not in ref: continue
        t = toks(p['name'])
        if not t: continue
        sc = []
        for rt, s in ref[p['category']]:
            u = len(t | rt)
            if u:
                j = len(t & rt) / u
                if j >= 0.34: sc.append((j, s))
        if not sc: continue
        sc.sort(reverse=True); top = sc[:5]
        w = collections.Counter()
        for j, s in top: w[s] += j
        s, wv = w.most_common(1)[0]
        if wv / sum(w.values()) >= 0.6: p['sub'] = s; guess += 1
    if os.environ.get('NO_KW') != '1': guess += keyword_fix([p for p in products if not p.get('_k')])
    for p in products:   # автоматичні вимикачі — за кількістю полюсів у назві (цифри схожість назв не розрізняє)
        if p['category'] == 'Автоматичні вимикачі':
            n = p['name']
            m = re.search(r'1\s*P\s*\+\s*N', n, re.I)
            m = m and 2 or (re.search(r'(?<![\d,.])([1-4])\s*[-_]?\s*пол', n, re.I) or re.search(r'(?<![\dA-Za-z,.])([1-4])\s*P(?![A-Za-z])', n)) and int((re.search(r'(?<![\d,.])([1-4])\s*[-_]?\s*пол', n, re.I) or re.search(r'(?<![\dA-Za-z,.])([1-4])\s*P(?![A-Za-z])', n)).group(1))
            if m: p['sub'] = f'{m}-полюсні'
    for p in products:
        p.pop('_k', None)
        if not p.get('sub') and p.get('_kw'): p['sub'] = p['_kw']
    return done, guess


# ---------- 1б. повторне розкладання «Інше» за назвою (порядок правил важливий: спочатку точніші) ----------
OTHER = [
 (r'інвертор|inverter', 'Автономне живлення', 'Інвертори'),
 (r'сонячн\w* панел|solar dah|solar panel', 'Автономне живлення', 'Сонячні панелі'),
 (r'притиск|безпрофільн', 'Автономне живлення', 'Кріплення для сонячних панелей'),
 (r'дбж|безперебійн|генератор', 'Автономне живлення', 'ДБЖ та генератори'),
 (r'акум\.? батаре|gel\b|зарядна станція|power station', 'Автономне живлення', 'Акумулятори та зарядні станції'),
 (r'пусков\w* пристр|jump starter', 'Зарядні пристрої', 'Автомобільні гаджети'),
 (r'зарядн\w* пристр', 'Зарядні пристрої', 'Зарядні пристрої'),
 (r'захисне скло|антена|гальмівн', 'Інше', None),
 (r'стержень|з.єднувач cant|з.єднувач для смуги|муфта d16|бандаж антикор|заземл|cross\b|смуга сталев', 'Заземлення та блискавкозахист', 'Заземлення'),
 (r'dali|мультісенсор|контролер vs|елемент керування системи', 'Аксесуари для освітлення', 'Керування освітленням'),
 (r'світлодіодн\w* стрічк|свiтлодiодна стрiчка|led стрічк|стрiчка 2835', 'Аксесуари для освітлення', 'Світлодіодні стрічки'),
 (r'профіль алюмінієв\w* л|профіль алюмінієвий$|алюмінієвий профіль', 'Аксесуари для освітлення', 'Профілі для світлодіодних стрічок'),
 (r'трекови|магніт\w* шин|для магнітної шини', 'Світильники', 'Трекові та магнітні'),
 (r'настол|настіль', 'Світильники', 'Настільні'),
 (r'грунтов|вуличн|прожектор', 'Світильники', 'Садово-паркові'),
 (r'св[іiе]тильник|светильник|^св\.', 'Світильники', 'Спеціальні'),
 (r'акс\.? ?гирл|гирл', 'Гірлянди', 'Гірлянди'),
 (r'лампа|лампочк', 'Лампи', None),
 (r'пост тельферн|пост кнопков|пульт управл|кнопков\w* пост', 'Кнопки та пости керування', 'Пости та пульти керування'),
 (r'індикатор|арматура сигнальна|сигнальн\w* індикатор|ad22', 'Кнопки та пости керування', 'Сигнальна арматура'),
 (r'ппкп|tiras|тірас|пуіз|пожежогасін|пожеж', 'Датчики', 'Пожежна та охоронна сигналізація'),
 (r'дзвінок|сирена|сирен|оповіщ', 'Датчики', 'Сигналізація та оповіщувачі'),
 (r'трансформатор струму', 'Автоматика та захист', 'Трансформатори струму'),
 (r'таймер', 'Автоматика та захист', 'Таймери'),
 (r'терморегулятор', 'Автоматика та захист', 'Терморегулятори'),
 (r'пускат|контактор', 'Автоматика та захист', 'Контактори'),
 (r'реле', 'Автоматика та захист', 'Реле'),
 (r'електроаксесуар.*(eti|kp)|перегородка', 'Автоматика та захист', 'Аксесуари до автоматів'),
 (r'вольтамперметр|амперметр|вольтметр', 'Лічильники', 'Вимірювальні прилади'),
 (r'блок розподіл|рбд', 'Щити та коробки', 'Розподільні блоки'),
 (r'замок монтаж|ключ для електричних шаф', 'Щити та коробки', 'Аксесуари для щитів'),
 (r'сил\.? ?роз|вилка.*5р|ucombi', 'Розетки та вилки', 'Силові вилки та розетки'),
 (r'удлинит|подовжувач|фільтр-удлин', 'Розетки та вилки', 'Подовжувачі та котушки'),
 (r'rj-?45|модуль комп', 'Дата-кабелі', 'Мережеві конектори RJ45'),
 (r'din-?\s?рейк|din рейк', 'Клеми та арматура', 'DIN-рейки'),
 (r'шин\w* (мідна|алюмін|фазна|перехідн)|комплект шин|шини перехідн', 'Клеми та арматура', 'Шини'),
 (r'муфта кінц|муфта з.єдн', 'Клеми та арматура', 'Муфти'),
 (r'коуш', 'Клеми та арматура', 'Наконечники кабельні'),
 (r'конектор|відгалужувач|ковпачок|мс4', 'Клеми та арматура', 'Конектори та відгалужувачі'),
 (r'изолент|ізолент|стрічка бутил', 'Ізоляція та гофра', 'Ізострічка'),
 (r'профіль с-подібний|консоль|траверс|лоток', 'Лотки та кабель-канали', 'Лотки та профілі'),
 (r'ущільнювач гумов', 'Лотки та кабель-канали', 'Аксесуари та різне'),
 (r'трос сталев|талреп|затиск для трос|скрепа|крюк|гровер|стрічка бандажн|стрічка перфор', 'Кріплення', 'Метизи та кріпильні вироби'),
 (r'коліно|для труби|труб\w* пвх', 'Лотки та кабель-канали', 'Труби та гофра'),
 (r'ящик для інструмент|адаптер для коронок', 'Інструмент та оснастка', 'Ручний інструмент і оснастка'),
 (r'led.control|hv.?control|аксесуар для освітлення', 'Аксесуари для освітлення', 'Керування освітленням'),
 (r'чохол ізоляц', 'Клеми та арматура', 'Шини'),
 (r'рукавиц|рукавич', 'Господарські товари', 'Рукавиці'),
 (r'лази монтер|набір обтисний|набір викрут|бокорізи|біта|головка|диск |круг зачисн|лез[оа]|мастило|електроди|ключ ', 'Інструмент та оснастка', 'Ручний інструмент і оснастка'),
 (r'арматура\s*(№|\d)|круг (\d|г/к)|катанка|оргскло|плита залізобетон|кришка бетон|опора \d|люлька|підвісна платформа|шина алюмінієва|барабан|ппу', 'Метал і будматеріали', None),
 (r'рукомийник|совок|порошок|клей-піна|стрічка малярн|газ всесезон', 'Господарські товари', None),
]
def recat_other(products):
    n = 0
    for p in products:
        if p['category'] != 'Інше': continue
        nm = p['name'].lower() + ' '
        for rx, cat, sub in OTHER:
            if re.search(rx, nm):
                if cat == 'Інше': break
                p['category'] = cat
                if sub: p['sub'] = sub
                else: p.pop('sub', None)
                n += 1; break
    return n

# ---------- 2. об'єднання дублів ----------
def _opts(p):
    keys = []
    for v in p['v']:
        for k in (v.get('a') or {}):
            if k not in keys: keys.append(k)
    return [k for k in keys if len({(v.get('a') or {}).get(k) for v in p['v']}) > 1]

def _merge_variants(vs):
    vs = sorted(vs, key=lambda v: -(v.get('q') or 0))
    m = dict(vs[0]); rest = vs[1:]
    qs = [v.get('q') for v in vs if v.get('q') is not None]
    m['q'] = sum(qs) if qs else None
    l = collections.Counter()
    for v in vs:
        for k, x in (v.get('l') or {}).items(): l[k] += x or 0
    if l: m['l'] = dict(l)
    if not m.get('i'):
        m['i'] = next((v['i'] for v in rest if v.get('i')), None)
        if not m['i']: m.pop('i')
    c2 = list(m.get('c2', [])) + [v['c'] for v in rest] + [c for v in rest for c in v.get('c2', [])]
    m['c2'] = c2
    return m

def _merge_f2(p, details, stat):
    """Позиція з «Ф2» і така сама без «Ф2» (ті самі ознаки) — одна позиція; ціна береться більша, залишки складаються.
    Позиція лише з «Ф2» (без пари) лишається з ціною з таблиці."""
    by = collections.defaultdict(list)
    for v in p['v']:
        by[tuple(sorted((k, x) for k, x in (v.get('a') or {}).items() if k != 'Версія'))].append(v)
    out = []
    for vs in by.values():
        cash = [v for v in vs if v.get('cash')]; norm_ = [v for v in vs if not v.get('cash')]
        if cash and len(norm_) == 1:
            m = _merge_variants(norm_ + cash)
            m['p'] = max(v.get('p') or 0 for v in norm_ + cash)
            out.append(m); stat['f2'] += len(cash)
        else:
            out.extend(vs)
    for v in out: v.pop('cash', None)
    p['v'] = out; p['opts'] = _opts(p)

def _dedupe_inside(p, details, stat):
    """однакові артикул і ознаки (крім «Версія») та майже однакова ціна — це той самий товар, записаний двічі"""
    groups = collections.OrderedDict()
    for v in p['v']:
        a = tuple(sorted((k, x) for k, x in (v.get('a') or {}).items() if k != 'Версія'))
        groups.setdefault((a, (v.get('s') or '').strip().upper() or v['c'], v.get('cash', 0)), []).append(v)
    out = []
    for (a, s, _cash), vs in groups.items():
        if len(vs) == 1: out.append(vs[0]); continue
        ps = [v['p'] for v in vs if v.get('p')]
        if not ps or max(ps) <= min(ps) * 1.02:
            m = _merge_variants(vs); out.append(m); stat['variants'] += len(vs) - 1
            d = details.get(p['id'], {}).get('vs', {})
            for v in vs[1:]:
                if v['c'] in d and m['c'] not in d: d[m['c']] = d[v['c']]
        else:
            out.extend(vs)
    for v in out:
        if v.get('a') and 'Версія' in v['a']: v['_vl'] = v['a'].pop('Версія')
    # якщо після очищення лишились однакові набори ознак — підписуємо «Версія» (спершу підпис із 1С, інакше «Варіант N»)
    cnt = collections.Counter(tuple(sorted((v.get('a') or {}).items())) for v in out)
    seen = collections.Counter()
    for key in [k for k, c in cnt.items() if c > 1]:
        ms = [v for v in out if tuple(sorted((v.get('a') or {}).items())) == key]
        labs = [v.get('_vl') for v in ms]
        ok = all(labs) and len({l.lower() for l in labs}) == len(labs)
        skus = [(v.get('s') or '').strip() for v in ms]
        if not ok and all(skus) and len({x.upper() for x in skus}) == len(skus): labs, ok = ['Арт. ' + x for x in skus], True
        for i, v in enumerate(ms, 1): v.setdefault('a', {})['Версія'] = labs[i - 1] if ok else 'Код ' + v['c'].strip()
    for v in out: v.pop('_vl', None)
    p['v'] = out; p['opts'] = _opts(p)

def merge_products(products, details, redirects):
    stat = collections.Counter()
    for p in products: _merge_f2(p, details, stat)
    for p in products: _dedupe_inside(p, details, stat)
    # однакова нормалізована назва + бренд + розділ -> одна картка (напр. Asfora: білий/крем та метал)
    groups = collections.defaultdict(list)
    for p in products: groups[(norm(p['name']), p.get('brand', ''), p['category'])].append(p)
    drop = set()
    for key, ps in groups.items():
        if len(ps) < 2: continue
        ks = [frozenset(k for v in x['v'] for k in (v.get('a') or {}) if k != 'Версія') for x in ps]
        if len(set(ks)) != 1 or not ks[0]: continue          # різні набори ознак — не об'єднуємо
        ps.sort(key=lambda x: -len(x['v'])); main = ps[0]
        for o in ps[1:]:
            main['v'].extend(o['v']); drop.add(o['id']); redirects[o['u']] = main['u']; stat['products'] += 1
            dm, do = details.setdefault(main['id'], {}), details.get(o['id'], {})
            dm.setdefault('vs', {}).update({c: x for c, x in (do.get('vs') or {}).items() if c not in dm['vs']})
            if not dm.get('d') and do.get('d'): dm['d'] = do['d']
            if not main.get('desc') and o.get('desc'): main['desc'] = o['desc']
            if not main.get('image') and o.get('image'): main['image'] = o['image']
        _merge_f2(main, details, stat); _dedupe_inside(main, details, stat)
    # однаковий артикул у різних картках з майже однаковою назвою
    by = collections.defaultdict(list)
    for p in products:
        if p['id'] in drop: continue
        for v in p['v']:
            s = (v.get('s') or '').strip().upper()
            if s and len(s) >= 4: by[s].append(p)
    for s, ps in by.items():
        ids = list(dict.fromkeys(x['id'] for x in ps))
        if len(ids) < 2: continue
        ps = [x for x in {x['id']: x for x in ps}.values() if x['id'] not in drop]
        if len(ps) < 2: continue
        ps.sort(key=lambda x: -len(x['v'])); main = ps[0]
        for o in ps[1:]:
            a, b = toks(main['name']), toks(o['name'])
            if o['id'] in drop or not a or not b or len(a & b) / len(a | b) < 0.75: continue
            if o['category'] != main['category']: continue
            main['v'].extend(o['v']); drop.add(o['id']); redirects[o['u']] = main['u']; stat['products'] += 1
            do = details.get(o['id'], {}); dm = details.setdefault(main['id'], {})
            dm.setdefault('vs', {}).update({c: x for c, x in (do.get('vs') or {}).items() if c not in dm['vs']})
        _merge_f2(main, details, stat); _dedupe_inside(main, details, stat)
    products[:] = [p for p in products if p['id'] not in drop]
    for i in drop: details.pop(i, None)
    return stat

def drop_wrong_descriptions(products, details):
    """у вигрузці старого сайту частина описів належить іншому товару (назва чужого товару замість опису) — прибираємо їх"""
    n = 0
    for p in products:
        dd = details.get(p['id'])
        d = ((dd or {}).get('d') or '').strip()
        if not d: continue
        a, b = toks(p['name'] + ' ' + (p.get('brand') or '')), toks(d[:200])
        if b and not (a & b) and (len(d) < 110 or d.startswith('Колір') or '_' in d[:120]):
            dd['d'] = ''; n += 1
    return n

MOTION = re.compile(r'датчик\w*\s+(руху|движ)|дат\.\s*(руху|движ)|сенсор\w*\s+руху|детектор\w*\s+руху|датчик\w*\s+присутн', re.I)
def motion_section(products):
    # датчики руху — окремий розділ (самі датчики, а не світильники з датчиком)
    n = 0
    for p in products:
        if p['category'] == 'Датчики' and MOTION.search(p['name']):
            p['category'] = 'Датчики руху'; p.pop('sub', None); n += 1
    return n

def run(products, details):
    rp = os.path.join(DATA, 'merged_slugs.json')
    red = json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else {}
    d, g = assign_subs(products)
    st = merge_products(products, details, red)
    assign_subs(products)      # після об'єднання (щоб підрозділ ураховував усі варіанти)
    rc = recat_other(products)
    print(f'Розкладено з «Інше»: {rc}')
    print(f'Датчиків руху в окремому розділі: {motion_section(products)}')
    for p in products: p.pop('_kw', None)
    # ланцюжки перенаправлень стискаємо до кінцевої адреси
    live = {p['u'] for p in products}
    for k in list(red):
        t = red[k]; n = 0
        while t in red and n < 10: t = red[t]; n += 1
        red[k] = t
        if k in live or t not in live: red.pop(k)
    json.dump(red, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    w = drop_wrong_descriptions(products, details)
    print(f'Прибрано чужих описів: {w}')
    print(f'Підрозділи: за старим сайтом {d}, за схожістю назв {g}; об\'єднано карток {st["products"]}, зайвих варіантів {st["variants"]}, пар з Ф2 об\'єднано {st["f2"]}')
    return st

if __name__ == '__main__':
    pp, dp = sys.argv[1], sys.argv[2]
    P = json.load(open(pp, encoding='utf-8')); D = json.load(open(dp, encoding='utf-8'))
    run(P, D)
    json.dump(P, open(pp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(D, open(dp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
