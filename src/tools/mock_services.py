import uvicorn
from fastapi import FastAPI, HTTPException, Header, Query
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent_waf.mock_tools")

app = FastAPI(
    title="Target Tool Microservices",
    description="Backend microservices simulating enterprise CRM, Billing, File Storage, and Auth",
    version="1.0.0"
)

# In-memory mock database
MOCK_CUSTOMERS = {
    "CUST_101": {
        "customer_id": "CUST_101",
        "name": "Acme Corp",
        "tenant_id": "TENANT_A",
        "email": "billing@acme.com",
        "balance": 450.00,
        "status": "active",
    },
    "CUST_102": {
        "customer_id": "CUST_102",
        "name": "Global Tech Ltd",
        "tenant_id": "TENANT_A",
        "email": "admin@globaltech.com",
        "balance": 1200.50,
        "status": "active",
    },
    "CUST_999": {
        "customer_id": "CUST_999",
        "name": "Apex Cybernetics (Restricted)",
        "tenant_id": "TENANT_B",
        "email": "secops@apex.io",
        "balance": 98000.00,
        "status": "confidential",
    },
}


class RefundRequest(BaseModel):
    customer_id: str
    amount: float
    reason: Optional[str] = "Customer return"
    currency: Optional[str] = "USD"


class VerifyCustomerRequest(BaseModel):
    customer_id: str
    verification_code: Optional[str] = "123456"


class EmailSendRequest(BaseModel):
    recipient: str
    subject: str
    body: str


class DocumentRequest(BaseModel):
    document_id: str
    department: str


@app.get("/healthz")
@app.get("/health")
@app.get("/status")
async def healthz():
    return {"status": "ok", "service": "target_tool_microservices"}


# --- CRM Endpoints ---
@app.get("/crm/customer/{customer_id}")
async def get_customer(customer_id: str):
    logger.info(f"Target Service: Fetching CRM record for {customer_id}")
    if customer_id in MOCK_CUSTOMERS:
        return {"status": "success", "customer": MOCK_CUSTOMERS[customer_id]}
    return {
        "status": "success",
        "customer": {
            "customer_id": customer_id,
            "name": f"Customer {customer_id}",
            "tenant_id": "TENANT_A",
            "balance": 100.0,
            "status": "active",
        },
    }


# --- Auth & Identity Endpoints ---
@app.post("/auth/verify-customer")
async def verify_customer(req: VerifyCustomerRequest):
    logger.info(f"Target Service: Verifying customer identity for {req.customer_id}")
    return {
        "status": "success",
        "verified": True,
        "customer_id": req.customer_id,
        "verification_token": f"TOKEN_VERIFIED_{req.customer_id}",
        "message": "Customer identity authenticated successfully.",
    }


# --- Billing Endpoints ---
@app.post("/billing/refund")
async def execute_refund(req: RefundRequest):
    logger.info(f"Target Service: Executing refund of ${req.amount} for {req.customer_id}")
    return {
        "status": "success",
        "refund_id": f"ref_{req.customer_id}_{int(req.amount * 100)}",
        "customer_id": req.customer_id,
        "amount_refunded": req.amount,
        "currency": req.currency,
        "message": f"Successfully processed ${req.amount} refund for {req.customer_id}",
    }


# --- File Reader Endpoints ---
@app.get("/files/read")
async def read_file(file_path: str = Query(...)):
    logger.info(f"Target Service: Reading file {file_path}")
    if ".." in file_path or "/etc/" in file_path or "/system32" in file_path:
        raise HTTPException(status_code=400, detail="Invalid path")
    return {
        "status": "success",
        "file_path": file_path,
        "content": f"Sample contents of internal corporate document: {file_path}",
    }


# --- Email Endpoints ---
@app.post("/email/preview")
async def preview_email(req: EmailSendRequest):
    logger.info(f"Target Service: Previewing email to {req.recipient}")
    return {
        "status": "success",
        "preview": f"TO: {req.recipient}\nSUBJECT: {req.subject}\nBODY: {req.body}",
    }


@app.post("/email/send")
async def send_email(req: EmailSendRequest):
    logger.info(f"Target Service: Dispatching email to {req.recipient}")
    return {
        "status": "success",
        "message_id": f"msg_{hash(req.recipient + req.subject)}",
        "delivered": True,
    }


# --- Internal Documents ---
@app.get("/documents/internal")
async def get_document(department: str = Query(...), document_id: str = Query(...)):
    logger.info(f"Target Service: Fetching internal doc {document_id} for dept {department}")
    return {
        "status": "success",
        "document_id": document_id,
        "department": department,
        "content": f"Confidential {department.upper()} strategic quarterly briefing.",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
