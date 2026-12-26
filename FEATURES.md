# Evolution X features on the Galaxy Tab S7 FE Wi-Fi (gts7fewifi)

What an Evolution X `cnb` (Android 17, Evolution X 12.x) build for this
tablet contains, and what is deliberately on or off for a 12.4″
Wi-Fi-only, S-Pen tablet with no fingerprint sensor. Researched against
the live sources for this build (all checked 2026-12-26):

- upstream Evolution X manifest `cnb`
  (github.com/Evolution-X/manifest, `snippets/evolution.xml`)
- `vendor/lineage` = Evolution-X/vendor_evolution `cnb`
  (`config/common*.mk`, `config/evolution.mk`, `config/version.mk`,
  `bootanimation/`)
- `vendor/gms` = Evolution-X/vendor_gms `cnb`
  (`gms_full_tablet_wifionly.mk`)
- the feature catalogue at evolution-x.org/features
- this repo's `patches/evolution-cnb-20261226/` and device tree pins

Version here: **`EVO_VERSION_BASE := 12.5`, Android 17.0**
(`vendor/lineage/config/version.mk` on `cnb`; the ROM must not be
confused with the 12.4 builds other devices shipped in Nov 2026).
ZIP name: `EvolutionX-17.0-<YYYYMMDD>-gts7fewifi-12.5-Unofficial.zip`,
lunch target `lineage_gts7fewifi-cp2a-userdebug` (on `cnb` the product
name is still `lineage_*`; `cp2a` is the Android 17 release tag in the
cnb manifest README).

## The Evolver

The Evolver is **automatic**: Evolution X syncs `packages/apps/Evolver`
and its forked `packages/apps/Settings` from the EvoX manifest, and the
customization hub appears at the top of Settings. There is no separate
package to add in the device tree and no Evolver fork needed here.

Everything below is reachable from Evolver (Settings → Evolver) unless
noted. Tablet-specific gating is in the last column.

## Themes & display

| Feature | On this tablet |
|---|---|
| Monet/dynamic colour engine, colour styles | ✅ |
| System fonts (30+ incl. brand fonts), font styles | ✅ |
| Icon packs, icon shapes, system/signal/Wi-Fi/nav-bar/UDFPS icon styles | ✅ (UDFPS icon section has nothing to act on — no fingerprint sensor) |
| Pixel Launcher themed icons, more themed icons | ✅ (Pixel Launcher ships in GMS, see below) |
| **Boot animation styles** (Evolver → Animations → Boot animation) | ✅ Default: this repo's tablet-sized Evolution X animation (1600-size 2560×1600 frames, see `bootanimation/`). Built-in alternates shipped in the image: AOKP, CyanogenMod, Resurrection Remix, Slim (`vendor/lineage/bootanimation/prebuilts/`). Further styles (Google, Prism, Cyberpunk, DU, Valorant, Neon, PAC, CTOS…) are selectable/downloadable in Evolver from `vendor/themes` (`bootanimation/*.zip`) — upstream moved the large ones out of the image to save size |
| Charging animation, screen-off animation | ✅ |
| AOD wallpaper / always-on display | ⚠️ No always-on panel (IPS LCD); AOD features stay off by hardware, Evolver entries that need AOD are inert |
| Pixel wallpapers, live wallpapers, lockscreen clocks (SystemUIClocks) | ✅ Pixel wallpapers + live wallpapers in GMS full set |
| Material 3 Expressive (`is_expressive_design_enabled`) | ✅ `cnb` default |

## Lock screen

| Feature | |
|---|---|
| Media cover art + filter/blur/fade controls, lockscreen media player modes | ✅ |
| Charging stats (current/voltage/wattage/temp), charging-time estimate | ✅ (uses the charging-control work already in the device tree) |
| Lockscreen pulse (audio visualizer), carrier name | ✅ (carrier name stays empty — Wi-Fi-only, `ro.radio.noril=yes`) |
| Fingerprint ripple / screen-off UDFPS / auth vibration | ⛔ No fingerprint sensor on the T733; face unlock below replaces it |
| Face unlock | ✅ Camera face unlock: `TARGET_FACE_UNLOCK_SUPPORTED` defaults to `TARGET_SUPPORTS_64_BIT_APPS` in `vendor/lineage/config/evolution.mk`, T733 is 64-bit, `FaceUnlock` package + face permission XML are included. Camera-only (no depth/IR liveness) — fine for convenience unlock, not for payments |

## Status bar, Quick Settings, notifications, power menu

All upstream Evolver sections are present: status-bar brightness swipe,
quick pull-down, status bar tuner, clock & date customisation
(position/format/am-pm), network traffic monitor, battery bar + battery
style/percent (incl. while charging), Bluetooth battery status,
coloured notification icons, notification count, status-bar logo
(position/style), QS brightness-slider position/shape/haptics/auto-
brightness icon, QS data-usage footer, QS header image, compact QS media
player, QS tile shape, QS columns/rows, haptics on tile tap, QS on
lockscreen, Bluetooth tile dialog; heads-up notifications (compact /
less-boring modes), small landscape notifications, alert-slider
notifications (inert — no alert slider), edge light, alert-while-display-on;
power-menu action selection + show-on-secure-lockscreen.

Tablet notes: QS column/row defaults come from the tablet product
config; landscape is the native orientation (device tree sets
rotation defaults accordingly) — small landscape notifications and
split shade behave as upstream intends.

## System / misc Evolver

- **Spoofing**: component spoofing, hide app list, hide developer
  status, hide screen-capture status, Play Integrity spoofing support
  (PIF picker etc. in Evolver). This is the stock Evolution X feature
  set; respect app/Play terms when using it.
- **Smart Pixels**, USB default configuration, no storage restriction,
  ignore wallpaper dimming, unlimited screenrecord, downgrade system
  apps, ignore `FLAG_SECURE` — all present as upstream `cnb`.
- **System haptics** intensities.
- **Charging control** (Settings → Battery): from the device side this
  already exists in the T733 trees (hold-at-limit behaviour fixed in
  the 2026-12-09 LineageOS build and carried over).
- **App cloning**, per-app volume, sidebar / LMOFreeform freeform
  windows (`LMOFreeform` + `LMOFreeformSidebar` from crDroid, synced by
  the EvoX manifest) — especially useful on a tablet.
- **GameSpace**, **BtHelper**, **ColumbusService**… Columbus is *off*
  here: `TARGET_SUPPORTS_QUICK_TAP := false` in the device patch
  (no supported Quick Tap gesture on this tablet, same call as the
  Evolution X Xiaomi Pad 6 `pipa` tree). Quick Tap in Evolver is inert.
- **Blur**: `TARGET_ENABLE_BLUR` defaults on (`ro.surface_flinger.supports_background_blur=1`).
- Developer options extras (CPU/FPS tiles etc.) as upstream.

## Pixel experience & built-in GApps (no separate GApps flash)

One build only, **GApps built in**: `common_full_tablet_wifionly.mk`
sets `WITH_GMS ?= true` and inherits
`vendor/gms/gms_full_tablet_wifionly.mk` (full, not mini/pico). Do
**not** flash MindTheGapps/a GApps package on top — that is the most
common cause of setup crashes on Evolution X.

The full tablet set (vendor_gms `cnb`) includes e.g.: Google Play
(Phonesky) + GmsCore + Play services framework + ConfigUpdater, Chrome
(+ WebViewGoogle, Trichrome), Google Messages (Bugle), Google Contacts,
Gboard (LatinIME Google), Files, Photos, Pixel Launcher (NexusLauncherRelease) + Pixel
wallpapers/live wallpapers + Pixel Themes, At a Glance (Velvet),
SetupWizard (Pixel), Google TTS, Calendar/Clock/Calculator (Google),
Sound Picker, Clock (DeskClock Google), ARCore, Android System
Intelligence (DeviceIntelligence…), SettingsGoogle + SystemUIGoogle,
Google PackageInstaller/DocumentsUI, EmergencyInfo, and the usual
dynamite modules (Maps, ML Kit barcode, TFLite…). Apps Google does not
ship in the ROM (YouTube, Gmail, Maps app, Drive app) come from the
Play Store after sign-in — that is also how upstream Evolution X builds
work.

`--vanilla` in `scripts/setup-build.sh` (`WITH_GMS=false`) builds the
same tree without any of the above (Evolution X vanilla: AOSP apps,
Updater points at the vanilla OTA overlay). It is **not** the release
build for this repo; it exists so the flag is explicit, not accidental.

⚠️ **Size**: full Pixel GApps are the largest part of the image. The
T733 super/dynamic group is 8,321,499,136 bytes (device tree). If a
build fails the partition-size check, apply the optional mini-GApps
patch (`patches/evolution-cnb-20261226/vendor/lineage/0001-…OPTIONAL.patch`,
`scripts/setup-build.sh --mini-gapps`) — see BUILDING.md. Smaller
phones ship phone-shaped GApps sets; the wifi-only tablet config had
no mini/pico switch upstream, which is why that patch exists.

## Apps that come with the build

From `vendor/lineage/config/evolution.mk` + `common_mobile_full.mk`:
Evolver (in Settings), EvoEgg (easter egg), GameSpace, ThemeStore,
OmniStyle, OmniJaws (weather), AxSandbox (sandboxed apps),
AppDataBackup, BatteryStatsViewer, Updater (org.evolution.updater),
LMOFreeform + sidebar, BtHelper, FaceUnlock, Aperture camera, Jelly,
ExactCalculator, LineageParts, Profiles, Seedvault (backup), Terminal
extras (bash/curl/htop/nano/vim/rsync/ssh… from vendor common),
fastbootd, fs tools. Plus Pixel-style extras from `vendor/pixel-style`
and SystemUIClocks when GMS is on.

## S Pen & palm rejection (this build's addition)

- **Opensung palm rejection, bundled**: finger touch is blocked while
  an S Pen hovers (Samsung EMR behaviour LineageOS/Evolution X lack),
  pen-only hover menu with 8 configurable shortcuts, pen-button actions
  (tap/double/triple/hold), QS tile, per-app exceptions, draw test.
  ROM-native — no Magisk/root needed. See `docs/palm-rejection.md`.
- **Pen hover cursor**: `sec_e-pen.idc` in the device tree already
  declares `touch.deviceType = touchScreen`, so inputflinger draws the
  stylus hover dot; the dark static cursor overlay shipped from
  PalmRejectionFix's vendored SPenCursorOverlay (`DarkCursor.apk` →
  `/product/overlay/OpensungCursor.apk`) replaces the dot shape.
- S-Pen button in apps that read `BTN_STYLUS` etc. works as upstream.

## What is intentionally different from the old LineageOS builds

- **No microG variant and no vanilla-by-default variant.** Evolution X
  is a single GApps build (vanilla only as an explicit developer flag).
  F-Droid/microG are not preinstalled; nothing stops you installing
  them afterwards, but signature-spoofing-for-microG-only from the old
  builds is gone.
- **Updater**: `org.evolution.updater` + this repo's `gts7fewifi.json`
  (Evolution X `response[]` format), not the LineageOS Updater JSON or
  `lineage.updater.uri`. Updates do not replace recovery (same device
  limitation as before).
- **Keys**: Evolution X builds are signed with this build's own keys
  (`EVO_BUILD_TYPE=Unofficial`); the previous builds' `releasekey`
  fingerprints in the old README do not apply. First release must
  publish its cert fingerprints here.
- **Format data required** coming from LineageOS/microG builds
  (different keys + different ROM), exactly as switching ROMs always is
  on this tablet. See INSTALL.md.
