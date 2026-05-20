#!/usr/bin/env bash
# Claude Code 中文化安装脚本 (跨 Mac 通用).
#
# 作用: 把 chinese-config.json 里的三段配置合并到当前用户的 ~/.claude/settings.json.
#       已存在的 key 会被中文版覆盖, 其它 key (env / permissions / theme 等) 保持不变.
#
# 用法:
#   1) 把整个 ~/.claude/claude-i18n/ 目录拷到新机器上同样位置 (或 scp / rsync).
#   2) bash ~/.claude/claude-i18n/install-on-other-mac.sh
#   3) 重启 claude.
#
# 也可以传一个自定义路径作为 settings.json:
#   bash install-on-other-mac.sh /path/to/settings.json

set -euo pipefail

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
CONFIG_FILE="${SCRIPT_DIR}/chinese-config.json"
SETTINGS_FILE="${1:-$HOME/.claude/settings.json}"

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "错误: 找不到中文配置文件 $CONFIG_FILE" >&2
  exit 1
fi

# 确保目标目录存在
mkdir -p "$(dirname "$SETTINGS_FILE")"

# 如果 settings.json 不存在, 直接用 chinese-config 当骨架
if [[ ! -f "$SETTINGS_FILE" ]]; then
  echo "[新建] $SETTINGS_FILE"
  cp "$CONFIG_FILE" "$SETTINGS_FILE"
  echo "[完成] 重启 claude 即可看到中文界面."
  exit 0
fi

# 备份现有 settings.json (带时间戳, 不覆盖之前的备份)
TS="$(date +%Y%m%d-%H%M%S)"
BACKUP="${SETTINGS_FILE}.bak.${TS}"
cp "$SETTINGS_FILE" "$BACKUP"
echo "[备份] $SETTINGS_FILE -> $BACKUP"

# 用 python 做 JSON 深合并 (chinese-config 覆盖现有 key)
python3 - "$SETTINGS_FILE" "$CONFIG_FILE" <<'PY'
import json
import sys
from pathlib import Path

settings_path = Path(sys.argv[1])
config_path = Path(sys.argv[2])

with settings_path.open('r', encoding='utf-8') as f:
    settings = json.load(f)
with config_path.open('r', encoding='utf-8') as f:
    chinese = json.load(f)

# 顶层覆盖式合并 (这三个 key 是顶层的, 不需要递归 merge)
for key, value in chinese.items():
    settings[key] = value

with settings_path.open('w', encoding='utf-8') as f:
    json.dump(settings, f, ensure_ascii=False, indent=2)
print(f"[合并] 已写入 {len(chinese)} 个中文化配置到 {settings_path}")
PY

echo "[完成] 重启 claude (退出当前会话, 重新输入 claude) 即可看到中文界面."
echo
echo "已合并的 key:"
python3 -c "
import json
data = json.load(open('$CONFIG_FILE','r',encoding='utf-8'))
for k in data: print(f'  - {k}')
"
