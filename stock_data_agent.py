import os
import requests
from dotenv import load_dotenv
from phi.agent import Agent
from phi.model.groq import Groq
from phi.tools import Toolkit

load_dotenv()

def get_stock_data(symbol: str) -> str:
    """ Get real stock data from Alpha Vantage API """
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        return f"No API key found. Using mock data for {symbol}: Price: $150, P/E: 25, Market Cap: $2.5T"

    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}"

    try:
        response = requests.get(url)
        data = response.json()
        quote = data.get("Global Quote", {})
        
        price = quote.get("05. price", "N/A")
        change = quote.get("09. change", "N/A")
        change_percent = quote.get("10. change percent", "N/A")
        
        return f"Stock: {symbol}, Price: ${price}, Change: {change} ({change_percent})"
    except:
        return f"Error fetching data for {symbol}"
    

# Create agent with stock data tool
stock_agent = Agent(
    name="Smart Stock Analyzer",
    model=Groq(id="llama-3.1-8b-instant"),
    tools=[get_stock_data],
    instructions=[
        "You are a financial analyst. Always get real stock data first using the get_stock_data tool.",
        "Analyze the current price, changes, and provide context.",
        "Give a clear BUY/SELL/HOLD recommendation with reasoning."
    ]
)

if __name__ == "__main__":
    response = stock_agent.run("Analyze Tesla (TSLA) stock for me")
    print(response.content)
    
