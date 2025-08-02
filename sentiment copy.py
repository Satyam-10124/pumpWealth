import os
import logging
import json
from crewai import Agent, Task, Crew, LLM
from openai import OpenAI
import ccxt  # For crypto market data
import tweepy  # For Twitter sentiment analysis
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize OpenAI GPT-4 model

llm = LLM(
    model="gemini/gemini-2.5-pro",  # Using gemini-pro, adjust if needed
    api_key=os.getenv("GEMINI_API_KEY"),
    # You can add other llm configurations here, e.g., temperature
)
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

# Twitter API setup
twitter_auth = tweepy.OAuthHandler(os.getenv("TWITTER_API_KEY"), os.getenv("TWITTER_API_SECRET"))
twitter_auth.set_access_token(os.getenv("TWITTER_ACCESS_TOKEN"), os.getenv("TWITTER_ACCESS_SECRET"))
twitter_api = tweepy.API(twitter_auth)

# Market Analyst Agent
market_analyst = Agent(
    role="Market Analyst",
    goal="Analyze crypto market trends and volatility to provide insights.",
    backstory="A financial expert with deep knowledge of crypto markets and price trends.",
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm,
    humaninput=True
)

# Sentiment Analyst Agent
sentiment_analyst = Agent(
    role="Sentiment Analyst",
    goal="Analyze Twitter and news sentiment on major cryptocurrencies.",
    backstory="An AI-powered analyst skilled at extracting trends from Twitter data.",
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm
)

# Trade Execution Agent
trade_executor = Agent(
    role="Trade Executor",
    goal="Execute trades based on predefined AI-based strategy signals.",
    backstory="A seasoned trader bot that executes trades with precision.",
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm
)

# Risk Management Agent
risk_manager = Agent(
    role="Risk Manager",
    goal="Monitor portfolio risk and adjust stop-loss/take-profit levels.",
    backstory="A risk strategist ensuring optimal trade safety.",
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm
)

# Market Analysis Task
market_analysis_task = Task(
    description="Fetch market data from Binance and analyze price trends.",
    agent=market_analyst,
    expected_output="A detailed market trend report with price movements and volatility analysis."
)

# Sentiment Analysis Task
sentiment_analysis_task = Task(
    description="Analyze Twitter trends to detect bullish or bearish sentiment.",
    agent=sentiment_analyst,
    expected_output="A sentiment analysis report summarizing social media trends on crypto."
)

# Trade Execution Task
trade_execution_task = Task(
    description="Execute buy/sell orders based on market and sentiment analysis.",
    agent=trade_executor,
    expected_output="A log of executed trades with details of buy/sell signals and execution time."
)

# Risk Management Task
risk_management_task = Task(
    description="Analyze portfolio risk and suggest adjustments.",
    agent=risk_manager,
    expected_output="A risk assessment report with recommended stop-loss and take-profit levels."
)

# Assemble Crew
trading_crew = Crew(
    agents=[market_analyst, sentiment_analyst, trade_executor, risk_manager],
    tasks=[market_analysis_task, sentiment_analysis_task, trade_execution_task, risk_management_task],
    verbose=True
)

# Execute the Crew workflow
trading_crew.kickoff()