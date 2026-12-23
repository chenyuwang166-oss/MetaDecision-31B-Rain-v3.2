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

Use one Bash terminal in a fresh writable directory. Set the uploaded release revision before running:

```bash
MODEL_NAME='MetaDecision-31B-Rain-v3.2'
MODEL_REPO='MeTask-Rain/MetaDecision-31B-Rain-v3.2'
MODEL_REVISION='PENDING_REVISION'
set -euo pipefail
[[ "$MODEL_REVISION" =~ ^[[:xdigit:]]{40}$ ]]
MODEL="$PWD/model"
WORK="$PWD/work"
mkdir "$MODEL" "$WORK"
hf download "$MODEL_REPO" --revision "$MODEL_REVISION" --local-dir "$MODEL"
PKG="$MODEL/service"
IMAGE=vllm/vllm-openai@sha256:a4a4c0437bf7240089da5f08aa370c4aee17ae5290f7a3b468825ee26c4c3a6b
(cd "$PKG" && python3 -B pkg_check.py && python3 -B selftest.py --offline)
docker pull "$IMAGE"
docker run -d --name decision-service --init --gpus '"device=0"' --network none --read-only --shm-size 8g \
  -v "$PKG":/pkg:ro -v "$MODEL":/model:ro -v "$WORK":/work \
  --entrypoint bash "$IMAGE" /pkg/serve.sh --model /model --state-dir /work/state --run-id run1
```

Check readiness:

```bash
docker logs decision-service
docker exec decision-service python3 -c 'import urllib.request; print(urllib.request.urlopen("http://localhost:8000/health").read().decode())'
```

Wait for `"status": "ok"` before sending requests. After use:

```bash
docker stop -t 40 decision-service && docker rm decision-service
```

Use a new work directory and container for each run.
