"""
FastAPI serwer dla Systemu Zarządzania Energią
"""
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import logging
from datetime import datetime
import json

from config import config, log_system_info
from sze_core import system_manager

# Konfiguracja logowania
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Inicjalizacja FastAPI
app = FastAPI(
    title="System Zarządzania Energią (SZE)",
    description="System do zarządzania energią z PV, magazynem i siecią",
    version="1.0.0"
)

# Szablony HTML
templates = Jinja2Templates(directory="templates")

# Logowanie startu systemu
logger.info("=" * 60)
logger.info("URUCHAMIANIE SYSTEMU ZARZĄDZANIA ENERGIĄ (SZE)")
logger.info("=" * 60)
log_system_info()

# Ścieżki API
@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Główny dashboard systemu"""
    system_manager.refresh_data()
    
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "system": system_manager.get_system_info(),
            "excel_data": system_manager.get_excel_data(),
            "config": config
        }
    )

@app.get("/api/status")
async def get_status():
    """API statusu systemu"""
    system_manager.refresh_data()
    return system_manager.get_system_info()

@app.get("/api/excel-data")
async def get_excel_data():
    """API danych z Excela"""
    return system_manager.get_excel_data()

@app.get("/api/calculate-balance/{window_type}")
async def calculate_balance(window_type: str):
    """API obliczania bilansu"""
    result = system_manager.calculate_balance(window_type)
    return result

@app.post("/api/toggle-cwu-boiler")
async def toggle_cwu_boiler(enabled: bool = Form(...)):
    """API przełączania CWU z kotła"""
    result = system_manager.toggle_cwu_boiler(enabled)
    return result

@app.get("/logs")
async def view_logs(request: Request, lines: int = 100):
    """Przegląd logów systemu"""
    try:
        with open(config.LOG_FILE, 'r') as f:
            log_lines = f.readlines()[-lines:]
        
        return templates.TemplateResponse(
            "logs.html",
            {
                "request": request,
                "logs": log_lines,
                "log_file": config.LOG_FILE,
                "lines": lines
            }
        )
    except FileNotFoundError:
        return HTMLResponse("<h2>Plik logów nie istnieje</h2>")

@app.get("/api/logs")
async def get_logs_api(lines: int = 50):
    """API logów systemu"""
    try:
        with open(config.LOG_FILE, 'r') as f:
            log_lines = f.readlines()[-lines:]
        return {"logs": log_lines}
    except FileNotFoundError:
        return {"error": "Plik logów nie istnieje"}

# Endpoint do testowania
@app.get("/api/test")
async def test_endpoint():
    """Testowy endpoint"""
    return {
        "status": "ok",
        "message": "System SZE działa poprawnie",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "system": "SZE"
    }

# Uruchomienie systemu
if __name__ == "__main__":
    import uvicorn
    print("\n" + "=" * 60)
    print("SYSTEM ZARZĄDZANIA ENERGIĄ (SZE)")
    print("=" * 60)
    print("Dashboard: http://localhost:8000")
    print("API Status: http://localhost:8000/api/status")
    print("Logi: http://localhost:8000/logs")
    print("Health: http://localhost:8000/health")
    print("\nNaciśnij Ctrl+C aby zatrzymać")
    print("=" * 60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
