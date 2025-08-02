import tweepy
import os
import pandas as pd
from dotenv import load_dotenv
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Load environment variables
load_dotenv()

# Twitter API credentials (from .env file)
API_KEY = os.getenv("TWITTER_API_KEY")
API_SECRET = os.getenv("TWITTER_API_SECRET")
ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_SECRET")

# Authenticate with Twitter API
auth = tweepy.OAuthHandler(API_KEY, API_SECRET)
auth.set_access_token(ACCESS_TOKEN, ACCESS_TOKEN_SECRET)
api = tweepy.API(auth, wait_on_rate_limit=True)

# Initialize Sentiment Analyzer
analyzer = SentimentIntensityAnalyzer()

# Function to fetch tweets
def get_tweets(keyword, count=1):
    tweets = []
    try:
        for tweet in tweepy.Cursor(api.search_tweets, q=keyword, lang="en", tweet_mode="extended").items(count):
            tweets.append(tweet.full_text)
    except Exception as e:
        print(f"Error fetching tweets: {e}")
    return tweets

# Function to analyze sentiment
def analyze_sentiment(tweets):
    results = []
    for tweet in tweets:
        sentiment = analyzer.polarity_scores(tweet)
        results.append({
            "tweet": tweet,
            "positive": sentiment["pos"],
            "neutral": sentiment["neu"],
            "negative": sentiment["neg"],
            "compound": sentiment["compound"]
        })
    return results

# Main function
def main():
    crypto_keywords = ["$BTC", "$ETH", "Bitcoin", "Ethereum", "crypto"]
    all_results = []

    for keyword in crypto_keywords:
        print(f"\nFetching tweets for {keyword}...")
        tweets = get_tweets(keyword, count=50)
        sentiment_results = analyze_sentiment(tweets)
        all_results.extend(sentiment_results)

    # Convert results to DataFrame
    df = pd.DataFrame(all_results)
    
    # Save to CSV for further analysis
    df.to_csv("crypto_sentiment.csv", index=False)
    print("\nSentiment analysis completed! Data saved in 'crypto_sentiment.csv'.")

if __name__ == "__main__":
    main()