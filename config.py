import re

# testnet only
TESTNET_URL = "https://testnet.binancefuture.com"

SYMBOL_PATTERN = re.compile(r'^[A-Z0-9]{5,20}$')


def validate_symbol(symbol):
    if not symbol:
        raise ValueError("Symbol can't be empty")
    
    symbol = symbol.strip().upper()
    
    if not SYMBOL_PATTERN.match(symbol):
        raise ValueError(f"Bad symbol format: '{symbol}'. Use something like BTCUSDT")
    
    return symbol


def validate_side(side):
    if not side:
        raise ValueError("Side can't be empty")
    
    side = side.strip().upper()
    
    if side not in ["BUY", "SELL"]:
        raise ValueError(f"Invalid side: '{side}'. Use 'buy' or 'sell'")
    
    return side


def validate_quantity(quantity):
    try:
        if isinstance(quantity, str):
            quantity = quantity.strip()
        
        qty = float(quantity)
        
        if qty <= 0:
            raise ValueError("Quantity must be positive")
        
        if qty > 1e10:
            raise ValueError("Quantity too large")
        
        return qty
        
    except (ValueError, TypeError):
        raise ValueError(f"Bad quantity: '{quantity}'")


def validate_price(price):
    if price is None:
        raise ValueError("Price can't be None")
    
    try:
        if isinstance(price, str):
            price = price.strip()
        
        p = float(price)
        
        if p <= 0:
            raise ValueError("Price must be positive")
        
        if p > 1e10:
            raise ValueError("Price too large")
        
        return p
        
    except (ValueError, TypeError):
        raise ValueError(f"Bad price: '{price}'")


def validate_time_in_force(tif):
    if not tif:
        raise ValueError("Time in force can't be empty")
    
    tif = tif.strip().upper()
    
    if tif not in ["GTC", "IOC", "FOK"]:
        raise ValueError(f"Invalid TIF: '{tif}'. Use GTC, IOC, or FOK")
    
    return tif


def mask_api_key(key):
    # just show first/last 4 chars
    if not key or len(key) <= 8:
        return "***"
    
    return f"{key[:4]}***{key[-4:]}"
