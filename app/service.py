"""Multi-tenant KB ingestion, confidence-routed ticket triage, and rate limiting."""

from __future__ import annotations

from collections import Counter
import math
import re
import time
from typing import Any, Dict, List


def _tok(text: str) -> Counter[str]:
    return Counter(re.findall(r"[a-z0-9]+", text.lower()))


def _cos(a: Counter[str], b: Counter[str]) -> float:
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


class SupportCopilotService:
    def __init__(self, confidence_threshold: float = 0.35, rate_limit_per_min: int = 60) -> None:
        self.confidence_threshold = confidence_threshold
        self.rate_limit_per_min = rate_limit_per_min
        self.tenants: Dict[str, str] = {}
        self.kb: Dict[str, List[Dict[str, Any]]] = {}
        self._hits: Dict[str, List[float]] = {}

    def register_tenant(self, tenant_id: str, api_key: str) -> None:
        self.tenants[api_key] = tenant_id
        self.kb.setdefault(tenant_id, [])

    def _auth(self, api_key: str) -> str:
        if api_key not in self.tenants:
            raise PermissionError("Invalid API key")
        tid = self.tenants[api_key]
        now = time.monotonic()
        recent = [t for t in self._hits.get(tid, []) if now - t < 60.0]
        if len(recent) >= self.rate_limit_per_min:
            raise RuntimeError("Rate limit exceeded")
        recent.append(now)
        self._hits[tid] = recent
        return tid

    def ingest_kb(self, api_key: str, doc_id: str, title: str, content: str) -> Dict[str, Any]:
        tid = self._auth(api_key)
        self.kb[tid].append({"doc_id": doc_id, "title": title, "content": content, "vec": _tok(f"{title} {content}")})
        return {"tenant_id": tid, "doc_id": doc_id, "status": "indexed"}

    def triage_ticket(self, api_key: str, subject: str, body: str) -> Dict[str, Any]:
        tid = self._auth(api_key)
        q_vec = _tok(f"{subject} {body}")
        best_doc = None
        best_score = 0.0
        for doc in self.kb.get(tid, []):
            s = _cos(q_vec, doc["vec"])
            if s > best_score:
                best_score = s
                best_doc = doc

        route = "auto_resolve" if best_score >= self.confidence_threshold and best_doc else "escalate_human"
        return {
            "tenant_id": tid,
            "route": route,
            "confidence": round(best_score, 4),
            "citation": best_doc["doc_id"] if best_doc else None,
            "suggested_reply": best_doc["content"] if route == "auto_resolve" and best_doc else "Escalated to human support.",
        }
