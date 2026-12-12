"""GPTへの通信を置き換え、ADKの転送先に届く指示を確認する。"""
import asyncio

import pytest
from adk_plusbridge import PlusBridgeLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types

from context_propagation.agent import root_agent


@pytest.mark.parametrize("target", ["order_agent", "tech_agent"])
@pytest.mark.parametrize("initial", [{}, {"user_name": "佐藤花子", "user_tier": "gold"}])
def test_shared_state(monkeypatch, target, initial):
    instructions = []

    async def fake_generate(self, llm_request, stream=False):
        instructions.append(llm_request.config.system_instruction)
        if len(instructions) == 1:
            part = types.Part.from_function_call(
                name="transfer_to_agent", args={"agent_name": target}
            )
        else:
            part = types.Part.from_text(text="確認しました")
        yield LlmResponse(content=types.Content(role="model", parts=[part]))

    monkeypatch.setattr(PlusBridgeLlm, "generate_content_async", fake_generate)

    async def run():
        async with InMemoryRunner(agent=root_agent, app_name="test") as runner:
            await runner.session_service.create_session(
                app_name="test", user_id="u", session_id="s", state=initial.copy()
            )
            events = await runner.run_debug(
                "問い合わせ", user_id="u", session_id="s", quiet=True
            )
            assert events[-1].author == target

    asyncio.run(run())
    assert f"ユーザー名: {initial.get('user_name', '田中太郎')}" in instructions[-1]
    if target == "order_agent":
        assert f"ユーザーティア: {initial.get('user_tier', 'premium')}" in instructions[-1]
    else:
        assert "ユーザーティア:" not in instructions[-1]
