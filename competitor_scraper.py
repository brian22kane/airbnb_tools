from dotenv import load_dotenv
load_dotenv()
import os
import json
import asyncio
import requests
import time
from datetime import datetime
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

# --- CONFIGURATION ---
APIFY_TOKEN = os.environ.get("APIFY_TOKEN")
# Using a popular and reliable Airbnb scraper on Apify
APIFY_ACTOR = "tri_angle~airbnb-scraper" 

# Search Criteria
LOCATION_QUERY = "Quechee, VT"
MAX_LISTINGS = 10 # Increase this for a broader market analysis

# Google Sheets Configuration
EMAIL = "brian22kane@gmail.com"
SHEET_ID = "1FJjmQ5MFGlIy702PT_XbQjTpKrwbrKWAkVi-gQR6d9Q"
SHEET_TAB = "Sheet1" # Default tab name for a new spreadsheet

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = EMAIL

def run_apify_scraper():
    """Runs the Apify actor and returns the dataset of competitor prices."""
    print(f"Starting Apify scrape for {LOCATION_QUERY}...")
    url = f"https://api.apify.com/v2/acts/{APIFY_ACTOR}/runs?token={APIFY_TOKEN}"
    payload = {
        "locationQueries": [LOCATION_QUERY],
        "maxListings": MAX_LISTINGS
    }
    
    res = requests.post(url, json=payload)
    if res.status_code != 201:
        print(f"Failed to start Apify actor. Status code: {res.status_code}")
        print(res.text)
        return []
        
    run_id = res.json()["data"]["id"]
    print(f"Run ID: {run_id}. Waiting for scrape to finish (this may take a minute)...")
    
    # Poll for completion
    while True:
        time.sleep(5)
        r = requests.get(f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}")
        status = r.json()["data"]["status"]
        if status in ["SUCCEEDED", "FAILED", "ABORTED"]:
            break
            
    if status == "SUCCEEDED":
        print("Scrape completed successfully!")
        dataset_id = r.json()["data"]["defaultDatasetId"]
        r2 = requests.get(f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={APIFY_TOKEN}")
        items = r2.json()
        return items
    else:
        print(f"Apify actor failed with status: {status}")
        return []

async def log_to_sheets(date_str, location, avg_price, median_price, min_price, max_price, count):
    """Logs the analyzed pricing data to Google Sheets via MCP."""
    print("Connecting to Google Sheets via MCP...")
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 1. Find next empty row in the COMPETITOR_PRICING tab
            try:
                result = await session.call_tool("read_sheet_values", {
                    "user_google_email": EMAIL,
                    "spreadsheet_id": SHEET_ID,
                    "range_name": f"{SHEET_TAB}!A:A",
                })
                row_count = len(result.content) if result.content else 0
            except Exception as e:
                print(f"Warning: Could not read sheet {SHEET_TAB}. Does it exist? Error: {e}")
                row_count = 1
                
            next_row = max(row_count + 1, 2) # Ensure we don't overwrite headers
            
            # Recommendation logic based on the data
            recommendation = f"Market avg is ${avg_price}. Review current pricing."
            
            # Prepare row data
            # Columns: Date | Location | Avg Price | Median Price | Min Price | Max Price | Listings Found | Recommendation
            row_data = [
                date_str,
                location,
                f"${avg_price:.2f}",
                f"${median_price:.2f}",
                f"${min_price:.2f}",
                f"${max_price:.2f}",
                str(count),
                recommendation
            ]
            
            write_range = f"{SHEET_TAB}!A{next_row}:H{next_row}"
            try:
                result = await session.call_tool("modify_sheet_values", {
                    "user_google_email": EMAIL,
                    "spreadsheet_id": SHEET_ID,
                    "range_name": write_range,
                    "values": json.dumps([row_data]),
                    "value_input_option": "USER_ENTERED",
                })
                print(f"Successfully logged prices to {write_range}!")
            except Exception as e:
                print(f"Error logging to sheet: {e}")
                print("Make sure you have created the 'COMPETITOR_PRICING' tab with columns A-H!")

def main():
    items = run_apify_scraper()
    if not items:
        print("No items retrieved. Exiting.")
        return
        
    prices = []
    for item in items:
        # Different actors return price under different keys (e.g., pricing/rate/amount, price, etc.)
        # Epctex usually returns it under 'price' or 'pricing'
        price = item.get("price") or item.get("pricing", {}).get("rate", {}).get("amount")
        if price:
            try:
                # remove any currency symbols and convert to float
                if isinstance(price, str):
                    price = float(price.replace('$', '').replace(',', '').strip())
                prices.append(float(price))
            except:
                pass
                
    if not prices:
        print("Could not extract prices from the scraped data.")
        print("Sample data:", items[0] if items else "Empty")
        return
        
    prices.sort()
    count = len(prices)
    min_price = prices[0]
    max_price = prices[-1]
    avg_price = sum(prices) / count
    median_price = prices[count // 2]
    
    print(f"\n--- Pricing Analysis for {LOCATION_QUERY} ---")
    print(f"Listings analyzed: {count}")
    print(f"Average Price: ${avg_price:.2f}")
    print(f"Median Price:  ${median_price:.2f}")
    print(f"Min Price:     ${min_price:.2f}")
    print(f"Max Price:     ${max_price:.2f}")
    print("------------------------------------------\n")
    
    date_str = datetime.now().strftime("%m/%d/%Y")
    
    # Log to Google Sheets asynchronously
    asyncio.run(log_to_sheets(
        date_str=date_str, 
        location=LOCATION_QUERY, 
        avg_price=avg_price, 
        median_price=median_price, 
        min_price=min_price, 
        max_price=max_price, 
        count=count
    ))

if __name__ == "__main__":
    main()
