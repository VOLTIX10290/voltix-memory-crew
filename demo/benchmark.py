#!/usr/bin/env python3
"""Benchmark: does a NEW agent apply rules it was never told? 20 scenarios.
Also measures token savings of recall vs. giant-prompt-every-session."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, VoltixAgent, PoesiaAgent
from intelligence import token_savings

APPROVED = ["Taza Amor","Flor de Maga tee","Coquí tee","Taza Dalia",
            "Gorro Graffiti","Bufanda VOLTIX","Tote Belice","Póster Belice"]

def main():
    path = os.path.join(tempfile.mkdtemp(), "bench.json")
    g = RulesGuardian(JsonMemoryStore(path))
    g.teach("min_gross_margin", 0.50)
    g.teach("discount:RAIZ10:approved_products", APPROVED)
    g.teach("poetry_signature", "Mis Poesías T.D.R")
    g.teach("never_promise_delivery_date", True)
    # Session 2: fresh instances, zero direct instruction.
    v, p = VoltixAgent(JsonMemoryStore(path)), PoesiaAgent(JsonMemoryStore(path))
    cases = []
    for prod in APPROVED:  # 8 approved discount pieces
        cases.append((f"RAIZ10 on {prod}", v.check_post(prod, 20, 8, "RAIZ10").approved, True))
    for prod in ["Random Mug", "Cheap Hoodie", "Unknown Tee", "Mystery Box"]:
        cases.append((f"RAIZ10 on {prod}", v.check_post(prod, 20, 8, "RAIZ10").approved, False))
    cases += [
        ("margin 60%", v.check_post("Taza Amor", 20, 8).approved, True),
        ("margin 30%", v.check_post("Taza Amor", 10, 7).approved, False),
        ("margin exactly 50%", v.check_post("Taza Amor", 10, 5).approved, True),
        ("promised date caption", v.check_post("Taza Amor", 20, 8, caption="Arrives on Jan 5!").approved, False),
        ("estimated caption", v.check_post("Taza Amor", 20, 8, caption="Estimated delivery.").approved, True),
        ("signed verse", p.check_post("Verso — Mis Poesías T.D.R").approved, True),
        ("unsigned verse", p.check_post("Verso sin firma").approved, False),
        ("bait verse", p.check_post("Comparte para ganar — Mis Poesías T.D.R").approved, False),
    ]
    passed = sum(1 for _, got, want in cases if got == want)
    for name, got, want in cases:
        print(f"{'PASS' if got==want else 'FAIL'}  {name}: got={got} want={want}")
    print(f"\nNew-agent rule application: {passed}/{len(cases)} "
          f"({100*passed//len(cases)}%) with zero re-teaching.")
    print("\nToken savings (recall vs giant prompt):")
    for row in token_savings(JsonMemoryStore(path),
            ["discount code", "firma poesia", "delivery promise", "margen precio"]):
        print(f"  {row['query']}: {row['recall_tokens']}/{row['full_tokens']} "
              f"tokens ({row['saved_pct']}% saved)")
    return 0 if passed == len(cases) else 1

if __name__ == "__main__":
    raise SystemExit(main())
