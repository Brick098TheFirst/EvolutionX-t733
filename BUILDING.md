# Building Evolution X for gts7fewifi

One-command path (sync + patch + build) or the same steps by hand.
Requirements are Evolution X's usual ones (Linux x86_64, ~200 GB free
in the build dir for a full sync + `out/`, 16 GB+ RAM recommended,
JDK 17 for the ROM build; JDK 21 + Android SDK 37.1 only if you also
build the Opensung manager APK from source — the setup script does
that automatically when Gradle + SDK are present).

## 1. Sync (Evolution X `cnb` + this device's local manifest)

```sh
git clone https://github.com/Brick098TheFirst/EvolutionX-t733
cd EvolutionX-t733
scripts/setup-build.sh --sync-only      # everything below, stop before lunch
```

By hand, the same thing is:

```sh
mkdir ~/evo && cd ~/evo
repo init -u https://github.com/Evolution-X/manifest -b cnb --git-lfs
mkdir -p .repo/local_manifests
cp ~/EvolutionX-t733/manifests/gts7fewifi-evolution.xml \
   .repo/local_manifests/gts7fewifi.xml
repo sync -c -j"$(nproc --all)" --force-sync --no-clone-bundle --no-tags
```

Why this works with *no* new device-tree ROM port: Evolution X `cnb`
tracks `lineage-24.0` with `android-17.0.0_r1` — the exact base the
T733 trees already target — and keeps the LineageOS component layout
(`vendor/lineage` is Evolution-X/vendor_evolution, the product name
stays `lineage_gts7fewifi`). The local manifest only pins the four
Sujant-h projects plus PalmRejectionFix; Evolver, GApps
(`vendor/gms`), the pixel-style layer and all Evolution X forks come
from the upstream manifest at sync time. See FEATURES.md.

**Private blobs**: `vendor/samsung/gts7fewifi` is not public. Before
building, extract it from a tablet on stock `T733XXS9DYF1`:

```sh
cd device/samsung/gts7fewifi && ./extract-files.py && cd ../../..
```

## 2. Patches, bootanimation, manager APK

`scripts/setup-build.sh` (any mode except `--build-only`) then:

1. `git am`s `patches/evolution-cnb-20261226/`:
   device tree (EvoX config + Opensung wiring + overlays) and
   `vendor/opensung` ×2 (daemon ROM build, manager no-root build).
   Re-run any time with `--patches-only`; already-applied patches are
   detected and skipped.
2. Copies `bootanimation/bootanimation.zip` (2560×1600 tablet
   animation, `bootanimation/make-bootanimation.py` regenerates it
   from upstream's 1080×360 strip) into the device tree.
3. Host-tests the patched `opensungd` logic with gcc when available
   (289 checks in `vendor/opensung/tests/test_logic.c`).
4. Produces `vendor/opensung/prebuilt/opensung-manager.apk`:
   Gradle build from `vendor/opensung/manager/` if Gradle + Android
   SDK are found, else the pinned PalmRejectionFix **v2.5.0** release
   APK with an explicit version-skew warning (daemon-only bundling;
   the v2.5 app predates the ROM patch and the package rename).
   Set `MANAGER_APK=/path.apk` to supply your own build.

## 3. Build

```sh
cd ~/evo
source build/envsetup.sh
export EVO_BUILD_TYPE=Unofficial
lunch lineage_gts7fewifi-cp2a-userdebug
m evolution -j"$(nproc --all)"
```

or simply `scripts/setup-build.sh --build-only` in an already-prepared
tree. Output:
`out/target/product/gts7fewifi/EvolutionX-17.0-<YYYYMMDD>-gts7fewifi-12.5-Unofficial.zip`
plus `boot.img`, `dtbo.img`, `vendor_boot.img`, `recovery.img`,
`vbmeta.img` in the same directory.

### Signing keys

`EVO_BUILD_TYPE` must be `Official` or `Unofficial` (enforced in
`vendor/lineage/config/version.mk`). Unofficial builds sign with
whatever keys are in `vendor/evolution-priv/keys/` if present, else
the tree's dev keys — **use your own release keys for anything you
publish**, back them up, and add the public cert to
`.github/releasekey.x509.pem` in this repo with the first release so
CI verifies OTA signatures (and publish the fingerprints in README).
Never reuse the previous LineageOS builds' keys; they belong to a
different build lineage and the old cert was removed from this repo
with the conversion so nothing can accidentally verify against it.

### Flags that matter

| Flag | Default | Meaning |
|---|---|---|
| `WITH_GMS` | `true` (`common_full_tablet_wifionly.mk`) | Built-in full Pixel GApps. `false` = Evolution X vanilla (no GApps, AOSP apps). Release builds: `true`. |
| `TARGET_USES_MINI_GAPPS` / `TARGET_USES_PICO_GAPPS` | unset | Only honoured with the optional vendor/lineage patch (below). |
| `TARGET_SUPPORTS_QUICK_TAP` | `false` (device patch) | ColumbusService stays out. |
| `TARGET_BOOTANIMATION` | tablet zip (device patch) | Full-panel Evolution X boot animation. |
| `EVO_BUILD_TYPE` | `Unofficial` | Must be set for release signing paths. |

### If the build overflows the super partition

Full Pixel GApps are big; this tablet's dynamic group is
8,321,499,136 bytes. If the build fails the partition-size check:

```sh
scripts/setup-build.sh --patches-only --mini-gapps   # applies the optional patch
TARGET_USES_MINI_GAPPS=true scripts/setup-build.sh --build-only
```

That swaps `gms_full_tablet_wifionly.mk` for `gms_mini.mk` (still
Play Store + core Google apps, fewer Pixel extras). `--vanilla` is
the other escape hatch (no GApps at all) but is not the release build.

## 4. Publishing a release (maintainer)

1. Build (above), test on the tablet (see KNOWN_ISSUES.md checklist
   items that are still "under observation").
2. Create the GitHub release in this repo with tag
   `<evo>-<YYYYMMDD>` (e.g. `12.5-20261226`) containing the install
   ZIP, `recovery.img`, `vbmeta.img`, `boot.img`, `dtbo.img`,
   `vendor_boot.img` and `SHA256SUMS.txt`.
3. Generate and commit the updater feed:
   ```sh
   python3 scripts/generate-ota-json.py \
       --zip out/target/product/gts7fewifi/EvolutionX-17.0-*-gts7fewifi-12.5-Unofficial.zip \
       --out gts7fewifi.json
   git commit gts7fewifi.json   # CI verifies download, hashes, metadata, signature
   ```
4. Add this build's release-cert fingerprints to README.md and the
   cert to `.github/releasekey.x509.pem` (first release only).
5. Add a CHANGELOG.md entry.

Updates through the on-device Updater keep data within the same
Evolution X build line. They never replace recovery (device
limitation carried over from the LineageOS builds); flash a new
`recovery.img` by hand only when a release asks for it.

## Reproducing an older build

Pins live in `manifests/gts7fewifi-evolution.xml` (device/common/
kernel/vendor-blob SHAs + PalmRejectionFix SHA) and in
`patches/evolution-cnb-20261226/README.md` (the vendor_evolution SHA
the optional patch was made against; upstream `cnb` itself is a moving
branch — for a bit-exact rebuild use `repo manifest -r` output saved
at release time, as the old LineageOS releases did).
