#!/usr/bin/env python3
"""Two-session demo: teach once, a different agent applies it later."""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, VoltixAgent, PoesiaAgent, Auditor

APPROVED_8 = ["Taza Amor", "Flor de Maga tee", "Coquí tee", "Taza Dalia",
              "Gorro Graffiti", "Bufanda VOLTIX", "Tote Belice", "Póster Belice"]

def main():
    path = os.path.join(tempfile.mkdtemp(), "shared-memory.json")
    print("=== SESSION 1: founder teaches the Guardian (once) ===")
    memory = JsonMemoryStore(path)
    guardian = RulesGuardian(memory)
    print(guardian.teach("min_gross_margin", 0.50))
    print(guardian.teach("discount:RAIZ10:approved_products", APPROVED_8))
    print(guardian.teach("poetry_signature", "Mis Poesías T.D.R"))
    print(guardian.teach("never_promise_delivery_date", True))

    print("\n=== SESSION 2: NEW agents, never told the rules directly ===")
    memory2 = JsonMemoryStore(path)  # same shared context layer
    voltix, poesia, auditor = VoltixAgent(memory2), PoesiaAgent(memory2), Auditor(memory2)
    for d in [
        voltix.check_post("Taza Amor", 15.80, 6.32, discount_code="RAIZ10"),
        voltix.check_post("Random Mug", 15.80, 6.32, discount_code="RAIZ10"),
        voltix.check_post("Cheap Tee", 10.00, 7.00),
        poesia.check_post("Ya sobreviviste. ¿Desde dónde me lees? — Mis Poesías T.D.R"),
        poesia.check_post("Comparte para ganar. Sin firma."),
    ]:
        print(auditor.record(d))

    print("\n=== AUDIT REPLAY (why each decision happened) ===")
    for line in auditor.replay(): print(" ", line)
    print("\nShared memory keys:", sorted(memory2.all().keys()))

if __name__ == "__main__":
    main()
