# CSV 컬럼 설명

이 문서는 프로젝트에서 생성하거나 사용하는 CSV 파일의 컬럼 의미를 한국어로 정리한 문서입니다. 실제 CSV 컬럼명은 코드 확장성과 API 연동 가능성을 위해 영어로 유지합니다.

## data/raw/sample_prices.csv

| 컬럼명 | 설명 |
|---|---|
| symbol | 종목 티커 |
| datetime | 가격 데이터 기준 시각 |
| open | 시가 |
| high | 고가 |
| low | 저가 |
| close | 종가 또는 현재가 기준 가격 |
| volume | 거래량 |
| pre_market_volume | 프리마켓 거래량 |
| pre_market_gap_pct | 프리마켓 갭 상승률 |
| bid | 매수호가 |
| ask | 매도호가 |
| sector | 섹터 |

## data/raw/sample_news.csv

| 컬럼명 | 설명 |
|---|---|
| datetime | 뉴스 발생 또는 수집 시각 |
| symbol | 관련 종목 티커 |
| headline | 뉴스 제목 |
| source | 뉴스 출처 |
| url | 뉴스 URL |
| category | 뉴스 카테고리 |
| sentiment | 뉴스 감성: positive, neutral, negative |

## data/raw/sample_positions.csv

| 컬럼명 | 설명 |
|---|---|
| symbol | 보유 종목 티커 |
| entry_price | 기존 진입가 또는 평균단가 |
| current_price | 현재가 |
| quantity | 보유 수량 |
| stop_loss | 현재 손절가 |
| take_profit_1 | 1차 익절가 |
| take_profit_2 | 2차 익절가 |
| entry_time | 진입 시각 |
| position_status | 포지션 상태 |

## data/processed/candidate_stocks.csv

| 컬럼명 | 설명 |
|---|---|
| symbol | 후보 종목 티커 |
| datetime | 후보 판단 기준 시각 |
| sector | 섹터 |
| close | 현재가 |
| volume | 거래량 |
| dollar_volume | 거래대금 |
| relative_volume | 상대 거래량 |
| spread_pct | 매수·매도 호가 스프레드 비율 |
| pre_market_gap_pct | 프리마켓 갭 상승률 |
| high_breakout | 전고점 돌파 여부 |
| filter_passed | 기본 필터 통과 여부 |
| filter_reason | 필터 통과 또는 제외 사유 |

## data/processed/scored_candidates.csv

| 컬럼명 | 설명 |
|---|---|
| score | 단기매매 적합도 점수 |
| total_score | 단기매매 적합도 총점 |
| grade | 추천 등급 |
| liquidity_score | 유동성 점수 |
| rvol_score | 상대 거래량 점수 |
| price_structure_score | 가격 구조 점수 |
| trend_score | 추세 점수 |
| momentum_score | 모멘텀 점수 |
| price_action_score | 캔들 및 가격 행동 점수 |
| news_score | 뉴스 및 재료 점수 |
| risk_score | 리스크 점수 |
| score_reason | 점수 산정 주요 근거 |
| entry_candidate_price | 조건부 진입 후보가 |
| entry_reason | 진입 후보가 산정 이유 |
| entry_signal_strength | 진입 신호 강도 |
| entry_status | 진입 상태 |
| expected_risk_reward | 예상 손익비 |
| recommended_stop_loss | 추천 손절가 |
| stop_loss_reason | 손절가 산정 이유 |
| risk_per_share | 주당 손실 가능 금액 |
| stop_loss_pct | 손절폭 비율 |
| take_profit_1 | 1차 익절가 |
| take_profit_2 | 2차 익절가 |
| resistance_take_profit | 저항대 참고 익절가 |
| take_profit_reason | 익절가 산정 이유 |
| risk_reward_ratio | 손익비 |
| exit_plan_summary | 청산 계획 요약 |
| position_size | 리스크 기준 권장 포지션 수량 |
| max_position_value | 최대 포지션 금액 |
| risk_warning | 리스크 경고 |
| overheat_warning | 과열 경고 여부 |
| trade_allowed | 리스크 기준 거래 검토 가능 여부 |
| positive_news_count | 긍정 뉴스 개수 |
| negative_news_count | 부정 뉴스 개수 |
| risk_news_count | 위험 뉴스 개수 |
| news_material_score | 뉴스 재료 점수 |
| main_news_headline | 주요 뉴스 제목 |
| risk_news_headline | 위험 뉴스 제목 |

## entry_status 값 설명

| 값 | 한국어 표시 |
|---|---|
| entry_possible | 진입 가능 |
| wait_for_pullback | 눌림 대기 |
| wait_for_breakout | 돌파 대기 |
| avoid | 제외 |

## grade 값 설명

| 값 | 한국어 표시 |
|---|---|
| A | 강한 관심 후보 |
| B | 관찰 후보 |
| C | 조건부 후보 |
| D | 낮은 우선순위 |

## data/processed/position_recommendations.csv

| 컬럼명 | 설명 |
|---|---|
| symbol | 보유 종목 티커 |
| entry_price | 기존 진입가 또는 평균단가 |
| current_price | 현재가 |
| quantity | 보유 수량 |
| unrealized_return_pct | 미실현 수익률 |
| first_take_profit_reached | 1차 익절가 도달 여부 |
| breakeven_stop_recommended | 본절 스탑 권고 여부 |
| exit_warning | 청산 경고 |
| position_status_recommendation | 포지션 상태 권고 |
| add_position_score | 추가 진입 점수 |
| add_position_status | 추가 진입 판단 |
| recommended_add_size_pct | 권장 추가 진입 비중 |
| add_position_reason | 추가 진입 판단 이유 |
| new_average_price_estimate | 추가 진입 후 예상 평균단가 |
| risk_after_add_position | 추가 진입 후 예상 리스크 |

## add_position_status 값 설명

| 값 | 한국어 표시 |
|---|---|
| add_position_possible | 추가 진입 가능 |
| small_add_position_only | 소량 추가 검토 |
| no_add_position | 추가 진입 금지 |

