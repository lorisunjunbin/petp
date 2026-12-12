"""Verify PETP's request/response contracts with the installed provider SDKs."""

import json

import anthropic
import google.genai
import httpx
import httpx2
import openai
import pytest

from core.processors.sub.llm.AnthropicClient import AnthropicClient
from core.processors.sub.llm.GeminiClient import GeminiClient
from core.processors.sub.llm.HyperspaceClient import HyperspaceClient
from core.processors.sub.llm.OpenAICompatibleClient import OpenAICompatibleClient


def test_openai_compatible_chat_with_real_sdk(monkeypatch):
    def respond(request):
        assert request.headers['Authorization'] == 'Bearer test-key'
        assert json.loads(request.content)['messages'] == [{'role': 'user', 'content': 'hi'}]
        return httpx2.Response(200, json={
            'id': 'chat-test', 'object': 'chat.completion', 'created': 0, 'model': 'test-model',
            'choices': [{'index': 0, 'finish_reason': 'stop',
                         'message': {'role': 'assistant', 'content': '你好'}}],
            'usage': {'prompt_tokens': 3, 'completion_tokens': 2, 'total_tokens': 5},
        })
    sdk = openai.OpenAI
    with httpx2.Client(transport=httpx2.MockTransport(respond)) as http_client:
        monkeypatch.setattr(openai, 'OpenAI', lambda **kwargs: sdk(http_client=http_client, **kwargs))
        client = OpenAICompatibleClient.create('deepseek', api_key='test-key',
                                               base_url='https://test.invalid/v1')
        result = client.chat([{'role': 'user', 'content': 'hi'}], 'test-model', 0.5)
    assert result.content == '你好'
    assert result.prompt_tokens == 3
    assert result.completion_tokens == 2


@pytest.mark.parametrize('provider', ['anthropic', 'zhipu', 'hyperspace'])
def test_anthropic_protocol_chat_with_real_sdk(monkeypatch, provider):
    def respond(request):
        assert request.headers['Authorization'] == 'Bearer test-key'
        payload = json.loads(request.content)
        assert payload['system'] == 'Be concise'
        assert payload['messages'] == [{'role': 'user', 'content': 'hi'}]
        return httpx2.Response(200, json={
            'id': 'msg-test', 'type': 'message', 'role': 'assistant', 'model': 'test-model',
            'content': [{'type': 'thinking', 'thinking': '思考', 'signature': 'test'},
                        {'type': 'text', 'text': '你好'}],
            'stop_reason': 'end_turn', 'stop_sequence': None,
            'usage': {'input_tokens': 3, 'output_tokens': 2},
        })
    sdk = anthropic.Anthropic
    with httpx2.Client(transport=httpx2.MockTransport(respond)) as http_client:
        monkeypatch.setattr(anthropic, 'Anthropic', lambda **kwargs: sdk(http_client=http_client, **kwargs))
        cls = HyperspaceClient if provider == 'hyperspace' else AnthropicClient
        client = cls.create(provider, api_key='test-key', base_url='https://test.invalid', model='test-model')
        result = client.chat([{'role': 'system', 'content': 'Be concise'},
                              {'role': 'user', 'content': 'hi'}], 'test-model', 0.5)
    assert result.content == '你好'
    assert result.reasoning_content == '思考'
    assert result.prompt_tokens == 3
    assert result.completion_tokens == 2


def test_gemini_chat_with_real_sdk(monkeypatch):
    def respond(request):
        assert request.headers['x-goog-api-key'] == 'test-key'
        payload = json.loads(request.content)
        assert payload['contents'][0]['parts'][0]['text'] == 'hi'
        return httpx.Response(200, json={
            'candidates': [{'content': {'role': 'model', 'parts': [{'text': '你好'}]},
                            'finishReason': 'STOP'}],
        })
    sdk = google.genai.Client
    with httpx.Client(transport=httpx.MockTransport(respond)) as http_client:
        options = google.genai.types.HttpOptions(httpx_client=http_client)
        monkeypatch.setattr(google.genai, 'Client', lambda **kwargs: sdk(http_options=options, **kwargs))
        client = GeminiClient.create('gemini', api_key='test-key', model='test-model')
        try:
            result = client.chat([{'role': 'user', 'content': 'hi'}], 'test-model', 0.5)
        finally:
            client._client.close()
    assert result.content == '你好'
