import pulumi
from pulumi_aws import s3

bucket = s3.Bucket("production-hm-data-lake")

pulumi.export("bucket_name", bucket.id)
