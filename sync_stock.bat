@echo off
rem Швидке оновлення залишків і цін (без Firebase deploy). Підходить для запуску за розкладом.
chcp 65001 >nul
cd /d "%~dp0"
echo ==== %date% %time% >> sync\log.txt
python scripts\sync.py >> sync\log.txt 2>&1
