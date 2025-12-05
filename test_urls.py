import os
import httpx
import asyncio
from dotenv import load_dotenv

load_dotenv()

CWA_API_KEY = os.environ.get("CWA_API_KEY")

async def test_urls():
    urls = [
        "https://opendata.cwa.gov.tw/api/v1/rest/datastore/F-C0032-001",
        "https://opendata.cwa.gov.tw/v1/rest/datastore/F-C0032-001",
        "https://opendata.cwb.gov.tw/api/v1/rest/datastore/F-C0032-001",
    ]
    
    params = {
        "Authorization": CWA_API_KEY,
        "locationName": "臺北市"
    }
    
    async with httpx.AsyncClient(verify=False) as client:
        for url in urls:
            print(f"Testing {url}...")
            try:
                response = await client.get(url, params=params)
                print(f"Status: {response.status_code}")
                if response.status_code == 200:
                    print("Success!")
                    print(response.json().keys())
                    break
                else:
                    print(f"Failed: {response.text[:100]}")
            except Exception as e:
                print(f"Error: {e}")
            print("-" * 20)

if __name__ == "__main__":
    asyncio.run(test_urls())
