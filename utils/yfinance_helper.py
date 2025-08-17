"""
Helper para obtener datos de yfinance con manejo de errores y caché.
"""
import yfinance as yf
from datetime import datetime, timedelta
import pandas as pd
import cachetools.func

# Cache para evitar múltiples solicitudes iguales (expira en 1 hora)
@cachetools.func.ttl_cache(maxsize=128, ttl=3600)
def obtener_datos_accion(simbolo, periodo='1y'):
    """
    Obtiene datos históricos de una acción.
    
    Args:
        simbolo (str): Símbolo de la acción (ej. 'AAPL')
        periodo (str): Período de tiempo (ej. '1y', '6mo', '1d')
    
    Returns:
        pd.DataFrame: Datos históricos
    """
    try:
        ticker = yf.Ticker(simbolo)
        datos = ticker.history(period=periodo)
        return datos
    except Exception as e:
        print(f"Error al obtener datos para {simbolo}: {e}")
        return pd.DataFrame()

def obtener_info_empresa(simbolo):
    """
    Obtiene información general de una empresa.
    
    Args:
        simbolo (str): Símbolo de la acción (ej. 'AAPL')
    
    Returns:
        dict: Información de la empresa
    """
    try:
        ticker = yf.Ticker(simbolo)
        return ticker.info
    except Exception as e:
        print(f"Error al obtener info para {simbolo}: {e}")
        return {}

def obtener_precio_actual(simbolo):
    """
    Obtiene el precio actual de una acción.
    
    Args:
        simbolo (str): Símbolo de la acción
    
    Returns:
        float: Precio actual o None si hay error
    """
    try:
        ticker = yf.Ticker(simbolo)
        datos = ticker.history(period='1d')
        if not datos.empty:
            return datos['Close'].iloc[-1]
        return None
    except Exception as e:
        print(f"Error al obtener precio actual para {simbolo}: {e}")
        return None