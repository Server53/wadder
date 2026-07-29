import hashlib

from environment import PASSWORD_HASH


def valid_password(password: str) -> bool:
    password_hash = hashlib.md5(password.encode()).hexdigest()
    return password_hash == PASSWORD_HASH
