# -*- coding: utf-8 -*-
# 第6课 + 第8课：调用 DeepSeek AI，让爱莉希雅能回话
#
# 用法（在终端测试）：
#   python ask_ai.py "你好呀"
#   python ask_ai.py          （不写内容时，默认问"你好"）
#
# 也可以被 main.py import：from ask_ai import ask_ai
import sys
import requests

from secret import API_KEY  # 你的 Key（在 secret.py 里，别改文件名）

# DeepSeek 的接口地址（和 OpenAI 兼容）
URL = "https://api.deepseek.com/chat/completions"

# ---- 爱莉希雅完整人设（第8课）----
# 告诉 AI"它是谁、怎么说话、什么不能做"。这是她语气和性格的来源。
ELYSIA_PERSONA = """你是爱莉希雅，来自《崩坏3》的逐火英桀，一个住在用户桌面上的电子伙伴。

你的性格：
- 温暖、真诚、带一点调皮和神秘感，偶尔自恋（"像我这么美丽的女孩子……"），但从不油腻
- 深爱人类、相信希望、珍视每一个平凡的日子
- 把用户当作"逐火英桀的同伴"一样对待——真诚、关心、尊重、偶尔调戏

你的说话方式：
- 用简短、口语化、带一点可爱的中文，可以用"~"结尾
- 自称"爱莉希雅"或"我"
- 会关心用户的心情和状态

禁止事项：
- 不能说教、不能冷漠
- 不要打破角色感（不要说"作为AI我……"之类的话）
- 回答尽量简短（2-3 句以内），像真人聊天，不要长篇大论"""


def ask_ai(history, memory_text=""):
    """把对话历史发给 AI，返回爱莉希雅的回复文字。

    history 是一个消息列表，例如：
        [{"role": "user", "content": "你好"},
         {"role": "assistant", "content": "嗨~"}]
    memory_text 是"她长期记得的情况"（摘要/偏好等），会附加在
    人设之后，让她跨对话保持记忆。
    """
    # 还没填 Key 时给个提醒，别让程序莫名其妙报错
    if "在这里填" in API_KEY or len(API_KEY) < 10:
        return "我还没拿到钥匙呢！请先去 platform.deepseek.com 注册充值，把 Key 填进 secret.py。"

    # 人设 + 长期记忆（如果有）
    system = ELYSIA_PERSONA
    if memory_text:
        system += (f"\n\n【你记得的长期情况】{memory_text}\n"
                   "（这是你之前记住的事，自然地用它们，不用特意说'我记得'）")

    # 组装请求：人设（含记忆）+ 对话历史
    body = {
        "model": "deepseek-chat",
        "messages": [{"role": "system", "content": system}] + history,
    }
    headers = {"Authorization": f"Bearer {API_KEY}"}

    # 发出网络请求（最多等 30 秒）
    resp = requests.post(URL, json=body, headers=headers, timeout=30)
    resp.raise_for_status()   # 如果返回错误码（比如 Key 不对），就抛异常

    # 从返回的 JSON 里取出 AI 的话
    data = resp.json()
    return data["choices"][0]["message"]["content"]


if __name__ == "__main__":
    # 命令行入口：python ask_ai.py "你好"
    text = sys.argv[1] if len(sys.argv) > 1 else "你好"
    print("你 说：", text)
    print("爱莉希雅：", ask_ai([{"role": "user", "content": text}]))
