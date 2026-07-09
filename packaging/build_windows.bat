@echo off
setlocal

cd /d "%~dp0\.."

if not exist ".venv" (
    python -m venv .venv
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

pyinstaller ^
    --noconfirm ^
    --clean ^
    --onedir ^
    --windowed ^
    --name "seo-keyword-miner" ^
    --add-data "config;config" ^
    main.py

if not exist "dist\seo-keyword-miner\output" mkdir "dist\seo-keyword-miner\output"
if not exist "dist\seo-keyword-miner\logs" mkdir "dist\seo-keyword-miner\logs"

echo.
echo Build finished.
echo Output folder: dist\seo-keyword-miner
echo Run: dist\seo-keyword-miner\seo-keyword-miner.exe

endlocal
