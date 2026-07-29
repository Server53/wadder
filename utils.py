import time
from typing import ClassVar

from fastapi import Request

from environment import PASSWORD_HASH


def valid_password(password_hash: str) -> bool:
    return password_hash == PASSWORD_HASH


class RateLimiter:
    last_time_requested: ClassVar[dict[str, float]] = {}

    @classmethod
    def too_many_requests(cls, request: Request) -> bool:
        assert request.client
        client_ip = request.client.host

        current_time = time.time()
        last_time = cls.last_time_requested.get(client_ip, 0)

        if current_time - last_time >= 1.0:
            cls.last_time_requested[client_ip] = current_time
            return False
        return True
