# -*- coding: utf-8 -*-
"""대기전력저감 신고제품(15118834) 컴퓨터·모니터 → data/standby.json.gz  (사업자번호는 저장하지 않는다)"""
import sys, json, gzip, pathlib, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from api import call

ROOT = pathlib.Path(__file__).resolve().parent.parent
OPS = {"컴퓨터": "ELEC_01_LIST", "모니터": "ELEC_02_LIST"}

def page(op, p):
    for i in range(6):
        try:
            return json.loads(call("B553530/ELEC/" + op, pageNo=p, numOfRows=100, apiType="json"))["response"]["body"]
        except (ValueError, KeyError, RuntimeError):
            time.sleep(4 * (i + 1))
    raise RuntimeError("%s %d 실패" % (op, p))

out = {}
for name, op in OPS.items():
    rows, p = [], 1
    while True:
        b = page(op, p)
        it = b["items"]["item"] if b.get("items") else []
        rows += it
        if not it or len(rows) >= int(b["totalCount"]): break
        p += 1
    for r in rows: r.pop("BR_NUM", None)
    out[name] = rows
    print(name, len(rows), flush=True)
(ROOT / "data" / "standby.json.gz").write_bytes(gzip.compress(json.dumps(out, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), 6, mtime=0))
