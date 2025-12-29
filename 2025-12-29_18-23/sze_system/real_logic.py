"""
Prawdziwa logika SZE - bez Excel na razie
"""
import logging
from datetime import datetime, time
from typing import Dict, Any
import math

logger = logging.getLogger(__name__)

class RealSzeLogic:
    """Prawdziwe obliczenia SZE"""
    
    def __init__(self):
        self.last_update = datetime.now()
        self.system_data = self._load_manual_data()
        
    def _load_manual_data(self) -> Dict[str, Any]:
        """Ręczne dane zamiast Excel (na razie)"""
        return {
            # Dane z Twojego Excel - ręcznie przepisane NA RAZIE
            'energy_profiles': {
                'dzien_roboczy': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj': 'ciągłe', 'moc_wh': 50},
                    {'odbiornik': 'oczyszczalnia', 'rodzaj': 'ciągłe', 'moc_wh': 45},
                    {'odbiornik': 'Lodówki', 'rodzaj': 'ciągłe', 'moc_wh': 90},
                    {'odbiornik': 'automatyka piwnica', 'rodzaj': 'ciągłe', 'moc_wh': 15},
                    {'odbiornik': 'airfryer', 'rodzaj': 'cykliczne', 'moc_wh': 200, 'czas': '16-17'},
                    {'odbiornik': 'mikrofala', 'rodzaj': 'cykliczne', 'moc_wh': 50, 'czas': '04-05,16-17'},
                    {'odbiornik': 'ekspres', 'rodzaj': 'cykliczne', 'moc_wh': 60, 'czas': '04-05,06-07'},
                    {'odbiornik': 'czajnik', 'rodzaj': 'cykliczne', 'moc_wh': 80, 'czas': '05-06,16-17,19-20'},
                    {'odbiornik': 'zmywarka', 'rodzaj': 'cykliczne', 'moc_wh': 1300, 'czas': '00-06'},
                    {'odbiornik': 'oświetlenie', 'rodzaj': 'oświetlenie', 'moc_wh': 80, 'czas': '04:00-06:30,16:00-22:30'},
                ],
                'sobota': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj': 'ciągłe', 'moc_wh': 50},
                    {'odbiornik': 'airfryer', 'rodzaj': 'cykliczne', 'moc_wh': 300, 'czas': '19-20'},
                    {'odbiornik': 'mikrofala', 'rodzaj': 'cykliczne', 'moc_wh': 50, 'czas': '06-07,12-13'},
                ],
                'niedziela_swieto': [
                    {'odbiornik': 'Falownik – zużycie własne', 'rodzaj': 'ciągłe', 'moc_wh': 50},
                    {'odbiornik': 'airfryer', 'rodzaj': 'cykliczne', 'moc_wh': 600, 'czas': '14-15'},
                ]
            },
            
            'cwu_data': {
                'temp_ranek': 40,
                'temp_wieczor': 50,
                'temp_dowolny': 50,
                'pojemnosc_bojlera': 120,
                'moc_grzalki_1': 500,
                'moc_grzalki_2': 1000,
                'moc_grzalki_3': 2000,
                'moc_laczna_ranek': 2000,
                'moc_laczna_wieczor': 1500
            },
            
            'pv_data': {
                'moc': 2430,
                'azymut': 180,
                'kat_pochylenia': 45,
                'wspolrzedne': '51.290050, 22.818633'
            },
            
            'safety': {
                'min_soc_grid': 10,
                'min_soc_cheap_tariff': 15,
                'min_soc_island': 5,
                'cwz_z_kotla_wl': True,  # Domyślnie WŁ
                'max_grid_charge_with_pv': 30,
                'max_grid_charge_no_pv': 40
            }
        }
    
    def get_current_window(self) -> str:
        """Określa aktualne okno (uproszczone)"""
        hour = datetime.now().hour
        
        if 12 <= hour < 24:
            return "wieczorne"
        elif 0 <= hour < 6:
            return "nocne"
        else:
            return "ładowania"
    
    def get_current_tariff(self) -> str:
        """Określa taryfę G12W"""
        hour = datetime.now().hour
        weekday = datetime.now().weekday()  # 0=pon, 6=niedz
        
        # Sobota/niedziela cała doba tańsza
        if weekday >= 5:
            return "tańsza"
        
        # Dzień roboczy:
        # 22:00-06:00 tańsza
        if hour >= 22 or hour < 6:
            return "tańsza"
        
        # Sezonowe okna dnia (uproszczone)
        # TODO: Dodać logikę miesięcy
        if 13 <= hour < 15:  # 13:00-15:00 zimą
            return "tańsza"
        elif 15 <= hour < 17:  # 15:00-17:00 latem
            return "tańsza"
        
        return "droższa"
    
    def calculate_window_balance(self, window_type: str, day_type: str) -> Dict[str, Any]:
        """Oblicza bilans dla okna"""
        # To będzie pełna implementacja później
        return {
            'okno': window_type,
            'rodzaj_dnia': day_type,
            'bilans_kwh': 1.5,  # Przykładowe
            'czas_obliczenia': datetime.now().isoformat(),
            'uwagi': 'Obliczenia w trakcie implementacji'
        }
    
    def should_switch_to_grid(self, current_soc: float) -> Dict[str, Any]:
        """Czy przełączyć na Grid (logika z dokumentacji)"""
        tariff = self.get_current_tariff()
        
        decision = {
            'switch_to_grid': False,
            'charge_from_grid': False,
            'max_charge_current': 0,
            'reason': '',
            'soc': current_soc,
            'tariff': tariff
        }
        
        # Zasady z dokumentacji SZE:
        if current_soc <= 10:
            decision['switch_to_grid'] = True
            decision['charge_from_grid'] = True
            decision['max_charge_current'] = 40  # A
            decision['reason'] = 'SOC ≤ 10% - bezpieczeństwo'
        
        elif tariff == "tańsza" and current_soc <= 15:
            decision['switch_to_grid'] = True
            decision['charge_from_grid'] = True
            decision['max_charge_current'] = 40  # A
            decision['reason'] = 'SOC ≤ 15% w tańszej taryfie'
        
        return decision

# Globalna instancja
sze_logic = RealSzeLogic()
