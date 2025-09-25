# YOLO水泥厂检测AI助手

基于LangChain框架开发的智能图像检测系统，使用YOLO模型检测图像中的水泥厂目标。

## 功能特性

- 🎯 **智能检测**: 使用训练好的YOLO模型检测水泥厂目标
- 📁 **批量处理**: 支持单文件和文件夹批量检测
- 🗺️ **地理坐标**: 对TIF格式图像提供地理坐标信息
- 🤖 **AI对话**: 基于LangChain的智能对话系统
- 📊 **JSON输出**: 结构化的检测结果输出

## 文件结构

```
agent/
├── AiApp.py              # AI应用配置
├── main.py               # 主程序入口
├── test_tool.py          # 工具测试脚本
├── requirements.txt      # 依赖包列表
├── README.md            # 说明文档
└── tools/
    ├── __init__.py
    └── yolo_tool.py     # YOLO检测工具
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 1. 直接运行主程序

```bash
python main.py
```

然后按照提示输入图像路径进行检测。

### 2. 测试工具功能

```bash
python test_tool.py
```

### 3. 在代码中使用

```python
from tools.yolo_tool import YOLODetectionTool

# 创建工具实例
tool = YOLODetectionTool()

# 检测图像
result = tool._run("path/to/your/image.jpg")
print(result)
```

## 支持的图像格式

- `.jpg` / `.jpeg`
- `.png`
- `.tif` / `.tiff`

## 输出格式

检测结果以JSON格式返回，包含以下信息：

```json
[
  {
    "filename": "image.jpg",
    "date": "20250226",
    "exists": 1,
    "locations": [
      [[lon_min, lat_min], [lon_max, lat_max]]
    ]
  }
]
```

- `filename`: 文件名
- `date`: 从文件名提取的日期（YYYYMMDD格式）
- `exists`: 是否检测到目标（1=是，0=否）
- `locations`: 目标位置坐标
  - TIF格式：地理坐标（经纬度）
  - 其他格式：相对坐标（0-1范围）

## 配置说明

在 `AiApp.py` 中配置API密钥和模型参数：

```python
class AiApp:
    qwenEmbedding = OpenAIEmbeddings(
        api_key="your-api-key",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="text-embedding-v3",
    )
    model = ChatOpenAI(
        api_key="your-api-key",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen-plus",
    )
```

## 注意事项

1. 确保YOLO模型文件路径正确
2. 对于TIF格式图像，需要安装rasterio库
3. 检测置信度阈值设置为0.25，可在代码中调整
4. 临时JPG文件会在处理完成后自动删除

## 故障排除

- 如果遇到路径错误，请检查图像文件是否存在
- 如果模型加载失败，请检查模型文件路径
- 如果依赖包缺失，请运行 `pip install -r requirements.txt`
