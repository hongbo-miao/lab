output "data_lake_s3_bucket_name" {
  value = module.s3_bucket_data_lake.name
}
output "data_lake_s3_bucket_arn" {
  value = module.s3_bucket_data_lake.arn
}
output "tracker_kafka_cluster_arn" {
  value = module.tracker_kafka_cluster.arn
}
