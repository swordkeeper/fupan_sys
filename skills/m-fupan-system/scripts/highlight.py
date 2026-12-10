#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从复盘记录文本中提取关键词/关键信息（纯标准库，跨电脑可用）。

返回 [{"term": str, "kind": str}, ...]，供看板前端高亮渲染。
kind: emphasis(强调) / number(数字金额) / domain(领域术语)

用法：
    from highlight import extract_keywords
    extract_keywords("重点关注宁德时代的量能，成交 120 亿，涨停")
"""
import re

# 领域术语（A股复盘场景），按长度降序匹配以避免子串冲突
DOMAIN_TERMS = [
    # 指数 / 标的
    "创业板指", "科创50", "沪深300", "上证指数", "深证成指", "北证50", "恒生指数",
    "纳斯达克", "标普500", "道琼斯", "上证", "深证", "创业板", "科创板", "北交所",
    # 板块 / 题材
    "主线", "题材", "概念", "板块", "龙头", "补涨", "轮动", "梯队", "中军",
    # 市场状态
    "涨停", "跌停", "连板", "炸板", "封板", "高开", "低开", "冲高", "回落",
    "反弹", "回调", "震荡", "放量", "缩量", "地量", "天量", "量能", "成交额",
    "成交", "换手", "振幅", "缺口", "新高", "新低",
    # 情绪
    "赚钱效应", "亏钱效应", "情绪", "冰点", "高潮", "退潮", "分歧", "一致",
    # 操作
    "加仓", "减仓", "清仓", "空仓", "满仓", "止盈", "止损", "低吸", "追高",
    "打板", "埋伏", "建仓", "开仓", "平仓", "锁仓",
    # 技术
    "均线", "突破", "支撑", "压力", "金叉", "死叉", "背离", "量价", "形态",
    "趋势", "筹码", "洗盘", "出货", "吸筹", "回踩", "均线",
]

EMPHASIS_TERMS = [
    "重点", "关键", "核心", "注意", "警惕", "关注", "重要", "务必", "一定",
    "主要", "尤其", "特别", "牢记", "警惕",
]

# 数字 / 金额 / 百分比模式
NUMBER_PATTERNS = [
    r"\d+(?:\.\d+)?%",                 # 百分比
    r"\d+(?:\.\d+)?\s*(?:亿|万|千)元?",  # 金额
    r"\d+(?:\.\d+)?\s*亿",             # 亿
    r"\d+(?:\.\d+)?\s*万",             # 万
    r"\d+\s*连板",                     # 连板数
    r"\d+(?:\.\d+)?\s*倍",             # 倍数
    r"\d+(?:\.\d+)?\s*点",             # 点数
]

_KIND_PRIORITY = {"emphasis": 3, "number": 2, "domain": 1}


def _dedupe(found: list[dict]) -> list[dict]:
    """按 term 去重；同一词取最高优先级的 kind，保持首次出现顺序。"""
    best: dict[str, dict] = {}
    order: list[str] = []
    for item in found:
        term = item["term"]
        if not term:
            continue
        if term not in best:
            best[term] = item
            order.append(term)
        elif _KIND_PRIORITY[item["kind"]] > _KIND_PRIORITY[best[term]["kind"]]:
            best[term] = item
    return [best[t] for t in order]


def extract_keywords(text: str) -> list[dict]:
    """提取文本中的关键词及其类别。

    不修改原文，不创造信息；只匹配文本中确实出现的词和数字。
    """
    if not text or not isinstance(text, str):
        return []
    found: list[dict] = []

    # 1) 领域术语（长词优先，避免子串先命中）
    for term in sorted(set(DOMAIN_TERMS), key=len, reverse=True):
        if term in text:
            found.append({"term": term, "kind": "domain"})

    # 2) 强调词
    for term in sorted(set(EMPHASIS_TERMS), key=len, reverse=True):
        if term in text:
            found.append({"term": term, "kind": "emphasis"})

    # 3) 数字 / 金额 / 百分比
    for pat in NUMBER_PATTERNS:
        for m in re.finditer(pat, text):
            token = m.group(0).strip()
            if token:
                found.append({"term": token, "kind": "number"})

    result = _dedupe(found)
    # 去掉被更长关键词完全包含的项（如"创业板"被"创业板指"包含），避免重复高亮与虚高统计
    terms = [x["term"] for x in result]
    result = [x for x in result
              if not any(x["term"] != other and x["term"] in other for other in terms)]
    return result


if __name__ == "__main__":
    import sys
    sample = " ".join(sys.argv[1:]) or "重点关注宁德时代的量能，成交 120 亿，涨停"
    for k in extract_keywords(sample):
        print(f"[{k['kind']}] {k['term']}")
