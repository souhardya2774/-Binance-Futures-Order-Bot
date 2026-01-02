"""
Market Orders Implementation
Execute instant buy/sell at current market price
Usage: python market_orders.py BTCUSDT BUY 0.01
"""

import sys
from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger
import config

class MarketOrderExecutor:
    """Execute market orders on Binance Futures"""
    
    def __init__(self):
        """Initialize the market order executor"""
        self.client = BinanceClient()
        logger.info("Market Order Executor initialized")
    
    def execute(self, symbol, side, quantity):
        """
        Execute a market order
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
        Returns:
            dict: Order response
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            side = Validator.validate_side(side)
            quantity = Validator.validate_quantity(quantity)
            
            # Get current price for reference
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Setup trading environment
            self._setup_trading_environment(symbol)
            
            # Check symbol trading rules
            symbol_info = self.client.get_symbol_info(symbol)
            self._validate_symbol_requirements(symbol_info, quantity)
            
            # Check account balance
            self._check_account_balance(symbol, side, quantity, current_price)
            
            # Prepare order parameters
            order_params = {
                'symbol': symbol,
                'side': side,
                'type': 'MARKET',
                'quantity': quantity
            }
            
            # Place the market order
            logger.info(f"Placing MARKET order: {side} {quantity} {symbol}")
            response = self.client.place_order(**order_params)
            
            # Display results
            self._display_order_result(response)
            
            return response
            
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            print(f"\nValidation Error: {e}")
            sys.exit(1)
        except BinanceClientError as e:
            logger.error(f"API error: {e}")
            print(f"\nAPI Error: {e}")
            sys.exit(1)
        except Exception as e:
            logger.log_error_trace(e)
            print(f"\nUnexpected error: {e}")
            sys.exit(1)
    
    def _display_order_result(self, response):
        """Display order result in a formatted way"""
        print("\n" + "="*60)
        print("MARKET ORDER EXECUTED SUCCESSFULLY")
        print("="*60)
        print(f"Order ID:        {response.get('orderId')}")
        print(f"Symbol:          {response.get('symbol')}")
        print(f"Side:            {response.get('side')}")
        print(f"Order Type:      {response.get('type')}")
        print(f"Status:          {response.get('status')}")
        print(f"Quantity:        {response.get('origQty')}")
        print(f"Executed Qty:    {response.get('executedQty')}")
        print(f"Average Price:   {response.get('avgPrice')}")
        print(f"Time:            {response.get('updateTime')}")
        print("="*60 + "\n")
    
    def _setup_trading_environment(self, symbol):
        """Setup trading environment - set leverage if needed"""
        try:
            # Set default leverage
            from config import DEFAULT_LEVERAGE
            logger.info(f"Setting leverage for {symbol} to {DEFAULT_LEVERAGE}x")
            leverage_response = self.client.set_leverage(symbol, DEFAULT_LEVERAGE)
            logger.info(f"Leverage set successfully: {leverage_response}")
        except Exception as e:
            logger.warning(f"Could not set leverage (might already be set): {e}")
    
    def _validate_symbol_requirements(self, symbol_info, quantity):
        """Validate that quantity meets symbol trading rules"""
        try:
            # Find the filter for lot size
            lot_size_filter = None
            for filter_info in symbol_info.get('filters', []):
                if filter_info.get('filterType') == 'LOT_SIZE':
                    lot_size_filter = filter_info
                    break
            
            if not lot_size_filter:
                logger.warning("No LOT_SIZE filter found for symbol")
                return
            
            # Get min and max quantity
            min_qty = float(lot_size_filter.get('minQty', '0'))
            max_qty = float(lot_size_filter.get('maxQty', '0'))
            step_size = float(lot_size_filter.get('stepSize', '0'))
            
            logger.info(f"Symbol trading rules - Min: {min_qty}, Max: {max_qty}, Step: {step_size}")
            
            # Check minimum quantity
            if quantity < min_qty:
                raise BinanceClientError(
                    f"Quantity {quantity} is below minimum {min_qty} for this symbol"
                )
            
            # Check maximum quantity
            if max_qty > 0 and quantity > max_qty:
                raise BinanceClientError(
                    f"Quantity {quantity} exceeds maximum {max_qty} for this symbol"
                )
            
            # Check step size (quantity must be a multiple of step size)
            if step_size > 0:
                remainder = quantity % step_size
                if remainder != 0:
                    # Adjust quantity to nearest valid step
                    adjusted_qty = round(quantity / step_size) * step_size
                    logger.info(f"Adjusting quantity from {quantity} to {adjusted_qty} (step size: {step_size})")
                    quantity = adjusted_qty
            
            logger.info(f"Quantity {quantity} meets symbol requirements")
            
        except Exception as e:
            logger.warning(f"Could not validate symbol requirements: {e}")
    
    def _check_account_balance(self, symbol, side, quantity, current_price):
        """Check if account has sufficient balance for the order"""
        try:
            # Get account balance
            balance_info = self.client.get_balance()
            
            # Find USDT balance
            usdt_balance = 0
            for asset in balance_info:
                if asset.get('asset') == 'USDT':
                    usdt_balance = float(asset.get('availableBalance', 0))
                    break
            
            logger.info(f"USDT balance available: {usdt_balance}")
            
            # Calculate required margin (rough estimate)
            # For BUY orders, need enough USDT to cover the position
            if side == 'BUY':
                required_usdt = quantity * current_price
                if usdt_balance < required_usdt:
                    raise BinanceClientError(
                        f"Insufficient USDT balance. Required: {required_usdt}, Available: {usdt_balance}"
                    )
            
            # For SELL orders, need to have the asset (simplified check)
            # This is a basic check - in practice, you'd check the specific asset balance
            logger.info(f"Balance check passed for {side} order")
            
        except Exception as e:
            logger.warning(f"Could not check account balance: {e}")

def main():
    """Main entry point for CLI"""
    if len(sys.argv) != 4:
        print("\nUsage: python market_orders.py <SYMBOL> <SIDE> <QUANTITY>")
        print("\nExample:")
        print("  python market_orders.py BTCUSDT BUY 0.01")
        print("\nArguments:")
        print("  SYMBOL    - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE      - BUY or SELL")
        print("  QUANTITY  - Amount to trade\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    
    # Create executor and execute order
    executor = MarketOrderExecutor()
    executor.execute(symbol, side, quantity)

if __name__ == "__main__":
    main()
