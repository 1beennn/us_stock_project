# 해외주식 단기매매 의사결정 지원 시스템

미국 주식 시장의 단기매매 후보 종목을 선별하고, 기술적 지표·뉴스·거래량·변동성·리스크 기준을 바탕으로 조건부 진입가, 손절가, 익절가, 추가 진입 가능 여부, 리스크 경고를 정리하는 Python 기반 MVP 프로젝트입니다.

이 시스템은 자동매매 시스템이 아닙니다. 실제 주문 실행, 브로커 주문 API 연결, 매수·매도 자동 실행 기능은 포함되어 있지 않습니다.

## 1. 프로젝트 개요

프로젝트명: `US Stock Short-Term Trading Decision Support System`

한국어명: `해외주식 단기매매 의사결정 지원 시스템`

목표는 미국 주식 단기매매에 필요한 후보 종목과 리스크 정보를 자동으로 정리해 사용자의 최종 판단을 돕는 것입니다. 출력 결과는 투자 권유가 아니라 데이터 기반 참고 자료입니다.

## 2. 개발 배경

미국 주식 단기매매에서는 장전 갭, 거래대금, 상대 거래량, 뉴스 재료, 스프레드, VWAP 유지 여부, 손절폭, 손익비 같은 요소를 빠르게 함께 확인해야 합니다.

수동으로 여러 데이터를 확인하면 판단이 느려지고 리스크 조건을 놓치기 쉽습니다. 이 프로젝트는 그런 반복 확인 과정을 Python 파이프라인으로 정리해 후보 종목과 리스크를 한눈에 볼 수 있게 만드는 것을 목표로 합니다.

## 3. 시스템 목적

- 단기매매 후보 종목 필터링
- 후보 종목의 단기매매 적합도 점수화
- 조건부 진입 후보가 제시
- 손절가와 익절가 제시
- 추가 진입 가능 여부 판단
- 손실 중 물타기 방지
- 리스크 경고 자동 표시
- PDF 리포트와 Streamlit 대시보드 제공
- 매매일지와 백테스트 확장을 위한 구조 마련

## 4. 주요 기능

- 샘플 가격 데이터 자동 생성 및 로드
- 샘플 뉴스 데이터 자동 생성 및 로드
- 샘플 포지션 데이터 자동 생성 및 로드
- SMA, EMA, VWAP, RSI, MACD, Stochastic, ATR, RVOL 계산
- 거래대금, RVOL, 스프레드, 갭, 돌파 조건 기반 후보 필터링
- 100점 만점 규칙 기반 점수화
- 조건부 진입가, 손절가, 1차·2차 익절가 추천
- 손익비 및 포지션 사이징 계산
- 추가 진입 여부와 추가 후 리스크 계산
- CSV 결과 저장 전 이상값 검증
- 한국어 PDF 리포트 생성
- 한국어 Streamlit 대시보드 제공

## 5. 시스템 구조

```text
us_stock_project/
├── data/
│   ├── raw/
│   ├── processed/
│   └── reports/
├── src/
│   ├── data_loader.py
│   ├── market_data_interface.py
│   ├── news_loader.py
│   ├── news_classifier.py
│   ├── model_formulas.py
│   ├── indicators.py
│   ├── universe_manager.py
│   ├── strategy_models.py
│   ├── performance_analyzer.py
│   ├── stock_filter.py
│   ├── scoring_model.py
│   ├── entry_recommender.py
│   ├── exit_recommender.py
│   ├── risk_manager.py
│   ├── add_position_recommender.py
│   ├── position_manager.py
│   ├── output_validator.py
│   ├── report_generator.py
│   └── dashboard.py
├── outputs/
├── tests/
├── main.py
├── requirements.txt
└── README.md
```

## 6. 데이터 흐름

```text
샘플 가격/뉴스/포지션 데이터 로드
→ 기술적 지표 계산
→ 후보 종목 필터링
→ 뉴스 분류 및 재료 점수 집계
→ 후보 종목 점수화
→ 진입가 추천
→ 손절가 및 익절가 추천
→ 전략 모델 비교 평가
→ 리스크 관리 검증
→ 전체 universe 스크리닝
→ 전략 모델별 성과 요약
→ 포지션 및 추가 진입 판단
→ CSV 저장
→ PDF 리포트 생성
→ Streamlit 대시보드 표시
```

## 7. 사용 기술

- Python
- pandas
- numpy
- matplotlib
- reportlab
- streamlit
- pytest
- python-dotenv

초기 MVP는 외부 API를 호출하지 않습니다. 추후 Polygon.io, Finnhub, Alpha Vantage, Yahoo Finance, SEC EDGAR, Nasdaq API와 연결할 수 있도록 인터페이스 구조만 포함합니다.

## 8. 실행 방법

Windows PowerShell 기준:

```powershell
cd C:\Users\admin\Documents\Codex\2026-05-03\python-api-python-1-us-stock\us_stock_project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

macOS 또는 Linux 기준:

```bash
cd us_stock_project
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Streamlit 대시보드 실행:

```bash
streamlit run src/dashboard.py
```

테스트 실행:

```bash
pytest
```

## 9. 결과 파일 설명

`python main.py` 실행 후 다음 파일이 생성됩니다.

- `data/raw/sample_prices.csv`: 샘플 가격 데이터
- `data/raw/sample_news.csv`: 샘플 뉴스 데이터
- `data/raw/sample_positions.csv`: 샘플 보유 포지션 데이터
- `data/processed/candidate_stocks.csv`: 기본 필터 통과 후보
- `data/processed/all_screened_stocks.csv`: 전체 분석 universe의 필터 통과 여부와 제외 사유
- `data/processed/scored_candidates.csv`: 점수화와 진입·손절·익절·리스크 검증 결과
- `data/processed/position_recommendations.csv`: 보유 포지션과 추가 진입 판단 결과
- `data/processed/model_performance_summary.csv`: 전략 모델별 샘플 성과 지표 요약
- `data/reports/daily_market_report.pdf`: 한국어 PDF 리포트
- `outputs/reports/daily_market_report.pdf`: PDF 리포트 복사본

CSV 컬럼 설명은 `docs/columns_ko.md`에서 확인할 수 있습니다.

## 10. 추천 로직 설명

후보 종목은 다음 요소를 기반으로 점수화합니다.

- 유동성 점수
- RVOL 점수
- 가격 구조 점수
- 추세 점수
- 모멘텀 점수
- 캔들 및 가격 행동 점수
- 뉴스 및 재료 점수
- 리스크 점수

등급 기준:

- A: 강한 관심 후보
- B: 관찰 후보
- C: 조건부 후보
- D: 낮은 우선순위

진입 상태:

- `entry_possible`: 진입 가능
- `wait_for_pullback`: 눌림 대기
- `wait_for_breakout`: 돌파 대기
- `avoid`: 제외

## 10-1. 3차-1 수익성 탐색 구조

3차-1 단계에서는 필터 통과 종목만 보는 구조에서 확장해, `sample_prices.csv`에 포함된 전체 종목 universe를 함께 스크리닝합니다. 결과는 `data/processed/all_screened_stocks.csv`에 저장되며, 필터 통과 여부와 제외 사유를 남깁니다.

또한 `src/model_formulas.py`에 수학적 공식화 모듈을 추가했습니다. 포함된 지표는 거래대금, 스프레드 비율, RVOL, VWAP, 손익비, 기대값, Profit Factor, R-multiple, 보수적 Kelly 참고 지표, 변동성 조정 점수입니다.

보수적 Kelly 값은 실제 투자 비중 추천이나 자동 포지션 사이징 용도가 아니라 전략 탐색용 참고 지표입니다. 이 구조는 수익을 보장하는 모델이 아니며, 후보 전략을 데이터 기반으로 비교하고 탐색하기 위한 보조 구조입니다.

## 10-2. 3차-2 전략 모델 비교 구조

3차-2 단계에서는 후보 종목마다 여러 단기매매 전략 모델을 평가하고, 가장 높은 `model_score`를 가진 모델을 `best_model`로 저장합니다. 이 평가는 주문 실행이 아니라 전략 후보를 비교하기 위한 분석 단계입니다.

- Momentum Breakout Model: 현재가가 VWAP 위에 있고 9EMA가 20EMA 위에 있으며, RVOL과 전고점 돌파 또는 신고가 근접 조건을 확인합니다. 긍정 뉴스나 섹터 모멘텀이 있으면 가산합니다.
- Pullback Continuation Model: 강한 상승 이후 VWAP 또는 9EMA 근처 눌림, 거래량 감소, 양봉 전환, RSI 50 재돌파나 MACD 개선을 확인합니다.
- Gap and Hold Model: 프리마켓 갭 +3% 이상 이후 VWAP와 시가권을 유지하는지 확인합니다. 갭 +20% 이상은 과열로 감점합니다.
- Mean Reversion Caution Model: RSI 과매도 탈출과 변동성 반등을 참고하되, VWAP 아래이거나 하락 추세면 위험 경고를 남기는 낮은 우선순위 모델입니다.

모델별 성과 요약은 `data/processed/model_performance_summary.csv`에 저장됩니다. 주요 지표는 거래 수, 승률, 평균 수익률, Profit Factor, expectancy, max drawdown, 평균·중앙값 R-multiple, 연속 손실, Sharpe ratio, Sortino ratio입니다.

- Profit Factor: 총 이익을 총 손실의 절대값으로 나눈 값입니다.
- Expectancy: 거래 1회당 평균 기대 결과를 승률, 평균 이익, 평균 손실로 계산한 값입니다.
- R-multiple: 초기 위험 대비 손익 크기를 나타내는 값입니다.
- Sharpe ratio: 평균 수익률을 수익률 변동성으로 나눈 위험 조정 참고 지표입니다.

샘플 데이터 기반 결과는 구조 검증용이며 실제 수익성을 보장하지 않습니다. 거래 수가 너무 적은 모델은 `insufficient_sample`로 표시합니다.

## 11. 손절·익절 추천 기준

손절가는 다음 후보 중 진입 논리를 가장 잘 반영하는 가격을 우선합니다.

- VWAP 이탈 기준
- 직전 눌림 저점 이탈 기준
- 전고점 돌파 실패 기준
- ATR 기반 손절 기준

익절가는 기본적으로 1R, 2R 구조를 사용합니다.

```text
R = entry_candidate_price - recommended_stop_loss
take_profit_1 = entry_candidate_price + 1R
take_profit_2 = entry_candidate_price + 2R
```

손절가는 진입가보다 낮아야 하며, 익절가는 진입가보다 높아야 합니다. 저장 전 검증 로직이 이 조건을 확인하고 이상값이 있으면 warning 로그를 남깁니다.

## 12. 추가 진입 추천 기준

이 시스템은 손실 중 추가 매수, 즉 물타기를 추천하지 않습니다.

추가 진입은 다음 조건에서만 제한적으로 검토합니다.

- 현재 포지션이 수익 중
- 현재가가 평균단가보다 높음
- 현재가가 VWAP 위에 있음
- 9EMA가 20EMA 위에 있음
- RVOL이 유지 또는 증가
- 추가 진입 후 총 리스크가 허용 손실 범위 이내

상태값:

- `add_position_possible`: 추가 진입 가능
- `small_add_position_only`: 소량 추가 검토
- `no_add_position`: 추가 진입 금지

## 13. 리스크 관리 기준

- 1회 거래 최대 손실은 총자산의 0.5~1% 범위로 제한
- 일일 최대 손실은 총자산의 2~3% 범위로 제한
- 5달러 미만 종목 제외
- 스프레드 0.5% 초과 시 경고
- 프리마켓 갭 상승률 20% 이상 시 과열 경고
- 부정 뉴스, 조사, 회계 이슈, 유상증자 등은 위험 뉴스로 처리
- 손익비 1.5R 미만이면 진입 회피 또는 대기
- `risk_per_share`가 0 이하이거나 비정상 값이면 포지션 수량은 0으로 처리

포지션 사이징:

```text
allowed_loss_amount = account_equity * risk_per_trade_pct
risk_per_share = entry_candidate_price - recommended_stop_loss
position_size = allowed_loss_amount / risk_per_share
```

## 14. 하네스 엔지니어링 / 검증 하네스

검증 하네스는 `python main.py` 실행으로 생성된 CSV/PDF 산출물이 대시보드와 리포트 입력 데이터로 사용하기에 적절한지 확인하는 별도 검증 도구입니다. 하네스는 주문 실행, 자동매매, 브로커 API 호출을 수행하지 않으며 `main.py`에서 자동 실행되지 않습니다.

하네스 엔지니어링의 목적:

- 필수 입력/출력 파일 누락 확인
- 대시보드 입력 데이터로 쓰이는 CSV 컬럼 구조 확인
- 데이터 품질 문제를 `pass`, `warning`, `fail`로 기록
- 추천 로직이 의도한 리스크 원칙을 벗어나는지 확인
- PDF 리포트가 생성되었고 비어 있지 않은지 확인

검증 범위:

- 데이터 품질 검증: CSV 비어 있음, NaN, inf, 가격, 거래량, bid/ask, spread, datetime 중복을 확인합니다.
- 추천 로직 검증: 강한 후보, 스프레드 과도 종목, 손익비 부족 종목이 기대 상태값과 리스크 경고를 갖는지 확인합니다.
- 손익비 및 가격 관계 검증: 손절가가 진입가보다 낮고, 익절가가 진입가보다 높은지 확인합니다.
- 포지션 추가 진입 검증: 손실 중 추가 매수를 금지하고, 수익 중 추가 진입 가능성과 차단 사유를 확인합니다.
- PDF 리포트 검증: `data/reports/daily_market_report.pdf` 존재 여부와 파일 크기를 확인합니다.
- 대시보드 입력 데이터 검증: `scored_candidates.csv`, `all_screened_stocks.csv`, `position_recommendations.csv`, `model_performance_summary.csv`의 필수 컬럼을 확인합니다.

macOS 실행:

```bash
python3 main.py
python3 -m src.validation_harness
```

Windows 실행:

```powershell
python main.py
python -m src.validation_harness
```

결과 파일:

- `data/processed/validation/harness_report.csv`: 각 검증 항목별 결과를 저장합니다. 컬럼은 `check_id`, `category`, `check_name`, `status`, `severity`, `message`, `details`, `created_at`입니다.
- `data/processed/validation/harness_summary.json`: 전체 통과, 경고, 실패 개수를 요약합니다. 데이터 품질과 추천 로직 검증 요약도 함께 저장합니다.

한계점:

- 샘플 데이터와 생성된 CSV/PDF의 구조 검증이 중심이며 실제 시장 체결 품질을 검증하지 않습니다.
- `warning` 또는 `fail`은 투자 판단 신호가 아니라 시스템 산출물의 점검 결과입니다.
- 추천 로직 시나리오는 보수적 원칙을 확인하는 규칙 기반 점검이며 실제 수익성을 보장하지 않습니다.
- 외부 API, 실시간 호가, 주문 체결, 슬리피지, 거래정지 같은 실전 이벤트는 검증하지 않습니다.

검증 하네스는 시스템 오류와 데이터 이상을 줄이기 위한 안정성 검증 도구이며, 투자 수익을 보장하지 않습니다.
모든 투자 판단과 책임은 사용자 본인에게 있습니다.

자세한 안내는 `docs/harness_guide_ko.md`에서 확인할 수 있습니다.

## 15. 자동매매 제외 이유

이 프로젝트는 포트폴리오용 데이터 분석 및 의사결정 보조 시스템입니다.

실제 주문 기능을 넣지 않는 이유는 다음과 같습니다.

- 투자 판단의 최종 책임은 사용자에게 있어야 함
- 단기매매는 실시간 체결 실패, 슬리피지, 급변동 리스크가 큼
- 샘플 데이터 기반 MVP는 실전 체결 품질을 검증할 수 없음
- 브로커 API 연결은 보안, 인증, 주문 오류 처리 책임이 큼
- 본 프로젝트의 목적은 주문 실행이 아니라 후보 종목과 리스크 정리임

## 16. 한계점

- 초기 버전은 샘플 CSV 데이터만 사용합니다.
- 실제 시장 데이터 지연, 체결 실패, 호가 공백을 반영하지 못합니다.
- 뉴스 분류는 규칙 기반이며 문맥 이해가 제한적입니다.
- 백테스트는 단순 구조이며 실제 성과를 보장하지 않습니다.
- 생존자 편향, 종목 편향, 데이터 품질 문제가 남아 있습니다.
- 리스크 경고는 보조 정보이며 최종 판단을 대체하지 않습니다.

## 17. 향후 개선 방향

- Polygon.io, Finnhub, Alpha Vantage, Yahoo Finance 연동
- SEC EDGAR 공시 파싱
- 실시간 프리마켓 및 장중 후보 스캐너
- 섹터 및 테마 강도 모델
- 뉴스 임팩트 점수 고도화
- 워크포워드 백테스트
- Streamlit 차트와 매매일지 분석 강화
- 머신러닝 기반 점수 모델 확장

## 18. 투자 유의사항

본 시스템은 투자 권유 또는 수익 보장 도구가 아닙니다.

모든 투자 판단과 책임은 사용자 본인에게 있습니다. 본 시스템은 데이터 기반 참고 정보를 제공하는 의사결정 보조 도구입니다.

검증 하네스는 시스템 오류와 데이터 이상을 줄이기 위한 안정성 검증 도구이며, 투자 수익을 보장하지 않습니다.

실제 매수·매도 주문은 사용자가 직접 판단해야 하며, 자동매매 기능은 포함되어 있지 않습니다. 단기매매는 변동성, 슬리피지, 유동성 부족, 뉴스 급변, 체결 실패, 장중 급락, 갭 하락, 거래정지 등으로 인해 큰 손실이 발생할 수 있습니다.
