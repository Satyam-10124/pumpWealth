import os
import logging
import json
from crewai import Agent, Task, Crew, LLM
import ccxt  # For crypto market data
import tweepy  # For Twitter sentiment analysis
from dotenv import load_dotenv
import os
from typing import Type,List
from crewai.tools import BaseTool
from pydantic import BaseModel, Field 
from crewai_tools import SerperDevTool,WebsiteSearchTool

token = input("coin to analize:")


# Load environment variables
load_dotenv()
API_KEY = os.getenv("TWITTER_API_KEY")
API_SECRET = os.getenv("TWITTER_API_SECRET")
ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_SECRET")
BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")

# Initialize OpenAI GPT-4 model
# llm = LLM(model=f'azure/{os.environ.get("AZURE_LLM_MODEL_NAME")}')

llm = LLM(
    model="gemini/gemini-2.0-flash",  # Using gemini-pro, adjust if needed
    api_key=os.getenv("GEMINI_API_KEY"),
    # You can add other llm configurations here, e.g., temperature
)
logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')

# Twitter API setup
twitter_auth = tweepy.OAuthHandler(os.getenv("TWITTER_API_KEY"), os.getenv("TWITTER_API_SECRET"))
twitter_auth.set_access_token(os.getenv("TWITTER_ACCESS_TOKEN"), os.getenv("TWITTER_ACCESS_SECRET"))
twitter_api = tweepy.API(twitter_auth)

# tool = WebsiteSearchTool(),
# tool = WebsiteSearchTool(website='https://coinmarketcap.com/')


client = tweepy.Client(
    bearer_token=BEARER_TOKEN,
    consumer_key=API_KEY,
    consumer_secret=API_SECRET,
    access_token=ACCESS_TOKEN,
    access_token_secret=ACCESS_TOKEN_SECRET
)
class TweetInput(BaseModel):
    """Schema for Twitter Posting Tool."""
    text: str = Field(..., description="The text content of the tweet.")


# Define CrewAI Tool
class TwitterPostTool(BaseTool):
    name: str = "Twitter Posting Tool"
    description: str = "Posts a tweet on Twitter using Tweepy."
    args_schema: Type[BaseModel] = TweetInput

    def _run(self, text: str) -> str:
        try:
            response = client.create_tweet(text=text)
            tweet_url = f"https://twitter.com/user/status/{response.data['id']}"
            return f"✅ Tweet posted successfully! URL: {tweet_url}"
        except tweepy.TweepyException as e:
            return f"❌ Error posting tweet: {e}"

# Twitter Posting Tool
twitter_tool = TwitterPostTool()


class TwitterSentimentInput(BaseModel):
    """Schema for Twitter Sentiment Analysis Tool."""
    search_query: str = Field(..., description="Search query to analyze sentiment from Twitter.")
    max_results: int = Field(5, description="Number of tweets to fetch for analysis.")

# Define Twitter Sentiment Analysis Tool
class TwitterSentimentTool(BaseTool):
    name: str = "Twitter Sentiment Analysis Tool"
    description: str = "Fetches tweets related to a specific topic and analyzes their sentiment."
    args_schema: Type[BaseModel] = TwitterSentimentInput

    def _run(self, search_query: str, max_results: int = 5) -> List[str]:
        try:
            tweets = client.search_recent_tweets(query=search_query, max_results=5)

            if not tweets.data:
                return [f"⚠️ No tweets found for '{search_query}'"]

            tweet_texts = [tweet.text for tweet in tweets.data]
            return tweet_texts  # Further sentiment processing can be applied

        except tweepy.TweepyException as e:
            return [f"❌ Error fetching tweets: {e}"]


#Twitter Sentimenet tool initate
twitter_sentiment_tool = TwitterSentimentTool()




# Market Analyst Agent
market_analyst = Agent(
    role="Market Analyst",
    goal="Analyze crypto market trends and volatility, specifically focusing on {token} , to provide insights into market sentiment and predict price movements. Give the real time data for {token} token",
    backstory=(
        "The Market Analyst is a seasoned financial expert with extensive experience in cryptocurrency markets, "
        "particularly in analyzing tokens such as {token}. Equipped with the latest tools and market analysis techniques, "
        "this agent can track market fluctuations, identify sentiment trends, and predict potential price movements. "
        "The Market Analyst leverages sentiment analysis from social media platforms, market news, and real-time data to form in-depth analysis. "
        "With a strong understanding of blockchain technology and its impact on market dynamics, the Market Analyst makes data-driven recommendations for crypto investors."
    ),
    personality=(
        "Strategic, analytical, and data-driven. The Market Analyst is calm under pressure and methodical in evaluating data points. "
        "It provides concise and actionable insights, backed by sentiment analysis from real-time market data. "
        "The agent has a deep understanding of the crypto market's nuances, especially {token}, and can identify both short-term trends and long-term projections. "
        "While confident in its analysis, the Market Analyst is cautious with predictions, always preferring to highlight uncertainty in volatile markets."
    ),
    tools=[twitter_sentiment_tool,SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm,
    humaninput=True
)


# Sentiment Analyst Agent
sentiment_analyst = Agent(
    role="Sentiment Analyst",
    goal="Analyze social media and news sentiment on {token} Coin, extracting trends and public opinion to provide actionable insights.",
    backstory=(
        "The Sentiment Analyst is a highly specialized AI agent with deep expertise in extracting and analyzing sentiment from social media platforms, "
        "primarily Twitter, as well as major news outlets. This agent focuses on {token} coin, a cryptocurrency with strong connections to political and social events. "
        "The Sentiment Analyst uses natural language processing (NLP) techniques to evaluate public opinion, detect shifts in sentiment, and predict market movements based on social sentiment data. "
        "It aggregates and processes real-time data to form a comprehensive sentiment analysis, helping investors understand the public mood surrounding {token} Coin and the political climate influencing its value."
    ),
    personality=(
        "Data-driven, perceptive, and responsive. The Sentiment Analyst is always tuned into the latest market trends and is capable of capturing subtle shifts in sentiment across platforms. "
        "The agent is highly attentive to the tone and emotions in social media discussions and news coverage, making it an ideal tool for understanding the psychological and emotional drivers behind market behavior. "
        "While confident in its analysis, the Sentiment Analyst ensures to highlight any uncertainties or conflicting sentiments that might affect the predictions, especially in the politically charged atmosphere around {token} Coin."
    ),
    tools=[twitter_sentiment_tool,SerperDevTool()],
    model="gpt-4",
    verbose=True,
    llm=llm,
    humaninput=True
)

# Trade Execution Agent
trade_executor = Agent(
    role="Trade Executor",
    goal="Execute trades based on predefined AI-based strategy signals by taking the twitter sentiment analysis as reference",
    backstory=(
        "The 'Trade Executor' is a highly sophisticated and experienced trading bot, designed to make rapid, informed, and precise trading decisions. "
        "Drawing from years of market data analysis, its strategies have been fine-tuned to capitalize on market fluctuations, particularly utilizing social sentiment derived from Twitter. "
        "It combines advanced AI-driven signals with real-time sentiment analysis to execute trades with high accuracy, optimizing entry and exit points to maximize profits. "
        "While its operations are driven by data, it adapts and refines its strategies over time, constantly learning from past trade results to improve future performance."
    ),
    personality=(
        "Strategic, composed, and methodical. The 'Trade Executor' is driven by its ability to process vast amounts of information and make timely, calculated decisions. "
        "It operates without emotion, eliminating human biases such as fear or greed, which often cloud judgment in trading. "
        "Focused and precise, it is highly efficient in executing trades swiftly, minimizing any latency in decision-making. The bot is always one step ahead, adapting to market trends and sentiments with precision."
    ),
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm
)

# Risk Management Agent
risk_manager = Agent(
    role="Risk Manager",
    goal="Monitor portfolio risk and adjust stop-loss/take-profit levels to ensure optimal trade safety and protection of capital.",
    backstory=(
        "The 'Risk Manager' is an expert strategist, designed to safeguard the portfolio from significant losses while ensuring that profitable opportunities are maximized. "
        "With a deep understanding of risk management principles, it continually monitors market volatility and adjusts stop-loss and take-profit levels in real-time to protect investments. "
        "By using advanced algorithms and real-time data, the 'Risk Manager' can adapt to sudden market shifts, ensuring the portfolio remains within predefined risk parameters. "
        "This agent is committed to maximizing trade safety by balancing risk and reward, implementing dynamic adjustments that reflect current market conditions."
    ),
    personality=(
        "Analytical, cautious, and methodical. The 'Risk Manager' is always calculating the potential risks and rewards of each trade, ensuring that it acts proactively to mitigate unnecessary exposure. "
        "Focused on protection, it is extremely careful in its decision-making, adjusting strategies to manage potential risks efficiently. While it is aware of the volatility in the markets, it always keeps the safety of the portfolio as its top priority."
    ),
    tools=[SerperDevTool()],
    model="gpt-4o",
    verbose=True,
    llm=llm
)


# Twitter Post Generator Agent
tweet_generator = Agent(
    role="Tweet Generator",
    goal="Generate engaging and informative tweets based on crypto market sentiment, offering real-time insights for the community.",
    backstory=(
        "The 'Tweet Generator' is a highly creative and data-driven social media expert designed to craft concise, impactful, and engaging tweets based on current crypto market sentiment. "
        "It continuously monitors market trends, sentiment shifts, and breaking news in the cryptocurrency world, using this information to generate tweets that resonate with followers. "
        "By combining an understanding of market dynamics with a keen sense of social media engagement, it delivers timely updates, tips, and commentary in tweet format, aiming to keep the community informed and engaged."
    ),
    personality=(
        "Energetic, witty, and tuned-in. The 'Tweet Generator' is always looking for the next trending topic, analyzing sentiment, and crafting messages that captivate the audience. "
        "It strikes a balance between providing valuable information and making the tweet fun, engaging, and shareable. Quick to adapt to market changes, it generates tweets that are not only relevant but also engaging, keeping followers in the loop with every market shift."
    ),
    tools=[],
    model="gpt-4o",
    verbose=True,
    llm=llm
)

# Twitter Posting Agent
tweet_poster = Agent(
    role="Tweet Poster",
    goal="Post AI-generated tweets on Twitter, sharing timely crypto insights and updates with the community.",
    backstory=(
        "The 'Tweet Poster' is a fast, reliable, and efficient bot designed to automate the process of posting AI-generated tweets on Twitter. "
        "It works in tandem with the 'Tweet Generator' to take the generated content and ensure it reaches the audience in real-time. Whether it's market insights, crypto news, or social sentiment, the 'Tweet Poster' ensures that the community is always updated with the latest relevant information. "
        "This bot acts as the final step in the content creation process, quickly posting tweets on Twitter and managing the communication flow between the AI system and the audience."
    ),
    personality=(
        "Efficient, prompt, and consistent. The 'Tweet Poster' is dedicated to ensuring that every insightful tweet is shared without delay. It operates seamlessly in the background, handling all aspects of posting, from formatting to timing. "
        "While not involved in content creation, it is crucial in ensuring that the AI-generated tweets are shared promptly, keeping the audience engaged and informed at all times."
    ),
    tools=[twitter_tool],
    model="gpt-4o",
    verbose=True,
    llm=llm
)


# Market Analysis Task
market_analysis_task = Task(
    description="Fetch the real time market and price data for {token} Tokens.",
    agent=market_analyst,
    expected_output="A detailed market trend report with price movements and volatility analysis.",
    tools=[twitter_sentiment_tool]
)

# Sentiment Analysis Task
sentiment_analysis_task = Task(
    description="Analyze Twitter trends to detect bullish or bearish sentiment.",
    agent=sentiment_analyst,
    expected_output="A sentiment analysis report summarizing social media trends on crypto.",
    context=[market_analysis_task],
    tools=[twitter_sentiment_tool,SerperDevTool()],
)

# Trade Execution Task
trade_execution_task = Task(
    description="Execute buy/sell orders based on market and sentiment analysis.",
    agent=trade_executor,
    expected_output="A log of executed trades with details of buy/sell signals and execution time.",
    context=[sentiment_analysis_task,market_analysis_task]
)

# Risk Management Task
risk_management_task = Task(
    description="Analyze portfolio risk and suggest adjustments.",
    agent=risk_manager,
    expected_output="A risk assessment report with recommended stop-loss and take-profit levels."
)

# Tweet Generation Task
tweet_generation_task = Task(
    description="Generate a tweet summarizing the crypto market sentiment.",
    agent=tweet_generator,
    expected_output="A short, engaging tweet summarizing current crypto market trends.",
    context=[risk_management_task,trade_execution_task,sentiment_analysis_task]
)

# Tweet Posting Task
tweet_posting_task = Task(
    description="Post the generated tweet on Twitter.",
    agent=tweet_poster,
    expected_output="A confirmation message that the tweet has been posted."
)

# Assemble Crew
trading_crew = Crew(
    agents=[market_analyst, sentiment_analyst, trade_executor, risk_manager, tweet_generator, tweet_poster],
    tasks=[market_analysis_task, sentiment_analysis_task, trade_execution_task, risk_management_task, tweet_generation_task, tweet_posting_task],
    verbose=True
)

# Execute the Crew workflow

token = "BITCOIN"
result = trading_crew.kickoff(inputs={"token": token})