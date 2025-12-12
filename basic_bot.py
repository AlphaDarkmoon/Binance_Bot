import hashlib
import hmac
import time
from datetime import datetime
from urllib.parse import urlencode
import requests

from config import TESTNET_URL, validate_symbol, validate_side, validate_quantity, validate_price, validate_time_in_force, mask_api_key
from logger_setup import get_logger, gen_correlation_id

logger = get_logger(__name__)

# try importing binance lib, fall back to REST if not available
try:
    from binance.client import Client
    from binance.exceptions import BinanceAPIException, BinanceRequestException
    HAS_BINANCE_LIB = True
    logger.info("Found python-binance, using it")
except ImportError:
    try:
        from binance import Client
        from binance.exceptions import BinanceAPIException, BinanceRequestException
        HAS_BINANCE_LIB = True
    except ImportError:
        logger.warning("python-binance not installed, using REST fallback")
        HAS_BINANCE_LIB = False
        class BinanceAPIException(Exception):
            pass
        class BinanceRequestException(Exception):
            pass


class BasicBot:
    def __init__(self, api_key, api_secret, testnet=True):
        if not api_key or not api_secret:
            raise ValueError("Need API key and secret")
        
        if not testnet:
            raise ValueError("Only testnet supported for safety")
        
        self.api_key = api_key
        self.api_secret = api_secret
        self.testnet = testnet
        self.base_url = TESTNET_URL
        self.client = None
        
        logger.info(f"Init bot (testnet, key={mask_api_key(api_key)})")
        
        # init binance client if lib is available
        if HAS_BINANCE_LIB:
            try:
                self.client = Client(api_key, api_secret, testnet=testnet)
                if testnet:
                    self.client.FUTURES_URL = TESTNET_URL
                logger.info("Binance client ready")
            except Exception as e:
                logger.warning(f"Can't init binance client: {e}, using REST")
                self.client = None
        
        # quick connection test
        try:
            self._ping()
        except Exception as e:
            logger.error(f"Connection failed: {e}")
            raise
    
    def _ping(self):
        try:
            if self.client:
                self.client.futures_ping()
                logger.info("Connected (binance lib)")
            else:
                # REST ping
                r = requests.get(f"{self.base_url}/fapi/v1/ping", timeout=10)
                r.raise_for_status()
                logger.info("Connected (REST)")
        except Exception as e:
            raise Exception(f"Can't reach Binance API: {e}")
    
    def _sign(self, params):
        # HMAC SHA256 signature
        query = urlencode(params)
        sig = hmac.new(
            self.api_secret.encode('utf-8'),
            query.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return sig
    
    def _request(self, method, endpoint, params=None, retries=3):
        url = f"{self.base_url}{endpoint}"
        headers = {"X-MBX-APIKEY": self.api_key}
        
        if params is None:
            params = {}
        
        params['timestamp'] = int(time.time() * 1000)
        params['signature'] = self._sign(params)
        
        for i in range(retries):
            try:
                logger.debug(f"{method} {endpoint} (try {i+1}/{retries})")
                
                if method.upper() == "POST":
                    resp = requests.post(url, headers=headers, params=params, timeout=10)
                else:
                    resp = requests.get(url, headers=headers, params=params, timeout=10)
                
                resp.raise_for_status()
                return resp.json()
                
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
                wait = 0.5 * (3 ** i)  # backoff: 0.5s, 1.5s, 4.5s
                logger.warning(f"Network issue (try {i+1}): {e}, waiting {wait}s")
                if i < retries - 1:
                    time.sleep(wait)
                else:
                    raise Exception(f"Network failed after {retries} tries: {e}")
                    
            except requests.exceptions.HTTPError as e:
                # don't retry on http errors
                try:
                    err_data = resp.json()
                    msg = err_data.get('msg', str(e))
                    code = err_data.get('code', '?')
                    raise Exception(f"Binance error [{code}]: {msg}")
                except ValueError:
                    raise Exception(f"HTTP error: {e}")
    
    def _normalize_response(self, raw, order_type):
        # convert raw response to consistent format
        return {
            "order_id": raw.get("orderId"),
            "symbol": raw.get("symbol"),
            "side": raw.get("side"),
            "type": raw.get("type", order_type),
            "status": raw.get("status"),
            "price": raw.get("price"),
            "quantity": raw.get("origQty"),
            "filled_qty": raw.get("executedQty"),
            "avg_price": raw.get("avgPrice"),
            "timestamp": datetime.fromtimestamp(
                raw.get("updateTime", raw.get("transactTime", 0)) / 1000
            ).isoformat() if raw.get("updateTime") or raw.get("transactTime") else None,
            "raw_response": raw
        }
    
    def _fake_response(self, symbol, side, order_type, quantity, price=None):
        # for testing without hitting API
        ts = int(time.time() * 1000)
        fake_price = price if price else 50000.0
        
        return {
            "orderId": 999999999,
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "status": "FILLED",
            "price": str(price) if price else "0",
            "origQty": str(quantity),
            "executedQty": str(quantity),
            "avgPrice": str(fake_price),
            "updateTime": ts,
            "transactTime": ts,
        }
    
    def place_market_order(self, symbol, side, quantity, correlation_id=None, simulate_fill=False):
        if not correlation_id:
            correlation_id = gen_correlation_id()
        
        # validate
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        
        logger.info(f"[{correlation_id}] Market order: {symbol} {side} {quantity}")
        
        # simulate if requested
        if simulate_fill:
            logger.info(f"[{correlation_id}] Simulating fill")
            raw = self._fake_response(symbol, side, "MARKET", quantity)
            logger.debug(f"[{correlation_id}] Fake response: {raw}")
            return self._normalize_response(raw, "MARKET")
        
        try:
            # place order
            if self.client:
                logger.debug(f"[{correlation_id}] Using binance lib")
                raw = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type="MARKET",
                    quantity=quantity
                )
            else:
                logger.debug(f"[{correlation_id}] Using REST")
                params = {
                    "symbol": symbol,
                    "side": side,
                    "type": "MARKET",
                    "quantity": quantity
                }
                raw = self._request("POST", "/fapi/v1/order", params)
            
            logger.info(f"[{correlation_id}] Order placed, id={raw.get('orderId')}")
            logger.debug(f"[{correlation_id}] Response: {raw}")
            
            return self._normalize_response(raw, "MARKET")
            
        except BinanceAPIException as e:
            logger.error(f"[{correlation_id}] Binance error: {e}")
            raise Exception(f"Binance API error: {e}")
        except BinanceRequestException as e:
            logger.error(f"[{correlation_id}] Request error: {e}")
            raise Exception(f"Binance request error: {e}")
        except Exception as e:
            logger.error(f"[{correlation_id}] Error: {e}", exc_info=True)
            raise
    
    def place_limit_order(self, symbol, side, quantity, price, time_in_force="GTC", 
                         correlation_id=None, simulate_fill=False):
        if not correlation_id:
            correlation_id = gen_correlation_id()
        
        # validate
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        quantity = validate_quantity(quantity)
        price = validate_price(price)
        time_in_force = validate_time_in_force(time_in_force)
        
        logger.info(f"[{correlation_id}] Limit order: {symbol} {side} {quantity} @ {price} ({time_in_force})")
        
        # simulate if requested
        if simulate_fill:
            logger.info(f"[{correlation_id}] Simulating fill")
            raw = self._fake_response(symbol, side, "LIMIT", quantity, price)
            logger.debug(f"[{correlation_id}] Fake response: {raw}")
            return self._normalize_response(raw, "LIMIT")
        
        try:
            # place order
            if self.client:
                logger.debug(f"[{correlation_id}] Using binance lib")
                raw = self.client.futures_create_order(
                    symbol=symbol,
                    side=side,
                    type="LIMIT",
                    quantity=quantity,
                    price=price,
                    timeInForce=time_in_force
                )
            else:
                logger.debug(f"[{correlation_id}] Using REST")
                params = {
                    "symbol": symbol,
                    "side": side,
                    "type": "LIMIT",
                    "quantity": quantity,
                    "price": price,
                    "timeInForce": time_in_force
                }
                raw = self._request("POST", "/fapi/v1/order", params)
            
            logger.info(f"[{correlation_id}] Order placed, id={raw.get('orderId')}")
            logger.debug(f"[{correlation_id}] Response: {raw}")
            
            return self._normalize_response(raw, "LIMIT")
            
        except BinanceAPIException as e:
            logger.error(f"[{correlation_id}] Binance error: {e}")
            raise Exception(f"Binance API error: {e}")
        except BinanceRequestException as e:
            logger.error(f"[{correlation_id}] Request error: {e}")
            raise Exception(f"Binance request error: {e}")
        except Exception as e:
            logger.error(f"[{correlation_id}] Error: {e}", exc_info=True)
            raise
