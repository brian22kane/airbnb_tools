from dotenv import load_dotenv
load_dotenv()
import os
import json
import asyncio
from mcp.client.stdio import stdio_client
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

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

# Use Drive API to copy the xlsx as a native Google Sheet
drive_service = build("drive", "v3", credentials=creds)

xlsx_file_id = "1PEv-T8AhVvgtU37RSbxUIOVKaNOmfX4V"
folder_id = "1rCSaFl_4S4J2LLpD-DsEwPFvH-BqUlX5"

# Copy the file, converting to Google Sheets format
copied = drive_service.files().copy(
    fileId=xlsx_file_id,
    body={
        "name": "STR_Financial_Template",
        "mimeType": "application/vnd.google-apps.spreadsheet",
        "parents": [folder_id],
    },
    fields="id,name,mimeType,webViewLink"
).execute()

print(f"Converted successfully!")
print(f"  Name: {copied['name']}")
print(f"  ID: {copied['id']}")
print(f"  Type: {copied['mimeType']}")
print(f"  Link: {copied['webViewLink']}")
