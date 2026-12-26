"""SDK exceptions. No automatic retries are performed."""
class AgentGuardError(Exception):
    pass

class APIError(AgentGuardError):
    def __init__(self, status_code: int, request_id: str | None = None):
        self.status_code = status_code
        self.request_id = request_id
        super().__init__(f"AgentGuard returned HTTP {status_code}")

class AuthenticationError(APIError):
    pass

class BudgetExceededError(APIError):
    pass

class PermissionDeniedError(APIError):
    pass

class NotFoundError(APIError):
    pass

class ConflictError(APIError):
    pass

class InvalidRequestError(APIError):
    pass

class GatewayUnavailableError(APIError):
    pass

class ProviderError(APIError):
    pass

class GatewayTimeoutError(APIError):
    pass

class TransportError(AgentGuardError):
    def __init__(self, request_id: str | None = None):
        self.request_id = request_id
        super().__init__("Transport failure; request outcome may be unknown")

class RequestTimeoutError(TransportError):
    pass

class ResponseError(AgentGuardError):
    pass
