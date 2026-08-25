"""Non-scientific container hardening probe used by verification."""

from __future__ import annotations

import json
import os
import socket
from pathlib import Path


def main() -> None:
    result: dict[str, int | bool] = {
        "uid": os.getuid(),
        "network_blocked": False,
        "root_read_only": False,
    }
    connection = socket.socket()
    connection.settimeout(1)
    try:
        connection.connect(("1.1.1.1", 53))
    except OSError:
        result["network_blocked"] = True
    finally:
        connection.close()
    try:
        Path("/probe").write_text("forbidden", encoding="utf-8")
    except OSError:
        result["root_read_only"] = True
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
