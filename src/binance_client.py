"""
Binance Futures API Client
Handles authentication, requests, and error handling
"""

import time
import hmac
import hashlib
import requests
from urllib.parse import urlencode
import config
from utils.logger import logger
from utils.validator import Validator, ValidationError


class BinanceClientError(Exception):
    """Custom exception for Binance API errors"""
    pass

class BinanceClient:
    """Client for interacting with Binance Futures API"""
    
    def __init__(self):
        """Initialize the Binance client"""
        config.validate_credentials()
        self.api_key = config.API_KEY
        self.api_secret = config.API_SECRET
        self.base_url = config.get_api_url()
        self.session = requests.Session()
        self.session.headers.update({
            'X-MBX-APIKEY': self.api_key,
            'Content-Type': 'application/x-www-form-urlencoded'
        })
        self.time_offset = 0  # Will be set when we sync time
        logger.info(f"Binance client initialized (Testnet: {config.USE_TESTNET})")
    
    def _generate_signature(self, params):
        """Generate HMAC SHA256 signature for authenticated requests"""
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            query_string.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _get_timestamp(self):
        """Get current timestamp in milliseconds with server time sync"""
        # If we haven't synced time yet, do it now
        if self.time_offset == 0:
            self._sync_time_with_server()
        
        # Return adjusted timestamp
        return int(time.time() * 1000) + self.time_offset
    
    def _sync_time_with_server(self):
        """Sync client time with Binance server time"""
        try:
            logger.info("Syncing time with Binance server...")
            
            # Get server time (this endpoint doesn't require authentication)
            response = self.session.get(f"{self.base_url}/fapi/v1/time")
            response.raise_for_status()
            server_time_data = response.json()
            
            server_time = server_time_data['serverTime']
            local_time = int(time.time() * 1000)
            
            # Calculate offset (positive means server is ahead)
            self.time_offset = server_time - local_time
            
            logger.info(f"Time sync completed. Server time: {server_time}, Local time: {local_time}")
            logger.info(f"Time offset applied: {self.time_offset}ms")
            
        except Exception as e:
            logger.warning(f"Could not sync time with server: {e}")
            logger.warning("Using local time without offset")
            self.time_offset = 0
    
    def _request(self, method, endpoint, params=None, signed=False):
        """
        Make HTTP request to Binance API
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint
            params: Request parameters
            signed: Whether request requires signature
        Returns:
            dict: API response
        Raises:
            BinanceClientError: If API returns error
        """
        params = params or {}
        
        if signed:
            params['timestamp'] = self._get_timestamp()
            params['signature'] = self._generate_signature(params)
        
        url = f"{self.base_url}{endpoint}"
        
        logger.log_api_call(endpoint, method, params if not signed else {k: v for k, v in params.items() if k != 'signature'})
        
        try:
            if method == 'GET':
                response = self.session.get(url, params=params, timeout=10)
            elif method == 'POST':
                response = self.session.post(url, params=params, timeout=10)
            elif method == 'DELETE':
                response = self.session.delete(url, params=params, timeout=10)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Check for HTTP errors
            response.raise_for_status()
            
            data = response.json()
            
            # Check for API errors
            if isinstance(data, dict) and 'code' in data and data['code'] != 0:
                error_msg = data.get('msg', 'Unknown error')
                logger.error(f"API Error: {error_msg}", code=data['code'])
                raise BinanceClientError(f"API Error {data['code']}: {error_msg}")
            
            return data
            
        except requests.exceptions.Timeout:
            logger.error("Request timeout")
            raise BinanceClientError("Request timeout. Please try again.")
        except requests.exceptions.ConnectionError:
            logger.error("Connection error")
            raise BinanceClientError("Connection error. Check your internet connection.")
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error: {e}")
            
            # Try to get detailed error information from response
            try:
                if hasattr(e, 'response') and e.response is not None:
                    error_data = e.response.json()
                    if isinstance(error_data, dict):
                        error_code = error_data.get('code', 'Unknown')
                        error_msg = error_data.get('msg', 'Unknown error')
                        logger.error(f"API Error Code: {error_code}")
                        logger.error(f"API Error Message: {error_msg}")
                        raise BinanceClientError(f"API Error {error_code}: {error_msg}")
            except:
                # If we can't parse the error response, use the original error
                pass
            
            raise BinanceClientError(f"HTTP error: {e}")
        except Exception as e:
            logger.log_error_trace(e, {'endpoint': endpoint, 'method': method})
            raise BinanceClientError(f"Unexpected error: {str(e)}")
    
    def get_account_info(self):
        """Get futures account information"""
        return self._request('GET', '/fapi/v2/account', signed=True)
    
    def get_balance(self):
        """Get account balance"""
        account = self.get_account_info()
        if not isinstance(account, dict) or 'assets' not in account:
            logger.error("Unexpected account info structure")
            raise BinanceClientError("Invalid account information received")
        return account.get('assets', [])
    
    def get_position_info(self, symbol=None):
        """
        Get position information
        Args:
            symbol: Trading symbol (optional)
        Returns:
            list: Position information
        """
        params = {}
        if symbol:
            params['symbol'] = symbol
        return self._request('GET', '/fapi/v2/positionRisk', params=params, signed=True)
    
    def get_symbol_info(self, symbol):
        """
        Get trading rules for a symbol
        Args:
            symbol: Trading symbol
        Returns:
            dict: Symbol information
        """
        exchange_info = self._request('GET', '/fapi/v1/exchangeInfo')
        for s in exchange_info.get('symbols', []):
            if s['symbol'] == symbol:
                return s
        raise BinanceClientError(f"Symbol {symbol} not found")
    
    def get_ticker_price(self, symbol):
        """
        Get current market price for a symbol
        Args:
            symbol: Trading symbol
        Returns:
            float: Current price
        """
        params = {'symbol': symbol}
        ticker = self._request('GET', '/fapi/v1/ticker/price', params=params)
        
        if not isinstance(ticker, dict) or 'price' not in ticker:
            logger.error(f"Unexpected ticker data structure: {ticker}")
            raise BinanceClientError("Invalid ticker price data received")
        
        try:
            return float(ticker['price'])
        except (ValueError, TypeError) as e:
            logger.error(f"Failed to convert price to float: {ticker['price']}")
            raise BinanceClientError(f"Invalid price format: {ticker['price']}")
    
    def set_leverage(self, symbol, leverage):
        """
        Set leverage for a symbol
        Args:
            symbol: Trading symbol
            leverage: Leverage multiplier (1-125)
        Returns:
            dict: API response
        """
        params = {
            'symbol': symbol,
            'leverage': leverage
        }
        logger.info(f"Setting leverage for {symbol} to {leverage}x")
        return self._request('POST', '/fapi/v1/leverage', params=params, signed=True)
    
    def place_order(self, **kwargs):
        """
        Place an order on Binance Futures
        Args:
            **kwargs: Order parameters
        Returns:
            dict: Order response
        """
        # Basic input validation
        required_params = ['symbol', 'side', 'type', 'quantity']
        for param in required_params:
            if param not in kwargs:
                raise BinanceClientError(f"Missing required parameter: {param}")
        
        # Validate symbol format
        symbol = str(kwargs['symbol']).upper().strip()
        if not symbol.endswith('USDT'):
            raise BinanceClientError(f"Invalid symbol format: {symbol}. Must be a USDT-M futures symbol")
        
        # Validate side
        side = str(kwargs['side']).upper().strip()
        if side not in ['BUY', 'SELL']:
            raise BinanceClientError(f"Invalid side: {side}. Must be BUY or SELL")
        
        # Validate order type
        order_type = str(kwargs['type']).upper().strip()
        valid_types = ['MARKET', 'LIMIT', 'STOP', 'STOP_MARKET', 'TAKE_PROFIT', 'TAKE_PROFIT_MARKET']
        if order_type not in valid_types:
            raise BinanceClientError(f"Invalid order type: {order_type}. Must be one of: {', '.join(valid_types)}")
        
        # Validate quantity
        try:
            quantity = float(kwargs['quantity'])
            if quantity <= 0:
                raise BinanceClientError("Quantity must be greater than 0")
        except (ValueError, TypeError):
            raise BinanceClientError(f"Invalid quantity: {kwargs['quantity']}")
        
        logger.log_order(
            order_type=kwargs.get('type'),
            symbol=kwargs.get('symbol'),
            side=kwargs.get('side'),
            quantity=kwargs.get('quantity'),
            price=kwargs.get('price')
        )
        
        response = self._request('POST', '/fapi/v1/order', params=kwargs, signed=True)
        
        if response.get('status') == 'FILLED':
            logger.log_execution(
                symbol=response.get('symbol'),
                side=response.get('side'),
                quantity=response.get('executedQty'),
                price=response.get('avgPrice'),
                order_id=response.get('orderId')
            )
        
        return response
    
    def cancel_order(self, symbol, order_id):
        """
        Cancel an existing order
        Args:
            symbol: Trading symbol
            order_id: Order ID to cancel
        Returns:
            dict: Cancellation response
        """
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        logger.info(f"Cancelling order {order_id} for {symbol}")
        return self._request('DELETE', '/fapi/v1/order', params=params, signed=True)
    
    def get_order_status(self, symbol, order_id):
        """
        Get status of an order
        Args:
            symbol: Trading symbol
            order_id: Order ID
        Returns:
            dict: Order status
        """
        params = {
            'symbol': symbol,
            'orderId': order_id
        }
        return self._request('GET', '/fapi/v1/order', params=params, signed=True)
    
    def get_open_orders(self, symbol=None):
        """
        Get all open orders
        Args:
            symbol: Trading symbol (optional)
        Returns:
            list: Open orders
        """
        params = {}
        if symbol:
            params['symbol'] = symbol
        return self._request('GET', '/fapi/v1/openOrders', params=params, signed=True)
    
    def cancel_all_orders(self, symbol):
        """
        Cancel all open orders for a symbol
        Args:
            symbol: Trading symbol
        Returns:
            dict: Cancellation response
        """
        params = {'symbol': symbol}
        logger.info(f"Cancelling all orders for {symbol}")
        return self._request('DELETE', '/fapi/v1/allOpenOrders', params=params, signed=True)
