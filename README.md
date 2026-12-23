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

In one Bash terminal, download the files into a new folder and enter it:

```bash
REVISION='630fc1d52ccc7b64becb3ee01fdc3be1a8477a77'
hf download MeTask-Rain/MetaDecision-31B-Rain-v3.2 --revision "$REVISION" --local-dir MetaDecision-31B-Rain-v3.2 && cd MetaDecision-31B-Rain-v3.2
```

Use `--local-dir`: the service needs regular files, and a Hugging Face cache snapshot contains symbolic links.

Then, in the same terminal, check the package and start the service. Each start gets its own work folder and container. If a step fails, the ones after it do not run:

```bash
MODEL="$PWD"
PKG="$MODEL/service"
IMAGE=vllm/vllm-openai@sha256:a4a4c0437bf7240089da5f08aa370c4aee17ae5290f7a3b468825ee26c4c3a6b
WORK=$(mktemp -d "$(dirname "$MODEL")/work.XXXXXXXX") &&
CONTAINER="decision-${WORK##*/}" &&
(cd "$PKG" && python3 -B pkg_check.py && python3 -B selftest.py --offline) &&
docker pull "$IMAGE" &&
docker run -d --name "$CONTAINER" --init --gpus '"device=0"' --network none --read-only --shm-size 8g \
  -v "$PKG":/pkg:ro -v "$MODEL":/model:ro -v "$WORK":/work \
  --entrypoint bash "$IMAGE" /pkg/serve.sh --model /model --state-dir /work/state --run-id run1
```

Start-up took about two and a half minutes in the runs above, and takes longer when the files are read from disk for the first time. Wait until the service answers:

```bash
until docker exec "$CONTAINER" python3 -B -c '
import json, sys, urllib.request
try: health = json.load(urllib.request.urlopen("http://localhost:8000/health", timeout=10))
except Exception: sys.exit("not ready yet")
print(json.dumps(health)); sys.exit(health["status"] != "ok")'; do
  if [ "$(docker inspect -f '{{.State.Running}}' "$CONTAINER")" != true ]; then docker logs --tail 40 "$CONTAINER"; break; fi
  sleep 10
done
```

It ends with the health record, `"status": "ok"`. If the container has stopped instead, it ends with the last log lines; the full log is in `$WORK/state/run1-startup/`.

The container has no network, so clients run inside it and use `http://localhost:8000`. To run the JevBench harness, add `-v /abs/path/to/jevbench:/jevbench:ro` to the `docker run` command above, then:

```bash
docker exec -e PYTHONPATH=/jevbench "$CONTAINER" python3 -B -m jevbench.cli run --adapter typesafe \
  --endpoint http://localhost:8000 --model MetaDecision-31B-Rain-v3.2 --key-env '' \
  --tasks /jevbench/datasets/public/easy.jsonl,/jevbench/datasets/public/original.jsonl,/jevbench/datasets/public/hard.jsonl \
  --results /work/run1/results.jsonl --ledger /work/run1/ledger.jsonl --raw-dir /work/run1/raw \
  --manifest /work/run1/manifest.json --cap-usd 15 --price-in-per-m 0.09 --price-out-per-m 0.34
```

After use:

```bash
docker stop -t 40 "$CONTAINER" && docker rm "$CONTAINER"
```
