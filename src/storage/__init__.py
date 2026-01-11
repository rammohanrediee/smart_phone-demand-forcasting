# Make storage a package
from .database import Base, engine, get_session, get_db_session, init_database, test_connection
from .models import Product, DailySnapshot, TrendsData, DemandIndex
from .data_service import DataService, data_service
