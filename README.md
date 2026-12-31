<h1><img src="./docs/assets/logo.svg" alt="AgentBox Logo" width="38" align="absmiddle" /> &nbsp;AgentBox</h1>

[![CI](https://github.com/Mike-xi/agentbox/actions/workflows/ci.yml/badge.svg)](https://github.com/Mike-xi/agentbox/actions/workflows/ci.yml)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](./LICENSE)

**Lightweight multi-CLI AI agent orchestration toolkit built for 2 GB ARM64 home boxes, Raspberry Pis, and low-RAM Linux servers.**

[中文文档 (README.zh-CN.md)](./README.zh-CN.md) · [Architecture](./docs/architecture.md) · [IM & WeChat Bridge Guide](./docs/im-integration.md) · [Low-RAM Survival Stack](./docs/low-ram-tips.md) · [llms.txt](./llms.txt)

![AgentBox overview and architecture](./docs/assets/social-preview.png)

---

Modern multi-agent desktop IDEs (like Orca or Electron-based orchestrators) expect a Mac mini or a 16–32 GB laptop. **AgentBox** takes the opposite Unix-philosophy approach: tiny, zero-dependency Python & Bash tools (~15 MB footprint) that orchestrate **Claude Code**, **Gemini / Antigravity (`agy`)**, **DeepSeek Harness (`dsh`)**, **OpenAI Codex**, **OpenCode**, and **Factory Droid** side by side on a **$15, 2 GB RAM ARM64 TV box or low-end VPS** — driven from SSH, a local Web dashboard, or IM bridges (WeChat via `cc-connect`, Telegram, Feishu/Lark, webhooks).

## Why AgentBox?

- **Runs on 2 GB RAM without OOM-ing** — `heavy` serializes RAM/CPU spikes (`ffmpeg`, LaTeX, Chromium, LibreOffice, builds) via `flock`; `agent-runner` guards against low `MemAvailable` and supports Linux `oom_score_adj` priority tuning.
- **Bring Your Own Subscriptions (BYOS)** — wraps the official CLI agents you already pay for instead of locking you into one vendor or proprietary runtime.
- **Foreground/Background Handoff (`O_EXCL` atomic claim)** — built for IM bridges with strict reply timeouts (~180 s). Fast turns return synchronously; slow turns detach cleanly and push the final answer via a pluggable hook without ever double-sending.
- **Zero Sleep-Polling (`waitfor`)** — replace wasteful agent `sleep` loops with a detached OS watcher (`--until`, `--fail`, `--change`) that wakes your agent when CI, cloud GPU renders, or downloads finish.
- **Shared Brain Across Vendors (`agent-sync`)** — maintain one `AGENTS.md` + `MEMORY.md` + `skills/` folder and atomically content-diff sync it across every agent's isolated workspace (preserving file mtimes so prompt caches stay warm).
- **Built-in `boxlive` Terminal Web Console (~15 MB RAM)** — Claude-Code-inspired live web UI in pure Python stdlib: multi-window tabs with live working/idle dots, `● Tool(args)` + `⎿ output` streaming, `#status` real-time RAM/Swap/Temp/Disk & top-RSS process monitor, dark & warm-paper light themes, mobile-responsive layout over Tailscale, and optional interactive web chat (`--allow-send`).
- **Hackable & Zero Dependencies** — pure Bash + Python 3 standard library. No Electron, no Docker required, no forced cloud account. Read or modify any tool in 5 minutes.

## Live Screenshots (`boxlive` Running on a 2 GB ARM64 Box)

Every screenshot below is captured directly from a real `agentbox web --allow-send` instance running on a 2 GB RAM ARM64 Debian 13 host (zero mockups, sanitized paths only).

### 1. Multi-Window Terminal Stream (Dark Theme)
Switch between agent windows (`#d`, `#g`, etc.) with live status dots, inspect thinking blocks and `● Tool(...)` / `⎿ output` traces in real time, and send prompts directly from the bottom composer:

![boxlive multi-window terminal stream](./docs/assets/boxlive-stream.png)

### 2. Real-Time `#status` Hardware & Telemetry Dashboard (Warm-Paper Light Theme)
360° SVG ring gauges (CPU, Memory with purple `zram` compression arc, SoC Temp, Storage), Load / Network / Uptime tiles, Top processes with micro-bars, and live 24-hour SVG sparklines sampled directly from `/proc` and `/sys`:

![boxlive live hardware status dashboard](./docs/assets/boxlive-status.png)

### 3. Mobile-Responsive View Over Tailscale
Built-in warm-paper light (`#faf9f5`) and dark glass (`#0c0c0c`) themes with touch-friendly tabs so you can monitor 2×2 gauges or steer agents from your phone browser with zero extra app install:

<p align="center">
  <img src="./docs/assets/boxlive-mobile.png" alt="boxlive mobile warm-paper light theme" width="360" />
</p>

## Architecture

```mermaid
flowchart TB
  subgraph Entry["Interfaces (Pluggable)"]
    cli["SSH / Terminal"]
    im["IM Bridge (cc-connect / WeChat / Telegram / Feishu / Webhook)"]
    web["boxlive (Zero-dep Local Web UI :8765)"]
  end

  subgraph Core["AgentBox Toolkit (~15 MB, Pure Bash + Python stdlib)"]
    runner["agent-runner (Multi-window · 150s Handoff · O_EXCL Claim)"]
    sync["agent-sync (Content-Diff AGENTS.md · MEMORY.md · skills/)"]
    heavy["heavy (flock Serial RAM Guard)"]
    waitfor["waitfor (Event-Driven Watcher -> Hook)"]
    btw["btw (Stateless Side Question)"]
    check["boxcheck (Zero-Network Health Check)"]
  end

  subgraph Agents["Isolated CLI Agent Workspaces (BYOS)"]
    a1["Claude Code"]
    a2["Gemini / Antigravity (agy)"]
    a3["DeepSeek Harness (dsh)"]
    a4["Codex / OpenCode / Droid"]
  end

  cli --> Core
  im --> runner
  im --> check
  im --> btw
  web --> Core

  runner --> Agents
  sync --> Agents
  Agents --> heavy
  Agents --> waitfor
  waitfor -. wake hook .-> im
```

## Quick Start

### Option A: Install as an AI Agent Skill (Recommended for Guided Setup)

Let your coding agent (**Claude Code**, **Cursor**, **Codex CLI**, **Gemini CLI**, etc.) audit your target Linux host, install AgentBox, configure RAM guards, and set up `boxlive` for you:

```bash
# Via skills.sh (installs skills/agentbox-server-setup directly from this repo)
npx skills add Mike-xi/agentbox
```

Or install the verified, self-contained free package on **[Agensi.io](https://www.agensi.io/skills/agentbox-multi-agent-setup-for-2gb-linux-raspberry-pi)**.

### Option B: Direct Shell Install on the Linux Host

```bash
git clone https://github.com/Mike-xi/agentbox.git
cd agentbox
./install.sh

# Check detected CLI agents and environment
agentbox doctor

# Single-screen host & agent health check
agentbox status

# Edit your agent profiles & notification hook
nano ~/.agentbox/config.toml

# Sync shared AGENTS.md, MEMORY.md, and skills/ into all configured workspaces
agentbox sync --verbose
```

## Core Commands

### 1. `heavy` — Serialize RAM/CPU Spikes
```bash
# Prefix any memory-hungry command across concurrent agent windows
heavy ffmpeg -i input.mp4 -c:v libx264 output.mp4

# Check whether another agent is currently holding the heavy lock
heavy --status
```

### 2. `waitfor` — Event-Driven Background Watcher
```bash
# Watch a long-running CI run or remote GPU render, then fire your notify hook
waitfor render-job \
  --until "DONE" \
  --fail "Traceback|ERROR" \
  --every 2m \
  --max 3h \
  --note "Download output.mp4 and notify user" \
  -- ssh gpu-host "tail -n 5 /tmp/render.log"

waitfor list
waitfor stop render-job
```

### 3. `agent-sync` — Cross-Agent Shared Memory & Skills
```bash
# Keep Claude, Gemini, DeepSeek, Codex, OpenCode workspaces in sync
# without invalidating prompt caches (writes only when content bytes change)
agentbox sync --verbose
```

### 4. `agent-runner` — Managed Multi-Window Runner with Background Handoff
```bash
# Waits up to 150s synchronously; if still running, detaches cleanly and pushes via hook
agentbox run --agent deepseek --win d "Summarize git log for the past week"

# Inspect status, stop, or view recent JSONL stream
agentbox run --win d --status
agentbox run --win d --history 20
agentbox run --win d --stop
```

### 5. `btw` — Stateless Side Question
```bash
# Ask a quick side question without interrupting or polluting your main session
agentbox btw "What does flock -n return when the lock is already held?"
```

### 6. `boxcheck` & `boxlive` — Status & Local Web Dashboard
```bash
# Plain-text single-screen status (clean on mobile IM)
agentbox status

# Start zero-dependency web dashboard on localhost (or bind your Tailscale IP)
agentbox web --host 127.0.0.1 --port 8765
```

## How Does AgentBox Compare to Orca / OpenClaw?

- **Orca (`stablyai/orca`)** is a feature-rich desktop IDE (Electron) with Git worktree isolation, visual diff review, and mobile apps — awesome on a Mac/PC with 16+ GB RAM when doing heavy multi-worktree software engineering.
- **OpenClaw** is a full autonomous agent runtime and gateway with its own plugin ecosystem.
- **AgentBox** is a featherweight **Unix shell toolkit** (~15 MB RAM, zero external dependencies) designed for **2 GB ARM64 boxes (Phicomm N1, Raspberry Pi, Orange Pi), headless VPSs, and IM-first personal assistants** where every megabyte counts and you want 100% control over every script. They complement each other well: run AgentBox 24/7 on your low-power box, and use Orca on your laptop when coding large repos.

## Frequently Asked Questions (FAQ)

- **Can this really run Claude Code + Gemini + DeepSeek on a 2 GB RAM Raspberry Pi or ARM64 TV box?**
  Yes. AgentBox itself uses ~15 MB RAM, serializes heavy jobs via `heavy` (`flock`), monitors `/proc/meminfo` (`MemAvailable`), and uses Linux `oom_score_adj` so background jobs never starve active turns.
- **Does AgentBox include LLM tokens or require a cloud account?**
  No. It is 100% Bring Your Own Subscription (BYOS) and runs locally on hardware you control.
- **How do I connect WeChat, Telegram, or Feishu/Lark?**
  See [docs/im-integration.md](./docs/im-integration.md). Any bridge or webhook plugs in via `[notify].hook_cmd` in `~/.agentbox/config.toml`.

## Security & Privacy

AgentBox includes a built-in static privacy & secret scanner (`scripts/privacy-audit.py`) to help ensure you never accidentally push API keys, tokens, private IPs, or personal paths when sharing your own setup:

```bash
python3 scripts/privacy-audit.py .
```

## Testing

```bash
python3 -m unittest discover -s tests -v
```

## License

[GNU AGPL-3.0](./LICENSE) — free to use, modify, and self-host; any modified version distributed or operated as a network service must remain open source under AGPL-3.0.
