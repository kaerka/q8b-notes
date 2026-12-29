# OS, boot, wireless and graphics

_Observed December 22–23, 2026._

## OS images evaluated

| Image | Kernel / storage | Result |
|---|---|---|
| Armbian 26.11.3 Trixie vendor minimal | 7.0.11, microSD | Imaging succeeded; first boot attempt failed |
| Armbian 26.11.3 Forky edge Hyprland-crypt | 7.3.6, later 7.3.10, 500 GB NVMe | Native NVMe boot, HDMI, UEFI and accelerated graphics working |
| Armbian 26.11.3 Resolute vendor Cinnamon-UFS | 7.0.11, 128 GB UFS | Native UFS boot, Cinnamon and AX210 working |

UEFI boot order configurable. NVMe and UFS installations are independently bootable. UFS imaging of 9.24 GB completed in 35.25 seconds including flush (~262 MB/s); not a standardized storage benchmark.

```bash
# Verify target and unmount its partitions before destructive imaging.
lsblk -o NAME,SIZE,MODEL,FSTYPE,MOUNTPOINTS
xz -dc Armbian_26.11.3_Radxa-dragon-q8b_resolute_vendor_7.0.11_cinnamon-ufs_desktop.img.xz | sudo dd of=/dev/sda bs=16M status=progress conv=fsync
```

## Kernel and Wi-Fi

| Capability | Edge 7.3.x | Vendor 7.0.11 |
|---|---|---|
| Intel wireless | CONFIG_WLAN_VENDOR_INTEL not enabled | CONFIG_WLAN_VENDOR_INTEL=y, CONFIG_IWLWIFI=m, CONFIG_IWLMVM=m |
| AX210 | PCIe and Bluetooth visible, no wireless driver | Working, 5 GHz association |
| MT7612U | mt76x2u absent | mt76x2u absent |
| RTL8188CUS recovery adapter | Working | Backup |
| DRM MSM, KVM, NVMe, UFS, ARM SMMU | Enabled | Enabled |

Vendor firmware: ty-a0-gf-a0-89.ucode (89.4d42c933.0), interface wlP6p1s0. Recheck kernel configurations after updates. Missing drivers do not establish hardware incompatibility.

## Graphics and desktop

- Freedreno FD690, accelerated OpenGL 4.6 / ES 3.2.
- Turnip Vulkan device API 1.3.354; llvmpipe software device also present. Loader API is not device API.
- Hyprland functional; KDE Plasma installed with kde-plasma-desktop. SDDM Omarchy theme forced Hyprland/UWSM selection; local /etc/sddm.conf.d/zzz-local-theme.conf selecting plasma-chili allowed Plasma Wayland selection.
- Cinnamon on vendor UFS image; 1920 × 1080 and 5120 × 1440 tested.

## USB-C display output (December 29, 2026)

RayNeo display glasses worked when plugged directly into the Q8B's USB-C DisplayPort Alt Mode port. Browser use (Cursor on the web) and YouTube playback both worked well. The owner's other SBCs had all failed this test.

| Item | Result |
|---|---|
| OS / kernel | Armbian 26.11.3 Resolute, 7.0.11-vendor-sc8280xp |
| Connector | `card1-DP-1`, first listed mode 1920x1080 |
| Audio | Working |
| Only display | Works with HDMI disconnected, full desktop on the glasses |

Comfort: the edges of the screen are hard to look at, and apps that put new text at the bottom (terminals, chat) keep the eyes there. Keeping windows away from the edges should help; not tested yet.

They are slightly uncomfortable to wear for long periods, so the owner went back to an HDMI display afterwards. They suit short or mobile sessions better than all-day use.

The Cursor desktop app in dark mode was far easier to read on the glasses than Cursor in the browser.

Not recorded yet: glasses model, refresh rate and power draw.

## Encryption

Edge LUKS2 root uses /etc/rootfs.key referenced by crypttab; initramfs contains cryptroot/keyfiles/armbian-root.key and boot partition is unencrypted. PBKDF2 keyslot observed. Offline confidentiality is not established. Secure Boot, TPM and encryption are distinct; test recovery before changing keys.

## Logging

Armbian ramlog mounted /var/log on zram; /var/log.hdd disk-backed; /var/log/journal symlink to disk-backed journal. Persistent journald enabled during reset investigation. Verify with journalctl --list-boots and findmnt -T /var/log/journal. Traditional logs may still be RAM buffered.
