import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, VoltixAgent, PoesiaAgent, Decision
from intelligence import Recall, Learner, consensus, audit_chain, verify_chain, token_savings

class IntelligenceTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "m.json")
        g = RulesGuardian(JsonMemoryStore(self.path))
        g.teach("min_gross_margin", 0.50)
        g.teach("discount:RAIZ10:approved_products", ["Taza Amor"])
        g.teach("poetry_signature", "Mis Poesías T.D.R")
    def test_conflict_requires_founder_confirmation(self):
        g = RulesGuardian(JsonMemoryStore(self.path))
        self.assertIn("CONFLICT", g.teach("min_gross_margin", 0.30))
        self.assertEqual(JsonMemoryStore(self.path).get("rule:min_gross_margin"), 0.50)
        g.teach("min_gross_margin", 0.55, founder_confirmed=True)
        entry = JsonMemoryStore(self.path).all()["rule:min_gross_margin"]
        self.assertEqual(entry["value"], 0.55)
        self.assertEqual(entry["history"][0]["value"], 0.50)  # history kept
        self.assertEqual(entry["version"], 2)
    def test_bilingual_recall(self):
        r = Recall(JsonMemoryStore(self.path))
        keys = [x["key"] for x in r.search("what is the signature for poetry?")]
        self.assertIn("rule:poetry_signature", keys)
        keys = [x["key"] for x in r.search("discount code approved products")]
        self.assertTrue(any("RAIZ10" in k for k in keys))
    def test_context_pack_is_smaller_than_full_memory(self):
        rows = token_savings(JsonMemoryStore(self.path), ["discount code"])
        self.assertLessEqual(rows[0]["recall_tokens"], rows[0]["full_tokens"])
    def test_learner_proposes_after_repeated_blocks(self):
        learner = Learner(JsonMemoryStore(self.path))
        for _ in range(3): learner.observe_block("missing-signature")
        self.assertEqual(len(learner.proposals()), 1)
    def test_consensus_veto(self):
        ok = Decision("A", "x", True, []); bad = Decision("B", "y", False, ["no"])
        self.assertTrue(consensus([ok, ok])["approved"])
        self.assertFalse(consensus([ok, bad])["approved"])
    def test_audit_chain_tamper_evident(self):
        chain = audit_chain(["one", "two", "three"])
        self.assertTrue(verify_chain(chain))
        chain[1]["entry"] = "tampered"
        self.assertFalse(verify_chain(chain))
    def test_delivery_promise_blocked(self):
        v = VoltixAgent(JsonMemoryStore(self.path))
        self.assertFalse(v.check_post("Taza Amor", 20, 8, caption="Arrives on Jan 5").approved)
        self.assertTrue(v.check_post("Taza Amor", 20, 8, caption="Estimated delivery").approved)

if __name__ == "__main__":
    unittest.main()
