import boto3
import time
from urllib.parse import urlparse

bucket = "dtsc3601-airport" # bucket name in s3
s3 = boto3.client("s3")
client = boto3.client("athena")
s3.copy_object(Bucket=bucket,CopySource={"Bucket": bucket, "Key": "data/Awt.cbp.gov_CLT_2023-03-05-2026-25-09.csv"}, Key="raw/cbp/wait_times.csv") # Copy airport data into its own folder in s3
def run_query(query): # Run query in Athena
    response = client.start_query_execution(QueryString=query, ResultConfiguration={"OutputLocation": "s3://dtsc3601-airport/athena-results/"})
    query_id = response["QueryExecutionId"]
    while True:
        result = client.get_query_execution(QueryExecutionId=query_id)
        status = result["QueryExecution"]["Status"]["State"]
        if status == "SUCCEEDED":
            return result["QueryExecution"]
        if status == "FAILED" or status == "CANCELLED":
            print(result["QueryExecution"]["Status"])
            raise RuntimeError("Athena query failed.")
        time.sleep(2)
# Create database
run_query("""
CREATE DATABASE IF NOT EXISTS airport_predictor
""")
# Create table for airport data
run_query("""
CREATE EXTERNAL TABLE IF NOT EXISTS airport_predictor.cbp (airportcode string, airportname string, average_0_15_passengercount string, average_121_passengercount string, average_16_30_passengercount string, average_31_45_passengercount string, average_46_60_passengercount string, average_61_90_passengercount string, average_91_120_passengercount string, averagewait string, boothsused string, excludedpassengercount string, flightcount string, flightdate string, globalentrypassengercount string, hourrange string, lastupdated string, maxwait string, nonusapassengeraveragewait string, nonusapassengercount string, nonusapassengermaxwait string, siteid string, terminalname string, totalpassengercount string, usapassengeraveragewait string, usapassengercount string, usapassengermaxwait string)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://dtsc3601-airport/raw/cbp/'
TBLPROPERTIES ('skip.header.line.count'='1')
""")
# Create table for weather data
run_query("""
CREATE EXTERNAL TABLE IF NOT EXISTS airport_predictor.weather (datetime string, temperature string, precipitation string, wind_speed string)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION 's3://dtsc3601-airport/api/'
TBLPROPERTIES ('skip.header.line.count'='1')
""")
# Clean and combine airport and weather data
query = """
SELECT TRY_CAST(SUBSTR(c.hourrange, 1, 2) AS INTEGER) AS hour, DAY_OF_WEEK(TRY_CAST(c.flightdate AS DATE)) - 1 AS day_of_week, MONTH(TRY_CAST(c.flightdate AS DATE)) AS month, TRY_CAST(c.totalpassengercount AS INTEGER) AS totalpassengercount, TRY_CAST(c.flightcount AS INTEGER) AS flightcount, TRY_CAST(c.boothsused AS INTEGER) AS boothsused, TRY_CAST(w.temperature AS DOUBLE) AS temperature, TRY_CAST(w.precipitation AS DOUBLE) AS precipitation, TRY_CAST(w.wind_speed AS DOUBLE) AS wind_speed, TRY_CAST(c.averagewait AS DOUBLE) AS averagewait
FROM airport_predictor.cbp c
INNER JOIN airport_predictor.weather w ON TRY_CAST(c.flightdate AS DATE) = TRY_CAST(SUBSTR(w.datetime, 1, 10) AS DATE) AND SUBSTR(c.hourrange, 1, 2) = SUBSTR(w.datetime, 12, 2)
WHERE TRY_CAST(SUBSTR(c.hourrange, 1, 2) AS INTEGER) BETWEEN 0 AND 23 AND TRY_CAST(c.averagewait AS DOUBLE) >= 0 AND TRY_CAST(c.totalpassengercount AS INTEGER) >= 0 AND TRY_CAST(c.flightcount AS INTEGER) >= 0 AND TRY_CAST(c.boothsused AS INTEGER) >= 0 AND TRY_CAST(w.temperature AS DOUBLE) IS NOT NULL AND TRY_CAST(w.precipitation AS DOUBLE) IS NOT NULL AND TRY_CAST(w.wind_speed AS DOUBLE) IS NOT NULL ORDER BY c.flightdate, hour
"""

result = run_query(query)
query_id = result["QueryExecutionId"] # Check that Athena returned data
rows = client.get_query_results(QueryExecutionId=query_id, MaxResults=2)["ResultSet"]["Rows"]
if len(rows) < 2:
    raise RuntimeError("No cleaned data returned.")
output = urlparse(result["ResultConfiguration"]["OutputLocation"]) # Get location of Athena results
s3.copy_object(Bucket=bucket,CopySource={ "Bucket": output.netloc, "Key": output.path.lstrip("/") }, Key="data/clean_wait_times.csv") # Save cleaned data to s3
print("Cleaned data uploaded to S3.")