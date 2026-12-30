# IM & Messenger Integration Guide

AgentBox intentionally decouples **agent orchestration** from **messaging channels**. Out of the box, everything runs over SSH/terminal and the local `boxlive` web UI. When you want to control your box from your phone, plug in any IM bridge via `notify.hook_cmd` in `~/.agentbox/config.toml`.

## How the Pluggable Hook Works

Whenever a background turn in `agent-runner` or a `waitfor` watcher completes, AgentBox executes `[notify].hook_cmd` with these environment variables:

- `AGENTBOX_EVENT` — `turn_complete`, `until`, `fail`, `change`, `timeout`, or `lost`
- `AGENTBOX_TITLE` — short summary title
- `AGENTBOX_MESSAGE` — full reply text or watcher output tail
- `AGENTBOX_WINDOW` — logical window name (e.g. `g`, `d`, `claude`)

---

## Option A: Telegram Bot (Direct, Zero Extra Infrastructure)

Create a bot via `@BotFather`, store your token in an untracked environment file (never commit it!), and set:

```toml
[notify]
hook_cmd = '''curl -sS -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendMessage" \
  -d "chat_id=${TELEGRAM_CHAT_ID}" \
  --data-urlencode "text=${AGENTBOX_MESSAGE}" >/dev/null'''
```

## Option B: Feishu / Lark or Slack Incoming Webhook

```toml
[notify]
hook_cmd = '''python3 -c '
import json, os, urllib.request
payload = {"msg_type": "text", "content": {"text": os.environ["AGENTBOX_MESSAGE"]}}
req = urllib.request.Request(
    os.environ["FEISHU_WEBHOOK_URL"],
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
)
urllib.request.urlopen(req, timeout=15)
' '''
```

## Option C: WeChat / Multi-IM via `cc-connect`

If you use a local `cc-connect` bridge (WeChat / Slack / Telegram <-> CLI Agent):

1. Configure custom slash commands in `cc-connect` pointing to AgentBox commands:
   - `/check` -> `boxcheck`
   - `/btw` -> `btw`
   - `/g` / `/d` -> `agent-runner --agent gemini --win g` / `agent-runner --agent deepseek --win d`
2. Set the background delivery hook in `~/.agentbox/config.toml`:
   ```toml
   [notify]
   hook_cmd = 'cc-connect send -p box -s "${CC_SESSION_KEY}" "${AGENTBOX_MESSAGE}"'
   ```
3. Because `agent-runner` waits up to `wait_budget_sec = 150` seconds before detaching, fast replies return inline through `cc-connect` while long tasks finish cleanly in the background and push back via `cc-connect send` without hitting the bridge timeout.

> **Note:** Respect your messaging platform's Terms of Service. Keep all bridge tokens and session IDs inside `chmod 600` environment files outside any Git repository.

## Option D: Phone Access Without Any IM Bridge (Tailscale + `boxlive`)

Install [Tailscale](https://tailscale.com/) on both your Linux box and your phone, then bind `boxlive` to your private Tailscale IP (never `0.0.0.0` on an untrusted network):

```bash
agentbox web --host <your-tailscale-ip> --port 8765
```
