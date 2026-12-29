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
| Setup | Passed | Average per task | Reads | Generates | Server peak RAM |
|---|---:|---:|---:|---:|---:|
| 8 threads, all cores | 8/8 | 55.8 s | 45.3 tok/s | 6.5 tok/s | 7.0 GB |
| 4 threads, A78C cores (`CPUS=0-3`) | 8/8 | 96.3 s | 20.2 tok/s | 6.8 tok/s | 7.0 GB |

The morning all-core round used the glasses. The owner saw about 82 °C in btop, and there is no power log from that run. `long-log` took 221.9 s.

The A78C round ran from 11:53 AM to 12:06 PM ET, on HDMI, with the desktop in use. Both rounds made the same tool calls on every task. Peak CPU was 63.5 °C, average board power 16.6 W, and the whole board used about 3.6 Wh. `long-log` took 485.4 s.

Later `llama-bench` runs on the same model, December 29, 2026:

| Setup | Reading | Writing | Peak CPU | Average board power while reading |
|---|---:|---:|---:|---:|
| 8 threads, all cores | 52.0 tok/s, first repetition only | 4.4 to 5.1 tok/s | 95.0 C, stopped | 32 W |
| 4 threads, X1C cores | not finished | 7.5 to 8.5 tok/s | 95.0 C while reading, stopped | 31 W |
| 4 threads, A78C cores (`CPUS=0-3`) | 20.8 to 23.3 tok/s | 7.83 tok/s | 60.5 C | 14 W |

Runs that used the X1C cores were stopped at 90 C or 95 C. The A78C setup is the one that stayed cool, and it passed the full agent test.

## Reference results

From a 4-core x86_64 cloud VM, December 29, 2026, only to show the test works. **Not Q8B results.**

| Model | Passed | Average per task | Reads | Generates |
|---|---:|---:|---:|---:|
| Qwen3.5-4B Q4_K_M | 16/16 | 47.8 s | 63.6 tok/s | 5.6 tok/s |
| Qwen3.5-2B Q4_K_M | 6/8 | 29.9 s | 160.3 tok/s | 11.7 tok/s |

`long-log` took about 156 s with the 4B model, mostly reading. Reading speed matters as much as generation speed for agent work.
