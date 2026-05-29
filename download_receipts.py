import os
from dotenv import load_dotenv
load_dotenv()
"""Download the two receipt images from Drive."""
import os, json, asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import io

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = "brian22kane@gmail.com"

# Load stored credentials
creds_path = "/home/brian/.google_workspace_mcp/credentials/brian22kane@gmail.com.json"
with open(creds_path) as f:
    creds_data = json.load(f)

creds = Credentials(
    token=creds_data.get("token"),
    refresh_token=creds_data.get("refresh_token"),
    token_uri=creds_data.get("token_uri", "https://oauth2.googleapis.com/token"),
    client_id=os.environ["GOOGLE_OAUTH_CLIENT_ID"],
    client_secret=os.environ["GOOGLE_OAUTH_CLIENT_SECRET"],
)

drive_service = build("drive", "v3", credentials=creds)

receipts = [
    ("1GcD5zUTRREtKUEiWrh-SkQXvGtEUO7LW", "may3rd_meals.jpg"),
    ("1t_ndGzUxcFiPd52xTlOwpGucDLVpGZ6S", "May3rd_homedepot.jpg"),
]

os.makedirs("/home/brian/projects/receipts", exist_ok=True)

for file_id, filename in receipts:
    request = drive_service.files().get_media(fileId=file_id)
    content = request.execute()
    path = f"/home/brian/projects/receipts/{filename}"
    with open(path, "wb") as f:
        f.write(content)
    print(f"Downloaded {filename} ({len(content)} bytes) -> {path}")
