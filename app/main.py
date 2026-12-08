"""FastAPI HTTP entrypoint for AI Support Copilot SaaS."""

from __future__ import annotations

from .service import SupportCopilotService

service = SupportCopilotService()

try:
    from fastapi import FastAPI, Header, HTTPException
    from pydantic import BaseModel

    app = FastAPI(title="AI Support Copilot SaaS", version="1.0.0")

    class KBRequest(BaseModel):
        doc_id: str
        title: str
        content: str

    class TicketRequest(BaseModel):
        subject: str
        body: str

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/kb/ingest")
    def ingest(req: KBRequest, x_api_key: str = Header(...)):
        try:
            return service.ingest_kb(x_api_key, req.doc_id, req.title, req.content)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

    @app.post("/tickets/triage")
    def triage(req: TicketRequest, x_api_key: str = Header(...)):
        try:
            return service.triage_ticket(x_api_key, req.subject, req.body)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc

except ImportError:
    app = None
