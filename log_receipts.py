import os
from dotenv import load_dotenv
load_dotenv()
"""Read current RAW_DATA rows, then append the two new receipt entries."""
import os, json, asyncio
from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession

os.environ["GOOGLE_OAUTH_CLIENT_ID"] = os.environ.get("GOOGLE_CLIENT_ID")
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = os.environ.get("GOOGLE_CLIENT_SECRET")
os.environ["USER_GOOGLE_EMAIL"] = "brian22kane@gmail.com"

EMAIL = "brian22kane@gmail.com"
SHEET_ID = "1MqyU34kNOV9lJY99eHKRUY1ZMpm6rREg7i92oa6OL6c"

async def main():
    params = StdioServerParameters(
        command="/home/brian/.cache/uv/archive-v0/wJ5ruXItMs9Mw71M/bin/workspace-mcp",
        args=["--transport", "stdio"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # 1. Read all existing rows in RAW_DATA to find last row
            result = await session.call_tool("read_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": "RAW_DATA!A:A",
            })
            print("=== Existing column A data ===")
            row_count = 0
            for c in result.content:
                print(c.text)
                # Count "Row" occurrences to figure out how many rows
                row_count = c.text.count("Row ")
            
            # The next empty row number (1-indexed, row 1 is header)
            next_row = row_count + 1
            print(f"\nNext available row: {next_row}")

            # Receipt links on Drive
            meals_link = "https://drive.google.com/file/d/1GcD5zUTRREtKUEiWrh-SkQXvGtEUO7LW/view"
            hardware_link = "https://drive.google.com/file/d/1t_ndGzUxcFiPd52xTlOwpGucDLVpGZ6S/view"

            # 2. Write Receipt 1: Woodstock Village Market (meals/grocery)
            # Columns: Date | Vendor/Payee | Description | Amount | Transaction Type | Payment Method | Category | Subcategory | Capital vs Expense | Receipt/Proof Link | Notes
            receipt1 = [
                "05/03/2026",
                "Woodstock Village Market",
                "Bounty paper towels & non-food grocery supplies",
                "-36.37",
                "Expense",
                "American Express",
                "Supplies",
                "Cleaning Supplies",
                "Expense",
                meals_link,
                "Woodstock, VT - guest supplies"
            ]

            # 3. Write Receipt 2: ACE Hardware
            receipt2 = [
                "05/03/2026",
                "ACE Hardware (Woodstock)",
                "Tape joint paper, economy orb spring, ant baits (Terro) x2",
                "-26.70",
                "Expense",
                "American Express",
                "Repairs & Maintenance",
                "General Maintenance",
                "Expense",
                hardware_link,
                "Woodstock, VT - maintenance supplies & pest control"
            ]

            # Write both rows
            write_range = f"RAW_DATA!A{next_row}:K{next_row + 1}"
            result = await session.call_tool("modify_sheet_values", {
                "user_google_email": EMAIL,
                "spreadsheet_id": SHEET_ID,
                "range_name": write_range,
                "values": json.dumps([receipt1, receipt2]),
                "value_input_option": "USER_ENTERED",
            })
            print(f"\n=== WRITE RESULT ({write_range}) ===")
            for c in result.content:
                print(c.text)

asyncio.run(main())
