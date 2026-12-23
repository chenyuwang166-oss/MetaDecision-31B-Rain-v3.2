# MetaDecision-31B-Rain-v3.2

A decision service for JevBench with `POST /v1/systemone` and `GET /health`.
Adapter weights: `MetaDecision-31B-Rain-v3.2 adapter`. See [DISCLOSURE.md](DISCLOSURE.md) for release disclosure and [MODEL_CARD.md](MODEL_CARD.md) for attribution and licensing.

The adapter training pool included 40 questions from the JevBench public split.

Download one complete revision of the Hugging Face repository `MeTask-Rain/MetaDecision-31B-Rain-v3.2`. It contains the base model at the root, the adapter in `adapter/` and the serving code in `service/`.

## Requirements

- For the launch command below, use an exclusively allocated NVIDIA GPU with compute capability >= 8.0, driver >= 580 and at least 80 GB of memory.
- Docker with NVIDIA Container Toolkit; Bash, Python and the Hugging Face CLI (`hf`) on the host.
- Runtime image: `vllm/vllm-openai@sha256:a4a4c0437bf7240089da5f08aa370c4aee17ae5290f7a3b468825ee26c4c3a6b`.

## Hardware requirements and throughput

| GPUs | Cold run | Decisions | p50 (s) | p95 (s) | Longest (s) | Timeouts | HTTP over 10 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| one H200 (TP1) | 1 | 231 | 0.102246 | 0.670074 | 0.972706 | 0 | 0 |
| one H200 (TP1) | 2 | 231 | 0.102497 | 0.663849 | 0.969075 | 0 | 0 |

Latency covers the serial public decision workload after each cold start on one NVIDIA H200 (TP1), in a Python environment with the package versions that `launch.py` requires. In these runs every decision took exactly one model call. Over the two runs, peak GPU memory was 135174 MiB (the server reserves 94% of the card), throughput was 4.87 and 4.88 decisions per second, and GPU time was 205.4 and 205.1 seconds per thousand decisions, excluding startup.

## Run

The commands are in the README at the root of the Hugging Face repository `MeTask-Rain/MetaDecision-31B-Rain-v3.2`.
