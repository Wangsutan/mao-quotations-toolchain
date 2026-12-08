# -*- coding: utf-8 -*-
"""中文语料半角字符清洗（**已回退、不再对本库执行**，见 ../README.md）。

原说明：：数据侧的「字格」根治（详见 _rules.py 的说明）。"""

from ._rules import HALFWIDTH_MAP, KEEP_AS_IS, normalize, scan

__all__ = ["HALFWIDTH_MAP", "KEEP_AS_IS", "normalize", "scan"]
