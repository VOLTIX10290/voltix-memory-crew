"""Risk-limit guard for VOLTIX Memory Crew.

SYNTHETIC / SIMULATION ONLY. This module never places orders, never talks
to a broker or exchange, and holds no keys. It only answers one question
about a *proposed* decision (a simulated trade, or by analogy a big
inventory buy): does it stay inside the founder's risk rules stored in
shared memory?

Founder rules (taught once via RulesGuardian, read by any new agent):
- rule:risk:max_loss_per_decision   absolute cap, e.g. 50.0  ($50 worst case)
- rule:risk:max_single_asset_pct    diversification cap, e.g. 0.25
                                    (no single asset/product line may exceed
                                    25% of the total after the decision)
- rule:risk:stop_loss_pct           e.g. 0.10 (exit is triggered at -10%;
                                    also the widest stop a proposal may set)
- rule:risk:require_founder_approval  True = nothing executes, even a
                                    stop-loss exit, without founder approval

A stop-loss does not prevent market losses; it caps how far one decision
can run before the crew stops and asks. Every verdict is a Decision the
Auditor can record and hash-chain, exactly like the other agents.
"""
try:
    from agents import Decision
except ImportError:  # package import
    from .agents import Decision

DEFAULTS = {
    "max_loss_per_decision": 50.0,
    "max_single_asset_pct": 0.25,
    "stop_loss_pct": 0.10,
    "require_founder_approval": True,
}


class RiskGuard:
    name = "Guardiana de Riesgo"

    def __init__(self, memory):
        self.memory = memory

    def _rule(self, key):
        return self.memory.get(f"rule:risk:{key}", DEFAULTS[key])

    def check_decision(self, asset, amount, portfolio_total,
                       existing_holding=0.0, potential_loss=None,
                       stop_loss_pct=None, founder_approved=False):
        """Check a proposed (simulated) buy/decision before it may proceed.

        amount: size of the proposed decision. portfolio_total: total value
        it sits inside. existing_holding: current value already in `asset`.
        potential_loss: worst-case loss if known; otherwise derived from
        amount x stop-loss %. founder_approved: explicit founder yes.
        """
        reasons, ok = [], True
        max_loss = float(self._rule("max_loss_per_decision"))
        cap = float(self._rule("max_single_asset_pct"))
        max_stop = float(self._rule("stop_loss_pct"))
        stop = max_stop if stop_loss_pct is None else float(stop_loss_pct)

        if amount <= 0 or portfolio_total <= 0 or existing_holding < 0:
            return Decision(self.name, f"decision {asset} ${amount:.2f}", False,
                            ["invalid amounts: size and total must be > 0"])

        # 1) Stop-loss must exist and be no wider than the founder limit.
        if stop <= 0:
            ok = False
            reasons.append("no stop-loss set; every decision needs an exit line")
        elif stop > max_stop:
            ok = False
            reasons.append(f"stop-loss {stop:.0%} wider than founder limit {max_stop:.0%}")
        else:
            reasons.append(f"stop-loss {stop:.0%} within founder limit {max_stop:.0%}")

        # 2) Max loss per decision (worst case, not hoped case).
        worst = float(potential_loss) if potential_loss is not None else amount * max(stop, 0)
        if worst > max_loss:
            ok = False
            reasons.append(f"worst-case loss ${worst:.2f} > max per decision ${max_loss:.2f}")
        else:
            reasons.append(f"worst-case loss ${worst:.2f} ≤ max per decision ${max_loss:.2f}")

        # 3) Diversification cap: one asset may not dominate the whole.
        share = (existing_holding + amount) / portfolio_total
        if share > cap:
            ok = False
            reasons.append(
                f"{asset} would be {share:.0%} of total > diversification cap {cap:.0%}")
        else:
            reasons.append(f"{asset} would be {share:.0%} of total ≤ cap {cap:.0%}")

        # 4) No trade without founder approval — hard gate, checked last so
        #    the founder still sees the full risk picture when she decides.
        if self._rule("require_founder_approval") and not founder_approved:
            ok = False
            reasons.append("founder approval missing; nothing executes without her yes")
        elif founder_approved:
            reasons.append("founder approval recorded")

        return Decision(self.name, f"decision {asset} ${amount:.2f} (simulated)", ok, reasons)

    def check_stop_loss(self, asset, entry_price, current_price,
                        founder_approved=False):
        """Check an open (simulated) position against the stop-loss line.

        If the line is hit, exit is *recommended* but still cannot execute
        without founder approval — the guard stops and asks, it never trades.
        """
        stop = float(self._rule("stop_loss_pct"))
        if entry_price <= 0 or current_price < 0:
            return Decision(self.name, f"stop-loss check {asset}", False,
                            ["invalid prices"])
        change = (current_price - entry_price) / entry_price
        if change > -stop:
            return Decision(
                self.name, f"hold {asset} (simulated)", True,
                [f"change {change:+.1%} has not hit stop-loss -{stop:.0%}"])
        reasons = [f"STOP-LOSS TRIGGERED: {asset} {change:+.1%} ≤ -{stop:.0%}; exit recommended"]
        if self._rule("require_founder_approval") and not founder_approved:
            reasons.append("exit NOT executed: founder approval required first")
            return Decision(self.name, f"exit {asset} (simulated)", False, reasons)
        reasons.append("founder approval recorded; simulated exit may proceed")
        return Decision(self.name, f"exit {asset} (simulated)", True, reasons)
