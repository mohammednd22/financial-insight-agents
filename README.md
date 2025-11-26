# Financial Analysis Agent System

Multi-agent AI system for comprehensive stock analysis. Uses Groq LLMs, Alpha Vantage for market data, and News API for sentiment.

## What It Does

- **4 Specialized Agents**: Fundamental, Technical, Sentiment analysts + Master advisor
- **Complete Analysis**: Real-time quotes, technical indicators, news sentiment
- **Smart Recommendations**: BUY/SELL/HOLD with confidence levels
- **Resilient**: API caching, fallback to mock data, handles rate limits

## Quick Start

```bash
# 1. Install
pip install phidata groq python-dotenv requests

# 2. Create .env file
GROQ_API_KEY=your_key
ALPHA_VANTAGE_API_KEY=your_key  # Optional
NEWS_API_KEY=your_key           # Optional

# 3. Run
python complete_financial_agent.py
```

## Get API Keys

- **Groq** (required): https://console.groq.com
- **Alpha Vantage** (recommended): https://www.alphavantage.co/support/#api-key
- **News API** (optional): https://newsapi.org/register

## Usage Examples

### Analyze Single Stock
```python
from complete_financial_agent import analyze_stock

result = analyze_stock("AAPL")
print(result)
```

### Compare Stocks
```python
from complete_financial_agent import compare_stocks

result = compare_stocks(["AAPL", "MSFT", "GOOGL"])
print(result)
```

### Individual Agents
```python
from complete_financial_agent import fundamental_agent

response = fundamental_agent.run("Analyze Tesla fundamentals")
print(response.content)
```

## Project Structure

```
financial-agent/
├── complete_financial_agent.py  # Main application
├── basic_agent.py               # Simple example
├── stock_data_agent.py          # Agent with tools
├── .env                         # API keys (create this)
└── README.md                    # This file
```

## Dependencies

```txt
phidata>=2.0.0
groq>=0.4.0
python-dotenv>=1.0.0
requests>=2.31.0
```

## How It Works

```
User Query → Master Agent
    ├→ Fundamental Agent → Alpha Vantage API
    ├→ Technical Agent → Alpha Vantage API
    └→ Sentiment Agent → News API
              ↓
    Synthesized Recommendation
```

**Features**: API caching (5min quotes, 1hr fundamentals), mock data fallback, rate limit handling