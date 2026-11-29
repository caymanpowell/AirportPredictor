# Get historical weather data from API and save it to s3
import boto3
import json
import csv
import io
from urllib.request import urlopen
from urllib.parse import urlencode

def lambda_handler(event, context):
    bucket = "dtsc3601-airport" # bucket name in s3
    s3 = boto3.client("s3") # create s3 client
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {"latitude": 35.214, "longitude": -80.943, "start_date": "2023-05-03", "end_date": "2026-09-25", "hourly": "temperature_2m,precipitation,wind_speed_10m",
          "temperature_unit": "fahrenheit", "wind_speed_unit": "mph", "precipitation_unit": "inch", "timezone": "America/New_York"}
    response = urlopen(url + "?" + urlencode(params), timeout=60)
    data = json.loads(response.read()) # turn response into json
    weather = data["hourly"]
    file = io.StringIO()
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["datetime", "temperature", "precipitation", "wind_speed"])
    for i in range(len(weather["time"])):
        writer.writerow([weather["time"][i],weather["temperature_2m"][i],weather["precipitation"][i],weather["wind_speed_10m"][i]])
    s3.put_object(Bucket=bucket,Key="api/weather_data.csv", Body=file.getvalue().encode("utf-8"))
    print("Historical weather data uploaded to S3.")