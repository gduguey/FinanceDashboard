#!/usr/bin/env bash
# PostToolUse hook: format the one file an agent just edited, with the same
# formatter CI checks (ruff for Python, Biome for web/). Never blocks.
file=$(jq -r '.tool_input.file_path // empty' 2>/dev/null)
root="${CLAUDE_PROJECT_DIR:-.}"
case "$file" in
  *.py)
    cd "$root" && uv run --quiet ruff format --quiet "$file" >/dev/null 2>&1 ;;
  "$root"/web/*.ts|"$root"/web/*.tsx|"$root"/web/*.js|"$root"/web/*.json|"$root"/web/*.css)
    cd "$root/web" && npx --no-install biome format --write "$file" >/dev/null 2>&1 ;;
esac
exit 0
