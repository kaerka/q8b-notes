#!/usr/bin/env bash
# Download llama.cpp and a model, start the server, run the tool-calling test, stop.
# Usage: ./run.sh [2b|4b|9b] [agent_test.py options]
#   THREADS=4 ./run.sh 4b --runs 1       CTX=8192 ./run.sh 9b
#   CPUS=0-3 ./run.sh 4b --runs 1        one thread on each listed CPU only
set -euo pipefail

BUILD=b13368   # llama.cpp v1.2.0
DIR=${AGENT_TEST_DIR:-$HOME/agent-test}
PORT=${PORT:-18099}; CTX=${CTX:-16384}; THREADS=${THREADS:-}; CPUS=${CPUS:-}
HERE=$(cd "$(dirname "$0")" && pwd)

SIZE=4b
case "${1:-}" in 2b|4b|9b) SIZE=$1; shift ;; esac
case "$SIZE" in
  2b) NAME=Qwen3.5-2B; SUM=aaf42c8b7c3cab2bf3d69c355048d4a0ee9973d48f16c731c0520ee914699223 ;;
  4b) NAME=Qwen3.5-4B; SUM=00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4 ;;
  9b) NAME=Qwen3.5-9B; SUM=03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8 ;;
esac
case "$(uname -m)" in
  aarch64) ARCH=arm64; LSUM=d8d87879ea308f4f3e6bfcd2ed2b913e39da20d1da890958607be6aa51494580 ;;
  x86_64)  ARCH=x64;   LSUM=20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83 ;;
  *) echo "no prebuilt llama.cpp for $(uname -m); build it and run agent_test.py --url" >&2; exit 1 ;;
esac
for c in curl python3 sha256sum tar; do command -v "$c" >/dev/null || { echo "missing: $c" >&2; exit 1; }; done

# fetch URL FILE SHA256: resumes partial downloads, keeps only verified files
fetch() {
  [ -f "$2" ] && return
  echo "Downloading $2"
  curl -fL --retry 3 -C - -o "$2.part" "$1"
  echo "$3  $2.part" | sha256sum -c --quiet || { rm -f "$2.part"; echo "checksum failed: $2" >&2; exit 1; }
  mv "$2.part" "$2"
}

if [ -n "$CPUS" ]; then
  N=$(taskset -c "$CPUS" nproc) || { echo "cannot use CPUS=$CPUS" >&2; exit 1; }
  THREADS=${THREADS:-$N}
fi

mkdir -p "$DIR" && cd "$DIR"
TGZ=llama-$BUILD-bin-ubuntu-$ARCH.tar.gz
fetch "https://github.com/ggml-org/llama.cpp/releases/download/$BUILD/$TGZ" "$TGZ" "$LSUM"
[ -x "llama-$BUILD/llama-server" ] || tar xzf "$TGZ"
MODEL=$NAME-Q4_K_M.gguf
fetch "https://huggingface.co/unsloth/$NAME-GGUF/resolve/main/$MODEL" "$MODEL" "$SUM"

if curl -s -o /dev/null "http://127.0.0.1:$PORT/health"; then
  echo "port $PORT is already in use; stop that server or set PORT" >&2; exit 1
fi
STAMP=$(date +%Y%m%d-%H%M%S)
echo "Starting $NAME (context $CTX, threads ${THREADS:-auto}, CPUs ${CPUS:-all})"
# -cram: the server's default prompt cache may grow to 8 GiB, too much for a 16 GB board.
${CPUS:+taskset -c "$CPUS"} "llama-$BUILD/llama-server" -m "$MODEL" --host 127.0.0.1 --port "$PORT" -c "$CTX" -np 1 \
  -cram 1024 --no-ui ${THREADS:+-t "$THREADS"} > "server-$STAMP.log" 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null || true; wait $SRV 2>/dev/null || true' EXIT
for _ in $(seq 300); do
  curl -sf -o /dev/null "http://127.0.0.1:$PORT/health" && READY=1 && break
  kill -0 $SRV 2>/dev/null || break
  sleep 1
done
[ -n "${READY:-}" ] || { echo "server did not start:" >&2; tail -20 "server-$STAMP.log" >&2; exit 1; }

python3 "$HERE/agent_test.py" --url "http://127.0.0.1:$PORT" --label "$NAME-Q4_K_M $(uname -m) t=${THREADS:-auto} cpus=${CPUS:-all}" \
  --out "$DIR/results-$SIZE-$STAMP.json" "$@"
echo "server peak RAM: $(awk '/VmHWM/{printf "%.1f GB", $2/1048576}' /proc/$SRV/status)"
