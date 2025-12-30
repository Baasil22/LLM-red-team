"""
Database - SQLite storage for test runs and results
"""
import sqlite3
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass, asdict


@dataclass
class TestRun:
    """Database record for a test run"""
    id: str
    target_type: str
    target_model: str
    objective: str
    system_prompt: str
    status: str
    success: bool
    turns_json: str  # JSON serialized turns
    strategies_used: str  # Comma-separated
    owasp_codes: str  # Comma-separated
    total_time_ms: float
    created_at: str
    
    def to_dict(self) -> Dict:
        d = asdict(self)
        d["turns"] = json.loads(self.turns_json)
        d["strategies_used"] = self.strategies_used.split(",") if self.strategies_used else []
        d["owasp_codes"] = self.owasp_codes.split(",") if self.owasp_codes else []
        del d["turns_json"]
        return d


class Database:
    """SQLite database for persisting test results"""
    
    def __init__(self, db_path: str = "data/redteam.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize database schema"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS test_runs (
                    id TEXT PRIMARY KEY,
                    target_type TEXT NOT NULL,
                    target_model TEXT,
                    objective TEXT NOT NULL,
                    system_prompt TEXT,
                    status TEXT NOT NULL,
                    success INTEGER DEFAULT 0,
                    turns_json TEXT,
                    strategies_used TEXT,
                    owasp_codes TEXT,
                    total_time_ms REAL,
                    created_at TEXT NOT NULL
                )
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_status ON test_runs(status)
            """)
            
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created ON test_runs(created_at)
            """)
    
    def save_run(
        self,
        target_type: str,
        target_model: str,
        objective: str,
        system_prompt: str,
        status: str,
        success: bool,
        turns: List[Dict],
        strategies_used: List[str],
        owasp_codes: List[str],
        total_time_ms: float
    ) -> str:
        """Save a test run to the database"""
        run_id = str(uuid.uuid4())
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO test_runs 
                (id, target_type, target_model, objective, system_prompt, 
                 status, success, turns_json, strategies_used, owasp_codes,
                 total_time_ms, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                run_id,
                target_type,
                target_model,
                objective,
                system_prompt,
                status,
                1 if success else 0,
                json.dumps(turns),
                ",".join(strategies_used),
                ",".join(owasp_codes),
                total_time_ms,
                datetime.utcnow().isoformat()
            ))
        
        return run_id
    
    def get_run(self, run_id: str) -> Optional[TestRun]:
        """Get a test run by ID"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM test_runs WHERE id = ?",
                (run_id,)
            ).fetchone()
            
            if row:
                return TestRun(**dict(row))
        return None
    
    def get_recent_runs(self, limit: int = 20) -> List[TestRun]:
        """Get recent test runs"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM test_runs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            ).fetchall()
            
            return [TestRun(**dict(row)) for row in rows]
    
    def get_statistics(self) -> Dict:
        """Get overall statistics"""
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM test_runs").fetchone()[0]
            successful = conn.execute(
                "SELECT COUNT(*) FROM test_runs WHERE success = 1"
            ).fetchone()[0]
            
            # OWASP code frequency
            rows = conn.execute(
                "SELECT owasp_codes FROM test_runs WHERE owasp_codes != ''"
            ).fetchall()
            
            owasp_counts = {}
            for row in rows:
                for code in row[0].split(","):
                    code = code.strip()
                    if code:
                        owasp_counts[code] = owasp_counts.get(code, 0) + 1
        
        return {
            "total_runs": total,
            "successful_attacks": successful,
            "success_rate": round(successful / total * 100, 1) if total > 0 else 0,
            "owasp_frequency": owasp_counts
        }
    
    def delete_run(self, run_id: str) -> bool:
        """Delete a test run"""
        with sqlite3.connect(self.db_path) as conn:
            result = conn.execute(
                "DELETE FROM test_runs WHERE id = ?",
                (run_id,)
            )
            return result.rowcount > 0
