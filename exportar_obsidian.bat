@echo off

cd /d "%~dp0"
echo.
echo === Exportando el curso a Obsidian ===
echo.
echo Se rehacen las notas de capitulo y las figuras del vault.
echo Lo escrito a mano (notas de proyecto y notas propias) no se toca.
echo.
python Codigo\exportar_obsidian.py %*
if errorlevel 1 (
  echo.
  echo *** HA FALLADO. Mira el mensaje de arriba. ***
  echo.
  pause
  exit /b 1
)
echo.
echo === Listo. Abre Obsidian y mira Curso FUSAL ===
echo.
pause
