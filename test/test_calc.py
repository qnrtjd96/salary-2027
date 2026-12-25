#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""2027 연봉 실수령액 계산기 — 참조 구현 검증 테스트"""
import sys
from reference_calc import (net_salary, premiums, calc_tax, earned_deduction,
                            labor_tax_credit, child_credit, BRACKETS, calculate)

fails = []
def check(name, got, want, tol=0):
    ok = abs(got - want) <= tol if isinstance(want, int) else got == want
    print(("PASS  " if ok else "FAIL  ") + name + f"  got={got!r} want={want!r}")
    if not ok:
        fails.append(name)

# 1) 4대보험 교차검증: 삼성세무법인 「2027년 달라지는 것」(2026.12.8.) 월 보수 300만원 표
p10 = premiums(3_000_000, 0.010)
check("삼성세무법인 2027 국민연금", p10["pension"], 150_000)
check("삼성세무법인 2027 건강보험", p10["health"], 107_850)
check("삼성세무법인 2027 장기요양", p10["ltc"], 14_990)
check("삼성세무법인 2027 고용보험(인상안)", p10["employ"], 30_000)
check("삼성세무법인 2027 합계(인상안)", p10["total"], 302_840)
p09 = premiums(3_000_000, 0.009)
check("삼성세무법인 2027 고용보험(현행)", p09["employ"], 27_000)
check("삼성세무법인 2027 합계(현행)", p09["total"], 299_840)

# 2) 손계산 대조: 연봉 3,000만원 / 부양가족 본인 1명
r = net_salary(30_000_000)
check("근로소득공제 3,000만", int(earned_deduction(30_000_000)), 9_750_000)
check("과세표준 3,000만", r["detail"]["base"], 17_250_000)
check("산출세액 3,000만", r["detail"]["calc"], 1_327_500)
check("근로소득세액공제 3,000만", r["detail"]["credit"], 723_250)
check("결정소득세 3,000만", r["income_tax"], 474_250)
check("지방소득세 3,000만", r["local_tax"], 47_420)
check("연 실수령 3,000만", r["annual_net"], 26_450_010)
check("월 실수령 3,000만", r["monthly_net"], 2_204_167)

# 3) 근로소득공제 구간 경계
check("근로소득공제 500만", int(earned_deduction(5_000_000)), 3_500_000)
check("근로소득공제 1,500만", int(earned_deduction(15_000_000)), 7_500_000)
check("근로소득공제 4,500만", int(earned_deduction(45_000_000)), 12_000_000)
check("근로소득공제 한도(4억)", int(earned_deduction(400_000_000)), 20_000_000)

# 4) 세율 구간 경계 (누진공제 연속성)
for cap, rate, prog in BRACKETS[:-1]:
    a = int(round(cap * rate)) - prog
    nxt = [b for b in BRACKETS if b[0] > cap][0]
    b = int(round(cap * nxt[1])) - nxt[2]
    check(f"과표 {cap:,} 누진 연속", a, b, tol=0)

# 5) 근로소득세액공제 한도
check("세액공제 한도 3,300만 이하", labor_tax_credit(5_000_000, 33_000_000), 740_000)
check("세액공제 한도 5,000만(최저 66만)", labor_tax_credit(5_000_000, 50_000_000), 660_000)
check("세액공제 한도 8,000만(최저 50만)", labor_tax_credit(9_000_000, 80_000_000), 500_000)
check("세액공제 한도 1억", labor_tax_credit(5_000_000, 100_000_000), 500_000)
check("세액공제 한도 1.5억", labor_tax_credit(20_000_000, 150_000_000), 200_000)

# 6) 자녀세액공제
check("자녀 1명", child_credit(1), 250_000)
check("자녀 2명", child_credit(2), 550_000)
check("자녀 3명", child_credit(3), 950_000)

# 7) 국민연금 상한/하한
check("연봉 1.2억 연금 상한", premiums(10_000_000)["pension"], 329_500)
check("최저임금 월 2,236,300 연금", premiums(2_236_300)["pension"], 111_810)

# 8) 단조 증가 + 공제율 범위
prev = 0
for g in range(10_000_000, 200_000_001, 1_000_000):
    n = net_salary(g)["annual_net"]
    if n <= prev:
        check(f"단조증가 {g}", n, prev + 1)
        break
    prev = n
for g in (2_400_000, 24_000_000, 60_000_000, 120_000_000, 300_000_000):
    s = net_salary(g)
    rate = s["annual_deduction"] / g
    check(f"공제율 5~45% {g:,}", 0.05 < rate < 0.45, True)

# 9) 부양가족·자녀를 늘리면 실수령이 늘어난다
base = net_salary(50_000_000)["annual_net"]
check("부양가족 3명이 유리", net_salary(50_000_000, dependents=3)["annual_net"] > base, True)
check("자녀 2명이 유리", net_salary(50_000_000, children=2)["annual_net"] > base, True)

# 10) 식대 비과세 20만원: 과세 총급여를 240만원 줄이고 실수령은 240만원을 더한다
def meal(gross):
    g = gross - 2_400_000
    return net_salary(g)["annual_net"] + 2_400_000
check("식대 5,000만 > 기본", meal(50_000_000) > net_salary(50_000_000)["annual_net"], True)

# 11) 이직 손익분기 역산 (이분법)
def break_even(cur, loss, dep=1, kids=0):
    lo, hi = cur, cur * 3
    for _ in range(80):
        mid = (lo + hi) / 2
        if net_salary(mid, dep, kids)["annual_net"] - net_salary(cur, dep, kids)["annual_net"] >= loss:
            hi = mid
        else:
            lo = mid
    return int(hi // 10000 * 10000)
be = break_even(50_000_000, 5_000_000)
gain = net_salary(be)["annual_net"] - net_salary(50_000_000)["annual_net"]
check("손익분기 500만 손실", 4_900_000 <= gain < 5_100_000, True)
print(f"      손익분기 연봉 {be:,} (실수령 증가 {gain:,})")

# 12) 비과세 수당(만원/월) — 식대 20만원 불리언과 같은 결과, 30만원은 더 늘고, 0은 기본과 같다
check("비과세 20만 = 식대 불리언", calculate(50_000_000, nontax_man=20)["annual_net"],
      calculate(50_000_000, meal=True)["annual_net"])
check("비과세 30만 > 20만", calculate(50_000_000, nontax_man=30)["annual_net"] >
      calculate(50_000_000, nontax_man=20)["annual_net"], True)
check("비과세 0 = 기본", calculate(50_000_000, nontax_man=0)["annual_net"], net_salary(50_000_000)["annual_net"])
check("비과세 30만 연 360만", calculate(50_000_000, nontax_man=30)["nontax_year"], 3_600_000)
check("비과세 30만 과세 연봉 4,640만", calculate(50_000_000, nontax_man=30)["gross"], 46_400_000)
check("비과세 > 연봉이면 연봉까지만", calculate(5_000_000, nontax_man=100)["nontax_year"], 5_000_000)
check("비과세 30만 실수령 증가", calculate(50_000_000, nontax_man=30)["annual_net"] >
      calculate(50_000_000, nontax_man=20)["annual_net"], True)

print()
print("FAILED:", len(fails), fails if fails else "")
sys.exit(1 if fails else 0)
