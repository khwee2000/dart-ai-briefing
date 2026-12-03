# DART AI 공시 브리핑

상장사 공시는 하루에 수백에서 수천 건씩 쏟아집니다. 대부분은 임원 지분 변동이나 정기보고서 같은 참고성 공시라서, 개인 투자자가 **자사주 매입, 유상증자, 대규모 수주, 횡령·배임** 같은 핵심 공시를 놓치기 쉽습니다.

이 프로젝트는 매 영업일 장 마감 후 OpenDART에서 KOSPI·KOSDAQ 공시를 모두 수집하고, **규칙 기반 분류로 중요 공시를 골라낸 뒤 Claude로 원문을 요약**해 웹 브리핑으로 배포합니다. 서버 없이 GitHub Actions와 GitHub Pages만으로 운영합니다.

**[라이브 데모 →](https://khwee2000.github.io/dart-ai-briefing/)**

## 주요 기능

- **전수 수집**: OpenDART 공시검색 API로 당일 KOSPI·KOSDAQ 공시를 페이지네이션하며 모두 가져옵니다.
- **2단계 필터링**: 공시명 기반 규칙 분류기(23개 규칙)가 카테고리, 중요도(1~3), 신호를 매기고, 중요도 2 이상만 LLM에 보냅니다. 전체를 LLM에 넣지 않으므로 비용이 예측 가능합니다.
- **AI 요약**: 공시 원문(zip 안의 XML)을 텍스트로 바꿔 Claude에 넘기고, JSON 스키마를 강제한 구조화 출력으로 한 줄 요약, 핵심 bullet, 핵심 수치(금액, 비율, 일정), 신호와 판단 근거를 받습니다.
- **비용 관리**: 실행당 요약 건수 상한(`MAX_SUMMARIES`), 같은 날짜를 다시 돌릴 때 기존 요약 재사용, 정형 작업에 맞춘 낮은 effort 설정.
- **대시보드**: 시장, 신호, 중요도, 유형 필터와 검색, 날짜별 히스토리(최근 60영업일), 다크 모드. 신호 색상은 국내 증시 관례(상승 빨강, 하락 파랑)를 따릅니다.

## 아키텍처

```
GitHub Actions (평일 18:30 KST)
  │
  ├─ pipeline/dart.py       OpenDART list.json → 당일 공시 목록
  ├─ pipeline/classify.py   공시명 규칙 분류 → 카테고리, 중요도, 신호
  ├─ pipeline/summarize.py  document.xml 원문 → Claude 구조화 요약 (중요도 2 이상)
  └─ pipeline/run.py        docs/data/YYYY-MM-DD.json, index.json 생성 후 커밋
  │
GitHub Pages (docs/)        정적 HTML/JS가 JSON을 읽어 렌더링
```

| 단계 | 기술 |
|---|---|
| 수집 | Python 표준 라이브러리 (`urllib`, `zipfile`) |
| 분류 | 규칙 기반, pytest 20개 케이스 |
| 요약 | Anthropic Python SDK, Claude Opus 5.5, Structured Outputs |
| 배포 | GitHub Actions cron → GitHub Pages |
| 화면 | 바닐라 JS, CSS (빌드 도구 없음) |

## 설계에서 고민한 점

**왜 규칙 기반과 LLM을 나눴나?** 공시명은 금감원 서식으로 정해져 있어 규칙만으로도 유형 판별이 정확합니다. 반면 "이 유상증자가 얼마나 큰가", "수주 금액이 매출의 몇 %인가"는 원문을 읽어야 알 수 있습니다. 싸고 결정적인 일은 규칙에, 읽고 해석하는 일은 LLM에 맡겼습니다.

**환각 방지**: 시스템 프롬프트에서 원문에 없는 수치를 쓰지 못하게 하고, 출력 스키마로 형식을 고정하며, 모든 카드에 DART 원문 링크를 붙였습니다. 신호는 "투자 권유가 아닌 공시 유형의 일반적 해석"으로 범위를 제한했습니다.

**원문 길이**: 공시 원문은 수십만 자에 이르기도 합니다. 주요사항보고서는 결정 사항과 금액이 문서 앞쪽 표에 모여 있어 앞 15,000자만 사용합니다. 사업보고서처럼 긴 문서는 중요도 1이라 요약 대상이 아닙니다.

**정정공시**: `[기재정정]` 등은 원공시보다 중요도를 한 단계 낮춰 노이즈를 줄였습니다.

## 실행 방법

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest      # Python 3.10 이상
pytest -q

# 키 없이 실행하면 가상 회사로 만든 샘플 데이터를 생성합니다
python -m pipeline.run

export DART_API_KEY=...        # https://opendart.fss.or.kr 에서 무료 발급
export ANTHROPIC_API_KEY=...   # 없으면 AI 요약 없이 분류만 수행
python -m pipeline.run --date 20261202

cd docs && python -m http.server 8000      # http://localhost:8000
```

## 배포 설정

1. 저장소 **Settings → Secrets and variables → Actions**에 `DART_API_KEY`, `ANTHROPIC_API_KEY`를 등록합니다.
2. (선택) Variables에 `MAX_SUMMARIES`를 넣어 실행당 요약 건수를 조절합니다. 기본값은 15입니다.
3. **Actions → 공시 수집 및 배포 → Run workflow**로 바로 실행하거나, 평일 18:30 자동 실행을 기다립니다.

키가 없으면 샘플 모드로 배포되고, 화면에 "샘플 데이터" 배지가 표시됩니다.

## 앞으로 할 일

- [ ] 종목별 공시 이후 주가 반응(D+1, D+5 수익률)을 붙여 신호 정확도 검증
- [ ] 관심 종목 등록과 텔레그램/이메일 알림
- [ ] 정정공시를 원공시와 묶어 변경 전후 비교
- [ ] 요약 품질 평가셋 구축 (수치 추출 정확도)

## 고지

데이터 출처는 금융감독원 OpenDART입니다. 이 서비스의 분류와 요약은 정보 제공용이며 투자 권유가 아닙니다. AI 요약은 틀릴 수 있으니 반드시 원문을 확인하세요.
