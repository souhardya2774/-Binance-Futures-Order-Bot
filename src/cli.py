"""
Unified CLI Entry Point for Binance Futures Trading Bot
Supports MARKET and LIMIT orders with proper validation and error handling
Usage: python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
       python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 50000
"""

import argparse
import sys
from binance_client import BinanceClient, BinanceClientError
from utils.validator import Validator, ValidationError
from utils.logger import logger


class TradingBotCLI:
    """Unified CLI for Binance Futures Trading Bot"""
    
    def __init__(self):
        """Initialize the CLI"""
        self.client = None
        logger.info("Trading Bot CLI initialized")
    
    def run(self, args):
        """
        Run the trading bot with provided arguments
        Args:
            args: Parsed command line arguments
        """
        try:
            # Initialize client (this validates credentials)
            self.client = BinanceClient()
            
            # Validate inputs
            symbol = Validator.validate_symbol(args.symbol)
            side = Validator.validate_side(args.side)
            order_type = Validator.validate_order_type(args.type)
            quantity = Validator.validate_quantity(args.quantity)
            
            # For LIMIT orders, price is required
            price = None
            if order_type == 'LIMIT':
                if not args.price:
                    raise ValidationError("Price is required for LIMIT orders")
                price = Validator.validate_price(args.price)
            
            # Get current price for reference
            current_price = self.client.get_ticker_price(symbol)
            logger.info(f"Current {symbol} price: {current_price}")
            
            # Display order summary
            self._display_order_summary(symbol, side, order_type, quantity, price, current_price)
            
            # Place the order
            if order_type == 'MARKET':
                response = self._place_market_order(symbol, side, quantity)
            elif order_type == 'LIMIT':
                response = self._place_limit_order(symbol, side, quantity, price)
            else:
                raise ValidationError(f"Order type {order_type} not supported in unified CLI")
            
            # Display order result
            self._display_order_result(response, current_price)
            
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
    
    def _place_market_order(self, symbol, side, quantity):
        """
        Place a market order
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            quantity: Order quantity
        Returns:
            dict: Order response
        """
        logger.info(f"Placing MARKET order: {side} {quantity} {symbol}")
        
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'MARKET',
            'quantity': quantity
        }
        
        return self.client.place_order(**order_params)
    
    def _place_limit_order(self, symbol, side, quantity, price):
        """
        Place a limit order
        Args:
            symbol: Trading symbol
            side: BUY or SELL
            quantity: Order quantity
            price: Limit price
        Returns:
            dict: Order response
        """
        logger.info(f"Placing LIMIT order: {side} {quantity} {symbol} @ {price}")
        
        order_params = {
            'symbol': symbol,
            'side': side,
            'type': 'LIMIT',
            'quantity': quantity,
            'price': price,
            'timeInForce': 'GTC'  # Good Till Cancel
        }
        
        return self.client.place_order(**order_params)
    
    def _display_order_summary(self, symbol, side, order_type, quantity, price, current_price):
        """Display order summary before execution"""
        print("\n" + "="*70)
        print("ORDER SUMMARY")
        print("="*70)
        print(f"Symbol:          {symbol}")
        print(f"Side:            {side}")
        print(f"Order Type:      {order_type}")
        print(f"Quantity:        {quantity}")
        if price:
            print(f"Limit Price:     {price}")
        print(f"Current Price:   {current_price}")
        print("="*70 + "\n")
    
    def _display_order_result(self, response, current_price):
        """Display order result in a formatted way"""
        print("\n" + "="*70)
        print("ORDER PLACED SUCCESSFULLY")
        print("="*70)
        print(f"Order ID:        {response.get('orderId')}")
        print(f"Symbol:          {response.get('symbol')}")
        print(f"Side:            {response.get('side')}")
        print(f"Order Type:      {response.get('type')}")
        print(f"Status:          {response.get('status')}")
        print(f"Quantity:        {response.get('origQty')}")
        print(f"Executed Qty:    {response.get('executedQty', 'N/A')}")
        
        if response.get('price'):
            print(f"Limit Price:     {response.get('price')}")
        
        if response.get('avgPrice'):
            print(f"Average Price:   {response.get('avgPrice')}")
        
        print(f"Time:            {response.get('updateTime', 'N/A')}")
        
        if response.get('status') == 'FILLED':
            print(f"\nOrder FILLED immediately!")
        elif response.get('status') == 'NEW':
            print(f"\nOrder is OPEN and waiting to be filled")
        
        print("="*70 + "\n")


def main():
    """Main entry point for CLI"""
    parser = argparse.ArgumentParser(
        description='Binance Futures Trading Bot - Place MARKET and LIMIT orders',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market Order
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
  
  # Limit Order
  python cli.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 50000
  
  # Sell Order
  python cli.py --symbol ETHUSDT --side SELL --type MARKET --quantity 0.1
        """
    )
    
    parser.add_argument(
        '--symbol',
        type=str,
        required=True,
        help='Trading symbol (e.g., BTCUSDT, ETHUSDT)'
    )
    
    parser.add_argument(
        '--side',
        type=str,
        required=True,
        choices=['BUY', 'SELL'],
        help='Order side: BUY or SELL'
    )
    
    parser.add_argument(
        '--type',
        dest='type',
        type=str,
        required=True,
        choices=['MARKET', 'LIMIT'],
        help='Order type: MARKET or LIMIT'
    )
    
    parser.add_argument(
        '--quantity',
        type=float,
        required=True,
        help='Order quantity'
    )
    
    parser.add_argument(
        '--price',
        type=float,
        required=False,
        help='Limit price (required for LIMIT orders)'
    )
    
    args = parser.parse_args()
    
    # Validate that price is provided for LIMIT orders
    if args.type == 'LIMIT' and args.price is None:
        print("\nError: --price is required for LIMIT orders")
        parser.print_help()
        sys.exit(1)
    
    # Create CLI and run
    cli = TradingBotCLI()
    cli.run(args)


if __name__ == "__main__":
    main()
