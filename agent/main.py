import os
import sys
from langchain.agents import initialize_agent, AgentType
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage

from AiApp import AiApp
from tools.yolo_tool import yolo_cement_detection


def create_agent():
    """创建并配置LangChain Agent"""
    app_config = AiApp()
    llm = app_config.model  # 直接用你在 AiApp 里定义好的 qwen-plus

    tools = [yolo_cement_detection]

    prompt = ChatPromptTemplate.from_messages([
        ("system", """你是一个专业的AI助手，用于图像检测和分析任务。
你的主要功能：
1. 使用YOLO检测图像中的水泥厂目标
2. 解释检测结果（包括地理坐标或相对坐标）
3. 支持单文件/批量文件夹处理
请始终使用中文交流。"""),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = initialize_agent(
        tools=tools,
        llm=llm,
        agent=AgentType.OPENAI_FUNCTIONS,
        prompt=prompt,
        verbose=True,
    )
    return agent


def main():
    print("=== YOLO水泥厂检测AI助手 ===")
    agent = create_agent()

    while True:
        user_input = input("\n请输入图像路径或输入 'quit' 退出: ").strip()
        if user_input.lower() in ["quit", "exit", "退出"]:
            print("再见！")
            break

        if not os.path.exists(user_input):
            print(f"错误：路径 '{user_input}' 不存在")
            continue

        result = agent.invoke({"input": f"检测该图像路径中的水泥厂目标：{user_input}"})
        print("检测结果：", result)


if __name__ == "__main__":
    main()
