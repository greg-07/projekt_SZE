"""
Naprawiony parser Excel dla SZE
"""
import pandas as pd
import os
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class FixedExcelParser:
    """Prosty parser Excel - tylko odczyt kluczowych danych"""
    
    def __init__(self, excel_file: str = "Dane_do_SZE.xlsx"):
        self.excel_file = excel_file
        
    def load_all_data(self) -> Dict[str, Any]:
        """Ładuje tylko najważniejsze dane"""
        if not os.path.exists(self.excel_file):
            logger.warning(f"Plik Excel nie istnieje: {self.excel_file}")
            return self._create_fallback_data()
        
        try:
            logger.info(f"Ładowanie Excela: {self.excel_file}")
            
            # Wczytaj arkusze
            xls = pd.ExcelFile(self.excel_file)
            
            data = {
                'sheets_loaded': xls.sheet_names,
                'energy_profiles': self._extract_energy_data(xls),
                'cwu_schedule': self._extract_cwu_data(xls),
                'hardware': self._extract_hardware_data(xls),
                'status': 'success',
                'file_exists': True
            }
            
            logger.info(f"Załadowano {len(xls.sheet_names)} arkuszy")
            return data
            
        except Exception as e:
            logger.error(f"Błąd Excel: {e}")
            return self._create_fallback_data()
    
    def _extract_energy_data(self, xls) -> Dict[str, Any]:
        """Wyciąga dane energetyczne"""
        # Próba wczytania pierwszego arkusza
        try:
            df = pd.read_excel(xls, sheet_name=0, nrows=50)
            return {
                'loaded': True,
                'rows': len(df),
                'columns': list(df.columns),
                'sample': df.head(3).to_dict('records') if not df.empty else []
            }
        except:
            return {'loaded': False, 'error': 'Nie udało się wczytać'}
    
    def _extract_cwu_data(self, xls) -> Dict[str, Any]:
        """Wyciąga dane CWU"""
        # Szukaj arkusza z CWU
        cwu_sheets = [s for s in xls.sheet_names if 'cwu' in s.lower() or 'harmonogram' in s.lower()]
        
        if cwu_sheets:
            try:
                df = pd.read_excel(xls, sheet_name=cwu_sheets[0], nrows=20)
                return {
                    'sheet': cwu_sheets[0],
                    'loaded': True,
                    'data': df.to_dict('records') if not df.empty else []
                }
            except:
                pass
        
        return {'loaded': False, 'default_temp': 50}
    
    def _extract_hardware_data(self, xls) -> Dict[str, Any]:
        """Wyciąga dane hardware"""
        # Twoje stałe dane z Excel
        return {
            'supla_ids': {
                'grzalka_500w': 00000,
                'grzalka_1000w': 00000,
                'grzalka_2000w': 00000,
                'termometr': 0000,
                'termometr_zapasowy': 00000
            },
            'api_keys': {
                'openweather': 'KEY',
                'pushover_user': 'KEY',
                'pushover_token': 'KEY'
            }
        }
    
    def _create_fallback_data(self) -> Dict[str, Any]:
        """Dane zastępcze"""
        return {
            'sheets_loaded': ['BRAK PLIKU EXCEL'],
            'energy_profiles': {'loaded': False, 'note': 'Umieść plik Excel w katalogu'},
            'cwu_schedule': {'loaded': False, 'default_temp': 50},
            'hardware': self._extract_hardware_data(None),
            'status': 'fallback',
            'file_exists': False
        }

# Globalna instancja
excel_parser = FixedExcelParser()
