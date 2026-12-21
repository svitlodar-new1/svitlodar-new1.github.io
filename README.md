# Світлодар: магазин на Firebase

ВАЖЛИВО: `firebase deploy` ЗАМІНИТЬ поточний сайт svitlodar.web.app. Спершу збережіть копію старого
(або розгорніть це в новому проєкті/сайті Firebase й перевірте).

## 1. Підготовка Firebase (один раз)
1. console.firebase.google.com → ваш проєкт → Build → **Firestore Database** → Create database.
2. Build → **Authentication** → Sign-in method → увімкніть **Google**.
3. Налаштування проєкту → «Ваші застосунки» → Web (</>) → скопіюйте firebaseConfig у `public/fb.js`.
4. У `public/fb.js` впишіть телефон і адресу магазину (SHOP).
5. У `firestore.rules` замініть `ВАШ_EMAIL@gmail.com` на email, яким входитимете в адмінку.

## 2. Фото (за бажанням, рекомендовано)
Щоб фото лежали на вашому сайті, а не на сайті Schneider:
    node scripts/download-images.mjs        (Node 18+)
Скрипт завантажить фото в `public/img` і створить `products.local.json` (його імпортуйте замість products.json).
У `products.json` фото є лише в позицій Asfora; решта без фото (їх можна додати в адмінці).

## 3. Публікація
    npm i -g firebase-tools
    firebase login
    firebase use --add        (оберіть проєкт)
    firebase deploy

## 4. Наповнення
Відкрийте `https://ВАШ-САЙТ/admin.html`, увійдіть через Google → «Імпорт products.json» (або products.local.json)
→ «Зберегти каталог». Замовлення покупців з’являються у вкладці «Замовлення».

## 4а. Оновлення залишків і цін
Коли є нова вигрузка з 1С (Луцьк АО / Луцьк ЛЕ):
    soffice --headless --convert-to xlsx ao.xls le.xls
    python3 scripts/build_catalog.py ao.xlsx le.xlsx Asfora.xlsx products.json     (потрібен pip install openpyxl)
Потім в адмінці «Імпорт products.json» і «Зберегти каталог». Позиції зіставляються за стабільним id:
ціни й залишки оновлюються, ваші фото й описи не затираються.

## 5. Google
Додайте сайт у Google Search Console, підтвердіть право власності й надішліть `sitemap.xml`.
Якщо підключите власний домен, замініть адресу в `sitemap.xml`, `robots.txt` та `index.html`.


## Автоматичне оновлення залишків (без Blaze і Telegram)
Підходить безкоштовний тариф Firebase. Усе працює на комп'ютері, де стоїть 1С.
1. **Один раз:** `pip install openpyxl xlrd firebase-admin pillow`; ключ Firebase (Налаштування проєкту → Облікові записи служби → Створити ключ) збережіть як `sync\serviceAccount.json`; у папку `data` покладіть `Asfora.xlsx` і `filter_світлодар.json`.
2. **Вигрузка з 1С** щоразу перезаписує два файли: `sync\ao.xls` (Луцьк АО) і `sync\le.xls` (Луцьк ЛЕ). Вручну: звіт із залишками → «Зберегти як» → xls у папку `sync`. Автоматично: у 1С є «Розсилка звітів» (Адміністрування → Розсилка звітів, у типових конфігураціях на БСП): створіть розсилку звіту із залишками у форматі xls у папку на диску за розкладом, окремо для АО і ЛЕ.
3. **Запуск:** `sync_stock.bat` оновлює залишки й ціни за кілька секунд, без `firebase deploy`. Журнал у `sync\log.txt`.
4. **За розкладом:** один раз запустіть `setup_schedule.bat`. Він створить завдання Windows, що запускає `sync_stock.bat` кожні 2 години (комп'ютер має бути ввімкнений).
5. Раз на кілька днів або після нових фото запускайте `update_catalog.bat`: він ще перебудовує сторінки товарів і заливає сайт.

## Фото з 1С
1. **Вигрузка фото з 1С.** Типово фото лежать у «Прикріплених файлах» номенклатури. Найпростіший спосіб — вигрузка каталогу в CommerceML (`import.xml` + папка `import_files`): Адміністрування → Інтеграція з іншими програмами → «Обмін з сайтами» (у деяких конфігураціях «Обмін з інтернет-магазином»); створіть обмін із вивантаженням у каталог на диску, наприклад `D:\foto1c`, і виконайте його. Пункти меню залежать від конфігурації 1С.
2. Виконайте:
```bat
cd /d D:\svitlodar-site
python scripts\attach_photos.py D:\foto1c
update_catalog.bat
```
Скрипт зменшить фото до 900 px, збереже їх як `public\img\АРТИКУЛ.jpg` і виведе звіт: скільки знайдено й скільки не збіглося за артикулом. Фото з `public\img` автоматично прив'язуються при кожному оновленні.
3. Якщо вигрузки немає, покладіть у папку файли з іменем за артикулом (`MCN116.jpg`) і запустіть ту саму команду.


---
## Автооновлення залишків з 1С через пошту (GitHub Actions, без Python на комп'ютері)
1С шле на пошту двічі на день (або частіше) два листи з xls-звітами (АО та ЛЕ). Кожні 2 години робот на GitHub забирає свіжі файли з пошти, збирає каталог і оновлює базу Firebase. Робота: `.github/workflows/sync-stock.yml`, `scripts/fetch_mail.py`, `scripts/sync.py`.
Потрібні секрети в GitHub: Settings → Secrets and variables → Actions → New repository secret:
- `GMAIL_USER` — svitlodarlutsk@gmail.com
- `GMAIL_APP_PASSWORD` — «пароль застосунку» Google (myaccount.google.com → Безпека → Двоетапна перевірка → Паролі застосунків)
- `ALLOWED_SENDERS` — адреса, з якої 1С надсилає листи (кілька через кому)
- `FIREBASE_SERVICE_ACCOUNT` — повний вміст JSON-ключа Firebase (Налаштування проєкту → Облікові записи служби → Створити ключ)
Назва вкладення або тема листа має містити «АО» чи «ЛЕ». Якщо 1С шле листи без перевірки DKIM/SPF, додайте змінну (Variables) `REQUIRE_AUTH` зі значенням `0`.
Запустити вручну: вкладка Actions → «Sync stock from 1C» → Run workflow.
Фото: покладіть файли `АРТИКУЛ.jpg` у папку `public/img` (GitHub: Add file → Upload files). Сайт показує їх першими, нічого більше прив'язувати не треба.


---
## Хостинг: Cloudflare Pages
Проєкт Cloudflare Pages підключений до цього репозиторію. Налаштування збірки: **Build command** `python3 scripts/make_product_pages.py "$SITE_URL"`, **Build output directory** `public`, змінна середовища `SITE_URL` (адреса сайту, наприклад `https://svitlodar.pages.dev`, а з власним доменом — `https://ваш-домен.ua`). Кожен push у `main` публікує сайт автоматично.

Якщо Cloudflare відкрив створення як **Workers** (а не Pages): у репозиторії є `wrangler.jsonc` (ім'я `svitlodar`, статичні файли з `public`). Project name = `svitlodar`, Build command `python3 scripts/make_product_pages.py "$SITE_URL"`, Deploy command `npx wrangler deploy`.

## Google Merchant, пошук, резервна копія
- `public/feed.xml` — фід товарів для Google Merchant Center (генерується під час збірки; адреса `https://ВАШ-ДОМЕН/feed.xml`). Додати: merchants.google.com → Products → Feeds → Scheduled fetch.
- Пошук на сайті розуміє російські слова, схожі літери, закінчення та синоніми (список `SYN` у `public/index.html`).
- `.github/workflows/backup-catalog.yml` — щоденна копія каталогу з Firestore (потрібен секрет `FIREBASE_SERVICE_ACCOUNT`); файл у Actions → запуск → Artifacts → `catalog-backup`. Замовлення (персональні дані) в копію не потрапляють.
