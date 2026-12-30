# Low-RAM Tool Stack for 2 GB ARM64 Boxes

When running AI agents on a 2 GB RAM Linux box, replacing heavy traditional tools with modern lightweight equivalents frees hundreds of megabytes of RAM and cuts latency from minutes to under a second.

## Recommended Drop-in Replacements

1. **Document & Math Typesetting: `typst` instead of full `TeX Live / XeLaTeX`**
   - `typst` compiles rich Chinese/English documents and math formulas to PDF or PNG in **~0.7 s** with minimal memory.
   - Reserve `xelatex` (wrapped in `heavy`) only when a strict LaTeX template is required.

2. **JS-Rendered Web Scraping: `lightpanda` instead of Headless Chromium**
   - Escalate strictly in order:
     1. Static HTML / JSON API -> `curl` (<5 MB RAM)
     2. JS-rendered pages where you only need text/Markdown/DOM -> `lightpanda` (~30 MB RAM)
     3. Visual screenshots, logins, or interactive web apps -> Playwright / Chromium (~600–700 MB RAM, always wrapped in `heavy` and closed immediately after use)

3. **Python Packaging: `uv` instead of `pip` / `conda`**
   - Single static binary, fast dependency resolution, low peak memory, supports isolated one-off scripts via `uv run --with ...`.

4. **Cloud GPU Offload for Heavy Work**
   - Never train models, render 3D scenes, or transcode long videos on a 2 GB ARM64 CPU.
   - Dispatch heavy jobs to remote GPU notebooks/hosts (e.g., Kaggle GPUs, Google Colab, or a remote SSH box) and pair them with `waitfor` so the low-power box acts purely as an always-on orchestrator.

5. **On-Demand Heavy Services**
   - Use systemd socket activation or manual start/stop for JupyterLab, VNC virtual desktops, or local databases so idle RAM stays below ~500 MB.
