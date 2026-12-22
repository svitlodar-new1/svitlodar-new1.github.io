#!/usr/bin/env python3
"""Створює сторінку для кожного товару (public/p/<назва>.html), загальний шаблон public/product.html,
details.json для сторінок і sitemap.xml. Запускається автоматично з sync.py.
Запуск вручну:  python scripts/make_product_pages.py [https://ваш-домен.ua]"""
import sys, os, re, json, html, shutil
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(BASE, 'public')
site = (sys.argv[1] if len(sys.argv) > 1 else None)
if not site:
    m = re.search(r'<loc>(https?://[^/<]+)', open(os.path.join(PUB, 'sitemap.xml'), encoding='utf-8').read())
    site = m.group(1) if m else 'https://svitlodar.com.ua'
site = site.rstrip('/')
P = json.load(open(os.path.join(BASE, 'products.json'), encoding='utf-8'))
dp = os.path.join(BASE, 'details.json')
D = json.load(open(dp, encoding='utf-8')) if os.path.exists(dp) else {}
if os.path.exists(dp): shutil.copyfile(dp, os.path.join(PUB, 'details.json'))
shutil.copyfile(os.path.join(BASE, 'products.json'), os.path.join(PUB, 'products.json'))   # запасне джерело, якщо товару немає в базі

idx = open(os.path.join(PUB, 'index.html'), encoding='utf-8').read()
style = re.search(r'<style>.*?</style>', idx, re.S).group(0)
hdr = idx[idx.index('<div class="strip">'):idx.index('</header>') + 9]
hdr = re.sub(r'<div class="sb">.*?</div>', '<form class="sb" id="sf"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg><input type="search" id="q" placeholder="Пошук: назва, бренд, артикул…"></form>', hdr, count=1, flags=re.S)
ftr = idx[idx.index('<footer>'):idx.index('<dialog id="dlg">')]
ftr = ftr.replace('<a id="about">Про компанію</a>', '<a href="/?about=1">Про компанію</a>')
tpl = open(os.path.join(BASE, 'scripts', 'product_template.html'), encoding='utf-8').read()
# спільні стилі та скрипт виносимо в окремі файли (кеш браузера, малі сторінки)
pcss = re.search(r'<style>(.*?)</style>', tpl.split('{{STYLE}}')[1], re.S).group(1)
open(os.path.join(PUB, 'site.css'), 'w', encoding='utf-8').write(re.search(r'<style>(.*?)</style>', style, re.S).group(1) + pcss)
js = re.search(r'<script type="module">(.*?)</script>', tpl, re.S).group(1)
open(os.path.join(PUB, 'product.js'), 'w', encoding='utf-8').write(js)
tpl = re.sub(r'\{\{STYLE\}\}\s*<style>.*?</style>', '<link rel="stylesheet" href="/site.css">', tpl, count=1, flags=re.S)
tpl = tpl.replace(re.search(r'<script type="module">.*?</script>', tpl, re.S).group(0), '<script type="module" src="/product.js"></script>')

def fill(**kw):
    t = tpl
    for k, v in kw.items(): t = t.replace('{{' + k + '}}', v)
    return t
e = html.escape
def money(n): return f'{n:,.2f}'.replace(',', ' ').replace('.00', '')
base = dict(HEADER=hdr, FOOTER=ftr)
# загальний шаблон для нових товарів (відкривається через rewrite /p/**)
open(os.path.join(PUB, 'product.html'), 'w', encoding='utf-8').write(fill(
    TITLE='Товар — Світлодар', DESC='Товар магазину Світлодар, Луцьк', URL=site + '/', OGIMG=site + '/img/banner-2026.jpg',
    LD='{}', CRUMBS='', STATIC='<div class="sec"><p>Завантаження…</p></div>', PD='', **base))

# службові сторінки: статус замовлення та 404
def simple(title, body, js=''):
    return fill(TITLE=title, DESC=title, URL=site + '/', OGIMG=site + '/img/banner-2026.jpg', LD='{}', CRUMBS='', STATIC='', PD='', **base) \
        .replace('<div class="crumbs" id="cr"></div>', '').replace('<div id="pg"></div>', body).replace('<div id="rel"></div>', '') \
        .replace('<script type="module" src="/product.js"></script>', js).replace('<meta property="og:type" content="product">', '<meta name="robots" content="noindex"><meta property="og:type" content="website">')
open(os.path.join(PUB, 'order.html'), 'w', encoding='utf-8').write(simple('Статус замовлення — Світлодар', '<div id="ord"></div>', '<script type="module" src="/order.js"></script><script type="module">import "/product.js"</script>'.replace('<script type="module">import "/product.js"</script>', '<script>document.getElementById("cartBtn").onclick=()=>location.href="/?cart=1";document.getElementById("favBtn").onclick=()=>location.href="/?fav=1";document.getElementById("sf").onsubmit=e=>{e.preventDefault();location.href="/?q="+encodeURIComponent(document.getElementById("q").value)};document.getElementById("fb2").onclick=()=>document.getElementById("fab").classList.toggle("on")</script>')))
open(os.path.join(PUB, '404.html'), 'w', encoding='utf-8').write(simple('Сторінку не знайдено — Світлодар', '<div class="sec" style="text-align:center;padding:50px 20px"><h1 style="font-size:64px;margin:0;background:linear-gradient(90deg,var(--ac2),var(--ac));-webkit-background-clip:text;background-clip:text;color:transparent">404</h1><p style="margin:10px 0 20px">Такої сторінки немає. Спробуйте знайти товар у каталозі.</p><a class="p" href="/" style="display:inline-block;padding:12px 26px;border-radius:12px">До каталогу</a></div>',
    '<script>var m=location.pathname.match(/^\\/p\\/([^\\/]+)/);if(m)location.replace("/product.html?s="+encodeURIComponent(decodeURIComponent(m[1])));document.getElementById("cartBtn").onclick=()=>location.href="/?cart=1";document.getElementById("favBtn").onclick=()=>location.href="/?fav=1";document.getElementById("sf").onsubmit=e=>{e.preventDefault();location.href="/?q="+encodeURIComponent(document.getElementById("q").value)};document.getElementById("fb2").onclick=()=>document.getElementById("fab").classList.toggle("on")</script>'))

outdir = os.path.join(PUB, 'p'); shutil.rmtree(outdir, ignore_errors=True); os.makedirs(outdir, exist_ok=True)
urls = [site + '/', site + '/oplata', site + '/dostavka', site + '/privacy', site + '/terms']
for p in P:
    vs = p['v']
    if not vs: continue
    d = D.get(p['id'], {})
    v = next((x for x in vs if (x.get('q') or 0) > 0), vs[0])
    prices = [x['p'] for x in vs if x.get('p')]
    desc = p.get('desc') or d.get('d') or ''
    meta = f"{p['name']}" + (f" ({p['brand']})" if p['brand'] and p['brand'].lower() not in p['name'].lower() else '')
    meta += (f". Ціна від {money(min(prices))} грн." if prices else '.') + ' В магазині «Світлодар», Луцьк. Самовивіз та доставка Новою поштою.'
    img = v.get('i') or p.get('image') or ''
    if img and not img.startswith('http'): img = site + img
    url = f"{site}/p/{p['u']}"
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': p['name'], 'sku': v.get('s') or v['c'], 'category': p['category'], 'url': url,
          'description': desc or meta}
    if img: ld['image'] = img
    if p['brand']: ld['brand'] = {'@type': 'Brand', 'name': p['brand']}
    bc = (d.get('vs', {}).get(v['c'], {}) or {}).get('b', '')
    if bc.isdigit() and len(bc) in (8, 13): ld['gtin' + str(len(bc))] = bc
    av = 'https://schema.org/InStock' if (v.get('q') or 0) > 0 else ('https://schema.org/OutOfStock' if v.get('q') == 0 else 'https://schema.org/PreOrder')
    seller = {'@type': 'Organization', 'name': 'Світлодар'}
    if len(prices) > 1 and len(vs) > 1:
        ld['offers'] = {'@type': 'AggregateOffer', 'priceCurrency': 'UAH', 'lowPrice': min(prices), 'highPrice': max(prices), 'offerCount': len(vs), 'availability': av, 'seller': seller}
    elif v.get('p'):
        ld['offers'] = {'@type': 'Offer', 'priceCurrency': 'UAH', 'price': v['p'], 'availability': av, 'url': url, 'itemCondition': 'https://schema.org/NewCondition', 'seller': seller}
    rows = [('Бренд', p['brand']), ('Категорія', p['category'])] + [(k, x) for k, x in (v.get('a') or {}).items() if x != 'Не вказано'] \
        + d.get('cs', []) + (d.get('vs', {}).get(v['c'], {}).get('sp') or []) + [('Артикул', v.get('s'))]
    seen, trs = set(), ''
    for k, x in rows:
        if x and k.lower() not in seen:
            seen.add(k.lower()); trs += f'<tr><td>{e(k)}</td><td>{e(str(x))}</td></tr>'
    static = (f'<div class="pp"><div><h1>{e(p["name"])}</h1><div class="price">{money(v["p"]) + " ₴" if v.get("p") else "Ціну уточнюйте"}</div></div></div>'
              f'<section class="sec"><h2>Опис</h2><p>{e(desc or meta)}</p></section><section class="sec"><h2>Характеристики</h2><table class="spec">{trs}</table></section>')
    crumbs = f'<a href="/">Головна</a> › <a href="/?c={html.escape(p["category"])}">{e(p["category"])}</a> › {e(p["name"])}'
    pd = '<script id="pd" type="application/json">' + json.dumps({'p': p, 'd': d}, ensure_ascii=False).replace('</', '<\\/') + '</script>'
    out = fill(TITLE=e(p['name'] + (' ' + v['s'] if v.get('s') else '') + ' — купити в Луцьку | Світлодар'), DESC=e(meta), URL=url, OGIMG=e(img or site + '/img/banner-2026.jpg'),
               LD=json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'), CRUMBS=crumbs, STATIC=static, PD=pd, **base)
    open(os.path.join(outdir, p['u'] + '.html'), 'w', encoding='utf-8').write(out)
    urls.append(url)
open(os.path.join(PUB, 'sitemap.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{html.escape(u)}</loc></url>' for u in urls) + '</urlset>')

# перелік власних фото в public/img (ім'я = артикул або код 1С), щоб сайт не робив марних запитів
_imgd = os.path.join(PUB, 'img')
_loc = {os.path.splitext(f)[0]: f for f in sorted(os.listdir(_imgd)) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and not f.startswith(('banner', 'logo'))} if os.path.isdir(_imgd) else {}
json.dump(_loc, open(os.path.join(_imgd, 'list.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('Власних фото в public/img:', len(_loc))
# фід для Google Merchant Center (безкоштовні покази в Google Покупках): лише товари в наявності з ціною та фото
def _x(t): return html.escape(str(t), quote=False)
_items = []
for p in P:
    for v in p['v']:
        if not ((v.get('q') or 0) > 0 and v.get('p')): continue
        im = v.get('i') or p.get('image') or ''
        if not im.startswith('http'): continue
        sfx = ' ' + ' '.join(str(x) for x in (v.get('a') or {}).values()) if p.get('opts') and v.get('a') else ''
        dsc = (p.get('desc') or D.get(p['id'], {}).get('d') or p['name'])[:4000]
        _items.append('<item><g:id>' + _x(v.get('s') or v['c']) + '</g:id><g:title>' + _x((p['name'] + sfx)[:150]) + '</g:title><g:description>' + _x(dsc) + '</g:description>'
            f'<g:link>{_x(site)}/p/{_x(p["u"])}?v={_x(v["c"])}</g:link><g:image_link>{_x(im)}</g:image_link><g:availability>in_stock</g:availability>'
            f'<g:price>{v["p"]:.2f} UAH</g:price><g:condition>new</g:condition>' + (f'<g:brand>{_x(p["brand"])}</g:brand>' if p.get('brand') else '<g:identifier_exists>no</g:identifier_exists>')
            + f'<g:product_type>{_x(p["category"])}</g:product_type></item>')
open(os.path.join(PUB, 'feed.xml'), 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:g="http://base.google.com/ns/1.0"><channel><title>Світлодар</title>'
    f'<link>{_x(site)}</link><description>Електротовари та освітлення, Луцьк</description>' + ''.join(_items) + '</channel></rss>')
print('Позицій у фіді Google Merchant:', len(_items))
# старі адреси об'єднаних карток ведуть на нову (301)
_mp = os.path.join(BASE, 'data', 'merged_slugs.json')
_red = json.load(open(_mp, encoding='utf-8')) if os.path.exists(_mp) else {}
open(os.path.join(PUB, '_redirects'), 'w', encoding='utf-8').write('# об\'єднані картки товарів\n' + ''.join(f'/p/{k} /p/{v} 301\n' for k, v in _red.items()))
print('Перенаправлень зі старих адрес:', len(_red))
rb = os.path.join(PUB, 'robots.txt')
open(rb, 'w', encoding='utf-8').write(f'User-agent: *\nDisallow: /admin\nSitemap: {site}/sitemap.xml\n')
print(f'Сторінок товарів: {len(urls) - 5}; адреса сайту в sitemap: {site}')
