# Opensung palm rejection, bundled ROM-native

[PalmRejectionFix](https://github.com/Brick098TheFirst/PalmRejectionFix)
(now called **Opensung**, v2.7.0 at the pinned commit) restores
Samsung-style palm rejection to custom ROMs: while an S Pen hovers,
all finger touch input is blocked at the evdev layer, so a resting
palm cannot draw while writing. It normally ships as a Magisk module
(`opensungd` daemon + manager app, root required).

In this Evolution X build it is **bundled into the ROM instead** —
no Magisk, no root, nothing to flash. This page is the ROM-side
design; the upstream README documents the daemon, config keys, pen
menu, pen button and diagnostics in full and stays the reference for
behaviour. Only the packaging/lifecycle differs:

| | Magisk module (upstream) | This ROM |
|---|---|---|
| Daemon | static musl binary in the module zip, started by `service.sh` as root | Soong `cc_binary` `/vendor/bin/opensungd`, init service via `/vendor/etc/opensung/opensungd.sh` |
| State/config | `/data/adb/opensung/` | `/data/vendor/opensung/` (label `opensungd_data_file`, created by init `post-fs-data`, `config.conf` owned `system:input`) |
| Daemon control | `action.sh` (Magisk Action button) re-runs/kills it | daemon polls a `control` file + config mtime every second (`restart`/`stop`); disabled = idle, never blocks |
| Manager app | ordinary app installed by the module, everything via `su`, root granted in Magisk DB | platform-signed **priv-app**, `android:sharedUserId="android.uid.system"`, direct file IO on the state dir, `settings` command for its own accessibility service / Show touches |
| Permissions | `pm install -g` + `appops` at flash time | `privapp-permissions-com.smileyface.opensung.xml` (SYSTEM_ALERT_WINDOW, PACKAGE_USAGE_STATS, WRITE_SECURE_SETTINGS, INJECT_EVENTS, CAPTURE_VIDEO_OUTPUT) |
| Pen cursor | installer asks Vol+/Vol−, installs one static overlay | dark static overlay shipped (`DarkCursor.apk` → `/product/overlay/OpensungCursor.apk`) + `/vendor/etc/opensung/cursor` marker; changing colour = rebuild/flash ROM, like reinstalling the module |
| Kernel/device | `sec_e-pen`/`fts_ts` auto-detected | same auto-detection; device tree already ships `sec_e-pen.idc` with `touch.deviceType = touchScreen` (needed for the hover dot) |

The ROM changes are two patch files against the pinned PalmRejectionFix
commit (`ff28efc…`, version 2.7.0): see
`patches/evolution-cnb-20261226/vendor/opensung/`. Upstream is
unchanged; if a future upstream release absorbs the ROM mode, drop
the patches and bump the pin.

## Pieces in the image

- `/vendor/bin/opensungd` — daemon (`vendor/opensung/src/opensungd.c`,
  host logic tests pass against the patched source).
- `/vendor/etc/init/opensungd.rc` — `service opensungd …/opensungd.sh`,
  `user root`, `group input`, `seclabel u:r:opensungd:s0`, started at
  `sys.boot_completed=1`.
- `/vendor/etc/opensung/default.conf` — upstream config template
  (`enabled = 1` by default: palm rejection works out of the box).
- `/data/vendor/opensung/` — `config.conf`, `opensungd.log`,
  `status`, `menu.json`, `foreground`, `exclude`, `control`,
  `opensungd.pid`. Logs rotate inside the daemon as upstream.
- `/product/priv-app/OpensungManager/` — pen menu + settings app
  (pen-only hover icon/menu, Palm/Pen/Menu/Settings tabs, Quick
  Settings tile “Palm rejection”, pen-button actions).
- `/product/overlay/OpensungCursor.apk` — static dark pen-cursor
  overlay (Kruger0/SPenCursorOverlay, MIT, vendored upstream).

Sound familiar? The manager app's QS tile and Palm tab write the same
`enabled` key; the daemon reloads within a second. “Finger input does
not come back” (Palm tab) writes `restart` to the control file; the
daemon releases the evdev grab immediately (closing/reopening is not
even needed — `apply_block(0)` releases it, then config reloads).

## SELinux

`vendor/opensung/sepolicy/` (wired in via `BOARD_VENDOR_SEPOLICY_DIRS`
in the device patch):

- `opensungd` domain: `init_daemon_domain`, evdev read/write/ioctl on
  `input_device`, `uinput_device` for combined-node mirroring,
  `proc_input`, sysfs reads (DRM dpms / backlight / power-supply pen
  detection), bluedroid read for BT-pen detection, full access to
  `opensungd_data_file`, and `am broadcast` execution
  (`system_file`/`shell_exec`/`app_process_exec` `execute_no_trans` +
  binder to system_server) for the hover channel to the manager app.
- `system_app` (the manager app as `android.uid.system`): read/write
  on `opensungd_data_file` so it can edit config/menu/exclude and
  write the control file with no root.

**First-boot bring-up note**: this policy was written from the
daemon's documented behaviour, not yet denial-driven on hardware.
If the log shows `avc: denied` for `opensungd` (most likely
candidates: the `am` broadcast path or a sysfs label variant), grab
`adb logcat -b events` / `dmesg` denials and extend
`sepolicy/opensungd.te` — do not ship a permissive build to fix them.
The device-side GO/NO-GO check is the daemon's own self-test:
`opensungd -d` must classify `sec_e-pen` (PEN) and `fts_ts` (TOUCH)
and report `grab self-test: ok`; the status file and
`/data/vendor/opensung/opensungd.log` say why not if it doesn't.

## Coming from the Magisk module

If you currently run PalmRejectionFix/Opensung as a Magisk module on
the old LineageOS build, **remove the module before flashing this
ROM** (and Format data is required for the ROM switch anyway, which
removes `/data/adb` with it). Running both would mean two daemons
fighting over the same evdev nodes — the ROM daemon grabs as root
from init, the module as Magisk root; last grabber wins and touch
behaviour gets confusing. Your `config.conf` settings do not carry
over the Format data; re-set them in the manager app (first boot
seeds upstream defaults).

KernelSU/APatch users rooting this ROM afterwards: the module is
already in the ROM, flashing `opensung-*.zip` on top would double it
up — don't.

## Diagnostics (ROM paths)

```sh
# classify devices + grab self-test (no root shell needed via adb root /
# Developer options -> Rooted debugging, or on-device via the app's Status)
opensungd -d
# live log
tail -f /data/vendor/opensung/opensungd.log
# 20 s trace: hover pen, tap with finger, read the summary
opensungd -t 20
# manager: Settings tab -> Status shows daemon, cursor overlay, pen files
```

Everything else (config keys, pen types, exceptions, combined-node
uinput mirroring, screen-off/stale-release safety rails) is upstream
behaviour and documented in the PalmRejectionFix README.
