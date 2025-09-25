# tools/ndvi_tool.py
import json
import numpy as np
import rasterio
from langchain.tools import tool


def calculate_ndvi(tif_path: str) -> dict:
    """
    计算输入影像中，第四波段遥感影像的NDVI指数
    NDVI = (NIR - Red) / (NIR + Red)
    其中：NIR 为第4波段, Red 为第3波段
    """
    try:
        with rasterio.open(tif_path) as src:
            # 读取红光和近红外波段
            red = src.read(3).astype(float)
            nir = src.read(4).astype(float)

            # 避免分母为0
            denominator = (nir + red)
            denominator[denominator == 0] = 1e-6

            ndvi = (nir - red) / denominator

            # 计算整体均值
            ndvi_mean = float(np.nanmean(ndvi))

        result = {
            "file_name": tif_path.split("/")[-1],
            "ndvi": round(ndvi_mean, 4)
        }
        return result
    except Exception as e:
        return {
            "file_name": tif_path.split("/")[-1],
            "error": str(e)
        }


@tool("ndvi_tool", return_direct=True)
def ndvi_tool(tif_path: str) -> str:
    """
    输入: 四波段遥感影像的TIF文件路径
    功能: 计算NDVI指数
    输出: JSON格式，包含文件名与NDVI指数
    """
    result = calculate_ndvi(tif_path)
    return json.dumps(result, ensure_ascii=False, indent=2)
