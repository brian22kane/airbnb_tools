import os
import json
import asyncio
import requests
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

load_dotenv()

# --- CONFIGURATION ---
APIFY_TOKEN = os.environ.get("APIFY_TOKEN")
AIRBNB_ACTOR = "automation-lab~airbnb-listing" 
VRBO_ACTOR = "parseforge~vrbo-scraper"

LOCATION_QUERY = "Quechee, VT"
MIN_BEDS = 3
GUESTS = 5
MAX_LISTINGS_PER_PLATFORM = 20

# Google Sheets Configuration
EMAIL = "brian22kane@gmail.com"
SHEET_ID = "1FJjmQ5MFGlIy702PT_XbQjTpKrwbrKWAkVi-gQR6d9Q"
SHEET_TAB = "validation"

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = EMAIL

def run_apify_actor(actor, payload):
    print(f"Starting {actor}...")
    url = f"https://api.apify.com/v2/acts/{actor}/runs?token={APIFY_TOKEN}"
    res = requests.post(url, json=payload)
    if res.status_code != 201:
        print(f"Failed to start {actor}. Status: {res.status_code}")
        if res.status_code == 402:
            print("Apify memory/credit limit reached!")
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

async def log_to_sheets(rows):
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
            write_range = f"{SHEET_TAB}!A{next_row}:H{next_row + len(rows) - 1}"
            
            await session.call_tool("modify_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": write_range,
                "values": json.dumps(rows),
                "value_input_option": "USER_ENTERED",
            })
            print(f"Successfully logged {len(rows)} properties to {write_range}!")

def main():
    checkin_date = "2026-06-05"
    checkout_date = "2026-06-07"
    
    print(f"--- Running Validation for Date: {checkin_date} to {checkout_date} ---")
    
    # Airbnb Payload (we will update this once we identify the bug)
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
    
    # VRBO Payload
    vrbo_payload = {
        "location": LOCATION_QUERY,
        "checkIn": checkin_date,
        "checkOut": checkout_date,
        "adults": GUESTS,
        "maxResults": MAX_LISTINGS_PER_PLATFORM
    }
    vrbo_items = run_apify_actor(VRBO_ACTOR, vrbo_payload)
    
    # Combine and parse properties
    # Columns: Platform, Name, Price, Start Date, End Date, Bedrooms, Sleep Number, URL
    sheet_rows = []
    
    for item in ab_items:
        name = item.get("name", "Unknown")
        url = item.get("url", "")
        price = item.get("price") or item.get("pricing", {}).get("rate", {}).get("amount")
        beds = item.get("bedrooms", "Unknown")
        sleeps = item.get("personCapacity") or item.get("guests") or item.get("sleeps")
        
        sheet_rows.append(["Airbnb", name, price, checkin_date, checkout_date, beds, sleeps, url])
        
    for item in vrbo_items:
        name = item.get("headline", item.get("name", "Unknown"))
        url = item.get("propertyUrl", item.get("url", ""))
        price = item.get("price") or item.get("nightlyPrice") or item.get("averagePrice")
        beds = item.get("bedrooms", "Unknown")
        sleeps = item.get("sleeps", item.get("maxGuestCapacity", "Unknown"))
        
        sheet_rows.append(["VRBO", name, price, checkin_date, checkout_date, beds, sleeps, url])
        
    if sheet_rows:
        asyncio.run(log_to_sheets(sheet_rows))
    else:
        print("No listings found to log!")

if __name__ == "__main__":
    main()
