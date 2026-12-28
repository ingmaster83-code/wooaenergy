# 우아에너지 (wooaenergy.wooahouse.com)
한국에너지공단 에너지소비효율 등급(data.go.kr 15100647)·타이어 효율등급(15101181) 정적 사이트.
- 수집 `python scripts/fetch.py`, `python scripts/fetch_tire.py` (DATA_GO_KR_API_KEY) → `data/*.json.gz` (커밋)
- 생성 `python scripts/build_site.py` → `_site/` · 배포: 푸시 시 Actions (시크릿 불필요)
