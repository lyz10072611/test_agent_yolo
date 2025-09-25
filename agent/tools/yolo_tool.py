import os
import json

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    import rasterio
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False

from langchain.tools import tool

model = None

def load_model():
    """加载YOLO模型"""
    if not YOLO_AVAILABLE:
        raise RuntimeError("ultralytics 未安装，无法加载YOLO模型")

    global model
    if model is None:
        model = YOLO(r"J:\yolov11\ultralytics\runs\train\upgrade\newenhance-cbam-ddf\weights/best.pt")
    return model


def tif_to_jpg(tif_path: str) -> str:
    """将tif图像转jpg"""
    if not RASTERIO_AVAILABLE or not CV2_AVAILABLE:
        raise RuntimeError("rasterio 或 opencv-python 未安装")

    jpg_path = tif_path + ".jpg"
    with rasterio.open(tif_path) as src:
        bands = [src.read(b) for b in range(1, min(3, src.count) + 1)]
        if len(bands) == 1:
            img = bands[0]
        else:
            img = cv2.merge(bands)

        img_min, img_max = img.min(), img.max()
        if img_max > img_min:
            img = ((img - img_min) / (img_max - img_min) * 255).astype("uint8")
        else:
            img = img.astype("uint8")

        cv2.imwrite(jpg_path, img)

    return jpg_path


def extract_date_from_filename(filename: str) -> str:
    """提取文件名中的日期 (YYYYMMDD)"""
    parts = filename.split("_")
    for part in parts:
        if len(part) == 8 and part.isdigit():
            return part
    return ""


def convert_bbox_to_geo(bbox, tif_path: str, img_shape) -> list:
    """相对坐标 -> 地理坐标"""
    if not RASTERIO_AVAILABLE:
        raise RuntimeError("rasterio 未安装")

    h, w = img_shape
    x1_rel, y1_rel, x2_rel, y2_rel = bbox
    x1, y1, x2, y2 = int(x1_rel * w), int(y1_rel * h), int(x2_rel * w), int(y2_rel * h)

    with rasterio.open(tif_path) as src:
        lon_min, lat_min = src.transform * (x1, y1)
        lon_max, lat_max = src.transform * (x2, y2)

    return [[float(lon_min), float(lat_min)], [float(lon_max), float(lat_max)]]


@tool
def yolo_cement_detection(input_path: str) -> str:
    """
    使用YOLO检测水泥厂目标，支持单图像/文件夹输入。
    返回JSON结果，包含文件名、日期、是否存在目标、位置信息。
    """
    model = load_model()
    results_list = []

    if os.path.isfile(input_path):
        image_files = [input_path]
    elif os.path.isdir(input_path):
        image_files = [os.path.join(input_path, f) for f in os.listdir(input_path)
                       if f.lower().endswith((".jpg", ".png", ".tif", ".tiff"))]
    else:
        raise ValueError(f"输入路径 {input_path} 无效")

    for img_path in image_files:
        tmp_jpg, run_path = None, img_path
        is_tif = img_path.lower().endswith((".tif", ".tiff"))

        if is_tif:
            tmp_jpg = tif_to_jpg(img_path)
            run_path = tmp_jpg

        try:
            result = model.predict(source=run_path, conf=0.25, verbose=False)[0]
            boxes = result.boxes.xyxy.cpu().numpy() if result.boxes is not None else []
            h, w = cv2.imread(run_path).shape[:2]

            bboxes = []
            for box in boxes:
                x1, y1, x2, y2 = box[:4]
                bbox_rel = [x1 / w, y1 / h, x2 / w, y2 / h]

                if is_tif:
                    try:
                        coords = convert_bbox_to_geo(bbox_rel, img_path, (h, w))
                        bboxes.append(coords)
                    except Exception:
                        bboxes.append(bbox_rel)
                else:
                    bboxes.append(bbox_rel)

            results_list.append({
                "filename": os.path.basename(img_path),
                "date": extract_date_from_filename(os.path.basename(img_path)),
                "exists": 1 if bboxes else 0,
                "locations": bboxes
            })

        except Exception as e:
            results_list.append({
                "filename": os.path.basename(img_path),
                "exists": 0,
                "locations": [],
                "error": str(e)
            })

        if tmp_jpg and os.path.exists(tmp_jpg):
            os.remove(tmp_jpg)

    return json.dumps(results_list, ensure_ascii=False, indent=2)
