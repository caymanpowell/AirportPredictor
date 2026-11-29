# Ask user for date and time and predict airport wait time
import boto3
import json
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.request import urlopen
from urllib.parse import urlencode
from botocore.config import Config

runtime = boto3.client("sagemaker-runtime",config=Config(read_timeout=90,retries={"total_max_attempts": 1}))
endpoint = "airport-wait-time"
# Return API response
def respond(status, data):
    return {"statusCode": status,"headers": {"Content-Type": "application/json"}, "body": json.dumps(data)}
def lambda_handler(event, context):
    params = event.get("queryStringParameters") or {}
    try:
        date_input = params["date"]
        hour = int(params["hour"])
        date = datetime.strptime(date_input, "%Y-%m-%d")
    except (KeyError, ValueError):
        return respond(400, {"error": "Enter a valid date and hour."})
    if hour < 0 or hour > 23:
        return respond(400, {"error": "Hour must be between 0 and 23."})
    today = datetime.now(ZoneInfo("America/New_York")).date()
    if (date.date() - today).days < 0 or (date.date() - today).days > 7:
        return respond(400, {"error": "Date must be between today and 7 days from today."})
    month = date.month
    day_of_week = date.weekday()
    date_input = date.strftime("%Y-%m-%d")
    url = "https://api.open-meteo.com/v1/forecast" # weather api url
    params = {"latitude": 35.214, "longitude": -80.943, "hourly": "temperature_2m,precipitation,wind_speed_10m", "temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch", "forecast_days": 8, "timezone": "America/New_York"}
    print("Getting weather data from API...")
    try:
        response = urlopen(url + "?" + urlencode(params), timeout=15)
        data = json.loads(response.read())
    except Exception as error:
        print(error)
        return respond(502, {"error": "Could not get weather data."})   
    if hour < 10: # fix formatting if hour is less than 10
        target_time = date_input + "T0" + str(hour) + ":00"
    else:
        target_time = date_input + "T" + str(hour) + ":00"
    try:
        if target_time not in data["hourly"]["time"]:
            return respond(400, {"error": "Weather forecast is not available for that time."})
        index = data["hourly"]["time"].index(target_time)
        temperature = data["hourly"]["temperature_2m"][index]
        precipitation = data["hourly"]["precipitation"][index]
        wind_speed = data["hourly"]["wind_speed_10m"][index]
    except (KeyError, IndexError):
        return respond(502, {"error": "Weather data is incomplete."})
    if temperature is None or precipitation is None or wind_speed is None:
        return respond(502, {"error": "Weather data is incomplete."})
    prediction_data = {"hour": hour, "day_of_week": day_of_week, "month": month, "temperature": temperature, "precipitation": precipitation, "wind_speed": wind_speed} # Create data for model
    try: # Request prediction from SageMaker
        response = runtime.invoke_endpoint(EndpointName=endpoint, ContentType="application/json", Accept="application/json", Body=json.dumps(prediction_data).encode("utf-8"))
        result = json.loads(response["Body"].read())
    except Exception as error:
        print(error)
        return respond(502, {"error": "Could not get model prediction."})
    if "error" in result:
        return respond(400, result)
    return respond(200, result)