@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
where uv >nul 2>nul
if not errorlevel 1 (
  set "UV_CACHE_DIR=%CD%\.uv-cache"
  uv venv --python 3.12 .venv
  if not errorlevel 1 goto install
)
py -3.12 -m venv .venv
if errorlevel 1 (
  echo Instale Python 3.12 ou superior ou uv e tente novamente.
  pause
  exit /b 1
)
:install
where uv >nul 2>nul
if not errorlevel 1 (
  set "UV_CACHE_DIR=%CD%\.uv-cache"
  uv pip install --python .venv\Scripts\python.exe -r requirements.txt
) else (
  ".venv\Scripts\python.exe" -m ensurepip --upgrade
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
if errorlevel 1 (
  echo Falha ao instalar dependências. Verifique a conexão e a mensagem acima.
  pause
  exit /b 1
)
echo Instalação concluída. Execute INICIAR_APRESENTACAO.bat.
pause
