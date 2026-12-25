#!/usr/bin/env python3
"""Meldt gewijzigde pagina's bij IndexNow (Bing en andere zoekmachines). Leest de bestandsnamen van stdin."""
import json, sys, urllib.request

SITE, SLEUTEL = "https://weddiesapp.com/", "0fe18f6ba44feafa02b4734cd2bb6133"  # openbaar: staat ook in 0fe18f6ba44feafa02b4734cd2bb6133.txt
urls = []
for f in sys.stdin.read().split():
    if f.endswith(".html") and f not in ("404.html", "vriend.html"):
        urls.append(SITE + f[:-5].removesuffix("index"))
if urls:
    data = json.dumps({"host": "weddiesapp.com", "key": SLEUTEL, "keyLocation": f"{SITE}{SLEUTEL}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data, {"Content-Type": "application/json; charset=utf-8"})
    try:
        print(len(urls), "pagina's gemeld, antwoord", urllib.request.urlopen(req, timeout=30).status)
    except OSError as e:
        print("IndexNow niet gelukt:", e)
