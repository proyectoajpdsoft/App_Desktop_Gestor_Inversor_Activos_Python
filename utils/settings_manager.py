# utils/settings_manager.py

import json
import os

SETTINGS_FILE = 'settings.json'

def save_settings(data):
    """Guarda un diccionario de configuración en un fichero JSON."""
    try:
        with open(SETTINGS_FILE, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error al guardar la configuración: {e}")

def load_settings():
    """Carga la configuración desde un fichero JSON. Devuelve un diccionario vacío si no existe."""
    if not os.path.exists(SETTINGS_FILE):
        return {}
    try:
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"Error al cargar la configuración: {e}")
        return {}