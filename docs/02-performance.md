# Performance observations

_Observed December 22, 2026. Informal tests, not standardized benchmarks._

## SHA-256

Same 1,799,301,920-byte compressed image, matching SHA-256:
68d8132621a1240906de7c5f3810c1a116b636dbb2ac95a0d3d5eddb75bdff04

| Machine | Elapsed | OpenSSL |
|---|---:|---|
| Rock5 ITX (RK3588) | 8.384 s | 3.0.20 |
| Q8B (SC8280XP) | 1.349 s | 3.6.5 |

Storage/cache and software differ; not an isolated CPU comparison. OpenSSL speed -elapsed -evp sha256: 16 KB blocks ~1.454 vs 1.880 GB/s; 16-byte blocks ~49.4 vs 104.5 MB/s.

## Wi-Fi

AX210 5 GHz, 80 MHz, two spatial streams, HE-MCS11, ~-41 dBm; PHY RX 1200.9 / TX 1134.2 Mbps.

| Test | Throughput |
|---|---:|
| Wired host → Q8B | 856 Mbps receiver |
| Q8B → wireless RK3588 | 261 Mbps |
| Wireless RK3588 → Q8B | 222 Mbps |
| Wireless RK3588 → wired host, iperf3 -P 4 | 711 Mbps receiver |

Shared airtime and differing endpoints limit interpretation.

## Video

| Workload | Drops / result | CPU | Temperature |
|---|---|---|---|
| 1080p60 | ~24 / 7500 | 16–18% | 34–35°C |
| 4K | 3 / 5594 | 49–56% | 39–43°C |
| 4K on 5120 × 1440 desktop | Smooth with more drops; reboot during screenshot | 40–50% | 54–55°C |

Brave media-internals confirmed software VP9 decoding (VpxVideoDecoder, kIsPlatformVideoDecoder=false, 3840 × 2160 for 4K). GPU acceleration of compositing, rasterization, WebGL and WebGPU does not establish hardware video decoding.

## Hardware decode tests (pending)

[Radxa mpv guide](https://docs.radxa.com/en/dragon/q8b/system-config/mpv)

```bash
sudo apt install mpv v4l-utils ffmpeg
v4l2-ctl --list-devices
mpv --hwdec=help
ffmpeg -decoders | grep -E 'v4l2|qcom'
mpv --no-config --hwdec=no video.mp4
mpv --no-config --hwdec=v4l2m2m-copy video.mp4
```

Run hardware comparison only if installed mpv supports the decoder. Confirm actual decoder selection, codec, CPU, drops and power. Browser integration is separate.
