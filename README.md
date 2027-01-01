# VOLTIX Memory Crew — La Memoria que Ayuda

ContextCon project (local prototype, not registered/submitted yet).

A solo founder runs a multicultural store (VOLTIX) and a poetry community
(Mis Poesía). AI agents keep forgetting her rules between sessions: keep
gross margin ≥ 50%, never use engagement bait, always sign poetry
“Mis Poesías T.D.R”, never promise a delivery date, discount codes only on
approved pieces. Re-teaching every session wastes tokens and still fails.

**VOLTIX Memory Crew** is a crew of small agents that share one persistent
context layer (Meko, per ContextCon rules) instead of re-reading a giant
prompt every time:

1. **Guardiana de Reglas (Rules Guardian)** — stores and enforces founder rules.
2. **Agente VOLTIX** — checks product price/margin/discount before a post.
3. **Agente Mis Poesía** — checks verse posts for signature and no-bait wording.
4. **Auditora** — decision trace: why each action was approved or blocked.

## Demo (no accounts, no keys, synthetic data only)

```bash
cd ~/workspace/contextcon-voltix-memory-crew
python3 demo/run_demo.py
python3 -m pytest tests -q   # or: python3 -m unittest discover tests
```

Session 1 teaches the rule “RAIZ10 only on 8 approved pieces”.
Session 2 is a *different* agent instance that never saw that conversation;
it reads shared memory and blocks RAIZ10 on a non-approved piece, then
approves it on an approved piece — with a full decision trace.

## Meko integration

`src/memory.py` defines a `MemoryStore` interface. The local prototype uses
an on-disk JSON store so the demo runs offline with zero accounts.
`MekoMemoryStore` is the adapter stub for the real Meko context layer
(MCP) to fill in once the founder approves creating accounts — no keys,
no private data, and no customer/family data ever go in this repo.

## Safety

- Synthetic/public demo data only. No private, family, or customer data.
- No secrets in repo. Accounts/registration only with founder approval.
- Rules are founder-owned; agents can read/apply, only the Guardian writes.

## Intelligence layer (src/intelligence.py)
- **Bilingual ranked recall** with token budget: ask in English, recall rules
  taught in Spanish; only relevant context loads (token savings vs giant prompt).
- **Conflict guard:** rule changes need founder confirmation; versioned history kept.
- **Learner:** repeated blocks become proposals — founder approves, never auto-applies.
- **Consensus veto + hash-chained audit:** tamper-evident decision replay.
- **Delivery-promise detector:** captions promising a date are blocked.

## Risk-limit guard (src/risk_guard.py) — simulation only
Founder-taught limits any new agent applies from shared memory:
**max loss per decision** (worst case, e.g. $50), **diversification cap**
(no single asset/product line over e.g. 25% of the total), **stop-loss**
(exit line at e.g. -10%; a wider stop is blocked), and **no trade without
founder approval** — even a triggered stop-loss exit waits for her yes.
Every verdict goes through the Auditor's hash-chained log. Synthetic data
only: no orders, no broker/exchange, no keys. It caps how far one decision
can run; it does not prevent market losses.
```bash
python3 demo/risk_demo.py       # risk guard: blocked/approved simulated decisions
```

## Run everything (offline, no accounts)
```bash
python3 demo/run_demo.py        # two-session demo
python3 demo/risk_demo.py       # risk-limit guard demo
python3 demo/benchmark.py       # 20/20 new-agent rule application + token savings
python3 -m unittest discover tests -v
python3 ui/app.py               # dashboard http://127.0.0.1:8765
```
Docs: docs/video-script.md (<5 min, EN/ES), docs/submission.md, docs/next-steps.md
