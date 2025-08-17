# utils/asset_loaders.py

def obtener_criptos_populares():
    """Devuelve un diccionario de las criptomonedas más populares."""
    return {
        "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "USDT-USD": "Tether",
        "BNB-USD": "Binance Coin", "SOL-USD": "Solana", "XRP-USD": "XRP",
        "DOGE-USD": "Dogecoin", "ADA-USD": "Cardano", "SHIB-USD": "Shiba Inu",
        "AVAX-USD": "Avalanche", "LINK-USD": "Chainlink", "DOT-USD": "Polkadot",
        "MATIC-USD": "Polygon", "LTC-USD": "Litecoin", "BCH-USD": "Bitcoin Cash"
    }

def obtener_materias_primas_populares():
    """Devuelve un diccionario de materias primas populares y sus tickers."""
    return {
        "GC=F": "Oro (Gold)", "SI=F": "Plata (Silver)", "PL=F": "Platino (Platinum)",
        "PA=F": "Paladio (Palladium)", "CL=F": "Petróleo Crudo (Crude Oil)",
        "NG=F": "Gas Natural (Natural Gas)", "HG=F": "Cobre (Copper)",
        "ZC=F": "Maíz (Corn)", "ZS=F": "Soja (Soybean)", "ZW=F": "Trigo (Wheat)",
        "KC=F": "Café (Coffee)", "CC=F": "Cacao (Cocoa)", "SB=F": "Azúcar (Sugar)"
    }