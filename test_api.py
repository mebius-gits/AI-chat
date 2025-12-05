import asyncio
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

async def test_weather_api():
    api_key = os.environ.get("CWA_API_KEY")
    if not api_key:
        print("Error: CWA_API_KEY not found in .env")
        return

    url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/F-C0032-001"
    location = "臺北市"
    
    params = {
        "Authorization": api_key,
        "locationName": location
    }
    
    print(f"Testing API with URL: {url}")
    print(f"Params: {params}")
    
    async with httpx.AsyncClient(verify=False) as client:
        try:
            response = await client.get(url, params=params)
            print(f"Status Code: {response.status_code}")
            if response.status_code == 200:
                data = response.json()
                if data.get("success") == "true":
                    print("API Call Successful!")
                    records = data.get("records", {})
                    loc = records.get("location", [])
                    if loc:
                        print(f"Found data for: {loc[0]['locationName']}")
                    else:
                        print("No location data found in response.")
                else:
                    print("API returned success=false")
                    print(data)
            else:
                print("API Call Failed")
                print(response.text)
        except Exception as e:
            print(f"Exception occurred: {e}")

if __name__ == "__main__":
    asyncio.run(test_weather_api())
