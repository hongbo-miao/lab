#!/usr/bin/env bash
set -e

echo "# Uninstall Kafka"
# kubectl delete --namespace=hm-kafka --filename=kubernetes/manifests/hm-kafka/hm-kafka/kafka-persistent.yaml
kubectl delete --namespace=hm-kafka --filename=kubernetes/manifests/hm-kafka/hm-kafka/kafka-persistent-single.yaml
kubectl delete --filename="https://strimzi.io/install/latest?namespace=hm-kafka"
kubectl delete namespace hm-kafka
echo "=================================================="

echo "# Delete Kafka truststore"
KAFKA_DATA_PATH="kubernetes/data/hm-kafka/hm-kafka"
rm -f "${KAFKA_DATA_PATH}/ca.crt"
rm -f "${KAFKA_DATA_PATH}/kafka-truststore.jks"
echo "=================================================="
