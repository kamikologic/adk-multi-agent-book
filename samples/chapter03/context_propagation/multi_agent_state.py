# samples/chapter03/context_propagation/multi_agent_state.py
"""3-2-7 マルチエージェント構成でのコンテキスト伝播（完全版）

すべてのエージェントが同一のSessionオブジェクトを共有するため、
ルートエージェントがStateに書き込んだ値はサブエージェントからも読み取れる。
"""
from adk_plusbridge import PlusBridgeLlm
from google.adk import Agent
from google.adk.agents.callback_context import CallbackContext


def initialize_user(callback_context: CallbackContext) -> None:
    """未設定の項目だけにサンプル用のユーザー情報を入れる。"""
    state = callback_context.state
    if "user_name" not in state:
        state["user_name"] = "田中太郎"
    if "user_tier" not in state:
        state["user_tier"] = "premium"



# サブエージェント: 注文管理（ルートと同じSessionのStateを読み取れる）
order_agent = Agent(
    name="order_agent",
    description="注文管理や会員ランクの問い合わせを担当します。",
    # model="gemini-3.5-flash",
    model=PlusBridgeLlm.from_env(),
    instruction=lambda ctx: f"""注文管理を担当します。
ユーザー名: {ctx.state.get('user_name', '不明')}
ユーザーティア: {ctx.state.get('user_tier', 'free')}
""",
)

# サブエージェント: 技術サポート
tech_agent = Agent(
    name="tech_agent",
    description="接続トラブルなどの技術相談を担当します。",
    # model="gemini-3.5-flash",
    model=PlusBridgeLlm.from_env(),
    instruction=lambda ctx: f"""技術サポートを担当します。
ユーザー名: {ctx.state.get('user_name', '不明')}
""",
)

# ルートエージェント
root_agent = Agent(
    name="root_agent",
    # model="gemini-3.5-flash",
    model=PlusBridgeLlm.from_env(),
    instruction="問い合わせ内容に対応するサブエージェントに振り分けてください。",
    before_agent_callback=initialize_user,
    sub_agents=[order_agent, tech_agent],
)
