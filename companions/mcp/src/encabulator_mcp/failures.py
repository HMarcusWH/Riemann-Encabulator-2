"""Tool execution failures. Mathematical verdicts remain ordinary tool results."""
from enum import StrEnum


class Code(StrEnum):
    CAPACITY = "ARITHMETIC_CAPACITY_EXCEEDED"
    INVALID = "INVALID_INPUT"
    UNAVAILABLE = "RUNTIME_UNAVAILABLE"
    REJECTED = "CERTIFICATE_REJECTED"
    LIMIT = "RESOURCE_LIMIT"
    TIMEOUT = "TIMEOUT"
    BUSY = "BUSY"
    FAILED = "TOOL_ERROR"


class ToolFailure(ValueError):
    """Preserve ValueError for local callers and a bounded message for old clients."""

    def __init__(self, code: Code, message: str, *, stage=None, alternatives=(), blocked=()):
        super().__init__(message[:320] or "Tool failed")
        self.code = code
        self.stage = stage
        self.alternatives = list(alternatives)
        self.blocked = list(blocked)

    def packet(self):
        data = {"error": str(self), "code": self.code, "alternatives": self.alternatives}
        if self.stage:
            data["stage"] = self.stage
        if self.blocked:
            data["blocked"] = self.blocked
        return data

    @classmethod
    def from_packet(cls, packet):
        return cls(Code(packet.get("code", Code.FAILED)), packet["error"],
                   stage=packet.get("stage"), alternatives=packet.get("alternatives", ()),
                   blocked=packet.get("blocked", ()))

    def result(self, name, arguments=None):
        from .recovery import procedure

        data = self.packet()
        message = data.pop("error")
        recovery = procedure(name, self.code, arguments)
        data.update(tool=name, message=message, mathematical_status="undetermined", recovery=recovery)
        lines = [message]
        lines.extend(route["guidance"] for route in self.alternatives)
        lines.extend(item["message"] for item in self.blocked)
        lines.extend([recovery["instruction"], recovery["check"]])
        return {"isError": True, "structuredContent": data,
                "content": [{"type": "text", "text": "\n".join(lines)}]}
