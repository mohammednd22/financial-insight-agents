# test_setup.py
import fastapi
import openai
import requests
from phi.agent import Agent

print("All packages imported successfully!")
print(f"FastAPI version: {fastapi.__version__}")
print(f"OpenAI version: {openai.__version__}")
print("Ready to build agents!")