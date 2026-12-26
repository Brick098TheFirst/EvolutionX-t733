#!/usr/bin/env bash
# Evolution X (cnb / Android 17) build setup for Galaxy Tab S7 FE Wi-Fi
# (SM-T733, gts7fewifi), with Opensung (PalmRejectionFix) bundled.
#
#   scripts/setup-build.sh                 # sync + patches + build
#   scripts/setup-build.sh --sync-only     # sync + patches, build later
#   scripts/setup-build.sh --build-only    # build an already-synced tree
#   scripts/setup-build.sh --patches-only  # (re-)apply patches + bootanimation
#   scripts/setup-build.sh --mini-gapps    # mini GApps if full overflows super
#   scripts/setup-build.sh --vanilla       # WITH_GMS=false (no GApps; not the release build)
#
# Env: WORKDIR=dir (default $PWD), JOBS=n, VARIANT=userdebug|user|eng,
#      MANAGER_APK=/path/to/opensung-manager.apk (skip Gradle/download),
#      META_DIR=/path/to/EvolutionX-t733 checkout (auto-detected/cloned).
#
# What it does:
#   repo init Evolution-X/manifest -b cnb -> install
#   manifests/gts7fewifi-evolution.xml as .repo/local_manifests/gts7fewifi.xml
#   -> repo sync -> git am patches/evolution-cnb-20261226/ (device tree,
#   vendor/opensung; vendor/lineage optional patch only with --mini-gapps)
#   -> copy bootanimation/bootanimation.zip into the device tree
#   -> host-test opensungd logic (gcc, if present)
#   -> build the Opensung manager APK (Gradle from vendor/opensung/manager,
#   else the pinned v2.5.0 release APK with a version-skew warning)
#   -> lunch lineage_gts7fewifi-cp2a-$VARIANT, EVO_BUILD_TYPE=Unofficial,
#   m evolution.
#
# GApps are built in by default: vendor/lineage/config/
# common_full_tablet_wifionly.mk sets WITH_GMS ?= true on cnb. Do not
# flash a separate GApps package on top of the result.
set -euo pipefail

WORKDIR="${WORKDIR:-$PWD}"
VARIANT="${VARIANT:-userdebug}"
JOBS="${JOBS:-$(nproc --all 2>/dev/null || echo 8)}"
EVO_BRANCH="${EVO_BRANCH:-cnb}"
MODE=sync-and-build
MINI_GAPPS=0
VANILLA=0

usage() {
    sed -n '2,32p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
    case "$1" in
        --sync-only) MODE=sync-only ;;
        --build-only) MODE=build-only ;;
        --patches-only) MODE=patches-only ;;
        --mini-gapps) MINI_GAPPS=1 ;;
        --vanilla) VANILLA=1 ;;
        --workdir=*) WORKDIR="${1#--workdir=}" ;;
        --jobs=*) JOBS="${1#--jobs=}" ;;
        --variant=*) VARIANT="${1#--variant=}" ;;
        -h|--help) usage; exit 0 ;;
        *) echo "unknown argument: $1 (try --help)" >&2; exit 2 ;;
    esac
    shift
done

die() { echo "error: $*" >&2; exit 1; }
note() { echo "==> $*"; }

# --- locate this meta repo (patches, manifest, bootanimation) ---------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
META_DIR="${META_DIR:-}"
if [ -z "$META_DIR" ] && [ -f "$SCRIPT_DIR/../manifests/gts7fewifi-evolution.xml" ]; then
    META_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
fi
TMP_META=""
cleanup() { [ -n "$TMP_META" ] && rm -rf "$TMP_META" || true; }
trap cleanup EXIT
if [ -z "$META_DIR" ]; then
    note "META_DIR not set and not running from a checkout; cloning EvolutionX-t733 (shallow)"
    TMP_META="$(mktemp -d)"
    git clone --depth 1 https://github.com/Brick098TheFirst/EvolutionX-t733 "$TMP_META/meta" \
        || die "cannot clone EvolutionX-t733; set META_DIR to a local checkout"
    META_DIR="$TMP_META/meta"
fi
PATCH_DIR="$META_DIR/patches/evolution-cnb-20261226"
[ -d "$PATCH_DIR" ] || die "patch series not found: $PATCH_DIR"

# --- repo tool ----------------------------------------------------------------
if ! command -v repo >/dev/null 2>&1; then
    note "repo not found; installing to ~/bin (https://source.android.com/docs/setup/download)"
    mkdir -p "$HOME/bin"
    curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o "$HOME/bin/repo" \
        || die "could not download the repo launcher; install it manually and re-run"
    chmod +x "$HOME/bin/repo"
    export PATH="$HOME/bin:$PATH"
fi

apply_patches() {
    local proj patch
    while IFS= read -r patch; do
        case "$patch" in
            *.OPTIONAL.patch)
                if [ "$MINI_GAPPS" = 1 ]; then
                    note "optional patch (--mini-gapps): $patch"
                else
                    continue
                fi
                ;;
        esac
        proj="${patch#"$PATCH_DIR"/}"
        proj="${proj%/*.patch}"
        [ -d "$WORKDIR/$proj/.git" ] || die "project not synced: $proj (run a full sync first)"
        (
            cd "$WORKDIR/$proj"
            git config user.name "${GIT_AUTHOR_NAME:-Brick098TheFirst}" >/dev/null 2>&1 || true
            git config user.email "${GIT_AUTHOR_EMAIL:-noreply@github.com}" >/dev/null 2>&1 || true
            if git apply --check "$patch" >/dev/null 2>&1; then
                git am "$patch" >/dev/null && echo "    applied: $patch"
            elif git apply --check --reverse "$patch" >/dev/null 2>&1; then
                echo "    already applied: $patch"
            else
                die "patch does not apply (tree drifted from the pin?): $patch in $proj"
            fi
        )
    done < <(find "$PATCH_DIR" -name '*.patch' | sort)
}

copy_bootanimation() {
    local dst="$WORKDIR/device/samsung/gts7fewifi/bootanimation"
    mkdir -p "$dst"
    cp "$META_DIR/bootanimation/bootanimation.zip" "$dst/bootanimation.zip"
    note "copied tablet bootanimation (2560x1600) into device tree"
}

host_test_opensungd() {
    local src="$WORKDIR/vendor/opensung"
    [ -f "$src/tests/test_logic.c" ] || return 0
    if command -v gcc >/dev/null 2>&1; then
        note "host-testing opensungd decision logic (gcc)"
        local test_bin
        test_bin="$(mktemp)"
        gcc -std=gnu11 -O2 -Wno-unused-function -o "$test_bin" \
            "$src/tests/test_logic.c" >/dev/null 2>&1 \
            || die "opensungd logic tests failed to build"
        "$test_bin" || die "opensungd logic tests failed"
        rm -f "$test_bin"
    else
        echo "    gcc not found; skipping host logic test" >&2
    fi
}

build_manager_apk() {
    local src="$WORKDIR/vendor/opensung"
    local dst="$src/prebuilt/opensung-manager.apk"
    mkdir -p "$src/prebuilt"
    if [ -n "${MANAGER_APK:-}" ]; then
        [ -f "$MANAGER_APK" ] || die "MANAGER_APK not found: $MANAGER_APK"
        cp "$MANAGER_APK" "$dst"; note "using MANAGER_APK=$MANAGER_APK"; return 0
    fi
    local version_code version_name
    version_code="$(sed -n 's/^versionCode=//p' "$src/module.prop")"
    version_name="$(sed -n 's/^version=//p' "$src/module.prop")"
    if command -v gradle >/dev/null 2>&1 && [ -n "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" ]; then
        note "building Opensung manager APK with Gradle (version $version_name)"
        (
            cd "$src/manager"
            gradle --no-daemon assembleRelease \
                -PversionCode="$version_code" -PversionName="$version_name" >/dev/null \
                || die "Gradle manager build failed; set MANAGER_APK or install the Android SDK"
        )
        local built
        built="$(find "$src/manager/build/outputs/apk/release" -name '*.apk' | head -n 1)"
        [ -n "$built" ] || die "Gradle build produced no APK"
        cp "$built" "$dst"
        note "manager APK built from PalmRejectionFix source (ROM-patched)"
        return 0
    fi
    note "Gradle/Android SDK not found; downloading pinned opensung-manager v2.5.0 release APK"
    echo "    WARNING: v2.5.0 predates the ROM manager patch and the com.smileyface.opensung" >&2
    echo "    rename. The daemon will be configured for dev.brick.opensung, but most of the" >&2
    echo "    manager UI (state dir /data/adb/opensung, su calls) will not work in the ROM." >&2
    echo "    Build the APK from vendor/opensung/manager with Gradle for a working manager:" >&2
    echo "    install JDK 21 + Android SDK 37.1, then re-run (or set MANAGER_APK)." >&2
    curl -fsSL -o "$dst" \
        "https://github.com/Brick098TheFirst/PalmRejectionFix/releases/download/v2.5.0/opensung-manager-2.5.0.apk" \
        || die "manager APK download failed; set MANAGER_APK"
    sed -i 's/^app_package =.*/app_package = dev.brick.opensung/' "$src/config/default.conf"
}

do_sync() {
    mkdir -p "$WORKDIR"
    cd "$WORKDIR"
    if [ ! -d .repo ]; then
        note "repo init Evolution-X manifest branch $EVO_BRANCH"
        repo init -u https://github.com/Evolution-X/manifest -b "$EVO_BRANCH" --git-lfs
    fi
    mkdir -p .repo/local_manifests
    cp "$META_DIR/manifests/gts7fewifi-evolution.xml" .repo/local_manifests/gts7fewifi.xml
    note "repo sync (688+ projects, several GB; this takes a while)"
    repo sync -c -j"$JOBS" --force-sync --no-clone-bundle --no-tags
}

do_build() {
    cd "$WORKDIR"
    [ -d .repo ] || die "no synced tree in $WORKDIR (run without --build-only first)"
    # envsetup.sh is not set -u safe; relax nounset for this function.
    set +u
    # shellcheck disable=SC1091
    source build/envsetup.sh
    export EVO_BUILD_TYPE=Unofficial
    if [ "$VANILLA" = 1 ]; then
        export WITH_GMS=false
        echo "==> vanilla build (WITH_GMS=false, no built-in GApps)"
        # envsetup/make reads WITH_GMS at lunch time for some flows; also
        # export it before lunch so this process tree inherits it.
    fi
    if [ "$MINI_GAPPS" = 1 ]; then
        export TARGET_USES_MINI_GAPPS=true
    fi
    lunch "lineage_gts7fewifi-cp2a-$VARIANT"
    set -u
    note "m evolution -j$JOBS"
    set +u
    m evolution -j"$JOBS"
    set -u
    echo
    echo "Build done. Install ZIP pattern:"
    echo "  out/target/product/gts7fewifi/EvolutionX-17.0-*-gts7fewifi-*-Unofficial.zip"
    echo "Next: generate the OTA feed before publishing a release:"
    echo "  python3 $META_DIR/scripts/generate-ota-json.py \\"
    echo "      --zip out/target/product/gts7fewifi/EvolutionX-*.zip \\"
    echo "      --out $META_DIR/gts7fewifi.json"
}

case "$MODE" in
    sync-only)
        do_sync; apply_patches; copy_bootanimation; host_test_opensungd; build_manager_apk
        note "synced and patched. Build later with: $0 --build-only"
        ;;
    patches-only)
        cd "$WORKDIR"
        apply_patches; copy_bootanimation; host_test_opensungd; build_manager_apk
        ;;
    build-only)
        do_build
        ;;
    sync-and-build)
        do_sync; apply_patches; copy_bootanimation; host_test_opensungd; build_manager_apk
        do_build
        ;;
esac
