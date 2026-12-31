import hashlib
import hmac
import time
from typing import ClassVar

from fastapi import Request

from environment import PASSWORD_HASH

# Сырое env-значение наружу не раскрывается: сравниваются SHA256-дайджесты (research R3).
_SERVER_HASH = hashlib.sha256(PASSWORD_HASH.encode()).hexdigest()


def valid_password(password_hash: str) -> bool:
    received_hash = hashlib.sha256(password_hash.encode()).hexdigest()
    return hmac.compare_digest(received_hash, _SERVER_HASH)


class RateLimiter:
    WINDOW_SECONDS: ClassVar[float] = 1.0
    last_time_requested: ClassVar[dict[str, float]] = {}

    @classmethod
    def too_many_requests(cls, request: Request) -> bool:
        # Fail-closed: запрос без client не может быть лимитирован по IP — отклоняем (research R6).
        if request.client is None:
            return True

        client_ip = request.client.host
        current_time = time.time()

        # Ограниченный размер словаря: записи старее окна удаляются.
        stale = [ip for ip, last in cls.last_time_requested.items()
                 if current_time - last > cls.WINDOW_SECONDS]
        for ip in stale:
            del cls.last_time_requested[ip]

        last_time = cls.last_time_requested.get(client_ip, 0)
        if current_time - last_time >= cls.WINDOW_SECONDS:
            cls.last_time_requested[client_ip] = current_time
            return False
        return True