"""
Input Validation for Trading Bot
Validates symbols, quantities, prices, and other trading parameters
"""

import re
from decimal import Decimal, InvalidOperation
from utils.logger import logger

class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass

class Validator:
    """Validates trading inputs before API calls"""
    
    # Valid trading sides
    VALID_SIDES = ['BUY', 'SELL']
    
    # Valid order types
    VALID_ORDER_TYPES = [
        'MARKET', 'LIMIT', 'STOP', 'STOP_MARKET', 
        'TAKE_PROFIT', 'TAKE_PROFIT_MARKET', 'STOP_LIMIT'
    ]
    
    # Valid time in force options
    VALID_TIME_IN_FORCE = ['GTC', 'IOC', 'FOK', 'GTX']
    
    @staticmethod
    def validate_symbol(symbol):
        """
        Validate trading symbol format
        Args:
            symbol: Trading pair symbol (e.g., BTCUSDT)
        Returns:
            str: Uppercase symbol
        Raises:
            ValidationError: If symbol format is invalid
        """
        if not symbol or not isinstance(symbol, str):
            raise ValidationError("Symbol must be a non-empty string")
        
        symbol = symbol.upper().strip()
        
        # Check if symbol ends with USDT (for USDT-M futures)
        if not symbol.endswith('USDT'):
            raise ValidationError(
                f"Invalid symbol '{symbol}'. Must be a USDT-M futures symbol (e.g., BTCUSDT)"
            )
        
        # Check symbol format (alphanumeric only)
        if not re.match(r'^[A-Z0-9]+USDT$', symbol):
            raise ValidationError(
                f"Invalid symbol format '{symbol}'. Use format like BTCUSDT, ETHUSDT"
            )
        
        logger.debug(f"Symbol validated: {symbol}")
        return symbol
    
    @staticmethod
    def validate_side(side):
        """
        Validate order side
        Args:
            side: Order side (BUY or SELL)
        Returns:
            str: Uppercase side
        Raises:
            ValidationError: If side is invalid
        """
        if not side or not isinstance(side, str):
            raise ValidationError("Side must be a non-empty string")
        
        side = side.upper().strip()
        
        if side not in Validator.VALID_SIDES:
            raise ValidationError(
                f"Invalid side '{side}'. Must be one of: {', '.join(Validator.VALID_SIDES)}"
            )
        
        logger.debug(f"Side validated: {side}")
        return side
    
    @staticmethod
    def validate_quantity(quantity, min_qty=0.0):
        """
        Validate order quantity
        Args:
            quantity: Order quantity
            min_qty: Minimum allowed quantity
        Returns:
            float: Validated quantity
        Raises:
            ValidationError: If quantity is invalid
        """
        try:
            qty = float(quantity)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid quantity '{quantity}'. Must be a number")
        
        if qty <= 0:
            raise ValidationError(f"Quantity must be greater than 0, got {qty}")
        
        if qty < min_qty:
            raise ValidationError(
                f"Quantity {qty} is below minimum {min_qty}"
            )
        
        logger.debug(f"Quantity validated: {qty}")
        return qty
    
    @staticmethod
    def validate_price(price, allow_none=False):
        """
        Validate price
        Args:
            price: Order price
            allow_none: Whether None is acceptable
        Returns:
            float: Validated price or None
        Raises:
            ValidationError: If price is invalid
        """
        if price is None:
            if allow_none:
                return None
            raise ValidationError("Price cannot be None")
        
        try:
            p = float(price)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid price '{price}'. Must be a number")
        
        if p <= 0:
            raise ValidationError(f"Price must be greater than 0, got {p}")
        
        logger.debug(f"Price validated: {p}")
        return p
    
    @staticmethod
    def validate_order_type(order_type):
        """
        Validate order type
        Args:
            order_type: Type of order
        Returns:
            str: Uppercase order type
        Raises:
            ValidationError: If order type is invalid
        """
        if not order_type or not isinstance(order_type, str):
            raise ValidationError("Order type must be a non-empty string")
        
        order_type = order_type.upper().strip()
        
        if order_type not in Validator.VALID_ORDER_TYPES:
            raise ValidationError(
                f"Invalid order type '{order_type}'. Must be one of: "
                f"{', '.join(Validator.VALID_ORDER_TYPES)}"
            )
        
        logger.debug(f"Order type validated: {order_type}")
        return order_type
    
    # What is time in force?
    # Time in force specifies how long an order will remain active before it expires.
    # GTC (Good Till Cancelled) - Order remains active until cancelled
    # IOC (Immediate or Cancel) - Order must be filled immediately or cancelled
    # FOK (Fill or Kill) - Order must be filled completely or cancelled
    @staticmethod
    def validate_time_in_force(time_in_force):
        """
        Validate time in force parameter
        Args:
            time_in_force: Time in force option
        Returns:
            str: Uppercase time in force
        Raises:
            ValidationError: If time in force is invalid
        """
        if not time_in_force:
            return 'GTC'  # Default
        
        tif = time_in_force.upper().strip()
        
        if tif not in Validator.VALID_TIME_IN_FORCE:
            raise ValidationError(
                f"Invalid time in force '{tif}'. Must be one of: "
                f"{', '.join(Validator.VALID_TIME_IN_FORCE)}"
            )
        
        logger.debug(f"Time in force validated: {tif}")
        return tif
    
    @staticmethod
    def validate_leverage(leverage):
        """
        Validate leverage value
        Args:
            leverage: Leverage multiplier
        Returns:
            int: Validated leverage
        Raises:
            ValidationError: If leverage is invalid
        """
        try:
            lev = int(leverage)
        except (ValueError, TypeError):
            raise ValidationError(f"Invalid leverage '{leverage}'. Must be an integer")
        
        if lev < 1 or lev > 125:
            raise ValidationError(
                f"Leverage must be between 1 and 125, got {lev}"
            )
        
        logger.debug(f"Leverage validated: {lev}")
        return lev
    
    @staticmethod
    def validate_percentage(percentage, min_val=0, max_val=100):
        """
        Validate percentage value
        Args:
            percentage: Percentage value
            min_val: Minimum allowed percentage
            max_val: Maximum allowed percentage
        Returns:
            float: Validated percentage
        Raises:
            ValidationError: If percentage is invalid
        """
        try:
            pct = float(percentage)
        except (ValueError, TypeError):
            raise ValidationError(
                f"Invalid percentage '{percentage}'. Must be a number"
            )
        
        if pct < min_val or pct > max_val:
            raise ValidationError(
                f"Percentage must be between {min_val} and {max_val}, got {pct}"
            )
        
        logger.debug(f"Percentage validated: {pct}")
        return pct
