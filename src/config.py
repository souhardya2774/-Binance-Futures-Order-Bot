"""
Binance Futures API Configuration
Store your API credentials securely
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Binance API Credentials
API_KEY = os.getenv('BINANCE_API_KEY', '')
API_SECRET = os.getenv('BINANCE_API_SECRET', '')

# Binance Futures API Base URL
BASE_URL = 'https://fapi.binance.com'

# Testnet URL (for testing without real funds)
TESTNET_URL = 'https://testnet.binancefuture.com'

# Use testnet by default for safety
USE_TESTNET = os.getenv('USE_TESTNET', 'True').lower() == 'true'

# Trading Configuration
DEFAULT_LEVERAGE = 10
MAX_LEVERAGE = 125

# Rate Limiting
RATE_LIMIT_PER_MINUTE = 1200
RATE_LIMIT_PER_SECOND = 20

# Logging Configuration
LOG_FILE = 'bot.log'
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

def get_api_url():
    """Get the appropriate API URL based on environment"""
    return TESTNET_URL if USE_TESTNET else BASE_URL

def validate_credentials():
    """Validate that API credentials are set"""
    if not API_KEY or not API_SECRET:
        raise ValueError(
            "API credentials not found. Please set BINANCE_API_KEY and "
            "BINANCE_API_SECRET in your .env file"
        )
    return True
