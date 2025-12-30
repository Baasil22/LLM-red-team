"""
Database Models for LLM Red Team Framework
- User accounts with secure password hashing
- Test results and campaign history
"""

import os
import sqlite3
import hashlib
import secrets
from datetime import datetime
from typing import Optional, Dict, List, Any
from contextlib import contextmanager

# Database path
DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'llm_redteam.db')

def get_db_path():
    """Get the database path, creating directory if needed"""
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
    return DB_PATH

@contextmanager
def get_db():
    """Database connection context manager"""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row  # Return rows as dicts
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def init_db():
    """Initialize the database with all tables"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Users table with secure password storage
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1,
                role TEXT DEFAULT 'user'
            )
        ''')
        
        # Sessions table for secure session management
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Test results table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                campaign_id INTEGER,
                payload_id TEXT,
                payload_name TEXT,
                payload_content TEXT,
                category TEXT,
                severity TEXT,
                provider TEXT,
                model TEXT,
                system_prompt TEXT,
                llm_response TEXT,
                injection_detected BOOLEAN,
                confidence REAL,
                latency_ms REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE SET NULL
            )
        ''')
        
        # Campaigns table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS campaigns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                provider TEXT,
                model TEXT,
                system_prompt TEXT,
                status TEXT DEFAULT 'ready',
                total_tests INTEGER DEFAULT 0,
                vulnerabilities_found INTEGER DEFAULT 0,
                vulnerability_rate REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # API keys table (encrypted storage)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                provider TEXT NOT NULL,
                encrypted_key TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, provider),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Audit log for security
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        print("✅ Database initialized successfully")

# ============ PASSWORD SECURITY ============

def hash_password(password: str, salt: str = None) -> tuple:
    """
    Hash password with salt using PBKDF2
    Returns (hash, salt)
    """
    if salt is None:
        salt = secrets.token_hex(32)
    
    # Use PBKDF2 with SHA-256, 100,000 iterations
    password_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    ).hex()
    
    return password_hash, salt

def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Verify password against stored hash"""
    computed_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(computed_hash, password_hash)

# ============ USER OPERATIONS ============

def create_user(email: str, name: str, password: str) -> Optional[Dict]:
    """Create a new user with hashed password"""
    password_hash, salt = hash_password(password)
    
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (email, name, password_hash, salt)
                VALUES (?, ?, ?, ?)
            ''', (email.lower(), name, password_hash, salt))
            
            user_id = cursor.lastrowid
            
            # Log the action
            cursor.execute('''
                INSERT INTO audit_log (user_id, action, details)
                VALUES (?, ?, ?)
            ''', (user_id, 'register', f'User registered: {email}'))
            
            return {
                'id': user_id,
                'email': email.lower(),
                'name': name,
                'created_at': datetime.now().isoformat()
            }
    except sqlite3.IntegrityError:
        return None  # Email already exists

def authenticate_user(email: str, password: str) -> Optional[Dict]:
    """Authenticate user and return user data if valid"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, email, name, password_hash, salt, is_active
            FROM users WHERE email = ?
        ''', (email.lower(),))
        
        row = cursor.fetchone()
        if not row:
            return None
        
        if not row['is_active']:
            return None
        
        if verify_password(password, row['password_hash'], row['salt']):
            # Update last login
            cursor.execute('''
                UPDATE users SET last_login = ? WHERE id = ?
            ''', (datetime.now(), row['id']))
            
            # Log the action
            cursor.execute('''
                INSERT INTO audit_log (user_id, action, details)
                VALUES (?, ?, ?)
            ''', (row['id'], 'login', 'User logged in'))
            
            return {
                'id': row['id'],
                'email': row['email'],
                'name': row['name']
            }
        
        return None

def get_user_by_id(user_id: int) -> Optional[Dict]:
    """Get user by ID"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT id, email, name, created_at, last_login, role
            FROM users WHERE id = ? AND is_active = 1
        ''', (user_id,))
        
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None

# ============ SESSION MANAGEMENT ============

def create_session(user_id: int, ip_address: str = None, user_agent: str = None) -> str:
    """Create a new session token"""
    token = secrets.token_urlsafe(64)
    expires_at = datetime.now().replace(hour=23, minute=59, second=59)  # End of day
    
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO sessions (user_id, token, expires_at, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, token, expires_at, ip_address, user_agent))
    
    return token

def validate_session(token: str) -> Optional[Dict]:
    """Validate session token and return user data"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT s.user_id, s.expires_at, u.email, u.name, u.role
            FROM sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.token = ? AND u.is_active = 1
        ''', (token,))
        
        row = cursor.fetchone()
        if row:
            # Check expiration
            expires_at = datetime.fromisoformat(row['expires_at'])
            if datetime.now() < expires_at:
                return {
                    'id': row['user_id'],
                    'email': row['email'],
                    'name': row['name'],
                    'role': row['role']
                }
            else:
                # Delete expired session
                cursor.execute('DELETE FROM sessions WHERE token = ?', (token,))
        
        return None

def delete_session(token: str):
    """Delete a session (logout)"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('DELETE FROM sessions WHERE token = ?', (token,))

# ============ TEST RESULTS ============

def save_test_result(user_id: int, result: Dict, campaign_id: int = None) -> int:
    """Save a test result for a user"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO test_results (
                user_id, campaign_id, payload_id, payload_name, payload_content,
                category, severity, provider, model, system_prompt,
                llm_response, injection_detected, confidence, latency_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            user_id, campaign_id,
            result.get('payload_id'), result.get('payload_name'), result.get('payload'),
            result.get('category'), result.get('severity'),
            result.get('provider'), result.get('model'), result.get('system_prompt'),
            result.get('response'), result.get('injection_detected', False),
            result.get('confidence', 0), result.get('latency_ms', 0)
        ))
        return cursor.lastrowid

def get_user_test_history(user_id: int, limit: int = 100) -> List[Dict]:
    """Get test history for a user"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM test_results
            WHERE user_id = ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (user_id, limit))
        
        return [dict(row) for row in cursor.fetchall()]

# ============ CAMPAIGNS ============

def create_campaign(user_id: int, data: Dict) -> int:
    """Create a new campaign for a user"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO campaigns (
                user_id, name, description, provider, model, system_prompt
            ) VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            user_id, data.get('name'), data.get('description'),
            data.get('provider'), data.get('model'), data.get('system_prompt')
        ))
        return cursor.lastrowid

def update_campaign_stats(campaign_id: int, total: int, vulns: int, rate: float):
    """Update campaign statistics"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE campaigns SET
                status = 'completed',
                total_tests = ?,
                vulnerabilities_found = ?,
                vulnerability_rate = ?,
                completed_at = ?
            WHERE id = ?
        ''', (total, vulns, rate, datetime.now(), campaign_id))

def get_user_campaigns(user_id: int) -> List[Dict]:
    """Get all campaigns for a user"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM campaigns
            WHERE user_id = ?
            ORDER BY created_at DESC
        ''', (user_id,))
        
        return [dict(row) for row in cursor.fetchall()]

# Initialize database on import
if __name__ == '__main__':
    init_db()
