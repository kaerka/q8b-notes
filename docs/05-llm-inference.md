# Local LLM inference on CPU (Oktin)

_Observed December 29, 2026. Upstream receipt: [oktin-labs/oktin#95](https://github.com/oktin-labs/oktin/issues/95)._

[Oktin](https://github.com/oktin-labs/oktin) is a small pure-Rust LLM engine. Its author asked for ARM64 testers because the aarch64 build had only been compiled in CI, never run on a physical board.

## Setup

| Item | Value |
|---|---|
| Binary | v0.1.4.1 prebuilt `oktin-linux-aarch64-musl` (`--version` reports 0.1.4) |
| OS / kernel | Armbian 26.11.3 Resolute, 7.0.11-vendor-sc8280xp |
| Supply | Anker PowerPort Atom PD 4 (100 W), about 18 V at the board |
| Backend | CPU only. GPU and NPU not used. |
| SIMD detected | NEON, fp16, dotprod |

## Results

All q4, CPU.

| Model | Runs | Median decode | Avg time to first token | Peak RSS | Load |
|---|---:|---:|---:|---:|---:|
| SmolLM2-135M-Instruct | 3 | 156.95 tok/s | 110 ms | 92 MB | 0.52 s |
| Qwen2.5-1.5B-Instruct (receipt) | 3 | 24.39 tok/s | 509 ms | 894 MB | 5.7 s |
| Qwen2.5-1.5B-Instruct (soak) | 100 | 24.13 tok/s | 496 ms | 894 MB | 5.7 s |

The soak took about 5 minutes with no crash or reset. Power and temperature are in [03-power-and-stability.md](03-power-and-stability.md#sustained-cpu-load-december-29-2026).

Qwen2.5-1.5B gave coherent answers. SmolLM2-135M output was repetitive, so treat it as a speed test only.

### Compared with the Cubie A5E

Same binary, models and flags. The A5E (8x Cortex-A55, 4 GB) ran at `nice -n 10` with no heatsink or fan, and its clocks dropped as it passed 90 °C.

| Model | Q8B | A5E | Ratio |
|---|---:|---:|---:|
| SmolLM2-135M | 156.95 tok/s | 26.98 tok/s | 5.8x |
| Qwen2.5-1.5B | 24.39 tok/s | 4.09 tok/s | 6.0x |

A5E details: [sbc-a5e-notes](https://github.com/kaerka/sbc-a5e-notes#local-llm-test-oktin-2026-12-29).

## Reproduce

```bash
curl -fLO https://github.com/oktin-labs/oktin/releases/download/v0.1.4.1/oktin-linux-aarch64-musl.tar.gz
echo "b47ac3708ac5cb6212cbbcb0277feab7f1385da9d4e3ceea318a7dc9f6d5ea82  oktin-linux-aarch64-musl.tar.gz" | sha256sum -c && tar xzf oktin-linux-aarch64-musl.tar.gz
./oktin pull Qwen/Qwen2.5-1.5B-Instruct
./oktin bench --model qwen2.5-1.5b-instruct --device cpu --quant q4 --runs 3 --json
./oktin bench --model qwen2.5-1.5b-instruct --device cpu --quant q4 --soak 100 --json
./oktin stop
```

Run [`tools/q8b-watch.sh`](../tools/q8b-watch.sh) in a second terminal to log power, temperature and clocks.

## Safety review

The v0.1.4.1 source was reviewed before running it. No telemetry, credential access or unexpected network calls were found. The only downloads are the Hugging Face pulls the user starts, and the local socket is owner-only (0600). This was a source review, not a formal audit.

## Caveats in Oktin's own checks

From reading the v0.1.4.1 source:

- `oktin parity` passing 18/18 does not validate the ARM kernels. 15 of the 18 operations compare a test vector with itself.
- The memory bandwidth probe reads far too low: 4.47 GB/s reported, while 24.4 tok/s implies about 21 GB/s.
- `doctor` reports a thread budget of 6, but the CPU pool appears to default to 7 threads. `OKTIN_THREADS` overrides it.

## Fit for local agent work

- Oktin's CPU mode is fixed at 2,048 tokens of context. Longer prompts keep the first 4 tokens and roughly the last 1,920, so a system prompt or tool definitions can be lost.
- The Q8B's NPU is Hexagon v68. llama.cpp's NPU backend starts at v73, so NPU use means Qualcomm's QAIRT/Genie tools and models built for v68.
- Radxa publishes [20.8 tok/s for Llama 3.2 1B](https://docs.radxa.com/en/dragon/q8b/app-dev/npu-dev/LLM/llama3.2-1b-qairt-v68) on this NPU (1K context). That is not faster than the CPU result above, though the models differ.
- Next step is llama.cpp on CPU: [tools/agent-test](../tools/agent-test/README.md).

## Next

- [ ] Thread sweep (4, 6, 7, 8) with `OKTIN_THREADS`
- [ ] Repeat the soak with the 240 W-rated USB-C cable
- [ ] Rock 5B (RK3588, 24 GB) and i9-9900K / RTX 4060 Ti comparison
- [ ] NPU inference (needs different software; Oktin has no NPU backend)

### NPU readiness, December 29, 2026

Read-only check on Armbian Resolute, kernel 7.0.11. Not ready to run a model yet.

- Working: the compute DSP is running, and the `fastrpc` module and `/dev/fastrpc-cdsp` are present.
- Missing: user access (the device nodes are root-only), the FastRPC user libraries, the DSP shell files, Qualcomm QAIRT/Genie, its v68 libraries, and a v68 model.
- Armbian's apt lists offer `fastrpc` 1.0.9-1. Not installed or tested. No QAIRT or Genie package was found in apt.

### The 88 C power chip reading

`pmc8280c-thermal` stayed at exactly 88.0 C for three minutes while the CPU averaged about 39 C. The device tree gives this sensor no ADC channel, so it reports coarse alarm steps instead of a live temperature.

Its alarm had fired 16 times since boot, which suggests the chip did get hot enough to reach its first alarm level. When that happened was not recorded. Its warning trips are 95 C and 105 C.

### Thread test stopped by the power chip alarm, December 29, 2026

The first run (8 threads, all cores, 2048-token prompt) was stopped after about 12 seconds of prompt reading, so there are no speed results. It started with the CPU at 37.8 C.

| Measured before the stop | Value |
|---|---:|
| Peak CPU temperature | 89.3 C |
| System power, average / peak | 30.5 W / 37.9 W |
| Lowest system voltage | 8.598 V |
| X1C clock | 2995 MHz in 11 of 12 samples |
| `pmc8280c` reading | 88 C to 92 C |
| `pmc8280c` alarm count | 16 to 18 |

The alarm is therefore real, and an all-core AI load can trigger it within seconds from a cool start. The board did not reset, and the CPU was back under 41 C about 12 seconds after the stop.

llama.cpp loaded its `armv8.2_2` CPU backend with weight repacking active.

### Thread comparison, December 29, 2026

Qwen3.5-4B Q4_K_M, `llama-bench` b13368, desktop in use, no warmup. Each run was set to stop if any CPU sensor reached 90 C.

| Writing (64 tokens x2) | First run | Repeat | Peak CPU |
|---|---:|---:|---:|
| 4 threads, X1C cores only | 8.52 tok/s | 7.47 tok/s | 75.9 C |
| 6 threads, X1C + 2 A78C | 6.76 tok/s | not repeated | 68.5 C |
| 8 threads, all cores | 4.43 tok/s | 5.08 tok/s | 71.2 C |

- Four X1C threads wrote faster than eight threads in every repetition. Four against six is not settled, because the gap is smaller than the variation between repeats.
- Background desktop load varied between runs and probably explains part of that variation.
- **No reading speeds.** All five 512-token reading runs reached 90 C within 1 to 6 seconds, including both with four threads. Peak board power was 43.7 W.
- The fan control went from about 40% to maximum within 4 seconds of load. RPM is not exposed.
- After each stop the hottest CPU sensor was back below 45 C in 1 to 3 seconds. That suggests a small hot spot on the X1C cores more than a heat-soaked heatsink.
- `pmc8280c` never went above 92 C, and the board did not reset.

### Heat limits in Linux, December 29, 2026

Read from the running system (Armbian Resolute, kernel 7.0.11).

- Every CPU sensor has one limit: shutdown at 110 C. Linux does not slow the CPU based on these sensors.
- The X1C cores are slowed by two other sensors: `vbat-thermal` at 80 C and `pmc8280c-thermal` at 105 C. Nothing in Linux slows the A78C cores for heat.
- Since boot, Linux had held the X1C cores below full speed for about 211 seconds in total, mostly at 2.7 to 2.9 GHz. The cause and time were not recorded; `vbat` is the likely trigger.
- The hardware's own limiter had also signalled 874 times for the X1C cores and never for the A78C cores. The count does not show whether heat or current was the cause.
- The 90 C stop used in the tests above was a cautious choice, 20 C below shutdown.

### Desktop feel under load, December 29, 2026

The owner noticed no effect on the desktop during the thread comparison above, and compared it to a much larger desktop PC. The 8-thread writing runs lasted about 30 seconds each. The reading runs were stopped within seconds, so they are not a real test of this.

After the later tests, the owner found the Q8B snappy even at 100% CPU load. The X2L feels sluggish even with no load.

### Reading speed and the cool setup, December 29, 2026

Same model and tool, with the CPU stop raised to 95 C. 512-token prompts, up to three repetitions, each setup run twice.

| Setup | Reading | Peak CPU | Average board power | Finished |
|---|---:|---:|---:|---|
| 8 threads, all cores | 52.0 tok/s (first repetition only) | 95.0 C | 32 W | No, stopped both times |
| 4 threads, X1C | not measured, below 47.1 tok/s | 95.0 C | 31 W | No, stopped both times |
| 4 threads, A78C | 20.8 to 23.3 tok/s | 60.5 C | 14 W | Yes, both times |

A 2048-token prompt on the four A78C cores read at 22.7 tok/s and peaked at 59.5 C.

Writing on the four A78C cores: 7.83 tok/s at 17.1 W, peak 55.5 C. The X1C cores wrote at 7.3 to 8.6 tok/s at 27 to 28 W in the earlier test.

- The A78C cores write about as fast as the X1C cores for about 40% less board power.
- All cores read about twice as fast as the A78C cores, but the X1C cores reach 95 C within seconds.
- Reading used about the same energy per token in both setups. The A78C setup saves energy only when writing.
- The hardware limiter signalled 174 more times, only in runs using the X1C cores. Linux's own slowdown never started.
- Power includes the desktop. The display was switched from the glasses to HDMI around the time of this test.

### Wrap-up, December 29, 2026

For a local model that can stay running beside the desktop, use the four A78C cores:

```bash
CPUS=0-3 ./run.sh 4b --runs 1
```

That setup wrote about as fast as the X1C cores, used less power, and stayed near 60 C. Reading is about half as fast as a short all-core burst. All-core reading reaches 95 C within seconds, and Linux does not slow the CPU before the 110 C shutdown.

The owner found the Q8B snappy during these tests, including at 100% CPU load. The X2L feels sluggish even with no load.

### A78C agent test, December 29, 2026

`CPUS=0-3 ./run.sh 4b --runs 1` ran from 11:53 AM to 12:06 PM ET. The server used 4 threads on CPUs 0-3. It passed 8/8, the same as the morning all-core round, and made the same tool calls on every task.

| | All cores, morning | A78C cores |
|---|---:|---:|
| Average per task | 55.8 s | 96.3 s |
| Reads | 45.3 tok/s | 20.2 tok/s |
| Generates | 6.5 tok/s | 6.8 tok/s |
| `long-log` | 221.9 s | 485.4 s |
| Peak CPU | about 82 C seen in btop | 63.5 C |
| Average board power | no log | 16.6 W |
| Whole-board energy | no log | about 3.6 Wh |

The power chip alarm and the hardware limiter counts did not change. The server peaked at 7.0 GB. The NPU is not ready to run a model. The issue reply was left for later.
