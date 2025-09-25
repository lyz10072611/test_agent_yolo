# tools/poitool_mcp_2round.py
import asyncio
import json
from langchain.tools import tool
from mcp.client.sse import sse_client
from mcp import ClientSession

# MCP SSE 服务地址
AMAP_SSE_URL = "https://mcp.amap.com/sse?key=APIKey"

# 关键词优先级
KEYWORDS_PRIORITY = ["水泥厂", "水泥", "建材", "公司"]

@tool("poi_tool", return_direct=True)
def poi_tool_sync(yolo_json: str) -> str:
    """
    同步封装入口，内部运行异步函数
    """
    return asyncio.run(poi_tool(yolo_json))

async def poi_tool(yolo_json: str) -> str:
    """
    MCP POI 工具（两轮自然语言搜索）
    输入: cement_factory_detector 输出的 JSON 字符串
    输出: JSON 字符串，保留原检测结果，并为存在的水泥厂添加 POI 名称
    搜索规则:
    1. 第一轮: 使用矩形中心位置，按关键词优先级搜索
    2. 第二轮: 第一轮未找到时，在中心位置周围1000米搜索
       若仍未找到，返回最近随机一个POI；若完全无POI，则返回空
    """
    try:
        data = json.loads(yolo_json)
    except Exception as e:
        return json.dumps({"error": f"输入 JSON 解析失败: {str(e)}"}, ensure_ascii=False, indent=2)

    async with sse_client(url=AMAP_SSE_URL) as streams:
        async with ClientSession(*streams) as session:
            await session.initialize()

            for record in data:
                if record.get("exists") == 1 and "locations" in record:
                    poi_names = []

                    for loc in record["locations"]:
                        # 获取矩形中心位置
                        if isinstance(loc, list) and len(loc) == 2 and all(isinstance(p, list) for p in loc):
                            lon1, lat1 = loc[0]
                            lon2, lat2 = loc[1]
                            center_lon = (lon1 + lon2) / 2
                            center_lat = (lat1 + lat2) / 2
                        else:
                            center_lon, center_lat = loc[:2]

                        poi_name = ""

                        # 第一轮搜索
                        prompt1 = (
                            f"请在中心点({center_lon},{center_lat})搜索最可能的水泥厂POI，"
                            f"按关键词优先级: {' > '.join(KEYWORDS_PRIORITY)}。"
                            f"只返回找到的POI名称，如果未找到，则返回空。"
                        )
                        try:
                            response1 = await session.call_tool("natural_language_search", {"prompt": prompt1})
                            poi_name = response1.get("poi_name") or response1.get("content") or ""
                        except Exception:
                            poi_name = ""

                        # 第二轮搜索（如果第一轮没有结果）
                        if not poi_name:
                            prompt2 = (
                                f"第一轮未找到POI，请在中心点({center_lon},{center_lat})周围1000米搜索，"
                                f"按关键词优先级: {' > '.join(KEYWORDS_PRIORITY)}。"
                                f"如果找到关键词返回名称，否则返回最近的随机一个POI；"
                                f"如果仍未找到任何POI，则返回空。"
                            )
                            try:
                                response2 = await session.call_tool("natural_language_search", {"prompt": prompt2})
                                poi_name = response2.get("poi_name") or response2.get("content") or ""
                            except Exception:
                                poi_name = ""

                        poi_names.append(poi_name)

                    record["poi_name"] = poi_names

    return json.dumps(data, ensure_ascii=False, indent=2)


# -----------------------------
# 异步测试
# -----------------------------
if __name__ == "__main__":
    import sys
    yolo_json = sys.argv[1] if len(sys.argv) > 1 else '[{"exists":1,"locations":[[[116.3,39.9],[116.4,40.0]]]}]'
    result = asyncio.run(poi_tool(yolo_json))
    print(result)
