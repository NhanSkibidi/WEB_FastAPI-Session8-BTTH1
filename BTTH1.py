from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field
from typing import Optional, List
app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class Carrier(BaseModel):
    code: str = Field(..., min_length=2)
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class Shipment(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: str

VALID_STATUSES = {"ACTIVE", "INACTIVE", "SUSPENDED"}
VALID_SHIFTS = {"MORNING", "AFTERNOON", "NIGHT"}

@app.post("/carriers", status_code=status.HTTP_201_CREATED)
def create_carrier(carrier: Carrier):
    
    # Kiểm tra code unique
    if any(c["code"].lower() == carrier.code.lower() for c in carriers):
        raise HTTPException(status_code=400, detail="Carrier code must be unique")
    if carrier.status not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid status")
    new_carrier = {"id": len(carriers) + 1, **carrier.dict()}
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def list_carriers(keyword: Optional[str] = None, status: Optional[str] = None, min_weight: Optional[int] = None):
    results = carriers
    if keyword:
        kw = keyword.lower()
        results = [c for c in results if kw in c["code"].lower() or kw in c["name"].lower()]
    if status:
        results = [c for c in results if c["status"] == status]
    if min_weight:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = next((c for c in carriers if c["id"] == carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier: Carrier):
    for c in carriers:
        if c["id"] == carrier_id:
            if carrier.status not in VALID_STATUSES:
                raise HTTPException(status_code=400, detail="Invalid status")
            c.update(carrier.dict())
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            carriers.remove(c)
            return {"message": "Carrier deleted successfully"}
    raise HTTPException(status_code=404, detail="Carrier not found")


@app.post("/shipments", status_code=status.HTTP_201_CREATED)
def create_shipment(shipment: Shipment):
    carrier = next((c for c in carriers if c["id"] == shipment.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier not active")
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Shipment weight exceeds capacity")
    if shipment.shift not in VALID_SHIFTS:
        raise HTTPException(status_code=400, detail="Invalid shift")
    
    # Kiểm tra trùng lịch
    for s in shipments:
        if s["carrier_id"] == shipment.carrier_id and s["dispatch_date"] == shipment.dispatch_date and s["shift"] == shipment.shift:
            raise HTTPException(status_code=400, detail="Duplicate schedule for carrier")
    new_shipment = {"id": len(shipments) + 1, **shipment.dict()}
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def list_shipments():
    return shipments
