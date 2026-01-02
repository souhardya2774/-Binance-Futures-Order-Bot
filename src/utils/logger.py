"""
Structured Logging System for Binance Futures Bot
Logs all API calls, order placements, errors, and executions
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
import config

class BotLogger:
    """Singleton logger for the trading bot"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(BotLogger, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._initialized = True
        self.logger = logging.getLogger('BinanceBot')
        self.logger.setLevel(getattr(logging, config.LOG_LEVEL))
        
        # File handler
        file_handler = logging.FileHandler(config.LOG_FILE)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(config.LOG_FORMAT)
        file_handler.setFormatter(file_formatter)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def info(self, message, **kwargs):
        """Log info level message"""
        msg = self._format_message(message, **kwargs)
        self.logger.info(msg)
    
    def debug(self, message, **kwargs):
        """Log debug level message"""
        msg = self._format_message(message, **kwargs)
        self.logger.debug(msg)
    
    def warning(self, message, **kwargs):
        """Log warning level message"""
        msg = self._format_message(message, **kwargs)
        self.logger.warning(msg)
    
    def error(self, message, **kwargs):
        """Log error level message"""
        msg = self._format_message(message, **kwargs)
        self.logger.error(msg)
    
    def critical(self, message, **kwargs):
        """Log critical level message"""
        msg = self._format_message(message, **kwargs)
        self.logger.critical(msg)
    
    def log_order(self, order_type, symbol, side, quantity, price=None, **kwargs):
        """Log order placement with structured format"""
        order_info = {
            'type': order_type,
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': price,
            **kwargs
        }
        msg = f"ORDER PLACED - {self._dict_to_str(order_info)}"
        self.logger.info(msg)
    
    def log_execution(self, symbol, side, quantity, price, order_id):
        """Log order execution"""
        msg = (f"ORDER EXECUTED - Symbol: {symbol}, Side: {side}, "
               f"Quantity: {quantity}, Price: {price}, OrderID: {order_id}")
        self.logger.info(msg)
    
    def log_api_call(self, endpoint, method, params=None):
        """Log API call details"""
        msg = f"API CALL - Method: {method}, Endpoint: {endpoint}"
        if params:
            msg += f", Params: {self._dict_to_str(params)}"
        self.logger.debug(msg)
    
    def log_error_trace(self, error, context=None):
        """Log error with full trace"""
        msg = f"ERROR - {type(error).__name__}: {str(error)}"
        if context:
            msg += f" | Context: {self._dict_to_str(context)}"
        self.logger.error(msg, exc_info=True)
    
    def _format_message(self, message, **kwargs):
        """Format message with additional context"""
        if kwargs:
            return f"{message} | {self._dict_to_str(kwargs)}"
        return message
    
    def _dict_to_str(self, d):
        """Convert dict to readable string"""
        return ', '.join([f"{k}={v}" for k, v in d.items()])

# Singleton instance
logger = BotLogger()
