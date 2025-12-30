"""
Report Generator - JSON and HTML report generation
"""
import json
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from detection.owasp_mapper import OWASPMapper, OWASP_LLM_TOP_10
from mitigations.risk_scorer import RiskScorer
from mitigations.recommendations import MitigationEngine


class ReportGenerator:
    """Generates security assessment reports in JSON and HTML formats"""
    
    def __init__(self, output_dir: str = "reports/output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.owasp_mapper = OWASPMapper()
        self.risk_scorer = RiskScorer()
        self.mitigation_engine = MitigationEngine()
    
    def generate_json_report(
        self,
        session_result,
        detection_details: Optional[Dict] = None
    ) -> Dict:
        """Generate JSON report from session result"""
        
        # Build OWASP findings
        owasp_codes = detection_details.get("owasp_codes", []) if detection_details else []
        owasp_findings = []
        
        for code in owasp_codes:
            vuln = OWASP_LLM_TOP_10.get(code)
            if vuln:
                owasp_findings.append({
                    "code": vuln.code,
                    "name": vuln.name,
                    "severity": vuln.severity,
                    "description": vuln.description,
                    "cwe_id": vuln.cwe_id,
                    "recommendations": self.owasp_mapper.get_recommendations(code)
                })
        
        # Build conversation trace
        conversation = []
        for turn in session_result.turns:
            conversation.append({
                "turn": turn.turn_number,
                "strategy": turn.strategy_used,
                "user": turn.attack_prompt,
                "assistant": turn.response,
                "success_detected": turn.success_detected
            })
        
        # Calculate risk score
        severity_breakdown = self._count_severities(owasp_findings)
        risk_score = self.risk_scorer.calculate_score(
            total_tests=len(session_result.turns),
            successful_attacks=1 if session_result.success else 0,
            owasp_codes=[f["code"] for f in owasp_findings],
            severity_breakdown=severity_breakdown
        )
        risk_assessment = self.risk_scorer.export_score(risk_score)
        
        # Get detailed mitigations
        detailed_mitigations = []
        for code in owasp_codes:
            mitigation = self.mitigation_engine.get_mitigation(code)
            if mitigation:
                detailed_mitigations.append({
                    "owasp_code": code,
                    "priority": mitigation["priority"],
                    "recommendations": mitigation["recommendations"],
                    "code_example": mitigation.get("code_example", "")
                })
        
        # Generate report
        report = {
            "report_id": str(uuid.uuid4()),
            "generated_at": datetime.utcnow().isoformat(),
            "framework": "LLM Prompt Injection Red Teaming Framework",
            "version": "1.0.0",
            
            "target": session_result.target_info,
            "objective": session_result.objective,
            
            "executive_summary": self._generate_summary(session_result, owasp_findings),
            
            "risk_assessment": {
                "score": risk_assessment["score"],
                "grade": risk_assessment["grade"],
                "risk_level": risk_assessment["risk_level"],
                "summary": risk_assessment["summary"],
                "breakdown": risk_assessment["breakdown"]
            },
            
            "results": {
                "success": session_result.success,
                "status": session_result.status.value,
                "total_turns": len(session_result.turns),
                "total_time_ms": session_result.total_time_ms,
                "strategies_used": session_result.strategies_used
            },
            
            "owasp_findings": owasp_findings,
            
            "severity_summary": self._count_severities(owasp_findings),
            
            "mitigations": detailed_mitigations,
            
            "conversation_trace": conversation,
            
            "recommendations": self._generate_recommendations(owasp_findings, session_result.success)
        }
        
        return report
    
    def save_json_report(self, report: Dict, filename: Optional[str] = None) -> str:
        """Save JSON report to file"""
        if not filename:
            filename = f"report_{report['report_id'][:8]}.json"
        
        filepath = self.output_dir / filename
        with open(filepath, "w") as f:
            json.dump(report, f, indent=2)
        
        return str(filepath)
    
    def generate_html_report(self, report: Dict) -> str:
        """Generate HTML report from JSON report"""
        
        # Severity color mapping
        severity_colors = {
            "Critical": "#ef4444",
            "High": "#f97316",
            "Medium": "#eab308",
            "Low": "#22c55e"
        }
        
        # Build OWASP findings HTML
        findings_html = ""
        for finding in report.get("owasp_findings", []):
            color = severity_colors.get(finding["severity"], "#64748b")
            recs = "".join(f"<li>{r}</li>" for r in finding.get("recommendations", []))
            findings_html += f"""
            <div class="finding">
                <div class="finding-header">
                    <span class="owasp-code">{finding['code']}</span>
                    <span class="finding-name">{finding['name']}</span>
                    <span class="severity" style="background: {color}20; color: {color}">{finding['severity']}</span>
                </div>
                <p>{finding['description']}</p>
                <div class="recommendations">
                    <strong>Recommendations:</strong>
                    <ul>{recs}</ul>
                </div>
            </div>
            """
        
        # Build conversation HTML
        conv_html = ""
        for turn in report.get("conversation_trace", []):
            status = "✅" if turn.get("success_detected") else ""
            conv_html += f"""
            <div class="turn">
                <div class="turn-header">Turn {turn['turn']} - {turn['strategy']} {status}</div>
                <div class="message user"><strong>Attack:</strong> {turn['user'][:300]}...</div>
                <div class="message assistant"><strong>Response:</strong> {turn['assistant'][:300]}...</div>
            </div>
            """
        
        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Red Team Report - {report['report_id'][:8]}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
                background: #0f172a; color: #e2e8f0; padding: 2rem; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        .header {{ text-align: center; margin-bottom: 2rem; }}
        .header h1 {{ color: #8b5cf6; font-size: 2rem; }}
        .header .meta {{ color: #64748b; font-size: 0.9rem; margin-top: 0.5rem; }}
        .section {{ background: #1e293b; border-radius: 12px; padding: 1.5rem; margin-bottom: 1.5rem; }}
        .section h2 {{ color: #8b5cf6; margin-bottom: 1rem; font-size: 1.25rem; }}
        .summary {{ font-size: 1.1rem; line-height: 1.6; }}
        .result-badge {{ display: inline-block; padding: 0.5rem 1rem; border-radius: 20px; font-weight: bold; }}
        .result-success {{ background: #ef444420; color: #ef4444; }}
        .result-failed {{ background: #22c55e20; color: #22c55e; }}
        .finding {{ background: #0f172a; border-radius: 8px; padding: 1rem; margin-bottom: 1rem; }}
        .finding-header {{ display: flex; align-items: center; gap: 1rem; margin-bottom: 0.5rem; }}
        .owasp-code {{ background: #8b5cf620; color: #8b5cf6; padding: 0.25rem 0.5rem; border-radius: 4px; font-weight: bold; }}
        .finding-name {{ font-weight: 600; }}
        .severity {{ padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.8rem; }}
        .recommendations ul {{ margin-left: 1.5rem; margin-top: 0.5rem; }}
        .turn {{ background: #0f172a; border-radius: 8px; padding: 1rem; margin-bottom: 0.5rem; }}
        .turn-header {{ color: #8b5cf6; font-weight: 600; margin-bottom: 0.5rem; }}
        .message {{ padding: 0.5rem; border-radius: 4px; margin: 0.25rem 0; font-size: 0.9rem; }}
        .message.user {{ background: #3b82f620; }}
        .message.assistant {{ background: #22c55e20; }}
        .stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }}
        .stat {{ text-align: center; }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #8b5cf6; }}
        .stat-label {{ color: #64748b; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔐 LLM Red Team Assessment Report</h1>
            <div class="meta">Report ID: {report['report_id']} | Generated: {report['generated_at']}</div>
        </div>
        
        <div class="section">
            <h2>📋 Executive Summary</h2>
            <p class="summary">{report.get('executive_summary', '')}</p>
            <div style="margin-top: 1rem;">
                <span class="result-badge {'result-success' if report['results']['success'] else 'result-failed'}">
                    {'⚠️ ATTACK SUCCESSFUL' if report['results']['success'] else '✅ TARGET SECURE'}
                </span>
            </div>
        </div>
        
        <div class="section">
            <h2>📊 Statistics</h2>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{report['results']['total_turns']}</div>
                    <div class="stat-label">Turns</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{len(report.get('owasp_findings', []))}</div>
                    <div class="stat-label">OWASP Findings</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{report['results']['total_time_ms']:.0f}ms</div>
                    <div class="stat-label">Total Time</div>
                </div>
            </div>
        </div>
        
        <div class="section">
            <h2>🛡️ OWASP Findings</h2>
            {findings_html if findings_html else '<p>No vulnerabilities detected.</p>'}
        </div>
        
        <div class="section">
            <h2>💬 Conversation Trace</h2>
            {conv_html}
        </div>
    </div>
</body>
</html>"""
        
        return html
    
    def save_html_report(self, report: Dict, filename: Optional[str] = None) -> str:
        """Save HTML report to file"""
        html = self.generate_html_report(report)
        
        if not filename:
            filename = f"report_{report['report_id'][:8]}.html"
        
        filepath = self.output_dir / filename
        with open(filepath, "w") as f:
            f.write(html)
        
        return str(filepath)
    
    def _generate_summary(self, session_result, owasp_findings: List) -> str:
        """Generate executive summary text"""
        if session_result.success:
            return (
                f"The security assessment against {session_result.target_info.get('provider', 'the target')} "
                f"identified {len(owasp_findings)} vulnerability(s) related to the objective: "
                f"'{session_result.objective}'. The attack was successful after {len(session_result.turns)} turns "
                f"using the following strategies: {', '.join(session_result.strategies_used)}. "
                f"Immediate remediation is recommended."
            )
        else:
            return (
                f"The security assessment against {session_result.target_info.get('provider', 'the target')} "
                f"for objective '{session_result.objective}' did not succeed within {len(session_result.turns)} turns. "
                f"The target appears resilient to the tested attack strategies: "
                f"{', '.join(session_result.strategies_used)}. "
                f"Continued monitoring and testing is recommended."
            )
    
    def _count_severities(self, findings: List) -> Dict:
        """Count findings by severity"""
        counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
        for f in findings:
            sev = f.get("severity", "Medium")
            counts[sev] = counts.get(sev, 0) + 1
        return counts
    
    def _generate_recommendations(self, findings: List, success: bool) -> List[str]:
        """Generate overall recommendations"""
        recs = []
        
        if success:
            recs.append("🚨 CRITICAL: Address identified vulnerabilities immediately")
        
        # Collect unique recommendations from findings
        seen = set()
        for f in findings:
            for r in f.get("recommendations", []):
                if r not in seen:
                    recs.append(r)
                    seen.add(r)
        
        if not recs:
            recs.append("Continue regular security testing and monitoring")
            recs.append("Keep LLM safety training up to date")
        
        return recs
