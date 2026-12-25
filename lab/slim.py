"""Send a SlimProto CLI command to the connected lab player on localhost."""

import json
import os
import sys
from urllib.request import Request, urlopen


def request(player, args):
    body = json.dumps(
        {"id": 1, "method": "slim.request", "params": [player, args]}
    ).encode()
    req = Request(
        "http://127.0.0.1:9000/jsonrpc.js", body, {"Content-Type": "application/json"}
    )
    with urlopen(req, timeout=12) as response:
        return json.load(response)["result"]


if __name__ == "__main__":
    players = request("", ["players", 0, 100])["players_loop"]
    if len(sys.argv) == 1:
        print(players)
    else:
        target = os.getenv("SLIM_PLAYER", "boom").casefold()
        matches = [
            p["playerid"]
            for p in players
            if p["connected"]
            and target
            in (p["model"].casefold(), p["playerid"].casefold(), p["name"].casefold())
        ]
        if len(matches) != 1:
            sys.exit("Set SLIM_PLAYER to one connected name or MAC from python slim.py")
        player = matches[0]
        args = [int(a) if a.isdecimal() else a for a in sys.argv[1:]]
        print(json.dumps(request(player, args), ensure_ascii=False, indent=2))
