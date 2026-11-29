# -*- coding: utf-8 -*-
"""연말정산 카드 소득공제 계산 로직 검증 (조세특례제한법 제126조의2, 2026년 사용분)

실행: python3 test_calc.py
같은 기대값을 브라우저에서 실제 페이지의 compute()로도 대조한다.
"""
W = {"만원": 10000}


def limits(salary, children):
    """기본한도/추가한도 (원). 7천만원 이하 300·350·400만, 초과 250·275·300만"""
    low = salary <= 70_000_000
    base = (300, 350, 400)[min(children, 2)] if low else (250, 275, 300)[min(children, 2)]
    extra = 300 if low else 200
    return base * 10000, extra * 10000


def compute(salary, credit, debit, market, children=0):
    """credit=신용카드, debit=체크·현금영수증, market=전통시장·대중교통 (모두 원)"""
    threshold = salary * 0.25
    base_ded = 0.15 * credit + 0.30 * debit + 0.40 * market

    # 최저사용금액 제외금액: 신용 → 체크·현금 → 전통시장·대중교통 순서로 차감
    if credit >= threshold:
        exclusion = 0.15 * threshold
    elif credit + debit >= threshold:
        exclusion = 0.15 * credit + 0.30 * (threshold - credit)
    elif credit + debit + market >= threshold:
        exclusion = 0.15 * credit + 0.30 * debit + 0.40 * (threshold - credit - debit)
    else:
        exclusion = base_ded
    raw = max(0.0, base_ded - exclusion)

    base_limit, extra_limit = limits(salary, children)
    main_ded = min(raw, base_limit)
    extra_pool = 0.40 * market
    extra_ded = min(max(0.0, raw - base_limit), extra_pool, extra_limit)

    return {
        "threshold": threshold,
        "total": credit + debit + market,
        "raw": raw,
        "base_limit": base_limit,
        "main_ded": main_ded,
        "extra_ded": extra_ded,
        "final": main_ded + extra_ded,
    }


M = 10000  # 1만원

cases = []          # (설명, 인자, 기대 공제액)
def case(desc, args, want):
    cases.append((desc, args, want))


# 1) 브리프 샘플: 총급여 5,000 / 신용 1,300 / 체크 200 / 자녀 없음
case("브리프 샘플 67.5만", (5000*M, 1300*M, 200*M, 0, 0), 675000)
# 2) 아주경제 기사 예시: 총급여 4,000 / 신용 1,500 → 75만
case("기사 신용1500 75만", (4000*M, 1500*M, 0, 0, 0), 750000)
# 3) 아주경제 기사 예시: 총급여 4,000 / 신용 700 / 체크 600 → 90만
case("기사 문턱안분 90만", (4000*M, 700*M, 600*M, 0, 0), 900000)
# 4) 기사: 4,000 / 신용 3,200 → 계산 330만, 한도 300만
case("기본한도 300만 캡", (4000*M, 3200*M, 0, 0, 0), 3000000)
# 5) 한도 초과 + 전통시장 100만 → 300 + min(30, 40, 300) = 340만
case("전통시장 추가 340만", (4000*M, 3200*M, 0, 100*M, 0), 3400000)
# 6) 자녀 수별 한도 (총급여 6,000 / 신용 5,000 → 562.5만)
case("자녀0 300만", (6000*M, 5000*M, 0, 0, 0), 3000000)
case("자녀1 350만", (6000*M, 5000*M, 0, 0, 1), 3500000)
case("자녀2 400만", (6000*M, 5000*M, 0, 0, 2), 4000000)
# 7) 7천만원 초과 구간 (총급여 8,000)
case("8천 자녀0 250만", (8000*M, 5000*M, 0, 0, 0), 2500000)
case("8천 자녀1 275만", (8000*M, 5000*M, 0, 0, 1), 2750000)
case("8천 자녀2 300만", (8000*M, 5000*M, 0, 0, 2), 3000000)
# 8) 8천 초과 + 전통시장: 추가한도 200만 캡 → 250 + 200
case("8천 전통시장 추가 200만 캡", (8000*M, 5000*M, 0, 500*M, 0), 4500000)
# 9) 문턱을 전통시장·대중교통이 채우는 구간: 5,000 / 체크 1,100 / 시장 200 → 20만
case("전통시장이 문턱 채움 20만", (5000*M, 0, 1100*M, 200*M, 0), 200000)
# 10) 문턱 미달 → 0원
case("문턱 미달 0원", (5000*M, 500*M, 300*M, 0, 0), 0)
# 11) 문턱 정확히 도달 → 0원
case("문턱 정확히 0원", (5000*M, 1000*M, 250*M, 0, 0), 0)
# 12) 한도 소진 후 추가 지출 → 증가분 0
case("한도 소진 300만", (5000*M, 5000*M, 0, 0, 0), 3000000)
# 13) 전통시장 40%: 신용 2,000 + 시장 300 → 420 - 187.5 = 232.5만
case("전통시장 40% 232.5만", (5000*M, 2000*M, 0, 300*M, 0), 2325000)

fails = 0
for desc, args, want in cases:
    got = compute(*args)["final"]
    if abs(got - want) > 1:
        fails += 1
        print(f"✗ {desc}: got {got:,.0f} / want {want:,.0f}")
    else:
        print(f"✓ {desc}: {got:,.0f}원")

# 12월 +100만 비교 (브리프 샘플)
base = compute(5000*M, 1300*M, 200*M, 0, 0)["final"]
for label, args in [
    ("+100만 신용", (5000*M, 1400*M, 200*M, 0, 0)),
    ("+100만 체크", (5000*M, 1300*M, 300*M, 0, 0)),
    ("+100만 전통시장", (5000*M, 1300*M, 200*M, 100*M, 0)),
]:
    inc = compute(*args)["final"] - base
    print(f"  {label}: 증가 {inc:,.0f}원")

print(f"\n{len(cases) - fails} passed, {fails} failed")
raise SystemExit(1 if fails else 0)
