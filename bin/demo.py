# Demo to predict airport wait times using AWS API
import requests
url = "https://nngzr4k3o9.execute-api.us-east-1.amazonaws.com/prod/predict"
print("Airport Wait Time Predictor\n")
date_input = input("Enter date (YYYY-MM-DD): ")
hour = input("Enter hour (0-23): ")
params = {"date": date_input, "hour": hour}
print("\nGetting prediction from API...")
try:
    response = requests.get(url, params=params, timeout=100)
    data = response.json()
except (requests.RequestException, ValueError):
    print("Could not connect to prediction API.")
    exit()
if response.status_code != 200:
    print(data.get("error", "Could not get prediction."))
    exit()
print("\nEstimated airport conditions:")
print("Passenger count:", data["passengers"])
print("Flight count:", data["flights"])
print("Booths being used:", data["booths"])
print("\nForecast weather:")
print("Temperature:", data["temperature"], "F")
print("Precipitation:", data["precipitation"], "in")
print("Wind speed:", data["wind_speed"], "mph")
print("\nPredicted airport wait time:", data["predicted_wait"], "minutes")