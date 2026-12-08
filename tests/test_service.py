import unittest
from app import SupportCopilotService


class TestSupportCopilotSaaS(unittest.TestCase):
    def test_tenant_kb_and_confidence_routing(self):
        svc = SupportCopilotService(confidence_threshold=0.35)
        svc.register_tenant("acme", "key-acme")
        svc.ingest_kb("key-acme", "kb-1", "Password Reset", "Click Forgot Password on the login page.")

        auto = svc.triage_ticket("key-acme", "Password Reset", "How do I reset my login password?")
        self.assertEqual(auto["route"], "auto_resolve")
        self.assertEqual(auto["citation"], "kb-1")

        esc = svc.triage_ticket("key-acme", "Enterprise SLA", "Custom legal contract addendum")
        self.assertEqual(esc["route"], "escalate_human")


if __name__ == "__main__":
    unittest.main()
