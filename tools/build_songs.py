"""테마별 곡 목록(songs.json)을 iTunes Search API로 미리 만들어 둡니다.

게임 중에 검색하면 iTunes의 요청 제한(분당 약 20회)에 걸리기 쉬워서,
이 스크립트로 미리 받아 둔 목록을 게임이 읽습니다.
실행: python3 tools/build_songs.py   (저장소 루트에서)
"""
import json, re, time, urllib.parse, urllib.request
from collections import Counter

THEMES = {
    "걸그룹": ["아이브", "뉴진스", "르세라핌", "에스파", "블랙핑크", "트와이스", "i-dle"],
    "보이그룹": ["방탄소년단", "세븐틴", "스트레이 키즈", "NCT 127", "투모로우바이투게더", "엔하이픈", "빅뱅"],
    "발라드": ["아이유", "성시경", "폴킴", "이무진", "박효신", "백예린", "김범수"],
    "2000년대 가요": ["소녀시대", "원더걸스", "동방신기", "2NE1", "카라", "SG워너비", "빅뱅"],
    "팝": ["Taylor Swift", "Ed Sheeran", "Bruno Mars", "Ariana Grande", "The Weeknd", "Coldplay", "Dua Lipa"],
}
PER_ARTIST = 25

def search(term):
    q = urllib.parse.urlencode({"country": "US", "media": "music", "entity": "song",
                                "attribute": "artistTerm", "limit": 50, "term": term})
    for attempt in range(4):
        try:
            with urllib.request.urlopen("https://itunes.apple.com/search?" + q, timeout=20) as r:
                return json.load(r)["results"]
        except Exception as e:
            print("  retry", term, e); time.sleep(15 * (attempt + 1))
    return []

def norm(t):
    t = re.sub(r"\(.*?\)|\[.*?\]|feat\..*$", "", t.lower())
    return re.sub(r"[^0-9a-z가-힣]", "", t)

out = {}
for theme, artists in THEMES.items():
    seen, songs = set(), []
    for a in artists:
        res = [x for x in search(a) if x.get("kind") == "song" and x.get("previewUrl")]
        top = (Counter(x["artistName"] for x in res).most_common(1) or [("", 0)])[0][0]
        n = 0
        for x in res:
            k = norm(x["trackName"])
            if top not in x["artistName"] or not k or k in seen or n >= PER_ARTIST:
                continue
            seen.add(k); n += 1
            art = x.get("artworkUrl100", "")
            songs.append({"title": re.sub(r"\s*\((feat|with)[^)]*\)", "", x["trackName"], flags=re.I),
                          "artist": x["artistName"], "url": x["previewUrl"],
                          "art": art.replace("100x100bb", "600x600bb"), "thumb": art,
                          "link": x.get("trackViewUrl", "")})
        print(theme, a, "->", top, n)
        time.sleep(4)
    out[theme] = songs

with open("songs.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print({k: len(v) for k, v in out.items()})
