# -*- coding: utf-8 -*-
"""
⚠️ **本工具未启用**：2026-09-20 对本库执行过一次，用户复核后裁定回退
（西文数字按现行规范保持西文；空格是原件痕迹，不该替作者改）。
现在半角字符的归一由 mao-banner 的展示层负责，**不要对本库执行本工具**。
详情见 ../README.md「关于 clean_punct」一节。

规范化规则：中文文本里混入的**半角字符** → 全角字格。

## 为什么要在数据层改

半角逗号、ASCII 数字、半角空格的步进只有 0.22~0.6 em（实测见
`mao-banner/README.md` 第 10 节），混在一列汉字里那一格就塌下去。这不是
「某个渲染器的毛病」——**它就是数据里的半角混排**：中文标点就该用中文标点。
所以在这里（唯一真相源）改掉，下游的 APP、条幅、任何渲染器都跟着干净。

mao-banner 的展示层仍然保留一份同名映射（`frontend/src/quote-text.ts`）作为**兜底**：
万一以后从别处导入了没清洗的数据，条幅也不会塌格。两层是「根治 + 保险」的关系。

## 只改中文语境里的半角字符

同一个库里还躺着 100 条 Capital I（英文《资本论》摘句）以及英文出处，那些**半角标点
本来就是对的**，一个字符都不能动。判据是「就近原则」：

    只有当半角字符左右最近的**非空白字符**里至少有一个是汉字/中文标点/全角形式时，才转换。

于是：
    `其路线是：1 党的领导机关`   → 1 的邻居是「：」和「党」  → 转换 ✓
    `Marx, Capital`             → , 的邻居是 x 和 C        → 不动 ✓
    `有了 一些成绩`              → 空格的邻居是 了 和 一     → 转换 ✓
    `C. Marx 的著作`             → 空格的邻居是 . 和 M      → 不动 ✓（保留西文词间空格）

## 刻意**不**改的字符（都有理由）

    `.` U+002E   可能是小数点或缩写点（`3.5`、`C. Marx`），换成「。」会改错意思。
    `"` `'`      直引号不带方向，开合只能靠上下文猜；引号归一由展示层负责
                 （quotes.json → 条幅这一步把 “” 渲染成「」）。
    `—` U+2014   不是半角问题。思源宋/黑体把它设计成 0.89em，为的是让 `——` 两笔首尾相接；
                 实排（前后都是汉字）实测正好占满 2 格。改它反而会断开。
    `-` `–` `’`  英文语境里出现（Capital I、英文出处），中文语境里本库没有。
"""

# 半角 → 全角。与 mao-banner 展示层的映射表保持一致（那边多一条“全角兜底”的说明）。
HALFWIDTH_MAP = {
    " ": "\u3000",  # 半角空格 → 全角空格
    ",": "\uff0c",  # ,  → ，
    ";": "\uff1b",  # ;  → ；
    ":": "\uff1a",  # :  → ：
    "!": "\uff01",  # !  → ！
    "?": "\uff1f",  # ?  → ？
    "(": "\uff08",  # (  → （
    ")": "\uff09",  # )  → ）
    "\u00b7": "\u30fb",  # 中点 ·  → 间隔号 ・（思源宋体把 · 画成 0.327em 的西文中点）
    "\u2022": "\u30fb",  # 着重号 • → 间隔号 ・（本库里和 · 混用，指的是同一个间隔号）
}
for _d in range(10):
    HALFWIDTH_MAP[chr(0x30 + _d)] = chr(0xFF10 + _d)  # ASCII 数字 → 全角数字

# 这些字符即使出现在中文语境里也保持原样，理由见模块 docstring
KEEP_AS_IS = {".", '"', "'", "—", "-", "–", "…"}


def is_han(ch: str) -> bool:
    """汉字（含扩展区）。"""
    cp = ord(ch)
    return 0x3400 <= cp <= 0x9FFF or 0xF900 <= cp <= 0xFAFF or 0x20000 <= cp <= 0x3FFFF


def is_cjk_punct(ch: str) -> bool:
    """中文标点 / 全角形式 —— 也算「中文语境」。

    刻意**只**认这两个区段：CJK 标点（U+3000–303F）与全角形式（U+FF00–FFEF）。
    不能把 `—` `…` `“”` 这些「通用标点」算进来 —— 英文里也用它们，
    于是 `philosophy (1847) — quoted in …` 这种英文出处会被误判成中文语境，
    把半角 `)` 改成全角 `）`（演练时真抓到过 C100 这一条）。
    """
    cp = ord(ch)
    return 0x3000 <= cp <= 0x303F or 0xFF00 <= cp <= 0xFFEF


def _neighbor_is_cjk(text: str, index: int, step: int) -> bool:
    """沿一个方向找最近的**非空白**字符，看它是否属于中文语境。"""
    i = index + step
    while 0 <= i < len(text):
        ch = text[i]
        if ch.isspace():
            i += step
            continue
        return is_han(ch) or is_cjk_punct(ch)
    return False


def in_cjk_context(text: str, index: int) -> bool:
    """该位置的字符是否处在中文语境里（左右最近的非空白字符任一为中文）。"""
    return _neighbor_is_cjk(text, index, -1) or _neighbor_is_cjk(text, index, +1)


def scan(text: str) -> list[tuple[int, str, str]]:
    """列出将被改写的字符：[(位置, 原字符, 新字符), ...]。"""
    out = []
    if not text:
        return out
    for i, ch in enumerate(text):
        if ch in KEEP_AS_IS:
            continue
        new = HALFWIDTH_MAP.get(ch)
        if new is None:
            continue
        if in_cjk_context(text, i):
            out.append((i, ch, new))
    return out


def normalize(text: str) -> str:
    """按规则改写；没有可改的就原样返回（意味着"零改动"是幂等的）。"""
    hits = scan(text)
    if not hits:
        return text
    chars = list(text)
    for i, _old, new in hits:
        chars[i] = new
    return "".join(chars)


def context_of(text: str, index: int, span: int = 12) -> str:
    """给报告用的一小段上下文（把改动位置夹在中间）。"""
    left = text[max(0, index - span) : index]
    right = text[index + 1 : index + 1 + span]
    return f"{left}【{text[index]}】{right}".replace("\n", "⏎")
