# Evolution X for the Galaxy Tab S7 FE Wi-Fi (gts7fewifi)

Unofficial **Evolution X** (Android 17, `cnb` branch, Evolution X 12.5)
builds for the **Samsung Galaxy Tab S7 FE Wi-Fi, SM-T733** only (not for
the LTE/5G models). One build: **GApps built in**, the **Evolver**
customisation hub, Evolution X boot animation, and
[**Opensung** palm rejection](docs/palm-rejection.md) bundled
ROM-native. Built on the same T733 device trees as the predecessor
LineageOS 24.0 builds for this tablet (see the history in
CHANGELOG.md).

This is an unofficial build. It is not made, endorsed or supported by
the Evolution X project. Flash at your own risk; the bootloader unlock
trips Knox anyway.

## Highlights

- **Evolver** — Evolution X's settings hub (Monet colours, 30+ fonts,
  icon packs/shapes, status bar / QS / lockscreen / notification /
  power-menu customisation, boot-animation styles, spoofing options,
  and the rest of the `cnb` feature set). See [FEATURES.md](FEATURES.md)
  for the full tablet-by-tablet breakdown, including what is
  deliberately off (Quick Tap, fingerprint/UDFPS — no such hardware).
- **GApps built in** — full Pixel set from `vendor/gms`
  (`WITH_GMS=true` by default): Play Store, GmsCore, Chrome,
  Google apps & services, Pixel Launcher, Gboard, Photos, Pixel wallpapers
  and clocks. **Do not flash a GApps package on top.**
- **Boot animation** — tablet-sized Evolution X animation at the full
  2560×1600 panel (regenerated from upstream's 1080×360 phone strip),
  plus AOKP/CyanogenMod/Resurrection Remix/Slim built in and more
  styles selectable in Evolver → Animations → Boot animation.
- **Opensung palm rejection bundled** — finger touch blocked while an
  S Pen hovers, pen-only hover menu, pen-button actions, QS tile,
  pen hover cursor. No Magisk, no root. ([docs/palm-rejection.md](docs/palm-rejection.md))
- **Face unlock** (camera), background blur, GameSpace, LMOFreeform
  freeform windows + sidebar, app cloning, per-app volume — the rest
  of Evolution X `cnb` as upstream ships it.

There is **one variant** (GApps). The old LineageOS-era `microg` and
`vanilla` variants are gone; a no-GApps build exists only as the
`WITH_GMS=false` developer flag in [BUILDING.md](BUILDING.md) and is
not published.

## Downloads

On this repo's [Releases page](https://github.com/Brick098TheFirst/EvolutionX-t733/releases).
Each release (tag `<evo>-<YYYYMMDD>`, e.g. `12.5-20261226`) contains:
`EvolutionX-17.0-<YYYYMMDD>-gts7fewifi-12.5-Unofficial.zip`,
`recovery.img`, `vbmeta.img`, `boot.img`, `dtbo.img`, `vendor_boot.img`
and `SHA256SUMS.txt`.

> **No release has been published yet.** This repo was converted from
> the LineageOS build repo on 2026-12-26; the first Evolution X build
> is pending its first on-device boot test. The updater feed
> (`gts7fewifi.json`) is intentionally empty until then.

### Verify the download

```
sha256sum -c SHA256SUMS.txt                                     # Linux/macOS
Get-FileHash .\EvolutionX-*.zip -Algorithm SHA256               # Windows PowerShell
```

Signing-key fingerprints: **to be published with the first release**
(the predecessor builds' LineageOS keys from the old README live in
git history only — Evolution X builds here are signed with this
project's own release keys, `EVO_BUILD_TYPE=Unofficial`). CI verifies
OTA signatures against `.github/releasekey.x509.pem` once the first
release adds it.

## Documentation

- [INSTALL.md](INSTALL.md) — first install, switching from the old
  LineageOS builds (Format data required), updates, Magisk note
- [FEATURES.md](FEATURES.md) — every Evolution X feature, tablet gating
- [BUILDING.md](BUILDING.md) — sync, patch, build, release/OTA process
- [CHANGELOG.md](CHANGELOG.md) — this conversion + predecessor history
- [KNOWN_ISSUES.md](KNOWN_ISSUES.md) — open issues & bring-up risks
- [docs/palm-rejection.md](docs/palm-rejection.md) — Opensung bundling

## Sources

Evolution X itself comes from [Evolution-X/manifest](https://github.com/Evolution-X/manifest)
branch `cnb` (Android 17, tracks `lineage-24.0` /
`android-17.0.0_r1`). This repo pins only what differs — device,
common, kernel, vendor blobs and PalmRejectionFix — in
[`manifests/gts7fewifi-evolution.xml`](manifests/gts7fewifi-evolution.xml),
and carries the ROM-side changes as patches in
[`patches/evolution-cnb-20261226/`](patches/evolution-cnb-20261226/README.md)
(device tree, `vendor/opensung`, one optional vendor/lineage patch).

| Part | Repository |
|---|---|
| Device tree | https://github.com/Sujant-h/android_device_samsung_gts7fewifi (`lineage-24.0-ss`, pinned) |
| Common tree | https://github.com/Sujant-h/android_device_samsung_sm7325-common (+ open LineageOS Gerrit changes, topic `T733-bringup`) |
| Kernel (GPL source) | https://github.com/Sujant-h/android_kernel_samsung_sm7325 |
| Common vendor blobs | https://github.com/Sujant-h/proprietary_vendor_samsung_sm7325-common |
| Opensung / PalmRejectionFix | https://github.com/Brick098TheFirst/PalmRejectionFix (pinned `ff28efc…`, v2.7.0-dev) |

The device-specific Samsung blobs (`vendor/samsung/gts7fewifi`) are
not published separately; extract them from a tablet on
`T733XXS9DYF1` with `extract-files.py` (see BUILDING.md). The
`cnb` product name stays `lineage_gts7fewifi`, so the existing trees
build Evolution X by inheriting `vendor/lineage/config/common_full_tablet_wifionly.mk`
— under Evolution X that file *is* vendor_evolution with GApps on.

## Development

The LineageOS→Evolution X conversion (docs, patches, boot animation,
Opensung ROM integration, OTA tooling) was produced with an AI coding
assistant and host-validated (patches apply at their pins; daemon
logic tests pass; OTA checker tested on a synthetic package). It has
**not** yet been through a full device build/boot — that is the first
release's job, with SELinux-denial and on-device checks listed in
KNOWN_ISSUES.md. The underlying device trees and upstream Evolution
X/LineageOS code were reviewed, built and tested on an SM-T733 by
their authors (see Credits).

## Credits

- **The Evolution X team** (Joey Huab and contributors): Evolution X,
  the Evolver, vendor_evolution/gms/pixel-style.
- **Bush-cat**: the gts7fewifi bring-up (device tree, vendor blobs,
  kernel drivers from T733XXS9DYF1).
- **Sujant-h**: the T733 LineageOS 24.0 device/common/kernel trees
  this build rebases on, and the predecessor builds in this repo's
  history.
- **Simon1511**: LineageOS maintainer of the sm7325 platform (common
  device tree, kernel, vendor), including the kernel fix that makes
  PayPal start again.
- **Rocky7842** and **J0SH1x**: kernel changes for charging control
  and the flip cover.
- **The LineageOS team** and **OpenELA**: the base Evolution X `cnb`
  tracks.
- **Brick098TheFirst**: [PalmRejectionFix / Opensung](https://github.com/Brick098TheFirst/PalmRejectionFix),
  bundled here ROM-native; **Kruger0/SPenCursorOverlay** (MIT) for the
  pen-cursor overlays Opensung vendors.

## Disclaimer

Unofficial build, not supported by Evolution X or LineageOS. You
flash it at your own risk; your warranty is void anyway once the
bootloader is unlocked (Knox is tripped).
