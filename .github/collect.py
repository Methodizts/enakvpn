"""Gathers the guard's numbers from every server into records.json, which the website reads.

Each server answers /flood with its biggest flood and how many packets its guard has dropped in all (numbers and the
place name only). A record here is only ever replaced by a bigger one, and a server's total only ever goes up, so a
server that is down or restarted never makes the website show less.
"""
import json
import ssl
import sys
import urllib.request

SERVERS = ["51.77.226.195", "66.70.198.235", "51.161.177.40"]
FILE = "records.json"


def fetch(address):
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE           # the servers use their own certificate; only public numbers are read
    try:
        with urllib.request.urlopen(f"https://{address}:8443/flood", timeout=20, context=context) as reply:
            return json.load(reply)
    except Exception as error:
        print(f"a server did not answer: {type(error).__name__}")
        return {}


def merge(site, found):
    merged = json.loads(json.dumps(site))
    for kind in ("pps", "mbps"):
        mine = found.get(kind)
        if isinstance(mine, dict) and mine.get(kind, 0) > (merged.get(kind) or {}).get(kind, 0):
            merged[kind] = {"pps": int(mine["pps"]), "mbps": float(mine["mbps"]), "place": str(mine["place"])[:40],
                            "when": str(mine["when"])[:10]}
    dropped = found.get("dropped")
    if isinstance(dropped, dict) and dropped.get("place"):
        totals = merged.setdefault("dropped", {})
        place = str(dropped["place"])[:40]
        totals[place] = max(int(totals.get(place, 0)), int(dropped.get("total", 0)))
    return merged


def main():
    with open(FILE, encoding="utf-8") as handle:
        site = json.load(handle)
    merged = site
    for address in SERVERS:
        merged = merge(merged, fetch(address))
    if merged == site:
        print("nothing new")
        return 0
    with open(FILE, "w", encoding="utf-8") as handle:
        json.dump(merged, handle, indent=2)
        handle.write("\n")
    print("records.json updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
