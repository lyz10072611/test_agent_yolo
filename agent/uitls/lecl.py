# lecl.py
import sys
import time

# ANSI颜色代码
COLOR_RESET = "\033[0m"
COLOR_THOUGHT = "\033[95m"  # 紫色
COLOR_ACTION = "\033[94m"   # 蓝色
COLOR_OBSERVATION = "\033[92m"  # 绿色
COLOR_ERROR = "\033[91m"    # 红色

def stream_print(message: str, msg_type: str = "info", delay: float = 0.0):
    """
    lecl流式输出函数
    Args:
        message: 要输出的文本
        msg_type: 类型，可选 "thought", "action", "observation", "error", "info"
        delay: 可选的打印延迟，单位秒
    """
    if delay > 0:
        time.sleep(delay)

    prefix = ""
    color = COLOR_RESET

    if msg_type.lower() == "thought":
        prefix = "[Thought]"
        color = COLOR_THOUGHT
    elif msg_type.lower() == "action":
        prefix = "[Action]"
        color = COLOR_ACTION
    elif msg_type.lower() == "observation":
        prefix = "[Observation]"
        color = COLOR_OBSERVATION
    elif msg_type.lower() == "error":
        prefix = "[Error]"
        color = COLOR_ERROR
    else:
        prefix = "[Info]"

    # 实现流式输出效果：逐字符打印
    sys.stdout.write(color + prefix + " " + message + COLOR_RESET + "\n")
    sys.stdout.flush()


# ---------------- 测试 ----------------
if __name__ == "__main__":
    stream_print("用户提供了TIF影像路径", "thought")
    stream_print("调用水泥厂检测工具", "action")
    stream_print("检测到水泥厂，开始计算NDVI", "observation")
    stream_print("未检测到水泥厂", "error")
    stream_print("这是普通信息", "info")
