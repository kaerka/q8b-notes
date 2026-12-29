# Radxa Dragon Q8B — Engineering Notes

Hands-on setup, benchmarking, compatibility and power-debug notes for the **Radxa Dragon Q8B (16 GB)**, collected from December 22, 2026 as part of Project Chimera.

These are experimental observations, not a validated hardware qualification report. Observations and hypotheses are distinguished throughout.

## Hardware and status

| Component | Configuration / result |
|---|---|
| CPU | Qualcomm SC8280XP, 4 Cortex-A78C and 4 Cortex-X1C cores |
| GPU | Adreno 690, Freedreno OpenGL 4.6 and Turnip Vulkan 1.3 |
| Storage | WD Black SN750 500 GB NVMe and 128 GB UFS; native boot verified on both |
| Wireless | Intel AX210 working on vendor kernel; driver missing on tested edge kernel |
| Desktop | KDE Plasma and Cinnamon; 1080p and 5120 × 1440 tested |
| USB-C display | RayNeo glasses working over DisplayPort Alt Mode, with audio, as the only display |
| Video | Smooth 4K VP9 software decoding; dedicated decoder pending |
| Power | Stable through a 5-minute CPU soak on an Anker 100 W PD supply at about 18 V (24 W average, 32.1 W peak); official 65 W qualification pending |
| Local LLM | Qwen2.5-1.5B q4 at about 24 tok/s on CPU. Qwen3.5-4B agent test passed 8/8. Four A78C cores passed the same agent test at 8/8, stayed at 63.5 C, and averaged 16.6 W. All-core reading reaches 95 C. |
| Bambu Studio | Flatpak 2.9.2.65. First launch rebooted the board on December 22. Later launches exited at once because `BambuStudio.conf` was empty. Moving that file aside let the setup wizard open on December 29. |
| NPU / Hailo-8 | Pending |

The Q8B is a candidate primary ARM64 workstation in Chimera, alongside the x86_64 Radxa X2L and RISC-V VisionFive 2. The revised host assignment depends on power stability and application compatibility.

## Notes index

- [OS images, boot, drivers and graphics](docs/01-os-boot-drivers.md)
- [Measured performance and video playback](docs/02-performance.md)
- [Power supplies, measurements and reboot investigation](docs/03-power-and-stability.md)
- [Applications, NPU, Chimera integration and test backlog](docs/04-apps-and-roadmap.md)
- [Local LLM inference on CPU](docs/05-llm-inference.md)
- [`tools/q8b-watch.sh`](tools/q8b-watch.sh): power, temperature and clock logger
- [`tools/agent-test`](tools/agent-test/README.md): tool-calling test for local models

## Vendor documentation

- [Q8B documentation](https://docs.radxa.com/en/dragon/q8b/)
- [Radxa 65 W USB-PD adapter](https://radxa.com/products/accessories/power-pd-65w)
- [Hardware video decoding](https://docs.radxa.com/en/dragon/q8b/system-config/mpv)
- [NPU development](https://docs.radxa.com/en/dragon/q8b/app-dev/npu-dev)

For new tests, record date, OS/kernel, supply and cable, workload, exact commands, observed behavior and reproducibility. Redact private network identifiers, serials and credentials before publishing logs.
