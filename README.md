# 📱 Smartphone Demand Forecasting System

> A live demand forecasting system for Apple and Samsung smartphones using public data. Tracks price, engagement, and search trends over time to predict demand direction and future momentum.

## 🎯 What This Project Does

- **Tracks 11 smartphone models**: iPhone 16 series, Galaxy S25 series, Galaxy A series
- **Collects real data daily**: Google Trends + Amazon Product API
- **Calculates demand health score**: Composite index from multiple signals
- **Predicts demand direction**: Rising, Stable, or Falling
- **Forecasts future demand**: Time series predictions

## 📦 Tech Stack

| Component | Technology |
|-----------|------------|
| Data Collection | `pytrends`, Amazon PA-API |
| Database | PostgreSQL + SQLAlchemy |
| ML | scikit-learn, XGBoost |
| Dashboard | Streamlit |
| Scheduling | APScheduler |

## 🚀 Quick Start

### 1. Clone & Setup
```bash
git clone https://github.com/rammohanrediee/smart_phone-demand-forcasting.git
cd smart_phone-demand-forcasting
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Configure Database
```bash
# Create PostgreSQL database
CREATE DATABASE smartphone_demand;

# Copy and edit environment file
cp .env.example .env
# Edit .env with your credentials
```

### 3. Initialize Database
```bash
python scripts/seed_database.py
```

### 4. Collect Data
```bash
python -c "from src.collectors import GoogleTrendsCollector; c = GoogleTrendsCollector(); c.save_to_csv()"
```

## 📊 Demand Index Formula

```python
demand_index = (
    0.25 × search_score +    # Google Trends interest
    0.20 × review_score +    # Review momentum
    0.20 × rank_score +      # Category rank
    0.15 × rating_score +    # Star rating
    0.20 × price_score       # Price competitiveness
)
```

## 📁 Project Structure

```
├── config/settings.py       # Configuration & phone models
├── src/
│   ├── collectors/          # Data collection (Trends, Amazon)
│   ├── storage/             # Database models & services
│   ├── features/            # Feature engineering & demand index
│   ├── models/              # ML models
│   └── pipeline/            # Automation
├── dashboard/               # Streamlit app
├── notebooks/               # EDA & experiments
└── scripts/                 # Utility scripts
```

## 🔮 Phones Tracked

| Apple | Samsung S | Samsung A |
|-------|-----------|-----------|
| iPhone 16 | Galaxy S25 | Galaxy A56 5G |
| iPhone 16 Plus | Galaxy S25+ | Galaxy A36 5G |
| iPhone 16 Pro | Galaxy S25 Ultra | Galaxy A26 5G |
| iPhone 16 Pro Max | Galaxy S25 Edge | |

## 📈 Features

- ✅ Google Trends data collection
- ✅ PostgreSQL database with SQLAlchemy
- ✅ Feature scaling & normalization
- ✅ Demand index calculation
- 🔄 Amazon PA-API integration
- 🔄 Streamlit dashboard
- 🔄 Time series forecasting
- 🔄 Automated daily pipeline

## 📝 License

MIT License - feel free to use for your portfolio!

---

**Built as a portfolio project demonstrating real-world ML engineering practices.**
