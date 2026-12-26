# Known issues

Status at conversion to Evolution X, 2026-12-26: **no Evolution X
build has been published or boot-tested on hardware yet.** Items
below are (a) device issues carried over from the LineageOS 24.0
builds that were still open or under observation there — assume they
apply until a test on the new base says otherwise — and (b)
Evolution X / bundling bring-up risks to check on the first build.
Reports with logs (`adb logcat -d`, time of the problem) are welcome
as issues or in the predecessor builds'
[XDA thread](https://xdaforums.com/t/rom-17-0-gts7fewifi-unofficial-lineageos-24-0-for-galaxy-tab-s7-fe-wifi-t733-microg-and-vanilla.4812067/).

## First-build bring-up checklist (Evolution X conversion)

- **Full build + first boot not yet validated.** Patches apply at
  their pins and the daemon logic tests pass on a host, but a full
  `cnb` sync/build and on-device boot are still outstanding. Expect
  normal first-port iteration (build errors against the moving `cnb`
  branch, SELinux denials — see below).
- **Super partition size.** Full Pixel GApps on an
  8,321,499,136-byte dynamic group is the tightest fit this tablet
  has had. If the partition-size check fails, BUILDING.md has the
  `--mini-gapps` escape hatch (optional vendor/lineage patch).
- **Opensung SELinux policy** (`vendor/opensung/sepolicy/`) was
  written from the daemon's documented needs, not denial-driven.
  First boot: check `opensungd -d` classifies `sec_e-pen`/`fts_ts`
  and reports `grab self-test: ok`, and watch for `avc: denied`
  (likely spots: the `am broadcast` hover channel, sysfs label
  variants). Fix denials in policy — never with a permissive build.
- **Manager app** runs as `android.uid.system` (platform-signed
  priv-app, ROM patch). Verify on first boot: hover icon appears
  without opening the app, Palm tab toggles actually flip blocking
  (control-file reload), QS tile state matches, screenshot action
  reaches SystemUI (accessibility service auto-enabled).
- **Pen cursor overlay**: the shipped dark overlay is upstream's
  prebuilt, linked against a LineageOS framework-res. Evolution X
  `cnb` frameworks/base is a LineageOS fork, so ids should line up —
  if the hover dot looks wrong, relink the overlay against the EvoX
  `framework-res.apk` (upstream README explains why linking matters)
  or ship without it and use the stock dot.
- **Boot animation**: tablet zip is generated from upstream's frames
  (logo bbox re-framed on 2560×1600, full-frame colour-flash frame
  preserved). First-frame/part transitions should be checked visually
  once; Evolver-downloadable styles are unaffected either way.
- The predecessor's 2026-12-09 framework patches are **not** all
  re-applied: several came from upstream (e.g. the ProcessList/
  app-zygote fix is Evolution X's own) and are already in `cnb`'s
  frameworks/base fork. The three-finger-swipe and recovery/build
  patches need a post-build check that `cnb` still lacks/wants them
  before re-adding anything.

## Carried over from the LineageOS builds (still open / under observation)

- **Colors look washed out after turning the screen on**, for about
  20 s up to minutes; toggling the screen off/on fixes it. The
  24.0-20261209 display-reset fix is in the pinned device/kernel
  trees; under observation until it has not recurred for a while.
- **Chrome or WebView pages stay blank** in rare cases (`zygote_next`
  stops working). The likely `system/zygote` cause was fixed
  upstream; under observation. Restart the tablet if it happens.
- **Touch does not respond for a few minutes after waking** with the
  power key (seen once, FocalTech chip without interrupts). Resume
  is retried in the pinned kernel; under observation.
- **SystemUI restarts** occasionally in desktop mode or when opening
  Recents (WM Shell exceptions, not device-specific); under
  observation.
- **Thermal HAL tombstones** (`vendor.samsung.hardware.thermal@1.0-service`,
  closed-source Samsung service) appear occasionally; no throttling
  or app crashes observed with it.
- dmesg: `sysfs: cannot create duplicate filename '//wifi'` at boot.
  Harmless.
- **Updates never replace the recovery.** The ZIP only flashes boot,
  dtbo and vendor_boot (no A/B slots on this tablet; same as the
  predecessor builds). Flash `recovery.img` by hand when told to.

Fixed in the predecessor line and inherited via the pinned trees
(do not re-report without verifying on the new base): Bluetooth file
transfer, 60-second app-start hangs after native-zygote death,
charging control discharging at the limit, factory speaker
calibration, `factory.ssc` tombstones, media volume on low steps.

## Apps

- **Banking and other apps with Play Integrity** may refuse to work:
  the unlocked bootloader means "device integrity" never passes on
  its own. Evolution X's built-in spoofing (Evolver → Spoofing, PIF)
  can raise the verdict — that's the stock EvoX mechanism here (no
  microG SafetyNet toggle any more). Tested on the predecessor:
  PayPal, Trade Republic (login).
- **microG/F-Droid are no longer bundled.** If you install them
  yourself afterwards, do not also keep the built-in GMS stack
  fighting them — pick one Google-services story per install.

## Security notes

- Unlocked bootloader and disabled verified boot (`vbmeta` flags 3),
  as with every build for this tablet. Anyone with physical access
  can flash other software. Use a screen lock; data is encrypted (FBE).
  Face unlock is camera-only with no liveness proof.
- Vendor security patch level stays at **2025-06-01**: `T733XXS9DYF1`
  is the last Samsung firmware; no newer blobs exist. Android
  framework patches follow Evolution X/`cnb` monthly.
- Samsung camera-driver security fixes from newer stock kernels are
  not ported to this (5.4) kernel yet; the driver is only reachable
  through the camera HAL.
- `adb root` via Developer options → Rooted debugging remains
  available as upstream; leave it off.
