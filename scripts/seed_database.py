"""
Database Seed Script - Initialize with Phone Models

Run this script to:
1. Create database tables
2. Populate with the 11 phone models
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.storage.database import init_database, get_db_session, test_connection
from src.storage.models import Product
from config.settings import PHONE_MODELS
from src.utils.logger import get_logger

logger = get_logger("seed_database")


def seed_products():
    """Insert all phone models into the database."""
    
    with get_db_session() as session:
        # Check if products already exist
        existing_count = session.query(Product).count()
        
        if existing_count > 0:
            logger.info(f"Database already has {existing_count} products. Skipping seed.")
            return existing_count
        
        # Insert each phone model
        for phone_id, config in PHONE_MODELS.items():
            product = Product(
                name=config["name"],
                brand=config["brand"],
                series=config["series"],
                model=config.get("model", ""),
                asin=config.get("asin") or None,
                search_term=config["search_term"]
            )
            session.add(product)
            logger.info(f"Added: {config['name']}")
        
        logger.info(f"Successfully seeded {len(PHONE_MODELS)} phone models!")
        return len(PHONE_MODELS)


def list_products():
    """List all products in the database."""
    with get_db_session() as session:
        products = session.query(Product).all()
        
        print("\n📱 Products in Database:")
        print("-" * 60)
        for p in products:
            print(f"  [{p.id}] {p.brand} {p.name}")
        print("-" * 60)
        print(f"Total: {len(products)} products\n")
        
        return products


if __name__ == "__main__":
    print("=" * 60)
    print("🗄️ Database Seed Script")
    print("=" * 60)
    
    # Test connection first
    print("\n1. Testing database connection...")
    if not test_connection():
        print("\n❌ Cannot connect to PostgreSQL!")
        print("\nMake sure you have:")
        print("  1. PostgreSQL installed and running")
        print("  2. Created a database named 'smartphone_demand'")
        print("  3. Updated .env with your credentials")
        print("\nTo create the database, run:")
        print("  CREATE DATABASE smartphone_demand;")
        sys.exit(1)
    
    print("✅ Connected to PostgreSQL!")
    
    # Initialize tables
    print("\n2. Creating database tables...")
    init_database()
    print("✅ Tables created!")
    
    # Seed products
    print("\n3. Seeding phone models...")
    count = seed_products()
    print(f"✅ {count} products in database!")
    
    # List products
    print("\n4. Verifying products...")
    list_products()
    
    print("=" * 60)
    print("🎉 Database setup complete!")
    print("=" * 60)
