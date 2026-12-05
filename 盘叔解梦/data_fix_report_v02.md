# 盘叔解梦 Skill v0.2 · 数据层修补报告

生成时间：2026-12-05 12:03
输入：`entries_unified.jsonl`（v0.1，1967 条，原字段值全部保留）

## 一、本次修了什么

| 编号 | 处置 | 涉及条数 | 说明 |
| --- | --- | --- | --- |
| P01 | 增字段 `juan_status` | 1549 | T03 卷次仍缺失，标「待核」，不伪造 |
| P02 | 增字段 `modern_paraphrase_usable` | 655 | 模板句判 false，下游弃用该字段 |
| P03 | 增字段 `quarantine_flag` | 145 | 占辞含拉丁字母残留，分「占辞OCR残留」「占辞含拉丁残留」两级，均不得进对外答案 |
| P04 | 增字段 `chapter` / `chapter_candidates` / `chapter_status` | 1967 | 单章确定 74，多章待核 690，无章名 785 |
| P05 | `traditional_omen` 置 null | 17 | 理论论述不具占断意义，原值留在 `omen_nulled_reason` |
| P06 | 增 `conflicts_v02.jsonl` 并回填 `cross_source_conflicts` | 28 组（其中吉凶相反/条件不同 23 组） | 以梦象为键跨源比对，高频泛词已排除 0 个 |
| P07 | 机械抽取 `conditions_or_qualifiers` | 136 | 仅命中身份/时间/条件词组才写，未命中保持空 |
| P13 | 增 `review_sample_100.csv` | 100 | 高频梦象抽样，含待核项列与手填栏 |

## 二、仍然不能解决的

- **P01 卷次**：需要回源写本目录，脚本不会编。引用时须带「卷次待核」。
- **P03 占辞可读性**：144 条需对影印页，脚本只做标记。
- **P12《梦林玄解》编译本**：占辞未与崇祯九年刊本逐字对应，需影印复核。
- **P13 置信度**：全部仍为「中」，抽样核验表已出，等人工填结论后才能升等级。
- **T03 引号串行 284 条**：只标记不切分，切分需要人工判断哪里是校语。

## 三、下游使用约束（v0.2 增补）

1. `modern_paraphrase_usable=false` 的条目，不得引用其 `modern_paraphrase`。
2. `quarantine_flag=占辞OCR残留` 的条目，不得作为吉凶依据。
3. `traditional_omen=null` 的条目（理论论述 17 条）只能回答「古人如何论述梦」。
4. `chapter_status=多章待核` 的条目，引用不得写篇名，只能到书题+写本。
5. `conditions_or_qualifiers` 中前缀为「身份:」「时间:」「条件:」的值为机械抽取词组，不是原书条件句。
6. 跨源异说以 `conflicts_v02.jsonl` 为准，异说并列陈述，不投票合并。

## 四、字段增量清单

新增 8 个字段：`juan_status`、`modern_paraphrase_usable`、`quarantine_flag`、`chapter`、`chapter_candidates`、`chapter_status`、`omen_nulled_reason`、`conditions_extract_note`。
原 21 字段一个未删、一个未改名；`record_id` 集合与 `source_index.jsonl` 仍完全一致。

## 五、跨源比对的真实边界（P06 补充结论）

本次比对暴露的不是脚本问题，而是两源词汇体系不重合：

| 项 | 数值 |
| --- | --- |
| 《梦林玄解》(T01) 上位词数 | 229 |
| 敦煌写本 (T03) 梦象短语数 | 1209 |
| 两源完全相同的词 | 9 个：地动、飞翔、照镜、日月、地陷、刀剑、沐浴、鞋履、打人 |

因此 `cross_source_conflicts` 天然稀少，不是漏检。可比对的只有上表 9 个词，每个词下的异说已全部落入 `conflicts_v02.jsonl`（28 组，其中判然相左 7 组）。

已产出 `synonym_map.json` 作为人工同义词表的固定接口：`aligned` 段是可用的 9 个词，`pending` 段为空骨架。**禁止脚本自动向 pending 填词**，填词即等同替古人改词，必须对影印页逐条确认。补齐后重跑 `scripts/_p06_crosscheck.py` 即可扩大召回。

### 各对齐词的异说结论

| 梦象词 | 冲突组数 | 类型 |
| --- | --- | --- |
| 地动 | 3 | 吉凶相反 |
| 飞翔 | 6 | 吉凶相反、条件不同 |
| 照镜 | 6 | 同判并存、条件不同 |
| 日月 | 3 | 条件不同 |
| 地陷 | 3 | 条件不同 |
| 刀剑 | 2 | 条件不同 |
| 沐浴 | 2 | 吉凶相反、条件不同 |
| 鞋履 | 0 | 两源同判或一侧不判 |
| 打人 | 0 | 两源同判或一侧不判 |
