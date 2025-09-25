# agent/report_agent.py
import json
from typing import Dict, Any
from langchain.agents import initialize_agent
from langchain.chat_models import ChatOpenAI
from langchain.tools import tool
from tools.text2sql_tool import text2sql_tool
from tools.report_tool import report_tool

# ---------------- 系统提示词 ----------------
AGENT_PROMPT = """
你是遥感影像分析与报告生成助手。
你的任务是：
1. 理解用户自然语言问题（例如水泥厂生产情况、NDVI变化等）
2. 拆解用户问题，将用户想要获取的信息和条件（时间范围、工厂名称等）提取出来
3. 调用 text2sql_tool 生成对应 SQL 查询语句
4. 执行 SQL 查询，并将结果填入报告模板
5. 返回 JSON 格式的报告，包括 report 内容、涉及 SQL、时间、工厂名称等信息

注意事项：
- 用户输入可能包含模糊时间（近三年）、模糊工厂名称，text2sql_tool 会处理
- 报告中 NDVI 指标与生产情况成反比
- 输出必须为 JSON 格式，便于后续处理
"""

# ---------------- 工具注册 ----------------
tools = [text2sql_tool, report_tool]

# ---------------- ReCAT 风格 Agent ----------------
class ReCATAgent:
    def __init__(self, llm=None):
        self.llm = llm or ChatOpenAI(model_name="gpt-4o-mini", temperature=0)
        self.tools = {t.name: t for t in tools}

    def run(self, user_input: str) -> Dict[str, Any]:
        reasoning_chain = []

        # Step 1: 思考用户意图
        reasoning_chain.append(f"Thought: 用户输入 - {user_input}")
        reasoning_chain.append("Thought: 需要生成报告，拆解用户问题")

        # Step 2: 拆解问题并调用 text2sql_tool
        reasoning_chain.append("Action: 调用 text2sql_tool 生成 SQL")
        sql_result = text2sql_tool.invoke(user_input)
        reasoning_chain.append(f"Observation: text2sql_tool 输出 - {json.dumps(sql_result, ensure_ascii=False)}")

        # Step 3: 调用 report_tool
        reasoning_chain.append("Action: 调用 report_tool 生成报告")
        report_result = report_tool.invoke(user_input)
        reasoning_chain.append(f"Observation: report_tool 输出 - {json.dumps(report_result, ensure_ascii=False)}")

        # Step 4: 汇总输出
        reasoning_chain.append("Thought: 所有步骤完成，准备最终 JSON 输出")
        final_output = {
            "user_input": user_input,
            "sql_generated": sql_result,
            "report": report_result,
            "reasoning_chain": reasoning_chain
        }
        return final_output


# ---------------- 测试 ----------------
if __name__ == "__main__":
    agent = ReCATAgent()
    user_query = "查询金隅水泥厂近三年的平均NDVI变化情况"
    output = agent.run(user_query)
    print(json.dumps(output, ensure_ascii=False, indent=2))
