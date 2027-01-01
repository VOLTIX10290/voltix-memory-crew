#!/usr/bin/env python3
"""Risk-limit guard demo — SYNTHETIC data only, no real trading, no keys.

Session 1: founder teaches risk rules once. Session 2: a brand-new
RiskGuard (never told the rules directly) reads shared memory and blocks
oversized, concentrated, unapproved, or stop-loss-breaching decisions.
"""
import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, Auditor
from risk_guard import RiskGuard
from intelligence import audit_chain, verify_chain


def main():
    path = os.path.join(tempfile.mkdtemp(), "shared-memory.json")
    print("=== SESSION 1: founder teaches risk rules (once) ===")
    guardian = RulesGuardian(JsonMemoryStore(path))
    print(guardian.teach("risk:max_loss_per_decision", 50.0))     # $50 worst case
    print(guardian.teach("risk:max_single_asset_pct", 0.25))      # max 25% in one asset
    print(guardian.teach("risk:stop_loss_pct", 0.10))             # exit line at -10%
    print(guardian.teach("risk:require_founder_approval", True))  # her yes, always

    print("\n=== SESSION 2: NEW RiskGuard, rules only from shared memory ===")
    memory2 = JsonMemoryStore(path)
    guard, auditor = RiskGuard(memory2), Auditor(memory2)
    total = 2000.0  # synthetic portfolio / inventory budget
    for d in [
        # Small, diversified, stop set, founder approved -> allowed (simulated)
        guard.check_decision("SYNTH-A", 200, total, existing_holding=100,
                             founder_approved=True),
        # Same decision without founder approval -> blocked
        guard.check_decision("SYNTH-A", 200, total, existing_holding=100),
        # Worst-case loss $900x10%=$90 > $50 cap (and 45% concentration)
        guard.check_decision("SYNTH-B", 900, total, founder_approved=True),
        # Loss fits ($40) but one asset would be 30% > 25% cap
        guard.check_decision("SYNTH-C", 400, total, existing_holding=200,
                             founder_approved=True),
        # Stop wider than founder limit
        guard.check_decision("SYNTH-D", 200, total, stop_loss_pct=0.30,
                             founder_approved=True),
        # Open position down 12%: stop-loss triggers, exit waits for founder
        guard.check_stop_loss("SYNTH-A", entry_price=100, current_price=88),
        # Founder approves: simulated exit may proceed
        guard.check_stop_loss("SYNTH-A", entry_price=100, current_price=88,
                              founder_approved=True),
        # Position down only 4%: hold, no trigger
        guard.check_stop_loss("SYNTH-E", entry_price=100, current_price=96),
    ]:
        print(auditor.record(d))

    print("\n=== AUDIT REPLAY (hash-chained, tamper-evident) ===")
    chain = audit_chain(auditor.replay())
    for node in chain:
        print(f"  {node['hash']}  {node['entry']}")
    print("Chain verified:", verify_chain(chain))
    print("\nSimulation only: no orders placed, no broker, no keys.")


if __name__ == "__main__":
    main()
