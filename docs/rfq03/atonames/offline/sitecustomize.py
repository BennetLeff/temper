"""Block Python socket use in the two offline Atopile 0.2.69 commands."""
import sys


def deny_network(event, args):
    if event.startswith("socket.") or event == "http.client.connect":
        raise PermissionError("Offline source replay requires no network")


sys.addaudithook(deny_network)
