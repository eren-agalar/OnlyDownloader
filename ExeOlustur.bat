@echo off
rem yt-dlp'yi gunceller ve dist\OnlyDownloader.exe dosyasini yeniden olusturur.
cd /d "%~dp0"
".venv\Scripts\python.exe" -m pip install --upgrade "yt-dlp[default]" pyinstaller pywebview pillow
".venv\Scripts\python.exe" make_icon.py
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --onefile --windowed --name OnlyDownloader --icon "%~dp0icon.ico" ^
  --add-data "%~dp0index.html;." --add-data "%~dp0i18n.js;." --add-data "%~dp0lang;lang" --add-data "%~dp0fonts;fonts" --collect-all yt_dlp_ejs ^
  --workpath "%TEMP%\ytind-build" --specpath "%TEMP%\ytind-build" ^
  --distpath "%~dp0dist" "%~dp0server.py"
rem lisans dosyalarini exe'nin yanina koy
if not exist "%~dp0dist\licenses" mkdir "%~dp0dist\licenses"
copy /y "%~dp0LICENSE" "%~dp0dist\LICENSE.txt" >nul
copy /y "%~dp0THIRD_PARTY_NOTICES.md" "%~dp0dist\licenses\" >nul
copy /y "%~dp0fonts\OFL-*.txt" "%~dp0dist\licenses\" >nul
pause
