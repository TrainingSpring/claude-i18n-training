# Claude Code 中文化方案

把 Claude Code 的 spinner、提示语换成中文，**完全使用 Claude Code 官方支持的配置 key**，无需修改二进制。

## 文件清单

| 文件 | 用途 |
|---|---|
| `chinese-config.json` | 中文化配置（三段 key），可直接合并进 settings.json |
| `install-on-other-mac.sh` | 跨 Mac 一键安装脚本 |
| `patch.py` | **兜底脚本**：万一未来官方移除 spinnerVerbs key，可直接 patch 二进制 |
| `README.md` | 本文件 |

## 它做了什么

向 `~/.claude/settings.json` 写入三个 key：

- `language: "chinese"` — 让 Claude 模型用中文回复
- `spinnerVerbs.mode = "replace"` + 20 个中文动词 — 替换 spinner 的「Incubating...」之类
- `spinnerTipsOverride` — 替换 spinner 旁边的英文提示语为中文

## 当前机器使用

配置已在 `~/.claude/settings.json` 中。**重启 claude** 即生效（当前进程是配置更新前启动的）。

## 在另一台 Mac 上部署

```bash
# 1. 把整个目录拷过去
rsync -av ~/.claude/claude-i18n/ <other-mac>:~/.claude/claude-i18n/

# 2. 在另一台 Mac 上执行安装脚本
ssh <other-mac>
bash ~/.claude/claude-i18n/install-on-other-mac.sh

# 3. 重启 claude
```

脚本会自动：
- 备份现有 `~/.claude/settings.json` 为 `.bak.YYYYMMDD-HHMMSS`
- 把三段中文化配置合并进去（不影响 env / permissions / theme 等其它 key）
- 幂等：可反复运行

## 修改翻译

直接编辑 `chinese-config.json`，再跑一次 `install-on-other-mac.sh`（或在源机器上用 `/config` 命令改 `~/.claude/settings.json` 后重新导出）。

## 兜底：patch.py

只在以下场景用到：

- 官方移除了 `spinnerVerbs` / `spinnerTipsOverride` 配置 key
- 你想中文化更多本不在配置开放范围内的字符串（如 `(ctrl+o to expand)`、`Reading file` 等）

执行：

```bash
python3 ~/.claude/claude-i18n/patch.py
```

每次 Claude Code 升级后需重跑（升级会重置二进制）。
