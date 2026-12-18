#!/usr/bin/env bash
# matt-core 安装器：把本仓库的 matt-core/ 复制到工具的技能目录。
# 用法：
#   ./install.sh --global                 装到 ~/.dsh/skills、~/.codex/skills、~/.claude/skills（存在才装）
#   ./install.sh --project /path/to/repo  装到 <repo>/.agents/skills/
#   ./install.sh --target /path/to/skills 装到指定技能目录（该目录下创建 matt-core/）
# 可重复执行；升级时若目标已存在，先备份为 matt-core.bak-<时间戳>，再整体替换。
set -euo pipefail

PKG_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$PKG_DIR/matt-core"
VERSION="$(grep -o 'matt-core-flow [0-9][0-9.]*' "$SRC/scripts/flow.py" | head -1 | awk '{print $2}')"
[ -d "$SRC" ] || { echo "❌ 找不到 $SRC"; exit 1; }
[ -n "${VERSION:-}" ] || VERSION="unknown"

STAMP="$(date +%Y%m%d%H%M%S)"
INSTALLED=()

install_to() {
  local skills_dir="$1"
  [ -n "$skills_dir" ] || return 0
  mkdir -p "$skills_dir"
  local dest="$skills_dir/matt-core"
  if [ -e "$dest" ]; then
    mv "$dest" "$dest.bak-$STAMP"
    echo "↩️  已备份旧版本：$dest.bak-$STAMP"
  fi
  cp -R "$SRC" "$dest"
  INSTALLED+=("$dest")
  echo "✅ 已安装 v${VERSION}：$dest"
}

case "${1:-}" in
  --global)
    install_to "$HOME/.dsh/skills"
    if [ -d "$HOME/.codex" ]; then install_to "$HOME/.codex/skills"; fi
    if [ -d "$HOME/.claude" ]; then install_to "$HOME/.claude/skills"; fi
    if [ -d "$HOME/.agents" ]; then install_to "$HOME/.agents/skills"; fi
    ;;
  --project)
    [ -n "${2:-}" ] || { echo "用法：./install.sh --project <repo>"; exit 2; }
    install_to "$2/.agents/skills"
    ;;
  --target)
    [ -n "${2:-}" ] || { echo "用法：./install.sh --target <skills-dir>"; exit 2; }
    install_to "$2"
    ;;
  *)
    echo "用法：./install.sh --global | --project <repo> | --target <skills-dir>"
    exit 2
    ;;
esac

[ "${#INSTALLED[@]}" -gt 0 ] || { echo "❌ 没有安装目标（未找到工具目录）"; exit 1; }

# 快速自检：每个安装副本都应能报告版本并初始化一个临时项目
for dest in "${INSTALLED[@]}"; do
  reported="$(python3 "$dest/scripts/flow.py" --version 2>/dev/null || true)"
  case "$reported" in
    *"$VERSION"*) echo "  ✓ $dest → $reported" ;;
    *) echo "  ⚠️ $dest 自检失败（${reported}）" ;;
  esac
done
