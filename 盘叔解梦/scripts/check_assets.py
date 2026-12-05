# -*- coding: utf-8 -*-
"""赞赏码核验器：查尺寸、比例、色彩通道、是否被转灰度、体积。

用法：
    python scripts/check_assets.py                 # 查默认 assets/zanshang.png
    python scripts/check_assets.py --path a.png    # 查指定文件
    python scripts/check_assets.py --strict        # 有 FAIL 时退出码 1（给 CI / 打包脚本用）

零依赖路径：无 Pillow 时只读 PNG 头（宽高 + color type），能拦住"转灰度"和尺寸越界；
有 Pillow 时额外做饱和度抽样，能拦住"RGB 但内容已灰"的情况。
"""
import argparse
import os
import struct
import sys

DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'zanshang.png')
MAX_SIDE = 420          # 报告页显示 150×150，源图 420 足够，再大只是白涨体积
MIN_SIDE = 200          # 太小会把二维码打糊
MAX_BYTES = 80 * 1024
MIN_SATURATION = 6.0    # 平均饱和度下限（0–255 尺度），低于此值基本可判为被判为灰化

PNG_CT = {0: '灰度', 2: 'RGB 真彩', 3: '调色板', 4: '灰度+alpha', 6: 'RGB+alpha'}


def read_png_header(path):
    with open(path, 'rb') as f:
        head = f.read(33)
    if len(head) < 33 or head[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    if head[12:16] != b'IHDR':
        return None
    w, h, depth, ct = struct.unpack('>IIBB', head[16:26])
    return {'width': w, 'height': h, 'depth': depth, 'color_type': ct}


def check(path, use_pil=True):
    res = {'path': path, 'ok': True, 'fail': [], 'warn': [], 'info': {}}
    if not os.path.isfile(path):
        res['ok'] = False
        res['fail'].append('文件不存在：%s' % path)
        return res

    size = os.path.getsize(path)
    res['info']['bytes'] = size
    if size > MAX_BYTES:
        res['warn'].append('体积 %d 字节超过建议上限 %d（可再 optimize，但不得转灰度）' % (size, MAX_BYTES))

    hdr = read_png_header(path)
    if hdr is None:
        res['ok'] = False
        res['fail'].append('不是合法 PNG（报告内嵌只支持 PNG/JPEG/WEBP，且赞赏码要求 PNG）')
        return res

    w, h, ct, depth = hdr['width'], hdr['height'], hdr['color_type'], hdr['depth']
    res['info'].update({'width': w, 'height': h, 'color_type': ct,
                        'color_type_name': PNG_CT.get(ct, '未知'), 'bit_depth': depth})

    if ct in (0, 4):
        res['ok'] = False
        res['fail'].append('色彩通道为%s——赞赏码被转成灰度，手机扫不出来的典型原因' % PNG_CT[ct])
    if ct == 3:
        res['warn'].append('色彩通道为调色板（P 模式），压缩时可能丢色，建议转回 RGB 再存')

    if w != h:
        res['warn'].append('非正方形（%d×%d），页面按 150×150 等比显示，非方图会被压变形' % (w, h))
    if max(w, h) > MAX_SIDE:
        res['warn'].append('边长 %d 超过建议上限 %d，可等比缩小到 %d 以内' % (max(w, h), MAX_SIDE, MAX_SIDE))
    if min(w, h) < MIN_SIDE:
        res['ok'] = False
        res['fail'].append('边长 %d 低于下限 %d，显示时会被放大发糊' % (min(w, h), MIN_SIDE))

    # 彩色内容抽检（需要 Pillow）
    if use_pil and ct in (2, 6):
        try:
            from PIL import Image
        except ImportError:
            res['warn'].append('未安装 Pillow，跳过饱和度抽检（pip install pillow 后可查"RGB 但内容已灰"）')
            return res
        try:
            im = Image.open(path).convert('RGB').resize((64, 64))
            buf = im.tobytes()                      # 避开 getdata 的弃用告警
            n = len(buf) // 3
            total = 0
            for i in range(0, len(buf), 3):
                r, g, b = buf[i], buf[i + 1], buf[i + 2]
                total += max(r, g, b) - min(r, g, b)
            sat = total / float(n or 1)
            res['info']['mean_saturation'] = round(sat, 1)
            if sat < MIN_SATURATION:
                res['ok'] = False
                res['fail'].append('平均饱和度 %.1f 低于 %.1f——图像基本无彩色，可能已灰化' % (sat, MIN_SATURATION))
        except Exception as e:
            res['warn'].append('饱和度抽检失败：%s' % e)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--path', default=DEFAULT)
    ap.add_argument('--strict', action='store_true', help='有 FAIL 时退出码 1')
    ap.add_argument('--no-pil', action='store_true', help='跳过 Pillow 抽检，只验 PNG 头')
    a = ap.parse_args()

    r = check(a.path, use_pil=not a.no_pil)
    print('核验对象：%s' % r['path'])
    for k, v in r['info'].items():
        print('  %-18s %s' % (k, v))
    for m in r['fail']:
        print('  [FAIL] %s' % m)
    for m in r['warn']:
        print('  [WARN] %s' % m)
    print('结论：%s' % ('通过' if r['ok'] else '不通过'))
    if a.strict and not r['ok']:
        sys.exit(1)


if __name__ == '__main__':
    main()
