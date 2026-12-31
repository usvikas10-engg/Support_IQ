"""Run from SupportIQ with python -m unittest discover -s tests -v."""
import os
import tempfile
import unittest
from pathlib import Path

temporary = tempfile.TemporaryDirectory()
os.environ["SUPPORTIQ_DB"] = str(Path(temporary.name) / "test.sqlite3")
os.environ["SUPPORTIQ_MODEL_DIR"] = str(Path(temporary.name) / "model")
os.environ["SUPPORTIQ_SEED_DEMO"] = "0"

from fastapi.testclient import TestClient
from backend.main import app

class APITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client_ctx = TestClient(app)
        cls.client = cls.client_ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_ctx.__exit__(None,None,None)
        temporary.cleanup()

    def test_01_health_and_model(self):
        self.assertEqual(self.client.get("/api/health").json()["model"], "ready")
        m=self.client.get("/api/model").json()
        self.assertGreater(m["dataset_size"],100)
        self.assertEqual(m["validation_size"]+m["training_size"],m["dataset_size"])
        for target in ("category","priority","sentiment"):
            self.assertGreaterEqual(m["results"][target]["accuracy"],0)
            self.assertLessEqual(m["results"][target]["accuracy"],1)

    def test_evaluation_counts(self):
        m=self.client.get("/api/model").json()
        self.assertEqual(m["version"],2)
        self.assertEqual(m["generated"],2160)
        self.assertEqual(m["validation_size"],39)
        self.assertEqual(m["challenge"]["size"],72)
        for report,size in ((m,39),(m["challenge"],72)):
            for version in ("baseline","results"):
                for scores in report[version].values():
                    matrix=scores["matrix"]
                    self.assertEqual(sum(map(sum,matrix)),size)
                    self.assertEqual(sum(row[i] for i,row in enumerate(matrix)),scores["correct"])
                    self.assertAlmostEqual(scores["correct"]/size,scores["accuracy"],places=3)

    def test_cache(self):
        from backend.ml import load_or_train
        from unittest.mock import patch
        with patch("backend.ml.train",side_effect=AssertionError("Unexpected retrain")):
            _, metrics=load_or_train()
            self.assertEqual(metrics["version"],2)

    def test_02_prediction(self):
        response=self.client.post("/api/predict",json={"title":"Duplicate charge","description":"My card was charged twice for my subscription and I need an urgent refund."})
        self.assertEqual(response.status_code,200)
        data=response.json()
        self.assertEqual(data["category"],"Billing")
        self.assertEqual(data["department"],"Billing Support")
        self.assertEqual(set(data["confidence"]),{"category","priority","sentiment"})
        self.assertTrue(all(0<=v<=1 for v in data["confidence"].values()))

    def test_03_ticket_workflow(self):
        before=self.client.get("/api/dashboard").json()["total"]
        payload={"title":"Refund needed","description":"I was charged twice for my plan and I need a refund immediately.","customer":"Test person","category":"Billing","priority":"High","sentiment":"Negative"}
        response=self.client.post("/api/tickets",json=payload)
        self.assertEqual(response.status_code,201)
        ticket=response.json()
        tid=ticket["id"]
        self.assertFalse(ticket["is_demo"])
        self.assertEqual(ticket["category"],"Billing")
        self.assertEqual(ticket["priority"],"High")
        self.assertEqual(self.client.get(f"/api/tickets/{tid}").json()["title"],payload["title"])
        self.assertEqual(self.client.get("/api/dashboard").json()["total"],before+1)
        updated=self.client.patch(f"/api/tickets/{tid}",json={"status":"Resolved","category":"Technical"}).json()
        self.assertEqual(updated["status"],"Resolved")
        self.assertIsNotNone(updated["resolved_at"])
        self.assertEqual(updated["department"],"Engineering")
        self.assertEqual(updated["category_confidence"],0)
        self.assertEqual(self.client.get("/api/dashboard").json()["status"]["Resolved"],1)
        reopened=self.client.patch(f"/api/tickets/{tid}",json={"status":"Open"}).json()
        self.assertIsNone(reopened["resolved_at"])

    def test_04_validation(self):
        self.assertEqual(self.client.post("/api/predict",json={"description":"     "}).status_code,422)
        self.assertEqual(self.client.post("/api/tickets",json={"title":" ","description":"valid description"}).status_code,422)
        self.assertEqual(self.client.patch("/api/tickets/1",json={"status":"Invalid"}).status_code,422)
        self.assertEqual(self.client.get("/api/tickets/999999").status_code,404)

    def test_05_frontend(self):
        response=self.client.get("/")
        self.assertEqual(response.status_code,200)
        self.assertIn("SupportIQ",response.text)
