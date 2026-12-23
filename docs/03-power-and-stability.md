# Power delivery and reboot investigation

_Observed December 22–23, 2026. Cause of resets unresolved._

## Vendor specifications

[Radxa 65 W supply](https://radxa.com/products/accessories/power-pd-65w): fixed PDOs 5 V/3 A, 9 V/3 A, 15 V/3 A, 20 V/3.25 A. PPS 3.3–16 V/3 A and 3.3–21 V/1.5 A. Q8B has dedicated USB-C power and separate 12–20 V power header with external power button support.

65 W is adapter capability, not measured consumption. At 12 V, 65 W would require 5.42 A; header rating not established.

| Supply | Rating | Observation |
|---|---|---|
| Manhattan 180900 | 100 W | Unstable/unusable power connection; negotiation failure not isolated |
| Apple A1540 | 29 W (initially mistaken for 67 W) | Boots; two abrupt resets |
| Radxa USB-C | 30 W | Boots; sustained load not qualified |
| Recommended Radxa | 65 W | Pending |

Paracable USB-C cable rating and e-marker unverified.

## Resets

1. 5120 × 1440 desktop with high-resolution video, during screenshot attempt; CPU 40–50%, 54–55°C.
2. Immediate reboot on Bambu Studio launch after successful native aarch64 Flatpak installation.
3. Persistent journal: installation completed 18:51:23; locale service deactivated 18:51:30; no retained panic, shutdown, OOM or GPU fault.
4. Qualcomm audio timeout and GCC/GPU clock-controller sync_state timeouts were boot-time messages, not captured crash causes.
5. pstore directories empty; zsh history corrupted and subsequently repaired.

Power limitation is plausible, but GPU, firmware and kernel causes remain possible.

## ADC observations

| Supply | Raw | Scale | Calculated |
|---|---:|---:|---:|
| Apple A1540 | 1129 | 12 | 13.548 V |
| Radxa 30 W | 918 | 12 | 11.016 V |

IIO names adp12v_det and voltage-divider-adp12v. Measurement point, calibration and actual PD contract unverified. Both Linux-visible Type-C ports reported sink/device, default operation mode, PD 3.0 and Type-C 1.3; no cable identity exposed. UCSI power supply values zero. Dedicated input may be managed independently.

```bash
# Verify IIO device ordering first.
while true; do
  raw=$(cat /sys/bus/iio/devices/iio:device1/in_voltage0_raw)
  printf '%s %s mV\n' "$(date '+%H:%M:%S.%3N')" "$((raw * 12))"
  sleep 0.1
done
```

Userspace polling misses short transients. Use remote SSH capture, external PD meter and ideally oscilloscope.

## Next steps

- Qualify official 65 W supply and known 5 A e-marked cable.
- Measure negotiated voltage, current and power.
- Verify persistent journal and monitor sudo dmesg -wT remotely.
- Compare Bambu software rendering (flatpak run --env=LIBGL_ALWAYS_SOFTWARE=1 com.bambulab.BambuStudio) with default rendering.
- Compare vendor and edge images under equivalent power/load.
- Measure idle, video, CPU, GPU and combined peak consumption.

Avoid deliberate reset reproduction with undersized supplies; abrupt resets can corrupt data.
