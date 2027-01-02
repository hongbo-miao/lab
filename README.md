<div align="center">
  <p>
    <a href="https://www.hongbomiao.com"><img width="100" src="web/app/public/favicon.png" alt="Jellyfish" /></a>
  </p>
  <h2>lab</h2>
  <p>research &amp; development</p>
  <p>
    <a href="https://github.com/hongbo-miao/lab/actions"><img alt="GitHub Actions" src="https://img.shields.io/github/actions/workflow/status/hongbo-miao/lab/docker-publish.yaml?branch=main" /></a>
    <a href="https://depfu.com/github/hongbo-miao/lab"><img alt="Depfu" src="https://img.shields.io/depfu/dependencies/github/hongbo-miao%2Flab" /></a>
    <a href="https://stats.uptimerobot.com/RoOoGTvyWN"><img alt="Uptime Robot status" src="https://img.shields.io/uptimerobot/status/m783305207-c7842815153e530df85633fe" /></a>
    <a href="https://www.http3check.net/?host=hongbomiao.com"><img alt="HTTP/3" src="https://img.shields.io/badge/http%2F3-supported-brightgreen" /></a>
    <a href="https://codecov.io/gh/hongbo-miao/lab"><img alt="Codecov" src="https://img.shields.io/codecov/c/github/hongbo-miao/lab" /></a>
  </p>
  <p>
    <a href="https://hitsofcode.com/github/hongbo-miao/lab/view?branch=main"><img alt="Code hits" src="https://hitsofcode.com/github/hongbo-miao/lab?branch=main&label=code%20hits" /></a>
    <a href="https://github.com/hongbo-miao/lab"><img alt="Code lines" src="https://img.shields.io/endpoint?url=https://gist.githubusercontent.com/hongbo-miao/ecff3e2b8226a5c1406b0c2e2622e968/raw/code_line_count.json" /></a>
    <a href="https://github.com/hongbo-miao/lab/graphs/contributors"><img alt="Commit activity" src="https://img.shields.io/github/commit-activity/y/hongbo-miao/lab"></a>
  </p>
  <p>
    <a href="https://developer.mozilla.org/en-US/observatory/analyze?host=www.hongbomiao.com"><img alt="Mozilla HTTP observatory grade" src="https://img.shields.io/mozilla-observatory/grade/www.hongbomiao.com" /></a>
    <a href="https://app.codacy.com/gh/hongbo-miao/lab/dashboard"><img alt="Codacy grade" src="https://img.shields.io/codacy/grade/5e62043bd61143a4b78c89e86162db48" /></a>
  </p>
  <p>
    <a href="https://github.com/hongbo-miao/lab/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/hongbo-miao/lab" /></a>
  </p>
</div>

---

# 🌊 introduction

Exploring ideas, experimenting, and sharing knowledge. The current focus is physical AI and AI agents.

# 🪸 architecture

Some experiments go beyond what's practical in production. Take what works for you and leave the rest.

> [!NOTE]
> The diagram may take a moment to load.

![Architecture](https://github.com/user-attachments/assets/4169ea11-0d30-4630-8e8d-aaf66dc5e3f3)

# 🐚 tech stack

## physical AI

### robot learning

- **World Model** - Neural network that learns to predict what happens next, so a policy can practice inside it
- **Imitation Learning** - Robot learning technique that trains a policy to reproduce demonstrated behavior
- **Differentiable Simulation** - Simulation whose equations can be differentiated, so a policy can learn from exact gradients
- **Domain Randomization** - Training technique that varies simulator settings so a policy transfers to the real world

### world foundation models (WFMs)

- **NVIDIA Cosmos** - Platform for physical AI featuring generative world foundation models (WFMs), guardrails, and accelerated data processing pipelines

### robot simulation

- **MuJoCo** - Physics engine for robotics, biomechanics, and control
- **Newton** - Warp-based GPU physics engine for robotics
- **Genesis World** - GPU multiphysics simulator for robotics and physical AI
- **NVIDIA Omniverse** - OpenUSD platform for physical AI and digital twins
  - **NVIDIA Isaac Sim** - Robotics simulator for robot testing and synthetic data
    - **NVIDIA Isaac Lab** - Robot learning framework for reinforcement and imitation learning
      - **NVIDIA Dex** - Framework for training dexterous robot hands and grippers

### vision-language-action models (VLAs)

- **Alpamayo 1** - Reasoning-based vision-language-action (VLA) model
- **openpi** - Flow-based and autoregressive vision-language-action models (π₀, π₀-FAST, π₀.₅) pre-trained on 10k+ hours of robot data for robotic manipulation across various platforms including ALOHA, DROID, and custom robots
- **OpenVLA** - Vision-language-action model for robotic manipulation that processes visual observations and language instructions to generate robot actions, fine-tuned from prism-dinosiglip-224px (DINOv2 ViT-L/14 and ViT-SO400M-14-SigLIP vision backbones, LLaMA 2 language model)

### robotics

- **ROS** - Robot operating system
  - **rclrs** - ROS client library for Rust

### autonomy

- **MetaDrive** - Driving simulator with procedurally generated roads and traffic
- **nuscenes-devkit** - nuScenes autonomous driving dataset toolkit

### automotive

- **Qt Quick** - Cross-platform application development framework
- **QML** - Qt modeling language

## AI agents

- Robot-Use Agent (RUA)
  - **Fast-RUA** - Real-time robot-use agent with an open-source SFT and reinforcement learning pipeline
  - **uni-robot-agent** - Unified harness for robot-use agents across simulators and physical robots
- Agent Sandbox
  - **Agent Sandbox** - Kubernetes-native controller for managing isolated, stateful workloads for AI agents and reinforcement learning
  - **OpenShell** - Secure runtime for AI agents with sandboxing and policy-enforced access to network and filesystem resources
  - **OpenSandbox** - Sandbox platform for AI agents with a unified API across Docker and Kubernetes, supporting isolated code, browser, and desktop environments
- Agent Virtualization
  - **Firecracker** - Virtual machine monitor (VMM) for microVMs that isolate serverless functions and AI agent sandboxes
- Agent Communication Protocol
  - **Model Context Protocol (MCP)**
  - **Agent2Agent Protocol (A2A)**
  - **Agent Communication Protocol (ACP)**
- Agent Framework
  - **Rig** - Large language model (LLM) application framework
  - **PydanticAI** - Large language model (LLM) agent framework
  - **LangGraph** - Large language model (LLM) workflow library
  - **LlamaIndex** - Large language model (LLM) data framework
- Prompt Optimization
  - **GEPA** - Prompt optimizer that uses a large language model (LLM) to study an agent's failures and rewrite its prompt
- Agent Evaluation
  - **Inspect AI** - Evaluation framework that scores what an AI agent answers, which tools it calls and what it changes
- Agent Security
  - **NeMo Guardrails** - Framework that checks an AI agent's tool calls and their results while it runs, and blocks the unsafe ones
  - **promptfoo** - Security testing tool that attacks an AI agent, for example with prompt injection, and checks what the agent does
- Agent Memory
  - **Mem0** - Memory layer

## AI models

### large language models (LLMs)

- Model Architecture
  - Transformer
    - **Mixture of Experts (MoE)** - Sparse transformer that routes each token to top-k expert sub-networks, activating only a fraction of total parameters to scale model capacity efficiently
    - **Dense Transformer** - Standard transformer where all parameters (attention + FFN layers) are active for every token using full self-attention across the sequence
  - State Space Model (SSM)
    - **Mamba 2** - State space model architecture for efficient sequence modeling with linear-time complexity
- Embedding
  - **Model2Vec** - Fast static text embeddings distilled from Sentence Transformers
- Tokenization
  - **Byte-Pair Encoding (BPE)** - Subword tokenization

### pre-training

- Training Paradigm
  - Causal Language Model (CLM)
    - **MiniMax M2.1** - Decoder-only sparse Mixture-of-Experts (MoE) model for autoregressive text generation
    - **Qwen3** - Decoder-only transformer model for autoregressive text generation
  - Masked Language Model (MLM)
    - **NeoBERT** - BERT-style encoder with Rotary Positional Embedding (RoPE), RMSNorm, SwiGLU activations, and a context length of 4,096 tokens.
    - **ModernBERT** - BERT-style encoder with Rotary Positional Embedding (RoPE), Flash Attention, GeGLU activations, and a context length of 8,192 tokens.
- Training Optimization
  - **DeepSpeed** - Deep learning optimization library for easy, efficient, and effective distributed training and inference
    - **Zero Redundancy Optimizer (ZeRO)** - Memory optimization through partitioning optimizer states, gradients, and parameters
    - **ZeRO-Infinity** - CPU/Non-Volatile Memory Express (NVMe) offloading for training models beyond GPU memory limits
    - **3D Parallelism** - Combined data, pipeline, and tensor parallelism strategy
    - **Ulysses Sequence Parallelism** - Sequence splitting for efficient long-context processing
    - **DeepSpeed-MoE** - Optimized training and inference for Mixture of Experts (MoE) models
  - **Accelerate** - Hugging Face library for distributed training across CPU, multi-GPU, and TPU with mixed precision (FP16/BFloat16/FP8) and DeepSpeed, Fully Sharded Data Parallel (FSDP), Megatron-LM integration
  - **Automatic Mixed Precision** - Mixed precision FP16/FP32 training

### post-training

- Fine-Tuning
  - **Group Relative Policy Optimization (GRPO)** - Reinforcement learning algorithm that estimates baselines from group scores instead of critic models, reducing memory usage while maintaining training effectiveness
  - **REINFORCE Leave-One-Out (RLOO)** - Reinforcement learning algorithm that compares each response with the average reward of the other responses to the same prompt, without a critic model
  - **Direct Preference Optimization (DPO)** - Alignment technique that directly optimizes language models on human preference data without requiring a separate reward model
  - **Proximal Policy Optimization (PPO)** - Reinforcement learning algorithm that uses a clipped surrogate objective to enable stable policy updates while preventing destructively large parameter changes
  - **Supervised Fine-Tuning (SFT)** - Training technique that updates all model parameters using labeled instruction-response pairs
  - **Quantized Low-Rank Adaptation (QLoRA)** - Memory-efficient fine-tuning method that combines 4-bit quantization with Low-Rank Adaptation (LoRA) to enable training large models on limited GPU memory
  - **Low-Rank Adaptation (LoRA)** - Parameter-efficient fine-tuning method that trains low-rank decomposition matrices instead of full model weights
  - **Tinker** - Managed distributed training API with low-level control
  - **TRL** - Hugging Face library for training large language models with reinforcement learning including Supervised Fine-Tuning (SFT), Proximal Policy Optimization (PPO), and Direct Preference Optimization (DPO)
  - **Unsloth** - Efficient large language model (LLM) fine-tuning on single GPU via custom Triton kernels
  - **Axolotl** - YAML-driven distributed large language model (LLM) fine-tuning
  - **SWIFT** - Distributed large language model (LLM) fine-tuning with support for multiple algorithms and optimization techniques
  - **LLaMA-Factory** - Distributed large language model (LLM) fine-tuning with optional web interface
  - **PEFT** - Hugging Face library implementing parameter-efficient fine-tuning methods including Low-Rank Adaptation (LoRA), prefix tuning, and adapters
- Quantization
  - **torchao** - PyTorch-native quantization and sparsification

### inference

- **SGLang** - High-throughput large language model (LLM) and vision language model (VLM) inference
  - **SpecForge** - Training framework for speculative decoding draft models served by SGLang (e.g., DFlash2)
- **vLLM** - High-throughput large language model (LLM) inference
  - **vLLM Production Stack** - Kubernetes-native reference system for cluster-wide vLLM deployment, request routing, and observability
  - **LMCache** - Distributed key-value (KV) cache layer that enables cache sharing and offloading across instances to reduce Time to First Token (TTFT)
- **MLX LM** - Large language model (LLM) inference for Apple silicon
- **PMetal** - Large language model (LLM) and vision language model (VLM) inference and fine-tuning in Rust for Apple silicon
- **llama.cpp** - High-performance large language model (LLM) inference in C/C++
- **Ollama** - Local large language model (LLM) inference
- **LM Studio** - Local large language model (LLM) inference
- **Speculative Decoding** - Acceleration technique using draft models
- **KV Caching** - Memory optimization technique caching key/value pairs from self-attention to accelerate auto-regressive decoding
- **Transformers** - Model-definition framework for machine learning models
  - **Optimum** - Hardware-acceleration toolkit for optimizing model training and inference across specific backends (e.g., ONNX Runtime, Intel, AMD, AWS Trainium)

### evaluation

- **DeepEval** - Large language model (LLM) evaluation framework

### multimodal models

- Embedding
  - **OpenCLIP** - Multimodal embedding model for images and text
  - **ImageBind** - Multimodal embedding model for images, text, audio, video, depth, thermal, and inertial measurement units (IMUs)
- Multimodal Model
  - **Qwen3-Omni** - Omni multimodal model with text, audio, image, video understanding and real-time speech generation

### generative models

- **FLUX 3** - Flow matching transformer for text-to-image (T2I) generation and image editing
- **Flow Matching** - Continuous-time generative modeling technique that learns a vector field to transport a simple distribution to a complex data distribution
- **Diffusion Model** - Continuous-time generative modeling technique that learns to reverse a multi-step noising process to reconstruct data from Gaussian noise
- **Stable Diffusion** - Latent diffusion model (LDM) architecture designed for high-resolution text-to-image (T2I) generation by performing the diffusion process in a compressed latent space
- **Diffusers** - Diffusion models for image, video, and audio generation
- **ComfyUI** - Node-based interface for diffusion model workflows
- **Neural Ordinary Differential Equation (Neural ODE)** - Neural network architecture that models continuous-time dynamics by parameterizing the derivative of hidden states as a neural network, solved using ordinary differential equation (ODE) solvers
- **torchdiffeq** - PyTorch differentiable ordinary differential equation (ODE) solvers
- **Variational Autoencoder (VAE)** - Latent-variable generative modeling technique that learns to map data to a probabilistic distribution and reconstruct it via an encoder-decoder architecture

### small language models (SLMs)

- Small Language Model (SLM)
  - **Gemma 3 270M** - Small language model (SLM)

### vision-language models (VLMs)

- Vision Language Model (VLM)
  - **Qwen3-VL** - Vision language model (VLM)

## AI infrastructure

### AI workloads

- **SkyPilot** - Sky computing
- **Ray** - Distributed computing framework
- **Volcano** - Kubernetes batch scheduling system
- **NVIDIA Triton Inference Server** - Inference server

### machine learning operations (MLOps)

- **Weights & Biases** - Experiment tracking, model registry
- **MLflow** - Experiment tracking, model registry, model deployment
- **Kubeflow** - Machine learning orchestration, experiment tracking, model registry, model serving
- **Feast** - Feature store
- **Metaflow** - Machine learning orchestration
- **DVC** - Data version control
- **TensorBoard** - Experiment tracking and visualization

### infrastructure as code and automation

- **OpenTofu** - Infrastructure as code (IaC)
- **Pulumi** - Infrastructure as code (IaC)
- **Atlantis** - OpenTofu and Terraform pull request automation
- **Ansible** - Configuration management and automation
- **Packer** - Machine image building
- **Multipass** - Virtual machine management
- **Vagrant** - Development environments building and distributing

### cloud platforms

- **Nebius**
  - **Object Storage** - Object storage
  - **Managed Service for Kubernetes** - Kubernetes
- **Cloudflare**
  - **CDN** - Content delivery network (CDN)
  - **DDoS Protection** - Distributed denial-of-service (DDoS) protection
  - **DNS** - Domain Name System (DNS) web service
  - **R2** - Object storage
  - **Tunnel** - Tunneling
- **Google Cloud**
  - **BigQuery** - Data warehouse
    - **BigQuery ML** - BigQuery machine learning
  - **Dataprep** - Data cleaning
  - **Looker Studio** - Data visualization
  - **Vertex AI** - Machine learning platform
- **Amazon Web Services**
  - **Amazon Athena** - Serverless query service
  - **Amazon Bedrock** - Generative AI model service
  - **Amazon CloudTrail** - Data governance, data compliance, data auditing
  - **Amazon DynamoDB** - NoSQL database
  - **Amazon EBS** - Block storage
  - **Amazon EC2** - Cloud computing
  - **Amazon ECR** - Container registry
  - **Amazon EKS** - Kubernetes
  - **Amazon EMR** - Big data platform
  - **Amazon EventBridge** - Serverless event bus
  - **Amazon MSK** - Kafka
  - **Amazon RDS** - Relational database service
  - **Amazon Route 53** - Domain Name System (DNS) web service
  - **Amazon S3** - Object storage
    - **Mountpoint for Amazon S3** - High-performance file client for mounting Amazon S3 as a local file system
  - **Amazon Redshift** - Data warehouse
  - **Amazon SageMaker AI** - Machine learning platform
  - **Amazon SQS** - Queue
  - **Amazon VPC** - Virtual private cloud
  - **AWS Batch** - Batch computing
  - **AWS Certificate Manager** - SSL/TLS certificate management
  - **AWS CloudFormation** - Infrastructure as code (IaC)
  - **AWS CodeCommit** - Version control
  - **AWS Glue** - Serverless data integration
    - **AWS Glue Crawler** - Data source discovery
    - **AWS Glue Data Catalog** - Central metadata repository
    - **AWS Glue DataBrew** - Data cleaning
  - **AWS IAM** - Identity and access management
  - **AWS IoT Core** - Internet of Things (IoT)
  - **AWS KMS** - Key management service
  - **AWS Lake Formation** - Data lake governance
  - **AWS ParallelCluster** - High performance computing (HPC) cluster management
    - **NICE DCV** - Remote display
  - **AWS Secrets Manager** - Password management

## AI applications

- Large Language Model (LLM) Gateway
  - **LiteLLM** - Large language model (LLM) gateway
- AI Chat Interface
  - **Open WebUI** - AI chat interface

## multimodal data platform

### data ingestion

- **Apache SeaTunnel** - Distributed batch & streaming data sync framework
- **Airbyte** - Data integration and extract-load-transform (ELT) platform

### data crawling

- **Crawl4AI** - Web data scraping, crawling
- **Firecrawl** - Web data scraping, crawling, extraction

### data extraction

- Document Data Extraction
  - **MinerU** - Document data extraction
  - **olmOCR** - Document data extraction
  - **Docling** - Document data extraction
  - **pypdf** - PDF manipulation
- Named Entity Recognition (NER)
  - **GLiNER** - Named entity recognition
  - **BERT** - General-purpose language model (fine-tuned for named entity recognition)

### data annotation

- **Label Studio** - Data annotation

### data orchestration

- **Dagster** - Asset-based data orchestration platform
- **Prefect** - Python-native workflow orchestration platform
- **DBOS** - Database-backed durable execution framework
- **Temporal** - Durable execution platform for stateful workflows
- **Argo Workflows** - Kubernetes-native workflow engine that runs each step in its own container
- **Apache Airflow** - DAG-based workflow orchestration platform

### data processing

- **CocoIndex** - AI-native data transformation framework
- **Pathway** - Real-time data processing framework
- **Apache Fluss** - Streaming storage for real-time analytics
- **Apache Flink** - Data processing framework
  - **flink-streaming-java** - Flink
  - **flink-model-openai** - Flink OpenAI model provider
  - **Flink CDC** - Distributed real-time and batch change data capture (CDC) data integration tool
- **Apache Spark** - Data processing framework
  - **Spark Connect** - Decoupled client-server architecture for remote Spark connectivity
  - **Spark ML** - Spark machine learning
  - **pyspark** - Spark API library
- **Apache Sedona** - Spatial data processing framework
- **NATS** - Edge and cloud native messaging system
  - **nats-py** - NATS Python client
  - **async-nats** - NATS Rust client
- **Apache Pulsar** - Distributed event streaming and messaging platform
  - Management tool
    - **Dekaf** - Pulsar management
- **Apache Kafka** - Distributed event streaming platform
  - Client
    - **librdkafka** - Kafka C/C++ client
      - **libserdes** - AVRO serialization and deserialization
    - **confluent-kafka** - Kafka Python client
    - **rust-rdkafka** - Kafka Rust client
  - Schema registry
    - **Confluent Schema Registry** - Schema Registry
    - **Apicurio Registry** - Schema Registry
  - Replication
    - **MirrorMaker** - Data replicating
  - Connector
    - **Debezium** - Distributed change-data-capture (CDC) platform
    - **debezium-connector-postgres** - PostgreSQL CDC source connector
    - **confluentinc-kafka-connect-jdbc** - JDBC source and sink connector
    - **confluentinc-kafka-connect-s3** - Amazon S3 Sink Connector
    - **snowflake-kafka-connector** - Snowflake Sink Connector
    - **kafka-connect-elasticsearch** - Elasticsearch sink connector
    - **http-connector-for-apache-kafka** - HTTP sink connector
    - **kafka-connect-avro-converter** - Confluent Avro converter
    - **apicurio-registry-distro-connect-converter** - Apicurio Avro converter
  - Operator
    - **Strimzi Kafka Operator** - Kubernetes operator for deploying and managing Kafka clusters
  - Management tool
    - **Redpanda Console** - Kafka management
    - **AKHQ** - Kafka management
    - **UI for Apache Kafka** - Kafka management
    - **topicctl** - Kafka topic management

### data transformation

- **dbt** - Data transformation

### data transport

- **Arrow Flight** - High-performance data transport framework
- **ZeroMQ** - High-performance asynchronous messaging library
  - **NetMQ** - C# implementation of ZeroMQ
  - **zmq.rs** - Rust implementation of ZeroMQ
- **Dust DDS** - Data distribution service (DDS) middleware framework

### media streaming

- **LiveKit** - WebRTC Selective Forwarding Unit (SFU) infrastructure designed for highly scalable, sub-second latency audio, video, and data applications (e.g., video calls, voice agents, and live conferencing)
- **MediaMTX** - Zero-dependency, protocol-agnostic media server and proxy used for publishing, routing, recording, and playing back streams across multiple protocols (RTSP, RTMP, HLS, WebRTC, SRT)
- **GStreamer** - Pipeline-based multimedia framework
- **Icecast** - Media server primarily optimized for internet radio and live audio broadcasting (MP3, AAC, FLAC, Opus)

### data formats

- **Lance** - Columnar file format for machine learning
- **Vortex** - Arrow-compatible columnar format
- **LeRobotDataset** - Robot learning dataset format
- **MCAP** - Multimodal log file format
- **RRD** - Rerun recording file format
- **Apache Parquet** - On-disk columnar format
- **Apache Arrow** - In-memory columnar format
- **OpenZL** - Format-aware compression framework
- **ZipNN** - Lossless compression for model weights
- **Zstandard (zstd)** - General-purpose lossless compression algorithm
- **Protocol Buffers (Protobuf)** - Data serialization format
- **GeoJSON** - Geospatial data interchange format
- **HDF5** - Hierarchical data format
- **MF4** - Measurement data format (MDF)
- **BLF** - Binary log format
- **TRC** - PEAK-System trace capture

### databases, warehouses, and lakehouses

- **LanceDB** - Embedded vector database
- **Qdrant** - Distributed vector database
- **Chroma** - Embedded and distributed vector database
- **Faiss** - Vector search and similarity library
- **Apache Paimon** - Streaming data lakehouse
- **Apache Iceberg** - Data lakehouse
- **Delta Lake** - Data lakehouse
- **Apache Doris** - High-performance analytical database
- **StarRocks** - High-performance analytical database
- **Trino** - Distributed SQL query engine
- **ClickHouse** - Column-oriented SQL database
- **DuckDB** - Embedded analytical SQL database
- **Snowflake** - Data warehouse
- **PostgreSQL** - Object-relational database
  - **Patroni** - PostgreSQL high-availability (HA) template
  - **Postgres Operator** - PostgreSQL cluster provisioning
  - **pgAdmin** - PostgreSQL management tool
  - Extension
    - **pg_graphql** - GraphQL
- **TimescaleDB** - Time-series SQL database
- **YugabyteDB** - Distributed SQL database
- **SQLite** - Embedded relational SQL database
  - **Turso** - Edge-hosted distributed database
- **MySQL** - Relational database
  - **MariaDB** - Fork of MySQL
- **VictoriaMetrics** - Distributed time-series database
- **Prometheus** - Time-series database
- **InfluxDB** - Distributed time-series database
- **Loki** - Log aggregation system
- **Valkey** - Distributed in-memory key-value store
- **RocksDB** - Embedded key-value store
- **FoundationDB** - Distributed transactional key-value store
- **RustFS** - Distributed, high-performance object storage system
- **Dgraph** - Distributed graph database
- **Relate** - Embedded graph database with vector search
- **Elasticsearch** - Distributed document-oriented search engine
- **Apache Cassandra** - Distributed wide-column NoSQL database
- **golang-migrate/migrate** - Database migrations
- **Apache Hive** - Distributed data warehousing and SQL-like query language system built on top of Apache Hadoop
- **Apache Hadoop** - Software utility collection
  - **Apache Hadoop HDFS (Distributed File System)** - Distributed file system
  - **Apache Hadoop YARN (Yet Another Resource Negotiator)** - Resource management and job scheduling framework
  - **Apache Hadoop MapReduce** - Data processing framework
- **Apache ZooKeeper** - Distributed coordination system

### data catalogs

- **Apache Polaris** - Apache Iceberg REST catalog
- **Lakekeeper** - Apache Iceberg REST catalog
- **Nimtable** - Apache Iceberg observability and control plane (table inspection, compaction, and optimization)
- **Nessie** - Apache Iceberg transactional data catalog
- **AWS Glue Data Catalog** - Serverless, centralized metadata repository

### data quality

- Data drift
  - Covariate shift
  - Concept drift
  - Univariate drift
    - Jensen-Shannon distance - categorical and continuous
    - Hellinger - categorical and continuous
    - Wasserstein - continuous
    - Kolmogorov-Smirnov - continuous
    - L-infinity - categorical
    - Chi2 - categorical
  - Multivariate drift
- Performance estimation
  - Direct loss estimation (DLE) - Regression
    - Mean absolute error (MAE)
    - Mean absolute percentage error (MAPE)
    - Mean squared error (MSE)
    - Root mean squared error (RMSE)
    - Mean squared logarithmic error (MSLE)
    - Root mean squared logarithmic error (RMSLE)
  - Confidence-based performance estimation (CBPE)- Classification
    - Confusion matrix
    - ROC AUC
    - Accuracy
    - Precision
    - Recall
    - F1 score

### data analytics

- **marimo** - Reactive Python notebook
- **Narwhals** - Compatibility layer between DataFrame libraries
- **pandas** - Data analysis library
  - **Polars** - High-performance DataFrame library
  - **Daft** - Distributed DataFrame library
  - **cuDF** - GPU-powered DataFrame library
  - **Modin** - Distributed DataFrame library
  - **GeoPandas** - Spatial data library
  - **AWS SDK for pandas** - pandas integration with AWS services
- **NumPy** - Array computation library
  - **CuPy** - GPU-accelerated array computation library
  - **Numba** - NumPy-aware Just-in-time (JIT) compiler
- **NetworkX** - Network analysis library
- **JupyterLab** - Web-based interactive computing platform
  - **nb-clean** - Jupyter notebook cleaning
- **Databricks** - Data analytics platform
- **Palantir** - Data analytics platform

### data visualization

- **Rerun** - Multimodal data visualization for computer vision and robotics
- **Grafana** - Monitoring, observability, and real-time data visualization
- **Metabase** - Business intelligence (BI) data visualization
- **Apache Superset** - Business intelligence (BI) data visualization
- **Plotly** - Interactive scientific, engineering, and business data visualization
- **Tableau** - Business intelligence (BI) data visualization
- **IADS** - Flight test data visualization

### data applications

- **Gradio** - Machine learning application building
- **Streamlit** - Data application building
- **Dash** - Data application and dashboard building
- **PyGWalker** - Data exploration
- **Odoo** - Enterprise resource planning (ERP) and customer relationship management (CRM)

## voice AI

- Automatic Speech Recognition (ASR)
  - Automatic Speech Recognition (ASR) Models
    - **Parakeet TDT** - Fast Conformer-based Token-and-Duration Transducer (TDT) automatic speech recognition (ASR) model
    - **Qwen3-ASR** - Large language model (LLM)-based automatic speech recognition (ASR) model
    - **Cohere Transcribe** - Conformer encoder + Transformer decoder automatic speech recognition (ASR) model
    - **Zipformer** - Multi-scale U-Net-like Transformer-based automatic speech recognition (ASR) model
    - **Whisper** - Transformer-based automatic speech recognition (ASR) model
  - Automatic Speech Recognition (ASR) Inference
    - **transcribe.cpp** - High-performance inference for many automatic speech recognition (ASR) models in C/C++
    - **sherpa-onnx** - Real-time, on-device voice activity detector (VAD), speaker diarization, speech recognition (ASR), and text-to-speech (TTS) using ONNX models
    - **NVIDIA NeMo** - Conversational AI toolkit for building, training, and fine-tuning speech AI models (automatic speech recognition (ASR), text-to-speech (TTS)) and large language models (LLMs)
    - **WhisperKit** - On-device Whisper for Apple
    - **whisper.cpp** - High-performance Whisper inference in C/C++
    - **Faster Whisper** - Fast Whisper inference using CTranslate2
    - **WhisperX** - Whisper-based transcription with word-level timestamps and speaker diarization
  - Automatic Speech Recognition (ASR) Evaluation
    - **JiWER** - Automatic speech recognition evaluation, including word error rate (WER), match error rate (MER), word information lost (WIL), word information preserved (WIP), and character error rate (CER)
- Speaker Diarization
  - **Streaming Sortformer Diarizer 4spk** - Real-time speaker diarization model for up to 4 speakers using a streaming Transformer-based architecture
- Voice Activity Detection (VAD)
  - **TEN VAD** - Lightweight streaming neural VAD optimized for high precision and extremely low latency in real-time conversational systems
  - **Silero VAD** - Pre-trained LSTM-based deep neural network voice activity detector providing high accuracy and robustness across noisy conditions
  - **WebRTC VAD** - Lightweight Gaussian Mixture Model (GMM)-based voice activity detector optimized for ultra-low-latency real-time communication
  - **RNNoise VAD** - Recurrent Neural Network (RNN)-based noise suppression system with implicit voice activity detection
- Inverse Text Normalization (ITN)
  - **text-processing-rs** - Inverse text normalization (ITN) and text normalization (TN) library
- Speech Quality Assessment
  - **Signal-to-Noise Ratio (SNR)** - Reference-free metric comparing speech-frame power against the noise-floor power found in the natural pauses in speech
  - **TorchAudio-Squim** - TorchAudio Speech Quality and Intelligibility Measures (SQUIM) models for reference-free estimation of speech quality metrics
    - **Wideband Perceptual Estimation of Speech Quality (PESQ)** - Reference-free perceptual speech quality metric approximating the mean opinion score (MOS)
    - **Short-Time Objective Intelligibility (STOI)** - Reference-free metric estimating how intelligible the speech is
    - **Scale-Invariant Signal-to-Distortion Ratio (SI-SDR)** - Reference-free metric estimating how much of the signal is clean speech versus distortion
- Noise Suppression / Noise Cancellation
  - **RNNoise** - Lightweight recurrent neural network (RNN)-based real-time noise suppression system
- Audio Signal Analysis
  - **Librosa** - Audio signal analysis
- **Strudel** - JavaScript port of Tidal Cycles for live coding dynamic music patterns

## computer vision

- **3D Gaussian Splatting (3DGS)** - 3D scene reconstruction from photos, using millions of small Gaussians that render in real time
- Vision Transformer (ViT)
  - **DINOv3** - Self-supervised vision transformer (ViT) model
- **AnyUp** - Universal feature upsampling
- **Ultralytics YOLOv12** - Object detection model
- **supervision** - Computer vision library
- **Open3D** - 3D data processing
- **PyVista** - 3D plotting and mesh analysis
- **OpenCV** - Computer vision library
- **Visualization Toolkit (VTK)** - Image processing, 3D graphics, volume rendering and visualization

## machine learning (ML)

### frameworks and libraries

- **PyTorch** - Machine learning
  - **torchvision** - PyTorch computer vision models and utilities
  - **TorchAudio** - PyTorch audio and signal processing
  - **PyTorch Geometric** - PyTorch geometric deep learning extension
- **Flax** - Neural network for JAX
  - **Optax** - Gradient processing and optimization for JAX
- **Lightning** - Deep Learning framework
- **NVIDIA Data Loading Library (DALI)** - GPU-accelerated data loading and preprocessing pipeline
- **Optuna** - Hyperparameter optimization framework
- **hydra-zen** - Pythonic configuration management built on Hydra
- **NeuralForecast** - Neural forecasting
- **AutoGluon** - Automated machine learning (AutoML) library
- **OGB** - Open graph benchmark
- **scikit-learn** - Machine learning library
  - **cuML** - GPU-accelerated machine learning library

### reinforcement learning (RL)

- **Gymnasium** - Reinforcement learning environment toolkit
- **Actor-Critic Algorithm** - Policy gradient method combining actor (policy) and critic (value) networks
- **Q-Learning** - Model-free reinforcement learning algorithm for learning optimal actions

### model compression

- **Knowledge Distillation** - Training technique where a small student model learns from the output probabilities of a large teacher model

### recommendation systems

- **SASRec** - Transformer that reads a person's history like a sentence and predicts the next item
- **Maximal Marginal Relevance (MMR)** - Re-ranking technique that balances relevance and variety
- **Matrix Factorization** - Collaborative filtering technique that learns a vector for each person and each item

### liquid neural networks (LNNs)

- **Liquid Neural Network (LNN)** - A continuous-time recurrent neural architecture with adaptive, dynamic behavior inspired by biological neurons, optimized for robust time-series modeling, control, and robotics

### graph neural networks (GNNs)

- **Graph Neural Network (GNN)** - A neural network architecture designed to process graph-structured data by iteratively aggregating information from neighboring nodes, enabling learning on non-Euclidean domains like social networks, molecules, and knowledge graphs

### convolutional neural networks (CNNs)

- **Convolutional Neural Network (CNN)** - A deep learning architecture that uses learnable convolutional filters to automatically detect spatial hierarchies and local patterns in data, primarily used for image recognition, computer vision, and spatial data processing

### ensemble learning

- Boosting
  - Gradient boosting
    - CatBoost
    - LightGBM
    - XGBoost
  - Adaptive boosting
    - AdaBoost
- Stacking
- Bagging

### regression analysis

- Linear regression
- Polynomial regression
- Lasso regression (L1 regularization)
- Ridge regression (L2 regularization)
- Elastic net (L1 + L2 regularization)
- Logistic regression
- Bayesian regression
- Stepwise regression
- Robust regression
- Ecological regression
- Quantile regression

### evolutionary algorithms (EAs)

- **Genetic Algorithm (GA)** - Optimization algorithm inspired by natural selection, using mutation, crossover, and selection

## simulation

- **Godot** - Game engine for 2D and 3D games
- **Renode** - Multi-node embedded systems simulation and virtual development framework
- **Surrogate Modeling Toolbox (SMT)** - Surrogate modeling
- **AnyLogic** - Simulation modeling tool
- **MATLAB** - Programming and numeric computing platform
  - Runtime
    - **RunMat** - High-performance MATLAB-compatible runtime with JIT compilation and GPU acceleration
  - Toolbox
    - **5G Toolbox** - 5G communications systems simulation, analysis, and testing
      - **6G Exploration Library** - 6G communications systems simulation, analysis, and testing
    - **Aerospace Toolbox** - Aerospace vehicle motion analysis and visualization
    - **Automated Driving Toolbox** - ADAS and autonomous driving systems design, simulation, and testing
    - **Bioinformatics Toolbox** - Genomic and proteomic data analysis and visualization
    - **Computer Vision Toolbox** - Computer vision, 3D vision, and video processing systems design and testing
    - **Database Toolbox** - Relational and NoSQL databases interacting
    - **Lidar Toolbox** - Lidar processing systems design, analysis, and testing
    - **Navigation Toolbox** - Autonomous navigation algorithms design, simulation, and deployment
    - **Satellite Communications Toolbox** - Satellite communications systems simulation
    - **Signal Processing Toolbox** - Signal processing and analysis
    - **Simulink** - Simulation and model-based designing
      - **Simscape** - Multidomain physical systems simulation
- **VeriStand** - Real-time testing and simulation
- **LabVIEW** - Graphical programming environment

## aerospace

- **PX4** - Flight control software
- **QGroundControl** - Ground control station (GCS) for unmanned aerial vehicles (UAVs)
- **BlueSky** - Air traffic simulator
- **X-Plane** - Flight simulator
- **AeroSandbox** - Aircraft design and optimization
- **OpenAeroStruct** - Aerostructural optimization
- **OpenMDAO** - Multidisciplinary analysis and optimization
- **OpenFOAM** - Computational fluid dynamics (CFD)
- **ParaView** - Post-processing visualization
- **CubeSat** - Miniaturized satellite
- **fr24sdk** - Flightradar24 SDK

## embedded systems

- **Embassy** - Asynchronous Rust framework for bare-metal embedded systems
- **FreeRTOS** - Real-time operating system
- **Mender** - Over-the-air (OTA) software update and fleet management platform
- **Yocto Project** - Linux distribution creating
- **ASTERIOS** - Real-time, safety-critical applications development
- **RISC-V** - Open standard instruction set architecture (ISA)
- **Jetson Nano** - Single-board computer (SBC)
- **Jetson TX2** - Single-board computer (SBC)
- **Raspberry Pi 4 Model B** - Single-board computer (SBC)
- **BeagleBone Black** - Microcontroller board
- **Arduino Uno** - Microcontroller board
- **cantools** - Controller Area Network (CAN) bus tools
- **python-can** - Controller Area Network (CAN) bus library
- **pySerial** - Serial communication library

### digital design

- **Verilog** - Hardware description language
- **VHDL** - Hardware description language

## networking

### network programmability

- **P4** - Programming Protocol-independent Packet Processors

### network analysis

- **TShark** - Network protocol analyzer

### network security

- **strongSwan** - Internet Protocol Security (IPsec) virtual private network (VPN) daemon with Internet Key Exchange version 2 (IKEv2)

### communication protocols and standards

- **Open Systems Interconnection (OSI) model**
  - Layer 1: Physical layer
    - Serial protocols
      - **Inter-Integrated Circuit (I²C)**
      - **Serial Peripheral Interface (SPI)**
      - **Controller Area Network (CAN)**
  - Layer 2: Data link layer
    - Ethernet
    - Wi-Fi
  - Layer 3: Network layer
    - **The Internet Protocol (IP)**
      - **IPv4**
      - **IPv6**
    - Time protocols
      - **Network Time Protocol (NTP)**
      - **Precision Time Protocol (PTP)**
      - **IRIG-B Time Protocol**
  - Layer 4: Transport layer
    - **User Datagram Protocol (UDP)**
    - **Transmission Control Protocol (TCP)**
    - **QUIC**
  - Layer 5: Session layer
    - **WebSocket**
    - **Web Real-Time Communication (WebRTC)**
    - **WebTransport**
  - Layer 6: Presentation layer
    - **Remote Procedure Call (RPC)**
      - RPC frameworks
        - **Apache Avro**
        - **Apache Thrift**
        - **gRPC Remote Procedure Calls (gRPC)**
      - Binary data serialization formats
        - **Avro**
        - **Thrift**
        - **Protocol Buffers (Protobuf)**
        - **FlatBuffers**
        - **Cap'n Proto**
          - **pycapnp** - Python bindings for Cap'n Proto C++ runtime library
          - **capnp-stub-gen** - Cap'n Proto Python type stub generator
          - **capnp** - Cap'n Proto Rust runtime library
          - **capnpc** - Cap'n Proto schema compiler for Rust
  - Layer 7: Application layer
    - **Hypertext Transfer Protocol (HTTP)**
      - **Hypertext Transfer Protocol Secure (HTTPS)**
      - **HTTP/0.9** - TCP/IP
      - **HTTP/1.0** - TCP/IP
      - **HTTP/1.1** - TCP/IP
      - **HTTP/2** - TCP/IP
      - **HTTP/3** - QUIC + UDP
    - File transfer protocols
      - **File Transfer Protocol (FTP)**
        - **Secure File Transfer Protocol (SFTP)**
      - **Server Message Block (SMB)**
      - **Web Distributed Authoring and Versioning (WebDAV)**
    - Email protocols
      - **Post Office Protocol (POP)**
      - **Simple Mail Transfer Protocol (SMTP)**
      - **Internet Message Access Protocol (IMAP)**
    - **MQTT**

### software-defined radio (SDR)

- **SoapySDR** - Vendor-neutral software-defined radio (SDR) hardware abstraction library
- **RTLSDR-Airband** - Multichannel AM/narrowband-FM voice demodulator and audio streamer
- **GNU Radio** - Signal processing runtime and software development toolkit for software-defined radio (SDR)
- **Liquid-DSP** - Digital signal processing (DSP) library for software-defined radio (SDR)
- **redsea** - Radio data system (RDS) decoder for FM broadcast
- **Airspy R2** - High-performance software-defined radio (SDR) receiver
- **LimeSDR Mini 2.0** - LMS7002M-based full-duplex software-defined radio (SDR) transceiver
- **RTL-SDR Blog V4** - RTL2832U-based software-defined radio (SDR) receiver

### wireless networking standards

- **6G**
- **5.5G** - 5G Advanced
- **5G** - 5G New Radio (NR)
- **4.5G** - Long-Term Evolution (LTE) Advanced Pro
- **4G** - Long-Term Evolution (LTE) Advanced
- **3.9G** - Long-Term Evolution (LTE)
- **3G**
- **2G**
- **1G**

## computing

### compiler infrastructure

- **LLVM** - Compiler infrastructure

### parallel computing

- **CUDA** - Parallel computing language
- **Triton** - Parallel computing language
- **Taichi** - Parallel computing language

### high-performance computing (HPC)

- **JAX** - High-performance numerical computing
- **Slurm** - Workload management
- **AWS ParallelCluster** - High performance computing (HPC) cluster management
  - **NICE DCV** - Remote display
- **AWS Batch** - Batch computing
- **Julia** - High-performance dynamic programming language
- **Open MPI** - High-performance computing (HPC) library

### cloud computing

- **Amazon EC2** - Cloud computing

### scientific computing

- **NVIDIA PhysicsNeMo** - Physics-informed machine learning framework
- **SunPy** - Solar physics data analysis

### quantum computing

- **Qiskit** - Quantum computing

## cloud native

- **Talos Linux** - Immutable operating system for Kubernetes
- **Cilium** - eBPF-based networking, observability, security
  - **Hubble** - Network and security observability platform
- **Kubernetes** - Container-orchestration system
- **containerd** - Container runtime
- **K3s** - Lightweight Kubernetes
- **NVIDIA GPU Operator** - Kubernetes operator for GPU driver and device plugin management
- **Karpenter** - Kubernetes node autoscaler
- **KEDA** - Kubernetes event-driven autoscaler
- **Vertical Pod Autoscaler** - Kubernetes vertical pod autoscaler
- **Tilt** - Local Kubernetes development and live-reload tool
- **Kustomize** - Template-free customization of Kubernetes manifests
- **Docker** - Container
- **Traefik** - Web server, reverse proxy, load balancer
- **Caddy** - Web server, reverse proxy, load balancer
- **Cloudflare Tunnel** - Tunneling
- **cert-manager** - Kubernetes X.509 certificate management
- **ExternalDNS** - Kubernetes services and Gateway API routes with external DNS providers synchronizing
- **CoreDNS** - DNS server
- **Harbor** - Container image registry
- **Velero** - Kubernetes backup and disaster recovery
- **CSI for S3** - Container Storage Interface (CSI) driver for S3 and S3-compatible storage
- **Linkerd** - Service mesh
- **nginx** - Web server, reverse proxy, load balancer

## monitoring

- **OpenTelemetry** - Observability framework
- **Grafana** - Observability and data visualization
  - **Grafana Alloy** - OpenTelemetry collector
  - **Grafana Beyla** - eBPF-based auto-instrumentation tool
  - **Grafana Faro** - Real user monitoring for web apps
  - **Grafana Loki** - Log aggregation system
  - **Grafana Mimir** - Prometheus metrics storage
  - **Grafana Tempo** - Distributed tracing backend
  - **Grafana Pyroscope** - Continuous profiling platform
- **Prometheus** - Time-series database
  - **Thanos** - Long-term storage for Prometheus
  - **Grafana Mimir** - Long-term storage for Prometheus
  - **Prometheus NATS Exporter** - NATS metrics exporter
  - **Prometheus Postgres Exporter** - PostgreSQL metrics exporter
  - **Prometheus Prefect Exporter** - Prefect metrics exporter
- **Vector** - Log collector
- **Fluent Bit** - Log collector
- **Pixie** - Kubernetes application observability tool
- **Gatus** - Health dashboard
- **Netdata** - Distributed monitoring platform
- **Telegraf** - Plugin-driven server agent
- **Metrics Server** - Kubernetes metrics
- **Kibana** - Elasticsearch visualization

## operations

- **Argo CD** - Declarative GitOps CD for Kubernetes
  - **Argo CD Image Updater** - Automatic container image updating
- **Rancher** - Kubernetes container management platform
- **KRR** - Kubernetes resource recommendation based on Prometheus metrics
  - **Simple KRR Dashboard** - KRR dashboard
- **Goldilocks** - Kubernetes resource recommendation based on Vertical Pod Autoscaler (VPA)
- **Polaris** - Kubernetes best practices validation
- **OpenCost** - Kubernetes cost monitoring
- **Diun** - Container image update notifier
- **Discord** - ChatOps
- **Grafana Cloud IRM** - On-call and incident management platform
- **Actions Runner Controller (ARC)** - Kubernetes operator for self-hosted GitHub Actions runners
- **[GitHub Actions](https://github.com/hongbo-miao/lab/actions)** - Continuous integration

## authentication, authorization, and security

- **Defguard** - Zero-trust virtual private network (VPN) with WireGuard-based multi-factor authentication (MFA) and single sign-on (SSO)
- **ZITADEL** - Identity and access management (IAM) platform for authentication, SSO, MFA, passkeys, and authorization, with OAuth 2.0, OIDC, SAML, and SCIM support
- **Ory Hydra** - OAuth 2.0 and OpenID Connect server
- **Open Policy Agent (OPA)** - Policy-based control
- **OPAL** - Open-policy administration layer
- **Apache Ranger** - Centralized data governance and access control
- **Falco** - Cloud-native runtime security and threat detection
  - **Falcosidekick** - Falco alert forwarding and integration hub
- **Prowler** - Cloud security assessments
- **CodeQL** - Variant analysis
- **Gitleaks** - Git secret scanning
- **GitGuardian** - Git secret scanning
- **SOPS** - Secrets encryption and management
- **Sealed Secrets** - Kubernetes secret encrypting

## API servers

### Rust

- **axum** - Web framework
  - **Axum Test** - End-to-end testing
- **Rig** - Large language model (LLM) application framework
- **WTransport** - WebTransport
- **Tokio** - Asynchronous runtime
  - **tokio-stream** - Stream utilities and adapters
- **tower** - Service trait and middleware library
  - **tower-http** - HTTP middleware and utilities (compression, CORS, timeout, trace)
  - **tower-governor** - Rate limiting
- **Serde** - Serialization and deserialization framework
- **futures-rs** - Foundational traits and utilities for asynchronous programming (Future, Stream, Sink)
- **OnceCell** - Lazy initialization of static values and global state
- **async-graphql** - GraphQL (query, mutation, subscription, depth limit, complexity limit)
- **SQLx** - Asynchronous SQL toolkit
- **Rayon** - Data parallelism
- **PyO3** - Rust bindings to the Python interpreter
- **ort** - ONNX Runtime
- **opencv-rust** - OpenCV bindings
- **flate2** - DEFLATE, Gzip, and Zlib compression and decompression library
- **ndarray** - N-dimensional array library
- **nalgebra** - Linear algebra library
- **async-openai** - OpenAI API library
- **Hound** - WAV file encoding and decoding
- **flacenc-rs** - FLAC encoding
- **FFmpeg Sidecar** - Iterator-based FFmpeg wrapper
- **Anyhow** - Error handling
- **Tracing** - Tracing
  - **tracing-subscriber** - Utilities for implementing and composing tracing subscribers
- **dotenvy** - Environment variables loading
- **utoipa** - OpenAPI document generation
  - **utoipa-swagger-ui** - Swagger UI integration

### Go

- **Gin** - Web framework
- **gRPC** - Remote procedure call (RPC) framework
- **graphql-go** - GraphQL
- **jwt-go** - JSON Web Token (JWT)
- **gin-contrib/cors** - Cross-Origin Resource Sharing (CORS)
- **opa** - Open Policy Agent
- **pgx** - PostgreSQL driver
- **dgo** - Dgraph client
- **valkey-go** - Valkey client
- **AWS SDK for Go** - Amazon Web Services (AWS) SDK
- **Resty** - HTTP client
- **OpenTelemetry Go** - OpenTelemetry
- **Prometheus Go** - Prometheus
- **Testify** - Unit testing
- **GoDotEnv** - Environment variables loading
- **jsonparser** - JSON parser
- **zerolog** - Logging

### Python

- **FastAPI** - Web framework
- **PydanticAI** - Large language model (LLM) agent framework
- **openai** - OpenAI API library
- **Mem0** - Memory layer
- **Sentence Transformers** - Sentence embedding
- **LanceDB** - Embedded vector database
- **pydantic** - Data validation
- **HTTPX** - HTTP client
- **asyncpg** - PostgreSQL client library
- **pytest** - Unit testing
- **Uvicorn** - Asynchronous server gateway interface (ASGI) server
- **uvtask** - Task runner
- **uv** - Python package management

### Node.js

- **SWC** - JavaScript compiler
- **Fastify** - Web framework
- **GraphQL.js**, **graphql-http** - GraphQL
  - **graphql-ws**, **graphql-subscriptions** - GraphQL subscription
  - **graphql-upload** - GraphQL upload
  - **graphql-guard** - GraphQL permissions
  - **graphql-depth-limit** - GraphQL depth limit
- **DataLoader** - Batching and caching
- **Knex.js** - SQL query builder
- **node-postgres** - PostgreSQL client library
- **iovalkey** - Valkey client
- **@fastify/rate-limit** - Rate limiting
- **@fastify/cors** - Cross-Origin Resource Sharing (CORS)
- **jsonwebtoken** - JSON Web Token (JWT)
- **bcrypt** - Password hashing
- **@fastify/helmet** - HTTP header `Content-Security-Policy`, `Referrer-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options`, `X-DNS-Prefetch-Control`, `X-Download-Options`, `X-Frame-Options`, `X-Permitted-Cross-Domain-Policies`, `X-XSS-Protection`
- **@fastify/multipart** - File upload
- **@fastify/websocket** - WebSocket
- **close-with-grace** - Graceful shutdown
- **pino** - Logging
- **dotenv-flow** - Environment variables loading
- **Vitest** - Unit testing
- **Stryker** - Mutation testing
- **autocannon** - HTTP benchmarking
- **Node.js** - JavaScript runtime
- **pnpm** - JavaScript package management

### GraphQL engine

- **Hasura** - GraphQL Engine
  - **hasura-metric-adapter** - Hasura GraphQL Engine metric adapter

### load testing

- **Grafana k6** - Load testing
- **Locust** - Load testing

## web

- **Svelte** - Web framework
- **Vite** - JavaScript build tool and development server
- **Tailwind CSS** - Utility-first CSS framework
- **Tabler Icons** - Icon library
- **@shiguredo/rnnoise-wasm** - WebAssembly build of RNNoise for real-time browser audio noise suppression
- **Vitest** - Unit testing, snapshot testing
- **Svelte Testing Library** - Svelte component testing
- **Storybook** - Visual testing
  - **[Chromatic](https://www.chromatic.com/builds?appId=5d626a63a601530020759b10)** - Storybook reviewing
- **Playwright** - End-to-end testing
- **Lighthouse CI** - Performance, accessibility, search engine optimization (SEO), progressive web app (PWA) analysis
- **Grafana Faro** - Real user monitoring, browser-to-server tracing
- **Grafana Pyroscope** - Continuous profiling
- **Sentry** - Error tracking
- **Report URI** - Security reporting
- **PostHog** - Web analytics, session replay, heatmaps
- **Namecheap** - Domain
- **Cloudflare** - DNS, DDoS protection, CDN
- **[HTTP/3 Check](https://www.http3check.net/?host=www.hongbomiao.com)** - HTTP/3 checking
- **[hstspreload.org](https://hstspreload.org/?domain=hongbomiao.com)** - HSTS checking
- **[Mozilla HTTP Observatory](https://developer.mozilla.org/en-US/observatory/analyze?host=www.hongbomiao.com)** - Security monitoring
- **[UptimeRobot](https://stats.uptimerobot.com/RoOoGTvyWN)** - Uptime monitoring

## mobile

### iOS

- **Tuist** - Xcode project generation and management tool
- **SwiftUI** - UI framework
- **MLX Swift LM** - Large language model (LLM) and vision language model (VLM) fine-tuning and inference framework using MLX optimized for GPU (Metal)
- **MLX Audio** - Text-to-speech (TTS), automatic speech recognition (ASR), speech-to-speech (STS), voice activity detection (VAD), and speaker diarization framework using MLX optimized for GPU (Metal)
- **FluidAudio** - Real-time automatic speech recognition (ASR), speaker diarization, voice activity detector (VAD), and text-to-speech (TTS) framework using Core ML optimized exclusively for NPU (Apple Neural Engine (ANE))
- **WhisperKit** - Automatic speech recognition (ASR) framework using Core ML optimized for both NPU (Apple Neural Engine (ANE)) and GPU (Metal)
- **Core ML Stable Diffusion** - Text-to-image (T2I) framework using Core ML optimized for both NPU (Apple Neural Engine (ANE)) and GPU (Metal)
- **swift-transformers** - Transformers-like API with tokenization and Hugging Face Hub integration
- **Core ML Tools** - Core ML model conversion, editing, and validation for iOS/macOS
- **XCTest** - Unit testing, performance testing
- **Slather** - Code coverage report generation

### Android

- **AndroidX** - Android Jetpack
- **JUnit** - Unit testing, instrumented testing

### React Native

- **Expo** - Platform for making universal native apps
- **React Native** - Mobile application framework
- **UI Kitten** - UI component library
- **React Native Testing Library** - React Native component testing

## desktop

### Tauri

- **Tauri** - Cross-platform desktop application framework with a Rust backend and web frontend
- **Svelte** - Web framework
- **transcribe.cpp** - On-device automatic speech recognition (ASR), running Cohere Transcribe
- **Candle** - Machine learning framework in Rust, running a small language model (SLM) that applies spoken corrections
- **CPAL** - Cross-platform audio input and output

## Ethereum

- **Solidity** - Contract-oriented programming language
- **revm** - Ethereum Virtual Machine (EVM) in Rust
- **Alloy** - Rust libraries for Ethereum

## design

- **Fusion 360** - Industrial design
- **Blender** - 3D graphic design
- **Figma** - UX design
- **OpenSCAD** - 3D CAD Modeller

## testing

- **Unit testing**
- **Snapshot testing**
- **Visual testing**
- **Instrumented testing**
- **Smoke testing**
- **Sanity testing**
- **Compatibility testing**
- **Integration testing**
- **End-to-end testing**
- **Contract testing**
- **Mutation testing**
- **Penetration testing**
- **Ethical testing**
- **Performance testing**
- **Permutation testing**
- **Holdout testing**
- **Bias testing**
- **Duck testing**
- **Bus testing**
- **Load testing**
- **Durability testing**
- **Fault injection testing**
- **Parallel testing**
- **Acceptance testing**
- **Model-in-the-loop (MIL) testing**
- **Hardware-in-the-loop (HIL) testing**
- **Environmental testing**
  - **Vibration testing**
  - **Shock testing**
    - **Drop testing**
  - **Temperature testing**
  - **Humidity testing**
  - **Altitude testing**
  - **Icing testing**
  - **Rain testing**
  - **Fungus testing**
  - **Salt fog testing**
  - **Lightning testing**
- **Structural testing**
- **Battery drop testing**
- **Battery vibration testing**
- **Dyno testing**
- **Flammability testing**
- **Wind tunnel testing**
- **Ground testing**
- **Flight testing**

## code quality and tooling

- **ansible-lint** - Ansible linter
- **dotnet format** - C# formatter
- **CSharpier** - C# formatter
- **ClangFormat** - C/C++ formatter
- **cpplint** - C/C++ linter
- **CMakeLint** - CMake linter
- **commitlint** - Commit message linter
- **Oxfmt** - CSS formatter
- **Stylelint** - CSS linter
- **DCLint** - Docker Compose linter
- **hadolint** - Dockerfile linter
- **dotenv-linter** - dotenv linter
- **editorconfig-checker** - EditorConfig linter
- **zizmor** - GitHub Actions linter
- **gofmt** - Go formatter
- **golangci-lint** - Go linter
- **Oxfmt** - GraphQL formatter
- **Biome** - HTML linter
- **Oxfmt** - JavaScript formatter
- **Oxlint** - JavaScript linter
- **Oxfmt** - JSON formatter
- **Biome** - JSON linter
- **Just** - justfile formatter
- **Ktlint** - Kotlin formatter and linter
- **detekt** - Kotlin static type checker
- **Kubeconform** - Kubernetes manifest linter
- **markdownlint-cli2** - Markdown linter
- **malt** - MATLAB linter
- **textlint** - Natural language linter
- **tofu** - OpenTofu formatter
- **Buf** - Protocol Buffers linter
- **action-semantic-pull-request** - Pull request title linter
- **Ruff** - Python formatter and linter
- **ty** - Python static type checker
- **qmllint** - QML linter
- **opa** - Rego formatter
- **RuboCop** - Ruby formatter and linter
- **rustfmt** - Rust formatter
- **Clippy** - Rust linter
- **Scalafmt** - Scala formatter
- **Scalafix** - Scala linter
- **ShellCheck** - Shell linter
- **Solhint** - Solidity linter
- **sqruff** - SQL formatter and linter
- **swift-format** - Swift formatter and linter
- **Tombi** - TOML formatter and linter
- **tsc** - TypeScript static type checker
- **Verible** - Verilog formatter and linter
- **VHDL Style Guide (VSG)** - VHDL formatter
- **dprint** - XML formatter
- **yamllint** - YAML linter
- **GitHub** - Version control
- **[SonarCloud](https://sonarcloud.io/project/overview?id=hongbo-miao-lab)**, **[Codacy](https://app.codacy.com/gh/hongbo-miao/lab/dashboard)** - Code reviews and analytics
- **[Codecov](https://codecov.io/gh/hongbo-miao/lab)** - Code coverage reports
- **[Depfu](https://depfu.com/github/hongbo-miao/lab?project_id=29781)** - Dependency monitoring
- **FOSSA** - License compliance

## bots

- **Renovate** - Dependency updating
- **CodeRabbit** - Code reviewing
- **Stale** - Stale issues and pull requests closing
- **semantic-release** - Version management and package publishing

## system tools

- **Pixi** - Package manager for C and C++ libraries with pinned versions
- **Nix** - Package manager and reproducible build system
- **Bazel** - Multi-language build system
- **Just** - Command runner for managing project-specific tasks
- **Zellij** - Terminal multiplexer
- **Ouch!** - Compressing and decompressing program
- **s5cmd** - S3 and cloud object storage command-line tool
- **Rclone** - Cloud storage sync program
- **restic** - Encrypted backup program
- **xxHash** - Hash algorithm
- **Valgrind** - Memory debugging and profiling
- **Vim** - Terminal-based text editor

## reverse engineering

- **hexedit** - File viewing and editing in hexadecimal and ASCII
- **xxd** - File viewing and editing in hexadecimal and ASCII
- **strings** - Strings of printable characters viewing
- **objdump** - Disassembler
- **IDA** - Disassembler

## programming languages

- **C**
  - **Embedded C**
  - **PsyC**
- **C++**
  - **CUDA C++**
- **C#**
- **CSS**
- **Cap'n Proto Schema Language**
- **Cypher**
- **Docker**
- **Flux**
- **Go**
- **GraphQL**
- **HCL**
- **HTML**
- **Java**
  - **Kotlin**
  - **Scala**
- **JavaScript**
  - **TypeScript**
- **Julia**
- **Just**
- **LabVIEW**
- **LLVM Intermediate Representation (IR)**
- **Lua**
- **Markdown**
- **MATLAB**
- **OpenSCAD**
- **P4**
- **PowerShell**
- **Protocol Buffers Schema Language**
- **Python**
  - **Taichi**
  - **Triton**
- **QML**
- **Rego**
- **Ruby**
- **Rust**
- **Shell**
- **Solidity**
- **SQL**
  - **ANSI SQL**
  - **LogQL**
  - **PL/pgSQL**
  - **PromQL**
  - **SedonaSQL**
  - **Snowflake SQL**
  - **Spark SQL**
  - **TraceQL**
- **Swift**
- **Verilog**
- **VHDL**
- **XML**
- **YAML**

## standards and guidelines

- **Avionics Systems**
  - **DO-178C** - Software considerations in airborne systems and equipment certification
  - **DO-254** - Design assurance guidance for airborne electronic hardware
  - **ARP4754A** - Guidelines for development of civil aircraft and systems
  - **DO-160G** - Environmental conditions and test procedures for airborne equipment
  - **DO-331** - Model-based development and verification supplement to DO-178C and DO-278A
  - **DO-330** - Software tool qualification considerations
- **Drone Systems**
  - **Pixhawk standards** - Hardware specifications and guidelines for drone systems development
- **Automotive Systems**
  - **ISO 26262** - Road vehicles — functional safety
  - **AUTOSAR** - Automotive open system architecture
- **Industrial Robot Systems**
  - **ISO 10218** - Robots and robotic devices — safety requirements for industrial robots
  - **ANSI/RIA R15.06-2012** - Industrial robots and robot systems — safety requirements
