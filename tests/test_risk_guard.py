import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, Auditor
from risk_guard import RiskGuard
from intelligence import audit_chain, verify_chain


class RiskGuardTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "m.json")
        g = RulesGuardian(JsonMemoryStore(self.path))
        g.teach("risk:max_loss_per_decision", 50.0)
        g.teach("risk:max_single_asset_pct", 0.25)
        g.teach("risk:stop_loss_pct", 0.10)
        g.teach("risk:require_founder_approval", True)
        # New agent instance: rules come only from shared memory.
        self.guard = RiskGuard(JsonMemoryStore(self.path))

    def test_small_diversified_approved_passes(self):
        d = self.guard.check_decision("A", 200, 2000, existing_holding=100,
                                      founder_approved=True)
        self.assertTrue(d.approved, d.trace())

    def test_no_trade_without_founder_approval(self):
        d = self.guard.check_decision("A", 200, 2000, existing_holding=100)
        self.assertFalse(d.approved)
        self.assertIn("founder approval missing", d.trace())

    def test_max_loss_per_decision(self):
        # $900 x 10% stop = $90 worst case > $50 cap.
        d = self.guard.check_decision("B", 900, 10000, founder_approved=True)
        self.assertFalse(d.approved)
        self.assertIn("worst-case loss $90.00 > max per decision $50.00", d.trace())
        # Explicit potential_loss overrides the derived figure.
        d2 = self.guard.check_decision("B", 200, 10000, potential_loss=75,
                                       founder_approved=True)
        self.assertFalse(d2.approved)

    def test_diversification_cap(self):
        # Loss fits ($40) but (200+400)/2000 = 30% > 25% cap.
        d = self.guard.check_decision("C", 400, 2000, existing_holding=200,
                                      founder_approved=True)
        self.assertFalse(d.approved)
        self.assertIn("diversification cap", d.trace())

    def test_stop_loss_wider_than_limit_blocked(self):
        d = self.guard.check_decision("D", 200, 2000, stop_loss_pct=0.30,
                                      founder_approved=True)
        self.assertFalse(d.approved)
        d2 = self.guard.check_decision("D", 200, 2000, stop_loss_pct=0,
                                       founder_approved=True)
        self.assertFalse(d2.approved)

    def test_stop_loss_trigger_waits_for_founder(self):
        d = self.guard.check_stop_loss("A", entry_price=100, current_price=88)
        self.assertFalse(d.approved)  # exit recommended, NOT executed
        self.assertIn("STOP-LOSS TRIGGERED", d.trace())
        d2 = self.guard.check_stop_loss("A", 100, 88, founder_approved=True)
        self.assertTrue(d2.approved)

    def test_stop_loss_not_triggered_holds(self):
        self.assertTrue(self.guard.check_stop_loss("E", 100, 96).approved)
        self.assertTrue(self.guard.check_stop_loss("E", 100, 130).approved)

    def test_invalid_inputs_blocked(self):
        self.assertFalse(self.guard.check_decision("A", 0, 2000,
                                                   founder_approved=True).approved)
        self.assertFalse(self.guard.check_stop_loss("A", 0, 10).approved)

    def test_defaults_without_taught_rules(self):
        guard = RiskGuard(JsonMemoryStore(
            os.path.join(tempfile.mkdtemp(), "empty.json")))
        self.assertFalse(guard.check_decision("A", 200, 2000).approved)
        self.assertTrue(guard.check_decision("A", 200, 2000,
                                             founder_approved=True).approved)

    def test_decisions_are_audited_and_chain_verifies(self):
        auditor = Auditor(JsonMemoryStore(self.path))
        auditor.record(self.guard.check_decision("A", 200, 2000,
                                                 founder_approved=True))
        auditor.record(self.guard.check_stop_loss("A", 100, 88))
        chain = audit_chain(auditor.replay())
        self.assertEqual(len(chain), 2)
        self.assertTrue(verify_chain(chain))


if __name__ == "__main__":
    unittest.main()
