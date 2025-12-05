import os
import json
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from azure.ai.inference import ChatCompletionsClient
from azure.ai.inference.models import SystemMessage, UserMessage, AssistantMessage, ToolMessage
from azure.core.credentials import AzureKeyCredential
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
ENDPOINT = "https://models.github.ai/inference"
MODEL_NAME = "openai/gpt-4o"

# Check for token
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
CWA_API_KEY = os.environ.get("CWA_API_KEY")

if not GITHUB_TOKEN:
    print("Warning: GITHUB_TOKEN environment variable is not set.")

try:
    client = ChatCompletionsClient(
        endpoint=ENDPOINT,
        credential=AzureKeyCredential(GITHUB_TOKEN) if GITHUB_TOKEN else None,
    )
except Exception as e:
    client = None
    print(f"Failed to initialize client: {e}")

class ChatRequest(BaseModel):
    message: str

# Tool Definitions
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_forecast",
            "description": "Get the weather forecast for a specific city in Taiwan (e.g., 臺北市, 臺中市).",
            "parameters": {
                "type": "object",
                "properties": {
                    "location_name": {
                        "type": "string",
                        "description": "The name of the city in Traditional Chinese (e.g., 臺北市, 新北市, 桃園市, 臺中市, 臺南市, 高雄市).",
                    },
                },
                "required": ["location_name"],
            },
        },
    }
]

async def get_weather_forecast(location_name: str):
    print(f"DEBUG: get_weather_forecast called with '{location_name}'")
    
    # Normalize city names
    city_mapping = {
        "台北": "臺北市",
        "台北市": "臺北市",
        "台中": "臺中市",
        "台中市": "臺中市",
        "台南": "臺南市",
        "台南市": "臺南市",
        "台東": "臺東市",
        "台東市": "臺東市",
        "高雄": "高雄市",
        "新北": "新北市",
        "桃園": "桃園市",
        "基隆": "基隆市",
        "新竹": "新竹市",
        "嘉義": "嘉義市",
        "苗栗": "苗栗縣",
        "彰化": "彰化縣",
        "南投": "南投縣",
        "雲林": "雲林縣",
        "屏東": "屏東縣",
        "宜蘭": "宜蘭縣",
        "花蓮": "花蓮縣",
        "澎湖": "澎湖縣",
        "金門": "金門縣",
        "連江": "連江縣"
    }
    
    location_name = city_mapping.get(location_name, location_name)
    print(f"DEBUG: Normalized location name to '{location_name}'")

    if not CWA_API_KEY:
        print("DEBUG: CWA_API_KEY is missing")
        return "Error: CWA_API_KEY is not set in the environment variables. Please provide a valid API key."
    
    # F-C0032-001 is the General Weather Forecast (36 hours)
    url = "https://opendata.cwa.gov.tw/api/v1/rest/datastore/F-C0032-001"
    params = {
        "Authorization": CWA_API_KEY,
        "locationName": location_name
    }
    
    async with httpx.AsyncClient(verify=False) as http_client:
        try:
            print(f"DEBUG: Requesting {url} with params {params}")
            response = await http_client.get(url, params=params)
            print(f"DEBUG: API Response Status: {response.status_code}")
            response.raise_for_status()
            data = response.json()
            
            records = data.get("records", {})
            location = records.get("location", [])
            
            if not location:
                print(f"DEBUG: No location found in records. Records keys: {records.keys()}")
                return f"No weather data found for {location_name}. Please check the city name (e.g., try '臺北市' instead of '台北')."
            
            weather_elements = location[0].get("weatherElement", [])

            
            # Map element names to readable labels
            element_map = {
                "Wx": "Condition",
                "PoP": "Rain Probability",
                "MinT": "Min Temp",
                "MaxT": "Max Temp",
                "CI": "Comfort Index"
            }
            
            # Helper to get emoji for weather condition
            def get_weather_icon(condition):
                if "雨" in condition: return "🌧️"
                if "晴" in condition: return "☀️"
                if "雲" in condition or "陰" in condition: return "☁️"
                if "雷" in condition: return "⚡"
                if "雪" in condition: return "❄️"
                if "霧" in condition: return "🌫️"
                return "🌤️"

            # We will group by time intervals
            forecasts = {}
            
            # Initialize forecasts dict with time keys first to ensure order
            # The API returns 3 time intervals, usually consistent across elements
            if weather_elements:
                first_element = weather_elements[0]
                for time in first_element.get("time", []):
                    start = time.get("startTime")[5:-3] # MM-DD HH:MM
                    end = time.get("endTime")[5:-3]     # MM-DD HH:MM
                    time_key = f"{start} ~ {end}"
                    forecasts[time_key] = {}

            for element in weather_elements:
                element_name = element.get("elementName")
                
                for time in element.get("time", []):
                    start = time.get("startTime")[5:-3]
                    end = time.get("endTime")[5:-3]
                    time_key = f"{start} ~ {end}"
                    
                    if time_key not in forecasts:
                        forecasts[time_key] = {}
                    
                    parameter = time.get("parameter", {}).get("parameterName")
                    unit = time.get("parameter", {}).get("parameterUnit", "")
                    
                    val = parameter
                    # Store raw values for easier HTML construction
                    forecasts[time_key][element_name] = val
            
            # Construct HTML
            html = f'<div class="weather-card">'
            html += f'<div class="weather-header">'
            html += f'<div class="weather-location"><span class="weather-icon-large">📍</span> {location_name}</div>'
            html += f'</div>'
            
            html += f'<div class="weather-forecast-list">'
            
            for time_range, values in forecasts.items():
                condition = values.get("Wx", "Unknown")
                pop = values.get("PoP", "0")
                min_t = values.get("MinT", "?")
                max_t = values.get("MaxT", "?")
                comfort = values.get("CI", "")
                icon = get_weather_icon(condition)
                
                html += f'<div class="weather-forecast-item">'
                html += f'<div class="weather-time-range"><span>🕒</span> {time_range}</div>'
                
                html += f'<div class="weather-main-info">'
                html += f'<div class="weather-condition-badge"><span>{icon}</span> {condition}</div>'
                html += f'<div class="weather-temp-range">{min_t}°C - {max_t}°C</div>'
                html += f'</div>'
                
                html += f'<div class="weather-details-row">'
                html += f'<div class="weather-detail-item"><span>☔</span> 降雨率 {pop}%</div>'
                html += f'<div class="weather-detail-item"><span>👕</span> {comfort}</div>'
                html += f'</div>'
                
                html += f'</div>' # End item
                
            html += f'</div>' # End list
            html += f'</div>' # End card
                        
            return html
            
        except httpx.HTTPStatusError as e:
            return f"API Error: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            return f"Error fetching weather data: {str(e)}"

@app.get("/")
async def root():
    return {"message": "Hello from FastAPI"}

@app.get("/health")
async def health():
    if not client:
        raise HTTPException(status_code=500, detail="Azure AI Client not initialized. Check GITHUB_TOKEN.")
    return {"status": "ok"}

@app.post("/chat")
async def chat(request: ChatRequest):
    if not client:
        raise HTTPException(status_code=500, detail="Azure AI Client not initialized. Check GITHUB_TOKEN.")
    
    messages = [
        SystemMessage(content="You are a helpful assistant. You can retrieve weather forecasts for cities in Taiwan using the get_weather_forecast tool. Always use Traditional Chinese for city names when calling the tool. IMPORTANT: The get_weather_forecast tool returns a pre-formatted HTML card. When you receive this HTML, you MUST include it EXACTLY as is in your final response. Do NOT wrap it in markdown code blocks (```). Do NOT summarize it. Do NOT convert it to text. Just output the raw HTML string."),
        UserMessage(content=request.message),
    ]
    
    try:
        # First call to model
        response = client.complete(
            messages=messages,
            model=MODEL_NAME,
            tools=tools
        )
        
        # Check if tool call is needed
        if response.choices[0].finish_reason == "tool_calls":
            assistant_msg = response.choices[0].message
            messages.append(assistant_msg)
            
            tool_calls = assistant_msg.tool_calls
            if tool_calls:
                for tool_call in tool_calls:
                    if tool_call.function.name == "get_weather_forecast":
                        try:
                            args = json.loads(tool_call.function.arguments)
                            location = args.get("location_name")
                            print(f"Calling tool get_weather_forecast with location: {location}")
                            
                            tool_result = await get_weather_forecast(location)
                            
                            messages.append(ToolMessage(
                                tool_call_id=tool_call.id,
                                content=tool_result
                            ))
                        except Exception as e:
                            messages.append(ToolMessage(
                                tool_call_id=tool_call.id,
                                content=f"Error executing tool: {str(e)}"
                            ))
                
                # Second call to model with tool results
                response = client.complete(
                    messages=messages,
                    model=MODEL_NAME,
                    tools=tools
                )
        print(response.choices[0].message.content)
        return {"response": response.choices[0].message.content}
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
