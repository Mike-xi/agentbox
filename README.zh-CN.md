<h1><img src="./docs/assets/logo.svg" alt="AgentBox Logo" width="38" align="absmiddle" /> &nbsp;AgentBox（中文文档）</h1>

[![CI](https://github.com/Mike-xi/agentbox/actions/workflows/ci.yml/badge.svg)](https://github.com/Mike-xi/agentbox/actions/workflows/ci.yml)
[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](./LICENSE)

**面向 2 GB 内存 ARM64 盒子、树莓派与低配 Linux 服务器的多平台 CLI Agent 轻量调度工具箱。**

[English README](./README.md) · [架构设计](./docs/architecture.md) · [微信 / IM 通道接入指南](./docs/im-integration.md) · [2GB 低配机轻量工具栈](./docs/low-ram-tips.md) · [llms.txt](./llms.txt)

![AgentBox 架构与特性总览](./docs/assets/social-preview.png)

---

现在主流的多 Agent 编排平台（如 Orca 等 Electron 桌面端）大多面向 Mac mini 或 16GB+ 内存的电脑。**AgentBox** 走的是完全相反的 **Unix 小工具组合路线**：零第三方依赖（纯 Bash + Python 标准库，常驻仅 ~15 MB 内存），让你在一台几十块钱的 **2 GB 内存 ARM64 电视盒子（如斐讯 N1）或低配 VPS** 上，稳定并行托管 **Claude Code、Gemini / Antigravity (`agy`)、DeepSeek Harness (`dsh`)、OpenAI Codex、OpenCode、Factory Droid** 等多平台 CLI Agent，并通过 SSH、本地 Web 面板或微信 / Telegram / 飞书等 IM 桥接随时遥控。

## 实机截图（2 GB ARM64 盒子 `boxlive` 真实运行画面）

以下 3 张均为在本机 2 GB ARM64 Debian 13 盒子上直接启动 `agentbox web --allow-send` 截取的真实界面（非手绘假图，仅做路径脱敏）。

### 1. 类终端多窗口实时会话流（深色模式）
顶栏按窗口（`#d`、`#g` 等）带状态呼吸灯切换，实时查看思考过程、`● Tool(...)` 工具调用与 `⎿` 返回结果，底部可直接输入指令（`--allow-send`）：

![boxlive 多窗口实时终端会话流](./docs/assets/boxlive-stream.png)

### 2. `#status` 实时硬件表盘与趋势监控（暖纸白浅色主题）
360° 环形表盘（CPU、内存 + 紫色 `zram` 压缩段、SoC 温度、存储）、负载/实时网速/运行时长磁贴、内存占用 Top 进程微条，以及直采 `/proc` 与 `/sys` 的 24 小时 SVG 曲线图：

![boxlive 2GB ARM64 盒子实时硬件监控面板](./docs/assets/boxlive-status.png)

### 3. 手机浏览器原生适配（配合 Tailscale 随时看）
内置暖纸白（`#faf9f5`）与深黑玻璃（`#0c0c0c`）双主题，手机端自动切换为 2×2 环形表盘与单列磁贴，无需额外装 App：

<p align="center">
  <img src="./docs/assets/boxlive-mobile.png" alt="boxlive 手机端暖白浅色主题实机截图" width="360" />
</p>

## 核心亮点

1. **内置 `boxlive` 类终端实时 Web 控制台（~15 MB 内存，零依赖）**
   - 纯 Python 标准库实现，仿 Claude Code 终端美学（深黑 / 暖白双主题、移动端原生适配），支持多窗口实时会话流、工具调用展开、`#status` 硬件与进程监控、以及可选的浏览器直发对话（`--allow-send`）。
2. **2 GB 低内存防爆机制（`heavy` + 内存守卫）**
   - `heavy` 用 `flock` 把吃内存/CPU 的重活（`ffmpeg`、LaTeX、LibreOffice、Chromium、TTS、编译）跨窗口自动排队，彻底告别多窗口并发 OOM。
   - `agent-runner` 内置 `/proc/meminfo` 可用内存检查与 Linux `oom_score_adj` 优先级控制。
3. **自带订阅（BYOS），不锁死厂商**
   - 直接驱动你本机已登录的官方 CLI Agent，把不同厂商的模型统一放进一套窗口路由体系里。
4. **150 秒前台 / 后台无缝交接（`O_EXCL` 原子抢占）**
   - 专门解决微信/IM 桥接的命令超时限制：150 秒内答完直接同步回复；超时自动切后台继续跑，完成后通过可插拔 Webhook / `cc-connect` 推送结果，并用 `O_EXCL` 锁文件保证绝不重复发两遍。
5. **告别死等轮询（`waitfor`）**
   - 后台盯住任何远程渲染、云端 GPU 任务或 GitHub Actions CI（支持 `--until` / `--fail` / `--change`），条件满足自动触发回调唤醒，不白烧 Agent 轮次。
6. **跨平台共享记忆与技能库（`agent-sync`）**
   - 一份 `AGENTS.md` + `MEMORY.md` + `skills/`，按内容比对原子同步给 Claude / Gemini / DeepSeek / Codex / OpenCode 等独立工作区（内容未变不改 `mtime`，防止 Prompt Cache 失效）。
7. **高度可魔改、零重型依赖**
   - 每个工具都是几百行清晰脚本，没有任何闭源黑盒或强制云账号，几分钟就能按自己的习惯改出顺手功能。

## 快速上手

### 方式一：作为 AI Agent Skill 一键安装（推荐，让你的 Agent 自动引导部署）

让 **Claude Code、Cursor、Codex CLI、Gemini CLI** 等 Agent 自动检测目标 Linux 主机配置、完成部署、设置内存守卫与 `boxlive` 面板：

```bash
# 通过 skills.sh 直接从本仓库安装 skills/agentbox-server-setup
npx skills add Mike-xi/agentbox
```

也可以在 **[Agensi.io 免费安装已通过安全审核的自包含 Skill 包](https://www.agensi.io/skills/agentbox-multi-agent-setup-for-2gb-linux-raspberry-pi)**。

### 方式二：在 Linux 主机上直接命令行安装

```bash
git clone https://github.com/Mike-xi/agentbox.git
cd agentbox
./install.sh

# 1. 检查本机已安装的 CLI Agent 与依赖
agentbox doctor

# 2. 查看一屏主机与 Agent 健康状态（纯文本，适合手机 IM 阅读）
agentbox status

# 3. 编辑你的 Agent 配置与回调钩子
nano ~/.agentbox/config.toml

# 4. 将主工作区的规则、MEMORY.md 和 skills 同步到各 Agent 工作区
agentbox sync --verbose
```

## 常用命令一览

- **重活排队防 OOM**：
  ```bash
  heavy ffmpeg -i in.mp4 -c:v libx264 out.mp4
  heavy --status
  ```
- **后台盯任务并自动回调**：
  ```bash
  waitfor gpu-render --until "DONE" --fail "Error|Traceback" --every 2m --max 3h \
    --note "拉取成片并通知我" -- ssh gpu-box "tail -n 5 /tmp/job.log"
  waitfor list
  waitfor stop gpu-render
  ```
- **在托管窗口里运行任意 CLI Agent**：
  ```bash
  agentbox run --agent deepseek --win d "总结最近一周的提交记录"
  agentbox run --win d --status
  agentbox run --win d --history 20
  ```
- **不打断主任务的无状态旁路提问**：
  ```bash
  agentbox btw "GNU sort 怎么按第 2 列数字倒序排？"
  ```
- **零依赖本地状态与会话直播面板（支持 Tailscale 手机访问）**：
  ```bash
  agentbox web --host 127.0.0.1 --port 8765
  ```

## 与 Orca / OpenClaw 的定位区别

- **Orca** 适合在 16GB+ 内存的电脑上做多 Git Worktree 并行写代码与 Diff 审阅。
- **AgentBox** 适合部署在 **2 GB 内存 ARM64 盒子 / 树莓派 / 低配 VPS** 上做 24 小时常驻个人助理与多平台 CLI 调度壳，极度省内存且完全开放定制。两者完全可以互补：日常常驻交给盒子上的 AgentBox，重度写大项目时在主力电脑上开 Orca。

## 隐私与安全自检

仓库内置静态脱敏扫描脚本，建议每次提交自己的魔改配置前运行一遍，防止误把密钥、私有 IP 或个人路径推上 GitHub：

```bash
python3 scripts/privacy-audit.py .
```

## 运行测试

```bash
python3 -m unittest discover -s tests -v
```

## 开源协议

[GNU AGPL-3.0](./LICENSE) —— 个人学习、修改、自托管完全免费；若基于本项目修改并分发或对外提供网络服务，须同样以 AGPL-3.0 开源修改后的源码。
