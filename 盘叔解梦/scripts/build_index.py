#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建盘叔解梦 v0.1 检索层：records_pool / 词索引 / bigram 索引 / 隔离清单。

输入：entries_unified.jsonl、source_index.jsonl、aliases.json
输出：records_pool.jsonl、index_term.json、index_bigram.json、quarantine.jsonl、index_report.md

原则：只做检索用派生，不改动任何原有释义字段。
"""
import json, os, re, collections

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PUNCT = re.compile(r"[\s，。、；：！？（）()\[\]【】「」『』《》〈〉·…—\-,.;:!?\"'“”‘’/\\|~`@#$%^&*+=<>]")


def load_jsonl(name):
    p = os.path.join(BASE, name)
    out = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def norm(s: str) -> str:
    if not s:
        return ""
    s = PUNCT.sub("", s)
    for w in ("梦见", "夢見", "梦", "夢"):
        s = s.replace(w, "")
    for w in ("者", "之", "也", "矣", "焉"):
        s = s.replace(w, "")
    return s


def bigrams(s: str):
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def main():
    entries = load_jsonl("entries_unified.jsonl")
    index = {r["record_id"]: r for r in load_jsonl("source_index.jsonl")}
    aliases = json.load(open(os.path.join(BASE, "aliases.json"), encoding="utf-8"))["map"]

    pool, quarantined = [], []
    term_index = collections.defaultdict(set)
    bigram_index = collections.defaultdict(set)
    kind_counter = collections.Counter()
    flag_counter = collections.Counter()

    for e in entries:
        rid = e["record_id"]
        raw = (e.get("original_text") or "")
        flags = []
        # 隔离：占辞不可读（拉丁字母/校勘符残留）或原文为空
        if not raw.strip():
            flags.append("empty_original")
        if re.search(r"[A-Za-z]", raw):
            flags.append("latin_residue")
        if len(norm(raw)) < 4:
            flags.append("too_short")
        kind = e.get("record_kind") or "未分类"
        kind_counter[kind] += 1
        for f in flags:
            flag_counter[f] += 1

        rec = {
            "record_id": rid,
            "source_title": e.get("source_title"),
            "record_kind": kind,
            "dream_context": e.get("dream_context") or "",
            "original_text": raw,
            "traditional_omen": e.get("traditional_omen"),
            "conditions_or_qualifiers": e.get("conditions_or_qualifiers") or [],
            "traditional_interpretation": e.get("traditional_interpretation") or "",
            "terms": (e.get("dream_terms_normalized") or []) + (e.get("dream_terms_original") or []),
            "category": e.get("category") or [],
            "textual_confidence": e.get("textual_confidence"),
            "review_status": e.get("review_status"),
            "citation": (index.get(rid) or {}).get("citation_short", ""),
            "quarantined": bool([f for f in flags if f in ("empty_original", "latin_residue")]),
            "flags": flags,
        }

        if rec["quarantined"]:
            quarantined.append(rec)
            continue

        pool.append(rec)
        # 词索引：标准化后的 terms
        seen = set()
        for t in rec["terms"]:
            key = norm(t)
            if len(key) >= 1 and key not in seen:
                seen.add(key)
                term_index[key].add(rid)
        # bigram 索引：context + terms（不用整句原文，避免噪音）
        bg_text = " ".join([rec["dream_context"]] + rec["terms"])
        for bg in bigrams(bg_text):
            if len(bg) == 2:
                bigram_index[bg].add(rid)

    def dump(name, obj):
        with open(os.path.join(BASE, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

    with open(os.path.join(BASE, "records_pool.jsonl"), "w", encoding="utf-8") as f:
        for r in pool:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(BASE, "quarantine.jsonl"), "w", encoding="utf-8") as f:
        for r in quarantined:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    dump("index_term.json", {k: sorted(v) for k, v in term_index.items()})
    dump("index_bigram.json", {k: sorted(v) for k, v in bigram_index.items()})

    # 报告
    lines = ["# 盘叔解梦 v0.1 检索层构建报告", ""]
    lines.append(f"- 输入条目：{len(entries)}")
    lines.append(f"- 进入检索池：{len(pool)}")
    lines.append(f"- 隔离（占辞不可读）：{len(quarantined)}")
    lines.append(f"- 词索引词条：{len(term_index)}　｜　bigram 索引：{len(bigram_index)}")
    lines.append("")
    lines.append("## 记录类型分布")
    lines.append("")
    lines.append("| 类型 | 条数 |")
    lines.append("|---|---|")
    for k, v in kind_counter.most_common():
        lines.append(f"| {k} | {v} |")
    lines.append("")
    lines.append("## 数据标记分布")
    lines.append("")
    lines.append("| 标记 | 条数 |")
    lines.append("|---|---|")
    for k, v in flag_counter.most_common():
        lines.append(f"| {k} | {v} |")
    lines.append("")
    lines.append("## 别名表规模")
    lines.append(f"- 口语条目：{len(aliases)}　｜　展开古籍词：{len({t for v in aliases.values() for t in v})}")
    with open(os.path.join(BASE, "index_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"pool={len(pool)} quarantine={len(quarantined)} terms={len(term_index)} bigrams={len(bigram_index)}")
    print("flags:", dict(flag_counter))


if __name__ == "__main__":
    main()
