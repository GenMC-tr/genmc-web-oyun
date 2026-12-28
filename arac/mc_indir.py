#!/usr/bin/env python3
"""Resmi launcher klasörünün derlemeye gereken kısmını Mojang'dan indirir: mc_indir.py <klasör> [sunucu klasörü]"""
import concurrent.futures
import hashlib
import json
import pathlib
import sys
import time
import urllib.request

SURUM = "26.3"
LISTE = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"


def al(url):
    for deneme in range(5):
        try:
            with urllib.request.urlopen(url, timeout=60) as yanit:
                return yanit.read()
        except OSError:
            if deneme == 4:
                raise
            time.sleep(2 ** deneme)


def dosya(url, sha1, yer):
    if yer.is_file() and hashlib.sha1(yer.read_bytes()).hexdigest() == sha1:
        return
    veri = al(url)
    if hashlib.sha1(veri).hexdigest() != sha1:
        raise SystemExit(f"bozuk indi: {url}")
    yer.parent.mkdir(parents=True, exist_ok=True)
    yer.write_bytes(veri)


def main():
    kok = pathlib.Path(sys.argv[1])
    kayit = next(v for v in json.loads(al(LISTE))["versions"] if v["id"] == SURUM)
    surum_yeri = kok / "versions" / SURUM / f"{SURUM}.json"
    dosya(kayit["url"], kayit["sha1"], surum_yeri)
    surum = json.loads(surum_yeri.read_bytes())
    if len(sys.argv) > 2:
        sunucu = surum["downloads"]["server"]
        dosya(sunucu["url"], sunucu["sha1"], pathlib.Path(sys.argv[2]) / "server.jar")
        return
    dizin = surum["assetIndex"]
    dizin_yeri = kok / "assets" / "indexes" / f"{dizin['id']}.json"
    dosya(dizin["url"], dizin["sha1"], dizin_yeri)
    istemci = surum["downloads"]["client"]
    isler = [(istemci["url"], istemci["sha1"], kok / "versions" / SURUM / f"{SURUM}.jar")]
    for kitaplik in surum["libraries"]:
        parca = kitaplik.get("downloads", {}).get("artifact")
        if parca:
            isler.append((parca["url"], parca["sha1"], kok / "libraries" / parca["path"]))
    # Mojang bu ikisini sonradan kendi yapımıyla değiştirdi; webcraft özgün sürüme göre derlenir.
    for ad in ("lwjgl-freetype", "lwjgl-shaderc"):
        yol = f"org/lwjgl/{ad}/3.4.3/{ad}-3.4.3.jar"
        url = "https://repo1.maven.org/maven2/" + yol
        isler.append((url, al(url + ".sha1").decode().split()[0], kok / "libraries" / yol))
    for sha in {n["hash"] for n in json.loads(dizin_yeri.read_bytes())["objects"].values()}:
        isler.append((f"https://resources.download.minecraft.net/{sha[:2]}/{sha}", sha,
                      kok / "assets" / "objects" / sha[:2] / sha))
    with concurrent.futures.ThreadPoolExecutor(24) as havuz:
        for _ in havuz.map(lambda i: dosya(*i), isler):
            pass
    print(f"{len(isler)} dosya hazır")


main()
