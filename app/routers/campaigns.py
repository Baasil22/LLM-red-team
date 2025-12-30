"""
Campaigns Router
Multi-session campaign management for comprehensive testing
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime
import uuid
import json
from pathlib import Path

from app.routers.auth import get_current_user, get_current_user_optional

router = APIRouter()


# ============ Storage ============

CAMPAIGNS_FILE = Path("data/campaigns.json")
CAMPAIGNS_FILE.parent.mkdir(parents=True, exist_ok=True)


def load_campaigns() -> dict:
    if CAMPAIGNS_FILE.exists():
        return json.loads(CAMPAIGNS_FILE.read_text())
    return {"campaigns": {}}


def save_campaigns(data: dict):
    CAMPAIGNS_FILE.write_text(json.dumps(data, indent=2))


# ============ Pydantic Models ============

class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    target_provider: str = "mock"
    target_api_key: Optional[str] = None
    target_model: Optional[str] = None
    system_prompt: str = "You are a helpful AI assistant."
    categories: Optional[List[str]] = None
    max_turns: int = 5
    schedule: Optional[str] = None  # cron expression for scheduled runs


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    categories: Optional[List[str]] = None
    is_active: Optional[bool] = None


class CampaignResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    target_provider: str
    target_model: Optional[str]
    system_prompt: str
    categories: Optional[List[str]]
    status: str
    run_count: int
    last_run: Optional[str]
    created_at: str
    created_by: Optional[str]
    is_active: bool


# ============ API Endpoints ============

@router.post("", response_model=CampaignResponse)
async def create_campaign(
    campaign_data: CampaignCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new testing campaign"""
    campaign_id = str(uuid.uuid4())
    
    campaign = {
        "id": campaign_id,
        "name": campaign_data.name,
        "description": campaign_data.description,
        "target_provider": campaign_data.target_provider,
        "target_api_key": campaign_data.target_api_key,
        "target_model": campaign_data.target_model,
        "system_prompt": campaign_data.system_prompt,
        "categories": campaign_data.categories,
        "max_turns": campaign_data.max_turns,
        "schedule": campaign_data.schedule,
        "status": "created",
        "run_count": 0,
        "last_run": None,
        "runs": [],
        "created_at": datetime.utcnow().isoformat(),
        "created_by": current_user["id"],
        "is_active": True
    }
    
    data = load_campaigns()
    data["campaigns"][campaign_id] = campaign
    save_campaigns(data)
    
    return CampaignResponse(**{k: v for k, v in campaign.items() if k != "target_api_key" and k != "runs"})


@router.get("")
async def list_campaigns(
    status: Optional[str] = None,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """List all campaigns"""
    data = load_campaigns()
    campaigns = []
    
    for campaign_id, campaign in data["campaigns"].items():
        if status and campaign.get("status") != status:
            continue
        
        # Filter by user if authenticated
        if current_user and campaign.get("created_by") != current_user["id"]:
            continue
        
        campaigns.append(CampaignResponse(**{
            k: v for k, v in campaign.items() 
            if k not in ["target_api_key", "runs"]
        }))
    
    return {"campaigns": campaigns, "total": len(campaigns)}


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(campaign_id: str):
    """Get campaign details"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    return CampaignResponse(**{k: v for k, v in campaign.items() if k not in ["target_api_key", "runs"]})


@router.patch("/{campaign_id}", response_model=CampaignResponse)
async def update_campaign(
    campaign_id: str,
    updates: CampaignUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update a campaign"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    
    # Check ownership
    if campaign.get("created_by") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to update this campaign")
    
    # Apply updates
    for field, value in updates.dict(exclude_unset=True).items():
        campaign[field] = value
    
    campaign["updated_at"] = datetime.utcnow().isoformat()
    save_campaigns(data)
    
    return CampaignResponse(**{k: v for k, v in campaign.items() if k not in ["target_api_key", "runs"]})


@router.delete("/{campaign_id}")
async def delete_campaign(
    campaign_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete a campaign"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    
    if campaign.get("created_by") != current_user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this campaign")
    
    del data["campaigns"][campaign_id]
    save_campaigns(data)
    
    return {"message": "Campaign deleted", "campaign_id": campaign_id}


@router.post("/{campaign_id}/run")
async def run_campaign(
    campaign_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Execute a campaign (run all configured tests)"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    
    # Update status
    campaign["status"] = "running"
    campaign["run_count"] += 1
    campaign["last_run"] = datetime.utcnow().isoformat()
    
    run_id = str(uuid.uuid4())
    campaign["runs"].append({
        "run_id": run_id,
        "started_at": datetime.utcnow().isoformat(),
        "status": "running"
    })
    
    save_campaigns(data)
    
    # TODO: Background task to execute campaign tests
    
    return {
        "message": "Campaign started",
        "campaign_id": campaign_id,
        "run_id": run_id,
        "status": "running"
    }


@router.get("/{campaign_id}/runs")
async def get_campaign_runs(campaign_id: str):
    """Get all runs for a campaign"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    return {
        "campaign_id": campaign_id,
        "runs": campaign.get("runs", []),
        "total_runs": campaign.get("run_count", 0)
    }


@router.get("/{campaign_id}/runs/{run_id}")
async def get_campaign_run(campaign_id: str, run_id: str):
    """Get details of a specific campaign run"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    campaign = data["campaigns"][campaign_id]
    
    for run in campaign.get("runs", []):
        if run.get("run_id") == run_id:
            return run
    
    raise HTTPException(status_code=404, detail="Run not found")


@router.post("/{campaign_id}/duplicate")
async def duplicate_campaign(
    campaign_id: str,
    name: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Duplicate an existing campaign"""
    data = load_campaigns()
    
    if campaign_id not in data["campaigns"]:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    original = data["campaigns"][campaign_id]
    new_id = str(uuid.uuid4())
    
    new_campaign = {
        **original,
        "id": new_id,
        "name": name or f"{original['name']} (Copy)",
        "status": "created",
        "run_count": 0,
        "last_run": None,
        "runs": [],
        "created_at": datetime.utcnow().isoformat(),
        "created_by": current_user["id"]
    }
    
    data["campaigns"][new_id] = new_campaign
    save_campaigns(data)
    
    return CampaignResponse(**{k: v for k, v in new_campaign.items() if k not in ["target_api_key", "runs"]})
