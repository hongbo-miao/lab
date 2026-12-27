import pulumi
from pulumi_aws import s3

bucket = s3.Bucket("production-hm")

pulumi.export("bucket_name", bucket.id)
