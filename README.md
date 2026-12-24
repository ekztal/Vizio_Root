# Vizio_Root

Enable the stock SSH daemon (`root`) on a **Vizio V655-J09 running firmware
1.720.9.1-1** from a PC on the same LAN.

- **No app to install on the TV** — it uses the built-in hosted web-app slot
  (Conjure Launcher, `NAME_SPACE 4`, `APP_ID 17`).
- **No Kodi, media server or existing hosted page required** — a tiny HTML page
  served by your PC does the whole trigger.
- No CDP, no firmware flashing, no rootfs changes, no app-store account.

> Tested on one V655-J09 (MediaTek MT5691, ViziOS 1.6.1670.1, firmware
> `1.720.9.1-1`, kernel `4.19.71+`). Other models/firmware are unverified — the
> vulnerable handler is version-specific. **Use only on a TV you own.** The
> result is a root shell with the stock default password; see
> [Security](#security).
<img width="661" height="610" alt="image" src="https://github.com/user-attachments/assets/25c4e77a-5755-4a2f-9ff2-ae2ec40f399e" />

## How it works

1. `deploy.py` pairs with the TV (4-digit SmartCast PIN) and launches a page
   (`deploy/root-app.html`) in the TV's hosted web-app slot.
2. The page (running on the TV) gets an app-session token from the unauthenticated
   loopback endpoint `http://127.0.0.1:7346/app/get_auth_token`.
3. It calls the ApplicationController IPC at `http://127.0.0.1:7346/ipc/send`
   with `TOPIC: Install`. The handler joins a caller-supplied filename to its
   package directory and opens it for writing without a containment check; an
   embedded NUL plus a `.snap` suffix makes the path `/tmp/sshd.up`.
4. The stock `sshd.service` (`/apps/sshd/app.sh`, already waiting in
   `inotifywait` on `/tmp`) sees `/tmp/sshd.up` and starts
   `/apps/sshd/app/usr/sbin/sshd` with `PermitRootLogin yes`.
5. SSH into the TV as `root` with password `root`.

The two conditions that make it a shell rather than just a file write:
`PermitRootLogin yes` and the stock default `root/root` password.

## Quick start

Requirements: a PC with Python 3 on the same LAN as the TV, the TV powered on,
and its IP address (e.g. `192.168.1.17`).

```powershell
# 1. allow the TV to reach this PC on the page port (admin PowerShell)
New-NetFirewallRule -DisplayName "Vizio root deploy (8099)" -Direction Inbound `
  -Protocol TCP -LocalPort 8099 -RemoteAddress <TV_IP> -Action Allow

# 2. pair, serve the page, launch it, wait for sshd
cd deploy
python deploy.py --tv <TV_IP> --port 8099
```

(Or double-click `deploy/Deploy Root.cmd` and type the TV IP.)

- `deploy.py` starts pairing: the TV shows a **4-digit PIN** — enter it at the
  `PIN:` prompt.
- It serves `root-app.html`, calls `PUT /app/launch` (NS 4 / APP ID 17) with the
  page URL, and waits for port 22.
- The TV shows a **“Vizio root trigger”** page while the page runs.
- When port 22 is open:

```bash
ssh root@<TV_IP>          # password: root
id                        # uid=0(root) gid=0(root) groups=0(root)
sed -n '/^Uid:/p;/^Gid:/p' /proc/self/status   # Uid: 0 0 0 0
```

## After a reboot

Root is **per-boot**: `/tmp` is tmpfs, so `/tmp/sshd.up` disappears and
`sshd.service` waits again. Run the same deploy command again. The pairing token
is cached in `deploy/tv-session.json`, so no PIN is needed unless the token
became stale (the script will detect and re-pair). `--no-pair` forces token-only.

To make sshd start automatically on every boot you would need
`/apps/sshd/devmode` (checked by `/apps/sshd/app.sh`) — that lives on the
read-only rootfs and is **not** part of this repo's steps.

## Files

```
README.md
LICENSE
deploy/
  root-app.html        the page the TV runs (does the IPC write itself)
  deploy.py            pair + serve + launch + wait for port 22
  Deploy Root.cmd      double-click wrapper for Windows
docs/
  DEPLOY.md            detailed step-by-step, troubleshooting, verification
  WRITEUP.md           technical writeup: IPC, path traversal, sshd trigger
tools/
  netcheck.py          find the dynamic Conjure CDP port (optional alternative path)
  tv_cdp.py            minimal CDP WebSocket client
  trigger_sshd.py      CDP-based trigger (alternative to the standalone page)
  ssh_try.py           paramiko root/root check + UID verification
.gitignore
```

`deploy/` is the whole exploit. `tools/` is the earlier CDP-based path used
during the investigation (only needed if you want to look at the page or
debug).

## Security

- When sshd is running, TCP 22 on the TV accepts `root` / `root` from the LAN.
  Change root's password and/or disable password authentication (a key in
  `/vendor/data/root/.ssh/authorized_keys` works — `AuthorizedKeysFile` in
  `/apps/sshd/app/etc/ssh/sshd_config`) when you are done.
- Rebooting the TV stops sshd and closes port 22.
- The IPC write is reachable from any hosted web page on the TV. That is the
  vulnerability; there is no setting to patch it from the user side.
- Do not leave `deploy.py` serving after setup; stop it with Ctrl+C.
- No vendor credentials, device serial numbers, MAC addresses, keys or tokens
  are included in this repository.

## Credits / background

The ApplicationController `Install` path-traversal idea and the
`/tmp/sshd.up` trigger come from the owner-operated case study
[Alexflo98/Vizio-Root](https://github.com/Alexflo98/Vizio-Root) for a V505-G9
(MG186, firmware 2.600.596.0-10). This repository adapts the approach to the
V655-J09 / 1.720.9.1-1 and documents a standalone deployment: the earlier study
used a host page and a vendor factory credential; here the page is
self-contained, the loopback app token is sufficient, and the stock default
`root/root` login completes the shell.

See [docs/WRITEUP.md](docs/WRITEUP.md) for the technical details and
[docs/DEPLOY.md](docs/DEPLOY.md) for a full walkthrough.

## License

MIT — see [LICENSE](LICENSE).
