# Power delivery and reboot investigation

_Observed December 22–23, 2026, with a sustained-load test added December 29. Cause of the original resets unresolved._

## Vendor specifications

[Radxa 65 W supply](https://radxa.com/products/accessories/power-pd-65w): fixed PDOs 5 V/3 A, 9 V/3 A, 15 V/3 A, 20 V/3.25 A. PPS 3.3–16 V/3 A and 3.3–21 V/1.5 A. Q8B has dedicated USB-C power and separate 12–20 V power header with external power button support.

65 W is adapter capability, not measured consumption. At 12 V, 65 W would require 5.42 A; header rating not established.

| Supply | Rating | Observation |
|---|---|---|
| Manhattan 180900 | 100 W | Unstable/unusable power connection; negotiation failure not isolated |
| Apple A1540 | 29 W (initially mistaken for 67 W) | Boots; two abrupt resets |
| Radxa USB-C | 30 W | Boots; sustained load not qualified |
| Anker PowerPort Atom PD 4 | 100 W | About 18 V at the board; stable through a 5-minute CPU soak (December 29) |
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

## Sustained CPU load (December 29, 2026)

Anker 100 W supply over USB-C, with the board as its only load. Workload: 100-run [Oktin soak](05-llm-inference.md), about 5 minutes. Logged every 2 seconds with [`tools/q8b-watch.sh`](../tools/q8b-watch.sh), which started partway through, so the figures cover roughly the last 90 seconds of load plus the return to idle.

| Measurement | Idle (desktop running) | Under load |
|---|---:|---:|
| System power | about 8.3 W | 24.0 W average, 32.1 W peak |
| Adapter voltage | 18.39 V | 18.04 V |
| Lowest system rail | | 8.589 V |
| Hottest sensor | | 68–71 °C |

- No crash or reset, and no sign of thermal throttling in that window.
- The adapter voltage fell about 0.35 V for an estimated 0.9 A increase, or roughly 0.4 Ω across cable, connectors and board input. This is an estimate: input current was derived from system power, not measured.
- By contrast, every attempt on supplies limited to 12 V crashed under load. Higher current at 12 V makes the same resistance cost more, which fits, but the cause is not proven.
- The board is rated for 20 V but this setup settles at about 18 V. The cable was one suspect.
- December 29 evening: a 240 W Anker USB-C cable was fitted and the adapter reading was still about 18 V. The cable is therefore unlikely to be the reason for that reading.
- The Anker PowerPort Atom PD 4 advertises 5 V, 9 V, 15 V and 20 V, including 20 V at 5 A. USB PD has no 18 V fixed profile. The `adp12v` sensor name and the earlier notes already mark this reading as unverified against the real PD contract.
- December 29, 10:12 PM ET: an inline Makerfire USB-C meter between the supply and the board read 19.57 to 19.60 V, changing by a few hundredths of a volt from second to second. The meter model was not recorded yet. The supply is delivering about 20 V. The board's `adp12v` reading of about 18 V is low by roughly 1.6 V.

The hwmon sensors give the same kind of data already scaled. Match them by `name`, since `hwmonN` numbering can change between boots:

| hwmon `name` | File | Meaning |
|---|---|---|
| `system_power` | `in0_input`, `curr1_input`, `power1_input` | System mV, mA, µW |
| `adp12v_hwmon` | `in1_input` | Adapter mV |

## Next steps

- Repeat the soak with the 240 W-rated cable and the inline meter. Record meter voltage, current and watts under load, and compare them with the board's `adp12v` reading.
- Qualify official 65 W supply and known 5 A e-marked cable.
- Measure negotiated voltage, current and power. Idle meter voltage is about 19.6 V; load current and watts are still unrecorded.
- Verify persistent journal and monitor sudo dmesg -wT remotely.
- Compare Bambu software rendering (flatpak run --env=LIBGL_ALWAYS_SOFTWARE=1 com.bambulab.BambuStudio) with default rendering.
- Compare vendor and edge images under equivalent power/load.
- Measure idle, video, CPU, GPU and combined peak consumption.

Avoid deliberate reset reproduction with undersized supplies; abrupt resets can corrupt data.

## Bambu Studio launch, December 29, 2026

After the power problems were fixed, Bambu Studio 2.9.2.65 still never showed a window. A captured launch exited in under a second with:

```text
GLib-GObject-CRITICAL: invalid (NULL) pointer instance
GLib-GObject-CRITICAL: g_signal_handlers_disconnect_matched
```

Software rendering failed the same way. `~/.var/app/com.bambulab.BambuStudio/config/BambuStudio/BambuStudio.conf` was empty. After that file was moved aside, the setup wizard opened. The app then wrote a new config. The earlier reboot on first launch is still unexplained.

## Load test with the inline meter, December 29, 2026

All 8 cores, Qwen3.5-4B, 2048-token prompt. The run started at 10:21:54 PM ET and was stopped at 10:22:27 PM ET when a CPU sensor reached 95 C. Inline meter readings observed by the owner, in the order seen. Readings outside this set were outside the test period. These are snapshots, not a continuous log, so the highest sample may have been missed.

| Meter voltage | Meter current | Calculated power |
|---:|---:|---:|
| 19.61 V | 0.256 A | 5.0 W |
| 19.44 V | 1.694 A | 32.9 W |
| 19.43 V | 1.831 A | 35.6 W |
| 19.42 V | 1.544 A | 30.0 W |
| 19.56 V | 0.344 A | 6.7 W |

The meter stayed between 19.42 V and 19.61 V. From the lowest-current sample to the highest-current sample, voltage fell 0.19 V while current rose 1.58 A, about 0.12 ohm. The board's `adp12v` sensor read 18.52 V at idle and 18.00 V under load, about 1.1 to 1.4 V below the meter. The board's `system_power` peak was 43.8 W, higher than the highest meter sample of 35.6 W. Those two power figures are not the same measurement, and the meter samples may have missed the peak.

| Board sensor | Idle before | During load | Idle after |
|---|---:|---:|---:|
| Adapter voltage (`adp12v`) | 18.52 V | sagged to 18.00 V | 18.47 V |
| System power | | peak 43.8 W | |
| Hottest CPU | | 95.0 C | |

The same evening, before this load, the inline meter read 19.57 to 19.60 V. The board sensor remains about 1 V below a real 20 V class reading.

## Why the kernel reports about 18 V, December 29, 2026

Read at 10:34 PM ET, idle, about 6.0 W. The inline meter was not read again at the same moment.

- `adp12v_hwmon` `in1_input` was 18504, which is 18.504 V.
- The matching IIO channel `voltage-divider-adp12v` reported raw 1542 and scale 12. 1542 x 12 = 18504, so the hwmon value is just that product.
- The live device tree sets `full-ohms = <120000>` and `output-ohms = <10000>`, a ratio of 12. The ADC channel is `adp12v_det`, with pre-scaling 1/1.

The kernel arithmetic is consistent. The displayed voltage is low because the device tree multiplies by 12. Using the earlier meter reading of about 19.6 V and this ADC reading, the implied ratio is about 12.7, not 12.0.

The upstream device-tree patch comments that R470 is 110K in series with R471 at 10K. The published schematic v1.30 lists R470 as 200K 1% and R471 as 10K 1%, and lists a separate R412 as 110K 1%. The schematic text extract does not by itself prove those resistors are the divider. Applying 21x to the current ADC reading would give about 32 V, which this input cannot be. The resistor values on this board are therefore still unconfirmed. The practical result is unchanged: the meter showed about 20 V, and the kernel reading is a scale error.
