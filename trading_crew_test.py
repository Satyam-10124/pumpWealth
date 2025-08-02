import os
import logging
import json
import asyncio
import requests
import websockets
from datetime import datetime, timedelta
from crewai import Agent, Task, Crew, LLM
from langchain.tools import tool
import tweepy
from dotenv import load_dotenv
import sqlite3
from typing import Dict, List, Optional

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO, 
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler(f'trading_agent_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Gemini 2.0 Flash model
llm = LLM(
    model="gemini/gemini-2.0-flash-exp",
    api_key=os.getenv("GEMINI_API_KEY"),
    temperature=0.1,  # Lower temperature for more consistent analysis
    max_tokens=8192
)

# Trading Configuration with Embedded Credentials
class TradingConfig:
    # Your specific wallet and API details
    WALLET_ADDRESS = "GAAvPFgjEEQV38fmtSQ4AyurnEVUTjyYdAHdMj5ESwKo"
    MORALIS_API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJub25jZSI6IjdmZDBiNGY0LWI5ODctNDkzZC05YzRmLWI5MDYwZjczOTE2YSIsIm9yZ0lkIjoiNDY"
    
    # Gemini API (only required env variable)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    
    # Trading Parameters
    TRADING_CAPITAL_SOL = float(os.getenv("TRADING_CAPITAL_SOL", "2.0"))
    MAX_POSITIONS = int(os.getenv("MAX_POSITIONS", "10"))
    POSITION_SIZE_PERCENT = float(os.getenv("POSITION_SIZE_PERCENT", "10"))
    
    # Moralis API Configuration (from your curl commands)
    MORALIS_BASE_URL = "https://solana-gateway.moralis.io"
    
    # Risk Management
    DAILY_LOSS_LIMIT = 0.05  # 5%
    STOP_LOSS_PERCENT = 0.50  # 50%
    MIN_SCORE_THRESHOLD = 75  # Minimum AI score for investment

# Database Setup
def init_database():
    """Initialize SQLite database for tracking positions and trades"""
    conn = sqlite3.connect('trading_agent.db')
    cursor = conn.cursor()
    
    # Create positions table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_address TEXT NOT NULL,
            token_symbol TEXT NOT NULL,
            entry_price REAL NOT NULL,
            position_size_sol REAL NOT NULL,
            tokens_owned REAL NOT NULL,
            current_value REAL DEFAULT 0,
            pnl_percent REAL DEFAULT 0,
            ai_score INTEGER NOT NULL,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create trades table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            position_id INTEGER,
            token_address TEXT NOT NULL,
            trade_type TEXT NOT NULL,
            amount_sol REAL NOT NULL,
            tokens_amount REAL NOT NULL,
            price REAL NOT NULL,
            ai_reasoning TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (position_id) REFERENCES positions (id)
        )
    ''')
    
    # Create analysis_reports table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_address TEXT NOT NULL,
            token_symbol TEXT,
            overall_score INTEGER NOT NULL,
            viral_potential_score INTEGER,
            fundamental_score INTEGER,
            safety_score INTEGER,
            timing_score INTEGER,
            ai_reasoning TEXT,
            recommendation TEXT,
            confidence_level TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

# Enhanced Moralis API Tools with Your Curl Commands
# Using the @tool decorator approach from langchain

# Setup for Moralis API tools
api_key = TradingConfig.MORALIS_API_KEY
base_url = TradingConfig.MORALIS_BASE_URL
wallet_address = TradingConfig.WALLET_ADDRESS
headers = {
    "Content-Type": "application/json",
    "X-API-Key": api_key.strip()
}

@tool("get_new_pumpfun_tokens")
def get_new_pumpfun_tokens(limit: int = 5) -> str:
    """Get new pump.fun token launches"""
    url = f"{base_url}/token/mainnet/exchange/pumpfun/new"
    params = {
        "limit": limit,
        "chain": "solana"
    }
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_graduated_tokens")
def get_graduated_tokens(limit: int = 5) -> str:
    """Get graduated pump.fun tokens"""
    url = f"{base_url}/token/mainnet/exchange/pumpfun/graduated"
    params = {
        "limit": limit
    }
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_bonding_tokens")
def get_bonding_tokens(limit: int = 5) -> str:
    """Get tokens in bonding phase"""
    url = f"{base_url}/token/mainnet/exchange/pumpfun/bonding"
    params = {
        "limit": limit
    }
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_trending_tokens")
def get_trending_tokens(limit: int = 5) -> str:
    """Get trending tokens"""
    url = f"{base_url}/token/mainnet/trending"
    params = {
        "limit": limit
    }
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_wallet_tokens")
def get_wallet_tokens() -> str:
    """Get your wallet token balances"""
    url = f"{base_url}/account/mainnet/{wallet_address}/tokens"
    response = requests.get(url, headers=headers)
    return json.dumps(response.json())

@tool("get_wallet_balance")
def get_wallet_balance() -> str:
    """Get your native SOL balance"""
    url = f"{base_url}/account/mainnet/{wallet_address}/balance"
    response = requests.get(url, headers=headers)
    return json.dumps(response.json())

@tool("get_wallet_portfolio")
def get_wallet_portfolio() -> str:
    """Get your complete portfolio"""
    url = f"{base_url}/account/mainnet/{wallet_address}/portfolio"
    response = requests.get(url, headers=headers)
    return json.dumps(response.json())

@tool("get_token_swaps")
def get_token_swaps() -> str:
    """Get your token swaps/trading history"""
    url = f"{base_url}/account/mainnet/{wallet_address}/token-swaps"
    params = {"chain": "solana", "type": "swap"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_metadata")
def get_token_metadata(token_address: str) -> str:
    """Get token metadata"""
    url = f"{base_url}/token/mainnet/{token_address}/metadata"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_price")
def get_token_price(token_address: str) -> str:
    """Get token current price"""
    url = f"{base_url}/token/mainnet/{token_address}/price"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_trading_history")
def get_token_trading_history(token_address: str) -> str:
    """Get token trading history"""
    url = f"{base_url}/token/mainnet/{token_address}/swaps"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_holders")
def get_token_holders(token_address: str) -> str:
    """Get token top holders"""
    url = f"{base_url}/token/mainnet/{token_address}/top-holders"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_ohlcv")
def get_token_ohlcv(token_address: str) -> str:
    """Get token OHLCV data (price chart)"""
    url = f"{base_url}/token/mainnet/{token_address}/ohlcv"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers, params=params)
    return json.dumps(response.json())

@tool("get_token_bonding_status")
def get_token_bonding_status(token_address: str) -> str:
    """Check token bonding status"""
    url = f"{base_url}/token/mainnet/{token_address}/bonding-status"
    params = {"chain": "solana"}
    response = requests.get(url, headers=headers)
    return json.dumps(response.json())

# Portfolio Management Tools

@tool("get_active_positions")
def get_active_positions() -> str:
    """Get all active positions in your portfolio"""
    try:
        conn = sqlite3.connect('trading_agent.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM positions WHERE status = 'active'")
        
        positions = cursor.fetchall()
        
        position_list = []
        for pos in positions:
            position_list.append({
                "id": pos[0],
                "token_address": pos[1],
                "token_symbol": pos[2],
                "entry_price": pos[3],
                "position_size_sol": pos[4],
                "tokens_owned": pos[5],
                "current_value": pos[6],
                "pnl_percent": pos[7],
                "ai_score": pos[8],
                "status": pos[9],
                "created_at": pos[10]
            })
        
        conn.close()
        
        return json.dumps({"positions": position_list, "count": len(position_list)})
        
    except Exception as e:
        logger.error(f"Error getting active positions: {e}")
        return json.dumps({"error": str(e)})

@tool("add_position")
def add_position(token_address: str, token_symbol: str, entry_price: float, 
               position_size_sol: float, tokens_owned: float, ai_score: int) -> str:
    """Add a new position to the portfolio"""
    try:
        conn = sqlite3.connect('trading_agent.db')
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO positions 
            (token_address, token_symbol, entry_price, position_size_sol, tokens_owned, ai_score)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (token_address, token_symbol, entry_price, position_size_sol, tokens_owned, ai_score))
        
        position_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return json.dumps({
            "success": True,
            "message": f"Added new {token_symbol} position with ID {position_id}",
            "position_id": position_id
        })
    except Exception as e:
        logger.error(f"Error adding position: {e}")
        return json.dumps({"error": str(e)})

@tool("check_available_capital")
def check_available_capital() -> str:
    """Check available capital for new positions"""
    try:
        # Calculate total and available capital
        conn = sqlite3.connect('trading_agent.db')
        cursor = conn.cursor()
        cursor.execute("SELECT SUM(position_size_sol) FROM positions WHERE status = 'active'")
        allocated_capital = cursor.fetchone()[0] or 0
        conn.close()
        
        available_capital = TradingConfig.TRADING_CAPITAL_SOL - allocated_capital
        position_size = TradingConfig.TRADING_CAPITAL_SOL * (TradingConfig.POSITION_SIZE_PERCENT / 100)
        
        return json.dumps({
            "total_capital_sol": TradingConfig.TRADING_CAPITAL_SOL,
            "allocated_capital_sol": allocated_capital,
            "available_capital_sol": available_capital,
            "position_size_sol": position_size,
            "positions_remaining": int(available_capital / position_size) if position_size > 0 else 0,
            "can_open_new_position": available_capital >= position_size
        })
    except Exception as e:
        logger.error(f"Error checking available capital: {e}")
        return json.dumps({"error": str(e)})

@tool("update_position")
def update_position(position_id: int, current_value: float, pnl_percent: float) -> str:
    """Update existing position values"""
    try:
        conn = sqlite3.connect('trading_agent.db')
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE positions 
            SET current_value = ?, pnl_percent = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (current_value, pnl_percent, position_id))
        
        conn.commit()
        conn.close()
        
        return json.dumps({
            "success": True,
            "message": f"Updated position {position_id} with current value {current_value} SOL"
        })
    except Exception as e:
        logger.error(f"Error updating position: {e}")
        return json.dumps({"error": str(e)})

@tool("save_analysis_report")
def save_analysis_report(token_address: str, token_symbol: str, 
                      overall_score: int, viral_score: int, fundamental_score: int, 
                      safety_score: int, timing_score: int, reasoning: str,
                      recommendation: str, confidence: str) -> str:
    """Save token analysis report to database"""
    try:
        conn = sqlite3.connect('trading_agent.db')
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO analysis_reports 
            (token_address, token_symbol, overall_score, viral_potential_score, 
             fundamental_score, safety_score, timing_score, ai_reasoning, 
             recommendation, confidence_level)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (token_address, token_symbol, overall_score, viral_score, 
              fundamental_score, safety_score, timing_score, reasoning,
              recommendation, confidence))
        
        report_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return json.dumps({
            "success": True, 
            "report_id": report_id,
            "message": f"Analysis report saved for {token_symbol}"
        })
    except Exception as e:
        logger.error(f"Error saving analysis report: {e}")
        return json.dumps({"error": str(e)})

# All tools are now implemented as function-based tools with the @tool decorator

# AI Agents Configuration with Gemini 2.0 Flash
market_scout = Agent(
    role="Market Scout",
    goal="Identify new memecoin opportunities with viral potential",
    backstory="""You're a skilled crypto market scout with an exceptional eye for identifying early-stage memecoins 
    with viral potential. You've developed a keen sense for which tokens might capture cultural momentum and deliver 
    exponential returns.""",
    tools=[
        get_new_pumpfun_tokens,
        get_graduated_tokens,
        get_bonding_tokens,
        get_trending_tokens,
        get_token_metadata,
        get_token_bonding_status
    ],
    verbose=True,
    allow_delegation=False,
    max_execution_time=90
)

risk_manager = Agent(
    role="Risk Manager",
    goal="Evaluate risk and set position size based on analysis scores and wallet data",
    backstory=rf"""You are a highly experienced risk management specialist for a crypto hedge fund.
    You analyze market conditions, monitor token risks, and calculate appropriate position sizes.
    Your job is to protect capital while enabling reasonable exposure to high-potential tokens.
    You're extremely careful about validating token addresses, checking scam indicators, and
    monitoring portfolio concentration. You manage a portfolio with {TradingConfig.TRADING_CAPITAL_SOL} SOL.""",
    tools=[
        get_active_positions,
        check_available_capital,
        get_token_price,
        get_token_holders,
        get_wallet_balance,
        get_wallet_portfolio
    ],
    llm=llm,
    verbose=True,
    allow_delegation=False,
    max_execution_time=90
)

trade_executor = Agent(
    role="Trade Execution Specialist",
    goal="Execute trading decisions based on analysis and risk management guidelines",
    backstory=rf"""You are a precise trading execution specialist who implements portfolio decisions.
    You track {TradingConfig.WALLET_ADDRESS}'s positions, record trade information, and ensure proper
    position sizing. You're careful about token addresses, slippage, and portfolio balance.
    You maintain detailed records of all trading activity.""",
    tools=[
        add_position,
        update_position,
        get_token_price,
        get_token_trading_history,
        get_wallet_tokens,
        get_active_positions
    ],
    llm=llm,
    verbose=True,
    allow_delegation=False,
    max_execution_time=45
)

performance_monitor = Agent(
    role="Performance Monitoring Specialist",
    goal="Track portfolio performance and provide analytics on AI-guided trading",
    backstory="""You are a data-driven performance analyst who evaluates trading decisions,
    monitors position P&L, and assesses the effectiveness of the AI trading system.
    You provide insights on what's working, what isn't, and how to optimize the strategy.""",
    tools=[
        get_active_positions,
        get_wallet_portfolio,
        save_analysis_report,
        get_token_ohlcv,
        get_token_swaps,
        get_wallet_balance
    ],
    llm=llm,
    verbose=True,
    allow_delegation=False,
    max_execution_time=45
)

# Task Definitions
token_discovery_task = Task(
    description=rf"""
    Discover and analyze the most promising pump.fun tokens using Moralis API data.
    
    Your comprehensive analysis workflow:
    
    1. **Market Discovery**:
       - Get new pump.fun tokens (last 2 hours, limit 50)
       - Get trending tokens for context
       - Get bonding phase tokens showing momentum
       - Analyze current market conditions
    
    2. **Token Analysis** (for each promising token):
       - Get token metadata and verify quality
       - Check token price and trading volume
       - Analyze trading history and patterns
       - Review top holders for distribution
       - Get OHLCV data for price trends
       - Check bonding status and progress
    
    3. **AI Scoring System** (1-100 scale):
       - **Viral Potential (35%)**: Meme quality, social traction, cultural relevance
       - **Fundamentals (25%)**: Tokenomics, creator credibility, technical quality
       - **Safety (25%)**: Scam detection, rug pull indicators, risk assessment
       - **Timing (15%)**: Market entry point, momentum, competitive landscape
    
    4. **Portfolio Context**:
       - Check your current wallet holdings for diversification
       - Review your trading history for patterns
       - Ensure recommendations align with portfolio strategy
    
    5. **Quality Filters**:
       - Minimum score threshold: 75/100
       - No obvious scam indicators
       - Adequate initial liquidity
       - Creator wallet legitimacy
       - Quality metadata and branding
    
    Return top 3 tokens with detailed analysis, scores, and specific investment reasoning.
    Save analysis reports to database for tracking accuracy.
    """,
    agent=market_scout,
    expected_output="""A comprehensive analysis report containing:
    - Top 3 highest-scoring tokens with detailed breakdowns
    - Individual scores for viral potential, fundamentals, safety, and timing
    - Specific reasoning and evidence for each recommendation
    - Risk assessment and red flags identification
    - Entry timing recommendations and price targets
    - Market context and competitive analysis"""
)

risk_assessment_task = Task(
    description=rf"""
    Evaluate portfolio risk and validate investment opportunities for wallet {TradingConfig.WALLET_ADDRESS}.
    
    Your risk management workflow:
    
    1. **Current Portfolio Analysis**:
       - Check active positions and utilization
       - Calculate available capital ({TradingConfig.TRADING_CAPITAL_SOL} SOL total)
       - Analyze current P&L and daily performance
       - Assess portfolio concentration and diversification
    
    2. **Position Sizing Validation**:
       - Ensure 10% position sizing rule ({TradingConfig.TRADING_CAPITAL_SOL * 0.1} SOL per position)
       - Validate maximum 10 positions limit
       - Check SOL balance adequacy for new positions
       - Calculate exact investment amounts
    
    3. **Risk Metrics Assessment**:
       - Daily loss monitoring (max 5% portfolio decline)
       - Position correlation analysis
       - Volatility assessment across holdings
       - Stop-loss level calculations (-50% trigger)
    
    4. **Investment Approval Process**:
       For each token recommended by Market Scout:
       - Validate score meets minimum threshold (75+)
       - Ensure adequate capital availability
       - Check for portfolio concentration risk
       - Set appropriate risk parameters
       - Calculate position-specific stop-loss levels
    
    5. **Risk Controls**:
       - No position if portfolio at daily loss limit
       - No new positions if 10 positions active
       - No investment below minimum score threshold
       - Mandatory stop-loss at -50% position value
    
    Provide clear go/no-go decisions with specific risk metrics and position sizing.
    """,
    agent=risk_manager,
    expected_output="""A detailed risk management report including:
    - Current portfolio status and available capital
    - Go/no-go decisions for each recommended token
    - Exact position sizing and investment amounts
    - Risk metrics and exposure calculations
    - Stop-loss levels and risk parameters
    - Portfolio optimization recommendations"""
)

trade_execution_task = Task(
    description="""
    Implement trading decisions and manage portfolio positions.
    
    Your execution workflow:
    
    1. **New Position Implementation** (for approved tokens):
       - Calculate exact SOL investment amount
       - Record intended trade in database
       - Set up position monitoring parameters
       - Establish exit strategy triggers
       - Update portfolio tracking
    
    2. **Existing Position Management**:
       - Monitor all active positions for current prices
       - Calculate real-time P&L for each holding
       - Check for exit strategy triggers:
         * 5x gains: Flag 20% for profit-taking
         * 10x gains: Flag 30% for profit-taking
         * 20x gains: Flag 30% for profit-taking
         * -50% loss: Trigger stop-loss exit
    
    3. **Progressive Exit Strategy**:
       - Track bonding curve progress toward graduation
       - Monitor for optimal exit timing
       - Implement staged profit-taking approach
       - Hold 20% for potential graduation (69x gains)
    
    4. **Portfolio Updates**:
       - Update position values with current prices
       - Calculate and record P&L changes
       - Update database with latest metrics
       - Generate execution recommendations
    
    5. **Trade Simulation** (since this is analysis mode):
       - Record all intended trades with reasoning
       - Provide specific execution instructions
       - Calculate expected outcomes
       - Generate alerts for manual implementation
    
    Focus on capital preservation while maximizing profit potential through systematic execution.
    """,
    agent=trade_executor,
    expected_output="""A comprehensive trade execution report with:
    - Simulated trade confirmations for new positions
    - Updated portfolio positions with current values
    - Exit strategy trigger alerts and recommendations
    - Progressive profit-taking guidance
    - Database updates with latest position data
    - Specific instructions for manual trade implementation"""
)

performance_analysis_task = Task(
    description=rf"""
    Analyze comprehensive portfolio performance and strategy optimization for wallet {TradingConfig.WALLET_ADDRESS}.
    
    Your performance analysis workflow:
    
    1. **Portfolio Performance Metrics**:
       - Calculate total portfolio value and P&L
       - Analyze individual position performance
       - Track win rate and average holding periods
       - Calculate risk-adjusted returns
       - Assess daily, weekly, and cumulative performance
    
    2. **AI Strategy Effectiveness**:
       - Analyze correlation between AI scores and actual returns
       - Track success rate of 75+ scored tokens
       - Evaluate timing accuracy of entry recommendations
       - Assess exit strategy effectiveness
       - Review stop-loss trigger accuracy
    
    3. **Market Intelligence Analysis**:
       - Identify patterns in successful vs failed trades
       - Analyze sector trends and narrative tracking
       - Review market timing effectiveness
       - Assess token discovery accuracy
       - Evaluate risk management performance
    
    4. **Optimization Recommendations**:
       - Suggest AI scoring algorithm improvements
       - Recommend entry/exit criteria adjustments
       - Propose risk parameter optimizations
       - Identify portfolio diversification opportunities
       - Suggest strategy refinements
    
    5. **Alert Generation**:
       - Flag positions approaching stop-loss levels
       - Identify tokens ready for profit-taking
       - Warn of portfolio risk limit approaches
       - Alert on unusual market conditions
       - Recommend immediate actions
    
    6. **Historical Analysis**:
       - Review your actual trading history from Moralis
       - Compare AI recommendations vs actual performance
       - Identify missed opportunities and lessons learned
       - Analyze current holdings performance
    
    Provide actionable insights for continuous strategy improvement.
    """,
    agent=performance_monitor,
    expected_output="""A comprehensive performance analytics report including:
    - Detailed portfolio metrics and P&L analysis
    - AI strategy effectiveness assessment
    - Market intelligence and trend analysis
    - Specific optimization recommendations
    - Critical alerts and immediate action items
    - Historical performance comparison and lessons learned
    - Strategy refinement suggestions for improved returns"""
)

# Assemble AI Trading Crew with Gemini 2.0 Flash
ai_trading_crew = Crew(
    agents=[market_scout, risk_manager, trade_executor, performance_monitor],
    tasks=[token_discovery_task, risk_assessment_task, trade_execution_task, performance_analysis_task],
    verbose=True,
    memory=True,
    planning=True,
)

# Main Execution Function
async def run_trading_cycle():
    """Execute one complete AI trading cycle"""
    try:
        logger.info("=" * 100)
        logger.info("🤖 STARTING AI TRADING CYCLE WITH GEMINI 2.0 FLASH")
        logger.info(f"📅 Timestamp: {datetime.now().isoformat()}")
        logger.info(f"💰 Wallet: {TradingConfig.WALLET_ADDRESS}")
        logger.info(f"💵 Trading Capital: {TradingConfig.TRADING_CAPITAL_SOL} SOL")
        logger.info("=" * 100)
        
        # Execute the crew workflow
        result = ai_trading_crew.kickoff()
        
        logger.info("✅ AI Trading Cycle Completed Successfully")
        logger.info("=" * 100)
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Error in trading cycle: {e}")
        return {"error": str(e), "timestamp": datetime.now().isoformat()}

# Continuous Trading Loop
async def start_continuous_trading():
    """Start continuous AI trading operations"""
    logger.info("🚀 Initializing AI Trading Agent with Gemini 2.0 Flash")
    logger.info(f"📍 Your Wallet: {TradingConfig.WALLET_ADDRESS}")
    logger.info(f"💰 Trading Capital: {TradingConfig.TRADING_CAPITAL_SOL} SOL")
    logger.info(f"📊 Max Positions: {TradingConfig.MAX_POSITIONS}")
    logger.info(f"📈 Position Size: {TradingConfig.POSITION_SIZE_PERCENT}% per token")
    logger.info(f"🎯 Min Score Threshold: {TradingConfig.MIN_SCORE_THRESHOLD}/100")
    
    cycle_count = 0
    
    while True:
        try:
            cycle_count += 1
            logger.info(f"\n🔄 Starting Trading Cycle #{cycle_count}")
            
            # Run complete trading cycle
            await run_trading_cycle()
            
            logger.info(f"✅ Trading Cycle #{cycle_count} Completed")
            logger.info("⏳ Waiting 10 minutes before next cycle...")
            
            # Wait 10 minutes between cycles
            await asyncio.sleep(600)
            
        except KeyboardInterrupt:
            logger.info("🛑 Shutting down AI Trading Agent...")
            break
        except Exception as e:
            logger.error(f"❌ Unexpected error in cycle #{cycle_count}: {e}")
            logger.info("⏳ Waiting 5 minutes before retry...")
            await asyncio.sleep(300)

# Entry Point
if __name__ == "__main__":
    # Validate only required environment variable
    if not os.getenv("GEMINI_API_KEY"):
        logger.error("❌ Missing GEMINI_API_KEY environment variable")
        logger.info("💡 Please set GEMINI_API_KEY in your .env file")
        exit(1)
    
    logger.info("✅ Gemini API key found")
    logger.info(f"✅ Using wallet: {TradingConfig.WALLET_ADDRESS}")
    
    # Initialize database
    init_database()
    logger.info("✅ Database initialized")
    
    # Start trading
    logger.info("🚀 Starting AI Trading Agent...")
    asyncio.run(start_continuous_trading())