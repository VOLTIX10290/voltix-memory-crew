import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, VoltixAgent, PoesiaAgent

class CrewTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "m.json")
        g = RulesGuardian(JsonMemoryStore(self.path))
        g.teach("min_gross_margin", 0.50)
        g.teach("discount:RAIZ10:approved_products", ["Taza Amor"])
        g.teach("poetry_signature", "Mis Poesías T.D.R")
    def test_new_agent_applies_discount_rule(self):
        v = VoltixAgent(JsonMemoryStore(self.path))
        self.assertTrue(v.check_post("Taza Amor", 15.80, 6.32, "RAIZ10").approved)
        self.assertFalse(v.check_post("Other", 15.80, 6.32, "RAIZ10").approved)
    def test_margin_floor(self):
        v = VoltixAgent(JsonMemoryStore(self.path))
        self.assertFalse(v.check_post("Cheap", 10.00, 7.00).approved)
    def test_poetry_signature_and_bait(self):
        p = PoesiaAgent(JsonMemoryStore(self.path))
        self.assertTrue(p.check_post("Verso — Mis Poesías T.D.R").approved)
        self.assertFalse(p.check_post("Comparte para ganar").approved)

if __name__ == "__main__":
    unittest.main()
