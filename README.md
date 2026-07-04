# Supply Chain Intelligence Platform

AI-powered supply chain analytics dashboard built with Python & Streamlit.

## Features
- Auto-detects Excel sheets and column names (fuzzy matching)
- Demand Forecast (Linear Regression + Rolling Average)
- Stockout / Overstock / Dead Stock detection
- Lead Time risk analysis
- Business Health Score (0–100 gauge)
- Rule-based recommendation table
- AI Consultant Report via OpenAI-compatible API

## Setup

```bash
pip install -r requirements.txt
```

Configure your API key in `.env`:
```
AI_API_KEY=your_key_here
AI_API_URL=https://api.openai.com/v1/chat/completions
AI_MODEL=gpt-4o-mini
```

## Run

```bash
streamlit run app.py
```

## Project Structure

```
app.py                          # Main one-page Streamlit app
services/
  prediction_engine.py          # Demand forecast, stockout, overstock, dead stock, lead time
  scoring_engine.py             # Business health score (0-100)
  recommendation_engine.py      # Rule-based recommendation table
  ai_service.py                 # AI Cloud API integration
utils/
  excel_reader.py               # Excel parsing + fuzzy column mapping
  helpers.py                    # Formatting, coercion utilities
.env                            # API credentials (not committed)
requirements.txt
```

## Supported Column Names

The app uses fuzzy matching — these are examples of accepted names:

| Canonical     | Accepted variants                              |
|---------------|------------------------------------------------|
| product       | Product Name, Item, Goods                     |
| sku           | SKU, Item Code, Article, Part Number          |
| sales         | Sales, Qty Sold, Units Sold, Penjualan        |
| stock         | Stock, Inventory, On Hand, Closing Stock      |
| lead_time     | Lead Time, LT, Supplier Lead Time             |
| cost          | Cost, HPP, COGS, Unit Cost                    |
| selling_price | Selling Price, Price, Retail Price            |
