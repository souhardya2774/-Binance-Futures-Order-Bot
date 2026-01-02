"""
Limit Orders Implementation
Place buy/sell orders at specific price points
Usage: python limit_orders.py BTCUSDT BUY 0.01 50000
"""

import sys
from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger

class LimitOrderExecutor:
    """Execute limit orders on Binance Futures"""
    
    def __init__(self):
        """Initialize the limit order executor"""
        self.client = BinanceClient()
        logger.info("Limit Order Executor initialized")
    
    def execute(self, symbol, side, quantity, price, time_in_force='GTC'):
        """
        Execute a limit order
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price
            time_in_force: GTC (Good Till Cancel), IOC, FOK, GTX
        Returns:
            dict: Order response
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            side = Validator.validate_side(side)
            quantity = Validator.validate_quantity(quantity)
            price = Validator.validate_price(price)
            time_in_force = Validator.validate_time_in_force(time_in_force)
            
            # Get current price for reference
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Check if limit price makes sense
            self._validate_limit_price(side, price, current_price)
            
            # Prepare order parameters
            order_params = {
                'symbol': symbol,
                'side': side,
                'type': 'LIMIT',
                'quantity': quantity,
                'price': price,
                'timeInForce': time_in_force
            }
            
            # Place the limit order
            logger.info(
                f"Placing LIMIT order: {side} {quantity} {symbol} @ {price} "
                f"(Current: {current_price})"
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
    
    def _validate_limit_price(self, side, limit_price, current_price):
        """
        Validate limit price makes sense relative to current price
        Warns if limit price seems unusual
        """
        price_diff_pct = abs(limit_price - current_price) / current_price * 100
        
        if side == 'BUY' and limit_price > current_price:
            logger.warning(
                f"BUY limit price ({limit_price}) is above current price ({current_price}). "
                f"Consider using MARKET order instead."
            )
        elif side == 'SELL' and limit_price < current_price:
            logger.warning(
                f"SELL limit price ({limit_price}) is below current price ({current_price}). "
                f"Consider using MARKET order instead."
            )
        
        if price_diff_pct > 10:
            logger.warning(
                f"Limit price is {price_diff_pct:.2f}% away from current price. "
                f"Order may not fill quickly."
            )
    
    def _display_order_result(self, response, current_price):
        """Display order result in a formatted way"""
        print("\n" + "="*60)
        print("✅ LIMIT ORDER PLACED SUCCESSFULLY")
        print("="*60)
        print(f"Order ID:        {response.get('orderId')}")
        print(f"Symbol:          {response.get('symbol')}")
        print(f"Side:            {response.get('side')}")
        print(f"Order Type:      {response.get('type')}")
        print(f"Status:          {response.get('status')}")
        print(f"Quantity:        {response.get('origQty')}")
        print(f"Limit Price:     {response.get('price')}")
        print(f"Current Price:   {current_price}")
        print(f"Time in Force:   {response.get('timeInForce')}")
        print(f"Time:            {response.get('updateTime')}")
        
        if response.get('status') == 'FILLED':
            print(f"\n🎉 Order FILLED immediately!")
            print(f"Executed Qty:    {response.get('executedQty')}")
            print(f"Average Price:   {response.get('avgPrice')}")
        else:
            print(f"\n⏳ Order is OPEN and waiting to be filled at {response.get('price')}")
        
        print("="*60 + "\n")

def main():
    """Main entry point for CLI"""
    if len(sys.argv) < 5:
        print("\n❌ Usage: python limit_orders.py <SYMBOL> <SIDE> <QUANTITY> <PRICE> [TIME_IN_FORCE]")
        print("\nExample:")
        print("  python limit_orders.py BTCUSDT BUY 0.01 50000")
        print("  python limit_orders.py ETHUSDT SELL 0.1 3000 GTC")
        print("\nArguments:")
        print("  SYMBOL         - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE           - BUY or SELL")
        print("  QUANTITY       - Amount to trade")
        print("  PRICE          - Limit price")
        print("  TIME_IN_FORCE  - (Optional) GTC, IOC, FOK, or GTX (default: GTC)")
        print("\nTime in Force options:")
        print("  GTC - Good Till Cancel (default)")
        print("  IOC - Immediate or Cancel")
        print("  FOK - Fill or Kill")
        print("  GTX - Good Till Crossing\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    price = sys.argv[4]
    time_in_force = sys.argv[5] if len(sys.argv) > 5 else 'GTC'
    
    # Create executor and execute order
    executor = LimitOrderExecutor()
    executor.execute(symbol, side, quantity, price, time_in_force)

if __name__ == "__main__":
    main()
