"""tools/hits.txt(연도별 히트곡, 한국어 제목)를 읽어 iTunes 미리듣기를 찾아 hits.json으로 저장합니다.

iTunes는 한국 노래 제목을 로마자/영어로 주기 때문에, 화면에 보이는 제목과 가수는 hits.txt의 한국어를 쓰고
iTunes에서는 미리듣기 주소·앨범 아트·링크만 가져옵니다.
실행: python3 tools/build_hits.py   (저장소 루트에서, 요청 제한 때문에 20~30분 걸립니다)
이미 찾은 곡은 hits.json에서 재사용하므로, hits.txt에 곡을 추가한 뒤 다시 돌리면 새 곡만 검색합니다.
"""
import json, os, re, time, urllib.parse, urllib.request

BAD = re.compile(r"\b(live|inst|instrumental|remix|acoustic|karaoke|mr|ver\.|version|sped|slowed|demo|edit|mix|tour|dome|concert|piano|cover)\b|라이브|어쿠스틱", re.I)

def search(term):
    q = urllib.parse.urlencode({"country": "US", "media": "music", "entity": "song", "limit": 10, "term": term})
    for attempt in range(5):
        time.sleep(4.5)
        try:
            with urllib.request.urlopen("https://itunes.apple.com/search?" + q, timeout=20) as r:
                return [x for x in json.load(r)["results"] if x.get("kind") == "song" and x.get("previewUrl")]
        except Exception as e:
            print("  retry", term, e, flush=True); time.sleep(20 * (attempt + 1))
    return []

def pick(res):
    good = [x for x in res if not BAD.search(x["trackName"]) and not BAD.search(x.get("collectionName", ""))]
    return (good or res or [None])[0]

old = {}
if os.path.exists("hits.json"):
    for s in json.load(open("hits.json", encoding="utf-8")):
        old[(s["year"], s["title"], s["artist"])] = s

out, missing = [], []
for line in open("tools/hits.txt", encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    parts = line.split("|")
    year, title, artist, tag = int(parts[0]), parts[1], parts[2], parts[3]
    key = (year, title, artist)
    if key in old:
        out.append(old[key]); continue
    plain = re.sub(r"\s*\(.*?\)", "", title).strip()
    inner = re.findall(r"\((.*?)\)", title)
    terms = [parts[4]] if len(parts) > 4 and parts[4] else []
    terms += [f"{title} {artist}", f"{plain} {artist}"] + [f"{i} {artist}" for i in inner]
    x = None
    for t in dict.fromkeys(terms):
        x = pick(search(t))
        if x: break
    if not x:
        missing.append(line); print("MISS", line, flush=True); continue
    art = x.get("artworkUrl100", "")
    out.append({"year": year, "title": title, "artist": artist, "tag": tag, "url": x["previewUrl"],
                "art": art.replace("100x100bb", "600x600bb"), "thumb": art, "link": x.get("trackViewUrl", ""),
                "itunes": f'{x["artistName"]} - {x["trackName"]}'})
    print("OK", year, title, "/", artist, "=>", out[-1]["itunes"], flush=True)

json.dump(out, open("hits.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("found", len(out), "missing", len(missing))
for m in missing: print("  ", m)
