@echo off
rem dist\OnlyDownloader-Setup-<surum>.exe kurulum dosyasini olusturur (once ExeOlustur.bat calistirilmis olmali).
cd /d "%~dp0"
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo Inno Setup 6 bulunamadi: https://jrsoftware.org/isinfo.php & pause & exit /b 1)
"%ISCC%" installer.iss
pause
