#!/usr/bin/env python3
"""
Direct API test script for Moralis Solana APIs
Uses the exact endpoints and headers from the provided curl commands
"""

import os
import json
import logging
import sys
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("DIRECT_API_TEST")

# Constants directly from the curl examples
WALLET_ADDRESS = "GAAvPFgjEEQV38fmtSQ4AyurnEVUTjyYdAHdMj5ESwKo"
API_KEY = os.getenv("MORALIS_API_KEY")
BASE_URL = "https://solana-gateway.moralis.io"

# Sample token address (you should replace with an actual token from the test results)
SAMPLE_TOKEN = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"  # USDC on Solana

# Headers exactly matching the curl commands
headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

def test_api(name, url, params=None):
    """Test an API endpoint with exact curl format"""
    logger.info(f"Testing {name}...")
    
    try:
        response = requests.get(url, headers=headers, params=params)
        response_json = response.json()
        
        # Check for error messages in the response
        status = "✅ SUCCESS"
        if response.status_code != 200:
            status = f"❌ FAILED (Status {response.status_code})"
        elif "message" in response_json and ("not found" in response_json["message"].lower() 
                                          or "invalid" in response_json["message"].lower()
                                          or "error" in response_json["message"].lower()):
            status = "❌ FAILED (API Error)"
        elif "error" in response_json or "statusCode" in response_json:
            status = "❌ FAILED (API Error)"
            
        logger.info(f"{status} - Status Code: {response.status_code}")
        print(f"\n--- {name} Result ---")
        print(json.dumps(response_json, indent=2)[:500] + ("..." if len(json.dumps(response_json)) > 500 else ""))
        print("------------------------\n")
        
        return {
            "name": name,
            "url": url,
            "status_code": response.status_code,
            "success": status.startswith("✅"),
            "error": None
        }
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        return {
            "name": name,
            "url": url,
            "status_code": None,
            "success": False,
            "error": str(e)
        }

def main():
    """Run tests for all API endpoints using direct curl-like requests"""
    if not API_KEY:
        logger.error("❌ MORALIS_API_KEY not found in environment variables")
        sys.exit(1)
        
    logger.info(f"Using wallet address: {WALLET_ADDRESS}")
    logger.info(f"API key detected with length: {len(API_KEY)}")
    
    # List of tests to run with exact endpoints from curl examples
    tests = [
        # STEP 1: TOKEN DISCOVERY
        ("New Pump.fun Tokens", f"{BASE_URL}/token/mainnet/exchange/pumpfun/new", {"limit": 100}),
        ("Graduated Pump.fun Tokens", f"{BASE_URL}/token/mainnet/exchange/pumpfun/graduated", {"limit": 50}),
        ("Bonding Pump.fun Tokens", f"{BASE_URL}/token/mainnet/exchange/pumpfun/bonding", {"limit": 50}),
        ("Trending Tokens", f"{BASE_URL}/token/mainnet/trending", {"limit": 20}),
        
        # STEP 2: WALLET ANALYSIS
        ("Wallet Tokens", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/tokens", None),
        ("Wallet SOL Balance", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/balance", None),
        ("Wallet Portfolio", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/portfolio", None),
        ("Token Swaps", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/token-swaps", {"limit": 50}),
        ("Transactions", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/transactions", None),
        ("NFT Holdings", f"{BASE_URL}/account/mainnet/{WALLET_ADDRESS}/nft", {"limit": 50}),
        
        # STEP 4: TOKEN ENRICHMENT
        ("Token Metadata", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/metadata", None),
        ("Token Price", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/price", None),
        ("Token Swaps", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/swaps", {"order": "DESC", "limit": 100}),
        ("Token Holders", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/top-holders", {"limit": 50}),
        ("Token OHLCV", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/ohlcv", {"interval": "1h", "limit": 24}),
        ("Token Bonding Status", f"{BASE_URL}/token/mainnet/{SAMPLE_TOKEN}/bonding-status", None),
    ]
    
    # Run each test
    results = []
    endpoint_categories = {
        "Token Discovery": [],
        "Wallet Analysis": [],
        "Token Enrichment": []
    }
    
    # Categorize tests
    for i, (name, url, params) in enumerate(tests):
        if i < 4:
            category = "Token Discovery"
        elif i < 10:
            category = "Wallet Analysis"
        else:
            category = "Token Enrichment"
            
        result = test_api(name, url, params)
        results.append(result)
        endpoint_categories[category].append(result)
    
    # Calculate overall success
    success_count = sum(1 for r in results if r["success"])
    total_tests = len(results)
    
    # Print summary table
    print("\n" + "="*80)
    print(f"{'ENDPOINT SUMMARY':^80}")
    print("="*80)
    print(f"{'CATEGORY':<20} {'ENDPOINT':<30} {'STATUS':<15} {'CODE':<10}")
    print("-"*80)
    
    # Print by category
    for category, category_results in endpoint_categories.items():
        category_printed = False
        
        for result in category_results:
            if not category_printed:
                cat_display = category
                category_printed = True
            else:
                cat_display = ""
                
            status = "✅ WORKING" if result["success"] else "❌ FAILED"
            endpoint_name = result["name"]
            if len(endpoint_name) > 28:
                endpoint_name = endpoint_name[:25] + "..."
                
            print(f"{cat_display:<20} {endpoint_name:<30} {status:<15} {result['status_code'] or 'N/A':<10}")
        
        print("-"*80)
    
    # Print overall summary
    working_percentage = (success_count / total_tests) * 100 if total_tests > 0 else 0
    print(f"\n📊 OVERALL: {success_count}/{total_tests} endpoints working ({working_percentage:.1f}%)\n")
    
    # Print detailed error recommendations
    if total_tests - success_count > 0:
        print("\n" + "="*80)
        print(f"{'TROUBLESHOOTING RECOMMENDATIONS':^80}")
        print("="*80)
        
        # Common error patterns and recommendations
        token_format_issues = any("token is invalid" in str(r.get("error", "")).lower() or 
                                 (isinstance(r.get("error", ""), dict) and 
                                  "token is invalid" in str(r.get("error", {})).lower()) 
                                 for r in results)
        
        resource_not_found = any("resource not found" in str(r.get("error", "")).lower() or
                                ("message" in r and "resource not found" in str(r["message"]).lower())
                                for r in results)
        
        if token_format_issues:
            print("• API Key Issue: Some endpoints report invalid token format")
            print("  - Ensure your API key is correctly formatted and not expired")
            print("  - Verify API key has permission for these specific endpoints")
            
        if resource_not_found:
            print("• Resource Not Found: Some endpoints can't locate requested resources")
            print("  - Check if wallet/token addresses are valid")
            print("  - Verify endpoint URLs match exactly what's in Moralis documentation")
            print("  - Confirm your API subscription includes these specific endpoints")
            
        print("• General Recommendations:")
        print("  - Try requesting a small number of records (limit=1) for testing")
        print("  - Use valid token addresses known to work with Moralis")
        print("  - Visit Moralis dashboard to check API usage and subscription status")
        print("="*80)

if __name__ == "__main__":
    main()
