# react_chain_agent_with_db.py
import json
from langchain.chains import TransformChain
from tools import *  # 包含 yolo_cement_detection, ndvi_tool, poi_tool, insert_tool
from typing import Dict, Any


def react_reasoning_chain(input_data: Dict[str, Any]) -> Dict[str, Any]:
    tif_path = input_data["tif_path"]
    reasoning_steps = []

    # ---------------- Step 1: 水泥厂检测 ----------------
    reasoning_steps.append("Thought: 用户提供了TIF影像路径，需要先检测水泥厂目标")
    reasoning_steps.append(f"Action: 调用 cement_factory_detector 工具处理 {tif_path}")

    detection_json = yolo_cement_detection(tif_path)
    if isinstance(detection_json, str):
        try:
            detection_result = json.loads(detection_json)
        except Exception as e:
            detection_result = []
            reasoning_steps.append(f"Observation: JSON解析失败，异常 - {str(e)}")
    else:
        detection_result = detection_json

    reasoning_steps.append(f"Observation: 检测结果 - {json.dumps(detection_result, ensure_ascii=False)}")

    # → 插入数据库
    insert_msg = insert_tool("detection", detection_result, tif_path)
    reasoning_steps.append(f"Action: 调用 insert_tool 写入 detection 表 → {insert_msg}")

    # ---------------- Step 2: NDVI计算 ----------------
    if any(isinstance(record, dict) and record.get("exists") == 1 for record in detection_result):
        reasoning_steps.append("Thought: 检测到水泥厂，需要计算NDVI指数")
        reasoning_steps.append("Action: 调用 ndvi_tool 工具计算 NDVI")

        ndvi_json = ndvi_tool(detection_result)
        if isinstance(ndvi_json, str):
            try:
                result_with_ndvi = json.loads(ndvi_json)
            except Exception as e:
                result_with_ndvi = detection_result
                reasoning_steps.append(f"Observation: NDVI计算JSON解析失败，异常 - {str(e)}")
        else:
            result_with_ndvi = ndvi_json

        reasoning_steps.append(f"Observation: NDVI计算结果 - {json.dumps(result_with_ndvi, ensure_ascii=False)}")

        # → 插入数据库
        insert_msg = insert_tool("ndvi", result_with_ndvi, tif_path)
        reasoning_steps.append(f"Action: 调用 insert_tool 写入 ndvi_results 表 → {insert_msg}")

        # ---------------- Step 3: MCP POI搜索 ----------------
        reasoning_steps.append("Thought: 需要进一步搜索POI信息")
        reasoning_steps.append("Action: 调用 poitool_mcp_2round 工具")

        poi_json = poi_tool(result_with_ndvi)
        if isinstance(poi_json, str):
            try:
                final_result = json.loads(poi_json)
            except Exception as e:
                final_result = result_with_ndvi
                reasoning_steps.append(f"Observation: POI搜索JSON解析失败，异常 - {str(e)}")
        else:
            final_result = poi_json

        reasoning_steps.append(f"Observation: POI搜索结果 - {json.dumps(final_result, ensure_ascii=False)}")

        # → 插入数据库
        insert_msg = insert_tool("poi", final_result, tif_path)
        reasoning_steps.append(f"Action: 调用 insert_tool 写入 cement_factories 表 → {insert_msg}")

        reasoning_steps.append("Thought: 所有处理步骤完成，准备最终输出")

    else:
        final_result = detection_result
        reasoning_steps.append("Thought: 未检测到水泥厂，流程结束")

    # ---------------- 保存推理链 ----------------
    if isinstance(final_result, list):
        for record in final_result:
            if isinstance(record, dict):
                record["reasoning_chain"] = reasoning_steps
    elif isinstance(final_result, dict):
        final_result["reasoning_chain"] = reasoning_steps

    return final_result


# ---------------- TransformChain 封装 ----------------
react_chain = TransformChain(
    input_variables=["tif_path"],
    output_variables=["output"],
    transform=react_reasoning_chain
)


# ---------------- 测试 ----------------
if __name__ == "__main__":
    tif_path = "path/to/test.tif"
    output = react_chain.run({"tif_path": tif_path})
    print(json.dumps(output, ensure_ascii=False, indent=2))
