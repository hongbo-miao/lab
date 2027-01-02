# Jupyter Notebook
jupyter-notebook-clean:
    uv run uvtask clean-jupyter-notebook

# Lint
lint-ansible:
    cd ai-infrastructure/ansible && just lint-ansible

lint-bazel:
    pnpm run lint-bazel

lint-bazel-fix:
    pnpm run lint-bazel-fix

lint-c-cpp-cpplint:
    uv run uvtask lint-c-cpp-cpplint --repository=embedded-system/asterios/led-blinker --extensions=c,h --recursive embedded-system/asterios/led-blinker
    uv run uvtask lint-c-cpp-cpplint --repository=embedded-system/freertos --extensions=ino --recursive embedded-system/freertos
    uv run uvtask lint-c-cpp-cpplint --repository=high-performance-computing/compiler-infrastructure/llvm --extensions=cpp,hpp --recursive high-performance-computing/compiler-infrastructure/llvm
    uv run uvtask lint-c-cpp-cpplint --repository=high-performance-computing/parallel-computing/cuda --extensions=cu,cuh --recursive high-performance-computing/parallel-computing/cuda
    uv run uvtask lint-c-cpp-cpplint --repository=high-performance-computing/parallel-computing/nsight --extensions=cu,cuh --recursive high-performance-computing/parallel-computing/nsight
    uv run uvtask lint-c-cpp-cpplint --repository=multimodal-data-platform/data-processing/kafka/kafka-client/kafka-c/avro-producer --extensions=c,h --recursive multimodal-data-platform/data-processing/kafka/kafka-client/kafka-c/avro-producer
    uv run uvtask lint-c-cpp-cpplint --repository=network/wireless/software-defined-radio/liquid-dsp-receiver --extensions=cpp,hpp --recursive network/wireless/software-defined-radio/liquid-dsp-receiver
    uv run uvtask lint-c-cpp-cpplint --repository=scientific-computing/matlab/call-c-function-in-matlab --extensions=c,h --recursive scientific-computing/matlab/call-c-function-in-matlab
    uv run uvtask lint-c-cpp-cpplint --repository=security/reverse-engineering/hello-c --extensions=c,h --recursive security/reverse-engineering/hello-c
    uv run uvtask lint-c-cpp-cpplint --repository=security/reverse-engineering/hello-cpp --extensions=cpp,hpp --recursive security/reverse-engineering/hello-cpp

lint-c-cpp-clang-format:
    clang-format --dry-run --Werror -style=file $(git ls-files '*.c' '*.cpp' '*.cu' '*.cuh' '*.h' '*.hpp' '*.ino')

lint-c-cpp-clang-format-fix:
    clang-format -i -style=file $(git ls-files '*.c' '*.cpp' '*.cu' '*.cuh' '*.h' '*.hpp' '*.ino')

lint-caddy:
    git ls-files '**/Caddyfile' | xargs -I {} caddy fmt --diff {}

lint-caddy-fix:
    git ls-files '**/Caddyfile' | xargs -I {} caddy fmt --overwrite {}

lint-cmake:
    uv run uvtask lint-cmake

lint-csharp-csharpier:
    cd embedded-system/hardware-in-the-loop/national-instruments/veristand/VeriStandZeroMQBridge && just lint-csharp-csharpier

lint-csharp-csharpier-fix:
    cd embedded-system/hardware-in-the-loop/national-instruments/veristand/VeriStandZeroMQBridge && just lint-csharp-csharpier-fix

lint-csharp-format:
    cd embedded-system/hardware-in-the-loop/national-instruments/veristand/VeriStandZeroMQBridge && just lint-csharp-format

lint-csharp-format-fix:
    cd embedded-system/hardware-in-the-loop/national-instruments/veristand/VeriStandZeroMQBridge && just lint-csharp-format-fix

lint-css:
    pnpm run lint-css

lint-css-fix:
    pnpm run lint-css-fix

lint-docker-compose:
    pnpm run lint-docker-compose

lint-docker-compose-fix:
    pnpm run lint-docker-compose-fix

lint-dockerfile:
    hadolint --config=.config/hadolint.yaml $(git ls-files '**/Dockerfile*')

lint-dotenv:
    dotenv-linter check $(git ls-files '**/.env*' | grep -v '^security/sops/.env.production$' || true)

lint-dotenv-fix:
    dotenv-linter fix --no-backup $(git ls-files '**/.env*' | grep -v '^security/sops/.env.production$' || true)

lint-editorconfig:
    uv run uvtask lint-editorconfig

lint-gdscript:
    uv run uvtask lint-gdscript

lint-gdscript-fix:
    uv run uvtask lint-gdscript-fix

lint-github-actions:
    uv run uvtask lint-github-actions

lint-go-golangci-lint:
    cd api/api-go/config-loader && just lint-go-golangci-lint
    cd api/api-go/decision-logger && just lint-go-golangci-lint
    cd api/api-go/graphql-server && just lint-go-golangci-lint
    cd api/api-go/grpc-server && just lint-go-golangci-lint

lint-go-golangci-lint-fix:
    cd api/api-go/config-loader && just lint-go-golangci-lint-fix
    cd api/api-go/decision-logger && just lint-go-golangci-lint-fix
    cd api/api-go/graphql-server && just lint-go-golangci-lint-fix
    cd api/api-go/grpc-server && just lint-go-golangci-lint-fix

lint-go-gofmt:
    cd api/api-go/config-loader && just lint-go-gofmt
    cd api/api-go/decision-logger && just lint-go-gofmt
    cd api/api-go/graphql-server && just lint-go-gofmt
    cd api/api-go/grpc-server && just lint-go-gofmt

lint-go-gofmt-fix:
    cd api/api-go/config-loader && just lint-go-gofmt-fix
    cd api/api-go/decision-logger && just lint-go-gofmt-fix
    cd api/api-go/graphql-server && just lint-go-gofmt-fix
    cd api/api-go/grpc-server && just lint-go-gofmt-fix

lint-graphql:
    pnpm run lint-graphql

lint-graphql-fix:
    pnpm run lint-graphql-fix

lint-html:
    pnpm run lint-html

lint-html-fix:
    pnpm run lint-html-fix

lint-java:
    pnpm run lint-java

lint-java-fix:
    pnpm run lint-java-fix

lint-javascript:
    cd agent/red-teaming/hm-promptfoo && just lint-javascript
    cd api/api-node && just lint-javascript
    cd mobile/mobile-react-native && just lint-javascript
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-web && just lint-javascript
    cd multimodal-data-platform/data-visualization/grafana/panel-plugin && just lint-javascript
    cd multimodal-data-platform/media-streaming/livekit/web && just lint-javascript
    cd voice-ai/voice-dictation && just lint-javascript
    cd web/app && just lint-javascript
    cd web/playwright && just lint-javascript

lint-javascript-fix:
    cd agent/red-teaming/hm-promptfoo && just lint-javascript-fix
    cd api/api-node && just lint-javascript-fix
    cd mobile/mobile-react-native && just lint-javascript-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-web && just lint-javascript-fix
    cd multimodal-data-platform/data-visualization/grafana/panel-plugin && just lint-javascript-fix
    cd multimodal-data-platform/media-streaming/livekit/web && just lint-javascript-fix
    cd voice-ai/voice-dictation && just lint-javascript-fix
    cd web/app && just lint-javascript-fix
    cd web/playwright && just lint-javascript-fix

lint-json-biome:
    pnpm run lint-json-biome

lint-json-biome-fix:
    pnpm run lint-json-biome-fix

lint-json-oxfmt:
    pnpm run lint-json-oxfmt

lint-json-oxfmt-fix:
    pnpm run lint-json-oxfmt-fix

lint-justfile:
    uv run uvtask lint-justfile

lint-justfile-fix:
    uv run uvtask lint-justfile-fix

lint-kotlin:
    cd mobile/mobile-android && ./gradlew ktlintCheck

lint-kotlin-fix:
    cd mobile/mobile-android && ./gradlew ktlintFormat

lint-kubernetes-manifest:
    kubeconform \
        -kubernetes-version=1.34.0 \
        -schema-location=default \
        -schema-location='https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{{{.Group}}/{{{{.ResourceKind}}_{{{{.ResourceAPIVersion}}.json' \
        -ignore-filename-pattern='.*my-values.yaml' \
        -ignore-filename-pattern=kubernetes/manifests/argocd/ \
        -ignore-filename-pattern=kubernetes/manifests/elastic/ \
        -ignore-filename-pattern=kubernetes/manifests/hm-kafka/ \
        -ignore-filename-pattern=kubernetes/manifests/postgres-operator/ \
        -ignore-filename-pattern=kubernetes/manifests/prometheus/ \
        -ignore-filename-pattern=kubernetes/manifests/yugabyte/ \
        kubernetes/manifests/

lint-markdown:
    pnpm run lint-markdown

lint-markdown-fix:
    pnpm run lint-markdown-fix

lint-matlab:
    uv run uvtask lint-matlab

lint-matlab-fix:
    uv run uvtask lint-matlab-fix

lint-natural-language:
    pnpm run lint-natural-language

lint-natural-language-fix:
    pnpm run lint-natural-language-fix

lint-nix:
    cd system-tool/nix && just lint-nix

lint-nix-fix:
    cd system-tool/nix && just lint-nix-fix

lint-opa:
    cd api/api-go/graphql-server && just lint-opa

lint-opa-fix:
    cd api/api-go/graphql-server && just lint-opa-fix

lint-protocol-buffers:
    cd api/api-go/graphql-server && just lint-protocol-buffers
    cd api/api-go/grpc-server && just lint-protocol-buffers

lint-python:
    uv run uvtask lint-python

lint-python-fix:
    uv run uvtask lint-python-fix

lint-qml:
    qmllint $(git ls-files '*.qml')

lint-ruby:
    bundle exec rubocop --config=.config/rubocop/config.yml $(git ls-files '**/Vagrantfile' '*.rb' '*Gemfile')

lint-ruby-fix:
    bundle exec rubocop --config=.config/rubocop/config.yml --autocorrect-all $(git ls-files '**/Vagrantfile' '*.rb' '*Gemfile')

lint-rust-rustfmt:
    cd agent/agentic-physical-ai-analytics/mcp-server && just lint-rust-rustfmt
    cd agent/agentic-physical-ai-analytics/recording-lance && just lint-rust-rustfmt
    cd agent/agentic-physical-ai-analytics/rerun-exporter && just lint-rust-rustfmt
    cd agent/computer-use-agent/streaming-computer-use && just lint-rust-rustfmt
    cd agent/model-context-protocol && just lint-rust-rustfmt
    cd agent/real-time-ai-agent/agent && just lint-rust-rustfmt
    cd agent/real-time-ai-agent/sensor-stream-publisher && just lint-rust-rustfmt
    cd api/api-rust && just lint-rust-rustfmt
    cd api/foreign-function-interface/ffi-rust-calculator && just lint-rust-rustfmt
    cd embedded-system/embassy-stm32 && just lint-rust-rustfmt
    cd ethereum && just lint-rust-rustfmt
    cd multimodal-data-platform/data-orchestration/argo-workflows/cycle-counter && just lint-rust-rustfmt
    cd multimodal-data-platform/data-orchestration/temporal/api-server && just lint-rust-rustfmt
    cd multimodal-data-platform/data-orchestration/temporal/worker && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/convert-robot-data-to-lance/recording-lance && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-consumer && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-producer && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/udp-kafka-bridge && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/zeromq-kafka-bridge && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-publisher && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-sinker && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-transcriber && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/nats/audio-stream/nats-postgres-bridge && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-publisher && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-transcriber && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/grpc-server && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/pulsar-livekit-bridge && just lint-rust-rustfmt
    cd multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-mqtt-publisher && just lint-rust-rustfmt
    cd multimodal-data-platform/data-storage/doris/storage-compute-decoupled/arrow-flight-sql-client && just lint-rust-rustfmt
    cd multimodal-data-platform/data-storage/relate && just lint-rust-rustfmt
    cd multimodal-data-platform/data-transport/arrow-flight/arrow-flight-server && just lint-rust-rustfmt
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-publisher && just lint-rust-rustfmt
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-subscriber && just lint-rust-rustfmt
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/iads-data-producer && just lint-rust-rustfmt
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/zeromq-iads-bridge && just lint-rust-rustfmt
    cd multimodal-data-platform/media-streaming/livekit/multimedia-publisher && just lint-rust-rustfmt
    cd network/udp/udp-receiver && just lint-rust-rustfmt
    cd network/udp/udp-sender && just lint-rust-rustfmt
    cd network/wireless/software-defined-radio/radio-streamer && just lint-rust-rustfmt
    cd physical-ai/autonomy/camera-radar-lidar-fusion && just lint-rust-rustfmt
    cd physical-ai/robotics/robot-operating-system && just lint-rust-rustfmt
    cd physical-ai/robotics/simulation/mujoco-unreal/client && just lint-rust-rustfmt
    cd system-tool/bazel && just lint-rust-rustfmt
    cd system-tool/windows/calculator && just lint-rust-rustfmt
    cd voice-ai/inverse-text-normalization/hm-text-processing-rs && just lint-rust-rustfmt
    cd voice-ai/voice-dictation && just lint-rust-rustfmt
    cd web/server && just lint-rust-rustfmt

lint-rust-rustfmt-fix:
    cd agent/agentic-physical-ai-analytics/mcp-server && just lint-rust-rustfmt-fix
    cd agent/agentic-physical-ai-analytics/recording-lance && just lint-rust-rustfmt-fix
    cd agent/agentic-physical-ai-analytics/rerun-exporter && just lint-rust-rustfmt-fix
    cd agent/computer-use-agent/streaming-computer-use && just lint-rust-rustfmt-fix
    cd agent/model-context-protocol && just lint-rust-rustfmt-fix
    cd agent/real-time-ai-agent/agent && just lint-rust-rustfmt-fix
    cd agent/real-time-ai-agent/sensor-stream-publisher && just lint-rust-rustfmt-fix
    cd api/api-rust && just lint-rust-rustfmt-fix
    cd api/foreign-function-interface/ffi-rust-calculator && just lint-rust-rustfmt-fix
    cd embedded-system/embassy-stm32 && just lint-rust-rustfmt-fix
    cd ethereum && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-orchestration/argo-workflows/cycle-counter && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-orchestration/temporal/api-server && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-orchestration/temporal/worker && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/convert-robot-data-to-lance/recording-lance && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-consumer && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-producer && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/udp-kafka-bridge && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/zeromq-kafka-bridge && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-publisher && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-sinker && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-transcriber && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/nats-postgres-bridge && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-publisher && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-transcriber && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/grpc-server && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/pulsar-livekit-bridge && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-mqtt-publisher && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-storage/doris/storage-compute-decoupled/arrow-flight-sql-client && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-storage/relate && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-transport/arrow-flight/arrow-flight-server && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-publisher && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-subscriber && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/iads-data-producer && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/zeromq-iads-bridge && just lint-rust-rustfmt-fix
    cd multimodal-data-platform/media-streaming/livekit/multimedia-publisher && just lint-rust-rustfmt-fix
    cd network/udp/udp-receiver && just lint-rust-rustfmt-fix
    cd network/udp/udp-sender && just lint-rust-rustfmt-fix
    cd network/wireless/software-defined-radio/radio-streamer && just lint-rust-rustfmt-fix
    cd physical-ai/autonomy/camera-radar-lidar-fusion && just lint-rust-rustfmt-fix
    cd physical-ai/robotics/robot-operating-system && just lint-rust-rustfmt-fix
    cd physical-ai/robotics/simulation/mujoco-unreal/client && just lint-rust-rustfmt-fix
    cd system-tool/bazel && just lint-rust-rustfmt-fix
    cd system-tool/windows/calculator && just lint-rust-rustfmt-fix
    cd voice-ai/inverse-text-normalization/hm-text-processing-rs && just lint-rust-rustfmt-fix
    cd voice-ai/voice-dictation && just lint-rust-rustfmt-fix
    cd web/server && just lint-rust-rustfmt-fix

lint-rust-clippy:
    cd agent/agentic-physical-ai-analytics/mcp-server && just lint-rust-clippy
    cd agent/agentic-physical-ai-analytics/recording-lance && just lint-rust-clippy
    cd agent/agentic-physical-ai-analytics/rerun-exporter && just lint-rust-clippy
    cd agent/model-context-protocol && just lint-rust-clippy
    cd agent/real-time-ai-agent/agent && just lint-rust-clippy
    cd agent/real-time-ai-agent/sensor-stream-publisher && just lint-rust-clippy
    cd api/api-rust && just lint-rust-clippy
    cd api/foreign-function-interface/ffi-rust-calculator && just lint-rust-clippy
    cd embedded-system/embassy-stm32 && just lint-rust-clippy
    cd ethereum && just lint-rust-clippy
    cd multimodal-data-platform/data-orchestration/argo-workflows/cycle-counter && just lint-rust-clippy
    cd multimodal-data-platform/data-orchestration/temporal/api-server && just lint-rust-clippy
    cd multimodal-data-platform/data-orchestration/temporal/worker && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/convert-robot-data-to-lance/recording-lance && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-consumer && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-producer && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/udp-kafka-bridge && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/zeromq-kafka-bridge && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-publisher && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-sinker && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-transcriber && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/nats/audio-stream/nats-postgres-bridge && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-publisher && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-transcriber && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/grpc-server && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/pulsar-livekit-bridge && just lint-rust-clippy
    cd multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-mqtt-publisher && just lint-rust-clippy
    cd multimodal-data-platform/data-storage/doris/storage-compute-decoupled/arrow-flight-sql-client && just lint-rust-clippy
    cd multimodal-data-platform/data-storage/relate && just lint-rust-clippy
    cd multimodal-data-platform/data-transport/arrow-flight/arrow-flight-server && just lint-rust-clippy
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-publisher && just lint-rust-clippy
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-subscriber && just lint-rust-clippy
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/iads-data-producer && just lint-rust-clippy
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/zeromq-iads-bridge && just lint-rust-clippy
    cd multimodal-data-platform/media-streaming/livekit/multimedia-publisher && just lint-rust-clippy
    cd network/udp/udp-receiver && just lint-rust-clippy
    cd network/udp/udp-sender && just lint-rust-clippy
    cd network/wireless/software-defined-radio/radio-streamer && just lint-rust-clippy
    cd physical-ai/autonomy/camera-radar-lidar-fusion && just lint-rust-clippy
    cd physical-ai/robotics/robot-operating-system && just lint-rust-clippy
    cd system-tool/bazel && just lint-rust-clippy
    cd system-tool/windows/calculator && just lint-rust-clippy
    cd voice-ai/inverse-text-normalization/hm-text-processing-rs && just lint-rust-clippy
    cd voice-ai/voice-dictation && just lint-rust-clippy
    cd web/server && just lint-rust-clippy

lint-rust-clippy-fix:
    cd agent/agentic-physical-ai-analytics/mcp-server && just lint-rust-clippy-fix
    cd agent/agentic-physical-ai-analytics/recording-lance && just lint-rust-clippy-fix
    cd agent/agentic-physical-ai-analytics/rerun-exporter && just lint-rust-clippy-fix
    cd agent/model-context-protocol && just lint-rust-clippy-fix
    cd agent/real-time-ai-agent/agent && just lint-rust-clippy-fix
    cd agent/real-time-ai-agent/sensor-stream-publisher && just lint-rust-clippy-fix
    cd api/api-rust && just lint-rust-clippy-fix
    cd api/foreign-function-interface/ffi-rust-calculator && just lint-rust-clippy-fix
    cd embedded-system/embassy-stm32 && just lint-rust-clippy-fix
    cd ethereum && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-orchestration/argo-workflows/cycle-counter && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-orchestration/temporal/api-server && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-orchestration/temporal/worker && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/convert-robot-data-to-lance/recording-lance && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-consumer && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/proto-producer && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/udp-kafka-bridge && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/kafka/kafka-client/kafka-rust/zeromq-kafka-bridge && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-publisher && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-sinker && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/audio-stream-transcriber && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/nats/audio-stream/nats-postgres-bridge && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-publisher && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-transcriber && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/grpc-server && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/pulsar-livekit-bridge && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-mqtt-publisher && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-storage/doris/storage-compute-decoupled/arrow-flight-sql-client && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-storage/relate && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-transport/arrow-flight/arrow-flight-server && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-publisher && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-transport/dust-dds/dust-dds-subscriber && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/iads-data-producer && just lint-rust-clippy-fix
    cd multimodal-data-platform/data-visualization/iads/iads-rtstation/zeromq-iads-bridge && just lint-rust-clippy-fix
    cd multimodal-data-platform/media-streaming/livekit/multimedia-publisher && just lint-rust-clippy-fix
    cd network/udp/udp-receiver && just lint-rust-clippy-fix
    cd network/udp/udp-sender && just lint-rust-clippy-fix
    cd network/wireless/software-defined-radio/radio-streamer && just lint-rust-clippy-fix
    cd physical-ai/autonomy/camera-radar-lidar-fusion && just lint-rust-clippy-fix
    cd physical-ai/robotics/robot-operating-system && just lint-rust-clippy-fix
    cd system-tool/windows/calculator && just lint-rust-clippy-fix
    cd voice-ai/inverse-text-normalization/hm-text-processing-rs && just lint-rust-clippy-fix
    cd voice-ai/voice-dictation && just lint-rust-clippy-fix
    cd web/server && just lint-rust-clippy-fix

lint-scala-scalafmt:
    cd multimodal-data-platform/data-processing/spark/applications/find-retired-people-scala && just lint-scala-scalafmt
    cd multimodal-data-platform/data-processing/spark/applications/ingest-from-s3-to-kafka && just lint-scala-scalafmt

lint-scala-scalafmt-fix:
    cd multimodal-data-platform/data-processing/spark/applications/find-retired-people-scala && just lint-scala-scalafmt-fix
    cd multimodal-data-platform/data-processing/spark/applications/ingest-from-s3-to-kafka && just lint-scala-scalafmt-fix

lint-scala-scalafix:
    cd multimodal-data-platform/data-processing/spark/applications/find-retired-people-scala && just lint-scala-scalafix
    cd multimodal-data-platform/data-processing/spark/applications/ingest-from-s3-to-kafka && just lint-scala-scalafix

lint-scala-scalafix-fix:
    cd multimodal-data-platform/data-processing/spark/applications/find-retired-people-scala && just lint-scala-scalafix-fix
    cd multimodal-data-platform/data-processing/spark/applications/ingest-from-s3-to-kafka && just lint-scala-scalafix-fix

lint-shell:
    shellcheck --rcfile=.config/shellcheckrc $(git ls-files '*.sh')

lint-solidity:
    pnpm run lint-solidity

lint-solidity-fix:
    pnpm run lint-solidity-fix

lint-sql:
    uv run uvtask lint-sql --dialect=athena ai-infrastructure/cloud-platform/aws/amazon-athena/queries
    uv run uvtask lint-sql --dialect=bigquery ai-infrastructure/cloud-platform/google-cloud/bigquery/bigquery-ml/detect_sales_anomalies
    uv run uvtask lint-sql --dialect=bigquery ai-infrastructure/cloud-platform/google-cloud/bigquery/bigquery-ml/predict_taxi_fare
    uv run uvtask lint-sql --dialect=clickhouse multimodal-data-platform/data-storage/clickhouse/cpu_metrics
    uv run uvtask lint-sql --dialect=doris kubernetes/argo-cd/projects/aws/production-hm/doris/environments/production/set-up/doris
    uv run uvtask lint-sql --dialect=doris kubernetes/cilium/multi-cloud-data-pipeline/queries
    uv run uvtask lint-sql --dialect=doris multimodal-data-platform/data-storage/doris
    uv run uvtask lint-sql --dialect=flink multimodal-data-platform/data-processing/flink/applications/postgres-to-paimon/queries
    uv run uvtask lint-sql --dialect=flink multimodal-data-platform/data-storage/paimon/postgres-to-paimon/queries
    uv run uvtask lint-sql --dialect=postgres api/api-node/postgres
    uv run uvtask lint-sql --dialect=postgres api/api-rust/migrations
    uv run uvtask lint-sql --dialect=postgres api/hasura-graphql-engine/migrations
    uv run uvtask lint-sql --dialect=postgres api/hasura-graphql-engine/seeds
    uv run uvtask lint-sql --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/grafana/environments/production/set-up/postgres
    uv run uvtask lint-sql --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/harbor/environments/production/set-up/postgres
    uv run uvtask lint-sql --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/odoo/environments/production/set-up/postgres
    uv run uvtask lint-sql --dialect=postgres kubernetes/argo-cd/projects/nebius/production-hm
    uv run uvtask lint-sql --dialect=postgres kubernetes/data/postgres/opa_db
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-catalog/polaris/postgres
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-ingestion/airbyte/sources/postgres/production-iot
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-storage/influxdb/queries
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-storage/pgbackrest/sql
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-storage/postgres
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-storage/timescaledb/dummy_iot/migrations
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-storage/timescaledb/motor/migrations
    uv run uvtask lint-sql --dialect=postgres multimodal-data-platform/data-transformation/dbt/projects/dbt_hm_postgres/model
    uv run uvtask lint-sql --dialect=snowflake ai-infrastructure/opentofu/environments/production/snowflake/set_up/queries
    uv run uvtask lint-sql --dialect=snowflake multimodal-data-platform/data-storage/snowflake/queries
    uv run uvtask lint-sql --dialect=sparksql multimodal-data-platform/data-storage/delta-lake/queries
    uv run uvtask lint-sql --dialect=sqlite multimodal-data-platform/data-storage/sqlite/queries
    uv run uvtask lint-sql --dialect=starrocks multimodal-data-platform/data-storage/starrocks/queries
    uv run uvtask lint-sql --dialect=trino multimodal-data-platform/data-catalog/lakekeeper/trino/scripts
    uv run uvtask lint-sql --dialect=trino multimodal-data-platform/data-catalog/polaris/trino/scripts
    uv run uvtask lint-sql --dialect=trino multimodal-data-platform/data-processing/trino/queries
    uv run uvtask lint-sql --dialect=tsql multimodal-data-platform/data-ingestion/airbyte/sources/microsoft-sql-server/production-manufacturing-iot
    uv run uvtask lint-sql --dialect=tsql multimodal-data-platform/data-storage/microsoft-sql-server/queries

lint-sql-fix:
    uv run uvtask lint-sql-fix --dialect=athena ai-infrastructure/cloud-platform/aws/amazon-athena/queries
    uv run uvtask lint-sql-fix --dialect=bigquery ai-infrastructure/cloud-platform/google-cloud/bigquery/bigquery-ml/detect_sales_anomalies
    uv run uvtask lint-sql-fix --dialect=bigquery ai-infrastructure/cloud-platform/google-cloud/bigquery/bigquery-ml/predict_taxi_fare
    uv run uvtask lint-sql-fix --dialect=clickhouse multimodal-data-platform/data-storage/clickhouse/cpu_metrics
    uv run uvtask lint-sql-fix --dialect=doris kubernetes/argo-cd/projects/aws/production-hm/doris/environments/production/set-up/doris
    uv run uvtask lint-sql-fix --dialect=doris kubernetes/cilium/multi-cloud-data-pipeline/queries
    uv run uvtask lint-sql-fix --dialect=doris multimodal-data-platform/data-storage/doris
    uv run uvtask lint-sql-fix --dialect=flink multimodal-data-platform/data-processing/flink/applications/postgres-to-paimon/queries
    uv run uvtask lint-sql-fix --dialect=flink multimodal-data-platform/data-storage/paimon/postgres-to-paimon/queries
    uv run uvtask lint-sql-fix --dialect=postgres api/api-node/postgres
    uv run uvtask lint-sql-fix --dialect=postgres api/api-rust/migrations
    uv run uvtask lint-sql-fix --dialect=postgres api/hasura-graphql-engine/migrations
    uv run uvtask lint-sql-fix --dialect=postgres api/hasura-graphql-engine/seeds
    uv run uvtask lint-sql-fix --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/grafana/environments/production/set-up/postgres
    uv run uvtask lint-sql-fix --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/harbor/environments/production/set-up/postgres
    uv run uvtask lint-sql-fix --dialect=postgres kubernetes/argo-cd/projects/aws/production-hm/odoo/environments/production/set-up/postgres
    uv run uvtask lint-sql-fix --dialect=postgres kubernetes/argo-cd/projects/nebius/production-hm
    uv run uvtask lint-sql-fix --dialect=postgres kubernetes/data/postgres/opa_db
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-catalog/polaris/postgres
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-ingestion/airbyte/sources/postgres/production-iot
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-storage/influxdb/queries
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-storage/pgbackrest/sql
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-storage/postgres
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-storage/timescaledb/dummy_iot/migrations
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-storage/timescaledb/motor/migrations
    uv run uvtask lint-sql-fix --dialect=postgres multimodal-data-platform/data-transformation/dbt/projects/dbt_hm_postgres/model
    uv run uvtask lint-sql-fix --dialect=snowflake ai-infrastructure/opentofu/environments/production/snowflake/set_up/queries
    uv run uvtask lint-sql-fix --dialect=snowflake multimodal-data-platform/data-storage/snowflake/queries
    uv run uvtask lint-sql-fix --dialect=sparksql multimodal-data-platform/data-storage/delta-lake/queries
    uv run uvtask lint-sql-fix --dialect=sqlite multimodal-data-platform/data-storage/sqlite/queries
    uv run uvtask lint-sql-fix --dialect=starrocks multimodal-data-platform/data-storage/starrocks/queries
    uv run uvtask lint-sql-fix --dialect=trino multimodal-data-platform/data-catalog/lakekeeper/trino/scripts
    uv run uvtask lint-sql-fix --dialect=trino multimodal-data-platform/data-catalog/polaris/trino/scripts
    uv run uvtask lint-sql-fix --dialect=trino multimodal-data-platform/data-processing/trino/queries
    uv run uvtask lint-sql-fix --dialect=tsql multimodal-data-platform/data-ingestion/airbyte/sources/microsoft-sql-server/production-manufacturing-iot
    uv run uvtask lint-sql-fix --dialect=tsql multimodal-data-platform/data-storage/microsoft-sql-server/queries

lint-opentofu:
    tofu fmt -check $(git ls-files '*.tofu' '*.tfvars')

lint-opentofu-fix:
    tofu fmt $(git ls-files '*.tofu' '*.tfvars')

lint-packer:
    cd ai-infrastructure/packer/nebius-ubuntu && just lint-packer

lint-packer-fix:
    cd ai-infrastructure/packer/nebius-ubuntu && just lint-packer-fix

lint-swift-format:
    cd mobile/mobile-ios && just lint-swift-format

lint-swift-format-fix:
    cd mobile/mobile-ios && just lint-swift-format-fix

lint-swift-lint:
    cd mobile/mobile-ios && just lint-swift-lint

lint-toml:
    uv run uvtask lint-toml

lint-toml-fix:
    uv run uvtask lint-toml-fix

lint-verilog:
    verible-verilog-lint $(git ls-files '*.v') && verible-verilog-format --verify $(git ls-files '*.v')

lint-verilog-fix:
    verible-verilog-lint --autofix=inplace $(git ls-files '*.v') && verible-verilog-format --inplace $(git ls-files '*.v')

lint-vhdl:
    uv run uvtask lint-vhdl

lint-vhdl-fix:
    uv run uvtask lint-vhdl-fix

lint-xml:
    pnpm run lint-xml

lint-xml-fix:
    pnpm run lint-xml-fix

lint-yaml:
    uv run uvtask lint-yaml

# Static type check
static-type-check-caddy:
    cd kubernetes/caddy && just static-type-check-caddy

static-type-check-kotlin:
    cd mobile/mobile-android && just static-type-check-kotlin

static-type-check-opa:
    cd api/api-go/graphql-server && just static-type-check-opa

static-type-check-opentofu:
    cd ai-infrastructure/opentofu/environments/production/airbyte && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/apicurio-registry && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/argo-cd && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/aws/general && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/aws/kubernetes && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/aws/network && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/aws/storage && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/cloudflare && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/github && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/grafana && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/grafana-cloud && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/harbor && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nats && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nebius/applications && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nebius/general && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nebius/kubernetes && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nebius/network && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/nebius/storage && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/posthog && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/sentry && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/snowflake/account && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/snowflake/general && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/snowflake/storage && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/trino-gateway && just static-type-check-opentofu
    cd ai-infrastructure/opentofu/environments/production/zitadel && just static-type-check-opentofu
    cd multimodal-data-platform/data-storage/doris/storage-compute-decoupled/opentofu && just static-type-check-opentofu

static-type-check-packer:
    cd ai-infrastructure/packer/nebius-ubuntu && just static-type-check-packer

static-type-check-python:
    uv run uvtask static-type-check-python --project=.github/scripts/list-changed-workflow-inputs
    uv run uvtask static-type-check-python --project=aerospace/flightradar24
    uv run uvtask static-type-check-python --project=aerospace/hm-aerosandbox
    uv run uvtask static-type-check-python --project=aerospace/hm-openaerostruct
    uv run uvtask static-type-check-python --project=aerospace/x-plane/rest-api
    uv run uvtask static-type-check-python --project=aerospace/x-plane/udp
    uv run uvtask static-type-check-python --project=agent/agent-framework/langgraph/applications/chat-pdf
    uv run uvtask static-type-check-python --project=agent/agent-framework/llama-index/applications/chat-pdf
    uv run uvtask static-type-check-python --project=agent/agent-framework/pydantic-ai/applications/chat-pdf
    uv run uvtask static-type-check-python --project=agent/agentic-physical-ai-analytics/dagster-workflows/store-build
    uv run uvtask static-type-check-python --project=agent/agentic-physical-ai-analytics/dagster-workflows/store-maintenance
    uv run uvtask static-type-check-python --project=agent/agentic-physical-ai-analytics/recording-lance
    uv run uvtask static-type-check-python --project=agent/agentic-reinforcement-learning
    uv run uvtask static-type-check-python --project=agent/evaluation/hm-inspect-ai
    uv run uvtask static-type-check-python --project=agent/prompt-optimization/hm-gepa
    uv run uvtask static-type-check-python --project=agent/robot-use-agent/fast-rua
    uv run uvtask static-type-check-python --project=agent/robot-use-agent/hm-uni-robot-agent
    uv run uvtask static-type-check-python --project=agent/robot-use-agent/real-time-robot-use
    uv run uvtask static-type-check-python --project=ai-infrastructure/cloud-platform/aws/amazon-sagemaker/pytorch-mnist
    uv run uvtask static-type-check-python --project=ai-infrastructure/cloud-platform/aws/aws-parallelcluster/pcluster
    uv run uvtask static-type-check-python --project=ai-infrastructure/mlops/feature-store
    uv run uvtask static-type-check-python --project=ai-infrastructure/mlops/kubeflow/pipelines/calculate
    uv run uvtask static-type-check-python --project=ai-infrastructure/mlops/kubeflow/pipelines/classify-mnist
    uv run uvtask static-type-check-python --project=ai-infrastructure/mlops/metaflow/flows/greet
    uv run uvtask static-type-check-python --project=ai-infrastructure/mlops/mlflow/experiments/classify-mnist
    uv run uvtask static-type-check-python --project=ai-infrastructure/nvidia-triton-inference-server/amazon-sagemaker-triton-resnet-50/deploy
    uv run uvtask static-type-check-python --project=ai-infrastructure/nvidia-triton-inference-server/amazon-sagemaker-triton-resnet-50/infer
    uv run uvtask static-type-check-python --project=ai-infrastructure/nvidia-triton-inference-server/amazon-sagemaker-triton-resnet-50/set_up
    uv run uvtask static-type-check-python --project=ai-infrastructure/ray/applications/calculate
    uv run uvtask static-type-check-python --project=ai-infrastructure/ray/applications/process-flight-data
    uv run uvtask static-type-check-python --project=ai-infrastructure/ray/hm-ray
    uv run uvtask static-type-check-python --project=api/api-python
    uv run uvtask static-type-check-python --project=api/api-rust/scripts
    uv run uvtask static-type-check-python --project=api/load-testing/hm-locust
    uv run uvtask static-type-check-python --project=computer-vision/anyup
    uv run uvtask static-type-check-python --project=computer-vision/gaussian-splatting
    uv run uvtask static-type-check-python --project=computer-vision/hm-open3d
    uv run uvtask static-type-check-python --project=computer-vision/pyvista/mount-saint-helens
    uv run uvtask static-type-check-python --project=computer-vision/supervision/detect-objects
    uv run uvtask static-type-check-python --project=computer-vision/vision-transformer/dinov3
    uv run uvtask static-type-check-python --project=embedded-system/can-bus/decode-can-blf-data
    uv run uvtask static-type-check-python --project=embedded-system/can-bus/decode-can-mf4-data
    uv run uvtask static-type-check-python --project=embedded-system/can-bus/decode-can-trc-data
    uv run uvtask static-type-check-python --project=embedded-system/can-bus/format-can-data
    uv run uvtask static-type-check-python --project=embedded-system/hardware-in-the-loop/national-instruments/hm-pyvisa
    uv run uvtask static-type-check-python --project=embedded-system/hardware-in-the-loop/national-instruments/hm-tdms
    uv run uvtask static-type-check-python --project=embedded-system/hardware-in-the-loop/national-instruments/veristand/veristand
    uv run uvtask static-type-check-python --project=embedded-system/hm-serial
    uv run uvtask static-type-check-python --project=embedding/hm-imagebind
    uv run uvtask static-type-check-python --project=embedding/hm-model2vec
    uv run uvtask static-type-check-python --project=embedding/open-clip
    uv run uvtask static-type-check-python --project=evaluation/hm-deepeval
    uv run uvtask static-type-check-python --project=generative-model/flow-matching
    uv run uvtask static-type-check-python --project=generative-model/neural-ordinary-differential-equation
    uv run uvtask static-type-check-python --project=generative-model/text-to-image
    uv run uvtask static-type-check-python --project=generative-model/variational-autoencoder
    uv run uvtask static-type-check-python --project=high-performance-computing/parallel-computing/hm-triton
    uv run uvtask static-type-check-python --project=high-performance-computing/parallel-computing/taichi/count-primes
    uv run uvtask static-type-check-python --project=high-performance-computing/parallel-computing/taichi/fluid-solver
    uv run uvtask static-type-check-python --project=inference/hm-mlx-lm
    uv run uvtask static-type-check-python --project=inference/hm-optimum
    uv run uvtask static-type-check-python --project=inference/hm-transformers
    uv run uvtask static-type-check-python --project=inference/kv-caching
    uv run uvtask static-type-check-python --project=inference/sglang/hm-sglang
    uv run uvtask static-type-check-python --project=inference/speculative-decoding/specforge
    uv run uvtask static-type-check-python --project=inference/speculative-decoding/transformers
    uv run uvtask static-type-check-python --project=large-language-model/architecture/dense-transformer
    uv run uvtask static-type-check-python --project=large-language-model/architecture/mixture-of-experts
    uv run uvtask static-type-check-python --project=large-language-model/architecture/state-space-model/mamba2
    uv run uvtask static-type-check-python --project=large-language-model/small-language-model/gemma
    uv run uvtask static-type-check-python --project=large-language-model/tokenization/byte-pair-encoding
    uv run uvtask static-type-check-python --project=machine-learning/configuration-management/hm-hydra-zen
    uv run uvtask static-type-check-python --project=machine-learning/convolutional-neural-network
    uv run uvtask static-type-check-python --project=machine-learning/core-ml-tools
    uv run uvtask static-type-check-python --project=machine-learning/ensemble-learning/boosting/hm-catboost
    uv run uvtask static-type-check-python --project=machine-learning/ensemble-learning/boosting/hm-lightgbm
    uv run uvtask static-type-check-python --project=machine-learning/ensemble-learning/boosting/hm-xgboost
    uv run uvtask static-type-check-python --project=machine-learning/evolutionary-algorithm/genetic-algorithm
    uv run uvtask static-type-check-python --project=machine-learning/gradio/applications/classify-image
    uv run uvtask static-type-check-python --project=machine-learning/graph-neural-network
    uv run uvtask static-type-check-python --project=machine-learning/hm-cuml
    uv run uvtask static-type-check-python --project=machine-learning/hm-scikit-learn
    uv run uvtask static-type-check-python --project=machine-learning/hyperparameter-optimization/hm-optuna
    uv run uvtask static-type-check-python --project=machine-learning/knowledge-distillation
    uv run uvtask static-type-check-python --project=machine-learning/liquid-neural-network
    uv run uvtask static-type-check-python --project=machine-learning/named-entity-recognition/bert
    uv run uvtask static-type-check-python --project=machine-learning/named-entity-recognition/hm-gliner
    uv run uvtask static-type-check-python --project=machine-learning/neural-forecasting/forecast-air-passenger-number
    uv run uvtask static-type-check-python --project=machine-learning/nvidia-dali
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/cudf/analyze-transactions
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/daft/analyze-transactions
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/hm-cupy
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/hm-geopandas
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/hm-marimo
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/hm-narwhals
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/hm-numba
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/pandas/analyze-transactions
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/polars/analyze-transactions-cpu
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-analytics/polars/analyze-transactions-gpu
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-crawling/hm-crawl4ai
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-crawling/hm-firecrawl
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-extraction/hm-docling
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-extraction/hm-mineru
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-extraction/hm-olmocr
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/argo-workflows/digit-classifier
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/argo-workflows/flight-inspector
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-airflow
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-dbos
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-prefect/workflows/calculate
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-prefect/workflows/daft-analysis
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-prefect/workflows/greet
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-orchestration/hm-prefect/workflows/ingest-parquet-to-iceberg
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/cocoindex/flows/embed-markdown-to-postgres
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/convert-robot-data-to-lance/convert-lerobot-to-lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/convert-robot-data-to-lance/convert-mcap-to-lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/convert-robot-data-to-lance/convert-rrd-to-lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/convert-robot-data-to-lance/recording-lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/ingest-flac-to-parquet
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/kafka/kafka-client/sticky-telemetry-stream/sticky-telemetry-stream-publisher
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/kafka/kafka-client/sticky-telemetry-stream/sticky-telemetry-stream-subscriber
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/nats/sticky-telemetry-stream/sticky-telemetry-stream-publisher
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/nats/sticky-telemetry-stream/sticky-telemetry-stream-subscriber
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/nats/telemetry-stream/telemetry-stream-publisher
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/nats/telemetry-stream/telemetry-stream-subscriber
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pathway/pipelines/aggregate-hourly-events
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-flink-compute
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-flink-compute
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-integration-test
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-pulsar-publisher
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-subscriber
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/pulsar/sticky-telemetry-stream/sticky-telemetry-stream-validate-function
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/analyze-coffee-customers
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/find-retired-people-python
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/find-taxi-top-routes
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/find-taxi-top-routes-sql
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/recommend-movies
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-processing/spark/applications/spark-connect
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/delta-lake/read-delta-lake-by-amazon-athena
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/delta-lake/read-delta-lake-by-trino
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/delta-lake/write-to-delta-lake
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/duckdb/query-duckdb
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/duckdb/query-lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/duckdb/query-parquet
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/duckdb/query-protobuf
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/hdf5
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/hm-lancedb
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/hm-protobuf
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/hm-vortex
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/hm-zipnn
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/lance
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-storage/turso
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-transport/arrow-flight/arrow-flight-client
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/dash/csv-visualizer
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/dash/parquet-visualizer
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/grafana/hm-dashboard
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/hm-pygwalker
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/iads/iads-data-manager/iads-config-reader
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/iads/iads-data-manager/iads-data-reader
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/plotly/heatmap
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/streamlit/applications/live-line-chart
    uv run uvtask static-type-check-python --project=multimodal-data-platform/data-visualization/streamlit/applications/map
    uv run uvtask static-type-check-python --project=network/wireless/software-defined-radio/gnu-radio-receiver
    uv run uvtask static-type-check-python --project=network/wireless/software-defined-radio/limesdr-transceiver
    uv run uvtask static-type-check-python --project=physical-ai/autonomy/camera-radar-fusion
    uv run uvtask static-type-check-python --project=physical-ai/autonomy/vision-based-driving
    uv run uvtask static-type-check-python --project=physical-ai/robotics/heuristic-learning
    uv run uvtask static-type-check-python --project=physical-ai/robotics/real-to-sim-to-real
    uv run uvtask static-type-check-python --project=physical-ai/robotics/simulation/hm-genesis
    uv run uvtask static-type-check-python --project=physical-ai/robotics/towel-folding
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/alpamayo-1
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/hm-openpi
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/openvla
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/vision-language-action/infer
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/vision-language-action/lib
    uv run uvtask static-type-check-python --project=physical-ai/vision-language-action-model/vision-language-action/train
    uv run uvtask static-type-check-python --project=physical-ai/world-foundation-model/nvidia-cosmos
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/direct-preference-optimization/low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/group-relative-policy-optimization/low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/hm-axolotl
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/hm-swift
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/hm-tinker
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/hm-unsloth
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/llama-factory
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/proximal-policy-optimization/low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/reinforce-leave-one-out/low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/supervised-fine-tuning/low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/fine-tuning/supervised-fine-tuning/quantized-low-rank-adaptation
    uv run uvtask static-type-check-python --project=post-training/quantization
    uv run uvtask static-type-check-python --project=pre-training/training-optimization/automatic-mixed-precision
    uv run uvtask static-type-check-python --project=pre-training/training-optimization/hm-deepspeed
    uv run uvtask static-type-check-python --project=pre-training/training-paradigm/causal-language-model/qwen3
    uv run uvtask static-type-check-python --project=pre-training/training-paradigm/masked-language-model/convert-modern-bert-to-core-ml
    uv run uvtask static-type-check-python --project=pre-training/training-paradigm/masked-language-model/modern-bert
    uv run uvtask static-type-check-python --project=pre-training/training-paradigm/masked-language-model/neo-bert
    uv run uvtask static-type-check-python --project=quantum-computing
    uv run uvtask static-type-check-python --project=recommendation-system/movie-recommendation
    uv run uvtask static-type-check-python --project=reinforcement-learning/q-learning
    uv run uvtask static-type-check-python --project=reinforcement-learning/rocket-landing
    uv run uvtask static-type-check-python --project=reinforcement-learning/sampling-versus-gradient
    uv run uvtask static-type-check-python --project=reinforcement-learning/super-mario-bros
    uv run uvtask static-type-check-python --project=scientific-computing/hm-nvidia-physicsnemo
    uv run uvtask static-type-check-python --project=scientific-computing/hm-sunpy
    uv run uvtask static-type-check-python --project=scientific-computing/surrogate-model
    uv run uvtask static-type-check-python --project=security/hm-opal-client
    uv run uvtask static-type-check-python --project=system-tool/bazel/apps/guest-list
    uv run uvtask static-type-check-python --project=system-tool/bazel/libs/guest-schema/python
    uv run uvtask static-type-check-python --project=system-tool/hm-xxhash
    uv run uvtask static-type-check-python --project=vision-language-model/qwen-vl
    uv run uvtask static-type-check-python --project=voice-ai/audio-signal-analysis/hm-librosa
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-evaluation/hm-jiwer
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-fine-tuning/fine-tune-whisper
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-inference/hm-faster-whisper
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-inference/hm-whisperx
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-inference/nvidia-nemo
    uv run uvtask static-type-check-python --project=voice-ai/automatic-speech-recognition-inference/qwen3-asr
    uv run uvtask static-type-check-python --project=voice-ai/speaker-diarization/streaming-sortformer-diarizer
    uv run uvtask static-type-check-python --project=voice-ai/speech-quality-assessment/torchaudio-squim
    uv run uvtask static-type-check-python --project=voice-ai/voice-activity-detection/hm-silero-vad
    uv run uvtask static-type-check-python --project=voice-ai/voice-activity-detection/rnnoise-vad
    uv run uvtask static-type-check-python --project=voice-ai/voice-activity-detection/webrtc-vad

static-type-check-typescript:
    cd agent/red-teaming/hm-promptfoo && just static-type-check-typescript
    cd api/api-node && just static-type-check-typescript
    cd mobile/mobile-react-native && just static-type-check-typescript
    cd multimodal-data-platform/data-processing/pulsar/audio-stream/audio-stream-web && just static-type-check-typescript
    cd multimodal-data-platform/data-visualization/grafana/panel-plugin && just static-type-check-typescript
    cd multimodal-data-platform/media-streaming/livekit/web && just static-type-check-typescript
    cd voice-ai/voice-dictation && just static-type-check-typescript
    cd web/app && just static-type-check-typescript
    cd web/playwright && just static-type-check-typescript
