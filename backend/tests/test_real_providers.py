import json
import httpx
import pytest
from backend.app.providers.real import RealProvider, UnknownProviderOutcome

@pytest.mark.asyncio
@pytest.mark.parametrize("name,host,header,data", [
    ("openai","api.openai.com","Authorization",{"choices":[{"message":{"content":"ok"}}],"usage":{"prompt_tokens":3,"completion_tokens":2}}),
    ("anthropic","api.anthropic.com","x-api-key",{"content":[{"type":"text","text":"ok"}],"usage":{"input_tokens":3,"output_tokens":2}}),
    ("gemini","generativelanguage.googleapis.com","x-goog-api-key",{"candidates":[{"content":{"parts":[{"text":"ok"}]}}],"usageMetadata":{"promptTokenCount":3,"candidatesTokenCount":2}}),
])
async def test_provider(name,host,header,data):
    def handler(request):
        assert request.url.host == host
        assert request.headers[header].endswith("test-key")
        assert "test-key" not in str(request.url)
        body = json.loads(request.content)
        assert body.get("max_completion_tokens", body.get("max_tokens", body.get("generationConfig",{}).get("maxOutputTokens"))) == 10
        return httpx.Response(200,json=data)
    provider = RealProvider(name,"test-key",httpx.MockTransport(handler))
    result = await provider.generate("req","test-model",[{"role":"user","content":"hello"}],10)
    assert result.content == "ok"
    assert result.usage.input_tokens == 3
    assert result.usage.output_tokens == 2

@pytest.mark.asyncio
@pytest.mark.parametrize("status",[429,500,200])
async def test_uncertain_outcome(status):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(status,json={})
    provider = RealProvider("openai","test-key",httpx.MockTransport(handler))
    with pytest.raises(UnknownProviderOutcome):
        await provider.generate("req","test-model",[{"role":"user","content":"hello"}],10)
    assert len(calls) == 1
