@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Повне оновлення: залишки + сторінки товарів + фото ===
python scripts\sync.py --pages
echo.
echo Заливаємо сайт (сторінки, фото)...
call firebase deploy --only hosting
pause
