import logging
import time

import boto3
from botocore.client import BaseClient
from sagemaker.core import image_uris
from sagemaker.core.helper.session_helper import Session

logger = logging.getLogger(__name__)


def check_endpoint_status(
    sagemaker_client: BaseClient,
    sagemaker_endpoint_name: str,
) -> None:
    while (
        status := sagemaker_client.describe_endpoint(
            EndpointName=sagemaker_endpoint_name,
        )["EndpointStatus"]
    ) == "Creating":
        logger.info(f"{status = }")
        time.sleep(30)


def deploy() -> None:
    model_name = "resnet-50"

    # `sagemaker_execution_role = sagemaker.get_execution_role()` only works in the Jupyter notebook hosted by Amazon SageMaker
    aws_account_id = boto3.client("sts").get_caller_identity()["Account"]
    sagemaker_execution_role = f"arn:aws:iam::{aws_account_id}:role/AmazonSageMakerExecutionRole-hm-sagemaker-notebook"

    sagemaker_session = Session(boto_session=boto3.Session())
    sagemaker_model_name = f"{model_name}-model"
    sagemaker_endpoint_config_name = f"{model_name}-endpoint-config"
    sagemaker_endpoint_name = f"{model_name}-endpoint"
    model_s3_url = f"s3://{sagemaker_session.default_bucket()}/{model_name}/"

    instance_type = "ml.g4dn.4xlarge"
    triton_server_image_uri = image_uris.retrieve(
        framework="sagemaker-tritonserver",
        region=boto3.Session().region_name,
        version="26.05",
        instance_type=instance_type,
    )

    # Create a model
    sagemaker_client = boto3.client("sagemaker")
    res = sagemaker_client.create_model(
        ModelName=sagemaker_model_name,
        ExecutionRoleArn=sagemaker_execution_role,
        PrimaryContainer={
            "Image": triton_server_image_uri,
            "ModelDataUrl": model_s3_url,
            "Mode": "MultiModel",
        },
    )
    logger.info(f"Model Arn: {res['ModelArn']}")

    # Create an endpoint config
    res = sagemaker_client.create_endpoint_config(
        EndpointConfigName=sagemaker_endpoint_config_name,
        ProductionVariants=[
            {
                "InstanceType": instance_type,
                # The default AMI has an NVIDIA driver too old for the CUDA version in the Triton image
                "InferenceAmiVersion": "al2023-ami-sagemaker-inference-gpu-4-1",
                "InitialVariantWeight": 1,
                "InitialInstanceCount": 1,
                "ModelName": sagemaker_model_name,
                "VariantName": "AllTraffic",
            },
        ],
    )
    logger.info(f"Endpoint Config Arn: {res['EndpointConfigArn']}")

    # Create an endpoint
    res = sagemaker_client.create_endpoint(
        EndpointName=sagemaker_endpoint_name,
        EndpointConfigName=sagemaker_endpoint_config_name,
    )
    logger.info(f"Endpoint Arn: {res['EndpointArn']}")

    check_endpoint_status(sagemaker_client, sagemaker_endpoint_name)

    # Perform auto-scaling of the endpoint based on GPU memory utilization
    # This is the format in which application autoscaling references the endpoint
    resource_id = "endpoint/" + sagemaker_endpoint_name + "/variant/" + "AllTraffic"
    auto_scaling_client = boto3.client("application-autoscaling")
    auto_scaling_client.register_scalable_target(
        ServiceNamespace="sagemaker",
        ResourceId=resource_id,
        ScalableDimension="sagemaker:variant:DesiredInstanceCount",
        MinCapacity=1,
        MaxCapacity=5,
    )
    # GPUMemoryUtilization metric
    auto_scaling_client.put_scaling_policy(
        PolicyName="GPUUtil-ScalingPolicy",
        ServiceNamespace="sagemaker",
        ResourceId=resource_id,
        ScalableDimension="sagemaker:variant:DesiredInstanceCount",  # SageMaker supports only instance count
        PolicyType="TargetTrackingScaling",  # StepScaling, TargetTrackingScaling
        TargetTrackingScalingPolicyConfiguration={
            # Scale out when GPU utilization hits GPUUtilization target value.
            "TargetValue": 60.0,
            "CustomizedMetricSpecification": {
                "MetricName": "GPUUtilization",
                "Namespace": "/aws/sagemaker/Endpoints",
                "Dimensions": [
                    {"Name": "EndpointName", "Value": sagemaker_endpoint_name},
                    {"Name": "VariantName", "Value": "AllTraffic"},
                ],
                "Statistic": "Average",  # Average, Minimum, Maximum, SampleCount, Sum
                "Unit": "Percent",
            },
            "ScaleInCooldown": 600,
            "ScaleOutCooldown": 200,
        },
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    deploy()
