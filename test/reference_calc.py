#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
2027년 연봉 실수령액 참조 구현 (검증용)
--------------------------------------
기준(2026-12-14 확인):
  · 국민연금 보험료율 10.0% (근로자 5.0%) — 연금개혁(2026년 9.5% → 2033년 13%까지 매년 0.5%p)
  · 국민연금 기준소득월액 상한 6,590,000원 / 하한 410,000원 (2026.7.~2027.6.)
  · 건강보험료율 7.19% (근로자 3.595%) — 2026.9.8. 건정심 2027년 동결 의결
  · 장기요양보험료율 0.9994% (소득 대비, 근로자 0.4997%) = 건강보험료 × 13.90%
  · 고용보험(실업급여) 근로자 1.0% — 2026.9.22. 입법예고(2027.1.1. 시행안), 공포 전 → 0.9% 토글
  · 소득세: 2026.12.2. 국회 통과 세법개정안에 과세표준 구간 조정 없음 → 현행 8구간 유지
  · 근로소득공제: 소득세법 제47조, 한도 2,000만원
  · 기본공제 150만원/명, 연금보험료공제(국민연금 전액), 특별소득공제 보험료(건강·장기요양)
  · 표준세액공제 13만원(보험료공제·특별세액공제 미신청 시)
  · 근로소득세액공제: 산출세액 130만 이하 55%, 초과분 30%, 총급여별 한도 74/66/50/20만원
  · 자녀세액공제: 1명 25만·2명 55만·3명 이상 55만+(n-2)×40만
"""

FLOOR10 = lambda x: int((x + 1e-6) // 10 * 10)

# ---- 요율 ----
PENSION_RATE = 0.10          # 국민연금 총 요율
PENSION_WORKER = 0.05
PENSION_MIN_BASE = 410_000
PENSION_MAX_BASE = 6_590_000
HEALTH_RATE = 0.0719
HEALTH_WORKER = 0.03595
LTC_RATE = 0.009994           # 소득 대비
LTC_WORKER = 0.004997
EMPLOY_WORKER = 0.010         # 2027 인상안
EMPLOY_WORKER_OLD = 0.009

# ---- 근로소득공제 (제47조) ----
def earned_deduction(gross):
    if gross <= 5_000_000:
        d = gross * 0.70
    elif gross <= 15_000_000:
        d = 3_500_000 + (gross - 5_000_000) * 0.40
    elif gross <= 45_000_000:
        d = 7_500_000 + (gross - 15_000_000) * 0.15
    elif gross <= 100_000_000:
        d = 12_000_000 + (gross - 45_000_000) * 0.05
    else:
        d = 14_750_000 + (gross - 100_000_000) * 0.02
    return min(d, 20_000_000)

# ---- 종합소득 기본세율 (제55조) ----
BRACKETS = [
    (14_000_000, 0.06, 0),
    (50_000_000, 0.15, 1_260_000),
    (88_000_000, 0.24, 5_760_000),
    (150_000_000, 0.35, 15_440_000),
    (300_000_000, 0.38, 19_940_000),
    (500_000_000, 0.40, 25_940_000),
    (1_000_000_000, 0.42, 35_940_000),
    (float("inf"), 0.45, 65_940_000),
]

def calc_tax(base):
    if base <= 0:
        return 0
    for cap, rate, prog in BRACKETS:
        if base <= cap:
            return max(0, int(round(base * rate)) - prog)

def labor_tax_credit(calc_tax_amt, gross):
    raw = calc_tax_amt * 0.55 if calc_tax_amt <= 1_300_000 else 715_000 + (calc_tax_amt - 1_300_000) * 0.30
    if gross <= 33_000_000:
        cap = 740_000
    elif gross <= 70_000_000:
        cap = max(660_000, 740_000 - (gross - 33_000_000) * 0.008)
    elif gross <= 120_000_000:
        cap = max(500_000, 660_000 - (gross - 70_000_000) * 0.5)
    else:
        cap = max(200_000, 500_000 - (gross - 120_000_000) * 0.5)
    return int(min(raw, cap))

def child_credit(children):
    if children <= 0:
        return 0
    if children == 1:
        return 250_000
    if children == 2:
        return 550_000
    return 550_000 + (children - 2) * 400_000

# ---- 4대보험 (월) ----
def premiums(monthly_pay, employ_rate=EMPLOY_WORKER):
    pen_base = min(max(monthly_pay, PENSION_MIN_BASE), PENSION_MAX_BASE)
    pension = FLOOR10(pen_base * PENSION_WORKER)
    health = FLOOR10(monthly_pay * HEALTH_WORKER)
    ltc = FLOOR10(monthly_pay * LTC_WORKER)
    employ = FLOOR10(monthly_pay * employ_rate)
    return {"pension": pension, "health": health, "ltc": ltc, "employ": employ,
            "total": pension + health + ltc + employ}

def net_salary(gross, dependents=1, children=0, employ_rate=EMPLOY_WORKER):
    """gross: 연간 총급여(과세 대상). dependents: 기본공제 인원(본인 포함)."""
    monthly_pay = int(gross / 12)          # 보수월액(과세)
    p = premiums(monthly_pay, employ_rate)
    p_year = {k: v * 12 for k, v in p.items()}

    earned = earned_deduction(gross)
    income_amount = gross - earned         # 근로소득금액

    base_ded = 1_500_000 * max(1, dependents)
    pension_ded = p_year["pension"]        # 연금보험료공제
    health_ded = p_year["health"] + p_year["ltc"]  # 특별소득공제(보험료)

    results = []
    for use_health in (True, False):
        ded = base_ded + pension_ded + (health_ded if use_health else 0)
        base = max(0, income_amount - ded)
        base = int(base // 1000 * 1000)    # 과세표준 천원 미만 절사
        t = calc_tax(base)
        credit = labor_tax_credit(t, gross)
        std = 0 if use_health else 130_000
        tax = max(0, t - credit - std - child_credit(children))
        results.append({"base": base, "calc": t, "credit": credit, "std": std,
                        "tax": tax, "use_health": use_health,
                        "ded": ded, "income_amount": income_amount})
    best = min(results, key=lambda r: r["tax"])

    income_tax = best["tax"]
    local_tax = int(income_tax * 0.1 // 10 * 10)
    total_ded = p_year["total"] + income_tax + local_tax
    annual_net = gross - total_ded
    return {
        "gross": gross,
        "monthly_pay": monthly_pay,
        "premiums_month": p,
        "premiums_year": p_year,
        "earned_deduction": int(earned),
        "income_amount": income_amount,
        "detail": best,
        "income_tax": income_tax,
        "local_tax": local_tax,
        "annual_deduction": total_ded,
        "annual_net": annual_net,
        "monthly_net": int(annual_net / 12),
        "monthly_tax": (income_tax + local_tax) // 12,
        "eff_rate": round(total_ded / gross * 100, 2) if gross else 0,
    }

MEAL_DEDUCT = 2_400_000

def calculate(gross, dep=1, kids=0, meal=False, employ_rate=EMPLOY_WORKER, nontax_man=None):
    """JS calculate()와 동일 규칙 (비과세 수당 포함).
    nontax_man: 월 비과세 수당(만원). None이면 기존 meal 불리언(True=식대 20만원)으로 해석."""
    gross = max(0, int(round(gross)))
    man = (20 if meal else 0) if nontax_man is None else nontax_man
    nt_year = min(gross, max(0, int(round(man * 120_000))))
    taxable = max(0, gross - nt_year)
    r = net_salary(taxable, dep, kids, employ_rate)
    if nt_year:
        r["annual_net"] += nt_year
        r["monthly_net"] = r["annual_net"] // 12
    r["nontax_year"] = nt_year
    r["gross_input"] = gross
    r["eff_rate"] = (r["annual_deduction"] / gross) if gross else 0
    return r


if __name__ == "__main__":
    import json, sys
    for g in [30_000_000, 40_000_000, 50_000_000, 60_000_000, 80_000_000, 100_000_000, 150_000_000]:
        r = net_salary(g)
        print(f"{g/1e4:6.0f}만 | 실수령 월 {r['monthly_net']:>9,} | 연 {r['annual_net']:>11,} | "
              f"4대 {r['premiums_month']['total']:>7,} | 세금 {r['monthly_tax']:>7,} | "
              f"과표 {r['detail']['base']:>10,} | 건보공제 {r['detail']['use_health']}")
