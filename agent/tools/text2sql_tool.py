from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from agent.AiApp import AiApp

# 数据库表结构描述
DB_SCHEMA = """
你可以访问一个 MySQL 数据库，其中包含以下表格：

1. images 表：
    - image_id：自增主键
    - filename：文件名（字符串）
    - filepath：文件路径（文本）
    - capture_date：影像采集日期（字符串，格式为 YYYYMMDD，例如 20250102）

2. detections 表：
    - detection_id：自增主键
    - image_id：外键，关联 images 表
    - exists_cement_factory：布尔值，是否检测到水泥厂
    - lon_min, lat_min, lon_max, lat_max：检测到的目标区域的经纬度坐标（左上与右下）

3. cement_factories 表：
    - factory_id：自增主键
    - detection_id：外键，关联 detections 表
    - factory_name：水泥厂名称
    - source：数据来源（默认 'GaodeMCP'）
    - confidence：可信度（浮点数）

4. ndvi_results 表：
    - ndvi_id：自增主键
    - image_id：外键，关联 images 表
    - mean_ndvi：平均 NDVI 值
    - max_ndvi：最大 NDVI 值
    - min_ndvi：最小 NDVI 值
"""

# 特殊规则说明
SPECIAL_RULES = """
⚠️ 特殊规则：
1. capture_date 字段存储为字符串形式的 YYYYMMDD，例如 20250102。
   - 如果用户输入“2025年之后”，应转换为条件 capture_date > '20250101'
   - 如果用户输入“2025年1月2日”，应写作 capture_date = '20250102'
   - 如果用户输入“近三年”，假设当前年份为 2025，则范围为 capture_date BETWEEN '20230101' AND '20251231'

2. 如果查询涉及工厂名称（factory_name），必须使用模糊匹配：
   - 例如：factory_name LIKE '%用户输入的名称%'

3. 查询时禁止使用 SELECT *，必须显式写出字段名称。

4. 当用户没有给出时间范围时，不要随意添加时间过滤条件。

5. 如果涉及 NDVI 指标，应明确指定是 mean_ndvi / max_ndvi / min_ndvi。

6. 如果问题涉及“最近”或“最新”，请根据 capture_date 排序，并限制记录数量，例如：
   ORDER BY capture_date DESC LIMIT 1
"""

# 示例（中文）
EXAMPLES = """
示例 1：
问：查找所有检测到水泥厂的影像文件名
答：SELECT i.filename 
    FROM images i 
    JOIN detections d ON i.image_id = d.image_id 
    WHERE d.exists_cement_factory = TRUE;

示例 2：
问：获取所有名称中包含“海螺”的水泥厂及其检测区域坐标
答：SELECT c.factory_name, d.lon_min, d.lat_min, d.lon_max, d.lat_max 
    FROM cement_factories c 
    JOIN detections d ON c.detection_id = d.detection_id
    WHERE c.factory_name LIKE '%海螺%';

示例 3：
问：找出 2025 年 1 月 2 日之后 NDVI 平均值小于 0.3 的影像编号
答：SELECT n.image_id 
    FROM ndvi_results n
    JOIN images i ON n.image_id = i.image_id
    WHERE n.mean_ndvi < 0.3
      AND i.capture_date > '20250102';

示例 4：
问：查询金隅水泥厂在 2023 年至 2025 年间的平均 NDVI 值
答：SELECT i.capture_date, n.mean_ndvi
    FROM cement_factories c
    JOIN detections d ON c.detection_id = d.detection_id
    JOIN images i ON d.image_id = i.image_id
    JOIN ndvi_results n ON i.image_id = n.image_id
    WHERE c.factory_name LIKE '%金隅%'
      AND i.capture_date BETWEEN '20230101' AND '20251231';

示例 5：
问：找出最新一次采集的所有水泥厂名称和 NDVI 指标
答：SELECT c.factory_name, n.mean_ndvi, n.max_ndvi, n.min_ndvi
    FROM cement_factories c
    JOIN detections d ON c.detection_id = d.detection_id
    JOIN images i ON d.image_id = i.image_id
    JOIN ndvi_results n ON i.image_id = n.image_id
    WHERE i.capture_date = (
        SELECT MAX(capture_date) FROM images
    );
"""

# Prompt
prompt = ChatPromptTemplate.from_template(
    f"""
你是一名专业的 SQL 生成助手。
请将中文的自然语言问题转换为正确的 MySQL 查询语句。

数据库表结构如下：
{DB_SCHEMA}

请遵守以下规则：
{SPECIAL_RULES}

参考示例如下：
{EXAMPLES}

现在，请根据用户的问题生成 SQL 语句。
问题：{{question}}
SQL：
"""
)

model = AiApp()
output_parser = StrOutputParser()

text2sql_chain = prompt | model | output_parser


@tool("text2sql_tool", return_direct=True)
def text2sql_tool(question: str) -> str:
    """
    将中文自然语言问题转换为 SQL 查询语句。
    输入：自然语言问题（中文）
    输出：SQL 查询语句（字符串）
    """
    return text2sql_chain.invoke({"question": question})


# ---------------- 测试调用 ----------------
if __name__ == "__main__":
    user_question_1 = "查找采集日期在 2025 年之后的所有影像文件名"
    user_question_2 = "查询名称包含金隅的所有水泥厂"
    user_question_3 = "查询金隅水泥厂近三年的平均NDVI变化情况"

    print("用户输入：", user_question_1)
    print("生成 SQL：", text2sql_tool.invoke(user_question_1))

    print("\n用户输入：", user_question_2)
    print("生成 SQL：", text2sql_tool.invoke(user_question_2))

    print("\n用户输入：", user_question_3)
    print("生成 SQL：", text2sql_tool.invoke(user_question_3))
