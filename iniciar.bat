@echo off
rem PowerShell:  .\iniciar.bat                   abre a tela
rem              .\iniciar.bat testes            roda os testes
rem              .\iniciar.bat lote dados\urls.csv
rem              .\iniciar.bat api
rem              .\iniciar.bat progresso         andamento dos checklists
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto instalar
echo Criando o ambiente virtual...
py -3 -m venv .venv 2>nul || python -m venv .venv
if not exist .venv\Scripts\python.exe goto sem_python
:instalar
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if errorlevel 1 goto erro
if not exist .env copy .env.example .env >nul
if "%~1"=="testes" goto testes
if "%~1"=="lote" goto lote
if "%~1"=="api" goto api
if "%~1"=="progresso" goto progresso
.venv\Scripts\python.exe -m streamlit run ui\painel.py
goto :eof
:testes
.venv\Scripts\python.exe -m pytest -q
goto :eof
:lote
.venv\Scripts\python.exe -m scripts.lote "%~2"
goto :eof
:api
.venv\Scripts\python.exe -m uvicorn app.api:app --reload
goto :eof
:progresso
.venv\Scripts\python.exe -m scripts.progresso
goto :eof
:sem_python
echo Nao encontrei o Python. Instale o Python 3.10 ou mais novo e tente de novo.
exit /b 1
:erro
echo A instalacao falhou. Veja a mensagem acima.
exit /b 1
