#!/usr/bin/env python3
"""
Test script for APIs in trading_crew_test.py
This script tests each API function and logs the results.
"""

import os
import json
import logging
import sys
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("API_TEST")

# Import functions from trading_crew_test.py
# Using try/except to handle any import issues and provide useful debug info
try:
    from trading_crew_test import (
        TradingConfig,
        init_database,
        get_new_pumpfun_tokens,
        get_graduated_tokens,
        get_bonding_tokens,
        get_trending_tokens,
        get_wallet_tokens,
        get_wallet_balance,
        get_wallet_portfolio,
        get_token_swaps,
        get_token_metadata,
        get_token_price,
        get_token_trading_history,
        get_token_holders,
        get_token_ohlcv,
        get_token_bonding_status,
        get_active_positions,
        check_available_capital,
    )
    logger.info("✅ Successfully imported functions from trading_crew_test.py")
except ImportError as e:
    logger.error(f"❌ Error importing functions: {e}")
    logger.info("💡 Make sure trading_crew_test.py is in the same directory")
    sys.exit(1)
except SyntaxError as e:
    logger.error(f"❌ Syntax error in trading_crew_test.py: {e}")
    logger.info("💡 There's likely a string formatting issue with '%' characters")
    logger.info("💡 Try replacing '%' with '%%' in multiline strings or use raw strings (r\"\"\")")
    sys.exit(1)

def pretty_print(data):
    """Format and print JSON data"""
    if isinstance(data, dict) or isinstance(data, list):
        print(json.dumps(data, indent=2))
    else:
        print(data)

def test_api_call(func_name, function, tool_input=None):
    """Test an API function and log results"""
    logger.info(f"Testing {func_name}...")
    try:
        # For @tool decorated functions, we need to pass a tool_input parameter
        # This is because langchain tools expect a specific calling convention
        if tool_input is None:
            tool_input = ""
        
        # Use the invoke method for langchain tools
        try:
            result = function.invoke(tool_input)
        except AttributeError:
            # Fall back to __call__ method if invoke is not available
            result = function(tool_input)
            
        logger.info(f"✅ {func_name} returned successfully")
        print(f"\n--- {func_name} Result ---")
        pretty_print(result)
        print("------------------------\n")
        return True
    except Exception as e:
        logger.error(f"❌ Error calling {func_name}: {e}")
        return False

def main():
    """Run tests for all API functions"""
    load_dotenv()  # Load .env file if available
    
    # Initialize database
    logger.info("Initializing database...")
    init_database()
    
    # Test success counter
    success_count = 0
    total_tests = 0
    
    # Sample token address (USDC on Solana)
    sample_token = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
    
    # List of tests to run: (function_name, function, tool_input)
    tests = [
        ("get_new_pumpfun_tokens", get_new_pumpfun_tokens, "5"),  # Limit as string
        ("get_graduated_tokens", get_graduated_tokens, "5"),
        ("get_bonding_tokens", get_bonding_tokens, "5"),
        ("get_trending_tokens", get_trending_tokens, "5"),
        ("get_wallet_tokens", get_wallet_tokens, ""),
        ("get_wallet_balance", get_wallet_balance, ""),
        ("get_wallet_portfolio", get_wallet_portfolio, ""),
        ("get_token_swaps", get_token_swaps, ""),
        ("get_token_metadata", get_token_metadata, sample_token),
        ("get_token_price", get_token_price, sample_token),
        ("get_token_trading_history", get_token_trading_history, sample_token),
        ("get_token_holders", get_token_holders, sample_token),
        ("get_token_ohlcv", get_token_ohlcv, sample_token),
        ("get_token_bonding_status", get_token_bonding_status, sample_token),
        ("get_active_positions", get_active_positions, ""),
        ("check_available_capital", check_available_capital, "")
    ]
    
    # Run each test
    for func_name, function, tool_input in tests:
        total_tests += 1
        if test_api_call(func_name, function, tool_input):
            success_count += 1
    
    # Print summary
    logger.info(f"Test Summary: {success_count}/{total_tests} tests passed")

if __name__ == "__main__":
    main()
