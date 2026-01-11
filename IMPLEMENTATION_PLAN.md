# 📱 Smartphone Demand Forecasting System - Implementation Plan

> **One-liner:** A live demand forecasting system for Apple and Samsung smartphones using public data. It tracks price, engagement, and search trends over time to predict demand direction and future momentum.

---

## 🎯 Target Phones (11 Models)

### Apple iPhone 16 Series (Released Sept 2024)
| Model | Display | Chip | Starting Price |
|-------|---------|------|----------------|
| iPhone 16 | 6.1" OLED | A18 | $799 |
| iPhone 16 Plus | 6.7" OLED | A18 | $899 |
| iPhone 16 Pro | 6.3" OLED | A18 Pro | $1,099 |
| iPhone 16 Pro Max | 6.9" OLED | A18 Pro | $1,199 |

### Samsung Galaxy S25 Series (Released Feb 2025)
| Model | Display | Chip | Key Features |
|-------|---------|------|--------------|
| Galaxy S25 | Standard | Snapdragon 8 Elite | Base flagship |
| Galaxy S25+ | Larger | Snapdragon 8 Elite | Bigger battery |
| Galaxy S25 Ultra | 6.9" QHD+ | Snapdragon 8 Elite | 200MP camera, S Pen |
| Galaxy S25 Edge | Slim | Snapdragon 8 Elite | Slim design, 200MP |

### Samsung Galaxy A Series (2025)
| Model | Chip | Key Features |
|-------|------|--------------|
| Galaxy A56 5G | Exynos 1580 | 6.7" AMOLED, 45W charging |
| Galaxy A36 5G | Exynos 1380 | Mid-range value |
| Galaxy A26 5G | Exynos 1280 | Budget with IP67 |

---

## 🔌 Data Collection via Amazon PA-API 5.0

### API Requirements
| Requirement | Details |
|-------------|---------|
| Account | Amazon Associates account required |
| Credentials | Access Key + Secret Key from AWS |
| Rate Limit | 1 request/sec (8,640/day for first 30 days) |
| Python Library | `python-amazon-paapi` or `amazon-paapi5` |

### Data Available via PA-API
| Data Point | Available | Notes |
|------------|-----------|-------|
| Product Title | ✅ | Full product name |
| Current Price | ✅ | `item.offers.listings[0].price.amount` |
| List Price | ✅ | Original MSRP |
| Discount % | ✅ | Calculated from prices |
| Rating | ✅ | Average star rating |
| Review Count | ✅ | Total reviews |
| Category Rank | ✅ | Best Sellers Rank |
| Availability | ✅ | In stock status |
| **Full Reviews** | ❌ | Only summary/iframe |

### Google Trends Integration
- Library: `pytrends` (free, no API key needed)
- Data: Search interest over time (0-100 scale)
- Keywords: Phone model names

---

## 📁 Project Structure

```
Time_series_forecasting/
├── config/
│   └── settings.py              # API keys, phone ASINs
├── data/
│   ├── raw/                     # Daily JSON snapshots
│   └── processed/               # Feature-engineered data
├── src/
│   ├── collectors/
│   │   ├── amazon_api.py        # Amazon PA-API 5.0 collector
│   │   └── trends_collector.py  # Google Trends integration
│   ├── storage/
│   │   ├── database.py          # PostgreSQL layer
│   │   └── models.py            # SQLAlchemy models
│   ├── features/
│   │   ├── demand_index.py      # Demand index calculation
│   │   └── feature_pipeline.py  # Feature engineering
│   ├── models/
│   │   ├── direction_classifier.py
│   │   └── forecaster.py
│   ├── pipeline/
│   │   ├── scheduler.py
│   │   └── monitor.py
│   └── utils/
│       └── logger.py
├── dashboard/
│   └── app.py                   # Streamlit dashboard
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_feature_engineering.ipynb
│   └── 03_model_development.ipynb
├── requirements.txt
├── README.md
└── main.py
```

---

## 🔧 Technology Stack

| Component | Technology |
|-----------|------------|
| Data Collection | `python-amazon-paapi`, `pytrends` |
| Database | **PostgreSQL** + `psycopg2` + `SQLAlchemy` |
| ML Framework | `scikit-learn`, `xgboost` |
| Time Series | `prophet`, `statsmodels` |
| Dashboard | Streamlit |
| Scheduling | `APScheduler` |

### PostgreSQL Setup
```bash
# Install PostgreSQL adapter
pip install psycopg2-binary sqlalchemy

# Connection string format
postgresql://username:password@localhost:5432/smartphone_demand
```

---

## 📊 Database Schema

```sql
-- Products table
Products (
    id SERIAL PRIMARY KEY,
    name TEXT,
    brand TEXT,           -- 'Apple' or 'Samsung'
    series TEXT,          -- 'iPhone 16', 'Galaxy S25', 'Galaxy A'
    model TEXT,           -- 'Pro Max', 'Ultra', 'A56'
    asin TEXT UNIQUE,     -- Amazon product ID
    created_at TIMESTAMP DEFAULT NOW()
)

-- Daily snapshots from Amazon
DailySnapshots (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES Products(id),
    date DATE,
    price DECIMAL(10,2),
    list_price DECIMAL(10,2),
    discount_pct DECIMAL(5,2),
    rating DECIMAL(2,1),
    review_count INTEGER,
    category_rank INTEGER
)

-- Google Trends data
TrendsData (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES Products(id),
    date DATE,
    search_interest INTEGER  -- 0-100 scale
)

-- Calculated demand index
DemandIndex (
    id SERIAL PRIMARY KEY,
    product_id INTEGER REFERENCES Products(id),
    date DATE,
    index_value DECIMAL(5,2),
    direction TEXT           -- 'rising', 'stable', 'falling'
)
```

---

## 📈 Demand Index Formula

```python
demand_index = (
    0.25 * normalized_search_interest +    # Google Trends
    0.20 * normalized_review_momentum +    # New reviews/day
    0.20 * normalized_rank_score +         # Better rank = higher
    0.15 * normalized_rating +             # Star rating
    0.20 * inverse_price_sensitivity       # Lower price = higher
)
```

---

## ✅ Verification Plan

### Automated Tests
```bash
python -m pytest tests/ -v
```

### Manual Verification
1. Collect data for 1 phone → verify database entry
2. Calculate demand index → verify formula
3. Train model → verify predictions  
4. View dashboard → verify all charts load

---

## 🚀 Next Step

When you approve, we begin **Phase 1: Project Setup**:
1. Create folder structure
2. Set up virtual environment
3. Install dependencies
4. Configure settings with phone ASINs
