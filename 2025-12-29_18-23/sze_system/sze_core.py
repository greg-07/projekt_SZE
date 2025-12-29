"""
Główna logika Systemu Zarządzania Energią
"""
import logging
import time
from datetime import datetime, date, timedelta
from typing import Dict, Any, Optional
import json

from config import config
from excel_parser import excel_parser

logger = logging.getLogger(__name__)

class SystemManager:
    """Główny manager systemu SZE"""
    
    def __init__(self):
        self.system_status = {}
        self.excel_data = {}
        self.last_update = None
        
        # Inicjalizacja
        self._load_excel_data()
        self._update_system_status()
        
        logger.info("System SZE zainicjalizowany")
    
    def _load_excel_data(self):
        """Ładuje dane z Excela"""
        self.excel_data = excel_parser.load_all_data()
        logger.info(f"Załadowano dane z {len(self.excel_data.get('sheets_loaded', []))} arkuszy")
    
    def _update_system_status(self):
        """Aktualizuje status systemu"""
        now = datetime.now()
        
        self.system_status = {
            'timestamp': now.isoformat(),
            'data_str': now.strftime("%A %d %B %Y").replace("Monday", "poniedziałek")
                                                   .replace("Tuesday", "wtorek")
                                                   .replace("Wednesday", "środa")
                                                   .replace("Thursday", "czwartek")
                                                   .replace("Friday", "piątek")
                                                   .replace("Saturday", "sobota")
                                                   .replace("Sunday", "niedziela"),
            'godzina': now.strftime("%H:%M:%S"),
            'rodzaj_dnia': self._get_day_type(now),
            'okno_dobowe': self._get_current_window(now),
            'taryfa': self._get_current_tariff(now),
            'cwz_z_kotla': 'WŁ' if config.CWU_BOILER_HEATING_ENABLED else 'WYŁ',
            'grzalki_zablokowane': 'TAK' if config.HEATER_RELAYS_LOCKED else 'NIE',
            'system_active': True,
            'last_update': now.strftime("%H:%M:%S"),
            'excel_data_loaded': len(self.excel_data.get('sheets_loaded', [])) > 0,
            'sheets_count': len(self.excel_data.get('sheets_loaded', [])),
            'energy_profiles': list(self.excel_data.get('energy_profiles', {}).keys())
        }
        
        self.last_update = now
    
    def _get_day_type(self, dt: datetime) -> str:
        """Określa rodzaj dnia"""
        # Uproszczone - w pełnej wersji będzie sprawdzać święta
        if dt.weekday() < 5:  # 0-4 = poniedziałek-piątek
            return "roboczy"
        elif dt.weekday() == 5:  # sobota
            return "sobota"
        else:  # niedziela
            return "niedziela/święto"
    
    def _get_current_window(self, dt: datetime) -> str:
        """Określa aktualne okno dobowe"""
        hour = dt.hour
        # Uproszczone - w pełnej wersji będzie obliczać wschód/zachód słońca
        if 12 <= hour < 24:
            return "wieczorne"
        elif 0 <= hour < 6:
            return "nocne"
        else:
            return "ładowania"
    
    def _get_current_tariff(self, dt: datetime) -> str:
        """Określa aktualną taryfę"""
        hour = dt.hour
        day_type = self._get_day_type(dt)
        
        # Uproszczone - w pełnej wersji pełna logika G12W
        if day_type in ["sobota", "niedziela/święto"]:
            return "tańsza"
        elif 22 <= hour or hour < 6:  # 22:00-06:00
            return "tańsza"
        else:
            return "droższa"
    
    def refresh_data(self):
        """Odświeża dane systemu"""
        self._update_system_status()
        logger.debug("Dane systemu odświeżone")
    
    def get_system_info(self) -> Dict[str, Any]:
        """Zwraca informacje o systemie"""
        return self.system_status
    
    def get_excel_data(self) -> Dict[str, Any]:
        """Zwraca dane z Excela"""
        return self.excel_data
    
    def calculate_balance(self, window_type: str) -> Dict[str, Any]:
        """Oblicza bilans dla danego okna"""
        # To będzie w pełnej implementacji
        return {
            'okno': window_type,
            'bilans_kwh': 0.0,
            'szacowana_produkcja_pv': 0.0,
            'potrzebna_energia': 0.0,
            'czas_obliczenia': datetime.now().isoformat(),
            'status': 'obliczono'
        }
    
    def toggle_cwu_boiler(self, enabled: bool):
        """Przełącza ogrzewanie CWU z kotła"""
        config.CWU_BOILER_HEATING_ENABLED = enabled
        if enabled:
            config.HEATER_RELAYS_LOCKED = True  # Blokuj grzałki
            logger.info("CWU z kotła: WŁĄCZONE (grzałki zablokowane)")
        else:
            logger.warning("CWU z kotła: WYŁĄCZONE (uważaj na grzałki!)")
        
        self.refresh_data()
        return {'status': 'success', 'cwz_z_kotla': 'WŁ' if enabled else 'WYŁ'}

# Globalna instancja systemu
system_manager = SystemManager()
