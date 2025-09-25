# tools/report_tool_tot.py
import json
from typing import Any, Dict
import pymysql
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI
from langchain.tools import tool
from tools.text2sql_tool import text2sql_tool
from ..config import DB_CONFIG  # 数据库连接配置

# ---------------- REPORT PROMPT ----------------
REPORT_PROMPT = ChatPromptTemplate.from_template("""
你是一名中文环境与遥感数据分析专家。你的任务是根据用户自然语言查询，生成结构化、可读性高的中文分析报告。

用户问题：
{question}

SQL 查询语句：
{sql_query}

查询结果（JSON 格式）：
{query_result}

请按以下步骤生成报告：

步骤1：理解用户意图
- 分析用户想获取的内容：工厂名称、时间范围、指标类型（如 NDVI）
- 判断用户问题是否需要调用此报告工具
- 给自己提示：“用户想要了解哪些工厂的生产活动？涉及哪段时间？使用 NDVI 作为量化指标。”

步骤2：拆解用户问题
- 提炼工厂名（可能为模糊匹配）、起始年份、结束年份
- 确认用户问题中是否有特殊条件，如 NDVI 阈值或排名
- 提示词示例：
  "请提取用户问题中的工厂名称和时间区间，并说明需要分析哪些指标。"

步骤3：调用 text2sql 工具
- 将拆解后的信息组织成中文问题传给 text2sql_tool
- 提示词示例：
  "根据拆解后的用户需求生成 SQL 查询语句，注意：
   1. 工厂名称使用模糊匹配 LIKE
   2. 时间字段 capture_date 为 YYYYMMDD 字符串
   3. NDVI 与生产活动成反比"

步骤4：查询数据库
- 使用生成的 SQL 在 MySQL 数据库中查询
- 提示词示例：
  "执行 SQL 查询，获取用户所需的工厂 NDVI 及相关信息。"

步骤5：填充报告模板
- 根据查询结果选择合适模板（单工厂、多工厂、时间序列趋势）
- 提示词示例：
  "根据查询结果填充报告模板，生成中文自然报告：
   - {factory_name}：工厂名称
   - {years} / {start_year}-{end_year}：时间范围
   - {mean_ndvi}, {max_ndvi}, {min_ndvi}：NDVI指标
   - {activity_level}：生产活动强弱（NDVI 与生产活动成反比）
   - {trend}：NDVI变化趋势
   - {key_period}：生产活动最强时间段"

步骤6：输出报告
- 确保逻辑清晰、分段合理、自然中文
- 如果数据缺失，应说明“数据不足”

请根据以上步骤和提示词，生成一份完整、中文自然流畅的报告。
""")

# ---------------- 模型初始化 ----------------
model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
output_parser = StrOutputParser()
report_chain = REPORT_PROMPT | model | output_parser

# ---------------- report_tool_tot ----------------
@tool("report_tool", return_direct=True)
def report_tool(user_question: str) -> str:
    """
    用户自然语言查询生成水泥厂NDVI报告（TOT + text2sql + 分步骤提示）
    步骤：
    1. 拆解用户问题，提取工厂名和时间范围
    2. 调用 text2sql_tool 生成 SQL 查询
    3. 执行 SQL 查询（MySQL）
    4. 将查询结果传入 REPORT_PROMPT 生成报告
    """
    # -------- 1. 使用 text2sql_tool --------
    sql_query = text2sql_tool.invoke(user_question)

    # -------- 2. 执行 SQL 查询 --------
    conn = pymysql.connect(
        host=DB_CONFIG["host"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        port=DB_CONFIG.get("port", 3306),
        charset='utf8mb4'
    )
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute(sql_query)
            query_result = cursor.fetchall()
    finally:
        conn.close()

    # -------- 3. 生成报告 --------
    report = report_chain.invoke({
        "question": user_question,
        "sql_query": sql_query,
        "query_result": json.dumps(query_result, ensure_ascii=False)
    })

    return report

# ---------------- 测试 ----------------
if __name__ == "__main__":
    user_q = "请查询金隅水泥厂近三年的生产情况"
    print("用户问题：", user_q)
    report = report_tool.invoke(user_q)
    print("\n生成报告：\n", report)
