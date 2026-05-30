from dotenv import load_dotenv
load_dotenv()
import os
import json
import asyncio
import requests
import time
from datetime import datetime, timedelta
import math
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

# --- CONFIGURATION ---
APIFY_TOKEN = os.environ.get("APIFY_TOKEN")
AIRBNB_ACTOR = "automation-lab~airbnb-listing" 
VRBO_ACTOR = "parseforge~vrbo-scraper"

# Search Criteria
LOCATION_QUERY = "Quechee, VT"
MIN_BEDS = 3
GUESTS = 5 # Covers the "sleeps 4 to 6" criteria securely
MAX_GUESTS_ALLOWED = 7 # We drop anything that sleeps 8 or more
MAX_LISTINGS_PER_PLATFORM = 20

# Advanced Pricing Logic
SCARCITY_THRESHOLD = 5 # If total listings found < 5, trigger surge pricing
SURGE_MULTIPLIER = 1.15 # Add 15% if scarcity triggered

# Google Sheets Configuration
EMAIL = "brian22kane@gmail.com"
SHEET_ID = "1FJjmQ5MFGlIy702PT_XbQjTpKrwbrKWAkVi-gQR6d9Q"
SHEET_TAB = "Sheet1" # Assuming you use the same new sheet

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = EMAIL

def calculate_stats(prices):
    if not prices:
        return 0, 0, 0, 0, 0
    prices.sort()
    count = len(prices)
    min_p = prices[0]
    max_p = prices[-1]
    avg_p = sum(prices) / count
    
    # 90th percentile (Upper decile)
    k = (count - 1) * 0.9
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        p90 = prices[int(k)]
    else:
        p90 = prices[int(f)] * (c - k) + prices[int(c)] * (k - f)
        
    return min_p, max_p, avg_p, p90, count

def extract_prices(items, platform):
    prices = []
    for item in items:
        # Filter out massive homes (sleeps 8 or more)
        capacity = item.get("personCapacity") or item.get("sleeps") or item.get("guests") or item.get("maxGuestCapacity")
        if capacity:
            try:
                if int(capacity) > MAX_GUESTS_ALLOWED:
                    continue
            except:
                pass
                
        # Apify actors return prices in varied formats
        price = None
        if platform == "airbnb":
            price = item.get("price") or item.get("pricing", {}).get("rate", {}).get("amount")
        elif platform == "vrbo":
            price = item.get("price") or item.get("nightlyPrice") or item.get("averagePrice")
            
        if price:
            try:
                if isinstance(price, str):
                    price = float(price.replace('$', '').replace(',', '').strip())
                prices.append(float(price))
            except:
                pass
    return prices

def run_apify_actor(actor, payload):
    print(f"Starting {actor}...")
    url = f"https://api.apify.com/v2/acts/{actor}/runs?token={APIFY_TOKEN}"
    res = requests.post(url, json=payload)
    if res.status_code != 201:
        print(f"Failed to start {actor}. Status: {res.status_code}")
        return []
        
    run_id = res.json()["data"]["id"]
    print(f"Run ID: {run_id}. Waiting...")
    
    while True:
        time.sleep(5)
        r = requests.get(f"https://api.apify.com/v2/actor-runs/{run_id}?token={APIFY_TOKEN}")
        status = r.json()["data"]["status"]
        if status in ["SUCCEEDED", "FAILED", "ABORTED"]:
            break
            
    if status == "SUCCEEDED":
        dataset_id = r.json()["data"]["defaultDatasetId"]
        r2 = requests.get(f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={APIFY_TOKEN}")
        return r2.json()
    return []

async def log_to_sheets(target_date, ab_stats, vrbo_stats, combined_p90, total_count, recommendation, notes):
    print("Connecting to Google Sheets via MCP...")
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            try:
                result = await session.call_tool("read_sheet_values", {
                    "user_google_email": EMAIL,
                    "spreadsheet_id": SHEET_ID,
                    "range_name": f"{SHEET_TAB}!A:A",
                })
                row_count = len(result.content) if result.content else 0
            except Exception:
                row_count = 1
                
            next_row = max(row_count + 1, 2)
            
            # Columns: Target Date | AirBnb Min | AirBnb Max | AirBnb Avg | VRBO Min | VRBO Max | VRBO Avg | Recommended Price | Notes
            ab_min, ab_max, ab_avg, _, ab_count = ab_stats
            v_min, v_max, v_avg, _, v_count = vrbo_stats
            
            row_data = [
                target_date,
                f"${ab_min:.2f}" if ab_count else "N/A",
                f"${ab_max:.2f}" if ab_count else "N/A",
                f"${ab_avg:.2f}" if ab_count else "N/A",
                f"${v_min:.2f}" if v_count else "N/A",
                f"${v_max:.2f}" if v_count else "N/A",
                f"${v_avg:.2f}" if v_count else "N/A",
                f"${recommendation:.2f}",
                notes
            ]
            
            write_range = f"{SHEET_TAB}!A{next_row}:I{next_row}"
            await session.call_tool("modify_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": write_range,
                "values": json.dumps([row_data]),
                "value_input_option": "USER_ENTERED",
            })
            print(f"Successfully logged prices to {write_range}!")

def main():
    # Target specific weekend: 6/5 to 6/7
    checkin_date = "2026-06-05"
    checkout_date = "2026-06-07"
    
    print(f"--- Scraping for Date: {checkin_date} to {checkout_date} ---")
    
    # 1. Scrape Airbnb
    airbnb_payload = {
        "locationQueries": [LOCATION_QUERY],
        "checkIn": checkin_date,
        "checkOut": checkout_date,
        "minBedrooms": MIN_BEDS,
        "adults": GUESTS,
        "maxListings": MAX_LISTINGS_PER_PLATFORM,
        "simple": True
    }
    ab_items = run_apify_actor(AIRBNB_ACTOR, airbnb_payload)
    ab_prices = extract_prices(ab_items, "airbnb")
    ab_stats = calculate_stats(ab_prices)
    
    # 2. Scrape VRBO
    vrbo_payload = {
        "location": LOCATION_QUERY,
        "checkIn": checkin_date,
        "checkOut": checkout_date,
        "adults": GUESTS,
        "maxResults": MAX_LISTINGS_PER_PLATFORM
    }
    vrbo_items = run_apify_actor(VRBO_ACTOR, vrbo_payload)
    vrbo_prices = extract_prices(vrbo_items, "vrbo")
    vrbo_stats = calculate_stats(vrbo_prices)
    
    # 3. Combined Logic
    all_prices = ab_prices + vrbo_prices
    _, _, _, combined_p90, total_count = calculate_stats(all_prices)
    
    if total_count == 0:
        print("No listings found for this date. Cannot recommend a price.")
        return
        
    recommendation = combined_p90
    notes = f"Based on P90 of {total_count} listings (3 Beds, {GUESTS} guests)."
    
    if total_count < SCARCITY_THRESHOLD:
        recommendation *= SURGE_MULTIPLIER
        notes += f" SURGE PRICING APPLIED (+15%) due to low supply ({total_count} < {SCARCITY_THRESHOLD})."
        
    print(f"\nTarget Date: {checkin_date}")
    print(f"Airbnb Avg: ${ab_stats[2]:.2f} (from {ab_stats[4]} listings)")
    print(f"VRBO Avg: ${vrbo_stats[2]:.2f} (from {vrbo_stats[4]} listings)")
    print(f"Combined P90 (Upper Decile): ${combined_p90:.2f}")
    print(f"Recommended Price: ${recommendation:.2f}\n")
    print("Notes:", notes)
    
    # 4. Log to Google Sheets
    asyncio.run(log_to_sheets(checkin_date, ab_stats, vrbo_stats, combined_p90, total_count, recommendation, notes))

if __name__ == "__main__":
    main()
