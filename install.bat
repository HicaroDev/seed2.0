@echo off
echo ========================================
echo    Seed2.0 - Quick Install
echo ========================================
echo.

REM Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado!
    echo Baixe em: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python encontrado
echo.

REM Rodar installer
echo Iniciando instalacao...
python seed2.0-installer.py

pause
