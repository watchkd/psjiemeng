# -*- coding: utf-8 -*-
"""跨源异说比对：按 synonym_map.json 的对齐词，把两源的同象条目对起来比吉凶。

用法：
    python scripts/_p06_crosscheck.py              # 覆盖写 conflicts_v02.jsonl
    python scripts/_p06_crosscheck.py --report     # 只打印统计，不写盘

比对口径（守死，别改）：
  1. 只比 record_kind=梦象占辞、且 traditional_omen 落在 吉/凶/条件性 的条目；
     「不明」「平」和 null（理论论述）一律不参与——不判的不能算异说。
  2. 同象判定只用 synonym_map.json 的 aligned 词，**不做语义外推**。
     词表为空就不要指望比对有结果，先去补词表。
  3. 吉凶相反 → conflict_type=吉凶相反；一侧条件性 → 条件不同；同判 → 同判并存。
     不许因为"多数是这么断的"就投票合并，异说必须并列陈列。
"""
import argparse
import collections
import json
import os

SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRIES = os.path.join(SK, 'entries_unified.jsonl')
SYN = os.path.join(SK, 'synonym_map.json')
OUT = os.path.join(SK, 'conflicts_v02.jsonl')
SOURCES = {'T01': '《梦林玄解》', 'T03': '敦煌写本《解梦书》'}
VALID_OMEN = {'吉', '凶', '条件性'}


def load_entries():
    rows = []
    with open(ENTRIES, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_map():
    if not os.path.isfile(SYN):
        raise SystemExit('缺少 synonym_map.json：先跑 _p06 比对前必须有人工对齐的词表')
    with open(SYN, encoding='utf-8') as f:
        d = json.load(f)
    pairs = {}
    for head, syns in (d.get('aligned') or {}).items():
        for s in syns:
            pairs[str(s)] = str(head)
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()

    rows = load_entries()
    cmap = load_map()
    if not cmap:
        raise SystemExit('synonym_map.json 的 aligned 为空，跨源比对无从做起')

    idx = collections.defaultdict(lambda: {'T01': [], 'T03': []})
    for r in rows:
        src = r['record_id'][:3]
        if src not in SOURCES:
            continue
        if r.get('record_kind') != '梦象占辞':
            continue
        if r.get('traditional_omen') not in VALID_OMEN:
            continue
        terms = [str(t) for t in (r.get('dream_terms_normalized') or [])]
        for t in terms:
            head = cmap.get(t)
            if head:
                idx[head][src].append(r)

    out, stat = [], collections.Counter()
    for head, g in sorted(idx.items()):
        if not g['T01'] or not g['T03']:
            continue
        for x in g['T01']:
            for y in g['T03']:
                ox, oy = x['traditional_omen'], y['traditional_omen']
                if {ox, oy} == {'吉', '凶'}:
                    typ = '吉凶相反'
                elif ox == oy:
                    typ = '同判并存'
                else:
                    typ = '条件不同'
                stat[typ] += 1
                out.append({
                    'conflict_type': typ, 'key': head,
                    'T01': {'record_id': x['record_id'], 'omen': ox,
                            'text': x.get('original_text'), 'source': x.get('source_title')},
                    'T03': {'record_id': y['record_id'], 'omen': oy,
                            'text': y.get('original_text'), 'source': y.get('source_title')},
                })

    order = {'吉凶相反': 0, '条件不同': 1, '同判并存': 2}
    out.sort(key=lambda d: (order[d['conflict_type']], d['key']))
    print('对齐词 %d 个，比出 %d 组：%s' % (len(idx), len(out), dict(stat)))
    for typ in order:
        if stat[typ]:
            print('  %s：%d 组' % (typ, stat[typ]))
    if not a.report:
        with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
            for d in out:
                f.write(json.dumps(d, ensure_ascii=False) + '\n')
        print('已写入 %s' % OUT)


if __name__ == '__main__':
    main()
