"""
Uproszczony API SZE bez parsowania Excela
"""
from excel_fix import excel_parser
from real_logic import sze_logic
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from mqtt_sa import mqtt_client, start_mqtt_in_background
import os
import uvicorn
import logging
from datetime import datetime
import asyncio
import json
from typing import Any

# Konfiguracja logowania
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(title="SZE - System Zarządzania Energią")

# Szablony
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Główny dashboard"""
    try:
        # === 1. Załaduj dane z Excel ===
        excel_data = excel_parser.load_all_data()
        
        # === 2. Pobierz dane MQTT ===
        mqtt_data = {
            'mqtt_connected': False,
            'last_update': 'brak',
            'data': {
                'battery_soc': 0,
                'grid_power': 0,
                'pv_power': 0,
                'load_power': 0,
                'output_source': 'nieznany',
                'charger_source': 'nieznany',
            }
        }
        
        # Spróbuj pobrać rzeczywiste dane MQTT
        try:
            mqtt_real_data = mqtt_client.get_current_data()
            mqtt_data['mqtt_connected'] = mqtt_real_data.get('connected', False)
            mqtt_data['last_update'] = mqtt_real_data.get('last_update', 'brak')
            
            if mqtt_data['mqtt_connected']:
                mqtt_data['data']['battery_soc'] = mqtt_real_data.get('battery', {}).get('soc_percent', 0)
                mqtt_data['data']['grid_power'] = mqtt_real_data.get('grid', {}).get('power_w', 0)
                mqtt_data['data']['pv_power'] = mqtt_real_data.get('pv', {}).get('power_w', 0)
                mqtt_data['data']['load_power'] = mqtt_real_data.get('load', {}).get('power_w', 0)
                mqtt_data['data']['output_source'] = mqtt_real_data.get('inverter', {}).get('output_source', 'nieznany')
                mqtt_data['data']['charger_source'] = mqtt_real_data.get('inverter', {}).get('charger_source', 'nieznany')
        except Exception as e:
            logger.error(f"Błąd MQTT: {e}")
        
        # === 3. Przygotuj status systemu ===
        current_time = datetime.now()
        system_status = {
            'timestamp': current_time.isoformat(),
            'data_str': current_time.strftime("%A %d %B %Y").replace("Monday", "poniedziałek")
                                                        .replace("Tuesday", "wtorek")
                                                        .replace("Wednesday", "środa")
                                                        .replace("Thursday", "czwartek")
                                                        .replace("Friday", "piątek")
                                                        .replace("Saturday", "sobota")
                                                        .replace("Sunday", "niedziela"),
            'godzina': current_time.strftime("%H:%M:%S"),
            'rodzaj_dnia': 'roboczy' if current_time.weekday() < 5 else 'sobota' if current_time.weekday() == 5 else 'niedziela/święto',
            'okno_dobowe': sze_logic.get_current_window(),
            'taryfa': sze_logic.get_current_tariff(),
            'cwz_z_kotla': 'WŁ',
            'grzalki_zablokowane': 'TAK',
            'system_active': True,
            'last_update': current_time.strftime("%H:%M:%S"),
            'excel_data_loaded': excel_data.get('file_exists', False),
            'sheets_count': len(excel_data.get('sheets_loaded', [])),
            'excel_status': excel_data.get('status', 'unknown')
        }
        
        # === 4. Przygotuj dane dla szablonu ===
        template_excel_data = excel_data.copy()
        
        # Upewnij się, że energy_profiles ma poprawną strukturę
        energy_profiles = template_excel_data.get('energy_profiles', {})
        if isinstance(energy_profiles, dict) and 'loaded' in energy_profiles:
            # To jest OK - ma już strukturę
            pass
        else:
            # Przekonwertuj na właściwą strukturę
            template_excel_data['energy_profiles'] = {
                'loaded': bool(energy_profiles) and energy_profiles != {'loaded': False},
                'profiles': energy_profiles if isinstance(energy_profiles, dict) else {},
                'note': 'Dane z parsera Excel'
            }
        
        # Upewnij się, że sheets_loaded istnieje
        if 'sheets_loaded' not in template_excel_data:
            template_excel_data['sheets_loaded'] = []
        
        return templates.TemplateResponse(
            "dashboard.html",
            {
                "request": request,
                "system": system_status,
                "excel_data": template_excel_data,
                "mqtt_data": mqtt_data,
                "config": {
                    'MQTT_BROKER': '192.168.8.143',
                    'MQTT_PORT': 1883,
                    'MQTT_PREFIX': 'SZE',
                    'CWU_BOILER_HEATING_ENABLED': True,
                    'HEATER_RELAYS_LOCKED': True,
                    'LOG_FILE': 'sze_system.log'
                }
            }
        )
    except Exception as e:
        logger.error(f"Błąd w dashboard: {e}")
        import traceback
        return HTMLResponse(f"<h1>Błąd systemu</h1><pre>{str(e)}\n\n{traceback.format_exc()}</pre>")

@app.get("/api/status")
async def get_status():
    """API statusu z prawdziwymi obliczeniami"""
    current_time = datetime.now()
    
    status = {
        'timestamp': current_time.isoformat(),
        'data_str': current_time.strftime("%A %d %B %Y").replace("Monday", "poniedziałek")
                                                       .replace("Tuesday", "wtorek")
                                                       .replace("Wednesday", "środa")
                                                       .replace("Thursday", "czwartek")
                                                       .replace("Friday", "piątek")
                                                       .replace("Saturday", "sobota")
                                                       .replace("Sunday", "niedziela"),
        'godzina': current_time.strftime("%H:%M:%S"),
        'rodzaj_dnia': 'roboczy' if current_time.weekday() < 5 else 'sobota' if current_time.weekday() == 5 else 'niedziela/święto',
        'okno_dobowe': sze_logic.get_current_window(),
        'taryfa': sze_logic.get_current_tariff(),
        'cwz_z_kotla': 'WŁ' if sze_logic.system_data['safety']['cwz_z_kotla_wl'] else 'WYŁ',
        'grzalki_zablokowane': 'TAK' if sze_logic.system_data['safety']['cwz_z_kotla_wl'] else 'NIE',
        'system_active': True,
        'last_update': current_time.strftime("%H:%M:%S"),
        'prawdziwe_dane': True,
        'version': '1.2.0'
    }
    
    return status

@app.get("/api/calculate/{window_type}")
async def calculate_window(window_type: str):
    """Oblicza bilans dla okna"""
    current_time = datetime.now()
    day_type = 'roboczy' if current_time.weekday() < 5 else 'sobota' if current_time.weekday() == 5 else 'niedziela/święto'
    
    balance = sze_logic.calculate_window_balance(window_type, day_type)
    grid_decision = sze_logic.should_switch_to_grid(50)  # Przykładowe SOC 50%
    
    return {
        'balance': balance,
        'grid_decision': grid_decision,
        'calculated_at': current_time.isoformat()
    }

@app.get("/api/test")
async def test():
    return {"status": "ok", "message": "System SZE działa"}

@app.get("/api/mqtt")
async def get_mqtt_status():
    """Status połączenia MQTT"""
    try:
        mqtt_data = mqtt_client.get_current_data()
        
        # Konwertuj wartości float, które mogą być NaN
        def clean_value(value):
            if isinstance(value, float):
                if value != value:  # NaN
                    return 0.0
                if value == float('inf') or value == float('-inf'):
                    return 0.0
            return value
        
        cleaned_data = {}
        for key, value in mqtt_data.get('data', {}).items():
            if isinstance(value, dict):
                cleaned_data[key] = {k: clean_value(v) for k, v in value.items()}
            else:
                cleaned_data[key] = clean_value(value)
        
        return {
            'mqtt_connected': mqtt_data.get('connected', False),
            'last_update': mqtt_data.get('last_update', 'brak'),
            'data': cleaned_data,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Błąd MQTT API: {e}")
        return {"error": str(e)}

@app.post("/api/mqtt/command")
async def send_mqtt_command(command: str = "status", value: str = ""):
    """Wysyła polecenie MQTT"""
    result = {"success": False, "command": command, "value": value}
    
    try:
        if command == "output_source":
            result["success"] = mqtt_client.set_output_source_priority(value)
        elif command == "max_grid_charge":
            try:
                result["success"] = mqtt_client.set_max_grid_charge_current(int(value))
            except ValueError:
                result["error"] = f"Nieprawidłowa wartość: {value}"
        elif command == "charger_source":
            result["success"] = mqtt_client.set_charger_source_priority(value)
        else:
            result["error"] = "Nieznane polecenie"
    except Exception as e:
        result["error"] = str(e)
    
    return result

@app.get("/api/excel-data")
async def get_excel_data_api():
    """API danych z Excel - UPROSZCZONE"""
    try:
        data = excel_parser.load_all_data()
        
        # UPROSZCZONE: Zwróć tylko podstawowe dane bez złożonych obiektów
        simple_data = {
            'excel_loaded': data.get('file_exists', False),
            'sheets': data.get('sheets_loaded', []),
            'sheets_count': len(data.get('sheets_loaded', [])),
            'status': data.get('status', 'unknown'),
            'timestamp': datetime.now().isoformat()
        }
        
        # Dodaj hardware jeśli istnieje
        if 'hardware' in data:
            simple_data['hardware'] = data['hardware']
        
        # Dodaj status energy_profiles
        energy_profiles = data.get('energy_profiles', {})
        if isinstance(energy_profiles, dict):
            simple_data['energy_data'] = {
                'loaded': energy_profiles.get('loaded', False),
                'rows': energy_profiles.get('rows', 0),
                'note': energy_profiles.get('note', '')
            }
        
        return JSONResponse(simple_data)
        
    except Exception as e:
        logger.error(f"Błąd Excel API: {e}")
        return JSONResponse({
            "error": str(e),
            "message": "Błąd przetwarzania danych Excel",
            "timestamp": datetime.now().isoformat()
        }, status_code=500)

@app.get("/logs")
async def view_logs(request: Request, lines: int = 100):
    """Przegląd logów systemu"""
    log_file = "sze_system.log"
    
    try:
        # Sprawdź czy plik logów istnieje
        if not os.path.exists(log_file):
            # Utwórz przykładowe logi
            with open(log_file, 'w') as f:
                f.write(f"{datetime.now()} - INFO - System SZE uruchomiony\n")
                f.write(f"{datetime.now()} - INFO - MQTT połączony z 192.168.8.143\n")
                f.write(f"{datetime.now()} - INFO - Dashboard dostępny na porcie 8000\n")
        
        with open(log_file, 'r') as f:
            log_lines = f.readlines()[-lines:]
        
        # Prosty HTML dla logów
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Logi Systemu SZE</title>
            <style>
                body {{ font-family: monospace; background: #000; color: #0f0; padding: 20px; }}
                h1 {{ color: #0f0; }}
                .log-line {{ margin: 5px 0; }}
                .timestamp {{ color: #0af; }}
                .info {{ color: #0f0; }}
                .warning {{ color: #ff0; }}
                .error {{ color: #f00; }}
                a {{ color: #0ff; text-decoration: none; }}
                a:hover {{ text-decoration: underline; }}
            </style>
        </head>
        <body>
            <h1>📝 Logi Systemu SZE</h1>
            <p>Plik: {log_file} | Linii: {lines} | 
               <a href="/">← Powrót do Dashboard</a></p>
            <hr>
            <div id="logs">
        """
        
        for line in log_lines:
            line = line.strip()
            if 'ERROR' in line:
                html_content += f'<div class="log-line error">❌ {line}</div>\n'
            elif 'WARNING' in line:
                html_content += f'<div class="log-line warning">⚠️ {line}</div>\n'
            elif 'INFO' in line:
                html_content += f'<div class="log-line info">ℹ️ {line}</div>\n'
            else:
                html_content += f'<div class="log-line">{line}</div>\n'
        
        html_content += """
            </div>
            <hr>
            <p><a href="/logs?lines=50">50 linii</a> | 
               <a href="/logs?lines=100">100 linii</a> | 
               <a href="/logs?lines=200">200 linii</a></p>
            <script>
                // Przewiń do dołu
                window.scrollTo(0, document.body.scrollHeight);
                
                // Auto-odśwież co 30s
                setTimeout(() => location.reload(), 30000);
            </script>
        </body>
        </html>
        """
        
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        return HTMLResponse(f"<h2>Błąd odczytu logów: {e}</h2>")

async def background_logger():
    """Tłoowe logowanie co minutę"""
    while True:
        try:
            # Pobierz aktualne dane MQTT
            mqtt_data = mqtt_client.get_current_data()
            
            with open("sze_system.log", "a") as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                
                if mqtt_data.get('connected', False):
                    soc = mqtt_data.get('battery', {}).get('soc_percent', 0)
                    grid_power = mqtt_data.get('grid', {}).get('power_w', 0)
                    pv_power = mqtt_data.get('pv', {}).get('power_w', 0)
                    
                    f.write(f"{timestamp} - INFO - MQTT: SOC={soc:.1f}%, Grid={grid_power}W, PV={pv_power}W\n")
                else:
                    f.write(f"{timestamp} - WARNING - MQTT rozłączony\n")
                
                # Dodaj też info o systemie co 5 minut
                if datetime.now().minute % 5 == 0:
                    f.write(f"{timestamp} - INFO - System aktywny | Dashboard: http://192.168.8.125:8000\n")
        
        except Exception as e:
            logger.error(f"Błąd logowania: {e}")
        
        # Czekaj 60 sekund
        await asyncio.sleep(60)

@app.on_event("startup")
async def startup_event():
    """Uruchamiane przy starcie aplikacji"""
    logger.info("Uruchamianie loggera w tle...")
    asyncio.create_task(background_logger())

if __name__ == "__main__":
    print("\n" + "="*60)
    print("SZE - SYSTEM ZARZĄDZANIA ENERGIĄ")
    print("="*60)
    print(f"Debian SZE: 192.168.8.125:8000")
    print(f"Solar Assistant: 192.168.8.143:1883 (MQTT)")
    print("="*60)
    print("Uruchamianie MQTT...")
    
    # Uruchom MQTT w tle (SYNCHRONICZNIE przed serwerem)
    mqtt_started = start_mqtt_in_background()
    
    if mqtt_started:
        print("✅ MQTT połączony z Solar Assistant")
        # Dodaj log o połączeniu
        with open("sze_system.log", "a") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - INFO - MQTT połączony z 192.168.8.143\n")
    else:
        print("⚠️  MQTT nie działa - tryb offline")
    
    print("\nDashboard: http://192.168.8.125:8000")
    print("API Status: http://192.168.8.125:8000/api/status")
    print("API MQTT: http://192.168.8.125:8000/api/mqtt")
    print("Logi: http://192.168.8.125:8000/logs")
    print("\nNaciśnij Ctrl+C aby zatrzymać")
    print("="*60 + "\n")
    
    # Uruchom serwer
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
