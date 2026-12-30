# AgentBox Architecture & 2 GB ARM64 Survival Patterns

Running multiple AI coding agents concurrently on a 2 GB RAM ARM64 single-board computer (such as a Phicomm N1, Orange Pi, or Raspberry Pi) exposes engineering bottlenecks that never show up on a 32 GB laptop. AgentBox encodes five battle-tested patterns to keep a low-RAM box fast, responsive, and crash-free.

## 1. Exclusive Heavy-Job Serialization (`heavy`)

When two or three agent windows run simultaneously, each CLI process already consumes ~150–300 MB of RSS. If two agents invoke `ffmpeg`, `chromium`, `xelatex`, or `libreoffice` at the same time, the host immediately thrashes Swap or triggers the Linux OOM killer.

`heavy` wraps any expensive command in an OS-level `flock(1)` exclusive lock:
- Only one heavy job executes at a time; others queue transparently without failing.
- `heavy --status` inspects the non-blocking lock (`flock -n`) and prints who currently owns it.
- Because the lock is held by a file descriptor, the OS kernel automatically releases it even if a process crashes or receives `SIGKILL`.

## 2. Foreground / Background Handoff with Atomic `O_EXCL` Claim (`agent-runner`)

Most IM bridges (WeChat bridges, webhook bots, slash-command handlers) enforce a hard HTTP or RPC timeout (commonly 60–180 seconds). Agent tasks frequently take 3–15 minutes.

`agent-runner` decouples execution from delivery:
1. Forks a detached session-leader worker (`os.setsid()`) to run the CLI agent.
2. Parent waits up to `wait_budget_sec` (default 150 s).
3. Whichever side finishes first attempts `os.open(claim_file, O_CREAT | O_EXCL | O_WRONLY)`:
   - **Fast turn (<150 s)**: Foreground wins the atomic `O_EXCL` claim and prints the reply straight back to the caller. Background sees `EEXIST` and stays silent.
   - **Long turn (>150 s)**: Foreground prints an immediate "still working in background" notice and exits cleanly before the IM bridge times out. When the detached worker completes later, it wins the `O_EXCL` claim and pushes the final answer through `notify.hook_cmd`.

Result: zero dropped turns, zero duplicate messages, zero IM timeout errors.

## 3. Linux `oom_score_adj` & `MemAvailable` Guard

On 2 GB hosts, keeping warm/standby CLI processes alive dramatically cuts cold-start latency (from ~5–16 s down to <0.5 s), but idle standby processes must never starve active work.

- Before spawning background or standby workers, read `MemAvailable` from `/proc/meminfo` (`standby_min_mb` / `standby_keep_mb`).
- Assign idle standby workers a high Linux `/proc/<pid>/oom_score_adj` (e.g. `700`–`900`), while active user tasks remain at `0`. If RAM ever spikes unexpectedly, the kernel cleanly reaps idle standby processes first instead of killing an active session or the IM gateway.

## 4. Content-Diff Atomic Workspace Sync (`agent-sync`)

When using Claude Code, Antigravity (`agy`), DeepSeek Harness (`dsh`), Codex, and OpenCode on the same host, duplicating instructions and memory across folders quickly drifts out of sync.

`agent-sync` keeps one primary workspace as the source of truth:
- Symlinks shared `skills/` and `memory/` into every secondary agent workspace.
- Generates each workspace's `AGENTS.md` by combining shared rules + `MEMORY.md` index + agent-specific header.
- **Cache-friendly writes**: reads the existing target file first and only writes (via `tmp` + `os.replace`) when bytes actually differ. Preserving `mtime` avoids needlessly invalidating LLM prompt caches on hourly sync ticks.

## 5. Event-Driven Watchers Instead of Sleep Loops (`waitfor`)

Polling inside an agent's shell (`while true; do sleep 60; ...; done`) wastes context, blocks the window, and often gets killed by command timeouts.

`waitfor` runs as a tiny (<15 MB) detached Python daemon that checks a command every `--every` interval against `--until`, `--fail`, or `--change`, logs compact status for `boxlive`, and invokes the configured wake hook only when something actually happens.
