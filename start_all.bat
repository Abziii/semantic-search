
@echo off
setlocal

set "ROOT=C:\Users\abzim\Desktop\studia\sem\semantic-search"

echo ========================================
echo       SEMANTIC SEARCH - START ALL
echo ========================================

cd /d "%ROOT%"

echo.
echo [1/5] Starting Redis...
docker start lab2-redis
if errorlevel 1 (
    echo Redis container could not be started.
    echo Check whether lab2-redis exists.
    pause
    exit /b 1
)

echo.
echo [2/5] Starting Eureka...
cd /d "%ROOT%\aa\lab3-support\lab3-support"
docker compose up -d eureka

timeout /t 5 /nobreak >nul

echo.
echo [3/5] Starting Document Service...
start "Document Service - 8000" powershell -NoExit -Command "Set-Location '%ROOT%'; $env:PYTHONPATH = '%ROOT%\document-service'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

timeout /t 2 /nobreak >nul

echo.
echo [4/5] Starting Embedding Service...
start "Embedding Service - 8001" powershell -NoExit -Command "Set-Location '%ROOT%'; $env:PYTHONPATH = '%ROOT%\embedding-service'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001"

timeout /t 3 /nobreak >nul

echo.
echo [5/5] Starting API Gateway...
start "API Gateway - 8080" powershell -NoExit -Command "Set-Location '%ROOT%\gateway\gateway'; mvn spring-boot:run"

echo.
echo ========================================
echo All startup commands have been issued.
echo ========================================
echo.
echo Document Service: http://localhost:8000/docs
echo Embedding Service: http://localhost:8001/docs
echo Eureka:            http://localhost:8761
echo API Gateway:       http://localhost:8080
echo.
pause
