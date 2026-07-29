import os
import sys


def prefixed(name: str):
    PREFIX = "WADDER_"
    return PREFIX+name


try:
    PASSWORD_HASH = os.environ[prefixed("PASSWORD_HASH")]
    WHITELIST_PATH = os.environ[prefixed("WHITELIST_PATH")]

    MCRCON_HOST = os.environ[prefixed("MCRCON_HOST")]
    MCRCON_PORT = int(os.environ[prefixed("MCRCON_PORT")])
    MCRCON_PASSWORD = os.environ[prefixed("MCRCON_PASSWORD")]

except KeyError as e:
    print(f"Error: env var missing, {e}")
    sys.exit(1)
except ValueError as e:
    print(f"Value error: {e}")
    sys.exit(1)
