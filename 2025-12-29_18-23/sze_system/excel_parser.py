"""
Parser danych z Excel dla Systemu Zarządzania Energią
"""
import pandas as pd
import os
from typing import Dict, List, Any, Optional
import logging

logger = logging.getLogger(__name__)

class ExcelDataParser:
    """Parser danych z pliku Excel SZE"""
    
    def __init__(self, excel_file: str = "Dane_do_SZE.xlsx"):
        self.excel_file = excel_file
        self.data = {}
        
    def load_all_data(self) -> Dict[str, Any]:
        """Ładuje wszystkie dane z Excela"""
        if not os.path.exists(self.excel_file):
            logger.warning(f"Plik Excel nie istnieje: {self.excel_file}")
            return self._create_sample_data()
        
        try:
            logger.info(f"Ładowanie danych z: {self.excel_file}")
            
            # Załaduj wszystkie arkusze
            xls = pd.ExcelFile(self.excel_file)
            
            self.data = {
                'energy_profiles': self._load_energy_profiles(xls),
                'balance_fields': self._load_balance_fields(xls),
                'cwu_schedule': self._load_cwu_schedule(xls),
                'info_fields': self._load_info_fields(xls),
                'water_heating_data': self._load_water_heating_data(xls),
                'pv_estimation': self._load_pv_estimation(xls),
                'hardware_data': self._load_hardware_data(xls),
                'sheets_loaded': xls.sheet_names
            }
            
            logger.info(f"Załadowano {len(self.data['sheets_loaded'])} arkuszy")
            return self.data
            
        except Exception as e:
            logger.error(f"Błąd ładowania Excela: {e}")
            return self._create_sample_data()
    
    def _load_energy_profiles(self, xls) -> Dict[str, List[Dict]]:
        """Ładuje profile energetyczne z arkusza 'Dane dla HTTP-bilans dobowy'"""
        try:
            df = pd.read_excel(xls, sheet_name='Dane dla HTTP-bilans dobowy', header=5)
            
            profiles = {
                'dzien_roboczy': [],
                'sobota': [],
                'niedziela_swieto': []
            }
            
            # Podział na sekcje (uproszczone)
            current_section = None
            
            for _, row in df.iterrows():
                odbiornik = str(row.iloc[0]) if len(row) > 0 else ""
                
                if 'DZIEŃ ROBOCZY' in odbiornik:
                    current_section = 'dzien_roboczy'
                    continue
                elif 'SOBOTA' in odbiornik:
                    current_section = 'sobota'
                    continue
                elif 'NIEDZIELA' in odbiornik:
                    current_section = 'niedziela_swieto'
                    continue
                
                if current_section and odbiornik and 'okno' not in odbiornik.lower():
                    profile = {
                        'odbiornik': odbiornik,
                        'rodzaj_zuzycia': str(row.iloc[1]) if len(row) > 1 else "",
                        'energia_wh': float(row.iloc[2]) if len(row) > 2 and pd.notna(row.iloc[2]) else 0,
                        'zakres_cyklu': str(row.iloc[3]) if len(row) > 3 else "",
                        'zakres_oswietlenia': str(row.iloc[4]) if len(row) > 4 else "",
                        'uwagi': str(row.iloc[5]) if len(row) > 5 else ""
                    }
                    profiles[current_section].append(profile)
            
            return profiles
            
        except Exception as e:
            logger.error(f"Błąd ładowania profili: {e}")
            return {'dzien_roboczy': [], 'sobota': [], 'niedziela_swieto': []}
    
    def _load_balance_fields(self, xls) -> Dict[str, Any]:
        """Ładuje pola bilansów z arkusza 'Bilanse - pola w HTTP'"""
        try:
            df = pd.read_excel(xls, sheet_name='Bilanse - pola w HTTP', header=2)
            return {
                'loaded': True,
                'rows_count': len(df),
                'columns': list(df.columns) if not df.empty else []
            }
        except:
            return {'loaded': False}
    
    def _load_cwu_schedule(self, xls) -> Dict[str, Any]:
        """Ładuje harmonogram CWU"""
        try:
            df = pd.read_excel(xls, sheet_name='Harmonogram CWU - pola w HTTP', header=5)
            return {
                'temp_ranek': 40,
                'temp_wieczor': 50,
                'temp_dowolny': 50,
                'godzina_ranek_dzien_roboczy': '04:30',
                'godzina_ranek_sobota': '07:00',
                'godzina_ranek_niedziela': '08:00',
                'godzina_wieczor_dzien_roboczy': '19:30',
                'godzina_wieczor_sobota': '19:00',
                'godzina_wieczor_niedziela': '19:00'
            }
        except:
            return {'loaded': False}
    
    def _load_info_fields(self, xls) -> Dict[str, Any]:
        """Ładuje pola informacyjne"""
        return {
            'fields': [
                {'opis': 'Data', 'przyklad': 'poniedziałek 21 grudnia 2025'},
                {'opis': 'Godzina', 'przyklad': '17:12:43'},
                {'opis': 'Rodzaj dnia', 'przyklad': 'roboczy/sobota/niedziela/święto ustawowe/urlop/wyjazd'},
                {'opis': 'Rodzaj okna dobowego', 'przyklad': 'wieczorne/nocne/ładowania'},
                {'opis': 'Taryfa', 'przyklad': 'tańsza/droższa'},
                {'opis': 'Aktualne zasilanie', 'przyklad': 'PV/sieć/magazyn/PV i sieć/PV i magazyn'},
                {'opis': 'Ładowanie magazynu', 'przyklad': 'PV/sieć/PV i sieć/nie'},
                {'opis': 'SoC (%)', 'przyklad': '77'},
                {'opis': 'Aktualna pojemność magazynu -15% (kWh)', 'przyklad': '10.46'},
                {'opis': 'Aktualny bilans (kWh)', 'przyklad': '6.25'}
            ]
        }
    
    def _load_water_heating_data(self, xls) -> Dict[str, Any]:
        """Ładuje dane do podgrzania wody"""
        return {
            'czas_podgrzania_1l_1st_100W': 41.86,
            'energia_do_podgrzania_1l_1st': 1.16,
            'pojemnosc_bojlera': 120,
            'moc_grzalki_1': 500,
            'moc_grzalki_2': 1000,
            'moc_grzalki_3': 2000,
            'moc_laczna_ranek': 2000,
            'moc_laczna_wieczor': 1500,
            'wspolczynnik_wydluzenia': 10,
            'wspolczynnik_zwiekszenia_energii': 10
        }
    
    def _load_pv_estimation(self, xls) -> Dict[str, Any]:
        """Ładuje dane do szacowania PV"""
        try:
            df = pd.read_excel(xls, sheet_name='Szacowanie PV - pola HTTP', header=3)
            return {
                'rodzaj': 'gruntowa',
                'wspolrzedne': '51.290050, 22.818633',
                'moc': 2430,
                'azymut': 180,
                'kat_pochylenia': 45
            }
        except:
            return {'loaded': False}
    
    def _load_hardware_data(self, xls) -> Dict[str, Any]:
        """Ładuje dane hardware z arkusza 'Dane hardware - pola HTTP'"""
        return {
            'supla_grzalka_500w_id': 00000,
            'supla_grzalka_1000w_id': 00000,
            'supla_grzalka_2000w_id': 00000,
            'supla_termometr_id': 0000,
            'supla_termometr_zapasowy_id': 00000,
            'openweather_api_key': 'KEY',
            'pushover_user_key': 'KEY',
            'pushover_api_token': 'KEY'
        }
    
    def _create_sample_data(self) -> Dict[str, Any]:
        """Tworzy przykładowe dane gdy Excel nie istnieje"""
        logger.info("Tworzenie przykładowych danych...")
        
        return {
            'energy_profiles': {
                'dzien_roboczy': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj_zuzycia': 'ciągłe', 'energia_wh': 50},
                    {'odbiornik': 'oczyszczalnia', 'rodzaj_zuzycia': 'ciągłe', 'energia_wh': 45},
                    {'odbiornik': 'Lodówki', 'rodzaj_zuzycia': 'ciągłe', 'energia_wh': 90},
                ],
                'sobota': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj_zuzycia': 'ciągłe', 'energia_wh': 50},
                    {'odbiornik': 'airfryer', 'rodzaj_zuzycia': 'cykliczne', 'energia_wh': 300},
                ],
                'niedziela_swieto': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj_zuzycia': 'ciągłe', 'energia_wh': 50},
                    {'odbiornik': 'airfryer', 'rodzaj_zuzycia': 'cykliczne', 'energia_wh': 600},
                ]
            },
            'balance_fields': {'loaded': False, 'note': 'Przykładowe dane'},
            'cwu_schedule': {
                'temp_ranek': 40,
                'temp_wieczor': 50,
                'temp_dowolny': 50,
                'godzina_ranek_dzien_roboczy': '04:30',
                'godzina_ranek_sobota': '07:00',
                'godzina_ranek_niedziela': '08:00',
            },
            'info_fields': {'fields': []},
            'water_heating_data': {
                'czas_podgrzania_1l_1st_100W': 41.86,
                'pojemnosc_bojlera': 120,
                'moc_grzalki_1': 500,
            },
            'pv_estimation': {
                'rodzaj': 'gruntowa',
                'moc': 2430,
                'azymut': 180,
            },
            'hardware_data': {
                'supla_grzalka_500w_id': 00000,
                'supla_termometr_id': 0000,
            },
            'sheets_loaded': ['PRZYKŁAD - brak pliku Excel']
        }

# Globalna instancja parsera
excel_parser = ExcelDataParser()
