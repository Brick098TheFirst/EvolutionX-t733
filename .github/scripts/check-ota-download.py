#!/usr/bin/env python3
"""Verify that the published Evolution X OTA feed matches the release ZIP.

Evolution X updater format (vendor/lineage/build/tools/createjson.py):
{"response": [{filename, download, timestamp, md5, sha256, size, version,
               buildtype, ...}]} in gts7fewifi.json at the repo root.
An empty response[] means no release has been published yet and passes.

Modes:
  --tag <feed.json>            print "<evo>-<YYYYMMDD>" release tag from the feed
  <feed.json>...               verify each feed: download (or --zip-dir),
                               size, MD5, SHA-256, OTA metadata, and the
                               whole-file signature if --cert is given
  --feed-pr-base <sha>         verify feeds changed vs a base commit (CI)

The feed may only be weakened by a separate PR: CI loads this script and
the certificate from the base commit (see .github/workflows/ota-feed.yml).
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

DEVICE = "gts7fewifi"
REPO = "Brick098TheFirst/EvolutionX-t733"
RELEASE_URL = f"https://github.com/{REPO}/releases/download/"
FEED = Path(f"{DEVICE}.json")
OTA_NAME = re.compile(
    r"EvolutionX-(?P<android>\d+\.\d+)-(?P<date>\d{8})-gts7fewifi-"
    r"(?P<evo>\d+\.\d+)-(?P<buildtype>Official|Unofficial)\.zip"
)


def parse_feed(path, contents):
    """Return (tag, timestamp, record) or None for an empty (unreleased) feed."""
    data = json.loads(contents)
    response = data.get("response")
    if not isinstance(response, list):
        raise ValueError(f"{path}: missing response[] list (Evolution X feed format)")
    if len(response) == 0:
        return None
    if len(response) != 1:
        raise ValueError(f"{path}: erwartet genau einen Build-Eintrag")
    (record,) = response
    name = record["filename"]
    match = OTA_NAME.fullmatch(name)
    if not match:
        raise ValueError(f"Unerwarteter OTA-Dateiname: {name}")
    tag = f"{match.group('evo')}-{match.group('date')}"
    if record["download"] != f"{RELEASE_URL}{tag}/{name}":
        raise ValueError(f"Download-URL passt nicht zu {name} (Tag {tag}): "
                         f"{record['download']}")
    if record["version"] != match.group("evo"):
        raise ValueError(f"version {record['version']!r} != Dateiname-Evolution "
                         f"{match.group('evo')!r}")
    if not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]):
        raise ValueError("sha256 ist kein 64-stelliges Hex")
    if not re.fullmatch(r"[0-9a-f]{32}", record["md5"]):
        raise ValueError("md5 ist kein 32-stelliges Hex")
    if type(record["size"]) is not int or record["size"] <= 0:
        raise ValueError(f"{path}: ungueltige size")
    if type(record["timestamp"]) is not int or record["timestamp"] <= 0:
        raise ValueError(f"{path}: ungueltiger timestamp")
    return tag, record["timestamp"], record


def read_feed(path):
    return parse_feed(path, path.read_text())


def download(record, target):
    """Download the asset, aborting as soon as it exceeds the stated size."""
    command = [
        "curl", "--disable", "--fail", "--silent", "--show-error", "--location",
        "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "20",
        "--max-time", "1200", "--max-filesize", str(record["size"]),
        record["download"],
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as curl, target.open("wb") as out:
        for block in iter(lambda: curl.stdout.read(1024 * 1024), b""):
            out.write(block)
            if target.stat().st_size > record["size"]:
                curl.kill()
                raise ValueError(f"Download zu gross: {record['download']}")
        if curl.returncode:
            raise ValueError(f"Download fehlgeschlagen (curl {curl.returncode}): "
                             f"{record['download']}")


def checksum(path, algo):
    h = hashlib.new(algo)
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def check_metadata(path, timestamp):
    """The updater compares timestamp with ro.build.date.utc of the installed
    build; mismatch vs the ZIP's post-timestamp offers the update endlessly
    or never."""
    with zipfile.ZipFile(path) as archive:
        text = archive.read("META-INF/com/android/metadata").decode()
    meta = dict(line.split("=", 1) for line in text.splitlines() if "=" in line)
    expected = {
        "post-timestamp": str(timestamp),
        "pre-device": DEVICE,
        "ota-type": "BLOCK",
    }
    bad = [f"{k}={meta.get(k)!r} (Feed {v!r})" for k, v in expected.items() if meta.get(k) != v]
    if bad:
        raise ValueError(f"OTA-Metadaten passen nicht zum Feed: {', '.join(bad)}")


def check_signature(path, cert):
    """Whole-file PKCS#7 signature, as in bootable/recovery/verifier.cpp:
    footer (2-byte sig start) ff ff (2-byte comment length), signature over
    everything before the comment length. -nointern -certfile: only the
    maintainer release cert counts."""
    with path.open("rb") as stream:
        stream.seek(0, 2)
        length = stream.tell()
        if length < 6:
            raise ValueError(f"{path.name}: zu klein fuer eine Signatur")
        stream.seek(length - 6)
        footer = stream.read(6)
        if footer[2:4] != b"\xff\xff":
            raise ValueError(f"{path.name}: keine Ganzdatei-Signatur (Footer)")
        signature_from_end = footer[0] | footer[1] << 8
        comment_length = footer[4] | footer[5] << 8
        if not 6 < signature_from_end <= comment_length < length:
            raise ValueError(f"{path.name}: Signatur-Footer ungueltig")
        stream.seek(length - signature_from_end)
        signature = stream.read(signature_from_end - 6)
        signed_length = length - comment_length - 2
        with tempfile.NamedTemporaryFile(suffix=".p7s") as sig:
            sig.write(signature)
            sig.flush()
            command = [
                "openssl", "cms", "-verify", "-binary", "-inform", "DER",
                "-in", sig.name, "-content", "/dev/stdin",
                "-certfile", str(cert), "-nointern", "-noverify",
                "-out", "/dev/null",
            ]
            openssl = subprocess.Popen(command, stdin=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
            stream.seek(0)
            left = signed_length
            try:
                while left:
                    block = stream.read(min(left, 1024 * 1024))
                    if not block:
                        break
                    left -= len(block)
                    openssl.stdin.write(block)
                openssl.stdin.close()
            except BrokenPipeError:
                pass
            error = openssl.stderr.read().decode(errors="replace").strip()
            if openssl.wait() or left:
                raise ValueError(f"{path.name}: OTA-Signatur passt nicht zu {cert}: {error}")


def verify_asset(timestamp, record, cert=None, zip_dir=None):
    with tempfile.TemporaryDirectory() as tmp:
        if zip_dir:
            path = zip_dir / record["filename"]
        else:
            path = Path(tmp) / record["filename"]
            download(record, path)
        size = path.stat().st_size
        if size != record["size"]:
            raise ValueError(f"Groesse {size} != Feed {record['size']}: {record['filename']}")
        digest = checksum(path, "sha256")
        if digest != record["sha256"]:
            raise ValueError(f"SHA-256 {digest} != Feed {record['sha256']}: {record['filename']}")
        md5 = checksum(path, "md5")
        if md5 != record["md5"]:
            raise ValueError(f"MD5 {md5} != Feed {record['md5']}: {record['filename']}")
        check_metadata(path, timestamp)
        if cert:
            check_signature(path, cert)
    source = "lokal" if zip_dir else "Download"
    sig = ", Signatur ok" if cert else " (kein Zertifikat: Signatur ungeprueft)"
    print(f"OK {record['filename']} ({source}): {size} Byte, SHA-256 {digest}, "
          f"timestamp {timestamp}{sig}")


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def verify_feed_pr(base, cert=None, zip_dir=None):
    if not re.fullmatch(r"[0-9a-f]{40}", base):
        raise ValueError("Ungueltiger Basis-Commit")
    try:
        old_contents = git("show", f"{base}:{FEED}")
        old = parse_feed(FEED, old_contents)
    except subprocess.CalledProcessError:
        old = None  # feed did not exist at base (first EvoX release)
    current = FEED.read_text()
    new = parse_feed(FEED, current)
    if old is None and new is None:
        print(f"{FEED}: leer (kein Release veroeffentlicht) - unveraendert")
        return
    if new is None:
        raise ValueError(f"{FEED}: Feed wurde geleert (vorher {old[2]['filename']})")
    if old is not None and new[1] <= old[1]:
        raise ValueError(f"Build-Zeitstempel muss steigen: {FEED} "
                         f"({old[1]} -> {new[1]})")
    verify_asset(new[1], new[2], cert, zip_dir)
    print(f"OK {FEED}: {old[2]['filename'] if old else '(neu)'} -> {new[2]['filename']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tag", action="store_true", help="Nur den Release-Tag ausgeben")
    parser.add_argument("--feed-pr-base", help="Feed-Aenderungen gegen diesen Git-Commit pruefen")
    parser.add_argument("--zip-dir", type=Path, help="Lokale OTA-ZIP statt Download")
    parser.add_argument("--cert", type=Path, default=None,
                        help="OTA-Signaturzertifikat (Standard: .github/releasekey.x509.pem falls vorhanden)")
    parser.add_argument("feeds", type=Path, nargs="*")
    args = parser.parse_args()

    cert = args.cert
    if cert is None:
        default_cert = Path(".github/releasekey.x509.pem")
        if default_cert.exists():
            cert = default_cert
        else:
            print("Hinweis: kein .github/releasekey.x509.pem - Signatur wird "
                  "uebersprungen (erster Release bis zum Zertifikat im Repo)",
                  file=sys.stderr)

    try:
        if args.feed_pr_base:
            if args.feeds or args.tag:
                parser.error("--feed-pr-base ist ein separater Modus")
            verify_feed_pr(args.feed_pr_base, cert, args.zip_dir)
            return
        if not args.feeds:
            parser.error("Mindestens ein Updater-JSON angeben")
        parsed = []
        for path in args.feeds:
            result = read_feed(path)
            if result is None:
                print(f"{path}: leer (kein Release veroeffentlicht) - OK")
            parsed.append(result)
        if args.tag:
            tags = {tag for tag, _, _ in parsed if tag}
            if len(tags) != 1:
                raise ValueError("Updater-Dateien gehoeren zu verschiedenen Release-Tags")
            print(tags.pop())
            return
        for result in parsed:
            if result is None:
                continue
            _tag, timestamp, record = result
            verify_asset(timestamp, record, cert, args.zip_dir)
    except (ValueError, TypeError, KeyError, OSError, zipfile.BadZipFile,
            subprocess.CalledProcessError) as exc:
        parser.exit(1, f"FEHLER: {exc}\n")


if __name__ == "__main__":
    main()
