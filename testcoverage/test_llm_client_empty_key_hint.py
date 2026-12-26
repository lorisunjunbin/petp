"""Empty API key must fail fast with an actionable hint.

Regression: with ``ai_api_key: ${ZHIPU_ACCESS_KEY}`` and the env var unset,
AnthropicClient passed ``auth_token=''`` -> httpx built an illegal
``Authorization: Bearer `` header -> anthropic SDK surfaced it as a cryptic
"Connection error." at REQUEST time. The client must reject an empty key at
CREATE time with a message that tells the user what to configure.
"""

import pytest

from core.processors.sub.llm.AnthropicClient import AnthropicClient
from core.processors.sub.llm.OpenAICompatibleClient import OpenAICompatibleClient


def test_anthropic_client_rejects_empty_key_with_hint():
    with pytest.raises(ValueError, match="ai_api_key.*env"):
        AnthropicClient.create(
            provider='zhipu', api_key='',
            base_url='https://open.bigmodel.cn/api/anthropic')


def test_openai_compatible_client_rejects_empty_key_with_hint():
    with pytest.raises(ValueError, match="ai_api_key.*env"):
        OpenAICompatibleClient.create(
            provider='deepseek', api_key='', base_url='https://api.deepseek.com')


def test_anthropic_client_accepts_nonempty_key():
    # construction only — no network call happens in create()
    c = AnthropicClient.create(
        provider='zhipu', api_key='dummy-key',
        base_url='https://open.bigmodel.cn/api/anthropic', model='glm-5.3')
    assert c.provider_name == 'zhipu'
    assert c._model == 'glm-5.3'


def test_zhipu_empty_model_defaults_to_glm53():
    # zhipu rides the Anthropic protocol but its models are GLM-*, not claude-*
    c = AnthropicClient.create(
        provider='zhipu', api_key='dummy-key',
        base_url='https://open.bigmodel.cn/api/anthropic', model='')
    assert c._model == 'glm-5.3'


def test_anthropic_empty_model_keeps_claude_default():
    c = AnthropicClient.create(provider='anthropic', api_key='dummy-key',
                               model='')
    assert c._model == 'claude-sonnet-4-20250514'
