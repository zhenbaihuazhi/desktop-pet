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
# 默认出现在屏幕中央偏上（否则窗口会贴到左上角，气泡在上方就没空间）
root.geometry(f"{sprite.width}x{sprite.height}"
              f"+{(root.winfo_screenwidth() - sprite.width) // 2}"
              f"+{(root.winfo_screenheight() - sprite.height) // 3}")

# ---- 第4课新增：点击弹台词 ----
bubble = None       # 记录当前显示的气泡窗口
bubble_timer = None # 记录"自动关闭"定时器的编号，用来取消还没到点的旧定时器

# 气泡的配色和字体（想换风格，改这里就能整体变）
BUBBLE_FONT    = ("黑体", 13)          # 字体：黑体
BUBBLE_FILL    = "#FFF3F7"             # 气泡底色：极浅粉
BUBBLE_OUTLINE = "#F5A9C0"             # 描边：粉色（贴合爱莉希雅的立绘）
BUBBLE_TEXT    = "#7A3B50"             # 文字：深玫瑰色，黑体下清晰可读

# 气泡尾巴尖要"咬"在立绘内部的哪个位置（坐标从图片左上角算起）
# 当前立绘的左猫耳大约在 x=8~80、y=132~176，取 (45, 110) 让气泡贴住猫耳上方偏左
# 换立绘 / 想微调：改大 → 尾巴尖往右/往下；改小 → 往左/往上
EAR_X = 45   # 尾巴尖的横向目标位置
EAR_Y = 110  # 尾巴尖的纵向目标位置（猫耳顶端上方一点点）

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

def draw_bubble(b, line, w_text, h_text):
    """在气泡窗口里画"圆角主体 + 尾巴 + 文字"。返回气泡的 (宽, 高)。"""
    pad_x, pad_y = 20, 10   # 文字到气泡边缘的留白
    radius = 18             # 圆角半径：越大越圆
    tail_w, tail_h = 18, 12 # 小尾巴的宽和高
    bw = w_text + pad_x * 2
    bh = h_text + pad_y * 2 + tail_h

    cv = tk.Canvas(b, width=bw, height=bh, bg=MAGENTA, highlightthickness=0)
    cv.pack()

    # 气泡主体：圆角矩形（上半部分）
    round_rect(cv, 1, 1, bw - 1, bh - tail_h - 1, radius,
               fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)

    # 小尾巴：底部正中央的"尖尖"，指向角色
    cx = bw // 2
    cv.create_polygon([cx - tail_w // 2, bh - tail_h,
                       cx + tail_w // 2, bh - tail_h,
                       cx, bh - 1],
                      fill=BUBBLE_FILL, outline=BUBBLE_OUTLINE, width=2)

    # 台词文字（黑体，居中）
    cv.create_text(bw // 2, pad_y + h_text // 2, text=line,
                   font=BUBBLE_FONT, fill=BUBBLE_TEXT)
    return bw, bh

def show_line():
    """点一下 → 抽一句台词 → 在角色左上方弹出气泡 → 2.5秒后自动消失"""
    global bubble, bubble_timer
    close_current_bubble()
    line = random.choice(LINES)  # 从台词池随机抽一句

    # 新建一个独立的小窗口当作"气泡"（还是洋红透明的魔法）
    b = tk.Toplevel(root)
    b.overrideredirect(True)
    b.attributes("-topmost", True)
    b.config(bg=MAGENTA)
    b.attributes("-transparentcolor", MAGENTA)

    # 先量文字尺寸
    w_text, h_text = measure_text(b, line)
    bw, bh = draw_bubble(b, line, w_text, h_text)
    b.update_idletasks()

    # 定位：让气泡尾巴尖"咬"在左猫耳上方一点点，主体自然往猫耳左上方延伸
    # 尾巴尖在气泡底部正中央，所以让气泡中点对准 (EAR_X, EAR_Y) 即可
    x = root.winfo_x() + EAR_X - bw // 2
    y = root.winfo_y() + EAR_Y - bh
    # 防溢出：别让气泡跑出屏幕（Windows 的负坐标会跑到屏幕另一头，必须挡住）
    x = min(max(x, 0), root.winfo_screenwidth() - bw)
    y = max(y, 0)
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

# ---- 第5课：拖动 + 位移判断（区分"点一下"和"拖一下"）----
DRAG_THRESHOLD = 5   # 位移超过几像素算"拖动"（小于等于则算"点击"）

drag_start = None    # 记录按下时的（鼠标x, 鼠标y, 窗口x, 窗口y）

def on_press(e):
    """左键按下：记住起点，并关掉正显示的气泡"""
    global drag_start
    close_current_bubble()
    drag_start = (e.x_root, e.y_root, root.winfo_x(), root.winfo_y())

def on_drag(e):
    """按住移动：让窗口跟着鼠标走（起点 + 鼠标挪动的距离）"""
    if drag_start is None:
        return
    mx0, my0, wx0, wy0 = drag_start
    dx = e.x_root - mx0   # 鼠标横向挪了多少
    dy = e.y_root - my0   # 鼠标纵向挪了多少
    root.geometry(f"+{wx0 + dx}+{wy0 + dy}")   # 窗口也挪这么多

def on_release(e):
    """松开：算算鼠标总共挪了多远——
    几乎没动 = 点击（弹台词）；挪远了 = 只是拖动，不弹"""
    global drag_start
    if drag_start is None:
        return
    mx0, my0, wx0, wy0 = drag_start
    # 勾股定理：两点间距离 = 横向差的平方 + 纵向差的平方，再开方
    moved = ((e.x_root - mx0) ** 2 + (e.y_root - my0) ** 2) ** 0.5
    drag_start = None
    if moved <= DRAG_THRESHOLD:
        show_line()   # 没挪多少 → 算点击 → 弹台词

# 事件绑定：左键按住拖动、小位移算点击；右键 → 菜单；Esc → 退出
label.bind("<ButtonPress-1>", on_press)
label.bind("<B1-Motion>", on_drag)
label.bind("<ButtonRelease-1>", on_release)
label.bind("<Button-3>", show_menu)
root.bind("<Escape>", lambda e: quit_pet())

root.mainloop()
