# Installation

Applies to the Galaxy Tab S7 FE **Wi-Fi** (SM-T733, `gts7fewifi`) only.
The flashing method (Download mode, samloader-rs, recovery sideload) is
the same one the predecessor LineageOS builds used; there is still no
official wiki page for this tablet, so the steps follow the official
guide for the Galaxy A52s 5G (`a52sxq`, same SoC, same method):
https://wiki.lineageos.org/devices/a52sxq/install/

You need: a PC with [samloader-rs](https://github.com/topjohnwu/samloader-rs/releases/latest)
and [Android platform tools](https://developer.android.com/tools/releases/platform-tools)
(adb), a USB cable, battery above 50 %. **Back up your data.** First
installation, and switching from the old LineageOS/microG builds,
needs **Format data**, which erases internal storage.

**GApps are built in. Do not flash a GApps package** (no MindTheGapps,
no NikGApps) before or after this ROM, and do not flash a separate
Opensung/PalmRejectionFix Magisk module — both break the bundled
setup (see below).

Files of a release (verify first, see README.md):

| File | Used for |
|---|---|
| `EvolutionX-17.0-<date>-gts7fewifi-12.5-Unofficial.zip` | the system, installed with `adb sideload` |
| `recovery.img` | Evolution X recovery of the same release, flashed with samloader-rs |
| `vbmeta.img` | disables verified boot (first installation only) |
| `boot.img`, `dtbo.img`, `vendor_boot.img` | not needed for installation (inside the ZIP); `boot.img` is for Magisk |

## 0. Firmware

The ZIP needs Android 13 firmware or newer and refuses to install
otherwise. The last Samsung firmware for the SM-T733 is
**T733XXS9DYF1**; update the stock system to it before you start.

## 1. First installation (stock, or switching ROM)

Switching from the predecessor LineageOS builds (microG or vanilla)
counts as a first installation: different ROM, different signing
keys, **Format data required**.

1. Unlock the bootloader and flash `vbmeta.img` exactly as in the
   a52sxq guide, section "Pre-Install Instructions" (OEM unlock,
   "Device unlock mode" in Download mode, then
   `samloader flash --partition VBMETA vbmeta.img`, factory reset).
   This erases all data. (Skip if you already run an unlocked-bootloader
   custom ROM with verified boot disabled and go to step 2 — but do not
   skip the Format data in step 4.)
2. Flash this release's recovery in Download mode (Volume Up +
   Volume Down, then connect USB):
   `samloader flash --partition RECOVERY recovery.img --no-reboot`
3. Boot into recovery **right away**: hold Volume Down + Power for
   8–10 s until the screen turns black, release immediately, then hold
   Volume Up + Power with the USB cable connected. Otherwise the stock
   system replaces the recovery again. (Coming from the old builds'
   recovery: flashing the new recovery first is still required — the
   ZIP does not replace it. Check the version line in recovery.)
4. **If your previous system had a flashed GApps package** (old
   `vanilla` build + MindTheGapps etc.): its `addon.d` script
   (`30-gapps.sh` for MindTheGapps) lives on the old *system*
   partition and the recovery runs `addon.d` scripts during ZIP
   installation, which would copy the old Google apps next to the
   built-in ones. Remove it first (recovery → Advanced → Enable ADB):
   ```sh
   adb root; adb shell
   mkdir -p /tmp/ps && mount -o rw -t ext4 /dev/block/mapper/system /tmp/ps
   rm /tmp/ps/system/addon.d/30-gapps.sh   # list the dir first; only 50-lineage.sh may remain
   umount /tmp/ps
   ```
   Same applies if you previously flashed the Opensung Magisk module
   on the old build: it lives in `/data/adb` on the data partition and
   disappears with Format data — but do not reflash it afterwards
   (palm rejection is already in this ROM, see
   [docs/palm-rejection.md](docs/palm-rejection.md)).
5. In recovery: **Factory reset → Format data / factory reset**.
6. **Apply update → Apply from ADB**, on the PC:
   `adb -d sideload EvolutionX-17.0-<date>-gts7fewifi-12.5-Unofficial.zip`
   (stopping at 47 % userdebug / 97 % user with "failed to read
   command" is normal).
7. Reboot system now. First boot can take up to 15 minutes (GApps +
   dexpreopt).

## 2. Updates between Evolution X releases of this build

Same keys, same single GApps variant, data stays:

- **On the tablet**: Settings → System → Updater (org.evolution.updater,
  fed by `gts7fewifi.json` in this repo) → check, download, install.
  The tablet reboots into recovery and installs the ZIP.
- **From a PC**: recovery → Apply update → Apply from ADB → sideload.

Updates do **not** update the recovery, and any "update recovery"
option has no effect (device limitation, see KNOWN_ISSUES.md). Flash
a new `recovery.img` by hand only when release notes say so or when
moving Android versions — and before an Android-version jump, read
the notes: a clean flash is usually required there.

## 3. After the first boot

- **Google setup**: sign in as usual (Play Store, Chrome, Photos etc.
  are preinstalled). Do *not* install a second Play services/GApps.
- **Evolver tour**: Settings → Evolver (top of Settings) holds Monet
  colours, fonts, icon packs, status-bar/QS/lockscreen tweaks, boot
  animation styles (Evolver → Animations → Boot animation), spoofing
  and Play Integrity options. Face unlock: Settings → Security →
  Face unlock (camera-only; convenience only, no liveness).
- **Palm rejection**: already on. Hover the S Pen, rest your palm —
  fingers should be blocked; the pen-only floating menu appears at
  the right edge. Open the **Opensung** app (or the “Palm rejection”
  QS tile) to configure menu/buttons/exceptions, and use its Draw
  test to verify zero finger leaks. Log:
  `/data/vendor/opensung/opensungd.log`, status:
  `/data/vendor/opensung/status`.
- USB debugging stays off unless you enable it in Developer options.

## Optional: root with Magisk

Patch `boot.img` **of the release you are running**, as with other
builds: install the Magisk app, patch the file on-device, flash with
samloader in Download mode, re-patch after every update. Root makes
banking/Play-Integrity apps more likely to fail. **Do not flash the
Opensung/PalmRejectionFix module zip on top of this ROM** — palm
rejection is built in; the module would double-grab the touch node.

## Back to Samsung stock

Flash the full stock firmware (AP, BL, HOME_CSC) with samloader-rs in
Download mode, see the a52sxq guide / "firmware_update". This erases
all data. Never re-lock the bootloader on a custom ROM.
