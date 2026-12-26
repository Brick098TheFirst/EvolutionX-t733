# Evolution X (cnb) patch series for gts7fewifi — 2026-12-26

Applied on top of the commits pinned in
[`manifests/gts7fewifi-evolution.xml`](../../manifests/gts7fewifi-evolution.xml)
with `git am`, in a synced Evolution X `cnb` tree
(`scripts/setup-build.sh` does this; `--patches-only` re-applies after a
re-sync). Paths below are relative to this directory and mirror the
project path in the synced tree.

| Patch | Project | What |
|---|---|---|
| `device/samsung/gts7fewifi/0001-…patch` | `device/samsung/gts7fewifi` @ `f550c7a24ad12d88c81a64781ea6e8109d2c7570` | Evolution X configuration: tablet bootanimation target, Quick Tap off, EvoX updater/maintainer overlays, Opensung packages + privapp permissions, Opensung SELinux dir |
| `vendor/opensung/0001-…patch` | `vendor/opensung` (Brick098TheFirst/PalmRejectionFix) @ `ff28efc9a793afccfae5dd6cd40941c2079b657c` | ROM-native daemon: Soong `cc_binary`, init service + launcher, SELinux policy, state dir `/data/vendor/opensung`, config reload/control file |
| `vendor/opensung/0002-…patch` | same | Manager app without root: `android.uid.system`, direct state-dir IO, control-file restart, ROM cursor/settings paths |
| `vendor/lineage/0001-…OPTIONAL.patch` | `vendor/lineage` (Evolution-X/vendor_evolution, `cnb` @ `f9889de3523dc79578dd9159062e886b5c119982`) | **Optional, not applied by default.** Lets `common_full_tablet_wifionly.mk` honour `TARGET_USES_MINI_GAPPS`/`TARGET_USES_PICO_GAPPS`. Apply only if the full-GApps build overflows the super partition (`scripts/setup-build.sh --mini-gapps`). |

The boot animation zip itself is not in the device-tree patch (it would
double the 15 MB binary in this repo): `scripts/setup-build.sh` copies
[`bootanimation/bootanimation.zip`](../../bootanimation/bootanimation.zip)
into `device/samsung/gts7fewifi/bootanimation/` in the synced tree.

When the pinned commits move (new `24.0-…` LineageOS sync, new
PalmRejectionFix release), rebase these patches, bump the pins in the
local manifest, and bump this directory's date. Do not edit a published
patch series in place — add a new dated directory, as with
`patches/24.0-20261209/`.
