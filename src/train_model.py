# Train model using cleaned wait times data from s3
import os
import json
import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score

def train_model():
    data_folder = os.environ["SM_CHANNEL_TRAIN"]
    model_folder = os.environ["SM_MODEL_DIR"]
    df = pd.read_csv(os.path.join(data_folder, "clean_wait_times.csv"))
    df = df.rename(columns={"totalpassengercount": "TotalPassengerCount", "flightcount": "FlightCount", "boothsused": "BoothsUsed", "averagewait": "AverageWait"}) # Match Athena column names to original column names
    x = df[["hour", "day_of_week", "month", "TotalPassengerCount", "FlightCount", "BoothsUsed", "temperature", "precipitation", "wind_speed"]] # features
    y = df["AverageWait"] # target variable
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42) # split data into training and testing data

    model = RandomForestRegressor(n_estimators=100, random_state=42) # create model
    model.fit(x_train, y_train) # train model
    predictions = model.predict(x_test) # test model
    mae = mean_absolute_error(y_test, predictions) # calculate mean absolute error
    r2 = r2_score(y_test, predictions) # calculate r2 score
    print("MAE:", round(mae, 2))
    print("R2:", round(r2, 2))
    torch.save(model, os.path.join(model_folder, "wait_time_model.pt"))
    df.to_csv(os.path.join(model_folder, "clean_wait_times.csv"), index=False)
    print("Model training completed.")

# Load trained model and historical data
def model_fn(model_dir):
    model = torch.load(os.path.join(model_dir, "wait_time_model.pt"), map_location="cpu", weights_only=False)
    df = pd.read_csv(os.path.join(model_dir, "clean_wait_times.csv"))
    return model, df
# Read data sent to the model
def input_fn(request_body, request_content_type):
    return json.loads(request_body)
# Make prediction
def predict_fn(data, model_data):
    model, df = model_data
    hour = data["hour"]
    day_of_week = data["day_of_week"]
    month = data["month"]
    temperature = data["temperature"]
    precipitation = data["precipitation"]
    wind_speed = data["wind_speed"]
    similar_data = df[(df["hour"] == hour) & (df["day_of_week"] == day_of_week) & (df["month"] == month)] # Find similar historical airport data
    # Use a larger group if there is no exact historical match
    if len(similar_data) == 0:
        similar_data = df[(df["hour"] == hour) & (df["month"] == month)]
    if len(similar_data) == 0:
        similar_data = df[df["hour"] == hour]
    if len(similar_data) == 0:
        return {"error": "No historical airport data for this hour."}
    passengers = round(similar_data["TotalPassengerCount"].mean())
    flights = round(similar_data["FlightCount"].mean())
    booths = round(similar_data["BoothsUsed"].mean())
    prediction_data = pd.DataFrame([{"hour": hour, "day_of_week": day_of_week,  "month": month, "TotalPassengerCount": passengers, "FlightCount": flights, "BoothsUsed": booths, "temperature": temperature, "precipitation": precipitation, "wind_speed": wind_speed}])
    prediction = model.predict(prediction_data)
    return {"passengers": passengers, "flights": flights, "booths": booths, "temperature": temperature, "precipitation": precipitation, "wind_speed": wind_speed, "predicted_wait": round(float(prediction[0]), 2)}
def output_fn(prediction, accept): # Return prediction as JSON
    return json.dumps(prediction).encode("utf-8")

if __name__ == "__main__":
    train_model()