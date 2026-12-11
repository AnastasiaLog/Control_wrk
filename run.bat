@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo === Тест 1: игровая конфигурация ===
python src\translator.py tests\test_game.txt tests\output_game.json
if errorlevel 1 (
    echo [ОШИБКА] Трансляция не удалась.
) else (
    type tests\output_game.json
)

echo.
echo === Тест 2: конфигурация сервера ===
python src\translator.py tests\test_server.txt tests\output_server.json
if errorlevel 1 (
    echo [ОШИБКА] Трансляция не удалась.
) else (
    type tests\output_server.json
)

echo.
echo === Тест 3: синтаксическая ошибка ===
echo { > tests\test_error.txt
echo   broken_key = [ @"unclosed" >> tests\test_error.txt
echo } >> tests\test_error.txt

python src\translator.py tests\test_error.txt tests\output_error.json
echo Код возврата: %errorlevel%
if exist tests\output_error.json (echo [FAIL] ошибка не поймана) else (echo [OK] ошибка обработана)

pause