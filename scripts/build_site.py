# -*- coding: utf-8 -*-
"""우아에너지 정적 사이트 생성기 → _site/.  사용: python scripts/build_site.py  (data/items.json.gz, data/tire.json.gz 필요)"""
import sys, json, gzip, re, shutil, time, collections, pathlib
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *

def load(n): return json.loads(gzip.decompress((ROOT / "data" / n).read_bytes()).decode("utf-8"))
RAW = load("items.json.gz")
STANDBY = set()       # 대기전력저감 신고제품(효율등급이 아니라 대기전력 기준)
if (ROOT / "data" / "standby.json.gz").exists():
    for _c, _rows in load("standby.json.gz").items():
        RAW[_c] = _rows; STANDBY.add(_c)
def kind(c): return "대기전력" if c in STANDBY else "에너지소비효율"
TIRE = load("tire.json.gz")
ASOF = time.strftime("%Y-%m-%d")
if (ROOT / "data" / "asof.txt").exists(): ASOF = (ROOT / "data" / "asof.txt").read_text().strip()
WON = 150   # 전기요금 가정(원/kWh)

LABEL = {"MACH_TERM": "기자재", "FORM_CODE": "형태", "CAPA": "용량", "MAX_CAPA": "최대 용량", "AVAIL_CAPA": "유효 용량",
         "KIMCHI_AVAIL_CAPA": "김치 유효용량", "WARM_CAPA": "온수 용량", "COLD_CAPA": "냉수 용량", "STANDARD_CONS_AREA": "표준 사용면적",
         "FAN_DIAMETER": "날개 지름", "MONTH_CONS_PWR": "월간 소비전력량", "CONS_PWR": "소비전력", "PROP_CONS_PWR": "정격 소비전력",
         "RATE_CONS_PWR": "정격 소비전력", "MEAS_CONS_PWR": "측정 소비전력", "INPUT_PWR": "입력전력", "MEAS_INPUT_PWR": "측정 입력전력",
         "WAIT_PWR": "대기전력", "WAIT_CONS_PWR": "대기전력", "MAX_WAIT_CONS_PWR": "최대 대기전력", "EFFIC": "효율", "CONS_EFFIC": "소비효율",
         "SAMPLE_EFFIC": "시료 효율", "R": "소비효율지표(R)", "YEAR_GNL_COST": "연간 에너지비용(일반용)", "YEAR_FMLY_COST": "연간 에너지비용(가정용)",
         "COHT": "열관류율", "FRAME_MAT": "창틀 재질", "DHF_EFFIC": "제습효율", "RATE_DHF_ABTY": "정격 제습능력", "YEAR_COST": "연간 에너지비용",
         "UNIT_CONS_PWR": "단위 소비전력량", "YEAR_CONS_PWR": "연간 소비전력량", "CLASS_CODE": "종류", "ACT_WAIT_CONS_PWR": "능동 대기전력",
         "PASS_WAIT_CONS_PWR": "수동 대기전력", "MEAS_WARM": "난방(온수) 효율 측정값", "INDICAT_WARM": "난방(온수) 효율 표시값", "CLSF": "종류",
         "CONST": "상수", "RATI_1_VOTG": "1차 정격전압", "RATI_2_VOTG": "2차 정격전압", "RATI_CAPA": "정격용량", "FULL_LOAD_EFFIC": "전부하 효율",
         "PROP_OUTPUT_PWR": "정격출력", "R_ACON_CAPA": "정격 냉방능력", "R_HETG_CAPA": "정격 난방능력", "O_C_RGN_HETG_CAPA": "한랭지 난방능력",
         "SMART_OP": "스마트 운전", "MONTH_PWR": "월간 소비전력량", "ONEHOUR_PWR": "1시간 소비전력량", "YEAR_PWR": "연간 소비전력량",
         "COLD_CAPA_SUN": "냉수 용량(순간)", "WARM_CAPA_SUN": "온수 용량(순간)",
         "TEC_MSR_CONS_PWR": "연간 총 에너지소비량(TEC, kWh)", "SAVE_TIME": "절전 진입 시간(분)", "SAVE_CONS_PWR_MSR": "절전모드 소비전력(W)",
         "SAVE_CONS_PWR": "절전모드 소비전력(W)", "ON_CONS_MST_PWR": "켜짐 소비전력(W)", "OFF_CONS_PWR": "꺼짐 소비전력(W)", "INCH_SIZE": "화면 크기(인치)",
         "HPRO_YN_NM": "국산·수입", "MANUFAC_MAN_TERM": "제조사", "TEST_ORG_TERM": "시험기관", "APP_NO": "신고번호", "OLDX_MODEL_TERM": "기존 모델"}
# 산업용 품목은 모델별 페이지 없이 목록만 만든다
LIST_ONLY = {"변압기", "삼상유도전동기", "멀티전기히트펌프시스템"}

def v(r, k):
    s = str(r.get(k, "")).strip()
    return "" if s in ("", "NULL", "null", "None", "-") or s.startswith("0(") and "원" in s else s
def day(s): return s[:10].replace("-", ".") if s else "-"
def grade(g): return "%s등급" % g if g in ("1", "2", "3", "4", "5") else ("기준 미달" if "불만족" in g else ("최저기준 충족" if "최저" in g else (g or "-")))
def gkey(g): return int(g) if g in ("1", "2", "3", "4", "5") else 9
def number(s):
    m = re.search(r"[\d,]+(?:\.\d+)?", s or "")
    return float(m.group(0).replace(",", "")) if m else None
def alink(u, t): return '<a href="%s">%s</a>' % (u, esc(t))

CATS = {}
for cat, rows in RAW.items():
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: v(r, "SHIP_PRARG_DD"), reverse=True):
        m, e = v(r, "MODEL_TERM"), v(r, "ENTE_TERM")
        if not m or not e or (m, e) in seen: continue
        seen.add((m, e)); out.append(r)
    if out: CATS[cat] = out
cslug = Slugger()
CSL = {c: cslug(c) for c in CATS}
BYCO = collections.defaultdict(list)          # 업체 → [(품목, 기록)]
for c, rows in CATS.items():
    for r in rows: BYCO[v(r, "ENTE_TERM")].append((c, r))
ms, cos = Slugger(), Slugger()
MSL = {}
for c, rows in CATS.items():
    if c in LIST_ONLY: continue
    for r in sorted(rows, key=lambda r: (v(r, "SHIP_PRARG_DD"), v(r, "APP_NO"))):
        MSL[id(r)] = ms("%s %s" % (v(r, "MODEL_TERM"), v(r, "APP_NO")), 60)
COSL = {c: cos(c) for c in sorted(BYCO)}
def capath(c): return "/category/%s/" % CSL[c]
def copath(c): return "/company/%s/" % COSL[c]
def mpath(r): return "/model/%s/" % MSL[id(r)]
def mcell(r): return alink(mpath(r), v(r, "MODEL_TERM")) if id(r) in MSL else esc(v(r, "MODEL_TERM"))

STAT = {c: collections.Counter(v(r, "GRADE") for r in rows) for c, rows in CATS.items()}

def grade_table(c):
    total = len(CATS[c])
    return table(["등급", "모델 수", "비율"], [[grade(g), num(n), "%.1f%%" % (n * 100 / total)] for g, n in sorted(STAT[c].items(), key=lambda x: (gkey(x[0]), x[0]))], (1, 2))

def sleepw(r): return number(v(r, "SAVE_CONS_PWR") or v(r, "SAVE_CONS_PWR_MSR"))
def watt(x): return "-" if x is None else "%gW" % x
def standby_cols(c): return ["모델명", "업체", "절전모드 소비전력", "화면 크기" if c == "모니터" else "연간 에너지소비량(kWh)"]
def standby_row(c, r):
    return [mcell(r), alink(copath(v(r, "ENTE_TERM")), v(r, "ENTE_TERM")), watt(sleepw(r)), esc(v(r, "INCH_SIZE" if c == "모니터" else "TEC_MSR_CONS_PWR")) or "-"]
_SW = {}
def sleep_stat(c):
    if c not in _SW: _SW[c] = sorted(x for x in (sleepw(r) for r in CATS[c]) if x is not None)
    return _SW[c]

def page_standby(c, r, idx, rows):
    m, e = v(r, "MODEL_TERM"), v(r, "ENTE_TERM")
    w, al = sleepw(r), sleep_stat(c)
    body = head("%s — %s 대기전력" % (esc(m), esc(c)), "%s · 절전모드 %s" % (esc(e), watt(w)))
    intro = "<b>%s</b>의 %s <b>%s</b>은(는) 대기전력저감 프로그램에 신고된 제품입니다(판정: %s)." % (esc(e), esc(c), esc(m), grade(v(r, "GRADE")))
    if w is not None and al:
        med = al[len(al) // 2]
        lower = sum(1 for x in al if x < w) * 100 / len(al)
        intro += " 절전모드 소비전력은 <b>%s</b>로, 같은 품목 %s개의 중간값 %s%s입니다." % (
            watt(w), num(len(al)), watt(med), "보다 낮은 편" if w < med else ("보다 높은 편" if w > med else " 수준"))
        if lower >= 1: intro += " 이보다 적게 쓰는 모델은 %.0f%%입니다." % lower
    size = v(r, "INCH_SIZE")
    if size:
        peers = sorted(x for x in (number(v(y, "ON_CONS_MST_PWR")) for y in rows if v(y, "INCH_SIZE") == size) if x is not None)
        on = number(v(r, "ON_CONS_MST_PWR"))
        if on is not None and len(peers) > 4: intro += " 화면을 켰을 때는 %s를 쓰며, 같은 %s인치 %s개의 중간값은 %s입니다." % (watt(on), esc(size), num(len(peers)), watt(peers[len(peers) // 2]))
    body += lead(intro) + ad()
    info = [["모델명", esc(m)], ["업체", alink(copath(e), e)], ["품목", alink(capath(c), c)], ["판정", grade(v(r, "GRADE"))]]
    info += [[n, esc(v(r, k))] for k, n in LABEL.items() if v(r, k) and k != "MACH_TERM"]
    body += h2("📋 신고 정보") + table(["항목", "내용"], info)
    if w is not None:
        kwh = w * 24 * 365 / 1000
        body += h2("💡 절전모드로 1년 내내 둘 때") + lead("절전모드 %s로 하루 24시간, 1년을 두면 약 <b>%.1f kWh</b>, kWh당 %d원으로 단순 계산해 약 <b>%s원</b>입니다. 사용하지 않을 때 플러그를 뽑으면 이 전력도 아낄 수 있습니다." % (watt(w), kwh, WON, num(int(kwh * WON))))
    same = [x for cc, x in BYCO[e] if cc == c and x is not r][:10]
    if same: body += h2("🏭 %s의 다른 %s" % (esc(e), esc(c))) + table(standby_cols(c), [standby_row(c, x) for x in same])
    near = [rows[(idx + k) % len(rows)] for k in range(1, min(9, len(rows)))]
    body += h2("🔁 다른 %s" % esc(c)) + table(standby_cols(c), [standby_row(c, x) for x in near])
    body += note()
    p = mpath(r)
    page(p, "%s %s 대기전력 %s — %s" % (m, c, watt(w), e), "%s %s %s의 절전모드 소비전력 %s, 대기전력저감 판정." % (e, c, m, watt(w)), body,
         crumbs=[("홈", "/"), (c, capath(c)), (m, p)], prio="0.4")

def page_model(c, r, idx, rows):
    if c in STANDBY: return page_standby(c, r, idx, rows)
    m, e, g = v(r, "MODEL_TERM"), v(r, "ENTE_TERM"), v(r, "GRADE")
    body = head("%s — %s %s" % (esc(m), esc(c), kind(c)), "%s · %s" % (esc(e), grade(g)))
    intro = "<b>%s</b>의 %s <b>%s</b>의 %s은 <b>%s</b>입니다. 같은 품목의 신고 모델 %s개 중 " % (esc(e), esc(c), esc(m), "대기전력저감 기준 판정" if c in STANDBY else "에너지소비효율", grade(g), num(len(rows)))
    if gkey(g) < 9:
        better = sum(n for x, n in STAT[c].items() if gkey(x) <= gkey(g))
        intro += "%s 이상(같거나 더 좋은 등급)은 %.0f%%입니다." % (grade(g), better * 100 / len(rows))
    else:
        intro += "%.0f%%가 같은 ‘%s’ 표시입니다." % (STAT[c][g] * 100 / len(rows), grade(g))
    if v(r, "SHIP_PRARG_DD"): intro += " 출시(예정)일은 %s입니다." % day(v(r, "SHIP_PRARG_DD"))
    body += lead(intro) + ad()
    info = [["모델명", esc(m)], ["업체", alink(copath(e), e)], ["품목", alink(capath(c), c)], ["등급", grade(g)]]
    info += [[n, esc(v(r, k))] for k, n in LABEL.items() if v(r, k) and k != "MACH_TERM"]
    body += h2("📋 신고 정보") + table(["항목", "내용"], info)
    kwh = number(v(r, "MONTH_CONS_PWR") or v(r, "MONTH_PWR"))
    if kwh:
        body += h2("💡 전기요금 어림") + lead("월간 소비전력량 %.1f kWh를 kWh당 %d원으로 단순 계산하면 한 달 약 <b>%s원</b>, 1년 약 <b>%s원</b>입니다. 실제 요금은 누진 구간과 계약 종류에 따라 달라집니다." %
                                        (kwh, WON, num(int(kwh * WON)), num(int(kwh * WON * 12))))
    same = [x for cc, x in BYCO[e] if cc == c and x is not r]
    same.sort(key=lambda x: gkey(v(x, "GRADE")))
    if same:
        body += h2("🏭 %s의 다른 %s" % (esc(e), esc(c))) + table(["모델명", "등급", "출시(예정)일"], [[mcell(x), grade(v(x, "GRADE")), day(v(x, "SHIP_PRARG_DD"))] for x in same[:10]])
    near = [rows[(idx + k) % len(rows)] for k in range(1, min(9, len(rows)))]
    body += h2("🔁 비슷한 시기의 %s" % esc(c)) + table(["모델명", "업체", "등급"], [[mcell(x), alink(copath(v(x, "ENTE_TERM")), v(x, "ENTE_TERM")), grade(v(x, "GRADE"))] for x in near])
    body += note()
    p = mpath(r)
    page(p, "%s %s %s %s — %s" % (m, c, kind(c), grade(g), e), "%s %s %s의 %s %s, 소비전력 등 신고 정보." % (e, c, m, kind(c), grade(g)), body,
         crumbs=[("홈", "/"), (c, capath(c)), (m, p)], prio="0.4")

def pages_category(c):
    rows = sorted(CATS[c], key=lambda r: (gkey(v(r, "GRADE")), [-ord(ch) for ch in v(r, "SHIP_PRARG_DD")]))
    if c in STANDBY: rows = sorted(CATS[c], key=lambda r: (999 if sleepw(r) is None else sleepw(r), v(r, "MODEL_TERM")))
    top = collections.Counter(v(r, "ENTE_TERM") for r in rows).most_common(12)
    def render(part, i, tot, nav, path):
        body = head("%s %s %s개 모델" % (esc(c), "대기전력 신고" if c in STANDBY else "에너지소비효율 등급", num(len(rows))), "절전모드 소비전력이 낮은 순" if c in STANDBY else "등급이 좋은 순")
        if i == 1:
            body += lead("한국에너지공단에 신고된 <b>%s</b> %s개 모델의 등급 분포와 목록입니다." % (esc(c), num(len(rows)))) + \
                ("" if c in STANDBY else h2("📊 등급 분포") + grade_table(c)) + h2("🏭 모델이 많은 업체") + chips([("%s %d" % (n, m), copath(n)) for n, m in top])
        if c in STANDBY: body += ad() + table(standby_cols(c), [standby_row(c, r) for r in part]) + nav + note()
        else: body += ad() + table(["모델명", "업체", "등급", "출시(예정)일"], [[mcell(r), alink(copath(v(r, "ENTE_TERM")), v(r, "ENTE_TERM")), grade(v(r, "GRADE")), day(v(r, "SHIP_PRARG_DD"))] for r in part]) + nav + note()
        page(path, ("%s 대기전력 신고 모델 목록%s" if c in STANDBY else "%s 1등급 모델 — 에너지효율 등급 목록%s") % (c, "" if i == 1 else " (%d쪽)" % i), "%s %s개 모델의 %s, 업체." % (c, num(len(rows)), "대기전력" if c in STANDBY else "에너지소비효율 등급"), body,
             crumbs=[("홈", "/"), (c, capath(c))], prio="0.7" if i == 1 else "0.4", coupang=i == 1)
    paged(capath(c), rows, 200, render)

def pages_company(e):
    lst = BYCO[e]
    cnt = collections.Counter(c for c, _ in lst)
    text = ", ".join("%s %d개" % x for x in cnt.most_common(4))
    def render(part, i, tot, nav, path):
        body = head("%s 에너지효율 신고 모델 %s개" % (esc(e), num(len(lst))), "업체별 목록")
        if i == 1:
            body += lead("<b>%s</b>이(가) 신고한 에너지소비효율 대상 모델은 %s개입니다. %s 등이 있습니다." % (esc(e), num(len(lst)), esc(text))) + chips([("%s %d" % (c, n), capath(c)) for c, n in cnt.most_common()])
        body += ad() + table(["품목", "모델명", "등급", "출시(예정)일"], [[alink(capath(c), c), mcell(r), grade(v(r, "GRADE")), day(v(r, "SHIP_PRARG_DD"))] for c, r in part]) + nav + note()
        page(path, "%s 제품 에너지효율 등급 %s개%s" % (e, num(len(lst)), "" if i == 1 else " (%d쪽)" % i), "%s의 에너지소비효율 신고 모델 %s개(%s)." % (e, num(len(lst)), text), body,
             crumbs=[("홈", "/"), ("업체별", "/company/"), (e, copath(e))], prio="0.4")
    paged(copath(e), lst, 200, render)

# ── 타이어 ──
def tv(r, k):
    s = str(r.get(k, "")).strip()
    return "" if s in ("NULL", "null", "None") else s
TUNI = {}
for r in TIRE:
    k = (tv(r, "PROD_NM"), tv(r, "MODEL_PATT_TERM"), tv(r, "TIRE_SPEC"), tv(r, "ENTE_NM"), tv(r, "RTAT_REGIS_GRD"), tv(r, "WET_FURA_EXEMP_POWER_GRD"))
    if k[0] and k[2]: TUNI[k] = r
TKEYS = sorted(TUNI)
def size_of(spec):
    m = re.search(r"(\d{2,3})\s*/\s*(\d{2})?\s*[A-Z]*R\s*(\d{2}(?:\.\d)?)", spec.upper())
    if m: return "%s/%sR%s" % (m.group(1), m.group(2), m.group(3)) if m.group(2) else "%sR%s" % (m.group(1), m.group(3))
    return spec.split()[0]
SIZE = collections.defaultdict(list); PATT = collections.defaultdict(list)
for k in TKEYS:
    SIZE[size_of(k[2])].append(k); PATT[(k[0], k[1])].append(k)
ss, ps = Slugger(), Slugger()
SSL = {s: ss(s) for s in sorted(SIZE)}
PSL = {p: ps("%s %s" % p, 60) for p in sorted(PATT)}
def szpath(s): return "/tire/size/%s/" % SSL[s]
def ptpath(p): return "/tire/model/%s/" % PSL[p]

def tire_rows(keys, mode):
    out = []
    for k in keys:
        brand = alink(ptpath((k[0], k[1])), "%s %s" % (k[0], k[1]))
        first = [brand] if mode == "size" else [alink(szpath(size_of(k[2])), size_of(k[2]))]
        out.append(first + [esc(k[2]), "%s등급" % k[4] if k[4] else "-", "%s등급" % k[5] if k[5] else "-"])
    return out

TNOTE = "회전저항 등급은 연비에, 젖은 노면 제동력 등급은 빗길 안전에 관한 지표이며 1등급이 가장 좋습니다."

def tire_pages():
    for s, keys in SIZE.items():
        keys = sorted(keys, key=lambda k: (k[4] or "9", k[5] or "9", k[0]))
        best = sum(k[4] == "1" or k[5] == "1" for k in keys)
        def render(part, i, tot, nav, path, s=s, keys=keys, best=best):
            body = head("%s 타이어 %s종 — 효율등급 비교" % (esc(s), num(len(keys))), "회전저항·젖은 노면 제동력")
            if i == 1: body += lead("<b>%s</b> 규격으로 신고된 타이어 %s종입니다. 회전저항 또는 제동력 1등급이 있는 제품은 %s종입니다. %s" % (esc(s), num(len(keys)), num(best), TNOTE))
            body += ad() + table(["제품", "규격", "회전저항", "젖은 노면"], tire_rows(part, "size")) + nav + note()
            page(path, "%s 타이어 효율등급 비교 %s종%s" % (s, num(len(keys)), "" if i == 1 else " (%d쪽)" % i), "%s 타이어 %s종의 회전저항 등급과 젖은 노면 제동력 등급." % (s, num(len(keys))), body,
                 crumbs=[("홈", "/"), ("타이어", "/tire/"), (s, szpath(s))], prio="0.6")
        paged(szpath(s), keys, 200, render)
    for p, keys in PATT.items():
        keys = sorted(keys, key=lambda k: (size_of(k[2]), k[2]))
        sizes = list(dict.fromkeys(size_of(k[2]) for k in keys))
        kind = TUNI[keys[0]].get("TIRE_KIND", "")
        def render(part, i, tot, nav, path, p=p, keys=keys, sizes=sizes, kind=kind):
            body = head("%s %s 타이어 효율등급" % (esc(p[0]), esc(p[1])), "%s · %s" % (esc(keys[0][3]), esc(kind)))
            if i == 1:
                body += lead("<b>%s %s</b>은(는) %s가 신고한 %s 타이어로, 규격 %s가지가 등록돼 있습니다. %s" % (esc(p[0]), esc(p[1]), esc(keys[0][3]), esc(kind), num(len(sizes)), TNOTE))
                body += chips([(s, szpath(s)) for s in sizes[:30]])
            body += ad() + table(["규격", "상세 규격", "회전저항", "젖은 노면"], tire_rows(part, "model")) + nav + note()
            page(path, "%s %s 타이어 연비·제동력 등급%s" % (p[0], p[1], "" if i == 1 else " (%d쪽)" % i), "%s %s 타이어의 규격별 회전저항 등급과 젖은 노면 제동력 등급(%s개 규격)." % (p[0], p[1], len(sizes)), body,
                 crumbs=[("홈", "/"), ("타이어", "/tire/"), ("%s %s" % p, ptpath(p))], prio="0.5")
        paged(ptpath(p), keys, 200, render)
    sizes = sorted(SIZE, key=lambda s: -len(SIZE[s]))
    brands = collections.defaultdict(list)
    for p in PATT: brands[p[0]].append(p)
    body = head("타이어 효율등급 — 규격 %s개" % num(len(sizes)), "회전저항·젖은 노면 제동력") + lead(TNOTE) + search_box("규격·제품명 검색 (예: 205/55R16)") + ad() + \
        h2("📏 규격별") + chips([("%s (%d)" % (s, len(SIZE[s])), szpath(s)) for s in sizes]) + h2("🏷️ 브랜드·패턴별") + \
        "".join("<h3>%s</h3>%s" % (esc(b), chips([(p[1] or p[0], ptpath(p)) for p in sorted(ps_)])) for b, ps_ in sorted(brands.items(), key=lambda x: -len(x[1]))) + note()
    page("/tire/", "타이어 효율등급 조회 — 규격별 연비·빗길 제동력 비교", "타이어 규격 %s개의 회전저항 등급과 젖은 노면 제동력 등급." % num(len(sizes)), body,
         crumbs=[("홈", "/"), ("타이어", "/tire/")], prio="0.9", coupang=True)

GUIDE = [("에너지소비효율 등급이란?", "가전제품 등의 에너지 효율을 1등급부터 5등급까지 표시하는 제도입니다. 1등급에 가까울수록 같은 일을 하면서 전기를 덜 씁니다. 일부 품목은 등급 대신 최저소비효율기준 충족 여부만 표시합니다."),
         ("등급이 같으면 전기요금도 같나요?", "아닙니다. 용량이 크면 등급이 좋아도 전기를 더 쓸 수 있습니다. 월간 소비전력량을 함께 비교하세요."),
         ("타이어 등급", "타이어는 회전저항(연비)과 젖은 노면 제동력(안전) 두 가지를 1~5등급으로 표시합니다."),
         ("등급 기준은 바뀌나요?", "품목별 기준은 주기적으로 강화됩니다. 같은 제품도 신고 시점에 따라 등급 의미가 다를 수 있으니 출시일을 함께 확인하세요.")]

def guide():
    body = head("에너지소비효율 등급 보는 법") + ad() + "".join(h2(t) + lead(d) for t, d in GUIDE) + note()
    page("/guide/", "에너지소비효율 등급 1등급~5등급 의미와 전기요금 비교", "에너지효율 등급의 뜻, 소비전력량 비교, 타이어 등급.", body,
         faq=[(t, d) for t, d in GUIDE[:3]], crumbs=[("홈", "/"), ("안내", "/guide/")], prio="0.7")

def company_hub():
    cos_ = sorted(BYCO, key=lambda c: (-len(BYCO[c]), c))
    def rc(part, i, tot, nav, path):
        body = head("에너지효율 신고 업체 %s곳" % num(len(cos_)), "모델이 많은 순") + search_box("업체명·모델명 검색") + ad() + \
            table(["업체", "모델 수"], [[alink(copath(c), c), num(len(BYCO[c]))] for c in part], (1,)) + nav + note()
        page(path, "에너지효율 신고 업체 목록%s" % ("" if i == 1 else " (%d쪽)" % i), "에너지소비효율 신고 업체 %s곳." % num(len(cos_)), body,
             crumbs=[("홈", "/"), ("업체별", "/company/")], prio="0.6")
    paged("/company/", cos_, 300, rc)

def home():
    total = sum(map(len, CATS.values()))
    cards = "".join('<a class="card" href="%s"><b>%s</b><span>%s개</span></a>' % (capath(c), esc(c), num(len(r))) for c, r in sorted(CATS.items(), key=lambda x: -len(x[1])))
    body = ('<div class="hero"><h1>%s 에너지효율 등급 조회 — 가전 %s개 모델·타이어</h1><p>모델명으로 에너지소비효율 등급과 소비전력을 확인하세요.</p></div>' % (EMOJI, num(total))) + \
        search_box("모델명·업체명 검색") + ad() + '<div class="card-grid"><a class="card" href="/tire/"><b>🛞 타이어</b><span>규격 %s개</span></a>%s</div>' % (num(len(SIZE)), cards) + \
        lead("한국에너지공단의 에너지소비효율 등급 신고 자료를 정리했습니다(%s 수집)." % ASOF) + note()
    page("/", "우아에너지 — 에너지소비효율 등급 모델명 조회", "가전제품 %s개 모델과 타이어의 에너지소비효율 등급, 소비전력, 업체를 검색하세요." % num(total), body,
         faq=[(t, d) for t, d in GUIDE[:2]], prio="1.0", coupang=True)

def main():
    t0 = time.time()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    home(); guide(); company_hub(); tire_pages()
    index = []
    for c, rows in CATS.items():
        pages_category(c)
        if c in LIST_ONLY: continue
        ordered = sorted(rows, key=lambda r: v(r, "SHIP_PRARG_DD"), reverse=True)
        for i, r in enumerate(ordered):
            page_model(c, r, i, ordered)
            index.append([v(r, "MODEL_TERM"), "%s · %s" % (c, grade(v(r, "GRADE"))), mpath(r)])
        print(c, len(rows), round(time.time() - t0), "s", flush=True)
    for e in BYCO: pages_company(e)
    index += [[e, "업체 · 모델 %d" % len(x), copath(e)] for e, x in BYCO.items()]
    index += [[s, "타이어 규격 · %d종" % len(k), szpath(s)] for s, k in SIZE.items()] + [["%s %s" % p, "타이어", ptpath(p)] for p in PATT]
    static_files(index, h2("📚 출처") + lead("한국에너지공단 ‘에너지소비효율 등급 제품 정보’(공공데이터포털 15100647)와 ‘타이어 에너지소비효율 등급’(15101181), ‘대기전력저감 프로그램 신고제품’(15118834)을 %s에 수집했습니다. 사업자등록번호는 싣지 않습니다." % ASOF) +
                 h2("🧭 정리 방법") + lead("같은 업체의 같은 모델은 가장 최근 신고 한 건으로 정리했습니다. 산업용 품목(변압기·전동기 등)은 목록으로만 제공합니다.") +
                 h2("⚠️ 한계") + lead(DISCLAIMER))
    write_sitemaps()
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")
    verify()

if __name__ == "__main__":
    main()
