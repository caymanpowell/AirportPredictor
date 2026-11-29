# Train and deploy model using SageMaker
import sagemaker
from sagemaker.pytorch import PyTorch
from sagemaker.serverless import ServerlessInferenceConfig
bucket = "dtsc3601-airport"
role = sagemaker.get_execution_role()
session = sagemaker.Session(default_bucket=bucket)
training_data_s3 = "s3://dtsc3601-airport/data/clean_wait_times.csv"
estimator = PyTorch(entry_point="train_model.py", source_dir="src", role=role, instance_count=1, instance_type="ml.g5.xlarge", max_run=900, framework_version="2.5.1", py_version="py311", output_path="s3://dtsc3601-airport/models/", sagemaker_session=session) # Set up training job
estimator.fit({"train": training_data_s3}) # Train model
print("Model trained successfully.")
model = estimator.create_model(entry_point="train_model.py", source_dir="src",model_server_workers=1) # Create model for deployment
serverless_config = ServerlessInferenceConfig(memory_size_in_mb=3072,max_concurrency=2) # Configure serverless inference
model.deploy(endpoint_name="airport-wait-time", serverless_inference_config=serverless_config) # Deploy model
print("Model deployed successfully.")