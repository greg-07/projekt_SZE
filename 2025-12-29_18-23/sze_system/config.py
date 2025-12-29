"""
Konfiguracja Systemu Zarządzania Energią
"""
import os
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class SystemConfig:
    """Konfiguracja systemu"""
    
    # Ścieżki do plików
    EXCEL_FILE: str = "Dane_do_SZE.xlsx"
    LOG_FILE: str = "sze_system.log"
    
    # API Keys (do wypełnienia później)
    SUPLA_TOKEN: str = "KEY"
    OPENWEATHER_API_KEY: str = "KEY"
    PUSHOVER_USER_KEY: str = "KEY"
    PUSHOVER_API_TOKEN: str = "KEY"
    
    # MQTT Solar Assistant
    MQTT_BROKER: str = "192.168.8.143"
    MQTT_PORT: int = 1883
    MQTT_PREFIX: str = "SZE"
    
    # Supla
    SUPLA_BASE_URL: str = "https://svr100.supla.org"
    SUPLA_CWU_THERMOMETER_ID: int = 0000  # term. bojlera prawy
    SUPLA_BACKUP_THERMOMETER_ID: int = 00000  # term. bojlera lewy
    
    # Grzałki CWU (ID przekaźników Supla)
    SUPLA_HEATER_500W_ID: int = 00000
    SUPLA_HEATER_1000W_ID: int = 00000
    SUPLA_HEATER_2000W_ID: int = 00000
    
    # Bezpieczeństwo
    CWU_BOILER_HEATING_ENABLED: bool = True  # Domyślnie WŁ - kocioł grzeje!
    HEATER_RELAYS_LOCKED: bool = True  # Blokada grzałek elektrycznych
    
    # Systemowe
    CHECK_INTERVAL_SECONDS: int = 120  # 2 minuty
    LOG_RETENTION_DAYS: int = 30

# Globalna konfiguracja
config = SystemConfig()

def log_system_info():
    """Logowanie informacji o konfiguracji systemu"""
    import logging
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 50)
    logger.info("KONFIGURACJA SYSTEMU SZE")
    logger.info("=" * 50)
    logger.info(f"Plik Excel: {config.EXCEL_FILE}")
    logger.info(f"MQTT Broker: {config.MQTT_BROKER}:{config.MQTT_PORT}")
    logger.info(f"Prefiks MQTT: {config.MQTT_PREFIX}")
    logger.info(f"CWU z kotła: {'WŁ' if config.CWU_BOILER_HEATING_ENABLED else 'WYŁ'}")
    logger.info(f"Grzałki zablokowane: {'TAK' if config.HEATER_RELAYS_LOCKED else 'NIE'}")
    logger.info("=" * 50)
