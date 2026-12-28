# -*- coding: utf-8 -*-
"""타이어 에너지소비효율 등급(15101181) → data/tire.json.gz"""
import sys, json, gzip, time, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from api import call

ROOT = pathlib.Path(__file__).resolve().parent.parent

def page(p):
    for i in range(6):
        try:
            b = json.loads(call("B553530/TIRE/TIRE_01_LIST", pageNo=p, numOfRows=100, apiType="json"))["response"]["body"]
            it = b.get("items")
            it = it.get("item") if isinstance(it, dict) else it
            return int(b["totalCount"]), ([it] if isinstance(it, dict) else it or [])
        except (ValueError, KeyError, RuntimeError):
            time.sleep(3 * (i + 1))
    raise RuntimeError("page %d 실패" % p)

total, rows = page(1)
with ThreadPoolExecutor(3) as ex:
    for _, r in ex.map(page, range(2, (total + 99) // 100 + 1)):
        rows += r
rows = [{k: v for k, v in x.items() if k not in ("BR_NUM", "DATA_REG_DT")} for x in rows]
(ROOT / "data").mkdir(exist_ok=True)
(ROOT / "data" / "tire.json.gz").write_bytes(gzip.compress(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), mtime=0))
print("saved", len(rows), "total", total)
