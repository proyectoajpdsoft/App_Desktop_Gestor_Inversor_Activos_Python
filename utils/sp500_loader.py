# utils/sp500_loader.py (Completo y Corregido)

import pandas as pd
import yfinance as yf

def obtener_empresas_sp500():
    """Obtiene las empresas actuales del S&P500 desde Wikipedia."""
    try:
        url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'
        sp500 = pd.read_html(url)[0]
        sp500['Symbol'] = sp500['Symbol'].str.replace('.', '-', regex=False)
        return dict(zip(sp500['Symbol'], sp500['Security']))
    except Exception as e:
        print(f"Error al obtener S&P500: {e}"); return None

def verificar_simbolos_con_sector(empresas, progress_bar=None, status_label=None):
    """
    Verifica los símbolos usando yfinance y obtiene el sector,
    actualizando una barra de progreso y una etiqueta de estado en la UI.
    """
    validas = {}
    simbolos_lista = list(empresas.keys())
    total = len(simbolos_lista)
    
    if progress_bar:
        progress_bar.config(maximum=total, value=0)

    # Usar yfinance.Tickers es más eficiente para manejar múltiples símbolos
    tickers = yf.Tickers(simbolos_lista)
    
    for i, simbolo in enumerate(tickers.tickers):
        if progress_bar and status_label:
            status_label.config(text=f"Procesando: {simbolo} ({i+1}/{total})")
            progress_bar.step(1)
            progress_bar.update_idletasks() # ¡Crucial para forzar el redibujado!

        try:
            info = tickers.tickers[simbolo].info
            if info and info.get('longName'):
                nombre_original = empresas.get(simbolo, 'N/A')
                sector = info.get('sector', 'N/A')
                validas[simbolo] = {'nombre': nombre_original, 'sector': sector}
            else:
                print(f"Símbolo omitido (info no válida): {simbolo}")

        except Exception:
            print(f"Error procesando el símbolo {simbolo}, será omitido.")
            continue
            
    if status_label:
        status_label.config(text="Proceso completado.")
        
    return validas