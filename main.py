# -*- coding: utf-8 -*-
# 第4课：点击弹随机台词
import os
import tkinter as tk
import random  # 随机工具：抽台词用
from PIL import Image, ImageTk

MAGENTA = "#FF00FF"

# ---- 程序自己的文件夹（不管从哪儿启动，都从这儿找资源）----
# __file__ 是"这个程序文件自己"的路径；abspath 把它转成绝对路径，
# 再取它所在的文件夹。这样就算你在别的文件夹运行本程序，也能找到 assets。
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SPRITE_PATH = os.path.join(BASE_DIR, "assets", "eli.png")

# 台词池：爱莉希雅风格的句子，点击时随机抽一句
# 你可以随时往这个列表里加自己的句子（注意每句用逗号隔开）
LINES = [
    "诶嘿，你点到我啦~",
    "像我这么可爱的女孩子，可不多见哦~",
    "又在偷偷想我吗？",
    "今天也要好好吃饭呀~",
    "你认真的样子，最迷人了。",
    "别担心，我一直都在你身边。",
    "外面下雨了，记得带伞哦。",
    "嗯…发呆的样子也很可爱呢。",
    "抱抱我嘛~",
    "晚点见，我的伙伴~",
    "嗨,好久不见",
    "和女孩子独处时,可要好好看向对方的眼睛哦",
    "爱莉希雅的贴心提示,你可以尽情依赖爱莉希雅",
]

root = tk.Tk()
root.overrideredirect(True)
root.attributes("-topmost", True)
root.config(bg=MAGENTA)
root.attributes("-transparentcolor", MAGENTA)

# ---- 立绘上屏（第3课的成果） ----
sprite = Image.open(SPRITE_PATH).convert("RGBA")
bg_img = Image.new("RGBA", sprite.size, MAGENTA + "FF")
merged = Image.alpha_composite(bg_img, sprite)
photo = ImageTk.PhotoImage(merged.convert("RGB"))
label = tk.Label(root, image=photo, bg=MAGENTA)
label.pack()
root.geometry(f"{sprite.width}x{sprite.height}")

# ---- 第4课新增：点击弹台词 ----
bubble = None       # 记录当前显示的气泡窗口
bubble_timer = None # 记录"自动关闭"定时器的编号，用来取消还没到点的旧定时器

# 气泡的配色和字体（想换风格，改这里就能整体变）
BUBBLE_FONT    = ("黑体", 13)          # 字体：黑体
BUBBLE_FILL    = "#FFF3F7"             # 气泡底色：极浅粉
BUBBLE_OUTLINE = "#F5A9C0"             # 描边：粉色（贴合爱莉希雅的立绘）
BUBBLE_TEXT    = "#7A3B50"             # 文字：深玫瑰色，黑体下清晰可读

def close_current_bubble():
    """关掉现在显示的气泡，并取消它的定时器（避免点太快叠成一摞）"""
    global bubble, bubble_timer
    if bubble_timer is not None:
        root.after_cancel(bubble_timer)  # 取消"还没到点"的自动关闭
        bubble_timer = None
    if bubble is not None and bubble.winfo_exists():
        bubble.destroy()
    bubble = None

def round_rect(cv, x1, y1, x2, y2, r, **kw):
    """在 canvas 上画一个圆角矩形（tkinter 没有原生圆角，用平滑多边形模拟）"""
    pts = [x1+r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y2-r, x2, y2,
           x2-r, y2, x1+r, y2, x1, y2, x1, y2-r, x1, y1+r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)

def measure_text(b, line):
    """量出文字真实占多大，返回 (宽, 高)，好让气泡刚好包住它"""
    tmp = tk.Label(b, text=line, font=BUBBLE_FONT)
    tmp.pack()
    b.update_idletasks()
    size = (tmp.winfo_reqwidth(), tmp.winfo_reqheight())
    tmp.destroy()
    return size

def draw_bubble(b, line, w_text, h_text, tail_up):
    """在气泡窗口里画"圆角主体 + 尾巴 + 文字"。
    tail_up=True 表示尾巴朝上（气泡在角色脚下）。返回气泡的 (宽, 高)。"""
    pad_x, pad_y = 20, 10   # 文字到气泡边缘的留白
    radius = 18             # 圆角半径：越大越圆
    tail_w, tail_h = 18, 12 # 小尾巴的宽和高
    bw = w_text + pad_x * 2
    bh = h_text + pad_y * 2 + tail_h

    cv = tk.Canvas(b, width=bw, height=bh, bg=MAGENTA, highlightthickness=0)
    cv.pack()

    cx = bw // 2
    if tail_up:
        # 尾巴朝上：尾巴占顶部一小截，圆角主体在下面
        round_rect(cv, 1, tail_h + 1, bw - 1, bh - 1, radius,
                   fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)
        cv.create_polygon([cx - tail_w // 2, tail_h,
                           cx + tail_w // 2, tail_h,
                           cx, 1],
                          fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)
        text_y = tail_h + pad_y + h_text // 2
    else:
        # 尾巴朝下：主体在上，尾巴在底部
        round_rect(cv, 1, 1, bw - 1, bh - tail_h - 1, radius,
                   fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)
        cv.create_polygon([cx - tail_w // 2, bh - tail_h,
                           cx + tail_w // 2, bh - tail_h,
                           cx, bh - 1],
                          fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)
        text_y = pad_y + h_text // 2

    cv.create_text(bw // 2, text_y, text=line, font=BUBBLE_FONT, fill=BUBBLE_TEXT)
    return bw, bh

def show_line():
    """点一下 → 抽一句台词 → 在角色头顶（或脚下）弹出气泡 → 2.5秒后自动消失"""
    global bubble, bubble_timer
    close_current_bubble()
    line = random.choice(LINES)  # 从台词池随机抽一句

    # 新建一个独立的小窗口当作"气泡"（还是洋红透明的魔法）
    b = tk.Toplevel(root)
    b.overrideredirect(True)
    b.attributes("-topmost", True)
    b.config(bg=MAGENTA)
    b.attributes("-transparentcolor", MAGENTA)

    # 先量文字尺寸，判断气泡放头顶还是脚下
    w_text, h_text = measure_text(b, line)
    approx_h = h_text + 10 * 2 + 12   # 粗略高度：文字 + 上下留白 + 尾巴
    tail_up = (root.winfo_y() - approx_h) < 0  # 头顶放不下 → 翻到脚下

    bw, bh = draw_bubble(b, line, w_text, h_text, tail_up)
    b.update_idletasks()

    # 定位：和角色水平对齐，尾巴尖贴着角色（头顶或脚下）
    x = root.winfo_x() + (root.winfo_width() - bw) // 2
    if tail_up:
        y = root.winfo_y() + root.winfo_height() + 2   # 角色下方，尾巴朝上
    else:
        y = root.winfo_y() - bh + 2                     # 角色上方，尾巴朝下
    # 防溢出：别让气泡超出屏幕右/下边缘（左/上边缘 Windows 自己会兜底）
    x = min(max(x, 0), root.winfo_screenwidth() - bw)
    b.geometry(f"+{x}+{y}")
    bubble = b

    # 2.5秒后自动关闭；定时器编号存起来，下次弹新气泡时先取消旧的
    def close():
        global bubble, bubble_timer
        if bubble is b:
            bubble = None
            bubble_timer = None
        if b.winfo_exists():
            b.destroy()
    bubble_timer = root.after(2500, close)

# ---- 退出方式：右键弹菜单 / 按 Esc（桌宠没有标题栏，得给它一条"后门"）----
def quit_pet():
    root.destroy()

pet_menu = tk.Menu(root, tearoff=0)
pet_menu.add_command(label="退出", command=quit_pet)

def show_menu(e):
    pet_menu.tk_popup(e.x_root, e.y_root)

# 事件绑定：左键点击角色 → 弹台词；右键 → 菜单；Esc → 退出
label.bind("<Button-1>", lambda e: show_line())
label.bind("<Button-3>", show_menu)
root.bind("<Escape>", lambda e: quit_pet())

root.mainloop()
