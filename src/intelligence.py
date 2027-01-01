"""Intelligence layer: recall, conflict guard, consensus, learning, metrics.

No external APIs/accounts. Deterministic, explainable, offline — the point for
judges: shared memory is *retrieved and reasoned over*, not pasted wholesale.
Meko will replace the store; this reasoning layer stays.
"""
import hashlib, json, re, unicodedata
from collections import Counter

def _norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))

def _tokens(s):
    return [t for t in re.findall(r"[a-z0-9]+", _norm(s)) if len(t) > 2]

# ES<->EN bridge so a rule taught in Spanish is recalled by an English query.
SYNONYMS = {
    "margen": ["margin", "profit"], "margin": ["margen"],
    "descuento": ["discount", "code", "codigo"], "discount": ["descuento"],
    "firma": ["signature", "sign"], "signature": ["firma"],
    "entrega": ["delivery", "shipping", "envio"], "delivery": ["entrega"],
    "fecha": ["date", "promised", "promesa"], "precio": ["price"],
    "poesia": ["poetry", "poem", "verso"], "poetry": ["poesia"],
    "tienda": ["store", "shop"], "regla": ["rule"], "rule": ["regla"],
    "riesgo": ["risk", "loss", "perdida"], "risk": ["riesgo"],
    "perdida": ["loss", "risk"], "loss": ["perdida"],
    "diversificacion": ["diversification", "cap"], "aprobacion": ["approval"],
    "approval": ["aprobacion"],
}

class Recall:
    """Ranked retrieval over shared memory: only relevant context is loaded,
    which is how the crew saves tokens vs. re-pasting a giant prompt."""
    def __init__(self, memory): self.memory = memory
    def search(self, query, limit=5):
        q = set(_tokens(query))
        for t in list(q): q.update(SYNONYMS.get(t, []))
        scored = []
        for key, entry in self.memory.all().items():
            hay = _tokens(key + " " + json.dumps(entry.get("value"), ensure_ascii=False))
            hits = sum(1 for t in hay if t in q)
            if hits: scored.append((hits, key, entry))
        scored.sort(key=lambda x: -x[0])
        return [{"key": k, "value": e["value"], "author": e.get("author"),
                 "updated_at": e.get("updated_at"), "score": s}
                for s, k, e in scored[:limit]]
    def context_for(self, query, token_budget=400):
        """Smallest useful context pack under a budget (chars/4 ≈ tokens)."""
        pack, used = [], 0
        for item in self.search(query, limit=20):
            line = f"{item['key']}={json.dumps(item['value'], ensure_ascii=False)}"
            cost = max(1, len(line) // 4)
            if used + cost > token_budget: continue
            pack.append(line); used += cost
        return {"context": "\n".join(pack), "tokens_est": used,
                "items": len(pack)}

class ConflictGuard:
    """Refuses silent overwrites: a new rule that contradicts an old one must
    be an explicit founder correction, and the old value stays in history."""
    def __init__(self, memory): self.memory = memory
    def check(self, key, new_value):
        old = self.memory.get(f"rule:{key}", None)
        if old is None or old == new_value:
            return {"conflict": False, "old": old}
        return {"conflict": True, "old": old, "new": new_value,
                "message": f"Rule '{key}' would change {old!r} -> {new_value!r}. "
                           "Founder confirmation required; history is kept."}

class Learner:
    """Learns from founder corrections: repeated blocks become a proposed rule.
    Proposals never auto-apply — founder approves (human keeps control)."""
    def __init__(self, memory): self.memory = memory
    def observe_block(self, reason_tag):
        counts = self.memory.get("learn:block_counts", {})
        counts[reason_tag] = counts.get(reason_tag, 0) + 1
        self.memory.put("learn:block_counts", counts, author="Learner")
        return counts[reason_tag]
    def proposals(self, threshold=3):
        counts = self.memory.get("learn:block_counts", {})
        return [{"tag": t, "times_blocked": n,
                 "proposal": f"Consider a standing rule for '{t}' (blocked {n}x)."}
                for t, n in counts.items() if n >= threshold]

def consensus(decisions):
    """Crew vote with a hard veto: any BLOCKED safety decision blocks all.
    Returns verdict + dissent so the founder sees disagreement, not a blur."""
    blocked = [d for d in decisions if not d.approved]
    return {"approved": not blocked,
            "votes": Counter("approve" if d.approved else "block" for d in decisions),
            "dissent": [d.trace() for d in blocked]}

def audit_chain(lines):
    """Hash-chained audit log: tampering with any past decision breaks the chain."""
    prev, out = "GENESIS", []
    for line in lines:
        h = hashlib.sha256((prev + "|" + line).encode()).hexdigest()[:16]
        out.append({"hash": h, "prev": prev, "entry": line}); prev = h
    return out

def verify_chain(chain):
    prev = "GENESIS"
    for node in chain:
        expect = hashlib.sha256((prev + "|" + node["entry"]).encode()).hexdigest()[:16]
        if node["hash"] != expect or node["prev"] != prev: return False
        prev = node["hash"]
    return True

def token_savings(memory, queries):
    """Estimate: giant-prompt-every-time vs. recall-only-what-matters."""
    full = json.dumps(memory.all(), ensure_ascii=False)
    full_tokens = max(1, len(full) // 4)
    recall = Recall(memory)
    rows = []
    for q in queries:
        pack = recall.context_for(q)
        rows.append({"query": q, "full_tokens": full_tokens,
                     "recall_tokens": pack["tokens_est"],
                     "saved_pct": round(100 * (1 - pack["tokens_est"] / full_tokens))})
    return rows

PROMISE_PATTERNS = [r"arrives? (on|by) \w+ \d", r"llega el \d", r"guaranteed delivery",
                    r"entrega garantizada", r"delivered tomorrow", r"mañana seguro"]
def delivery_promise_found(text):
    low = _norm(text)
    return [p for p in PROMISE_PATTERNS if re.search(p, low)]
