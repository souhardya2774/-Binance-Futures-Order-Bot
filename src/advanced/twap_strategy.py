"""
TWAP (Time-Weighted Average Price) Strategy
Split large orders into smaller chunks over time to minimize market impact
Usage: python advanced/twap.py BTCUSDT BUY 1.0 10 300
"""

import sys
import os
import time
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger

class TWAPExecutor:
    """Execute TWAP trading strategy"""
    
    def __init__(self):
        """Initialize the TWAP executor"""
        self.client = BinanceClient()
        logger.info("TWAP Strategy Executor initialized")
    
    def execute(self, symbol, side, total_quantity, num_orders, duration_seconds, 
                order_type='MARKET'):
        """
        Execute TWAP strategy
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            side: BUY or SELL
            total_quantity: Total quantity to trade
            num_orders: Number of orders to split into
            duration_seconds: Total duration in seconds
            order_type: MARKET or LIMIT
        Returns:
            list: All executed orders
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            side = Validator.validate_side(side)
            total_quantity = Validator.validate_quantity(total_quantity)
            
            if num_orders < 1:
                raise ValidationError("Number of orders must be at least 1")
            if num_orders > 100:
                raise ValidationError("Number of orders cannot exceed 100")
            
            if duration_seconds < 10:
                raise ValidationError("Duration must be at least 10 seconds")
            
            # Calculate order parameters
            qty_per_order = total_quantity / num_orders
            interval_seconds = duration_seconds / num_orders
            
            logger.info(
                f"Starting TWAP: {total_quantity} {symbol} {side} split into "
                f"{num_orders} orders over {duration_seconds}s"
            )
            logger.info(f"Each order: {qty_per_order:.8f}, Interval: {interval_seconds:.2f}s")
            
            # Display execution plan
            self._display_execution_plan(
                symbol, side, total_quantity, num_orders, qty_per_order, 
                interval_seconds, duration_seconds
            )
            
            # Confirm execution
            if not self._confirm_execution():
                print("\n❌ TWAP execution cancelled by user")
                return []
            
            # Execute orders
            executed_orders = []
            start_time = time.time()
            
            print(f"\n{'='*70}")
            print("🚀 STARTING TWAP EXECUTION")
            print(f"{'='*70}\n")
            
            for i in range(num_orders):
                try:
                    # Calculate next execution time
                    target_time = start_time + (i * interval_seconds)
                    current_time = time.time()
                    
                    # Wait if needed
                    if current_time < target_time:
                        wait_time = target_time - current_time
                        logger.debug(f"Waiting {wait_time:.2f}s until next order")
                        time.sleep(wait_time)
                    
                    # Place order
                    order_num = i + 1
                    print(f"[{order_num}/{num_orders}] Placing order at {datetime.now().strftime('%H:%M:%S')}...")
                    
                    if order_type == 'MARKET':
                        order = self._place_market_order(symbol, side, qty_per_order)
                    else:
                        # For limit orders, get current price
                        current_price = self.client.get_ticker_price(symbol)
                        order = self._place_limit_order(symbol, side, qty_per_order, current_price)
                    
                    executed_orders.append(order)
                    
                    # Display order result
                    print(f"   ✅ Order {order_num} executed - OrderID: {order.get('orderId')}")
                    if order.get('avgPrice'):
                        print(f"   💰 Avg Price: {order.get('avgPrice')}")
                    print()
                    
                    logger.info(
                        f"TWAP order {order_num}/{num_orders} executed - "
                        f"OrderID: {order.get('orderId')}"
                    )
                    
                except Exception as e:
                    logger.error(f"Error executing TWAP order {i+1}: {e}")
                    print(f"   ❌ Order {order_num} failed: {e}\n")
                    continue
            
            # Display summary
            self._display_summary(executed_orders, total_quantity, start_time)
            
            return executed_orders
            
        except ValidationError as e:
            logger.error(f"Validation error: {e}")
            print(f"\n❌ Validation Error: {e}")
            sys.exit(1)
        except BinanceClientError as e:
            logger.error(f"API error: {e}")
            print(f"\n❌ API Error: {e}")
            sys.exit(1)
        except KeyboardInterrupt:
            logger.warning("TWAP execution interrupted by user")
            print("\n\n⚠️  TWAP execution interrupted!")
            if executed_orders:
                self._display_summary(executed_orders, total_quantity, start_time)
            sys.exit(1)
        except Exception as e:
            logger.log_error_trace(e)
            print(f"\n❌ Unexpected error: {e}")
            sys.exit(1)
    
    def _place_market_order(self, symbol, side, quantity):
        """Place a market order"""
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'MARKET',
            'quantity': quantity
        }
        return self.client.place_order(**order_params)
    
    def _place_limit_order(self, symbol, side, quantity, price):
        """Place a limit order at current market price"""
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': 'IOC'  # Immediate or Cancel
        }
        return self.client.place_order(**order_params)
    
    def _display_execution_plan(self, symbol, side, total_qty, num_orders, 
                                qty_per_order, interval, duration):
        """Display execution plan before starting"""
        end_time = datetime.now() + timedelta(seconds=duration)
        
        print("\n" + "="*70)
        print("📋 TWAP EXECUTION PLAN")
        print("="*70)
        print(f"Symbol:           {symbol}")
        print(f"Side:             {side}")
        print(f"Total Quantity:   {total_qty}")
        print(f"Number of Orders: {num_orders}")
        print(f"Qty per Order:    {qty_per_order:.8f}")
        print(f"Time Interval:    {interval:.2f} seconds")
        print(f"Total Duration:   {duration} seconds ({duration/60:.1f} minutes)")
        print(f"Start Time:       {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Est. End Time:    {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*70)
    
    def _confirm_execution(self):
        """Ask user to confirm execution"""
        response = input("\nProceed with TWAP execution? (yes/no): ").strip().lower()
        return response in ['yes', 'y']
    
    def _display_summary(self, orders, total_qty, start_time):
        """Display execution summary"""
        elapsed_time = time.time() - start_time
        successful_orders = [o for o in orders if o.get('status') in ['FILLED', 'PARTIALLY_FILLED']]
        
        # Calculate average price and total executed
        total_executed = 0
        total_cost = 0
        
        for order in successful_orders:
            qty = float(order.get('executedQty', 0))
            price = float(order.get('avgPrice', 0))
            total_executed += qty
            total_cost += qty * price
        
        avg_price = total_cost / total_executed if total_executed > 0 else 0
        
        print(f"\n{'='*70}")
        print("📊 TWAP EXECUTION SUMMARY")
        print(f"{'='*70}")
        print(f"Total Orders Placed:     {len(orders)}")
        print(f"Successful Orders:       {len(successful_orders)}")
        print(f"Failed Orders:           {len(orders) - len(successful_orders)}")
        print(f"Target Quantity:         {total_qty}")
        print(f"Executed Quantity:       {total_executed:.8f}")
        print(f"Completion:              {(total_executed/total_qty)*100:.2f}%")
        print(f"Average Price:           {avg_price:.2f}")
        print(f"Total Execution Time:    {elapsed_time:.2f}s ({elapsed_time/60:.1f} min)")
        print(f"{'='*70}\n")
        
        logger.info(
            f"TWAP completed - Executed: {total_executed}/{total_qty}, "
            f"Avg Price: {avg_price:.2f}, Time: {elapsed_time:.2f}s"
        )

def main():
    """Main entry point for CLI"""
    if len(sys.argv) < 6:
        print("\n❌ Usage: python advanced/twap.py <SYMBOL> <SIDE> <QUANTITY> <NUM_ORDERS> <DURATION_SEC> [ORDER_TYPE]")
        print("\nExample:")
        print("  python advanced/twap.py BTCUSDT BUY 1.0 10 300")
        print("  (Buy 1.0 BTC split into 10 orders over 300 seconds)")
        print("\n  python advanced/twap.py ETHUSDT SELL 5.0 20 600 LIMIT")
        print("  (Sell 5.0 ETH split into 20 orders over 600 seconds using limit orders)")
        print("\nArguments:")
        print("  SYMBOL        - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  SIDE          - BUY or SELL")
        print("  QUANTITY      - Total quantity to trade")
        print("  NUM_ORDERS    - Number of orders to split into (1-100)")
        print("  DURATION_SEC  - Total duration in seconds (min: 10)")
        print("  ORDER_TYPE    - (Optional) MARKET or LIMIT (default: MARKET)")
        print("\nBest Practices:")
        print("  - Use TWAP for large orders to minimize market impact")
        print("  - Longer duration = less market impact but more time exposure")
        print("  - More orders = smoother execution but higher fees\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    side = sys.argv[2]
    quantity = float(sys.argv[3])
    num_orders = int(sys.argv[4])
    duration = int(sys.argv[5])
    order_type = sys.argv[6].upper() if len(sys.argv) > 6 else 'MARKET'
    
    # Create executor and execute TWAP
    executor = TWAPExecutor()
    executor.execute(symbol, side, quantity, num_orders, duration, order_type)

if __name__ == "__main__":
    main()
