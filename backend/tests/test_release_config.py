import pytest
from pydantic import ValidationError
from backend.app.core.config import Settings


@pytest.mark.parametrize("key", ["dev-gateway-key", "", "short"])
def test_production_rejects_unsafe_key(key):
    with pytest.raises(ValidationError, match="Production requires"):
        Settings(APP_ENV="production", GATEWAY_API_KEY=key)


def test_production_rejects_wildcard():
    with pytest.raises(ValidationError, match="explicit origins"):
        Settings(APP_ENV="production", GATEWAY_API_KEY="x" * 32, CORS_ALLOWED_ORIGINS=["*"])


def test_production_accepts_explicit_configuration():
    settings = Settings(APP_ENV="production", GATEWAY_API_KEY="x" * 32,
                        CORS_ALLOWED_ORIGINS=["https://dashboard.example.org"])
    assert settings.APP_ENV == "production"
