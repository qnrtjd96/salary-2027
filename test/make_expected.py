#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JS와 대조할 기대값 JSON 생성 (test/expected.json)"""
import json, itertools, sys
from reference_calc import calculate

CASES = []
for gross in [24_000_000, 30_000_000, 33_000_000, 36_000_000, 42_000_000, 45_000_000,
              50_000_000, 55_000_000, 60_000_000, 70_000_000, 80_000_000, 88_000_000,
              100_000_000, 120_000_000, 200_000_000]:
    for dep, kids in [(1, 0), (3, 0), (1, 2), (4, 3)]:
        for meal in (False, True):
            for emp in (True, False):
                r = calculate(gross, dep, kids, meal, 0.010 if emp else 0.009)
                CASES.append({
                    "gross": gross, "dep": dep, "kids": kids,
                    "meal": meal, "emp": emp,
                    "monthlyNet": r["monthly_net"],
                    "annualNet": r["annual_net"],
                    "incomeTax": r["income_tax"],
                    "localTax": r["local_tax"],
                    "base": r["detail"]["base"],
                    "premiums": r["premiums_month"]["total"],
                })

with open("expected.json", "w") as f:
    json.dump(CASES, f, ensure_ascii=False)
print(len(CASES), "cases written")
print(json.dumps(CASES[:2], ensure_ascii=False, indent=1))
