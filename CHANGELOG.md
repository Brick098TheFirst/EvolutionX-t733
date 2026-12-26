# Changelog

## Evolution X conversion — 2026-12-26 (no release published yet)

This repo, until today the build/OTA repo for the unofficial LineageOS 24.0
releases below, is converted to **Evolution X** (`cnb`, Android 17,
Evolution X 12.5) for the same tablet. No Evolution X ZIP has been published
yet: the first build still needs a full sync/build and on-device boot test
(see KNOWN_ISSUES.md). Everything needed to produce it is in place:

- **Base**: Evolution-X/manifest `cnb` (tracks `lineage-24.0` /
  `android-17.0.0_r1`), so the existing T733 trees build it unchanged in
  shape — `lineage_gts7fewifi.mk` inheriting
  `vendor/lineage/config/common_full_tablet_wifionly.mk` now resolves to
  vendor_evolution + vendor_gms. Lunch target:
  `lineage_gts7fewifi-cp2a-userdebug`, build with `m evolution`,
  `EVO_BUILD_TYPE=Unofficial`.
- **Evolver**: automatic from the EvoX manifest (`packages/apps/Evolver` +
  Settings fork). Device additions are only display gating/identification:
  Quick Tap off (no ColumbusService on a tablet), Settings maintainer
  overlay ("Maintained by Brick098TheFirst").
- **GApps built in, one variant**: `WITH_GMS=true` default takes
  `gms_full_tablet_wifionly.mk` (full Pixel set). The `microg`/`vanilla`
  split, their updater feeds and the microG upgrade report are removed;
  `WITH_GMS=false` remains an unpublished developer flag. Optional
  mini/pico GApps patch included in case the full set overflows the
  8,321,499,136-byte dynamic group.
- **Boot animation**: upstream's default (1080x360 @ 60fps strip, drawn
  centred at its own size) regenerated at the full 2560x1600 panel
  (`bootanimation/`, generator included) and selected via
  `TARGET_BOOTANIMATION`. AOKP/CyanogenMod/RR/Slim styles stay built in;
  larger styles remain downloadable in Evolver.
- **Opensung palm rejection bundled ROM-native** (PalmRejectionFix pinned
  `ff28efc...`, v2.7.0-dev): `opensungd` daemon as a vendor cc_binary run
  by init from `/data/vendor/opensung` with its own SELinux domain,
  manager priv-app as `android.uid.system` with direct state-dir IO,
  dark static pen-cursor overlay. No Magisk/root. See
  `docs/palm-rejection.md`. Host-verified: daemon logic tests pass
  (289 checks) on the patched source; idle/reload/control behaviour
  exercised on a host build.
- **Patches & pins**: `manifests/gts7fewifi-evolution.xml` (device/common/
  kernel/vendor-blob SHAs from the last LineageOS release's `lineage-24.0-ss`
  heads + PalmRejectionFix) and `patches/evolution-cnb-20261226/` (device
  tree, vendor/opensung x2, optional vendor/lineage mini-GApps), all
  verified to `git am` cleanly at their pins.
- **OTA**: single Evolution X feed `gts7fewifi.json` (`response[]` format,
  currently empty until the first release), `scripts/generate-ota-json.py`,
  CI checker rewritten for the EvoX format (size/MD5/SHA-256/metadata and,
  once added, release-cert signature). The predecessor builds' release
  cert was removed from the repo so nothing verifies against the old
  LineageOS keys; first EvoX release publishes its own.
- **Docs**: README/INSTALL rewritten (Format data from the old builds,
  no separate GApps flash, recovery/updates notes carried over),
  new FEATURES.md (every cnb feature, tablet gating), BUILDING.md
  (sync/patch/build/release), KNOWN_ISSUES.md (carried-over device
  issues + first-build checklist), `docs/palm-rejection.md`.

Carried over unchanged from the LineageOS builds below: the pinned
device/common/kernel/vendor trees (including the 2026-12-09 kernel,
touch, display, charging-control and audio fixes), the samloader
install method, and the "updates never replace recovery" limitation.

---

Predecessor builds: unofficial LineageOS 24.0 (Android 17) releases,
tags `24.0-YYYYMMDD`, monthly, in `microg` and `vanilla` variants
signed with the same keys. Their history is kept verbatim below.

## 24.0-20261209

Monthly release. Base: LineageOS 24.0 as of 2026-12-08, **Android security patch level 2026-12-01**, vendor patch
level 2025-06-01 (firmware T733XXS9DYF1). Installs over 24.0-20261126 through the Updater, data is kept (same keys,
same partition layout and encryption settings, checked by comparing both OTA packages).

### Highlights

- **Smoother UI with Android performance hints (ADPF)**: the kernel accepts `SCHED_FLAG_KEEP_PARAMS` (backport), the
  power HAL may set uclamp values, and HWUI and SurfaceFlinger send performance hints. Measured on this tablet:
  23 % fewer janky frames overall, 40 % fewer on the home screen, 18 % fewer when switching apps, same temperature
  and CPU time.
- **Apps no longer hang for 60 seconds at start** after Chrome's or WebView's native app zygote died: LineageOS
  `system/zygote` fix plus two framework fixes (stop waiting for a dead child zygote; isolated UID allocation without
  a crash, from Evolution X via crDroid).
- **Display wake with double-tap-to-wake**: the panel now gets a real hardware reset when the tablet wakes from the
  touch gesture mode (the touch driver released, and the display driver tracked, the shared panel reset line). Without
  it the panel could keep a bad state; on FocalTech tablets this showed as washed-out colors after turning the screen
  on. The FocalTech and Himax touch drivers and the display driver also got resume fixes (below).
- **microg**: microG 0.3.18.252432 and F-Droid 2.0.3. The F-Droid Privileged Extension is no longer included: F-Droid
  2.0 installs apps through the Android package installer. Allow F-Droid to install unknown apps once; apps that the
  extension installed ask for confirmation on their next update.

### Performance

- HWUI keeps its in-memory shader cache after `trimMemory` (AOSP change 4148115) instead of recompiling shaders.
- Faster notification shade (Compose `remember` in SystemUI, from crDroid).

### Fixes

- FocalTech touch: an incomplete display resume is retried (only the failed report transfer), a stale palm flag no
  longer blocks the next touch, invalid events and failed SPI reads are discarded.
- Himax touch: gesture wake resources are balanced, bus read errors reach the recovery path, resume is verified and
  retried, gesture setting changes during suspend are deferred.
- Display: a failed panel power-on rolls back cleanly. Wacom: the resume wake timeout uses milliseconds; incomplete
  pen packets are rejected.
- The speakers now use their factory calibration: the audio HAL was not allowed to write the values (SELinux label
  of the amplifier calibration nodes).
- Charging limit (Settings -> Battery -> Charging control) now holds the battery at the limit while the charger stays
  connected, instead of charging and discharging in cycles.
- Samsung's sensor service `factory.ssc` no longer crashes several times a day: the kernel no longer sends it a
  charging status message it does not handle.
- `/data` uses f2fs `fsync_mode=posix` instead of `nobarrier` (safer on sudden power loss).
- Taskbar stays visible when the navigation hint is disabled (LineageOS).
- Kernel: 33 fixes from LineageOS `android_kernel_qcom_sm8350` (November 2026), mostly security: af_unix, fuse-bpf,
  posix-cpu-timers, IPv4, tun, netfilter, tipc, crypto, QSEECOM, Adreno (kgsl), Wi-Fi (icnss2), UFS, rmnet and audio
  listen sessions. Two camera fixes do not apply to Samsung's camera driver and were left out.

### Features

- 30 media volume steps instead of 15.
- Optional three-finger swipe down gesture, e.g. for a screenshot (off by default; Settings -> System -> Buttons ->
  Multi-finger gestures).
- Letterboxed apps can be moved horizontally (double-tap), and the aspect ratio can be chosen per app
  (Settings -> Apps -> app -> Aspect ratio).

### Maintenance

- Kernel log buffer 4 MiB; periodic battery, thermal and amplifier log lines demoted to debug; TV tuner drivers
  disabled (no tuner in this tablet).
- Wi-Fi relies on early module loading; removed late WLAN probes, the RMNET boot fallback, duplicate audio module
  loading and a second sensor HAL configuration.
- The legacy recovery installer is no longer included: the update does not overwrite the recovery. The recovery of
  24.0-20261126 verifies this and later releases (same keys); a newer `recovery-<variant>.img` is attached for new
  installations.
- Recovery skips caching a sideload block if allocating its optional cache copy fails.
- **microg**: the build checks every downloaded microG and F-Droid APK against a pinned version, signing certificate
  and file hash.
- Changes to LineageOS projects without a fork (framework, recovery, build, lineage-sdk, LineageParts, partner_gms) are
  published as patches in [`patches/24.0-20261209/`](patches/24.0-20261209/); the pinned manifest names the commit
  they apply to.

## 24.0-20261126

Bug fix release. Base: LineageOS 24.0 as of 2026-11-26, Android security patch level 2026-11-01, vendor patch
level 2025-06-01. Installs over 24.0-20261125 through the Updater, data is kept.

- **Bluetooth file transfer works again** (OPP was disabled in the common tree; LineageOS fixed it upstream).
- Media volume on the lowest steps is no longer too loud (SoundBooster removed, as in LineageOS upstream).
- Super partition size set to the real size of this tablet (8325693440 bytes instead of the Galaxy A52s value).
  Prevents a future, larger OTA from failing halfway; no visible change now.
- The OTA zip now contains the release-signed `recovery.img`.
- Kernel: no longer writes a network statistics line to the kernel log every second.
- No longer declares pro audio support (`android.hardware.audio.pro`), which the stock firmware does not declare.
- Removed One UI-only init setup (freezer, cpusets) that nothing in LineageOS uses.

## 24.0-20261125 (first public release)

Base: LineageOS 24.0 as of 2026-11-13, Android security patch level 2026-11-01, vendor patch level 2025-06-01
(firmware T733XXS9DYF1, the last Samsung firmware for this model).

### Builds and signing

- Two variants from identical sources:
  - **microg**: microG and F-Droid preinstalled, signature spoofing for microG only.
  - **vanilla**: no Google or microG components; flash GApps yourself.
- Signed with private release keys.
- `ro.debuggable=0`, USB debugging needs authorization; `adb root` only via Developer options -> Rooted debugging.

### Changes

Device tree (`android_device_samsung_gts7fewifi`, based on the bring-up tree by Bush-cat):

- Fixed partition sizes (recovery, vendor_boot).
- Memory tuning for 4 GB RAM (Dalvik heap, lmkd, multi-gen LRU): fewer app reloads.
- Smoother scrolling (touch boost).
- Bluetooth: reported as tablet, phone profiles disabled.
- Security keys (e.g. YubiKey) work for passkeys in browsers.
- Privacy: hardware serial numbers hidden from apps.
- Wi-Fi: randomized MAC address on open networks.
- OTA updates through the LineageOS Updater.

Common tree (`android_device_samsung_sm7325-common`):

- Pending LineageOS changes for this tablet applied.
- zram increased to 75 % of RAM.

Kernel (`android_kernel_samsung_sm7325`, Linux 5.4):

- Updated to Linux 5.4.305.
- Updated Qualcomm drivers.
- Fixed Wi-Fi crash when switching the hotspot band.
- Fixed apps with tamper checks crashing at start (e.g. PayPal).
- Touchscreen: improved palm rejection.

Vendor files (private repository, built into the images):

- Dolby Atmos: steadier loudness for speech in the Smart and Voice profiles.
