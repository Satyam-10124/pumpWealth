import tweepy
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Twitter API credentials
API_KEY = os.getenv("TWITTER_API_KEY")
API_SECRET = os.getenv("TWITTER_API_SECRET")
ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_SECRET")
BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN")

# Authenticate with Tweepy (v2 method)
client = tweepy.Client(
    bearer_token=BEARER_TOKEN,
    consumer_key=API_KEY,
    consumer_secret=API_SECRET,
    access_token=ACCESS_TOKEN,
    access_token_secret=ACCESS_TOKEN_SECRET
)

# Tweet text
tweet_text = "Hello, Twitter! 🚀 #TestingTwitterAPI #SatyamSinghal"

# Post the tweet
try:
    response = client.create_tweet(text=tweet_text)
    print(f"✅ Tweet posted successfully! URL: https://twitter.com/user/status/{response.data['id']}")
except tweepy.TweepyException as e:
    print(f"❌ Error posting tweet: {e}")