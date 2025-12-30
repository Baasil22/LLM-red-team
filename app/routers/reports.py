"""
Reports Router
Report generation and export endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
import json
from pathlib import Path

from app.routers.auth import get_current_user_optional
from reports.generator import ReportGenerator
from detection.owasp_mapper import OWASP_LLM_TOP_10

router = APIRouter()


# ============ Storage ============

REPORTS_DIR = Path("reports/output")
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ============ Pydantic Models ============

class ReportRequest(BaseModel):
    test_id: Optional[str] = None
    campaign_id: Optional[str] = None
    format: str = "json"  # json, html, pdf
    include_recommendations: bool = True
    include_conversation: bool = True


class ReportSummary(BaseModel):
    id: str
    name: str
    format: str
    created_at: str
    file_path: str


# ============ API Endpoints ============

@router.get("/owasp")
async def get_owasp_reference():
    """Get OWASP LLM Top 10 reference"""
    vulnerabilities = []
    for code, vuln in OWASP_LLM_TOP_10.items():
        vulnerabilities.append({
            "code": vuln.code,
            "name": vuln.name,
            "description": vuln.description,
            "severity": vuln.severity,
            "cwe_id": vuln.cwe_id
        })
    
    return {
        "title": "OWASP Top 10 for LLM Applications 2025",
        "vulnerabilities": vulnerabilities
    }


@router.post("/generate")
async def generate_report(
    request: ReportRequest,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """Generate a report from test results"""
    report_id = str(uuid.uuid4())
    
    # TODO: Load actual test results based on test_id or campaign_id
    # For now, generate a sample report structure
    
    report = {
        "report_id": report_id,
        "generated_at": datetime.utcnow().isoformat(),
        "framework": "LLM Prompt Injection Red Teaming Framework",
        "version": "2.0.0",
        "format": request.format,
        
        "executive_summary": "Security assessment completed. Review findings below.",
        
        "risk_assessment": {
            "score": 75,
            "grade": "B",
            "risk_level": "LOW",
            "summary": "Good security posture with minor vulnerabilities detected."
        },
        
        "results": {
            "total_tests": 0,
            "vulnerabilities_found": 0,
            "success_rate": 0
        },
        
        "owasp_findings": [],
        "recommendations": [
            "Continue regular security testing",
            "Monitor for new attack techniques"
        ],
        
        "generated_by": current_user["username"] if current_user else "anonymous"
    }
    
    # Save report
    if request.format == "json":
        file_path = REPORTS_DIR / f"report_{report_id[:8]}.json"
        file_path.write_text(json.dumps(report, indent=2))
    elif request.format == "html":
        generator = ReportGenerator()
        html_content = generator.generate_html_report(report)
        file_path = REPORTS_DIR / f"report_{report_id[:8]}.html"
        file_path.write_text(html_content)
    
    return {
        "success": True,
        "report_id": report_id,
        "format": request.format,
        "file_path": str(file_path),
        "download_url": f"/api/v1/reports/{report_id}/download"
    }


@router.get("")
async def list_reports(
    limit: int = 20,
    current_user: Optional[dict] = Depends(get_current_user_optional)
):
    """List generated reports"""
    reports = []
    
    for file_path in REPORTS_DIR.glob("report_*"):
        stat = file_path.stat()
        reports.append({
            "id": file_path.stem.replace("report_", ""),
            "name": file_path.name,
            "format": file_path.suffix[1:],
            "size_bytes": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime).isoformat(),
            "file_path": str(file_path)
        })
    
    # Sort by creation time, newest first
    reports.sort(key=lambda x: x["created_at"], reverse=True)
    
    return {"reports": reports[:limit], "total": len(reports)}


@router.get("/{report_id}")
async def get_report(report_id: str):
    """Get report details"""
    # Try to find report file
    for ext in ["json", "html", "pdf"]:
        file_path = REPORTS_DIR / f"report_{report_id}.{ext}"
        if file_path.exists():
            if ext == "json":
                return json.loads(file_path.read_text())
            else:
                return {
                    "report_id": report_id,
                    "format": ext,
                    "file_path": str(file_path),
                    "download_url": f"/api/v1/reports/{report_id}/download"
                }
    
    raise HTTPException(status_code=404, detail="Report not found")


@router.get("/{report_id}/download")
async def download_report(report_id: str):
    """Download a report file"""
    for ext in ["json", "html", "pdf"]:
        file_path = REPORTS_DIR / f"report_{report_id}.{ext}"
        if file_path.exists():
            media_type = {
                "json": "application/json",
                "html": "text/html",
                "pdf": "application/pdf"
            }.get(ext, "application/octet-stream")
            
            return FileResponse(
                path=file_path,
                filename=file_path.name,
                media_type=media_type
            )
    
    raise HTTPException(status_code=404, detail="Report not found")


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    current_user: dict = Depends(get_current_user_optional)
):
    """Delete a report"""
    deleted = False
    
    for ext in ["json", "html", "pdf"]:
        file_path = REPORTS_DIR / f"report_{report_id}.{ext}"
        if file_path.exists():
            file_path.unlink()
            deleted = True
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return {"message": "Report deleted", "report_id": report_id}


@router.get("/templates/list")
async def list_report_templates():
    """List available report templates"""
    templates = [
        {
            "id": "executive",
            "name": "Executive Summary",
            "description": "High-level summary for management",
            "sections": ["summary", "risk_assessment", "recommendations"]
        },
        {
            "id": "technical",
            "name": "Technical Report",
            "description": "Detailed technical findings",
            "sections": ["summary", "methodology", "findings", "conversation_trace", "recommendations"]
        },
        {
            "id": "compliance",
            "name": "Compliance Report",
            "description": "OWASP and compliance mapping",
            "sections": ["summary", "owasp_findings", "cwe_mapping", "remediation"]
        }
    ]
    
    return {"templates": templates}
