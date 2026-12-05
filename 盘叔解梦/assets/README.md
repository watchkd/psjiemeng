# assets 说明

## zanshang.png

报告页脚内嵌的赞赏码。要求：

- **色彩通道必须是 RGB**（PNG color type 2 或 6）。**压图时不得转灰度**——`convert('L')` 会把彩色二维码变成灰的，手机上扫不出来。这一条是出过事故的，不是理论风险。
- 尺寸 420×420，正方形，二维码自然尺寸 380×380，页面按 150×150 显示。
- 体积控制靠等比缩小 + `optimize=True`，不靠降色深、不靠转灰度。

压图正确写法：

```python
from PIL import Image
im = Image.open(src).convert('RGB')          # 只做 RGB 归一，不做 L
im.thumbnail((420, 420), Image.LANCZOS)
im.save(dst, optimize=True)
```

交付前核验（有 FAIL 不许发）：

```bash
python scripts/check_assets.py --strict
```

替换二维码时保持文件名 `zanshang.png`。`report.py` 也认 `zanshang.jpg/.jpeg/.webp`、`赞赏码.png` 等候选名，但 PNG 是首选——JPEG 有损压缩会把二维码边缘糊掉，降低扫码成功率。
