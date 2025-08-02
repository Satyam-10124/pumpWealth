#!/usr/bin/env python
import os
import logging
import json
import requests
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from crewai import Agent, Task, Crew, Process, LLM
from crewai_tools import SerperDevTool
from langchain.tools import StructuredTool, BaseTool
from dotenv import load_dotenv

# Setup Environment and Logging
load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize LLM
llm = LLM(
    model="gemini/gemini-2.5-pro",  # Using Gemini 2.0 Flash as specified
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.2  # Lower temperature for more factual and consistent analysis
)

# Data Models for structured outputs
class TokenBasics(BaseModel):
    name: str = Field(..., description="Token name")
    symbol: str = Field(..., description="Token symbol")
    contract_address: str = Field(..., description="Contract address of the token")
    launch_time: str = Field(..., description="Launch time in ISO format")
    initial_liquidity: float = Field(..., description="Initial liquidity in USD")
    initial_market_cap: float = Field(..., description="Initial market capitalization in USD")
    current_price: float = Field(..., description="Current price in USD")

class FundamentalAnalysis(BaseModel):
    tokenomics_score: int = Field(..., ge=1, le=100, description="Score for tokenomics quality (1-100)")
    contract_security_score: int = Field(..., ge=1, le=100, description="Score for contract security (1-100)")
    creator_credibility: int = Field(..., ge=1, le=100, description="Score for creator's credibility (1-100)")
    market_positioning: int = Field(..., ge=1, le=100, description="Score for market positioning (1-100)")
    overall_fundamental_score: int = Field(..., ge=1, le=100, description="Overall fundamental score (1-100)")
    key_findings: List[str] = Field(..., description="Key findings from fundamental analysis")
    red_flags: List[str] = Field(..., description="Red flags identified in token structure or creator history")

class SentimentAnalysis(BaseModel):
    social_engagement_score: int = Field(..., ge=1, le=100, description="Score for social media engagement (1-100)")
    meme_quality_score: int = Field(..., ge=1, le=100, description="Score for meme quality and viral potential (1-100)")
    community_growth_rate: int = Field(..., ge=1, le=100, description="Score for community growth rate (1-100)")
    influencer_mentions: int = Field(..., ge=0, description="Number of influencer mentions detected")
    overall_sentiment_score: int = Field(..., ge=1, le=100, description="Overall sentiment score (1-100)")
    key_sentiment_drivers: List[str] = Field(..., description="Key drivers behind sentiment score")
    trending_potential: int = Field(..., ge=1, le=100, description="Score for potential to trend (1-100)")

class RiskAssessment(BaseModel):
    rug_pull_probability: int = Field(..., ge=1, le=100, description="Probability of rug pull (1-100)")
    scam_indicators: List[str] = Field(..., description="Indicators of potential scam")
    manipulation_risk: int = Field(..., ge=1, le=100, description="Risk of market manipulation (1-100)")
    technical_vulnerabilities: List[str] = Field(..., description="Technical vulnerabilities identified")
    overall_safety_score: int = Field(..., ge=1, le=100, description="Overall safety score (higher is safer)")
    risk_mitigation_advice: List[str] = Field(..., description="Advice to mitigate identified risks")

class TokenAnalysisReport(BaseModel):
    token_basics: TokenBasics = Field(..., description="Basic token information")
    fundamental_analysis: FundamentalAnalysis = Field(..., description="Fundamental analysis results")
    sentiment_analysis: SentimentAnalysis = Field(..., description="Sentiment analysis results")
    risk_assessment: RiskAssessment = Field(..., description="Risk assessment results")
    composite_score: int = Field(..., ge=1, le=100, description="Overall investment attractiveness score (1-100)")
    investment_recommendation: str = Field(..., description="Final investment recommendation")
    confidence_rating: int = Field(..., ge=1, le=100, description="Confidence rating in the analysis (1-100)")
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat(), description="Analysis timestamp")

# Initialize API configuration
MORALIS_API_KEY = os.getenv("MORALIS_API_KEY")
BASE_URL = "https://solana-gateway.moralis.io"
WALLET_ADDRESS = "GAAvPFgjEEQV38fmtSQ4AyurnEVUTjyYdAHdMj5ESwKo"  # Default wallet for analysis
SAMPLE_TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC on Solana

# API Headers
headers = {
    "Content-Type": "application/json",
    "X-API-Key": MORALIS_API_KEY
} if MORALIS_API_KEY else {}

# Initialize Tools
serper_tool = SerperDevTool(api_key=os.environ.get("SERPER_API_KEY"))

# Custom tools for memecoin analysis

# Moralis API Tools (verified working endpoints)
class PumpFunScraperTool:
    """Tool to scrape pump.fun for new token listings and data"""
    
    def get_latest_tokens(self, limit=5):
        """Simulates getting latest tokens from pump.fun"""
        # In a real implementation, this would use web scraping or API calls
        # This is a placeholder that returns mock data
        current_time = datetime.now().isoformat()
        
        # Sample mock data
        return [
            {
                "name": "PepeRocket",
                "symbol": "PRKT",
                "contract": "0x1234567890abcdef1234567890abcdef12345678",
                "launch_time": current_time,
                "initial_liquidity": 25000.0,
                "initial_mcap": 50000.0,
                "current_price": 0.0000012
            },
            {
                "name": "MoonDoge",
                "symbol": "MDOGE",
                "contract": "0xabcdef1234567890abcdef1234567890abcdef12",
                "launch_time": current_time,
                "initial_liquidity": 15000.0,
                "initial_mcap": 30000.0,
                "current_price": 0.0000008
            },
            # Add more mock tokens as needed
        ]

    def get_token_details(self, contract_address):
        """Simulates getting detailed token info from pump.fun"""
        # This would be an API call in real implementation
        return {
            "name": "PepeRocket",
            "symbol": "PRKT",
            "contract": contract_address,
            "creator": "0x9876543210fedcba9876543210fedcba98765432",
            "launch_time": datetime.now().isoformat(),
            "initial_liquidity": 25000.0,
            "initial_mcap": 50000.0,
            "current_price": 0.0000012,
            "holders": 156,
            "transactions": 287
        }

class SocialMediaAnalyzerTool:
    """Tool to analyze social media for token mentions and sentiment"""
    
    def get_social_mentions(self, token_symbol, hours=24):
        """Simulates getting social media mentions for a token"""
        # In a real implementation, this would use Twitter/X API, Telegram scraping, etc.
        return {
            "twitter_mentions": 152,
            "telegram_mentions": 87,
            "discord_mentions": 43,
            "sentiment_score": 78,  # 0-100 scale
            "trending_score": 65,   # 0-100 scale
            "top_influencers": ["crypto_whale", "meme_master", "token_guru"]
        }

# Initialize custom tools
# Initialize custom tools
pump_fun_tool = PumpFunScraperTool()
social_analyzer_tool = SocialMediaAnalyzerTool()

# Initialize Moralis API tools
class MoralisTools:
    @staticmethod
    def get_new_pumpfun_tokens():
        def _get_new_pumpfun_tokens(limit: str = "100") -> dict:
            """Get newly listed tokens on pump.fun with specified limit"""
            url = f"{BASE_URL}/token/mainnet/exchange/pumpfun/new"
            params = {"limit": limit}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_new_pumpfun_tokens,
            name="get_new_pumpfun_tokens",
            description="Get newly listed tokens on pump.fun. Specify limit parameter to control number of results."
        )
    
    @staticmethod
    def get_graduated_tokens():
        def _get_graduated_tokens(limit: str = "50") -> dict:
            """Get graduated tokens on pump.fun with specified limit"""
            url = f"{BASE_URL}/token/mainnet/exchange/pumpfun/graduated"
            params = {"limit": limit}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_graduated_tokens,
            name="get_graduated_tokens",
            description="Get graduated tokens on pump.fun. These are tokens that have successfully moved beyond the initial phase."
        )
    
    @staticmethod
    def get_bonding_tokens():
        def _get_bonding_tokens(limit: str = "50") -> dict:
            """Get bonding tokens on pump.fun with specified limit"""
            url = f"{BASE_URL}/token/mainnet/exchange/pumpfun/bonding"
            params = {"limit": limit}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_bonding_tokens,
            name="get_bonding_tokens",
            description="Get bonding tokens on pump.fun. These are tokens in the bonding curve phase."
        )
    
    @staticmethod
    def get_wallet_tokens():
        def _get_wallet_tokens(wallet_address: str = WALLET_ADDRESS) -> dict:
            """Get tokens held in a wallet"""
            url = f"{BASE_URL}/account/mainnet/{wallet_address}/tokens"
            try:
                response = requests.get(url, headers=headers)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_wallet_tokens,
            name="get_wallet_tokens",
            description="Get all tokens held in a Solana wallet. Provide wallet address as parameter."
        )
    
    @staticmethod
    def get_wallet_balance():
        def _get_wallet_balance(wallet_address: str = WALLET_ADDRESS) -> dict:
            """Get SOL balance of a wallet"""
            url = f"{BASE_URL}/account/mainnet/{wallet_address}/balance"
            try:
                response = requests.get(url, headers=headers)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_wallet_balance,
            name="get_wallet_balance",
            description="Get SOL balance of a Solana wallet. Provide wallet address as parameter."
        )
    
    @staticmethod
    def get_wallet_portfolio():
        def _get_wallet_portfolio(wallet_address: str = WALLET_ADDRESS) -> dict:
            """Get portfolio information for a wallet"""
            url = f"{BASE_URL}/account/mainnet/{wallet_address}/portfolio"
            try:
                response = requests.get(url, headers=headers)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_wallet_portfolio,
            name="get_wallet_portfolio",
            description="Get complete portfolio information for a Solana wallet including token balances. Provide wallet address as parameter."
        )
    
    @staticmethod
    def get_nft_holdings():
        def _get_nft_holdings(wallet_address: str = WALLET_ADDRESS, limit: str = "50") -> dict:
            """Get NFTs held in a wallet"""
            url = f"{BASE_URL}/account/mainnet/{wallet_address}/nft"
            params = {"limit": limit}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_nft_holdings,
            name="get_nft_holdings",
            description="Get NFTs held in a Solana wallet. Provide wallet address and limit as parameters."
        )
    
    @staticmethod
    def get_token_metadata():
        def _get_token_metadata(token_address: str) -> dict:
            """Get metadata for a token"""
            url = f"{BASE_URL}/token/mainnet/{token_address}/metadata"
            try:
                response = requests.get(url, headers=headers)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_token_metadata,
            name="get_token_metadata",
            description="Get metadata for a Solana token. Provide token address as parameter."
        )
    
    @staticmethod
    def get_token_price():
        def _get_token_price(token_address: str) -> dict:
            """Get price information for a token"""
            url = f"{BASE_URL}/token/mainnet/{token_address}/price"
            try:
                response = requests.get(url, headers=headers)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_token_price,
            name="get_token_price",
            description="Get price information for a Solana token including USD price. Provide token address as parameter."
        )
    
    @staticmethod
    def get_token_swaps():
        def _get_token_swaps(token_address: str, limit: str = "100", order: str = "DESC") -> dict:
            """Get swap transactions for a token"""
            url = f"{BASE_URL}/token/mainnet/{token_address}/swaps"
            params = {"limit": limit, "order": order}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_token_swaps,
            name="get_token_swaps",
            description="Get swap transactions for a Solana token. Provide token address, limit and order parameters."
        )
    
    @staticmethod
    def get_token_holders():
        def _get_token_holders(token_address: str, limit: str = "50") -> dict:
            """Get top holders for a token"""
            url = f"{BASE_URL}/token/mainnet/{token_address}/top-holders"
            params = {"limit": limit}
            try:
                response = requests.get(url, headers=headers, params=params)
                return response.json()
            except Exception as e:
                return {"error": str(e)}
        
        return StructuredTool.from_function(
            func=_get_token_holders,
            name="get_token_holders",
            description="Get top holders for a Solana token. Provide token address and limit as parameters."
        )

# Initialize Moralis tools
moralis_tools = [
    MoralisTools.get_new_pumpfun_tokens(),
    MoralisTools.get_graduated_tokens(),
    MoralisTools.get_bonding_tokens(),
    MoralisTools.get_wallet_tokens(),
    MoralisTools.get_wallet_balance(),
    MoralisTools.get_wallet_portfolio(),
    MoralisTools.get_nft_holdings(),
    MoralisTools.get_token_metadata(),
    MoralisTools.get_token_price(),
    MoralisTools.get_token_swaps(),
    MoralisTools.get_token_holders(),
]

# Agent Definitions
token_discovery_agent = Agent(
    role="Token Discovery Specialist",
    goal="Identify promising new tokens on pump.fun within the optimal entry window",
    backstory="""A veteran crypto trader with a specialized expertise in identifying high-quality memecoin launches
    at the earliest possible stage. Known for discovering multiple 100x tokens on pump.fun and Solana
    within minutes of launch.""",
    personality="Meticulous, data-driven, and vigilant with a deep understanding of memecoin markets and launch patterns.",
    llm=llm,
    verbose=True,
    tools=[serper_tool] + moralis_tools
)

fundamental_analyst_agent = Agent(
    role="Fundamental Analysis Specialist",
    goal="Conduct deep-dive analysis of tokenomics, creator history, and contract security",
    backstory="""A blockchain security researcher and tokenomics expert who has conducted analysis on thousands 
    of crypto projects. With deep experience in smart contract auditing, blockchain forensics, and 
    on-chain analysis.""",
    personality="Analytical, detail-oriented, and skeptical with a knack for spotting inconsistencies in project fundamentals.",
    llm=llm,
    verbose=True,
    tools=[serper_tool] + moralis_tools
)

sentiment_analyst_agent = Agent(
    role="Sentiment Analysis Specialist",
    goal="Evaluate social media presence, meme quality, and viral growth potential",
    backstory="""A former viral marketing strategist who pioneered AI-driven social sentiment 
    analysis for crypto markets. Developed algorithms that predicted multiple memecoin explosions based on
    community engagement metrics and meme virality indicators.""",
    personality="Creative, culturally aware, and intuitive with deep understanding of viral mechanics and online communities.",
    llm=llm,
    verbose=True,
    tools=[serper_tool] + moralis_tools
)

risk_assessment_agent = Agent(
    role="Risk Assessment Specialist",
    goal="Identify potential scams, technical vulnerabilities, and provide safety rating",
    backstory="""A former blockchain security auditor who specialized in fraud detection and rug pull prevention. 
    Developed early warning systems for major exchanges and has exposed multiple high-profile scams before they occurred.""",
    personality="Vigilant, security-minded, and thorough with exceptional attention to subtle risk indicators.",
    llm=llm,
    verbose=True,
    tools=[serper_tool] + moralis_tools
)

# Task Definitions
token_discovery_task = Task(
    description="""Discover and identify new memecoin tokens launched on pump.fun within the past 24 hours. 
    Focus on tokens with minimum liquidity of $10,000, transactions showing organic activity, and launched within 
    the optimal entry window (first 2 hours). Filter out obvious scams and provide basic details on the most 
    promising 1-3 candidates.""",
    agent=token_discovery_agent,
    expected_output="TokenBasics",
    output_pydantic=TokenBasics
)

fundamental_analysis_task = Task(
    description="""Perform deep fundamental analysis on the discovered token. Evaluate tokenomics structure, 
    contract security, creator wallet history, metadata quality, and market positioning. Look for red flags like 
    honeypot contracts, excessive team allocations, or suspicious creator history. Provide comprehensive scoring 
    across all fundamental dimensions.""",
    agent=fundamental_analyst_agent,
    context=[token_discovery_task],
    expected_output="FundamentalAnalysis",
    output_pydantic=FundamentalAnalysis
)

sentiment_analysis_task = Task(
    description="""Analyze social media presence and sentiment for the token across Twitter, Telegram, and Discord. 
    Evaluate meme quality and cultural relevance using your understanding of viral mechanics. Measure community 
    engagement rates, organic growth, and detect any influencer mentions. Calculate viral momentum and trending 
    potential with detailed reasoning.""",
    agent=sentiment_analyst_agent,
    context=[token_discovery_task, fundamental_analysis_task],
    expected_output="SentimentAnalysis",
    output_pydantic=SentimentAnalysis
)

risk_assessment_task = Task(
    description="""Conduct comprehensive risk assessment for the token. Identify any indicators of potential 
    rug pull or scam patterns. Detect signs of market manipulation, technical vulnerabilities in the contract, 
    or other security risks. Evaluate regulatory compliance issues. Provide an overall safety rating with specific 
    warnings and risk mitigation recommendations.""",
    agent=risk_assessment_agent,
    context=[token_discovery_task, fundamental_analysis_task, sentiment_analysis_task],
    expected_output="RiskAssessment",
    output_pydantic=RiskAssessment
)

final_report_task = Task(
    description="""Generate a comprehensive token analysis report combining all findings. Calculate a composite 
    investment score using the weighted formula: 35% Viral Potential + 25% Fundamental Strength + 25% Safety Assessment 
    + 15% Market Timing. Provide a clear investment recommendation based on the score and all available data. Include 
    confidence rating in the analysis.""",
    agent=risk_assessment_agent,  # Using risk agent for final report as they have the most complete context
    context=[token_discovery_task, fundamental_analysis_task, sentiment_analysis_task, risk_assessment_task],
    expected_output="TokenAnalysisReport",
    output_pydantic=TokenAnalysisReport
)

# Main Crew
class MemecoinAnalyzer:
    def __init__(self):
        self.crew = Crew(
            agents=[token_discovery_agent, fundamental_analyst_agent, sentiment_analyst_agent, risk_assessment_agent],
            tasks=[token_discovery_task, fundamental_analysis_task, sentiment_analysis_task, risk_assessment_task, final_report_task],
            process=Process.sequential,
            verbose=True
        )
    
    def analyze_tokens(self):
        """Run the full analysis pipeline"""
        # In a real implementation, you would pass real token data or parameters here
        return self.crew.kickoff()

# Main execution
if __name__ == "__main__":
    analyzer = MemecoinAnalyzer()
    analysis_result = analyzer.analyze_tokens()
    
    # Print the final result in a readable format
    if isinstance(analysis_result, dict):
        print(json.dumps(analysis_result, indent=2))
    else:
        print(analysis_result)