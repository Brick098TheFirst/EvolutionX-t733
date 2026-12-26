#!/usr/bin/env python3
"""Generate gts7fewifi.json (Evolution X updater feed) from a built ZIP.

Adapted from vendor/lineage/build/tools/createjson.py (Evolution X, cnb),
with the download URL pointed at this repo's GitHub releases instead of
Evolution X's CDN / a placeholder SourceForge project:

    EvolutionX-17.0-<YYYYMMDD>-gts7fewifi-<evo>-Unofficial.zip
    -> https://github.com/Brick098TheFirst/EvolutionX-t733/releases/download/
       <evo>-<YYYYMMDD>/<filename>

Run after building, before (or right after) uploading the release assets,
and commit the result:

    python3 scripts/generate-ota-json.py \
        --zip out/target/product/gts7fewifi/EvolutionX-17.0-*-gts7fewifi-*-Unofficial.zip \
        --out gts7fewifi.json
"""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

REPO = "Brick098TheFirst/EvolutionX-t733"


def checksum(path, algo):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def timestamp_from_zip(path):
    with zipfile.ZipFile(path) as z:
        meta = z.read("META-INF/com/android/metadata").decode()
    for line in meta.splitlines():
        if line.startswith("post-timestamp="):
            return int(line.split("=", 1)[1])
    raise ValueError("post-timestamp not found in OTA metadata")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--zip", required=True, type=Path)
    ap.add_argument("--out", default=Path("gts7fewifi.json"), type=Path)
    ap.add_argument("--maintainer", default="Brick098TheFirst")
    ap.add_argument("--buildtype", default="userdebug",
                    choices=("user", "userdebug", "eng"))
    ap.add_argument("--tag", default=None,
                    help="release tag (default: <evo>-<date> from the filename)")
    ap.add_argument("--download", default=None, help="exact download URL override")
    args = ap.parse_args()

    parts = args.zip.name.split("-")
    # EvolutionX-17.0-20261226-gts7fewifi-12.5-Unofficial.zip
    if len(parts) != 6 or parts[0] != "EvolutionX" or parts[3] != "gts7fewifi":
        ap.error(f"unexpected OTA filename: {args.zip.name}")
    version = parts[4]
    tag = args.tag or f"{version}-{parts[2]}"
    download = args.download or (
        f"https://github.com/{REPO}/releases/download/{tag}/{args.zip.name}")

    record = {
        "maintainer": args.maintainer,
        "currently_maintained": True,
        "oem": "Samsung",
        "device": "Galaxy Tab S7 FE Wi-Fi (SM-T733)",
        "filename": args.zip.name,
        "download": download,
        "timestamp": timestamp_from_zip(args.zip),
        "md5": checksum(args.zip, "md5"),
        "sha256": checksum(args.zip, "sha256"),
        "size": args.zip.stat().st_size,
        "version": version,
        "buildtype": args.buildtype,
        "forum": "",
        "firmware": "T733XXS9DYF1",
        "paypal": "",
        "github": "https://github.com/Brick098TheFirst",
        "initial_installation_images": ["recovery", "vbmeta"],
        "extra_images": [],
    }
    args.out.write_text(json.dumps({"response": [record]}, indent=2) + "\n")
    print(f"wrote {args.out}: {args.zip.name} ({record['size']} bytes, "
          f"timestamp {record['timestamp']})")
    print(f"download: {download}")


if __name__ == "__main__":
    main()
