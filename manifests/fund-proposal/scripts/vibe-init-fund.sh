#!/bin/bash
# vibe-init-fund: 基金本子项目初始化脚本

set -e

# 获取 manifest 源路径
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MANIFEST_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="${1:-.}"
mkdir -p "$PROJECT_ROOT"
cd "$PROJECT_ROOT"

echo "Initializing Fund Proposal project (Fund_Craft_Pro) from: $MANIFEST_DIR"

# 1. 创建项目目录结构
mkdir -p draft outline refs assets final rules/fund-proposal/rules rules/fund-proposal/references rules/fund-proposal/commands rules/fund-proposal/scripts

# 2. 复制核心配置文件
[ ! -f CLAUDE.md ] && cp "$MANIFEST_DIR/CLAUDE.md" CLAUDE.md && echo "Created CLAUDE.md"
[ ! -f AGENTS.md ] && cp "$MANIFEST_DIR/AGENTS.md" AGENTS.md && echo "Created AGENTS.md"
[ ! -f MANIFEST.md ] && cp "$MANIFEST_DIR/MANIFEST.md" MANIFEST.md && echo "Created MANIFEST.md"
# 普通 Markdown 规则和参考资料：保留用户已有文件。
[ -e rules/fund-proposal/rules/fund-proposal.md ] || cp "$MANIFEST_DIR/rules/fund-proposal.md" rules/fund-proposal/rules/fund-proposal.md
for file in "$MANIFEST_DIR"/references/* "$MANIFEST_DIR"/scripts/render_workflow.py; do
    [ -e "rules/fund-proposal/references/$(basename "$file")" ] || cp "$file" rules/fund-proposal/references/
done
for file in "$MANIFEST_DIR/scripts/fund_documents.py" "$MANIFEST_DIR/scripts/fund_fields.lua"; do
    [ -e "rules/fund-proposal/scripts/$(basename "$file")" ] || cp "$file" rules/fund-proposal/scripts/
done
[ -d rules/fund-proposal/templates ] || cp -R "$MANIFEST_DIR/templates" rules/fund-proposal/templates
[ -e rules/fund-proposal/commands/COMMANDS.md ] || cp "$MANIFEST_DIR/commands/COMMANDS.md" rules/fund-proposal/commands/

# 4. 创建初始大纲文件
[ ! -f outline/skeleton.md ] && touch outline/skeleton.md
[ ! -f outline/innovations.md ] && touch outline/innovations.md
[ ! -f outline/key_problems.md ] && touch outline/key_problems.md

echo "------------------------------------------------"
echo "基金本子项目初始化成功！"
echo "请在对话框中输入 /init 开始您的撰写之旅。"
echo "------------------------------------------------"
