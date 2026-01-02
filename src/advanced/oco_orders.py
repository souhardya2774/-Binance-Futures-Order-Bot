"""
OCO (One-Cancels-the-Other) Orders Implementation
Place take-profit and stop-loss orders simultaneously
When one order executes, the other is automatically cancelled
Usage: python advanced/oco.py BTCUSDT SELL 0.01 52000 48000 47500
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger

class OCOOrderExecutor:
    """Execute OCO orders on Binance Futures (simulated with two separate orders)"""
    
    def __init__(self):
        """Initialize the OCO order executor"""
        self.client = BinanceClient()
        logger.info("OCO Order Executor initialized")
    
    def execute(self, symbol, side, quantity, take_profit_price, stop_price, stop_limit_price):
        """
        Execute an OCO order (simulated)
        Note: Binance Futures doesn't have native OCO, so we place two orders
        and manually manage cancellation
        
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: SELL (for long position) or BUY (for short position)
            quantity: Order quantity
            take_profit_price: Take profit limit price
            stop_price: Stop loss trigger price
            stop_limit_price: Stop loss limit price
        Returns:
            dict: Both order responses
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            side = Validator.validate_side(side)
            quantity = Validator.validate_quantity(quantity)
            take_profit_price = Validator.validate_price(take_profit_price)
            stop_price = Validator.validate_price(stop_price)
            stop_limit_price = Validator.validate_price(stop_limit_price)
            
            # Get current price
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Validate OCO configuration
            self._validate_oco_config(side, take_profit_price, stop_price, 
                                     stop_limit_price, current_price)
            
            # Place take-profit limit order
            logger.info(f"Placing TAKE-PROFIT order at {take_profit_price}")
            tp_order = self._place_take_profit_order(
                symbol, side, quantity, take_profit_price
            )
            
            # Place stop-loss order
            logger.info(f"Placing STOP-LOSS order at stop: {stop_price}, limit: {stop_limit_price}")
            sl_order = self._place_stop_loss_order(
                symbol, side, quantity, stop_price, stop_limit_price
            )
            
            # Display results
            self._display_oco_result(tp_order, sl_order, current_price)
            
            # Store order IDs for potential manual management
            logger.info(
                f"OCO Orders placed - TP: {tp_order.get('orderId')}, "
                f"SL: {sl_order.get('orderId')}"
            )
            
            return {
                'take_profit_order': tp_order,
                'stop_loss_order': sl_order,
                'symbol': symbol,
                'current_price': current_price
            }
            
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
    
    def _place_take_profit_order(self, symbol, side, quantity, price):
        """Place take-profit limit order"""
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': 'GTC'
        }
        return self.client.place_order(**order_params)
    
    def _place_stop_loss_order(self, symbol, side, quantity, stop_price, limit_price):
        """Place stop-loss order"""
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'STOP',
            'quantity': quantity,
            'price': limit_price,
            'stopPrice': stop_price,
            'timeInForce': 'GTC'
        }
        return self.client.place_order(**order_params)
    
    def _validate_oco_config(self, side, tp_price, stop_price, stop_limit, current_price):
        """Validate OCO configuration makes sense"""
        
        if side == 'SELL':
            # For SELL OCO (closing long position)
            # Take profit should be above current price
            if tp_price <= current_price:
                raise ValidationError(
                    f"SELL take-profit price ({tp_price}) must be above "
                    f"current price ({current_price})"
                )
            
            # Stop loss should be below current price
            if stop_price >= current_price:
                raise ValidationError(
                    f"SELL stop-loss price ({stop_price}) must be below "
                    f"current price ({current_price})"
                )
            
            # Stop limit should be at or below stop price
            if stop_limit > stop_price:
                logger.warning(
                    f"Stop-limit price ({stop_limit}) is above stop price ({stop_price}). "
                    f"May not fill after trigger."
                )
        
        elif side == 'BUY':
            # For BUY OCO (closing short position)
            # Take profit should be below current price
            if tp_price >= current_price:
                raise ValidationError(
                    f"BUY take-profit price ({tp_price}) must be below "
                    f"current price ({current_price})"
                )
            
            # Stop loss should be above current price
            if stop_price <= current_price:
                raise ValidationError(
                    f"BUY stop-loss price ({stop_price}) must be above "
                    f"current price ({current_price})"
                )
            
            # Stop limit should be at or above stop price
            if stop_limit < stop_price:
                logger.warning(
                    f"Stop-limit price ({stop_limit}) is below stop price ({stop_price}). "
                    f"May not fill after trigger."
                )
    
    def _display_oco_result(self, tp_order, sl_order, current_price):
        """Display OCO order results"""
        print("\n" + "="*70)
        print("✅ OCO ORDERS PLACED SUCCESSFULLY")
        print("="*70)
        print(f"Symbol:          {tp_order.get('symbol')}")
        print(f"Side:            {tp_order.get('side')}")
        print(f"Quantity:        {tp_order.get('origQty')}")
        print(f"Current Price:   {current_price}")
        print()
        print("📈 TAKE-PROFIT ORDER:")
        print(f"   Order ID:     {tp_order.get('orderId')}")
        print(f"   Type:         LIMIT")
        print(f"   Price:        {tp_order.get('price')}")
        print(f"   Status:       {tp_order.get('status')}")
        print()
        print("📉 STOP-LOSS ORDER:")
        print(f"   Order ID:     {sl_order.get('orderId')}")
        print(f"   Type:         STOP-LIMIT")
        print(f"   Stop Price:   {sl_order.get('stopPrice')}")
        print(f"   Limit Price:  {sl_order.get('price')}")
        print(f"   Status:       {sl_order.get('status')}")
        print()
        print("⚠️  IMPORTANT:")
        print("   Binance Futures doesn't have native OCO support.")
        print("   Both orders are now active independently.")
        print("   You must manually cancel the other order when one fills.")
        print(f"   Monitor orders: python utils/order_monitor.py {tp_order.get('symbol')}")
        print("="*70 + "\n")

def main():
    """Main entry point for CLI"""
    if len(sys.argv) != 7:
        print("\n❌ Usage: python advanced/oco.py <SYMBOL> <SIDE> <QUANTITY> <TP_PRICE> <STOP_PRICE> <STOP_LIMIT>")
        print("\nExample (Closing LONG position):")
        print("  python advanced/oco.py BTCUSDT SELL 0.01 52000 48000 47500")
        print("  - Take profit at 52000 (above current)")
        print("  - Stop loss at 48000/47500 (below current)")
        print("\nExample (Closing SHORT position):")
        print("  python advanced/oco.py ETHUSDT BUY 0.1 2800 3200 3210")
        print("  - Take profit at 2800 (below current)")
        print("  - Stop loss at 3200/3210 (above current)")
        print("\nArguments:")
        print("  SYMBOL      - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE        - SELL (for long) or BUY (for short)")
        print("  QUANTITY    - Amount to trade")
        print("  TP_PRICE    - Take-profit limit price")
        print("  STOP_PRICE  - Stop-loss trigger price")
        print("  STOP_LIMIT  - Stop-loss limit price\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = sys.argv[3]
    tp_price = sys.argv[4]
    stop_price = sys.argv[5]
    stop_limit = sys.argv[6]
    
    # Create executor and execute OCO order
    executor = OCOOrderExecutor()
    executor.execute(symbol, side, quantity, tp_price, stop_price, stop_limit)

if __name__ == "__main__":
    main()
