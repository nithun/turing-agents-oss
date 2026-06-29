# Skill: daemon-auth — macOS launchd headless-credential playbook

**Skill ID:** daemon-auth  
**Created:** 2026-06-25  
**Evidence:** IX-019 (3-day silent 401), B-034  
**Status:** active

---

## The problem

A launchd LaunchAgent job on macOS runs in a restricted session that:

1. Cannot read the **login Keychain** — where `claude` stores its OAuth token by default.
2. Does **not inherit** the user's shell environment (PATH, exported vars, etc.).

Result: every headless `claude -p` call exits 401 "Failed to authenticate", while `launchctl list` shows the job as "loaded" and ticking normally. The job appears enabled but does nothing useful.

This is the failure mode that caused the Turing Agents daemon to silently 401 for ~3 days (IX-019).

---

## The fix: `~/.turing-agents/daemon.env`

Supply an explicit headless credential in a private env file that `evolve.sh` sources before calling `claude`:

```
# ~/.turing-agents/daemon.env   (chmod 600 — never commit)
export CLAUDE_CODE_OAUTH_TOKEN="your-token-here"
# OR
# export ANTHROPIC_API_KEY="sk-ant-..."
```

`evolve.sh` already handles sourcing this file and emitting a WARN if it is absent.

---

## How to mint a headless token (Claude Pro/Max subscription)

```bash
claude setup-token
# Follow the prompts; copy the printed token
echo 'export CLAUDE_CODE_OAUTH_TOKEN="<the token>"' >> ~/.turing-agents/daemon.env
chmod 600 ~/.turing-agents/daemon.env
```

For API-key users:
```bash
echo 'export ANTHROPIC_API_KEY="sk-ant-..."' >> ~/.turing-agents/daemon.env
chmod 600 ~/.turing-agents/daemon.env
```

---

## How to verify the daemon is actually authenticating

Do NOT rely on `launchctl list` or the job being loaded — those only prove the process starts, not that it authenticates.

**The correct check:** look for a successful evolve line in `launchd.out.log`:

```bash
grep "framework evolved" .claude/daemon/launchd.out.log
```

A healthy daemon produces a line like:
```
[2026-06-25 17:34:37] framework evolved: 1 new commit(s).
```

If you see only:
```
WARN: no headless credential (CLAUDE_CODE_OAUTH_TOKEN / ANTHROPIC_API_KEY).
```
or:
```
curator run exited rc=1
```
...the daemon is ticking but not authenticating. Apply the fix above.

**Kickstart to test immediately** (don't wait for the next tick):
```bash
launchctl kickstart -k gui/$(id -u)/com.turing-agents.curator
sleep 30
tail .claude/daemon/launchd.out.log
```

---

## Keychain constraint — why you can't just "unlock the Keychain"

The login Keychain is locked for background agents by macOS security policy (TCC + Keychain ACLs). The only reliable fix is an explicit out-of-Keychain credential. Do not attempt to unlock the Keychain from launchd — it either fails silently or requires disabling SIP.

---

## Security checklist

- `daemon.env` must be `chmod 600` (user-readable only).
- `daemon.env` must be outside the git repo (placed in `~/.turing-agents/`, which is in `.gitignore`).
- `install.sh --daemon` scaffolds the file path and prints the auth step if the file is missing.
- Never commit a token or API key; rotate if accidentally exposed.

---

## Related

- `ACTIVATING-THE-DAEMON.md` — full daemon setup guide with the "Headless authentication" section.
- `scripts/evolve.sh` — the daemon runner; sources `daemon.env` and emits the WARN.
- `scripts/install.sh --daemon` — scaffolds `daemon.env` path and launchd plist.
- L-012 (lessons.md) — launchd must run from a non-TCC-protected path.
- L-013 (lessons.md) — never assume a loaded job is actually authenticating; verify via `launchd.out.log`.
- B-034 (backlog.md) — the backlog row that tracked this skill's creation.
