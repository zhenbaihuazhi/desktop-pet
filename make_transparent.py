# -*- coding: utf-8 -*-
# 临时工具：把 jpg 自动抠图成透明 PNG
# 用法：python make_transparent.py <图片路径> [--height 高度]
#   例：python make_transparent.py "我的立绘.jpg" --height 500
# 步骤（注意顺序！）：
#   1. 先缩小到目标尺寸  ← 关键：必须在抠图之前缩小
#   2. 洪水填充——从边缘把背景变透明
#   3. 腐蚀——去掉边缘一圈"角色+背景混合"的像素（粉色光晕）
# 为什么先缩小：如果在抠图之后缩小，缩小会重新生成"半透明"的柔边像素，
#   它们在 main.py 叠到洋红底上会产生粉紫色的光晕边。
import os
import sys
from PIL import Image, ImageDraw, ImageFilter

# ---- 源图从命令行传入（记得加上双引号）----
# 例：python make_transparent.py "D:\图片\我的立绘.jpg"
args = sys.argv[1:]
RESIZE_H = 500
if "--height" in args:
    i = args.index("--height")
    RESIZE_H = int(args[i + 1])
    del args[i:i + 2]

if not args:
    print("用法：python make_transparent.py <图片路径> [--height 高度]")
    sys.exit(1)

SRC = args[0]
if not os.path.exists(SRC):
    print(f"找不到图片：{SRC}")
    print("请把要抠图的图片路径传给脚本，例如：")
    print('  python make_transparent.py "你的图片.jpg"')
    sys.exit(1)

# 输出固定写到程序旁边的 assets/eli.png，不管从哪运行都能找到
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE_DIR, "assets", "eli.png")

THRESH = 50       # 颜色接近程度：越大抠得越多，也可能误伤角色
ERODE_PX = 2      # 边缘向内收几像素（去掉粉色光晕）

# ---- 第1步：先缩小（此时还是不含透明通道的 RGB 图） ----
img = Image.open(SRC).convert("RGB")
w, h = img.size
img = img.resize((int(w * RESIZE_H / h), RESIZE_H), Image.LANCZOS)
w, h = img.size
img = img.convert("RGBA")

# ---- 第2步：洪水填充抠背景 ----
seeds = [
    (0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1),
    (w // 2, 0), (w // 2, h - 1), (0, h // 2), (w - 1, h // 2),
]
for s in seeds:
    ImageDraw.floodfill(img, s, (0, 0, 0, 0), thresh=THRESH)

# ---- 第3步：腐蚀，去掉边缘混色层 ----
# MinFilter(3) = 取3x3区域最小值，贴着透明区的像素会被抹掉
for _ in range(ERODE_PX):
    alpha = img.getchannel("A").filter(ImageFilter.MinFilter(3))
    img.putalpha(alpha)

# ---- 统计透明占比 + 检查是否还有半透明像素 ----
h_hist = img.histogram()
transp = h_hist[768]
partial = sum(h_hist[768 + 1:768 + 255])
print("total:", w * h, "transparent:", transp,
      "partial-alpha:", partial, "ratio:", round(transp / (w * h), 2))

img.save(OUT)
print("saved:", OUT, "size:", img.size)
