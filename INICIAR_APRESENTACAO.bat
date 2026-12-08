@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONIOENCODING=utf-8"
if not exist ".venv\Scripts\python.exe" (
  echo Ambiente Python não encontrado. Execute INSTALAR.bat primeiro.
  pause
  exit /b 1
)
echo Preparando banco e apresentação de reserva...
".venv\Scripts\python.exe" -m src.export
if errorlevel 1 (
  echo Falha na preparação. Consulte a mensagem acima.
  pause
  exit /b 1
)
echo.
echo Abra http://localhost:8501 no navegador.
echo Mantenha esta janela aberta durante a apresentação. Ctrl+C encerra.
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
pause
