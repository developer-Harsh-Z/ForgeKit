@echo off
cd /d C:\tmp\New folder\forgekit\apps\server
C:\tmp\New folder\forgekit\apps\server\.venv\Scripts\python.exe -c "import uvicorn; uvicorn.run('app.main:app', host='0.0.0.0', port=8001)"
