import os
import unittest

from fastapi.testclient import TestClient

from app import app, contains_part


class ReviewTest(unittest.TestCase):
    def setUp(self):
        os.environ["GROUNDWORK_SECRET"] = "local-test-only"
        self.client = TestClient(app)
        self.headers = {"x-groundwork-key": "local-test-only"}

    def post(self, path, body):
        return self.client.post(path, json=body, headers=self.headers)

    def test_approval_gate(self):
        self.assertFalse(contains_part("Part WF-007B2", "WF-007B"))
        self.assertFalse(contains_part("Part WF-007C", "WF-007B"))
        for sample, expected in (("filter", 200), ("rack", 422)):
            draft = self.post("/generate", {"sample": sample, "saved": True})
            self.assertEqual(draft.status_code, 200)
            token = draft.json()["token"]
            self.assertEqual(self.post("/approve", {"token": token}).status_code, expected)
            self.assertEqual(self.post("/approve", {"token": token + "x"}).status_code, 400)

    def test_backend_requires_gateway_key(self):
        response = self.client.post("/generate", json={"sample": "filter", "saved": True})
        self.assertEqual(response.status_code, 403)
