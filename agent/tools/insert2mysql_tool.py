# tools/insert_tool.py
import mysql.connector
from ..config import DB_CONFIG
from typing import Any
from langchain.tools import tool

INSERT_TOOL_PROMPT = """
你是一个数据库写入助手。你的任务是接收前一步工具的输出JSON，
并将结果存储到MySQL数据库中。存储规则如下：

### 表结构说明
1. images 表（影像表）
   - image_id (INT, PK, AUTO_INCREMENT) —— 主键
   - filename (VARCHAR) —— 文件名
   - filepath (TEXT) —— 文件路径
   - capture_date (DATE) —— 影像采集日期（插入时默认为当前日期）

2. detections 表（检测结果表）
   - detection_id (INT, PK, AUTO_INCREMENT) —— 主键
   - image_id (INT, FK -> images.image_id) —— 对应影像ID
   - exists_cement_factory (BOOLEAN) —— 是否存在水泥厂
   - lon_min (DOUBLE) —— 检测矩形区域左上角经度
   - lat_min (DOUBLE) —— 检测矩形区域左上角纬度
   - lon_max (DOUBLE) —— 检测矩形区域右下角经度
   - lat_max (DOUBLE) —— 检测矩形区域右下角纬度

3. ndvi_results 表（NDVI结果表）
   - ndvi_id (INT, PK, AUTO_INCREMENT) —— 主键
   - image_id (INT, FK -> images.image_id) —— 对应影像ID
   - mean_ndvi (FLOAT) —— 平均NDVI值
   - max_ndvi (FLOAT) —— 最大NDVI值
   - min_ndvi (FLOAT) —— 最小NDVI值

4. cement_factories 表（工厂POI信息表）
   - factory_id (INT, PK, AUTO_INCREMENT) —— 主键
   - detection_id (INT, FK -> detections.detection_id) —— 对应检测结果ID
   - factory_name (VARCHAR) —— 工厂名称
   - source (VARCHAR) —— 来源（默认 'GaodeMCP'）
   - confidence (FLOAT) —— 置信度

### 插入逻辑
1. 首先检查 `images` 表中是否已存在该影像（通过 filepath 判断），如果不存在则插入。
2. 当 step == "detection" 时，将检测结果写入 `detections` 表。
3. 当 step == "ndvi" 时，将NDVI结果写入 `ndvi_results` 表。
4. 当 step == "poi" 时，将POI检索结果写入 `cement_factories` 表。

注意：
- 输入JSON可能是list或dict，需要根据实际情况解析。
- 缺失字段允许插入NULL。
- 所有插入操作执行后需要 commit。
"""

@tool("insert2mysql_tool", return_direct=False)
def insert2mysql_tool(step: str, data: Any, tif_path: str) -> str:
    """
    将工具调用结果存储到MySQL数据库中。
    step: 当前工具步骤，可选值 detection / ndvi / poi
    data: 工具输出结果(JSON)
    tif_path: 输入影像路径
    """
    conn = mysql.connector.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # 1. 确保 images 表有记录
    cursor.execute("SELECT image_id FROM images WHERE filepath=%s", (tif_path,))
    result = cursor.fetchone()
    if result:
        image_id = result[0]
    else:
        cursor.execute(
            "INSERT INTO images (filename, filepath, capture_date) VALUES (%s, %s, CURDATE())",
            (tif_path.split("/")[-1], tif_path),
        )
        image_id = cursor.lastrowid
        conn.commit()

    # 2. 插入数据
    if step == "detection":
        if isinstance(data, list):
            for record in data:
                cursor.execute(
                    """
                    INSERT INTO detections (image_id, exists_cement_factory, lon_min, lat_min, lon_max, lat_max)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        image_id,
                        bool(record.get("exists", 0)),
                        record.get("lon_min"),
                        record.get("lat_min"),
                        record.get("lon_max"),
                        record.get("lat_max"),
                    ),
                )
        conn.commit()

    elif step == "ndvi":
        if isinstance(data, dict):
            cursor.execute(
                """
                INSERT INTO ndvi_results (image_id, mean_ndvi, max_ndvi, min_ndvi)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    image_id,
                    data.get("mean_ndvi"),
                    data.get("max_ndvi"),
                    data.get("min_ndvi"),
                ),
            )
        conn.commit()

    elif step == "poi":
        if isinstance(data, list):
            for record in data:
                detection_id = record.get("detection_id")
                cursor.execute(
                    """
                    INSERT INTO cement_factories (detection_id, factory_name, source, confidence)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        detection_id,
                        record.get("factory_name"),
                        record.get("source", "GaodeMCP"),
                        record.get("confidence", 0.0),
                    ),
                )
        conn.commit()

    cursor.close()
    conn.close()
    return f"{step} 数据已写入数据库"
