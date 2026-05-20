#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Claude Code CLI 中文化补丁 (idempotent binary patcher).

约束:
  - 替换后字节数必须等于原字节数, 中文不足处用尾随空格补齐.
  - 所有字符串都嵌在 Bun 编译产物 claude.exe 中, 偏移敏感, 不能改变长度.

策略:
  - 首次运行: 备份原始 claude.exe -> claude.exe.orig.
  - 之后每次运行: 都从 .orig 重新生成已补丁版本 (幂等).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

# ---------- 翻译表 ----------

# 187 个 spinner 动词. 中文不够长时本脚本会自动补尾随空格.
SPINNER_VERBS: dict[str, str] = {
    "Accomplishing": "完成中",
    "Actioning": "执行中",
    "Actualizing": "实现中",
    "Architecting": "架构中",
    "Baking": "烘焙",
    "Beaming": "闪耀",
    "Beboppin'": "摇摆中",
    "Befuddling": "困惑中",
    "Billowing": "翻涌中",
    "Blanching": "焯水中",
    "Bloviating": "废话中",
    "Boogieing": "蹦迪中",
    "Boondoggling": "瞎忙中",
    "Booping": "戳戳",
    "Bootstrapping": "引导中",
    "Brewing": "酝酿",
    "Bunning": "盘髻",
    "Burrowing": "挖洞中",
    "Calculating": "计算中",
    "Canoodling": "腻歪中",
    "Caramelizing": "焦糖化中",
    "Cascading": "级联中",
    "Catapulting": "弹射中",
    "Cerebrating": "用脑中",
    "Channeling": "调和中",
    "Channelling": "调和中",
    "Choreographing": "编舞中",
    "Churning": "翻搅",
    "Clauding": "克劳",
    "Coalescing": "聚合中",
    "Cogitating": "推敲中",
    "Combobulating": "整合中",
    "Composing": "编排中",
    "Computing": "计算中",
    "Concocting": "调制中",
    "Considering": "考虑中",
    "Contemplating": "凝思中",
    "Cooking": "烹饪",
    "Crafting": "雕琢",
    "Creating": "创建",
    "Crunching": "嘎吱嚼",
    "Crystallizing": "结晶中",
    "Cultivating": "培育中",
    "Deciphering": "破译中",
    "Deliberating": "斟酌中",
    "Determining": "判定中",
    "Dilly-dallying": "拖拖拉拉",
    "Discombobulating": "迷糊中",
    "Doing": "做",
    "Doodling": "涂鸦",
    "Drizzling": "淅沥沥",
    "Ebbing": "退潮",
    "Effecting": "生效中",
    "Elucidating": "阐释中",
    "Embellishing": "修饰中",
    "Enchanting": "施法中",
    "Envisioning": "构想中",
    "Evaporating": "蒸发中",
    "Fermenting": "发酵中",
    "Fiddle-faddling": "瞎折腾",
    "Finagling": "设法中",
    "Flambéing": "焰烧",
    "Flibbertigibbeting": "喋喋不休",
    "Flowing": "流动",
    "Flummoxing": "迷糊中",
    "Fluttering": "飘动中",
    "Forging": "锻造",
    "Forming": "成形",
    "Frolicking": "嬉戏中",
    "Frosting": "撒糖",
    "Gallivanting": "瞎逛中",
    "Galloping": "疾驰中",
    "Garnishing": "点缀中",
    "Generating": "生成中",
    "Gesticulating": "比划中",
    "Germinating": "萌发中",
    "Gitifying": "Git化",
    "Grooving": "律动",
    "Gusting": "阵风",
    "Harmonizing": "调和中",
    "Hashing": "哈希",
    "Hatching": "破壳",
    "Herding": "放牧",
    "Honking": "鸣笛",
    "Hullaballooing": "喧闹中",
    "Hyperspacing": "跃迁中",
    "Ideating": "构思",
    "Imagining": "想象中",
    "Improvising": "即兴中",
    "Incubating": "孵化中",
    "Inferring": "推断中",
    "Infusing": "浸泡",
    "Ionizing": "电离",
    "Jitterbugging": "摇摆舞",
    "Julienning": "切丝中",
    "Kneading": "揉面",
    "Leavening": "发面中",
    "Levitating": "悬浮中",
    "Lollygagging": "磨蹭中",
    "Manifesting": "呈现中",
    "Marinating": "腌渍中",
    "Meandering": "漫步中",
    "Metamorphosing": "蜕变中",
    "Misting": "起雾",
    "Moonwalking": "太空步",
    "Moseying": "闲逛",
    "Mulling": "琢磨",
    "Mustering": "召集中",
    "Musing": "冥想",
    "Nebulizing": "雾化中",
    "Nesting": "筑巢",
    "Newspapering": "翻报纸中",
    "Noodling": "瞎想",
    "Nucleating": "成核中",
    "Orbiting": "环绕",
    "Orchestrating": "编排中",
    "Osmosing": "渗透",
    "Perambulating": "漫游中",
    "Percolating": "渗滤中",
    "Perusing": "细读",
    "Philosophising": "思辨中",
    "Photosynthesizing": "光合作用中",
    "Pollinating": "授粉中",
    "Pondering": "沉思中",
    "Pontificating": "高谈中",
    "Pouncing": "扑击",
    "Precipitating": "沉淀中",
    "Prestidigitating": "变戏法中",
    "Processing": "处理中",
    "Proofing": "醒面",
    "Propagating": "传播中",
    "Puttering": "鼓捣中",
    "Puzzling": "解谜",
    "Quantumizing": "量子化中",
    "Razzle-dazzling": "炫目中",
    "Razzmatazzing": "喧嚣中",
    "Recombobulating": "复原中",
    "Reticulating": "网格化中",
    "Roosting": "栖息",
    "Ruminating": "反刍中",
    "Sautéing": "翻炒",
    "Scampering": "蹦跶中",
    "Schlepping": "拖运中",
    "Scurrying": "急跑中",
    "Seasoning": "调味中",
    "Shenaniganing": "捣蛋中",
    "Shimmying": "扭摆中",
    "Simmering": "文火炖",
    "Skedaddling": "溜走中",
    "Sketching": "起草中",
    "Slithering": "蜿蜒中",
    "Smooshing": "揉捏中",
    "Sock-hopping": "跳跳中",
    "Spelunking": "探洞中",
    "Spinning": "旋转",
    "Sprouting": "发芽中",
    "Stewing": "炖煮",
    "Sublimating": "升华中",
    "Swirling": "旋绕",
    "Swooping": "俯冲",
    "Symbioting": "共生中",
    "Synthesizing": "合成中",
    "Tempering": "调温中",
    "Thinking": "思索",
    "Thundering": "雷鸣中",
    "Tinkering": "修补中",
    "Tomfoolering": "胡闹中",
    "Topsy-turvying": "翻天覆地",
    "Transfiguring": "变形中",
    "Transmuting": "蜕变中",
    "Twisting": "扭转",
    "Undulating": "起伏中",
    "Unfurling": "展开中",
    "Unravelling": "解开中",
    "Vibing": "共鸣",
    "Waddling": "摇摆",
    "Wandering": "游荡中",
    "Warping": "扭曲",
    "Whatchamacalliting": "那个啥啥啥",
    "Whirlpooling": "漩涡中",
    "Whirring": "嗡鸣",
    "Whisking": "搅打",
    "Wibbling": "颤动",
    "Working": "工作",
    "Wrangling": "周旋中",
    "Zesting": "刮皮",
    "Zigzagging": "之字形",
}

# 思考提示 (在 spinner 后显示, 例如 "Incubating... still thinking").
# 字节数固定; 中文会被自动补空格至原字节数.
THINKING_TIPS: list[tuple[str, str]] = [
    ("almost done thinking", "快想完了"),
    ("thinking some more", "再想一会儿"),
    ("thinking more", "继续想中"),
    ("still thinking", "仍在思考"),
    ("thinking", "思索"),
]

# 其他单条 UI 字符串. 形式: (英文原文, 中文译文).
# 中文不足时自动补空格.
UI_STRINGS: list[tuple[str, str]] = [
    (" (ctrl+o to expand)", " (ctrl+o展开)"),
    ("Reading file", "读取文件"),
    ("Editing file", "编辑文件"),
    ("Running command", "运行命令"),
    ("Compacting conversation", "压缩对话中"),
    ("Resuming code session ID: ", "恢复会话编号: "),
    ("Welcome to Claude Code", "欢迎使用 Claude Code"),
    ("Yes, I trust these settings", "是, 信任此目录配置"),
    ("No, exit Claude Code", "否, 退出 Claude Code"),
]

# ---------- 引擎 ----------

def pad_to_bytes(zh: str, target_bytes: int) -> bytes:
    """把中文字符串编码并尾随空格补齐到指定字节数. 失败抛 ValueError."""
    raw = zh.encode("utf-8")
    if len(raw) > target_bytes:
        raise ValueError(
            f"译文 {zh!r} 编码 {len(raw)} 字节, 超出预算 {target_bytes} 字节"
        )
    return raw + b" " * (target_bytes - len(raw))


def find_claude_exe() -> Path:
    """定位当前机器上的 claude.exe."""
    candidates = [
        "/opt/homebrew/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe",
        "/usr/local/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe",
        os.path.expanduser("~/.npm-global/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe"),
        os.path.expanduser("~/.local/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return Path(c)
    raise FileNotFoundError(
        "找不到 claude.exe. 请通过 CLAUDE_BIN 环境变量指定路径."
    )


def patch_spinner_array(data: bytearray) -> int:
    """整块替换 spinner 动词 JSON 数组. 返回替换字节数."""
    anchor = b'xG8=["Accomplishing"'
    start = data.find(anchor)
    if start < 0:
        # 锚点变量名变了, 兜底用第一个动词
        start = data.find(b'["Accomplishing"')
        if start < 0:
            raise RuntimeError("找不到 spinner 数组. CLI 内部结构可能已变, 请联系维护者.")
    end = data.find(b'];', start)
    if end < 0:
        raise RuntimeError("找不到 spinner 数组结尾.")
    end += 2  # 包含 ];

    original = bytes(data[start:end])
    # 解析: xG8=["v1","v2",...,"vn"]; 或 ["v1",...];
    inner_start = original.find(b'[') + 1
    inner_end = original.rfind(b']')
    inner = original[inner_start:inner_end].decode("utf-8")
    verbs = inner.split('","')
    verbs[0] = verbs[0][1:]
    verbs[-1] = verbs[-1][:-1]

    # 重新构建中文版数组, 每个动词字节数与原始相同
    new_verbs_bytes = []
    for verb in verbs:
        verb_bytes = len(verb.encode("utf-8"))
        zh = SPINNER_VERBS.get(verb)
        if zh is None:
            # 未翻译的保留英文
            new_verbs_bytes.append(verb.encode("utf-8"))
        else:
            new_verbs_bytes.append(pad_to_bytes(zh, verb_bytes))

    # 重组为 ["...","..."]
    parts = b'"' + b'","'.join(new_verbs_bytes) + b'"'
    new_inner = original[:inner_start] + parts + original[inner_end:]
    if len(new_inner) != len(original):
        raise RuntimeError(
            f"spinner 数组重组后字节数不匹配: 原 {len(original)} 新 {len(new_inner)}"
        )
    data[start:end] = new_inner
    return len(new_inner)


def replace_exact(data: bytearray, needle: bytes, repl: bytes, label: str = "") -> int:
    """要求字节数严格相等, 替换所有匹配. 返回替换次数."""
    if len(needle) != len(repl):
        raise ValueError(
            f"[{label}] 长度不匹配: needle={len(needle)} repl={len(repl)}"
        )
    count = 0
    pos = 0
    while True:
        idx = data.find(needle, pos)
        if idx < 0:
            break
        data[idx:idx + len(needle)] = repl
        count += 1
        pos = idx + len(needle)
    return count


def patch_thinking_tips(data: bytearray) -> int:
    """逐条替换思考提示. 用前缀 \\x{len}\\x00\\x00\\x00 作锚点防止误伤."""
    total = 0
    for en, zh in THINKING_TIPS:
        en_bytes = en.encode("utf-8")
        # 长度前缀
        prefix = bytes([len(en_bytes), 0, 0, 0])
        # 让 needle 包含完整 slot (内容 + 一个尾随 0 字节防误命中):
        needle = prefix + en_bytes
        zh_padded = pad_to_bytes(zh, len(en_bytes))
        repl = prefix + zh_padded
        if needle not in data:
            print(f"  ! 未找到: {en!r}")
            continue
        # 该 slot 应只出现一次 (它在思考提示表中)
        cnt = data.count(needle)
        if cnt > 1:
            print(f"  ! {en!r} 出现 {cnt} 次, 跳过 (避免误伤)")
            continue
        data.replace(needle, repl)  # bytearray 没有 replace, 用循环
        total += replace_exact(data, needle, repl, label=f"tip:{en}")
    return total


def patch_ui_strings(data: bytearray) -> int:
    """逐条替换 UI 字符串. 用长度前缀作锚点."""
    total = 0
    for en, zh in UI_STRINGS:
        en_bytes = en.encode("utf-8")
        prefix = bytes([len(en_bytes), 0, 0, 0])
        needle = prefix + en_bytes
        zh_padded = pad_to_bytes(zh, len(en_bytes))
        repl = prefix + zh_padded
        if needle not in data:
            print(f"  ! 未找到: {en!r}")
            continue
        n = replace_exact(data, needle, repl, label=f"ui:{en}")
        total += n
    return total


def main() -> int:
    bin_path_env = os.environ.get("CLAUDE_BIN")
    bin_path = Path(bin_path_env) if bin_path_env else find_claude_exe()
    orig_path = bin_path.with_suffix(bin_path.suffix + ".orig")

    if not orig_path.exists():
        print(f"[备份] {bin_path} -> {orig_path}")
        shutil.copy2(bin_path, orig_path)

    print(f"[读取] {orig_path}")
    data = bytearray(orig_path.read_bytes())
    original_len = len(data)
    original_md5 = hashlib.md5(data).hexdigest()

    print("[补丁] spinner 动词数组")
    patch_spinner_array(data)

    print("[补丁] 思考提示")
    patch_thinking_tips(data)

    print("[补丁] UI 字符串")
    patch_ui_strings(data)

    if len(data) != original_len:
        raise RuntimeError(
            f"补丁后字节数变化: 原 {original_len} 新 {len(data)} (绝不能发生)"
        )

    print(f"[写入] {bin_path}  (原 md5={original_md5[:8]})")
    # 保留原文件权限
    mode = bin_path.stat().st_mode
    bin_path.write_bytes(bytes(data))
    bin_path.chmod(mode)
    print("[完成] 重新启动 Claude Code 即可看到中文界面.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
