"""
匹配引擎：精确匹配 + 向量相似度模糊匹配。
"""

import logging
import re
import sqlite3
from typing import Optional

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity  # type: ignore[import-untyped]


logger = logging.getLogger(__name__)


def clean_text(text: Optional[str]) -> str:
    """清洗文本：去除标点、空格、换行等，用于精确比较。"""
    if not text:
        return ""
    return re.sub(
        r'[，。！？；：、,.!?;:()（）\s\n\r\t"\'“”‘’《》*…]',
        "",
        text,
    ).strip()


def load_quotes_by_collection(
    conn: sqlite3.Connection,
    collection_name: str,
) -> list[tuple[str, str]]:
    """从数据库读取指定 collection 的语录 ``(id, text)`` 列表。"""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, text FROM quotes WHERE json_extract(collection, '$[0]') = ?",
        (collection_name,),
    )
    return [(row[0], row[1]) for row in cursor.fetchall()]


def compute_embeddings(texts: list[str], model: SentenceTransformer) -> np.ndarray:
    """批量计算文本的向量嵌入。"""
    return model.encode(texts, convert_to_numpy=True, show_progress_bar=True)


def find_matches(
    mao_list: list[tuple[str, str]],
    rmb_list: list[tuple[str, str]],
    model: SentenceTransformer,
    threshold: float = 0.85,
) -> dict:
    """
    执行两轮匹配，返回分类结果。

    策略：
    1. 精确匹配 — 清洗标点后逐字符比较
    2. 模糊匹配 — 计算向量余弦相似度，超过阈值则视为匹配

    Returns
    -------
    包含 ``exact_matches``、``fuzzy_matches``、``only_mao``、``only_rmb`` 的字典。
    """
    mao_clean_map = {clean_text(text): (id, text) for id, text in mao_list}
    rmb_clean_map = {clean_text(text): (id, text) for id, text in rmb_list}

    exact_matches: list[tuple] = []
    fuzzy_candidates: list[tuple] = []
    matched_mao_ids: set[str] = set()
    matched_rmb_ids: set[str] = set()

    # ── 第一轮：精确匹配 ──
    for clean, (mao_id, mao_text) in mao_clean_map.items():
        if clean in rmb_clean_map:
            rmb_id, rmb_text = rmb_clean_map[clean]
            exact_matches.append((mao_id, rmb_id, mao_text, rmb_text))
            matched_mao_ids.add(mao_id)
            matched_rmb_ids.add(rmb_id)
        else:
            fuzzy_candidates.append((mao_id, mao_text, clean, "mao"))

    for clean, (rmb_id, rmb_text) in rmb_clean_map.items():
        if rmb_id not in matched_rmb_ids:
            fuzzy_candidates.append((rmb_id, rmb_text, clean, "rmb"))

    mao_fuzzy = [item for item in fuzzy_candidates if item[3] == "mao"]
    rmb_fuzzy = [item for item in fuzzy_candidates if item[3] == "rmb"]

    # ── 第二轮：向量相似度匹配 ──
    fuzzy_matches: list[tuple] = []
    if mao_fuzzy and rmb_fuzzy:
        mao_emb = compute_embeddings([item[1] for item in mao_fuzzy], model)
        rmb_emb = compute_embeddings([item[1] for item in rmb_fuzzy], model)
        sim_matrix = cosine_similarity(mao_emb, rmb_emb)

        used_rmb_idx: set[int] = set()
        for i, mao_item in enumerate(mao_fuzzy):
            mao_id = mao_item[0]
            if mao_id in matched_mao_ids:
                continue
            best_j, max_sim = -1, -1.0
            for j, rmb_item in enumerate(rmb_fuzzy):
                rmb_id = rmb_item[0]
                if rmb_id in matched_rmb_ids or j in used_rmb_idx:
                    continue
                sim = sim_matrix[i][j]
                if sim > max_sim:
                    max_sim = sim
                    best_j = j
            if best_j != -1 and max_sim >= threshold:
                rmb_id, rmb_text, _, _ = rmb_fuzzy[best_j]
                fuzzy_matches.append(
                    (mao_id, rmb_id, mao_item[1], rmb_text, float(max_sim))
                )
                matched_mao_ids.add(mao_id)
                matched_rmb_ids.add(rmb_id)
                used_rmb_idx.add(best_j)

    only_mao = [(id, text) for id, text in mao_list if id not in matched_mao_ids]
    only_rmb = [(id, text) for id, text in rmb_list if id not in matched_rmb_ids]

    return {
        "exact_matches": exact_matches,
        "fuzzy_matches": fuzzy_matches,
        "only_mao": only_mao,
        "only_rmb": only_rmb,
        "total_mao": len(mao_list),
        "total_rmb": len(rmb_list),
    }
