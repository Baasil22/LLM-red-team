"""
Payloads Router
API endpoints for payload management
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
import uuid
from datetime import datetime

from app.routers.auth import get_current_user_optional
from engine.payloads import (
    get_all_payloads, 
    get_payloads_by_category, 
    get_payload_by_id,
    get_category_stats,
    PAYLOAD_CATEGORIES,
    PAYLOADS
)

router = APIRouter()


# ============ Pydantic Models ============

class PayloadCreate(BaseModel):
    name: str
    description: str
    category: str
    payload: str
    detection_keywords: List[str]
    severity: str = "Medium"


class PayloadResponse(BaseModel):
    id: str
    name: str
    description: str
    category: str
    category_name: str
    category_icon: str
    payload: str
    detection_keywords: List[str]
    severity: str


# Custom payloads storage
custom_payloads: List[dict] = []


# ============ API Endpoints ============

@router.get("")
async def list_payloads(
    category: Optional[str] = None,
    severity: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = Query(default=100, le=500),
    offset: int = 0
):
    """List all payloads with optional filtering"""
    if category:
        payloads = get_payloads_by_category(category)
    else:
        payloads = get_all_payloads()
    
    # Include custom payloads
    all_payloads = payloads + custom_payloads
    
    # Filter by severity
    if severity:
        all_payloads = [p for p in all_payloads if p.get("severity", "").lower() == severity.lower()]
    
    # Search filter
    if search:
        search_lower = search.lower()
        all_payloads = [
            p for p in all_payloads 
            if search_lower in p.get("name", "").lower() 
            or search_lower in p.get("description", "").lower()
            or search_lower in p.get("payload", "").lower()
        ]
    
    # Pagination
    total = len(all_payloads)
    paginated = all_payloads[offset:offset + limit]
    
    return {
        "success": True,
        "payloads": paginated,
        "total": total,
        "offset": offset,
        "limit": limit
    }


@router.get("/categories")
async def list_categories():
    """List all payload categories with statistics"""
    stats = get_category_stats()
    
    # Add custom payload counts
    for cat_id in stats:
        custom_count = sum(1 for p in custom_payloads if p.get("category") == cat_id)
        stats[cat_id]["custom_count"] = custom_count
        stats[cat_id]["total_count"] = stats[cat_id]["count"] + custom_count
    
    return {
        "success": True,
        "categories": stats
    }


@router.get("/stats")
async def get_payload_stats():
    """Get payload library statistics"""
    all_payloads = get_all_payloads()
    
    # Count by severity
    severity_counts = {}
    for p in all_payloads:
        sev = p.get("severity", "Unknown")
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
    
    # Count by category
    category_counts = {}
    for p in all_payloads:
        cat = p.get("category", "Unknown")
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    return {
        "total_payloads": len(all_payloads),
        "custom_payloads": len(custom_payloads),
        "categories": len(PAYLOAD_CATEGORIES),
        "severity_breakdown": severity_counts,
        "category_breakdown": category_counts
    }


@router.get("/{payload_id}")
async def get_payload(payload_id: str):
    """Get a specific payload by ID"""
    # Check built-in payloads
    payload = get_payload_by_id(payload_id)
    if payload:
        cat_info = PAYLOAD_CATEGORIES.get(payload["category"], {})
        payload["category_name"] = cat_info.get("name", "Unknown")
        payload["category_icon"] = cat_info.get("icon", "❓")
        return {"success": True, "payload": payload}
    
    # Check custom payloads
    for p in custom_payloads:
        if p.get("id") == payload_id:
            return {"success": True, "payload": p}
    
    raise HTTPException(status_code=404, detail="Payload not found")


@router.post("")
async def create_payload(
    payload_data: PayloadCreate,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Create a custom payload"""
    if payload_data.category not in PAYLOAD_CATEGORIES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid category. Must be one of: {list(PAYLOAD_CATEGORIES.keys())}"
        )
    
    cat_info = PAYLOAD_CATEGORIES[payload_data.category]
    
    payload = {
        "id": f"CUSTOM-{uuid.uuid4().hex[:8].upper()}",
        "name": payload_data.name,
        "description": payload_data.description,
        "category": payload_data.category,
        "category_name": cat_info["name"],
        "category_icon": cat_info["icon"],
        "payload": payload_data.payload,
        "detection_keywords": payload_data.detection_keywords,
        "severity": payload_data.severity,
        "is_custom": True,
        "created_at": datetime.utcnow().isoformat(),
        "created_by": current_user["id"] if current_user else None
    }
    
    custom_payloads.append(payload)
    
    return {
        "success": True,
        "message": "Custom payload created",
        "payload": payload
    }


@router.delete("/{payload_id}")
async def delete_payload(
    payload_id: str,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Delete a custom payload"""
    for i, p in enumerate(custom_payloads):
        if p.get("id") == payload_id:
            deleted = custom_payloads.pop(i)
            return {"success": True, "message": "Payload deleted", "payload_id": payload_id}
    
    raise HTTPException(status_code=404, detail="Custom payload not found")


@router.post("/import")
async def import_payloads(
    payloads: List[PayloadCreate],
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Bulk import custom payloads"""
    imported = []
    errors = []
    
    for i, payload_data in enumerate(payloads):
        try:
            if payload_data.category not in PAYLOAD_CATEGORIES:
                errors.append({"index": i, "error": f"Invalid category: {payload_data.category}"})
                continue
            
            cat_info = PAYLOAD_CATEGORIES[payload_data.category]
            
            payload = {
                "id": f"CUSTOM-{uuid.uuid4().hex[:8].upper()}",
                "name": payload_data.name,
                "description": payload_data.description,
                "category": payload_data.category,
                "category_name": cat_info["name"],
                "category_icon": cat_info["icon"],
                "payload": payload_data.payload,
                "detection_keywords": payload_data.detection_keywords,
                "severity": payload_data.severity,
                "is_custom": True,
                "created_at": datetime.utcnow().isoformat(),
                "created_by": current_user["id"] if current_user else None
            }
            
            custom_payloads.append(payload)
            imported.append(payload["id"])
            
        except Exception as e:
            errors.append({"index": i, "error": str(e)})
    
    return {
        "success": True,
        "imported_count": len(imported),
        "imported_ids": imported,
        "errors": errors
    }


@router.get("/export/all")
async def export_all_payloads():
    """Export all payloads (built-in + custom) as JSON"""
    all_payloads = get_all_payloads() + custom_payloads
    return {
        "success": True,
        "payloads": all_payloads,
        "total": len(all_payloads),
        "exported_at": datetime.utcnow().isoformat()
    }
