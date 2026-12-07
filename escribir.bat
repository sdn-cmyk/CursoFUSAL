@echo off
REM ====================================================================
REM  Abre el libro en gvim listo para escribir con el PDF al lado.
REM
REM  Sin argumentos abre main.tex. Con uno, ese fichero:
REM     escribir.bat Capitulos\03_Suspension\16_cinematica_suspension.tex
REM
REM  El --servername GVIM es lo que permite que SumatraPDF salte a la
REM  linea del .tex cuando haces doble clic en el PDF. Si lo quitas, la
REM  busqueda inversa deja de funcionar.
REM ====================================================================
cd /d "%~dp0"

set VIM_EXE=C:\Program Files\Vim\vim92\gvim.exe
if not exist "%VIM_EXE%" (
  echo No encuentro gvim en "%VIM_EXE%".
  echo Si has actualizado Vim, cambia la ruta en este .bat.
  pause
  exit /b 1
)

if "%~1"=="" (
  start "" "%VIM_EXE%" --servername GVIM main.tex
) else (
  start "" "%VIM_EXE%" --servername GVIM "%~1"
)
