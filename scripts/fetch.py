# -*- coding: utf-8 -*-
"""에너지소비효율 등급 제품 정보(15100647) 전 품목 수집 → data/items.json.gz
품목마다 필드가 달라 원래 키를 그대로 둔다(사업자등록번호 BR_NUM 은 저장하지 않는다). 이미 받은 품목은 data/part/ 에서 재사용."""
import os, sys, json, gzip, time, urllib.request, urllib.parse, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
PART = ROOT / "data" / "part"
KEY = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
BASE = "https://apis.data.go.kr/B553530/eep/"
OPS = {1: "전기세탁기(일반)", 3: "형광램프", 4: "안정기내장형램프", 5: "전기진공청소기", 6: "전기세탁기(드럼)", 7: "선풍기", 8: "공기청정기",
       9: "어댑터", 10: "충전기", 11: "전기밥솥", 12: "상업용 전기냉장고", 13: "김치냉장고", 14: "전기온풍기", 15: "전기스토브", 16: "전기냉온수기",
       17: "텔레비전", 18: "창세트", 19: "제습기", 20: "전기냉장고", 21: "가정용 가스보일러", 22: "전기레인지", 23: "셋톱박스", 24: "전기냉방기",
       25: "가스온수기", 26: "변압기", 27: "삼상유도전동기", 28: "전기냉난방기", 29: "멀티전기히트펌프시스템", 30: "순간식 전기냉온수기"}

def call(n, page, rows):
    q = urllib.parse.urlencode(dict(serviceKey=KEY, apiType="json", pageNo=page, numOfRows=rows), safe="%")
    with urllib.request.urlopen(BASE + "EEP_%02d_LIST?" % n + q, timeout=120) as r:
        b = json.loads(r.read().decode("utf-8", "replace"))["response"]["body"]
    it = b.get("items")
    it = it.get("item") if isinstance(it, dict) else it
    return int(b.get("totalCount") or 0), ([it] if isinstance(it, dict) else it or [])

def page_of(n, page):
    """한 쪽(서버 상한 100건). 시간초과가 잦아 6번까지 다시 시도."""
    for i in range(6):
        try:
            return call(n, page, 100)
        except Exception as e:
            print("  EEP_%02d p%d %s" % (n, page, type(e).__name__), flush=True)
            time.sleep(4 * (i + 1))
    return None

def fetch(n):
    first = page_of(n, 1)
    if first is None:
        return None
    total, out = first
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(lambda p: page_of(n, p), range(2, (total + 99) // 100 + 1)):
            if r is None:
                return None
            out += r[1]
    if len(out) < total * 0.98:
        print("  EEP_%02d 부족 %d/%d" % (n, len(out), total), flush=True)
        return None
    return [{k: v for k, v in x.items() if k not in ("BR_NUM", "DATA_REG_DT")} for x in out]

def main():
    if not KEY:
        raise SystemExit("DATA_GO_KR_API_KEY 환경변수가 필요합니다")
    PART.mkdir(parents=True, exist_ok=True)
    failed = []
    for n, name in OPS.items():
        p = PART / ("%02d.json.gz" % n)
        if p.exists():
            continue
        rows = fetch(n)
        if rows is None:
            failed.append(name); continue
        p.write_bytes(gzip.compress(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
        print(n, name, len(rows), flush=True)
    all_ = {OPS[int(p.name[:2])]: json.loads(gzip.decompress(p.read_bytes())) for p in sorted(PART.glob("*.json.gz"))}
    (ROOT / "data" / "items.json.gz").write_bytes(gzip.compress(json.dumps(all_, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
    print("saved", sum(len(v) for v in all_.values()), "failed", failed)

if __name__ == "__main__":
    main()
