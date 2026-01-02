"""
Grid Trading Strategy
Automated buy-low/sell-high within a price range
Places multiple limit orders at different price levels
Usage: python advanced/grid.py BTCUSDT 45000 55000 10 0.01
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger

class GridTradingExecutor:
    """Execute grid trading strategy"""
    
    def __init__(self):
        """Initialize the grid trading executor"""
        self.client = BinanceClient()
        logger.info("Grid Trading Executor initialized")
    
    def execute(self, symbol, lower_price, upper_price, num_grids, 
                quantity_per_grid, auto_balance=False):
        """
        Execute grid trading strategy
        Args:
            symbol: Trading symbol (e.g., BTCUSDT)
            lower_price: Lower bound of price range
            upper_price: Upper bound of price range
            num_grids: Number of grid levels
            quantity_per_grid: Quantity per grid order
            auto_balance: Whether to place initial balancing order
        Returns:
            dict: Grid configuration and placed orders
        """
        try:
            # Validate inputs
            symbol = Validator.validate_symbol(symbol)
            lower_price = Validator.validate_price(lower_price)
            upper_price = Validator.validate_price(upper_price)
            quantity_per_grid = Validator.validate_quantity(quantity_per_grid)
            
            if lower_price >= upper_price:
                raise ValidationError("Lower price must be less than upper price")
            
            if num_grids < 2:
                raise ValidationError("Number of grids must be at least 2")
            
            if num_grids > 50:
                raise ValidationError("Number of grids cannot exceed 50")
            
            # Get current price
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Validate price range
            if current_price < lower_price or current_price > upper_price:
                logger.warning(
                    f"Current price ({current_price}) is outside grid range "
                    f"({lower_price} - {upper_price})"
                )
            
            # Calculate grid levels
            grid_levels = self._calculate_grid_levels(
                lower_price, upper_price, num_grids, current_price
            )
            
            # Display grid configuration
            self._display_grid_config(
                symbol, lower_price, upper_price, current_price, 
                num_grids, quantity_per_grid, grid_levels
            )
            
            # Confirm execution
            if not self._confirm_execution():
                print("\n❌ Grid trading setup cancelled by user")
                return None
            
            # Place grid orders
            buy_orders = []
            sell_orders = []
            
            print(f"\n{'='*70}")
            print("🚀 PLACING GRID ORDERS")
            print(f"{'='*70}\n")
            
            for i, level in enumerate(grid_levels):
                try:
                    grid_num = i + 1
                    
                    if level['side'] == 'BUY':
                        print(f"[{grid_num}/{len(grid_levels)}] Placing BUY order at {level['price']}...")
                        order = self._place_grid_order(
                            symbol, 'BUY', quantity_per_grid, level['price']
                        )
                        buy_orders.append(order)
                        print(f"   ✅ BUY order placed - OrderID: {order.get('orderId')}\n")
                    
                    else:  # SELL
                        print(f"[{grid_num}/{len(grid_levels)}] Placing SELL order at {level['price']}...")
                        order = self._place_grid_order(
                            symbol, 'SELL', quantity_per_grid, level['price']
                        )
                        sell_orders.append(order)
                        print(f"   ✅ SELL order placed - OrderID: {order.get('orderId')}\n")
                    
                    logger.info(
                        f"Grid order {grid_num} placed - {level['side']} @ {level['price']}"
                    )
                    
                except Exception as e:
                    logger.error(f"Error placing grid order {i+1}: {e}")
                    print(f"   ❌ Order failed: {e}\n")
                    continue
            
            # Display summary
            self._display_summary(buy_orders, sell_orders, grid_levels)
            
            result = {
                'symbol': symbol,
                'lower_price': lower_price,
                'upper_price': upper_price,
                'current_price': current_price,
                'num_grids': num_grids,
                'quantity_per_grid': quantity_per_grid,
                'buy_orders': buy_orders,
                'sell_orders': sell_orders,
                'grid_levels': grid_levels
            }
            
            logger.info(
                f"Grid trading setup complete - "
                f"BUY orders: {len(buy_orders)}, SELL orders: {len(sell_orders)}"
            )
            
            return result
            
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
    
    def _calculate_grid_levels(self, lower, upper, num_grids, current_price):
        """
        Calculate grid levels with buy orders below current price
        and sell orders above current price
        """
        grid_spacing = (upper - lower) / (num_grids + 1)
        levels = []
        
        for i in range(1, num_grids + 1):
            price = lower + (i * grid_spacing)
            
            # Round price to reasonable precision
            price = round(price, 2)
            
            # Determine if this should be a buy or sell order
            if price < current_price:
                side = 'BUY'
            elif price > current_price:
                side = 'SELL'
            else:
                # If price equals current, decide based on position
                side = 'BUY' if i <= num_grids // 2 else 'SELL'
            
            levels.append({
                'level': i,
                'price': price,
                'side': side
            })
        
        return levels
    
    def _place_grid_order(self, symbol, side, quantity, price):
        """Place a single grid order"""
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': 'GTC'
        }
        return self.client.place_order(**order_params)
    
    def _display_grid_config(self, symbol, lower, upper, current, num_grids, qty, levels):
        """Display grid configuration before execution"""
        buy_levels = [l for l in levels if l['side'] == 'BUY']
        sell_levels = [l for l in levels if l['side'] == 'SELL']
        
        print("\n" + "="*70)
        print("📊 GRID TRADING CONFIGURATION")
        print("="*70)
        print(f"Symbol:              {symbol}")
        print(f"Current Price:       {current}")
        print(f"Price Range:         {lower} - {upper}")
        print(f"Grid Spacing:        {(upper - lower) / (num_grids + 1):.2f}")
        print(f"Number of Grids:     {num_grids}")
        print(f"Quantity per Grid:   {qty}")
        print(f"BUY Orders (below):  {len(buy_levels)}")
        print(f"SELL Orders (above): {len(sell_levels)}")
        print(f"\nTotal Capital Needed:")
        print(f"  For BUY orders:    ~{sum([l['price'] * qty for l in buy_levels]):.2f} USDT")
        print(f"  For SELL orders:   ~{len(sell_levels) * qty:.4f} {symbol.replace('USDT', '')}")
        print("\n" + "="*70)
        print("GRID LEVELS:")
        print("="*70)
        
        for level in levels:
            marker = "📍 CURRENT" if abs(level['price'] - current) < 1 else ""
            print(f"  Level {level['level']:2d} | {level['side']:4s} @ {level['price']:10.2f} {marker}")
        
        print("="*70)
    
    def _confirm_execution(self):
        """Ask user to confirm execution"""
        response = input("\nProceed with grid setup? (yes/no): ").strip().lower()
        return response in ['yes', 'y']
    
    def _display_summary(self, buy_orders, sell_orders, levels):
        """Display execution summary"""
        total_orders = len(buy_orders) + len(sell_orders)
        
        print(f"\n{'='*70}")
        print("📊 GRID SETUP SUMMARY")
        print(f"{'='*70}")
        print(f"Total Grid Levels:   {len(levels)}")
        print(f"Orders Placed:       {total_orders} / {len(levels)}")
        print(f"BUY Orders:          {len(buy_orders)}")
        print(f"SELL Orders:         {len(sell_orders)}")
        print(f"Failed Orders:       {len(levels) - total_orders}")
        print("\n💡 Grid Strategy:")
        print("   • BUY orders will execute when price drops to each level")
        print("   • SELL orders will execute when price rises to each level")
        print("   • Profits from buy-low/sell-high within the grid range")
        print("   • Monitor and adjust grid as market conditions change")
        print(f"{'='*70}\n")

def main():
    """Main entry point for CLI"""
    if len(sys.argv) < 6:
        print("\n❌ Usage: python advanced/grid.py <SYMBOL> <LOWER_PRICE> <UPPER_PRICE> <NUM_GRIDS> <QUANTITY>")
        print("\nExample:")
        print("  python advanced/grid.py BTCUSDT 45000 55000 10 0.01")
        print("  (Create 10 grid levels between 45000-55000, 0.01 BTC per level)")
        print("\n  python advanced/grid.py ETHUSDT 2800 3200 20 0.1")
        print("  (Create 20 grid levels between 2800-3200, 0.1 ETH per level)")
        print("\nArguments:")
        print("  SYMBOL       - Trading pair (e.g., BTCUSDT, ETHUSDT)")
        print("  LOWER_PRICE  - Lower bound of grid range")
        print("  UPPER_PRICE  - Upper bound of grid range")
        print("  NUM_GRIDS    - Number of grid levels (2-50)")
        print("  QUANTITY     - Quantity per grid order")
        print("\nGrid Trading Strategy:")
        print("  • Places multiple BUY orders below current price")
        print("  • Places multiple SELL orders above current price")
        print("  • Profits from price oscillation within the range")
        print("  • Works best in ranging/sideways markets")
        print("  • Ensure sufficient balance for all grid orders\n")
        sys.exit(1)
    
    symbol = sys.argv[1]
    lower_price = float(sys.argv[2])
    upper_price = float(sys.argv[3])
    num_grids = int(sys.argv[4])
    quantity = float(sys.argv[5])
    
    # Create executor and execute grid strategy
    executor = GridTradingExecutor()
    executor.execute(symbol, lower_price, upper_price, num_grids, quantity)

if __name__ == "__main__":
    main()
