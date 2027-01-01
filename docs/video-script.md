# Video demo script (<5 min) — VOLTIX Memory Crew / La Memoria que Ayuda
Record screen: dashboard `python3 ui/app.py` → http://127.0.0.1:8765
No private/family/customer data on screen. Synthetic products only. AI-labeled if platform asks.

## Shot list + narration (EN, with ES line for founder voice)
**0:00–0:35 — The problem.** Founder at desk / dashboard header.
> "I'm a solo founder. I run a multicultural store, VOLTIX, and a poetry
> community, Mis Poesía. My AI agents forget my rules every session — margin,
> discounts, my signature — so I re-teach, waste tokens, and still get errors."
> ES: "Enseño una vez. Que la memoria ayude." (Teach once. Let memory help.)

**0:35–1:15 — Session 1: teach once.** Show seeded rules / teach a rule live.
> "Session one: I teach the Guardian once — gross margin at least 50%,
> RAIZ10 only on 8 approved pieces, every verse signed 'Mis Poesías T.D.R',
> never promise a delivery date. It goes into shared context — Meko."

**1:15–2:30 — Session 2: the wow.** Close/refresh. New agent checks posts.
> "Session two is a brand-new agent. Nobody told it anything."
> - Taza Amor + RAIZ10 → APPROVED, with reasons.
> - Random Mug + RAIZ10 → BLOCKED. "It knew the approved list. I never repeated it."
> - Cheap item, 30% margin → BLOCKED. Caption "arrives on Jan 5" → BLOCKED.

**2:30–3:20 — Poetry + bilingual recall.**
> - Signed verse → APPROVED. Bait/unsigned → BLOCKED.
> - Recall box: ask in English "discount code for a mug", recall rules taught
>   in Spanish. "Only relevant context loads — that's the token saving."
> - Show savings panel numbers live.

**3:20–4:15 — Trust: conflicts, learning, audit.**
> "If a rule would change, the Guardian stops and asks me — history is kept.
> Repeated blocks become proposals I approve. Every decision is hash-chained
> in the audit log, so anyone can replay why."
> Show audit chain + benchmark: `python3 demo/benchmark.py` → 20/20.

**4:15–4:50 — Impact + close.**
> "One founder, many agents, one memory. Fewer errors, fewer tokens, and I
> keep control. VOLTIX Memory Crew — la memoria que ayuda."
> End card: name, GitHub URL (after founder-approved repo), ContextCon.

## Recording checklist
- [ ] Dashboard reset before recording; font zoomed; notifications off.
- [ ] Benchmark + tests run on camera or shown as final frame.
- [ ] <5:00 total, captions on, no secrets/private data visible.
- [ ] Founder approves final cut before upload/submission.
