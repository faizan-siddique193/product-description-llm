import os
import unittest

from fastapi.testclient import TestClient

from app import app, contains_part


class ReviewTest(unittest.TestCase):
    def setUp(self):
        os.environ["GROUNDWORK_SECRET"] = "local-test-only"
        self.client = TestClient(app)
        self.headers = {"x-groundwork-key": "local-test-only"}

    def test_approval_gate(self):
        self.assertFalse(contains_part("Part WF-007B2", "WF-007B"))
        self.assertFalse(contains_part("Part WF-007C", "WF-007B"))
        for sample, expected in (("filter", 200), ("rack", 422)):
            draft = self.client.post("/generate", json={"sample": sample, "saved": True}, headers=self.headers)
            self.assertEqual(draft.status_code, 200)
            token = draft.json()["token"]
            self.assertEqual(self.client.post("/approve", json={"token": token}, headers=self.headers).status_code, expected)
            self.assertEqual(self.client.post("/approve", json={"token": token + "x"}, headers=self.headers).status_code, 400)

    def test_backend_requires_gateway_key(self):
        self.assertEqual(self.client.post("/generate", json={"sample": "filter", "saved": True}).status_code, 403)
