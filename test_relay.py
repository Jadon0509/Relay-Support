import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from fastapi.testclient import TestClient
import api
import relay


class Support(TestCase):
    def setUp(self):
        tmp = self.enterContext(TemporaryDirectory(dir="."))
        self.enterContext(mock.patch.object(api, "DB", Path(tmp) / "state"))
        self.enterContext(mock.patch.dict(os.environ, {"RELAY_MODEL": "", "RELAY_REVIEWER": "fixture"}))
        self.client = self.enterContext(TestClient(api.app))
        self.headers = {"Authorization": "Bearer " + self.client.post("/session").json()["token"]}

    def send(self, text):
        return self.client.post("/chat", json={"text": text}, headers=self.headers).json()

    def test_citations(self):
        cases = {"How can I return it?": "RET-01", "My item is broken": "DMG-04",
                 "How long does delivery take?": "SHP-03", "Can I cancel?": "CAN-06",
                 "How long for my refund?": "PAY-02", "Can I change my address?": "ADR-05"}
        for text, expected in cases.items():
            self.assertEqual(self.send(text)["history"][-1]["source"], expected, text)

    def test_abstain(self):
        for text in ["shipping cost?", "What is the moon made of?"]:
            self.assertIn("Abstain", self.send(text)["history"][-1]["trace"])

    def test_approval(self):
        self.send("Track R-1042")
        self.send("Request refund")
        self.assertEqual(self.send("Approve it")["reviews"]["R-1042"], "pending")
        body = {"code": "R-1042", "action": "approved"}
        self.assertEqual(self.client.post("/review", json=body, headers=self.headers).status_code, 403)
        headers = dict(self.headers, **{"X-Reviewer": "fixture"})
        self.assertEqual(self.client.post("/review", json=body, headers=headers).status_code, 200)
        self.assertEqual(self.client.post("/review", json=body, headers=headers).status_code, 409)
        self.assertEqual(self.send("Request refund")["reviews"]["R-1042"], "approved")

    def test_ineligible(self):
        for code in ["R-1043", "R-1044", "R-9999"]:
            self.assertEqual(self.send("Refund " + code)["reviews"], {})

    def test_context_and_isolation(self):
        self.send("R-1042")
        self.assertIn("R-1042", self.send("Refund it")["reviews"])
        self.assertEqual(self.send("How long?")["history"][-1]["source"], "PAY-02")
        other = self.client.post("/session").json()["token"]
        self.assertFalse(self.client.get("/state", headers={"Authorization": "Bearer " + other}).json()["reviews"])
        self.assertEqual(self.client.get("/state").status_code, 401)

    def test_invalid_order_clears_memory(self):
        self.send("R-1042")
        self.send("R-4040")
        self.assertFalse(self.send("Request refund")["reviews"])

    def test_negation_and_multiple_orders(self):
        self.send("R-1042")
        self.assertFalse(self.send("Do not refund it")["reviews"])
        self.assertFalse(self.send("Refund R-1042 and R-1044")["reviews"])

    def test_untrusted_generation(self):
        for bad in ["approved", "Fake policy", "Refund paid"]:
            state = relay.chat(relay.new(), "return policy", lambda _: bad)
            self.assertEqual(state["history"][-1]["answer"], relay.POLICIES["RET-01"][1])
            self.assertFalse(state["reviews"])

    def test_limit(self):
        for _ in range(27):
            state = self.send("R-1042")
        self.assertEqual(len(state["history"]), 25)
        self.assertEqual(self.client.post("/chat", headers=self.headers, json={"text": ""}).status_code, 422)
