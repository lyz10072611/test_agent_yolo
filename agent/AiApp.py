try:
    from langchain_openai import OpenAIEmbeddings, ChatOpenAI
    LANGCHAIN_OPENAI_AVAILABLE = True
except ImportError:
    print("警告: langchain_openai 未安装")
    LANGCHAIN_OPENAI_AVAILABLE = False
    # 创建占位符类
    class OpenAIEmbeddings:
        def __init__(self, **kwargs):
            pass
    
    class ChatOpenAI:
        def __init__(self, **kwargs):
            pass

class AiApp:
    if LANGCHAIN_OPENAI_AVAILABLE:
        qwenEmbedding = OpenAIEmbeddings(
            api_key="--",  # 如果您没有配置环境变量，请在此处用您的API Key进行替换
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model="text-embedding-v3",
            check_embedding_ctx_length=False,
        )
        model = ChatOpenAI(
            api_key="--",  # 如果您没有配置环境变量，请在此处用您的API Key进行替换
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            model="qwen-plus",
        )
    else:
        qwenEmbedding = None
        model = None
