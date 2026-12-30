#!/usr/bin/env bash
# install.sh — user-space installer for AgentBox (zero root privileges required).
# Links bin/* into ~/.local/bin and initializes ~/.agentbox/config.toml if absent.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DEST="${AGENTBOX_BIN_DIR:-$HOME/.local/bin}"
CFG_DIR="${AGENTBOX_HOME:-$HOME/.agentbox}"

mkdir -p "$BIN_DEST" "$CFG_DIR/state" "$CFG_DIR/skills" "$CFG_DIR/memory"

echo "Installing AgentBox commands into $BIN_DEST ..."
for f in agentbox agent-runner agent-sync heavy waitfor btw boxcheck boxlive; do
  chmod +x "$REPO_DIR/bin/$f"
  ln -sf "$REPO_DIR/bin/$f" "$BIN_DEST/$f"
done

if [ ! -f "$CFG_DIR/config.toml" ]; then
  cp "$REPO_DIR/config.example.toml" "$CFG_DIR/config.toml"
  echo "Created starter config: $CFG_DIR/config.toml"
else
  echo "Keeping existing config: $CFG_DIR/config.toml"
fi

if [ ! -f "$CFG_DIR/memory/MEMORY.md" ]; then
  cp "$REPO_DIR/examples/workspace/memory/MEMORY.md" "$CFG_DIR/memory/MEMORY.md"
  echo "Created starter memory index: $CFG_DIR/memory/MEMORY.md"
fi

echo ""
echo "Done! Make sure $BIN_DEST is in your PATH, then run:"
echo "  agentbox doctor"
echo "  agentbox status"
echo "  agentbox sync --verbose"
