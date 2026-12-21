import unittest
from fastapi.testclient import TestClient
from app.main import app, MAX_BODY

class APITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=TestClient(app)
    def valid(self):
        return {"device_id":"sim-01","timestamp":"2026-01-01T12:00:00Z","severity":"INFO","message":"synthetic startup"}
    def test_health(self):
        self.assertEqual(self.client.get("/health").json(),{"status":"ok"})
    def test_dashboard(self):
        self.assertIn("Telemetry Validation Console", self.client.get("/").text)
    def test_valid_event(self):
        self.assertTrue(self.client.post("/validate",json=self.valid()).json()["valid"])
    def test_invalid_event(self):
        self.assertEqual(self.client.post("/validate",json={"device_id":""}).status_code,422)
    def test_timezone_required(self):
        event=self.valid();event["timestamp"]="2026-01-01T12:00:00"
        self.assertEqual(self.client.post("/validate",json=event).status_code,422)
    def test_batch(self):
        result=self.client.post("/validate/batch",json={"events":[self.valid(),{},None]}).json()
        self.assertEqual((result["accepted"],result["rejected"]),(1,2))
        self.assertEqual(result["severity"]["INFO"],1)
        self.assertFalse(result["results"][2]["valid"])
    def test_batch_limit(self):
        self.assertEqual(self.client.post("/validate/batch",json={"events":[{}]*501}).status_code,422)
    def test_body_limit(self):
        self.assertEqual(self.client.post("/validate",content=b"x"*(MAX_BODY+1)).status_code,413)
    def test_extra_and_blank(self):
        e=self.valid();e["device_id"]=" ";e["extra"]=True
        self.assertEqual(self.client.post("/validate",json=e).status_code,422)
