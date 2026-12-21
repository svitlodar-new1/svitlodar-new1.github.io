@echo off
chcp 65001 >nul
cd /d "%~dp0"
rem Автоматичний запуск sync_stock.bat кожні 2 години (комп'ютер має бути увімкнений)
schtasks /create /tn "Svitlodar stock sync" /tr "\"%~dp0sync_stock.bat\"" /sc hourly /mo 2 /st 08:00 /f
echo.
echo Готово. Перевірити: Планувальник завдань Windows -^> "Svitlodar stock sync". Журнал: sync\log.txt
pause
