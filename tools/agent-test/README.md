# Local agent test

Checks whether a local model can do small tool-calling jobs, and how long they take. It runs [llama.cpp](https://github.com/ggml-org/llama.cpp) with Qwen3.5 models on CPU. Needs Python 3.9+, curl and about 3 GB of disk for the 4B model.

```bash
./run.sh 4b --runs 1    # one round of all 8 tasks
./run.sh 4b             # three rounds
./run.sh 2b             # smaller and faster
THREADS=4 ./run.sh 4b --runs 1
CPUS=0-3 ./run.sh 4b --runs 1      # Q8B: A78C cores only, slower reading but much cooler
./run.sh 4b --runs 1 --think    # let the model reason first
```

`run.sh` downloads a pinned llama.cpp build and model to `~/agent-test`, checks their SHA-256, starts the server on 127.0.0.1 only, runs the test and stops the server. Full transcripts are saved there as `results-*.json`. A `9b` option exists but has not been tested.

To test any other OpenAI-compatible server: `./agent_test.py --url http://HOST:PORT`. Token speeds are only shown for llama.cpp.

## Tasks

| Task | What it checks |
|---|---|
| `lookup` | Finds one value in a file |
| `edit-config` | Changes one of two identical lines and nothing else |
| `compare-files` | Reads four service manifests, finds the one without riscv64, and answers with only its name |
| `create-file` | Copies an existing format for a new file |
| `fix-bug` | Fixes code until the unit tests pass, without editing the tests |
| `wrong-path` | Recovers when it is given a path that does not exist |
| `long-log` | Finds the real error in a 300-line build log (about 9,000 tokens) |
| `missing-info` | Says NOT FOUND instead of inventing an answer |

Results are checked by the final file contents or required facts. These are small tasks, so passing them is a minimum bar, not proof of a capable coding agent.

## Safety

The file tools only reach a temporary directory, and there is no shell tool. `fix-bug` does run Python that the model wrote, as your user, with a 30-second limit. Use a container or a spare account if that matters.

## Q8B results

December 29, 2026. Armbian Resolute, kernel 7.0.11, automatic thread count, one round, with the RayNeo glasses attached and the desktop in use.

| Model | Passed | Average per task | Reads | Generates | Server peak RAM |
|---|---:|---:|---:|---:|---:|
| Qwen3.5-4B Q4_K_M | 8/8 | 55.8 s | 45.3 tok/s | 6.5 tok/s | 7.0 GB |

`long-log` took 221.9 s, about half of the whole round. The board briefly reached about 82 °C and did not reset. Thread count has not been tuned yet.

## Reference results

From a 4-core x86_64 cloud VM, December 29, 2026, only to show the test works. **Not Q8B results.**

| Model | Passed | Average per task | Reads | Generates |
|---|---:|---:|---:|---:|
| Qwen3.5-4B Q4_K_M | 16/16 | 47.8 s | 63.6 tok/s | 5.6 tok/s |
| Qwen3.5-2B Q4_K_M | 6/8 | 29.9 s | 160.3 tok/s | 11.7 tok/s |

`long-log` took about 156 s with the 4B model, mostly reading. Reading speed matters as much as generation speed for agent work.
