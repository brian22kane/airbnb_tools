import os
from dotenv import load_dotenv
load_dotenv()
import requests, time, json

token = os.environ.get("APIFY_TOKEN")
actor = "tri_angle~airbnb-scraper"

print("Starting actor...")
url = f"https://api.apify.com/v2/acts/{actor}/runs?token={token}"
payload = {
    "locationQuery": "Quechee, VT",
    "maxListings": 10
}
res = requests.post(url, json=payload)
print(res.status_code, res.text)
if res.status_code != 201:
    exit(1)

run_id = res.json()["data"]["id"]
print("Run ID:", run_id)

while True:
    time.sleep(5)
    r = requests.get(f"https://api.apify.com/v2/actor-runs/{run_id}?token={token}")
    status = r.json()["data"]["status"]
    print("Status:", status)
    if status in ["SUCCEEDED", "FAILED", "ABORTED"]:
        break

if status == "SUCCEEDED":
    dataset_id = r.json()["data"]["defaultDatasetId"]
    r2 = requests.get(f"https://api.apify.com/v2/datasets/{dataset_id}/items?token={token}")
    items = r2.json()
    print("Found", len(items), "items")
    prices = []
    for item in items:
        # Extract price, it can be under different keys depending on the actor
        print(list(item.keys())[:5])
        break
