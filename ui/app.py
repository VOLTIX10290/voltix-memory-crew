#!/usr/bin/env python3
"""Local dashboard (stdlib only, no accounts): python3 ui/app.py -> http://127.0.0.1:8765
Teach a rule in Session 1, then test a brand-new agent in Session 2 live."""
import json, os, sys, tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from memory import JsonMemoryStore
from agents import RulesGuardian, VoltixAgent, PoesiaAgent, Auditor
from intelligence import Recall, Learner, consensus, audit_chain, token_savings

PATH = os.path.join(tempfile.gettempdir(), "voltix-memory-crew-ui.json")
def store(): return JsonMemoryStore(PATH)
def seed():
    if os.path.exists(PATH): os.remove(PATH)
    g = RulesGuardian(store())
    g.teach("min_gross_margin", 0.50)
    g.teach("discount:RAIZ10:approved_products",
            ["Taza Amor","Flor de Maga tee","Coquí tee","Taza Dalia",
             "Gorro Graffiti","Bufanda VOLTIX","Tote Belice","Póster Belice"])
    g.teach("poetry_signature", "Mis Poesías T.D.R")
    g.teach("never_promise_delivery_date", True)
seed()

HTML = open(os.path.join(os.path.dirname(__file__), "index.html"), encoding="utf-8").read()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json(self, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path == "/api/state":
            m = store()
            return self._json({"memory": m.all(),
                "audit_chain": audit_chain(Auditor(m).replay()),
                "savings": token_savings(m, ["discount code for a mug",
                    "firma de la poesía", "delivery date promise"]),
                "proposals": Learner(m).proposals()})
        body = HTML.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers()
        self.wfile.write(body)
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"{}")
        m = store(); aud = Auditor(m)
        if self.path == "/api/teach":
            msg = RulesGuardian(m).teach(data["key"], data["value"],
                                         founder_confirmed=bool(data.get("confirmed")))
            return self._json({"message": msg})
        if self.path == "/api/check-voltix":
            d = VoltixAgent(m).check_post(data["product"], float(data["price"]),
                float(data["cost"]), data.get("code") or None, data.get("caption", ""))
            if not d.approved: Learner(m).observe_block("voltix-block")
            return self._json({"trace": aud.record(d), "approved": d.approved})
        if self.path == "/api/check-poesia":
            d = PoesiaAgent(m).check_post(data["text"])
            if not d.approved: Learner(m).observe_block("poesia-block")
            return self._json({"trace": aud.record(d), "approved": d.approved})
        if self.path == "/api/recall":
            return self._json({"results": Recall(m).search(data["query"]),
                               "pack": Recall(m).context_for(data["query"])})
        if self.path == "/api/reset":
            seed(); return self._json({"message": "Demo reset: rules taught once in Session 1."})
        self.send_response(404); self.end_headers()

if __name__ == "__main__":
    print("VOLTIX Memory Crew dashboard: http://127.0.0.1:8765  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8765), H).serve_forever()
