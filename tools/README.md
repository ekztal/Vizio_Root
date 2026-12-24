# tools/ — CDP / investigation helpers (optional)

These are the helpers used while investigating the TV. They are **not needed
for the normal standalone deploy** — `deploy/deploy.py` + `deploy/root-app.html`
does everything. Use `tools/` only if you want the alternative CDP path or
debugging.

## `netcheck.py`

Scans high TCP ports for the Conjure debugger's `/json/version` and caches the
port in `tools/.debug-port`.

```bash
python tools/netcheck.py scan
```

The TV must be running a hosted web app (app 17) — that is the only state where
the Conjure debug port is open. Set `VIZIO_TV` to change the TV IP (default
`192.168.1.17`).

## `tv_cdp.py`

Minimal Chrome DevTools Protocol WebSocket client. With `tools/.debug-port`
present, lists the current page target:

```bash
python tools/tv_cdp.py
```

## `trigger_sshd.py`

CDP route: connects to the current hosted page, obtains the loopback app token
(`http://127.0.0.1:7346/app/get_auth_token`), sends the ApplicationController
`APIVersion` + `Install` message that creates `/tmp/sshd.up`, waits for port 22,
then tries `root/root` SSH. Requires an active CDP port (`netcheck.py scan`).

```bash
python tools/trigger_sshd.py
```

## `ssh_try.py`

Connects as `root` with the stock password (`root`) and prints `id`,
`/proc/self/status` Uid/Gid, `uname` and `/`. Needs paramiko:

```bash
pip install paramiko
python tools/ssh_try.py root
```

## Notes

- The CDP port is dynamic: it changes every time the Conjure browser restarts
  (for example after an app launch or a reboot). Re-run `netcheck.py scan`.
- These helpers only do the same IPC write as `deploy/root-app.html`; they do
  not modify firmware or settings.
