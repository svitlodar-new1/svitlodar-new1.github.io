# Світлодар — інтернет-магазин (проєкт для Claude Code)

Магазин електротоварів і освітлення, Луцьк (продавець ПП «Люкс-Ефект»). Мова інтерфейсу й спілкування з власником — українська. Сайт: https://svitlodar.com.ua (Cloudflare Workers/Pages, домен і DNS у Cloudflare; пошта на mx.ukraine.com.ua — DNS-записи MX/TXT не чіпати).

## Архітектура
- Статичний сайт без фреймворків: `public/` (index.html, admin.html, order.html, product.js, fb.js, статичні сторінки). Дані — Firebase Firestore (проєкт `svitlodar-new1`), адмін — вхід через Google (email у `firestore.rules`).
- Каталог: `products.json` + `details.json` у корені (будуються з 1С-вигрузок скриптом `scripts/build_catalog.py`). Сторінки товарів `public/p/*.html`, `product.html`, `404.html`, `order.html`, `sitemap.xml`, `robots.txt` генерує `scripts/make_product_pages.py` (на CI — під час публікації; локально — для перевірки).
- Нова пошта: `scripts/np_sync.py` створює `public/np/*` (потрібен ключ НП локально). Залишки: `scripts/sync.py` (потрібні `sync/ao.xls`, `sync/le.xls`, `sync/serviceAccount.json` — лише на комп'ютері власника).
- Накладні Нової пошти: Cloudflare Worker `worker/index.js` (маршрути `/api/np/*`, `wrangler.jsonc` → `run_worker_first`), секрет `NP_API_KEY` задається в Cloudflare (Secret). Адмінка: вкладка «Нова пошта» (відправник у Firestore `settings/np`) і кнопка «Створити накладну» в замовленні. Лише доставка «Нова пошта: у відділення».
- Оплата LiqPay і Telegram-сповіщення: `functions/` (потребує Firebase Blaze; зараз вимкнено, `onlinePay:false` у `public/fb.js`).
- Публікація: Cloudflare Pages підключений до репозиторію (git integration): кожен push у `main` → збірка `python3 scripts/make_product_pages.py "$SITE_URL"` → папка `public`. `public/_redirects` і `_headers` — правила Cloudflare. Автооновлення залишків — GitHub Actions (`sync-stock.yml`). Альтернатива: `firebase deploy` (є `firebase.json`).

## Правила
- Секрети (serviceAccount, ключі НП/LiqPay/Telegram) у репозиторій не потрапляють (`.gitignore`).
- Після змін `public/index.html`/шаблону запускати `python scripts/make_product_pages.py` і перевіряти в браузері (Playwright; Firebase замінювати заглушкою).
- Назви файлів зображень, що змінюються, мають нове ім'я (кеш 1 рік у `firebase.json`).
