# -*- coding: utf-8 -*-
# 第4课：点击弹随机台词
import json
import os
import random  # 随机工具：抽台词用
import threading  # v0.3 第9课：后台线程，让 AI 请求不卡界面
import time       # v0.3：记录开聊天时间，防止双击弹台词
import tkinter as tk
from PIL import Image, ImageTk
from ask_ai import ask_ai   # v0.3：第6课写的 AI 对话函数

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

def show_bubble(text):
    """在角色左上方弹出一个文字气泡，2.5秒后自动消失（v0.3 起接受指定文字）"""
    global bubble, bubble_timer
    close_current_bubble()

    # 新建一个独立的小窗口当作"气泡"（还是洋红透明的魔法）
    b = tk.Toplevel(root)
    b.overrideredirect(True)
    b.attributes("-topmost", True)
    b.config(bg=MAGENTA)
    b.attributes("-transparentcolor", MAGENTA)

    # 先量文字尺寸
    w_text, h_text = measure_text(b, text)
    bw, bh = draw_bubble(b, text, w_text, h_text)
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


def show_line():
    """点一下 → 抽一句随机台词 → 显示气泡"""
    show_bubble(random.choice(LINES))


# 单击/双击区分：单击延迟一点弹台词，双击（开聊天）就取消掉，避免双击弹两次台词
click_timer = None   # 记录"延迟弹台词"的定时器编号
last_chat_at = 0.0   # 上次打开聊天窗的时间（秒）——双击第二击的松开不弹台词
chat_win = None      # 记录已打开的聊天窗（防止重复开窗）

def schedule_line():
    """延迟一点再弹随机台词（给双击留出判断时间）"""
    global click_timer
    if click_timer is not None:
        root.after_cancel(click_timer)   # 先取消旧的，避免重复
    click_timer = root.after(250, show_line)

# ---- 退出方式：右键弹菜单 / 按 Esc（桌宠没有标题栏，得给它一条"后门"）----
def quit_pet():
    root.destroy()

pet_menu = tk.Menu(root, tearoff=0)
pet_menu.add_command(label="退出", command=quit_pet)

def show_menu(e):
    pet_menu.tk_popup(e.x_root, e.y_root)

# ---- 第5课：拖动 + 位移判断（区分"点一下"和"拖一下"）----
DRAG_THRESHOLD = 5   # 位移超过几像素算"拖动"（小于等于则算"点击"）

# 通用窗口拖动（桌宠本体和聊天窗共用，第9课抽取）
def drag_begin(store, e, win):
    """记住拖动起点：鼠标屏幕坐标 + 窗口位置"""
    store.update(x=e.x_root, y=e.y_root, wx=win.winfo_x(), wy=win.winfo_y())

def drag_move(store, e, win):
    """让窗口跟着鼠标走（起点 + 鼠标挪动的距离）"""
    win.geometry(f"+{store['wx'] + e.x_root - store['x']}"
                 f"+{store['wy'] + e.y_root - store['y']}")

drag_start = None    # 记录拖动状态（None = 没在拖）

def on_press(e):
    """左键按下：记住起点，并关掉正显示的气泡"""
    global drag_start
    close_current_bubble()
    drag_start = {}
    drag_begin(drag_start, e, root)

def on_drag(e):
    """按住移动：让窗口跟着鼠标走"""
    if drag_start:
        drag_move(drag_start, e, root)

def on_release(e):
    """松开：算算鼠标总共挪了多远——
    几乎没动 = 点击（弹台词）；挪远了 = 只是拖动，不弹"""
    global drag_start
    if drag_start is None:
        return
    # 勾股定理：两点间距离 = 横向差的平方 + 纵向差的平方，再开方
    moved = ((e.x_root - drag_start['x']) ** 2 + (e.y_root - drag_start['y']) ** 2) ** 0.5
    drag_start = None
    if moved <= DRAG_THRESHOLD:
        # 刚开过聊天（双击第二击的松开）就不弹台词，避免聊天窗旁冒一句
        if time.time() - last_chat_at < 0.3:
            return
        schedule_line()   # 算点击 → 延迟弹台词（给双击留判断时间）

# ---- v0.3 第8课：持久记忆（对话存进 memory.json，启动读取）----
MEMORY_FILE = os.path.join(BASE_DIR, "memory.json")   # 她的记忆档案文件
chat_history = []   # 内存里的对话消息列表
summary = ""        # v0.4 第10课：长期记忆——"你们之前主要聊过什么"的摘要
preferences = []    # v0.4 第11课：她记住的关于你的事（名字/喜好/习惯）
events = []         # v0.4 第12课：她记住的重要日子 [{"date":"8月20日","desc":"生日"}, ...]

def save_memory():
    """把记忆写进 memory.json（对话历史 + 摘要 + 偏好 + 重要日子）"""
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump({"chat": chat_history, "summary": summary,
                   "preferences": preferences, "events": events},
                  f, ensure_ascii=False, indent=2)

def load_memory():
    """启动时读 memory.json，把之前的对话/摘要/偏好/重要日子填回记忆"""
    global chat_history, summary, preferences, events
    if not os.path.exists(MEMORY_FILE):
        return
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # 只保留格式正确的条目（role + content），防止坏数据把聊天窗搞崩
        chat_history = [m for m in data.get("chat", [])
                        if isinstance(m, dict) and "role" in m and "content" in m]
        summary = data.get("summary", "")
        preferences = [p for p in data.get("preferences", []) if isinstance(p, str)]
        events = [e for e in data.get("events", [])
                  if isinstance(e, dict) and e.get("date") and e.get("desc")]
    except Exception:
        pass   # 文件坏了就不加载，从空白开始

# ---- v0.4 第10课：对话摘要（历史太长时压成一句话，重启不忘）----
SUMMARY_LIMIT = 30   # 超过这么多条对话，就把最早的压成摘要

def make_summary():
    """后台线程：把最早的对话压成一句摘要，合并进 summary，并裁剪旧对话"""
    global summary
    if len(chat_history) <= SUMMARY_LIMIT:
        return
    batch = chat_history[:20]   # 取最早的 20 条
    text = "\n".join(
        f"{'用户' if m['role'] == 'user' else '爱莉希雅'}：{m['content']}"
        for m in batch)
    try:
        s = ask_ai([{"role": "user",
                     "content": f"请用一两句话总结下面这段你和用户的对话（只留要点，不要评论）：\n{text}"}])
    except Exception:
        return   # 摘要失败就算了，下次再试
    if s and s not in summary:
        summary = (summary + "；" + s) if summary else s
    del chat_history[:20]   # 删掉已摘要的旧对话
    save_memory()

# ---- v0.4 第11课：记住偏好（AI 从对话里提取"关于你的事"）----
PREF_LIMIT = 15   # 每隔这么多条对话，提取一次偏好

def extract_preferences():
    """后台线程：让 AI 从最近对话里找出"用户提到自己的信息"，存进 preferences"""
    global preferences
    recent = chat_history[-10:]   # 看最近 10 条
    text = "\n".join(
        f"{'用户' if m['role'] == 'user' else '爱莉希雅'}：{m['content']}"
        for m in recent)
    try:
        s = ask_ai([{"role": "user",
                     "content": f"下面是对话。请找出用户提到关于自己的信息（名字、喜好、习惯、身份等），每行一条简短列出；如果没有任何就回答'无'：\n{text}"}])
    except Exception:
        return
    if not s or s.strip() == "无":
        return
    # 每行一条，去掉序号/符号，跳过 AI 的引导语，去重后存下
    for line in s.splitlines():
        item = line.strip().lstrip("-·*0123456789. ")
        if "用户提到" in item or "信息：" in item:
            continue   # 跳过 AI 加的标题/引导语
        if item and item not in preferences:
            preferences.append(item)
    save_memory()

# ---- v0.4 第12课：重要日子（你说要记住的日子，她到点提醒）----
def extract_events(user_text):
    """后台线程：如果用户想记住一个重要日子，用 AI 提取(日期, 事件)存进 events"""
    global events
    try:
        s = ask_ai([{"role": "user",
                     "content": f"用户刚说：'{user_text}'。判断这串话是不是想让爱莉希雅记住一个重要日子（生日/纪念日/某月某日的事）。如果是，只输出 JSON（不要其他文字）：{{\"date\":\"X月X日\",\"desc\":\"事件简述\"}}；如果不是，只输出：无"}])
    except Exception:
        return
    s = (s or "").strip()
    if not s or s == "无":
        return
    try:
        ev = json.loads(s)
    except Exception:
        import re
        m = re.search(r"\{.*\}", s, re.S)
        if not m:
            return
        try:
            ev = json.loads(m.group(0))
        except Exception:
            return
    if isinstance(ev, dict) and ev.get("date") and ev.get("desc"):
        if ev not in events:
            events.append(ev)
            save_memory()
            root.after(0, lambda: show_bubble(f"记住啦：{ev['date']}是{ev['desc']}，我会提醒你的~"))

def check_today_events():
    """启动后检查今天是不是她记住的日子，是就用气泡提醒"""
    t = time.localtime()
    today = f"{t.tm_mon}月{t.tm_mday}日"
    for ev in events:
        if ev.get("date") == today:
            root.after(1500, lambda: show_bubble(f"今天是{ev.get('desc')}哦~ 我没忘，一直记着呢！"))
            break

# ---- v0.3 第7课：双击角色，和她聊天 ----
def open_chat():
    """双击角色 → 弹出蔷薇水晶风格聊天窗口（可拖动）"""
    global click_timer, chat_win, last_chat_at
    last_chat_at = time.time()       # 记下开聊天的时间，双击第二击的松开不弹台词
    if chat_win is not None and chat_win.winfo_exists():
        chat_win.lift()              # 已经有聊天窗了，提到最前，别叠新窗
        return
    if click_timer is not None:      # 双击时取消"延迟弹台词"，别让它又弹一句
        root.after_cancel(click_timer)
        click_timer = None

    win = tk.Toplevel(root)
    chat_win = win                   # 记下这个聊天窗
    win.overrideredirect(True)   # 去掉系统标题栏，自己画更华丽
    win.attributes("-topmost", True)
    W, H = 420, 400

    # ---- 1. 底层画布：玫瑰粉 → 浅粉 渐变背景 ----
    bg = tk.Canvas(win, width=W, height=H, highlightthickness=0, bd=0)
    bg.pack(fill="both", expand=True)

    top = (231, 84, 128)    # 玫瑰粉 #E75480
    bot = (255, 240, 245)   # 浅粉 #FFF0F5
    for y in range(H):      # 一行行画，颜色从玫瑰粉慢慢变到浅粉
        t = y / H
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        bg.create_line(0, y, W, y, fill=f"#{r:02x}{g:02x}{b:02x}")

    # ---- 2. 顶部：深玫瑰光带 + 标题 + 水晶吊坠 + 关闭按钮 ----
    TOP_H = 52
    bg.create_rectangle(0, 0, W, TOP_H, fill="#D84A76", outline="")   # 光带
    bg.create_text(W // 2, 26, text="❀ 和爱莉希雅聊天 ❀",
                   font=("黑体", 14, "bold"), fill="#FFFFFF")
    for cx in (30, W - 30):   # 两侧水晶吊坠（菱形 + 白色高光）
        bg.create_polygon(cx, 10, cx + 10, 26, cx, 42, cx - 10, 26,
                          fill="#FF9EC0", outline="")
        bg.create_polygon(cx, 18, cx + 4, 26, cx, 34, cx - 4, 26,
                          fill="#FFFFFF", outline="")
    bg.create_text(W - 20, 26, text="✕", font=("黑体", 13, "bold"),
                   fill="#FFFFFF")

    # 修复拖动：按住顶部光带，移动整个窗口（和桌宠拖动共用 drag_begin/drag_move）
    drag = {}
    def top_press(e):
        drag_begin(drag, e, win)
    def top_move(e):
        drag_move(drag, e, win)
    def top_release(e):
        drag.clear()                  # 松开后清掉拖动状态
    top_hot = bg.create_rectangle(0, 0, W, TOP_H, outline="", fill="")
    bg.tag_bind(top_hot, "<ButtonPress-1>", top_press)
    bg.tag_bind(top_hot, "<B1-Motion>", top_move)
    bg.tag_bind(top_hot, "<ButtonRelease-1>", top_release)

    # 关闭聊天窗（清掉记录 + 关窗），✕ 和 Esc 都能触发
    def close_chat():
        global chat_win
        chat_win = None
        win.destroy()
    # 关闭按钮（后创建 → 盖在拖动热区之上，点 ✕ 关闭、点别处拖动）
    bg.tag_bind(bg.create_rectangle(W - 38, 8, W - 6, 44, outline="", fill=""),
                "<Button-1>", lambda e: close_chat())
    win.bind("<Escape>", lambda e: close_chat())   # Esc 也能关聊天窗

    # ---- 3. 历史卡片：外层浅粉光晕 + 内层白色圆角卡 ----
    card_x, card_y, card_w, card_h = 18, 66, W - 36, H - 136
    round_rect(bg, card_x - 5, card_y - 5, card_x + card_w + 5, card_y + card_h + 5,
               20, fill="#FFD9E6", outline="")   # 光晕（大一圈的浅粉）
    round_rect(bg, card_x, card_y, card_x + card_w, card_y + card_h,
               16, fill="white", outline="#F5A9C0", width=2)   # 白色卡片
    history_box = tk.Text(bg, font=("黑体", 11), wrap="word", state="disabled",
                          bg="white", fg="#555555", bd=0, highlightthickness=0)
    bg.create_window(card_x + 10, card_y + 10, anchor="nw", window=history_box,
                     width=card_w - 20, height=card_h - 20)

    shown = 0   # 已经显示到文本框里的消息条数（增量刷新用）
    def refresh_history():
        """把"新增加"的消息显示到文本框里（不全量重建，聊久了也不卡）"""
        nonlocal shown
        history_box.config(state="normal")
        for msg in chat_history[shown:]:
            who = "你" if msg.get("role") == "user" else "爱莉希雅"
            history_box.insert("end", f"{who}：{msg.get('content', '')}\n\n")
        shown = len(chat_history)
        history_box.config(state="disabled")
        history_box.see("end")   # 自动滚到最新一条

    def send():
        text = entry.get().strip()
        if not text:
            return
        entry.delete(0, "end")
        chat_history.append({"role": "user", "content": text})
        refresh_history()          # 立刻显示你说的
        # 第12课：如果像是在记一个重要日子，后台让 AI 提取
        if any(k in text for k in ("记住", "生日", "纪念", "节日", "日子")):
            threading.Thread(target=extract_events, args=(text,), daemon=True).start()

        # 第9课：AI 请求放后台线程，界面不卡；失败不丢输入
        def worker():
            try:
                # 组装她记得的长期情况：摘要 + 关于你的偏好（第10、11课）
                memory_text = summary
                if preferences:
                    memory_text = (memory_text + "；" if memory_text else "") + "关于用户：" + "；".join(preferences)
                reply = ask_ai(chat_history[-20:], memory_text=memory_text)
            except Exception:
                reply = None       # 网络/接口出错
            root.after(0, show_result, reply)   # 回主线程更新界面

        def show_result(reply):
            if reply is None:
                # 出错：把话还给你，别丢
                chat_history.pop()
                entry.insert(0, text)
                refresh_history()
                show_bubble("诶，我这边出岔子了，网络好像不太给力…")
                return
            chat_history.append({"role": "assistant", "content": reply})
            save_memory()          # 存进 memory.json
            refresh_history()      # 显示她的回复
            show_bubble(reply)     # 角色旁弹气泡
            # 第10课：历史太长了，后台压成摘要，别让记忆无限膨胀
            if len(chat_history) > SUMMARY_LIMIT:
                threading.Thread(target=make_summary, daemon=True).start()
            # 第11课：每隔一段对话，提取一次"关于你的事"
            if len(chat_history) % PREF_LIMIT == 0:
                threading.Thread(target=extract_preferences, daemon=True).start()

        threading.Thread(target=worker, daemon=True).start()

    # ---- 4. 底部：输入框 + 玫瑰粉发送按钮 ----
    entry = tk.Entry(bg, font=("黑体", 12), bd=0, highlightthickness=0)
    bg.create_window(18, H - 50, anchor="nw", window=entry,
                     width=W - 114, height=34)
    btn = tk.Button(bg, text="发送", font=("黑体", 12, "bold"),
                    bg="#E75480", fg="white", bd=0, activebackground="#FF85C2",
                    command=send)
    bg.create_window(W - 92, H - 50, anchor="nw", window=btn, width=78, height=34)

    entry.bind("<Return>", lambda e: send())
    entry.focus_set()   # 打开就能直接打字
    refresh_history()   # 一打开就显示已有的历史

    # 把窗口摆在角色右边，且不超出屏幕
    x = min(max(root.winfo_x() + root.winfo_width() + 10, 0),
            root.winfo_screenwidth() - W)
    y = min(max(root.winfo_y(), 0), root.winfo_screenheight() - H)
    win.geometry(f"{W}x{H}+{x}+{y}")


# 事件绑定：左键按住拖动、小位移算点击；双击聊天；右键 → 菜单；Esc → 退出
label.bind("<ButtonPress-1>", on_press)
label.bind("<B1-Motion>", on_drag)
label.bind("<ButtonRelease-1>", on_release)
label.bind("<Double-Button-1>", lambda e: open_chat())
label.bind("<Button-3>", show_menu)
root.bind("<Escape>", lambda e: quit_pet())

load_memory()   # 第8课：启动时读取她的记忆（上次的对话）
check_today_events()   # 第12课：今天是她记住的重要日子就提醒

root.mainloop()
