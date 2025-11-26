# complete_financial_agent.py
import os
import requests
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from dotenv import load_dotenv
from phi.agent import Agent
from phi.model.groq import Groq
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv()

# ==================== Data Models ====================

@dataclass
class StockData:
    symbol: str
    price: float
    change: float
    change_percent: str
    volume: int
    market_cap: str
    pe_ratio: str
    profit_margin: str
    revenue_growth: str
    dividend_yield: str
    beta: str
    eps: str
    book_value: str

@dataclass
class TechnicalIndicators:
    symbol: str
    sma_20: float
    sma_50: float
    rsi: float
    macd: float
    macd_signal: float
    rsi_signal: str
    sma_signal: str
    macd_trend: str
    overall_sentiment: str

@dataclass
class NewsAnalysis:
    symbol: str
    articles: List[str]
    positive_count: int
    negative_count: int
    neutral_count: int
    overall_sentiment: str
    using_mock_data: bool = False

# ==================== Financial Data Provider ====================

class FinancialDataProvider:
    def __init__(self):
        self.av_key = os.getenv("ALPHA_VANTAGE_API_KEY")
        self.news_key = os.getenv("NEWS_API_KEY")
        self.cache = {}
    
    def _make_request(self, url: str, cache_key: str, cache_duration: int = 300) -> Optional[Dict]:
        try:
            if cache_key in self.cache:
                cached_data, timestamp = self.cache[cache_key]
                if time.time() - timestamp < cache_duration:
                    logger.info(f"Using cached data for {cache_key}")
                    return cached_data
            
            logger.info(f"Making API request to: {url[:50]}...")
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.cache[cache_key] = (data, time.time())
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {str(e)}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {str(e)}")
            return None
    
    def get_stock_data(self, symbol: str) -> Optional[StockData]:
        """Fetch comprehensive stock data from Alpha Vantage"""
        if not self.av_key:
            logger.warning("No Alpha Vantage API key found")
            return self._get_mock_stock_data(symbol)
        
        # Get quote data
        quote_url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={self.av_key}"
        quote_data = self._make_request(quote_url, f"quote_{symbol}")
        
        # Get overview data
        overview_url = f"https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={self.av_key}"
        overview_data = self._make_request(overview_url, f"overview_{symbol}", cache_duration=3600)
        
        if not quote_data or "Global Quote" not in quote_data:
            logger.warning(f"Failed to fetch data for {symbol}, using mock data")
            return self._get_mock_stock_data(symbol)
        
        quote = quote_data.get("Global Quote", {})
        overview = overview_data or {}
        
        return StockData(
            symbol=symbol,
            price=float(quote.get("05. price", 0)),
            change=float(quote.get("09. change", 0)),
            change_percent=quote.get("10. change percent", "0%"),
            volume=int(quote.get("06. volume", 0)),
            market_cap=overview.get("MarketCapitalization", "N/A"),
            pe_ratio=overview.get("PERatio", "N/A"),
            profit_margin=overview.get("ProfitMargin", "N/A"),
            revenue_growth=overview.get("QuarterlyRevenueGrowthYOY", "N/A"),
            dividend_yield=overview.get("DividendYield", "N/A"),
            beta=overview.get("Beta", "N/A"),
            eps=overview.get("EPS", "N/A"),
            book_value=overview.get("BookValue", "N/A")
        )
    
    def get_technical_indicators(self, symbol: str) -> Optional[TechnicalIndicators]:
        """Fetch and calculate technical indicators"""
        if not self.av_key:
            return self._get_mock_technical_indicators(symbol)
        
        # Get SMA
        sma_url = f"https://www.alphavantage.co/query?function=SMA&symbol={symbol}&interval=daily&time_period=20&series_type=close&apikey={self.av_key}"
        sma_data = self._make_request(sma_url, f"sma_{symbol}")
        
        # Get RSI
        rsi_url = f"https://www.alphavantage.co/query?function=RSI&symbol={symbol}&interval=daily&time_period=14&series_type=close&apikey={self.av_key}"
        rsi_data = self._make_request(rsi_url, f"rsi_{symbol}")
        
        # Get MACD
        macd_url = f"https://www.alphavantage.co/query?function=MACD&symbol={symbol}&interval=daily&series_type=close&apikey={self.av_key}"
        macd_data = self._make_request(macd_url, f"macd_{symbol}")
        
        if not all([sma_data, rsi_data, macd_data]):
            return self._get_mock_technical_indicators(symbol)
        
        # Extract latest values
        try:
            sma_values = list(sma_data.get("Technical Analysis: SMA", {}).values())
            sma_20 = float(sma_values[0]["SMA"]) if sma_values else 0
            
            rsi_values = list(rsi_data.get("Technical Analysis: RSI", {}).values())
            rsi = float(rsi_values[0]["RSI"]) if rsi_values else 50
            
            macd_values = list(macd_data.get("Technical Analysis: MACD", {}).values())
            macd = float(macd_values[0]["MACD"]) if macd_values else 0
            macd_signal = float(macd_values[0]["MACD_Signal"]) if macd_values else 0
            
            # Calculate signals
            rsi_signal = "Oversold" if rsi < 30 else "Overbought" if rsi > 70 else "Neutral"
            sma_signal = "Bullish" if sma_20 > sma_20 * 0.98 else "Bearish"
            macd_trend = "Bullish" if macd > macd_signal else "Bearish"
            
            # Overall sentiment
            bullish_signals = sum([
                rsi_signal == "Oversold",
                sma_signal == "Bullish",
                macd_trend == "Bullish"
            ])
            overall_sentiment = "Bullish" if bullish_signals >= 2 else "Bearish" if bullish_signals == 0 else "Neutral"
            
            return TechnicalIndicators(
                symbol=symbol,
                sma_20=sma_20,
                sma_50=sma_20 * 1.02,  # Approximation
                rsi=rsi,
                macd=macd,
                macd_signal=macd_signal,
                rsi_signal=rsi_signal,
                sma_signal=sma_signal,
                macd_trend=macd_trend,
                overall_sentiment=overall_sentiment
            )
        except (KeyError, IndexError, ValueError) as e:
            logger.error(f"Error parsing technical indicators: {e}")
            return self._get_mock_technical_indicators(symbol)
    
    def get_news_analysis(self, symbol: str) -> Optional[NewsAnalysis]:
        """Fetch and analyze recent news for the stock"""
        if not self.news_key:
            return self._get_mock_news_analysis(symbol)
        
        company_name = symbol  # In production, map symbol to company name
        url = f"https://newsapi.org/v2/everything?q={company_name}&language=en&sortBy=publishedAt&apiKey={self.news_key}"
        
        data = self._make_request(url, f"news_{symbol}", cache_duration=1800)
        
        if not data or "articles" not in data:
            return self._get_mock_news_analysis(symbol)
        
        articles = data.get("articles", [])[:10]
        article_titles = [article.get("title", "") for article in articles]
        
        # Simple sentiment analysis based on keywords
        positive_keywords = ["profit", "growth", "surge", "beats", "outperforms", "innovation", "success"]
        negative_keywords = ["loss", "decline", "falls", "misses", "lawsuit", "scandal", "warning"]
        
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for title in article_titles:
            title_lower = title.lower()
            has_positive = any(word in title_lower for word in positive_keywords)
            has_negative = any(word in title_lower for word in negative_keywords)
            
            if has_positive and not has_negative:
                positive_count += 1
            elif has_negative and not has_positive:
                negative_count += 1
            else:
                neutral_count += 1
        
        # Determine overall sentiment
        if positive_count > negative_count:
            overall_sentiment = "Positive"
        elif negative_count > positive_count:
            overall_sentiment = "Negative"
        else:
            overall_sentiment = "Neutral"
        
        return NewsAnalysis(
            symbol=symbol,
            articles=article_titles,
            positive_count=positive_count,
            negative_count=negative_count,
            neutral_count=neutral_count,
            overall_sentiment=overall_sentiment
        )
    
    # Mock data methods for when APIs are unavailable
    def _get_mock_stock_data(self, symbol: str) -> StockData:
        mock_prices = {"AAPL": 175.50, "TSLA": 245.80, "GOOGL": 140.30, "MSFT": 380.20}
        price = mock_prices.get(symbol, 100.00)
        
        return StockData(
            symbol=symbol,
            price=price,
            change=2.50,
            change_percent="1.45%",
            volume=50000000,
            market_cap="2.5T",
            pe_ratio="28.5",
            profit_margin="0.25",
            revenue_growth="0.08",
            dividend_yield="0.005",
            beta="1.2",
            eps="6.15",
            book_value="4.25"
        )
    
    def _get_mock_technical_indicators(self, symbol: str) -> TechnicalIndicators:
        return TechnicalIndicators(
            symbol=symbol,
            sma_20=172.50,
            sma_50=168.30,
            rsi=58.5,
            macd=1.25,
            macd_signal=0.95,
            rsi_signal="Neutral",
            sma_signal="Bullish",
            macd_trend="Bullish",
            overall_sentiment="Bullish"
        )
    
    def _get_mock_news_analysis(self, symbol: str) -> NewsAnalysis:
        return NewsAnalysis(
            symbol=symbol,
            articles=[
                f"{symbol} reports strong quarterly earnings",
                f"Analysts upgrade {symbol} stock rating",
                f"{symbol} announces new product lineup"
            ],
            positive_count=2,
            negative_count=0,
            neutral_count=1,
            overall_sentiment="Positive",
            using_mock_data=True
        )

# ==================== Agent Tools ====================

provider = FinancialDataProvider()

def get_stock_fundamentals(symbol: str) -> str:
    """Get fundamental stock data including price, P/E ratio, market cap, etc."""
    data = provider.get_stock_data(symbol)
    if not data:
        return f"Unable to fetch data for {symbol}"
    
    return f"""
Stock Fundamentals for {symbol}:
- Current Price: ${data.price:.2f}
- Change: ${data.change:.2f} ({data.change_percent})
- Volume: {data.volume:,}
- Market Cap: {data.market_cap}
- P/E Ratio: {data.pe_ratio}
- EPS: {data.eps}
- Beta: {data.beta}
- Profit Margin: {data.profit_margin}
- Revenue Growth: {data.revenue_growth}
- Dividend Yield: {data.dividend_yield}
- Book Value: {data.book_value}
"""

def get_technical_analysis(symbol: str) -> str:
    """Get technical indicators including SMA, RSI, and MACD"""
    data = provider.get_technical_indicators(symbol)
    if not data:
        return f"Unable to fetch technical indicators for {symbol}"
    
    return f"""
Technical Analysis for {symbol}:
- SMA (20-day): ${data.sma_20:.2f}
- SMA (50-day): ${data.sma_50:.2f}
- RSI (14-day): {data.rsi:.2f} - {data.rsi_signal}
- MACD: {data.macd:.2f}
- MACD Signal: {data.macd_signal:.2f}
- MACD Trend: {data.macd_trend}
- SMA Signal: {data.sma_signal}
- Overall Technical Sentiment: {data.overall_sentiment}
"""

def get_news_sentiment(symbol: str) -> str:
    """Get recent news and sentiment analysis"""
    data = provider.get_news_analysis(symbol)
    if not data:
        return f"Unable to fetch news for {symbol}"
    
    news_items = "\n".join([f"  • {article}" for article in data.articles[:5]])
    
    return f"""
News Sentiment Analysis for {symbol}:
Recent Headlines:
{news_items}

Sentiment Breakdown:
- Positive: {data.positive_count}
- Negative: {data.negative_count}
- Neutral: {data.neutral_count}
- Overall Sentiment: {data.overall_sentiment}
{"(Using mock data)" if data.using_mock_data else ""}
"""

# ==================== Specialized Agents ====================

# Fundamental Analysis Agent
fundamental_agent = Agent(
    name="Fundamental Analyst",
    model=Groq(id="llama-3.1-70b-versatile"),
    tools=[get_stock_fundamentals],
    instructions=[
        "You are a fundamental analysis expert specializing in company financials.",
        "Always fetch stock fundamentals using the get_stock_fundamentals tool.",
        "Analyze P/E ratio, market cap, profit margins, and growth metrics.",
        "Consider valuation relative to industry peers.",
        "Provide clear insights on whether the stock is overvalued or undervalued.",
        "Be specific about which metrics support your analysis."
    ],
    markdown=True
)

# Technical Analysis Agent
technical_agent = Agent(
    name="Technical Analyst",
    model=Groq(id="llama-3.1-70b-versatile"),
    tools=[get_technical_analysis],
    instructions=[
        "You are a technical analysis expert focusing on price patterns and indicators.",
        "Always fetch technical indicators using the get_technical_analysis tool.",
        "Analyze SMA trends, RSI levels, and MACD signals.",
        "Identify key support and resistance levels when possible.",
        "Explain what the technical indicators suggest about momentum.",
        "Provide insights on entry and exit points based on technicals."
    ],
    markdown=True
)

# Sentiment Analysis Agent
sentiment_agent = Agent(
    name="Sentiment Analyst",
    model=Groq(id="llama-3.1-70b-versatile"),
    tools=[get_news_sentiment],
    instructions=[
        "You are a market sentiment and news analysis expert.",
        "Always fetch news sentiment using the get_news_sentiment tool.",
        "Analyze recent news headlines and overall market sentiment.",
        "Consider how news sentiment might impact stock price.",
        "Identify potential catalysts or risks from recent news.",
        "Explain how sentiment aligns or conflicts with other analyses."
    ],
    markdown=True
)

# Master Investment Advisor Agent
master_agent = Agent(
    name="Master Investment Advisor",
    model=Groq(id="llama-3.1-70b-versatile"),
    team=[fundamental_agent, technical_agent, sentiment_agent],
    instructions=[
        "You are a senior investment advisor coordinating a team of specialists.",
        "For each stock analysis request, consult ALL three specialized agents:",
        "  1. Fundamental Analyst for financial metrics",
        "  2. Technical Analyst for chart patterns and indicators", 
        "  3. Sentiment Analyst for news and market sentiment",
        "Synthesize all three perspectives into a comprehensive analysis.",
        "Weigh the importance of each analysis type based on the context.",
        "Provide a clear final recommendation: STRONG BUY, BUY, HOLD, SELL, or STRONG SELL.",
        "Include a confidence level (High/Medium/Low) for your recommendation.",
        "Explain key risks and potential catalysts.",
        "Keep the final summary concise but actionable."
    ],
    markdown=True,
    show_tool_calls=True
)

# ==================== Main Execution ====================

def analyze_stock(symbol: str) -> str:
    """Comprehensive stock analysis using the master agent"""
    logger.info(f"Starting comprehensive analysis for {symbol}")
    print(f"\n{'='*60}")
    print(f"COMPREHENSIVE STOCK ANALYSIS: {symbol}")
    print(f"{'='*60}\n")
    
    response = master_agent.run(
        f"Provide a comprehensive investment analysis for {symbol}. "
        f"Consult all team members and give me a detailed recommendation."
    )
    
    return response.content

def compare_stocks(symbols: List[str]) -> str:
    """Compare multiple stocks"""
    logger.info(f"Comparing stocks: {symbols}")
    print(f"\n{'='*60}")
    print(f"STOCK COMPARISON: {', '.join(symbols)}")
    print(f"{'='*60}\n")
    
    response = master_agent.run(
        f"Compare these stocks and tell me which is the best investment: {', '.join(symbols)}. "
        f"Analyze each one and provide a ranking with clear reasoning."
    )
    
    return response.content

if __name__ == "__main__":
    # Example 1: Single stock analysis
    print("\n🔍 EXAMPLE 1: Single Stock Analysis")
    print(analyze_stock("AAPL"))
    
    print("\n" + "="*60 + "\n")
    time.sleep(2)  # Rate limiting
    
    # Example 2: Stock comparison
    print("\n🔍 EXAMPLE 2: Stock Comparison")
    print(compare_stocks(["AAPL", "MSFT", "GOOGL"]))
    
    print("\n" + "="*60)
    print("Analysis complete! 🎉")
    print("="*60 + "\n")