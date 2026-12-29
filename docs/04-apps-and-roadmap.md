# Applications, accelerators and Chimera integration

_Initial evaluation December 22–23, 2026._

| Application | Status |
|---|---|
| KDE Plasma / Cinnamon | Tested |
| Brave / Chromium | Tested; software video decoding |
| Kitty | Installed, preferred over Terminator |
| Bazaar | Native aarch64 Flatpak installed |
| Bambu Studio | Flatpak 2.9.2.65. December 29: empty config caused an immediate exit; setup wizard opened after that file was moved aside |
| ChatGPT | Browser working |
| FreeCAD, Solidcraft, PrusaSlicer | Actual project tests pending |
| Cursor desktop | Working and signed in (December 29, 2026). Native arm64 `.deb`, 3.36.4 at install, on Armbian Resolute with kernel 7.0.11 |
| VS Code, KiCad, containers | Pending |
| Fusion 360 | No native Linux ARM64 expectation |

The Cursor `.deb` adds its own apt repository. Do not also add the repository by hand from the online instructions: the two entries use different key paths, and apt then stops with a `Conflicting values set for option Signed-By` error.

## Accelerators

Adreno 690: potential Vulkan/OAS development target; compute workloads not benchmarked. Qualcomm video engine: V4L2 M2M mpv path documented, Armbian support pending. Qualcomm Hexagon NPU: [vendor development documentation](https://docs.radxa.com/en/dragon/q8b/app-dev/npu-dev); ONNX Runtime/QNN and inference experiments deferred until stable power. Hailo-8 M.2 owned but not installed; PCIe integration and comparative inference efficiency pending.

## Chimera

| Board | Architecture | Candidate role |
|---|---|---|
| Dragon Q8B (16 GB) | ARM64 | Primary workstation, ARM development and inference |
| X2L (8 GB) | x86_64 | Compatibility and architecture-specific workloads |
| VisionFive 2 | RISC-V | Portability and development |

Q8B interactive performance suggests reversing original X2L-primary architecture, subject to stability and app qualification.

## Power architecture

Design around recommended 20 V/3.25 A external PD capability for qualification. Separate 12–20 V header allows alternative regulated DC input subject to verified ratings. Evaluate X-UPS1 and XUPS2 against measured peaks, converter ratings and safe battery discharge. Independent board switching could reduce idle consumption. Include storage, Hailo, fans, peripherals and conversion losses. No UPS qualified yet.

## Test backlog

- [ ] Official 65 W supply and cable qualification
- [ ] PD and transient power measurements
- [ ] 5K desktop and Bambu stability
- [ ] Vendor vs edge driver comparison
- [ ] Hardware 4K video decode
- [ ] Representative CAD and slicer projects
- [ ] Idle and workload power characterization (CPU load and desktop idle done December 29; GPU and combined load pending)
- [ ] LUKS key handling and secure boot audit
- [x] CPU LLM inference baseline ([results](05-llm-inference.md))
- [x] Local agent test with a 4B model: 8/8 passed ([results](../tools/agent-test/README.md#q8b-results))
- [x] Tune llama.cpp thread count: 4 A78C threads stay cool; all-core reading hits 95 C ([results](05-llm-inference.md#reading-speed-and-the-cool-setup-december-29-2026))
- [x] Full agent test on `CPUS=0-3`: 8/8 passed, peak 63.5 C ([results](../tools/agent-test/README.md#q8b-results))
- [ ] NPU inference and efficiency
- [ ] Hailo-8 PCIe integration
- [ ] Battery and UPS qualification
