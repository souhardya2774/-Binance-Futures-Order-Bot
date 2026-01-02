"""
Stop-Limit Orders Implementation
Trigger a limit order when stop price is hit
Usage: python advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger

class StopLimitOrderExecutor:
    """Execute stop-limit orders on Binance Futures"""
    
    def __init__(self):
        """Initialize the stop-limit order executor"""
        self.client = BinanceClient()
        logger.info("Stop-Limit Order Executor initialized")
    
    def execute(self, symbol, side, quantity, stop_price, limit_price, time_in_force='GTC'):
        """
        Execute a stop-limit order
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            stop_price: Stop price that triggers the order
            limit_price: Limit price once triggered
            time_in_force: GTC, IOC, FOK, GTX
        Returns:
            dict: Order response
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            side = Validator.validate_side(side)
            quantity = Validator.validate_quantity(quantity)
            stop_price = Validator.validate_price(stop_price)
            limit_price = Validator.validate_price(limit_price)
            time_in_force = Validator.validate_time_in_force(time_in_force)
            
            # Get current price for reference
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Validate stop-limit configuration
            self._validate_stop_limit_config(side, stop_price, limit_price, current_price)
            
            # Prepare order parameters
            order_params = {
                'symbol': symbol,
                'side': side,
                'type': 'STOP',
                'quantity': quantity,
                'price': limit_price,
                'stopPrice': stop_price,
                'timeInForce': time_in_force
            }
            
            # Place the stop-limit order
            logger.info(
                f"Placing STOP-LIMIT order: {side} {quantity} {symbol} "
                f"@ Stop: {stop_price}, Limit: {limit_price} (Current: {current_price})"
            )
            response = self.client.place_order(**order_params)
            
            # Display results
            self._display_order_result(response, current_price)
            
            return response
            
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            print(f"\n❌ Validation Error: {e}")
            sys.exit(1)
        except BinanceClientError as e:
            logger.error(f"API error: {e}")
            print(f"\n❌ API Error: {e}")
            sys.exit(1)
        except Exception as e:
            logger.log_error_trace(e)
            print(f"\n❌ Unexpected error: {e}")
            sys.exit(1)
    
    def _validate_stop_limit_config(self, side, stop_price, limit_price, current_price):
        """Validate stop-limit configuration makes sense"""
        
        if side == 'SELL':
            # For SELL stop-limit (stop-loss for long position)
            # Stop price should be below current price
            if stop_price >= current_price:
                logger.warning(
                    f"SELL stop price ({stop_price}) should typically be below "
                    f"current price ({current_price}) for stop-loss protection"
                )
            
            # Limit price should be at or below stop price
            if limit_price > stop_price:
                logger.warning(
                    f"SELL limit price ({limit_price}) is above stop price ({stop_price}). "
                    f"Order may not fill after trigger."
                )
        
        elif side == 'BUY':
            # For BUY stop-limit (stop-loss for short position or breakout entry)
            # Stop price should be above current price
            if stop_price <= current_price:
                logger.warning(
                    f"BUY stop price ({stop_price}) should typically be above "
                    f"current price ({current_price}) for breakout or stop-loss"
                )
            
            # Limit price should be at or above stop price
            if limit_price < stop_price:
                logger.warning(
                    f"BUY limit price ({limit_price}) is below stop price ({stop_price}). "
                    f"Order may not fill after trigger."
                )
    
    def _display_order_result(self, response, current_price):
        """Display order result in a formatted way"""
        print("\n" + "="*70)
        print("✅ STOP-LIMIT ORDER PLACED SUCCESSFULLY")
        print("="*70)
        print(f"Order ID:        {response.get('orderId')}")
        print(f"Symbol:          {response.get('symbol')}")
        print(f"Side:            {response.get('side')}")
        print(f"Order Type:      STOP-LIMIT")
        print(f"Status:          {response.get('status')}")
        print(f"Quantity:        {response.get('origQty')}")
        print(f"Stop Price:      {response.get('stopPrice')} (trigger)")
        print(f"Limit Price:     {response.get('price')} (execution)")
        print(f"Current Price:   {current_price}")
        print(f"Time in Force:   {response.get('timeInForce')}")
        print(f"Time:            {response.get('updateTime')}")
        print("\n📊 Order Behavior:")
        
        if response.get('side') == 'SELL':
            print(f"   When price drops to {response.get('stopPrice')}, a LIMIT SELL")
            print(f"   order will be placed at {response.get('price')}")
            print("   (Typically used as stop-loss for long positions)")
        else:
            print(f"   When price rises to {response.get('stopPrice')}, a LIMIT BUY")
            print(f"   order will be placed at {response.get('price')}")
            print("   (Typically used for breakout entries or short position stop-loss)")
        
        print("="*70 + "\n")

def main():
    """Main entry point for CLI"""
    if len(sys.argv) < 6:
        print("\n❌ Usage: python advanced/stop_limit.py <SYMBOL> <SIDE> <QUANTITY> <STOP_PRICE> <LIMIT_PRICE> [TIME_IN_FORCE]")
        print("\nExample:")
        print("  python advanced/stop_limit.py BTCUSDT SELL 0.01 49000 48500")
        print("  python advanced/stop_limit.py ETHUSDT BUY 0.1 3100 3110 GTC")
        print("\nArguments:")
        print("  SYMBOL         - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE           - BUY or SELL")
        print("  QUANTITY       - Amount to trade")
        print("  STOP_PRICE     - Price that triggers the order")
        print("  LIMIT_PRICE    - Limit price once triggered")
        print("  TIME_IN_FORCE  - (Optional) GTC, IOC, FOK, GTX (default: GTC)")
        print("\nStop-Limit Examples:")
        print("  Stop-Loss for LONG:  SELL with stop_price < current_price")
        print("  Stop-Loss for SHORT: BUY with stop_price > current_price")
        print("  Breakout Entry:      BUY with stop_price > current_price\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    stop_price = sys.argv[4]
    limit_price = sys.argv[5]
    time_in_force = sys.argv[6] if len(sys.argv) > 6 else 'GTC'
    
    # Create executor and execute order
    executor = StopLimitOrderExecutor()
    executor.execute(symbol, side, quantity, stop_price, limit_price, time_in_force)

if __name__ == "__main__":
    main()
