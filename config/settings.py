"""
Smartphone Demand Forecasting - Configuration Settings
"""
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# =============================================================================
# DATABASE CONFIGURATION
# =============================================================================
DATABASE_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME", "smartphone_demand"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# URL-encode password to handle special characters like @, #, etc.
encoded_password = quote_plus(DATABASE_CONFIG['password'])
DATABASE_URL = f"postgresql://{DATABASE_CONFIG['user']}:{encoded_password}@{DATABASE_CONFIG['host']}:{DATABASE_CONFIG['port']}/{DATABASE_CONFIG['database']}"

# =============================================================================
# AMAZON PA-API CONFIGURATION
# =============================================================================
AMAZON_CONFIG = {
    "access_key": os.getenv("AMAZON_ACCESS_KEY", ""),
    "secret_key": os.getenv("AMAZON_SECRET_KEY", ""),
    "partner_tag": os.getenv("AMAZON_PARTNER_TAG", ""),
    "country": os.getenv("AMAZON_COUNTRY", "IN"),  # India
}

# =============================================================================
# PHONE MODELS TO TRACK
# =============================================================================
PHONE_MODELS = {
    # Apple iPhone 16 Series
    "iphone_16": {
        "name": "iPhone 16",
        "brand": "Apple",
        "series": "iPhone 16",
        "search_term": "iPhone 16",
        "asin": "",  # Add ASIN when available
    },
    "iphone_16_plus": {
        "name": "iPhone 16 Plus",
        "brand": "Apple",
        "series": "iPhone 16",
        "search_term": "iPhone 16 Plus",
        "asin": "",
    },
    "iphone_16_pro": {
        "name": "iPhone 16 Pro",
        "brand": "Apple",
        "series": "iPhone 16",
        "search_term": "iPhone 16 Pro",
        "asin": "",
    },
    "iphone_16_pro_max": {
        "name": "iPhone 16 Pro Max",
        "brand": "Apple",
        "series": "iPhone 16",
        "search_term": "iPhone 16 Pro Max",
        "asin": "",
    },
    
    # Samsung Galaxy S25 Series
    "galaxy_s25": {
        "name": "Galaxy S25",
        "brand": "Samsung",
        "series": "Galaxy S25",
        "search_term": "Samsung Galaxy S25",
        "asin": "",
    },
    "galaxy_s25_plus": {
        "name": "Galaxy S25+",
        "brand": "Samsung",
        "series": "Galaxy S25",
        "search_term": "Samsung Galaxy S25 Plus",
        "asin": "",
    },
    "galaxy_s25_ultra": {
        "name": "Galaxy S25 Ultra",
        "brand": "Samsung",
        "series": "Galaxy S25",
        "search_term": "Samsung Galaxy S25 Ultra",
        "asin": "",
    },
    "galaxy_s25_edge": {
        "name": "Galaxy S25 Edge",
        "brand": "Samsung",
        "series": "Galaxy S25",
        "search_term": "Samsung Galaxy S25 Edge",
        "asin": "",
    },
    
    # Samsung Galaxy A Series (2025)
    "galaxy_a56": {
        "name": "Galaxy A56 5G",
        "brand": "Samsung",
        "series": "Galaxy A",
        "search_term": "Samsung Galaxy A56",
        "asin": "",
    },
    "galaxy_a36": {
        "name": "Galaxy A36 5G",
        "brand": "Samsung",
        "series": "Galaxy A",
        "search_term": "Samsung Galaxy A36",
        "asin": "",
    },
    "galaxy_a26": {
        "name": "Galaxy A26 5G",
        "brand": "Samsung",
        "series": "Galaxy A",
        "search_term": "Samsung Galaxy A26",
        "asin": "",
    },
}

# =============================================================================
# GOOGLE TRENDS CONFIGURATION
# =============================================================================
TRENDS_CONFIG = {
    "timeframe": "today 3-m",  # Last 3 months
    "geo": "IN",               # India
    "language": "en-US",
}

# =============================================================================
# DATA COLLECTION SETTINGS
# =============================================================================
COLLECTION_CONFIG = {
    "collection_frequency": "daily",  # Once per day to avoid rate limits
    "collection_hour": 8,             # Run daily at 8 AM IST
    "retry_attempts": 3,
    "retry_delay_seconds": 60,
}

# =============================================================================
# LOGGING CONFIGURATION
# =============================================================================
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": "logs/app.log",
}
