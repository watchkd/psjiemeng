# -*- coding: utf-8 -*-
"""解梦 HTML 报告：单文件、内嵌样式与赞赏码，不依赖任何外链。

用法：
    python scripts/report.py --json dream.json --out 解梦报告.html
    python scripts/report.py --demo --out 解梦报告.html     # 用内置样例自检

dream.json 结构（缺字段自动降级，不报错）：
{
  "title":      "水浅大鱼",                     # 页面主标题
  "subtitle":   "人抓了，我没伸手",              # 副标题，一句话
  "dream_date": "2026-12-04",                   # 做梦那晚，可留空
  "dream_text": "用户原话……",                   # 梦的原话，原文照录
  "core":       "梦的核心画面一句话",             # 还原画面
  "symbols":    [{"name":"水浅","in_dream":"…","holds":"…","ancient":"…"}],
  "quotes":     [{"text":"梦见大鱼，凶；小鱼，吉","source":"敦煌本《解梦书》"}],
  "reading":    ["第一段", "第二段"],             # 我的判断
  "want":       {"x":"这条鱼","y":"一条不用改自己就能拿住的大鱼"},
  "echo":       "因为你要的是 Y，所以梦里你才……",  # 回扣检验，必填
  "moves":      ["落地建议一", "落地建议二"],
  "asks":       ["追问一", "追问二"],
  "note":       "额外的分寸提示，可留空"
}

硬规则：
  · want.x / want.y 必须成句出现「你要的不是 X，是 Y。」，缺则页面标红提示未完成。
  · 页脚固定：赞赏码（assets/zanshang.png 自动内嵌）＋《苍盘命书》邀请，署名盘叔。
  · 引文只写书名或写本号，不写页码、不列为清单。
"""
import argparse
import sys
import base64
import html
import json
import os
from datetime import datetime

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(BASE, 'assets')

REPO = 'https://gitcode.com/user/jyjy2025/repos'
MINGSHU_URL = 'https://mp.weixin.qq.com/s/9NFaItizyhEpjDzmTyEcPQ'
SLOGAN = '梦里的事不做数，梦里认出来的事做数'
SUBLOG = '梦是象，象底下是你此刻过不去的那件事。'
QR_CANDIDATES = ('zanshang.png', 'zanshang.jpg', 'zanshang.jpeg', 'zanshang.webp',
                 '赞赏码.png', '赞赏码.jpg', '赞赏码.jpeg', 'qr.png')
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}


def e(s):
    return html.escape(str(s), quote=False)


# ─────────────────────── 赞赏码 ───────────────────────
def qr_data_uri():
    """assets/ 下有赞赏码则 base64 内嵌；没有就显示文字占位，不画假码。"""
    for name in QR_CANDIDATES:
        p = os.path.join(ASSETS, name)
        if os.path.isfile(p):
            ext = os.path.splitext(p)[1].lower()
            if ext in MIME:
                with open(p, 'rb') as f:
                    return 'data:%s;base64,%s' % (MIME[ext], base64.b64encode(f.read()).decode())
    return ''


# ─────────────────────── 样式 ───────────────────────
CSS = """
:root{--paper:#f6f0e4;--ink:#221f1c;--sub:#6b6256;--rule:#dad0bb;--seal:#9c3a2e;
 --jade:#3f6b52;--gold:#8a6d3b;--night:#2f2a24}
*{box-sizing:border-box}
body{margin:0;background:#e7e0d2;color:var(--ink);
 font-family:"Songti SC","SimSun","Noto Serif CJK SC",serif;line-height:1.9;-webkit-font-smoothing:antialiased}
.wrap{max-width:860px;margin:0 auto;background:var(--paper);padding:52px 56px 0;
 box-shadow:0 2px 24px rgba(0,0,0,.12)}
header.head{border-bottom:3px double var(--rule);padding-bottom:26px;margin-bottom:34px}
.kicker{font-size:12px;letter-spacing:.42em;color:var(--sub);margin-bottom:14px}
h1{font-size:42px;margin:0 0 8px;letter-spacing:.08em;font-weight:600;line-height:1.25}
h1 small{display:block;font-size:15px;color:var(--sub);letter-spacing:.1em;margin-top:12px;font-weight:400}
.meta{font-size:12.5px;color:var(--sub);margin-top:16px;letter-spacing:.04em}
h2{font-size:17px;letter-spacing:.22em;margin:44px 0 16px;padding-left:12px;
 border-left:4px solid var(--seal);font-weight:600}
h2 em{font-style:normal;font-size:12px;color:var(--sub);letter-spacing:.1em;margin-left:10px}
p{margin:0 0 14px;font-size:15px;text-indent:2em}
.core{font-size:19px;line-height:2;color:var(--night);border-left:2px solid var(--gold);
 padding:4px 0 4px 18px;margin:6px 0 20px;letter-spacing:.02em;text-indent:0}
.raw{background:#efe7d7;border:1px solid var(--rule);padding:16px 20px;font-size:14px;
 color:#4a443b;margin:0 0 8px;white-space:pre-wrap;text-indent:0}
.raw b{display:block;font-size:11.5px;letter-spacing:.24em;color:var(--sub);font-weight:400;margin-bottom:8px}
.sym{border:1px solid var(--rule);background:#faf6ec;padding:16px 20px;margin:12px 0}
.sym .nm{font-size:17px;letter-spacing:.1em;color:var(--seal);margin:0 0 8px;font-weight:600}
.sym dl{margin:0;font-size:14px}
.sym dt{color:var(--sub);font-size:11.5px;letter-spacing:.2em;margin-top:8px}
.sym dd{margin:2px 0 0}
.quotes{margin:6px 0 0}
.q{border-left:2px solid var(--rule);padding:0 0 0 18px;margin:0 0 18px}
.q .t{font-size:16.5px;line-height:1.95;color:var(--night);margin:0 0 6px}
.q .t:before{content:"「";color:var(--gold)}
.q .t:after{content:"」";color:var(--gold)}
.q .s{font-size:12.5px;color:var(--sub);letter-spacing:.06em;margin:0}
.want{background:#fbf3ee;border:1px solid #e3c9c1;border-top:4px solid var(--seal);
 padding:24px 26px;margin:8px 0 18px}
.want .k{font-size:11.5px;letter-spacing:.3em;color:var(--seal);margin:0 0 12px}
.want .line{font-size:20px;line-height:2;letter-spacing:.03em;margin:0 0 6px}
.want .line b{color:var(--seal);font-weight:600}
.want .x{color:#8a7f70;text-decoration:line-through;text-decoration-color:#c9b9a6}
.want .echo{font-size:14.5px;color:#4a443b;margin:14px 0 0;padding-top:14px;border-top:1px dotted #ddc8bd}
.warnbox{background:var(--seal);color:#fff;padding:12px 18px;font-size:13.5px;margin:10px 0}
ul.list{margin:6px 0 0;padding-left:20px;font-size:15px}
ul.list li{margin:7px 0}
ul.check{list-style:none;padding:0;margin:6px 0 0;font-size:15px}
ul.check li{margin:9px 0}
ul.check li:before{content:"□";margin-right:11px;color:var(--sub)}
.note{background:#faf6ec;border:1px solid var(--rule);padding:16px 20px;font-size:13.5px;
 color:#4a443b;margin-top:16px}
footer{max-width:860px;margin:56px auto 0;border-top:3px double var(--rule);
 padding:34px 56px 40px;background:#efe8da}
.slogan{text-align:center;font-size:21px;letter-spacing:.14em;color:var(--seal);margin:0 0 6px}
.sublog{text-align:center;font-size:13px;color:var(--sub);margin-bottom:26px}
.offer{display:grid;grid-template-columns:200px 1fr;gap:28px;align-items:start}
.qr{text-align:center;font-size:12px;color:var(--sub)}
.qr img{width:150px;height:150px;object-fit:contain;background:#fff;padding:6px;border:1px solid var(--rule)}
.qr .none{width:150px;height:150px;display:flex;align-items:center;justify-content:center;
 border:1px dashed var(--rule);color:#a89b85;font-size:11px;line-height:1.7;padding:10px;margin:0 auto}
.tit{font-size:15px;font-weight:600;letter-spacing:.06em;margin:0 0 6px}
.tit i{font-style:normal;color:var(--seal);font-size:12px;margin-left:8px;letter-spacing:.1em}
.desc{font-size:13.5px;color:#3a352e;margin:0 0 14px;line-height:1.85}
.btn{display:inline-block;text-decoration:none;background:var(--seal);color:#fff;font-size:13.5px;
 padding:9px 22px;letter-spacing:.1em;border-radius:2px}
.btn.ghost{background:transparent;color:var(--jade);border:1px solid var(--jade);margin-left:10px}
.sig{margin-top:26px;font-size:12px;color:var(--sub);border-top:1px solid var(--rule);
 padding-top:14px;line-height:1.95}
.sig a{color:var(--sub)}
@media print{body{background:#fff}.wrap{box-shadow:none;max-width:none}footer{background:#fff}}
@media (max-width:640px){.wrap{padding:30px 22px 0}footer{padding:26px 22px 32px}
 .offer{grid-template-columns:1fr}h1{font-size:32px}.want .line{font-size:17px}}
"""


# ─────────────────────── 页脚 ───────────────────────
def footer_html():
    qr = qr_data_uri()
    if qr:
        qr_block = '<img src="%s" alt="赞赏码">' % qr
    else:
        qr_block = '<div class="none">赞赏码位<br>把图片放到<br>assets/zanshang.png<br>即自动内嵌</div>'
    return f"""
<footer>
  <p class="slogan">{e(SLOGAN)}</p>
  <p class="sublog">{e(SUBLOG)}</p>
  <div class="offer">
    <div class="qr">
      {qr_block}
      <div style="margin-top:8px">扫码请盘叔喝一盏茶</div>
    </div>
    <div>
      <p class="tit">《苍盘命书》· 把这一盘看得更深<i>盘叔 出品</i></p>
      <p class="desc">这次解的是梦，看见的是你此刻的处境。<br>
      至于命里那一盘——格局高低、岁运起伏、六亲缘分，解梦管不到，也不该由解梦来管。</p>
      <a class="btn" href="{MINGSHU_URL}" target="_blank" rel="noopener">体验《苍盘命书》</a>
      <a class="btn ghost" href="{REPO}" target="_blank" rel="noopener">技能包源仓库</a>
    </div>
  </div>
  <div class="sig">
    署名：盘叔（野生你盘叔）　·　本报告由「盘叔解梦」技能生成，判据见 references 与 SKILL.md。<br>
    赞赏只为这一盏茶，不换取结论：判据不因赞赏改动，结论不因赞赏改口。<br>
    本报告只读梦象与你此刻的处境，不判吉凶祸福、不做疾病诊断、不给应验承诺。<br>
    仓库：<a href="{REPO}" target="_blank" rel="noopener">{REPO}</a>　·　生成于 {datetime.now():%Y-%m-%d %H:%M}
  </div>
</footer>
"""


def page(title, body):
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
{body}
</div>
{footer_html()}
</body>
</html>
"""


# ─────────────────────── 各区块 ───────────────────────
def head_html(d):
    date = d.get('dream_date') or ''
    meta_bits = []
    if date:
        meta_bits.append('梦于 %s' % date)
    meta_bits.append('批断于 %s' % datetime.now().strftime('%Y-%m-%d'))
    sub = '<small>%s</small>' % e(d['subtitle']) if d.get('subtitle') else ''
    return f"""
<header class="head">
  <div class="kicker">东 方 解 梦 · 梦 象 批 断</div>
  <h1>{e(d.get('title') or '解梦')}{sub}</h1>
  <div class="meta">{e('　·　'.join(meta_bits))}</div>
</header>
"""


def restore_html(d):
    parts = ['<h2>一、梦的还原<em>先把画面摆正</em></h2>']
    if d.get('core'):
        parts.append('<p class="core">%s</p>' % e(d['core']))
    if d.get('dream_text'):
        parts.append('<div class="raw"><b>你 说 的 梦</b>%s</div>' % e(d['dream_text']))
    return '\n'.join(parts)


def symbols_html(d):
    syms = d.get('symbols') or []
    if not syms:
        return ''
    out = ['<h2>二、拆象<em>一个个物，落回你身上</em></h2>']
    for s in syms:
        rows = []
        if s.get('in_dream'):
            rows.append('<dt>在 你 梦 里</dt><dd>%s</dd>' % e(s['in_dream']))
        if s.get('holds'):
            rows.append('<dt>通 常 承 载</dt><dd>%s</dd>' % e(s['holds']))
        if s.get('ancient'):
            rows.append('<dt>古 人 怎 么 说</dt><dd>%s</dd>' % e(s['ancient']))
        out.append('<div class="sym"><p class="nm">%s</p><dl>%s</dl></div>' % (e(s['name']), ''.join(rows)))
    return '\n'.join(out)


def quotes_html(d):
    qs = d.get('quotes') or []
    if not qs:
        return ''
    out = ['<h2>三、旧书里怎么断这个象<em>只点书名，不列清单</em></h2>', '<div class="quotes">']
    for q in qs:
        out.append('<div class="q"><p class="t">%s</p><p class="s">— %s</p></div>'
                   % (e(q.get('text', '')), e(q.get('source', '旧书所载'))))
    out.append('</div>')
    return '\n'.join(out)


def reading_html(d):
    ps = d.get('reading') or []
    if not ps:
        return ''
    out = ['<h2>四、我的判断<em>这一段是给你自己的</em></h2>']
    for p in ps:
        out.append('<p>%s</p>' % e(p))
    return '\n'.join(out)


def _present(key, want, d):
    """与页面判据对齐：缺 x/y 页面标红「未完成」；缺 echo 则缺回扣句。"""
    if key == 'echo':
        return bool(str(d.get('echo') or '').strip())
    v = want.get(key)
    return bool(str(v).strip()) if v is not None else False


def want_html(d):
    w = d.get('want') or {}
    x, y = w.get('x'), w.get('y')
    if not (x and y):
        return ('<h2>五、你要的是什么<em>渴望定位</em></h2>'
                '<div class="warnbox">渴望尚未命名：缺「你要的不是 X，是 Y」这一句，本次解梦未完成。</div>')
    echo = ''
    if d.get('echo'):
        echo = '<p class="echo">%s</p>' % e(d['echo'])
    return f"""
<h2>五、你要的是什么<em>渴望定位</em></h2>
<div class="want">
  <p class="k">这 一 句 是 整 篇 的 核 心</p>
  <p class="line">你要的不是 <span class="x">{e(x)}</span> ，是 <b>{e(y)}</b> 。</p>
  {echo}
</div>
"""


def moves_html(d):
    ms = d.get('moves') or []
    if not ms:
        return ''
    out = ['<h2>六、落到现实<em>能做的一两件事</em></h2>', '<ul class="list">']
    for m in ms:
        out.append('<li>%s</li>' % e(m))
    out.append('</ul>')
    return '\n'.join(out)


def asks_html(d):
    aks = d.get('asks') or []
    if not aks:
        return ''
    out = ['<h2>七、还想问你<em>答了才好往下走</em></h2>', '<ul class="check">']
    for a in aks:
        out.append('<li>%s</li>' % e(a))
    out.append('</ul>')
    return '\n'.join(out)


def note_html(d):
    n = d.get('note')
    if not n:
        return ''
    return '<div class="note">%s</div>' % e(n)


# ─────────────────────── 组装 ───────────────────────
def build(d, out_path):
    body = '\n'.join(filter(None, [
        head_html(d),
        restore_html(d),
        symbols_html(d),
        quotes_html(d),
        reading_html(d),
        want_html(d),
        moves_html(d),
        asks_html(d),
        note_html(d),
    ]))
    html_text = page(d.get('title') or '解梦报告', body)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html_text)
    return out_path


DEMO = {
    "title": "浅水里的大鱼",
    "subtitle": "别人伸手就抓，我走过去没停",
    "dream_date": "2026-12-04",
    "dream_text": "梦见自己在小河边走过，河边有很多小水塘，很浅但里面有大鱼，有个人还抓了一只。我并不怎么想去抓鱼，而是继续往前走。",
    "core": "一路走过去，满地的浅水都摊着大鱼，别人一伸手就抓到了，你连脚都没停。",
    "symbols": [
        {"name": "水浅", "in_dream": "河边一排水塘，浅得能看见底",
         "holds": "梦里的水多是你此刻的处境：水位低，是这片地方托不住什么。",
         "ancient": "旧书写水，最忌「水竭」「井涸」，多作忧、作耗看；清水则多作吉看。你这一片是浅，不是浊。"},
        {"name": "大鱼", "in_dream": "池子小，鱼却大，不合常理",
         "holds": "鱼是可得之物、是机会，也指身上那点活的力气。鱼大到不合池子的量，就不是你的份。",
         "ancient": "古人断鱼分得很细：得鱼、捕鱼都作利看，唯独「大鱼」单立一条作凶，要「大鱼不多」才转吉。"},
        {"name": "别人抓了", "in_dream": "有人伸手就抓到，还说好抓",
         "holds": "这一笔是梦在替你算账：那条鱼真的够得着，问题不在难度。",
         "ancient": "旧书有「拾得财物，失财」一说——白得的东西，古人从不当得看。"},
        {"name": "继续往前走", "in_dream": "没停，也没回头",
         "holds": "动作比念头诚实。走开不是不敢，是这件事没进你的账。",
         "ancient": "梦里走路，旧书多作「行路」看：路平阔主顺，路险隘主阻。你走的是河边的路，不险，也不通到哪儿去。"},
    ],
    "quotes": [
        {"text": "梦见得鱼，百事如意；梦见捕鱼，县事吉", "source": "敦煌本《解梦书》"},
        {"text": "梦见大鱼，凶；小鱼，吉", "source": "敦煌本《解梦书》"},
        {"text": "梦见鱼在井，贵人通好，得财", "source": "《周公解梦书》"},
    ],
    "reading": [
        "这个梦里最要紧的不是鱼，是你一路走过去没停。抓不到是能力的事，不想抓是立场的事。",
        "把四样摆在一起看：水浅，是说这片地方撑不住大鱼；鱼大，是说那样东西本身不小；别人抓了，是说它真的够得着；你走开了，是说它没进你的账。这四句合起来只有一句意思——东西是好东西，可它不是给你的那种好。",
        "你说「抓了也没啥价值」，这句说得很快，快得像提前备好的。人不想一样东西，常会先给它降价：降了价，不伸手就成了自己的选择，而不是自己的不够。所以有两种可能：一种是你确实不认这个价，有自己的尺子；另一种是你怕接了，就等于承认自己也在乎。前一种不取，事后不会想；后一种不取，会反复想。",
        "旧书断鱼，凶从来不在鱼多鱼少，在「取」与「不取」之间——他们断的不是运气，是人心里有没有离开这件事。你既然走过去了，就该问一句：你是真离开，还是只是没伸手。",
    ],
    "want": {"x": "那条谁都能抓的大鱼", "y": "一样不用改自己、也够得着的东西"},
    "echo": "因为你要的是「不用改自己也能拿住」，所以梦里你才站在池边看了一眼就走了——伸手抓它，等于认下「我也要抢这种好」；不伸手，你才保得住自己那把尺子。这不是清高，是你给自己留的最后一点评判权。",
    "moves": [
        "把那条鱼具体写下来：是什么机会、谁递过来的、要你让出什么。写不出「让出什么」，说明你还没算过账，只是先给它降了价。",
        "问自己一句实话：这件事如果明天被别人做成，半年后我想起来，是「不关我事」，还是「疼一下」。前者是真不要，后者是怕。",
        "这一周先别做决定，但把「我要的那条鱼长什么样」写三行。写清楚标准，下一次就不用靠梦里走开的方式来拒绝。",
    ],
    "asks": [
        "劝你「好抓」的那个人是谁，跟你什么关系？",
        "你说「没啥价值」，是真算过账，还是第一反应觉得它不上档次？",
        "最近是不是正有一件事，所有人都说好，而你一直没动？",
    ],
    "note": "这一篇只读梦象与你眼下的处境。梦里走过去，不代表现实里也该走开；反过来说，现实里若一直悬着，这梦多半还会再来一次。",
}


def main():
    ap = argparse.ArgumentParser(description='解梦 HTML 报告生成器')
    ap.add_argument('--json', help='解梦数据 json 文件路径')
    ap.add_argument('--demo', action='store_true', help='用内置样例生成，便于自检')
    ap.add_argument('--out', required=True, help='输出 html 路径')
    ap.add_argument('--strict', action='store_true',
                    help='want.x / want.y / echo 缺任一项时退出码 1（交付前自检用）')
    args = ap.parse_args()

    if args.demo:
        data = DEMO
    elif args.json:
        with open(args.json, encoding='utf-8-sig') as f:   # Windows 记事本存的 json 带 BOM，得容
            data = json.load(f)
    else:
        ap.error('要么给 --json，要么加 --demo')

    want = data.get('want') or {}
    miss_xy = [k for k in ('x', 'y') if not _present(k, want, data)]
    miss_echo = not _present('echo', want, data)
    bad = bool(miss_xy or miss_echo)
    p = build(data, args.out)
    size = os.path.getsize(p)
    print('OK -> %s (%d bytes)' % (p, size))
    if miss_xy:
        print('FAIL: want.%s 缺失，页面会标红「本次解梦未完成」' % '/want.'.join(miss_xy))
    if miss_echo:
        print('FAIL: echo 缺失，「因为你要的是 Y，所以梦里你才……」这句没写，回扣断了')
    if not qr_data_uri():
        print('WARN: assets/ 下没找到赞赏码，页脚将显示占位框')
        if args.strict:
            sys.exit(2)
    if bad and args.strict:
        sys.exit(1)


if __name__ == '__main__':
    main()
