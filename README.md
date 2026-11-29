# Airport Wait Time Predictor

Airport Wait Time Predictor is a predictive analytics project that forecasts average CBP processing wait times at Charlotte Douglas International Airport (CLT). The project uses historical airport processing data, airport operating conditions, and weather information to estimate future wait times.

The project uses Amazon S3, Athena, AWS Lambda, SageMaker AI, and API Gateway. Data preprocessing, model training, and predictions are performed in AWS

[Full Project Documentation](docs/DOCUMENTATION.md)

## Group 9

- Cayman Powell
- Ryan Moser
- Elijah Ford
- Brendan Higgins

## Installation

### Requirements

The project requires Python 3 and uses the deployed AWS API.

### Clone the Repository

```bash
git clone https://github.com/caymanpowell/AirportPredictor.git
cd AirportPredictor
```

### Create a Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install Required Libraries

For the demo: 
```bash
python -m pip install requests
```

For submitting AWS preprocessing, training, and deployment jobs:
```bash
python -m pip install -r requirements.txt
```

## Get Started/Demo

Run:

```bash
python bin/demo.py
```

Enter a date between today and seven days from today and an hour from 0 to 23. Dates and hours are interpreted in the Charlotte time zone (America/New_York).

The demo sends the date and hour to the deployed REST API. AWS Lambda retrieves forecast weather from Open-Meteo, and the SageMaker serverless endpoint estimates airport operating conditions and makes a prediction. The demo displays the estimated passenger count, flight count, booths used, forecast weather, and predicted average CBP processing wait time in minutes.

## Full Project

The full project uses AWS resources. The initial dataset is stored in Amazon S3 before the pipeline is run.

### 1. Retrieve Historical Weather Data

Deploy `src/get_weather_data.py` as the `airport-get-weather` Lambda function and invoke it with an empty JSON test event.

### 2. Preprocess the Data

Run:
```bash
python src/preprocessing.py
```

The script submits SQL queries to Amazon Athena. Athena creates time features, joins airport and weather records by date and hour, removes missing and invalid values, and selects the model features. The query results are copied directly within S3 to `data/clean_wait_times.csv`.

### 3. Train and Deploy the Model

Run:
```bash
python src/deploy.py
```

The script starts a SageMaker training job that runs `src/train_model.py`. The training job reads the cleaned dataset from S3, splits it into training and testing sets, trains a `RandomForestRegressor`, and evaluates the model using MAE and R-squared. SageMaker stores the model artifact in S3.

The deployment script then creates a SageMaker serverless endpoint named `airport-wait-time`. The endpoint uses the trained model and historical data to make predictions.

### 4. Make a Prediction

Deploy `src/predict.py` as the `airport-predict` Lambda function. Connect it to a REST API in API Gateway using a `GET /predict` method with Lambda proxy integration, and deploy the API to the `prod` stage.

The API accepts `date` and `hour` query parameters. The prediction Lambda retrieves the forecast weather and invokes the SageMaker endpoint, which estimates passenger count, flight count, and booth usage from historical records before predicting wait time.

Once deployed, users can make predictions through `bin/demo.py` without running the training pipeline again.

## Model

The model is a Random Forest regression model with 100 trees and a random state of 42. The dataset is split into 80% training and 20% testing data.

The input features are:

- Hour
- Day of week
- Month
- Passenger count
- Flight count
- Booths used
- Temperature
- Precipitation
- Wind speed

The output is `AverageWait`, which represents the predicted average CBP processing wait time in minutes. The model is a regression model because the output is a continuous numerical value.

## Data

The historical airport data comes from CBP Airport Wait Times data for Charlotte Douglas International Airport. The project uses data covering May 3, 2023 through September 25, 2026. Historical and forecast weather information is retrieved from the Open-Meteo API.

The cleaned training dataset is included in:

```text
s3://dtsc3601-airport/data/clean_wait_times.csv
```

The cleaned dataset contains:

- `hour`
- `day_of_week`
- `month`
- `TotalPassengerCount`
- `FlightCount`
- `BoothsUsed`
- `temperature`
- `precipitation`
- `wind_speed`
- `AverageWait`

Historical and forecast weather information is retrieved from the Open-Meteo API.

## Project Files

### `bin/demo.py`

Collects user input, sends an API request, and displays the prediction returned from AWS.

### `src/get_weather_data.py`

Runs in Lambda, retrieves historical weather information from Open-Meteo, and writes it directly to S3.

### `src/preprocessing.py`

Submits Athena SQL queries that combine and clean the historical airport and weather data, then copies the processed dataset within S3.

### `src/train_model.py`

Trains and evaluates the Random Forest in SageMaker. Also contains the inference functions that load the model, estimate airport conditions, and make predictions in the deployed endpoint.

### `src/predict.py`

Runs in Lambda, validates the requested date and hour, retrieves forecast weather, invokes the SageMaker endpoint, and returns a JSON response.

### `src/deploy.py`

Starts a SageMaker training job and deploys the resulting model to a serverless endpoint.

## Project Structure

```text
AirportPredictor/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── bin/
│   └── demo.py
├── docs/
│   └── DOCUMENTATION.md
├── src/
│   ├── get_weather_data.py
│   ├── preprocessing.py
│   ├── train_model.py
│   ├── deploy.py
│   ├── predict.py
│   └── requirements.txt
└── data/
    └── clean_wait_times.csv
```

## Limitations

The model is trained using CBP processing data from Charlotte Douglas International Airport and should not be treated as a prediction of TSA security wait times or wait times at other airports. Future passenger count, flight count, and booth usage are estimated from similar historical records rather than actual future operating data. Weather forecasts may also change as the requested date approaches.

## Questions

For questions about the project, contact Cayman Powell at cpowel71@charlotte.edu.

## License

This project is licensed under the Apache License 2.0. See the [LICENSE](LICENSE) file for more information.
