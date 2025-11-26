import os
from dotenv import load_dotenv
from phi.agent import Agent
from phi.model.groq import Groq

load_dotenv()

stock_agent = Agent(
    name="Stock Analyzer",
    model=Groq(id="llama-3.1-8b-instant"),
    instructions=[
        "You are a financial analyst specializing in stock analysis.",
        "Provide clear, actionable insights about stocks.",
        "Always mention key metrics like P/E ratio, market cap relevance.",
        "End with a simple recommendation: BUY, SELL, or HOLD."
    ]
)

# Test it
if __name__ == "__main__":
    response = stock_agent.run("Analyze Apple (AAPL) stock for me")
    print(response.content)