#!/usr/bin/env python3
"""
Uruchomienie Systemu Zarządzania Energią (SZE)
"""
import sys
import os

# Dodaj bieżący katalog do ścieżki Pythona
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api import app
import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("SYSTEM ZARZĄDZANIA ENERGIĄ (SZE)")
    print("=" * 60)
    print("Dashboard: http://localhost:8000")
    print("API: http://localhost:8000/api/status")
    print("Logi: http://localhost:8000/logs")
    print("\nNaciśnij Ctrl+C aby zatrzymać system")
    print("=" * 60)
    
    # Uruchom serwer
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
