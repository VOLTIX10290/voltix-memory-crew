"""Crew agents. Each is stateless; all shared knowledge lives in memory,
so a brand-new session/agent applies rules it was never told directly."""
from dataclasses import dataclass, field
try:
    from intelligence import ConflictGuard, delivery_promise_found
except ImportError:  # package import
    from .intelligence import ConflictGuard, delivery_promise_found

BAIT_PHRASES = ["comparte para", "share to win", "etiqueta a", "tag a friend",
                "síguenos para", "follow to win", "mándaselo", "pon tu bandera"]

@dataclass
class Decision:
    agent: str; action: str; approved: bool; reasons: list = field(default_factory=list)
    def trace(self):
        mark = "APPROVED" if self.approved else "BLOCKED"
        return f"[{mark}] {self.agent}: {self.action} — " + "; ".join(self.reasons)

class RulesGuardian:
    """Only agent allowed to write founder rules into shared memory."""
    name = "Guardiana de Reglas"
    def __init__(self, memory): self.memory = memory
    def teach(self, key, value, founder_confirmed=False):
        guard = ConflictGuard(self.memory).check(key, value)
        if guard["conflict"] and not founder_confirmed:
            return "CONFLICT: " + guard["message"]
        self.memory.put(f"rule:{key}", value, author=self.name)
        return f"Rule stored: {key} = {value!r}"

class VoltixAgent:
    name = "Agente VOLTIX"
    def __init__(self, memory): self.memory = memory
    def check_post(self, product, price, cost, discount_code=None, caption=''):
        reasons, ok = [], True
        min_margin = self.memory.get("rule:min_gross_margin", 0.50)
        margin = (price - cost) / price if price else 0
        if margin < min_margin:
            ok = False; reasons.append(f"margin {margin:.0%} < founder minimum {min_margin:.0%}")
        else:
            reasons.append(f"margin {margin:.0%} meets ≥{min_margin:.0%}")
        if discount_code:
            approved = self.memory.get(f"rule:discount:{discount_code}:approved_products", [])
            if product in approved:
                reasons.append(f"{discount_code} approved for {product} (shared memory)")
            else:
                ok = False
                reasons.append(f"{discount_code} NOT in approved list for {product} (shared memory: {len(approved)} pieces)")
        if self.memory.get("rule:never_promise_delivery_date", True):
            promises = delivery_promise_found(caption)
            if promises:
                ok = False; reasons.append(f"promised delivery date in caption {promises}; use 'estimated'")
            else:
                reasons.append("delivery wording stays 'estimated', no promised date")
        return Decision(self.name, f"post {product} ${price:.2f}", ok, reasons)

class PoesiaAgent:
    name = "Agente Mis Poesía"
    def __init__(self, memory): self.memory = memory
    def check_post(self, text):
        reasons, ok = [], True
        signature = self.memory.get("rule:poetry_signature", "Mis Poesías T.D.R")
        if signature in text: reasons.append(f"signature '{signature}' present")
        else: ok = False; reasons.append(f"missing founder signature '{signature}'")
        low = text.lower()
        bait = [p for p in BAIT_PHRASES if p in low]
        if bait: ok = False; reasons.append(f"engagement bait found: {bait}")
        else: reasons.append("no engagement bait")
        if delivery_promise_found(text):
            ok = False; reasons.append("promised date inside poetry post")
        return Decision(self.name, "poetry post", ok, reasons)

class Auditor:
    name = "Auditora"
    def __init__(self, memory): self.memory = memory
    def record(self, decision):
        log = self.memory.get("audit:decisions", [])
        log.append(decision.trace())
        self.memory.put("audit:decisions", log, author=self.name)
        return decision.trace()
    def replay(self):
        return self.memory.get("audit:decisions", [])
