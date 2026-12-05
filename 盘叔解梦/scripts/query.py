#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""盘叔解梦 v0.1 检索器（初级版：别名展开 + 分层子串打分，无向量库、无第三方依赖）。

分层权重：梦象主题句（dream_context）> 梦象词表（terms）> 原文（original_text）
用法：
    python scripts/query.py "我梦见牙齿掉了，掉了一颗"
    python scripts/query.py --top 8 "梦见发大水，水淹到脖子"
"""
import json, os, re, argparse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUNCT = re.compile(r"[\s，。、；：！？（）()\[\]【】「」『』《》〈〉·…—\-,.;:!?\"'“”‘’/\\|~`@#$%^&*+=<>]")


def norm(s):
    if not s:
        return ""
    s = PUNCT.sub("", s)
    for w in ("梦见", "夢見", "梦", "夢"):
        s = s.replace(w, "")
    for w in ("者", "之", "也", "矣", "焉"):
        s = s.replace(w, "")
    return s


class Searcher:
    def __init__(self):
        self.records = {r["record_id"]: r for r in self._jsonl("records_pool.jsonl")}
        self.aliases = json.load(open(os.path.join(BASE, "aliases.json"), encoding="utf-8"))["map"]
        self.layers = {}
        for rid, r in self.records.items():
            self.layers[rid] = (
                norm(r.get("dream_context") or ""),
                norm(" ".join(r.get("terms") or [])),
                norm(r.get("original_text") or ""),
            )

    def _jsonl(self, name):
        with open(os.path.join(BASE, name), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)

    def search(self, query, top=10, kinds=("梦象占辞",)):
        q = norm(query)
        qlen = len(q)
        scored = []
        for rid, r in self.records.items():
            ctx, terms, orig = self.layers.get(rid, ("", "", ""))
            if not (ctx or terms or orig):
                continue
            sc, why, seen = 0.0, [], set()

            # 1) 别名展开：口语 -> 古籍词（单字口语词降权参与）
            for key, cands in self.aliases.items():
                if key and key in q:
                    mult = 1.0 if len(key) >= 2 else 0.55
                    for t in cands:
                        tn = norm(t)
                        if not tn:
                            continue
                        if tn in ctx:
                            sc += 8 * mult; layer = "主题"
                        elif tn in terms:
                            sc += 6 * mult; layer = "词表"
                        elif tn in orig:
                            sc += 3 * mult; layer = "原文"
                        else:
                            continue
                        tag = f"别名:{key}→{t}({layer})"
                        if tag not in seen:
                            why.append(tag)
                            seen.add(tag)

            # 2) 查询子串直接命中
            for L in (4, 3, 2):
                for i in range(max(0, qlen - L + 1)):
                    w = q[i:i + L]
                    if w in ctx:
                        sc += 2.0 * L; why.append(f"主题:{w}")
                    elif w in terms:
                        sc += 1.5 * L; why.append(f"词表:{w}")
                    elif w in orig:
                        sc += 0.5 * L; why.append(f"原文:{w}")

            # 3) 单字兜底（查询很短时）
            if qlen <= 2:
                for ch in set(q):
                    if ch in ctx:
                        sc += 4
                    elif ch in terms:
                        sc += 3
                    elif ch in orig:
                        sc += 1

            if sc <= 0:
                continue
            if kinds and r.get("record_kind") not in kinds:
                sc *= 0.35 if r.get("record_kind") == "理论论述" else 0.2
            scored.append((sc, r, why))

        scored.sort(key=lambda x: -x[0])
        return scored[:top], len(scored)

    def coverage(self, words, topn=3):
        hit, miss = [], []
        for w in words:
            res, n = self.search(w, top=topn)
            if res and res[0][0] >= 4:
                hit.append((w, n, res[0][1]["record_id"]))
            else:
                miss.append(w)
        return hit, miss


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="+")
    ap.add_argument("--top", type=int, default=8)
    a = ap.parse_args()
    q = " ".join(a.query)
    s = Searcher()
    res, total = s.search(q, top=a.top, kinds=None)
    print(f"查询：{q}　候选命中：{total}\n")
    for sc, r, why in res:
        print(f"[{sc:.0f}] {r['record_id']}｜{r['source_title']}｜{r['traditional_omen']}｜{r['dream_context']}")
        print(f"     原文：{(r['original_text'] or '')[:80]}")
        print(f"     出处：{r['citation']}")
        print(f"     依据：{', '.join(why[:5])}")
        print()


if __name__ == "__main__":
    main()
