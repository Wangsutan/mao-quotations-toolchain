"""
内容清洗与噪音过滤：清理语录正文、移除标题/出处行、独立语录判断。

管线中的第一步。原始数据来自爬虫抓取的 HTML，包含大量排版和引用
噪音，需要在这里剥离干净，只保留语录正文。
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


def clean_content(text: Any) -> str:
    """
    清洗单条语录内容：去除无效标头、引号包裹等。

    处理的噪音类型（按优先级）：
    1. 纯书名号内容（如「《毛泽东选集》第五卷」——这是出处，不是语录）
    2. 开头的引号包裹（报纸排版常见：「"……"——摘自《xxx》」）
    3. 内嵌的引号内容
    4. 单独的「《xxx》」行（标题/引用来源，非语录正文）
    5. 以「——」「转摘自」「摘自」开头的行（引用出处标记）
    6. 尾部《书名号》标注（如「……语录正文。《论联合政府》」）
    7. 尾部《书名》后附带的日期描述（如「，一九三九年七月二十日」）

    Parameters
    ----------
    text : 原始内容（可能为 ``None`` 或非字符串）。

    Returns
    -------
    清洗后的字符串，无效内容返回空字符串。
    """
    # ── 非字符串或空值直接返回空 ──
    if not text or not isinstance(text, str):
        return ""

    text = text.strip()

    # ── 去掉开头的「毛主席语录」专栏标题前缀 ──
    #     报纸报头的「毛主席语录」有时会和正文连着（如「毛主席语录农业学大寨」）。
    if text.startswith("毛主席语录"):
        text = text[len("毛主席语录") :].strip()

    # ── 去掉开头的序号污染（如「十抓革命」中的「十」）──
    #    报纸版面的序号标注误入正文。
    text = re.sub(r'^[九十]抓', '抓', text)

    # ── 去掉开头的农历日期标注（如「夏历丙午年八月十三」）──
    #    报纸版面日期混入语录正文。干支年份用[甲乙丙丁戊己庚辛壬癸]天干[子丑寅卯辰巳午未申酉戌亥]地支。
    chinese_num = r'[一二三四五六七八九〇零十]'
    stem_branch = r'[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]'
    text = re.sub(
        r'^夏历(?:' + stem_branch + r'|' + chinese_num + r'{2,8})年'
        + chinese_num + r'{1,2}月' + chinese_num + r'{1,3}日?[\s，,]?',
        '',
        text,
    )

    # ── 只有《》符号的，是排版残留，丢弃 ──
    if re.match(r"^[《》\s]+$", text):
        return ""

    # ── 去掉开头引号（格式： "语录正文" ——摘自《xxx》）──
    #    只保留引号内的正文。从引号内取出纯语录后继续后续清洗（不直接 return）。
    match = re.match(r'^[“"](.+?)[”"](?:\s*[（(]?[《（]|$)', text)
    if match:
        text = match.group(1).strip()

    # ── 从整段文字中提取引号包裹的正交（格式：前文"语录正文"《来源》）──
    #     仅当引号位于文本靠前位置时生效，避免截断内联引文。
    #     例如 "孟夫子说过的："无敌于天下。"《组织起来》" 这种内层引文不应触发。
    leading = text.lstrip()
    if leading.startswith(('"', "\u201c", "\u300c")):  # 引号在文本最前
        match = re.search(r'[“"]([^”"]+)[”"](?:\s*[（(]?[《（])', text)
        if match:
            text = match.group(1).strip()

    # ── 修复已知的拼接丢字：愚公移山，改造中国农业大寨 → 愚公移山，改造中国 + 农业学大寨 ──
    text = re.sub(r'愚公移山，改造中国农业大寨', '愚公移山，改造中国\n农业学大寨', text)

    # ── 补回爬虫丢的顿号：以农业为基础工业为主导 → 以农业为基础、工业为主导 ──
    text = text.replace('以农业为基础工业为主导', '以农业为基础、工业为主导')

    # ── 修复「按既定方针办」+「我们的目的一定要达到」的拼接 ──
    #    原文是两段：按既定方针办 和 我们的目的一定要达到。我们的目的一定能够达到。
    text = re.sub(
        r'^按既定方针办我们的目的一定要达到。[。\n]*\s*我们的目的一定能够达到。[。]?',
        '按既定方针办\n我们的目的一定要达到。我们的目的一定能够达到。',
        text,
    )

    # ── 修复错字：东凤→东风 ──
    text = text.replace('东凤', '东风')

    # ── 修复重复字：全国学人民解放军解放军 → 全国学人民解放军 ──
    text = text.replace('全国学人民解放军解放军', '全国学人民解放军')

    # ── 修复错别字：杜会主义 → 社会主义 ──
    text = text.replace('杜会主义', '社会主义')

    # ── 修复多字：一个个不太长 → 一个不太长 ──
    text = text.replace('一个个不太长的历史时期内', '一个不太长的历史时期内')

    # ── 统一异体字：好象 → 好像 ──
    text = text.replace('好象', '好像')

    # ── 修复错字：抷 → 抔 ──
    text = text.replace('抷黄土', '抔黄土')

    # ── 统一状语标记：兄弟般的团结 → 兄弟般地团结 ──
    text = text.replace('兄弟般的团结', '兄弟般地团结')

    # ── 压缩马克思列宁主义之间的多余空格 ──
    text = re.sub(r'马克思\s+列宁主义', '马克思列宁主义', text)

    # ── 去掉尾部混入的地方报道标题：麟游县委注意培养无产阶级革命事业的接班人 ──
    text = text.replace('麟游县委注意培养无产阶级革命事业的接班人', '')

    # ── 内嵌单引号统一为全角双引号（‘…’ → “…”）──
    #    报纸排版不一致导致部分引文用单引号，统一为双引号规范。
    text = text.replace("\u2018", "\u201c").replace("\u2019", "\u201d")

    # ── 单独一个《书名号》——不是语录，可能是不完整的来源标注 ──
    if re.match(r"^《[^》]+》$", text):
        return ""

    # ── 以引用标记开头——没有实际语录内容 ──
    if text.startswith(("——", "转摘自", "摘自", "——转摘自", "转引自")):
        return ""

    # ── 去掉尾部《书名号》标注及其后附带的日期（格式：……语录正文。《论联合政府》或《xxx》，一九三九年七月二十日）──
    #    报纸排版常把出处直接跟在语录末尾（同一行或单独一行），这不是语录正文的一部分。
    #    日期支持阿拉伯数字（1939年7月20日）和汉字数字（一九三九年七月二十日）。
    #    (?=\n|$) 确保匹配多行文本中每一行的末尾，不仅仅是全文结尾。
    chinese_num = r'[一二三四五六七八九〇零十]'
    date_opt = (
        r'(?:\s*[，,]\s*(?:\d{4}年\d{1,2}月\d{1,2}日'
        r'|' + chinese_num + r'{2,8}年' + chinese_num + r'{1,2}月' + chinese_num + r'{1,3}日)'
        r')?'
    )
    text = re.sub(
        r'\s*[（(]?《[^》]+》' + date_opt + r'\s*(?=\n|$)',
        '',
        text,
    )

    # ── 去掉尾部日期+事件描述（格式：……一九五八年九月八日在最高国务会议上的讲话）──
    #    有些语录末尾附上活动名称作为来源说明，不带书名号。
    text = re.sub(
        r'\s*'
        r'(?:\d{4}年\d{1,2}月\d{1,2}日|'
        + chinese_num + r'{2,8}年' + chinese_num + r'{1,2}月' + chinese_num + r'{1,3}日)'
        r'在\S+上(?:的)?(?:讲话|谈话|报告|命令|声明|训令|指示|决议|通知|贺电|祝词)'
        r'\s*(?=\n|$)',
        '',
        text,
    )

    return text


def is_standalone_quote(text: str, standalone_patterns: list[str]) -> bool:
    """
    判断文本是否匹配任意独立语录模式。

    独立语录通常是很短的口号式内容（如"农业学大寨"），
    它们不需要跟其他内容合并或拆分，直接作为一条完整语录处理。

    匹配规则来自 ``config_default.json`` 的 ``standalone_patterns`` 节，
    共 78 条正则。
    """
    return any(re.match(pattern, text.strip()) for pattern in standalone_patterns)


def _matches_any(text: str, patterns: list[str]) -> bool:
    """
    检查文本是否匹配模式列表中的任一模式。

    对于纯书名的模式（如《组织起来》），使用精确匹配而非子串匹配，
    避免将「无敌于天下。《组织起来》」这种正文末尾带书名的行误删。
    """
    for p in patterns:
        # 纯《书名》模式：精确匹配整行或书名为单独一部分
        if p.startswith("《") and p.endswith("》"):
            if text == p:
                return True
            continue
        # 其他模式：子串匹配（用于匹配如「在延安文艺座谈会上的讲话」等较长短语）
        if p in text:
            return True
    return False


def remove_title_lines(text: str, special_title_patterns: list[str]) -> str:
    """
    移除标题/出处行（整行删除）。

    多行语录中常混入标题行、出处行、署名行等非语录内容。
    这些行需要整行删除，不能跟语录正文混在一起。

    删除规则（按优先级）：
    1. 匹配 ``special_title_patterns`` 中的任意模式（85 条，详见配置文件）
       —— 包括「《关于正确处理人民内部矛盾的问题》」「在延安文艺座谈会上的讲话」
          各种文集名称、讲话名称、编者按语标记等
    2. 单独的「《书名》」行——不是语录正文，是引用出处
    3. 以「转摘自」「摘自」「——」等开头的行——出处行
    4. 含「《xxx》编者按/按语/贺电/讲话/报告/声明」等格式的行——标题行
    5. 行首行尾都是《》且只有一个书名号匹配的行——出处标注行

    Parameters
    ----------
    text : 可能含有多行的语录文本。
    special_title_patterns : 需要整行删除的特殊标题模式列表。

    Returns
    -------
    删除标题行后的纯语录文本（多行保持原顺序）。
    """
    if not text:
        return text

    lines = text.split("\n")
    result_lines: list[str] = []

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            # 空行跳过（可能是排版造成的多余换行）
            continue

        # ── 规则 1：匹配特殊标题模式列表 ──
        if _matches_any(line_stripped, special_title_patterns):
            continue

        # ── 规则 2：单独的《书名》行 ──
        if (
            line_stripped.startswith("《")
            and line_stripped.endswith("》")
            and line_stripped.count("《") == 1
            and line_stripped.count("》") == 1
        ):
            continue

        # ── 规则 3：引用来源行 ──
        if line_stripped.startswith(("转摘自", "转引自", "摘自", "——", "-—", "----")):
            continue

        # ── 规则 4：含「《xxx》编者按/批语/贺电」等格式 ──
        #    这些是文章的副标题或备注，不是语录正文
        if re.search(
            r"《[^》]+》\s*(编者按语|序言|按语|批语|贺电|谈话|讲话|报告"
            r"|声明|指示|决议|决定|命令|通知|公告|纪念|庆祝|欢迎|欢送"
            r"|接见|会见|访问|考察|调研|座谈|会议|开幕|闭幕|总结|表彰"
            r"|奖励|按语)",
            line_stripped,
        ):
            continue

        # ── 规则 5：再检查一次单独的《书名》行（兜底）──
        if re.match(r"^《[^》]+》$", line_stripped):
            continue

        result_lines.append(line)

    return "\n".join(result_lines)
