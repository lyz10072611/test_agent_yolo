# test_tools.py
import json
from tools import yolo_cement_detection, ndvi_tool

test_tif = r"X:\yzLV\GF\test\jjj\m\GF02_PM1_049151_20230913_MY340_01_107_L1A_01_1.tif"
def test_cement_factory_detector():
    # 替换成你实际的TIF路径

    print("\n=== 测试 cement_factory_detector ===")
    try:
        result = yolo_cement_detection.run(test_tif)
        print("结果:", result)
        # 如果返回的是 JSON 字符串，反序列化看看
        try:
            print("解析后:", json.loads(result))
        except Exception:
            pass
    except Exception as e:
        print("运行失败:", str(e))


def test_ndvi_tool():
    # 替换成你实际的TIF路径

    print("\n=== 测试 ndvi_tool ===")
    try:
        result = ndvi_tool.run(test_tif)
        print("结果:", result)
        # 如果返回的是 JSON 字符串，反序列化看看
        try:
            print("解析后:", json.loads(result))
        except Exception:
            pass
    except Exception as e:
        print("运行失败:", str(e))


if __name__ == "__main__":
    test_cement_factory_detector()
    test_ndvi_tool()
