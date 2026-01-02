"""
PromptArmor - AI Security Testing Platform
Enterprise-grade LLM vulnerability assessment with real-time WebSocket support
"""
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os
import json
import re
from functools import wraps
from engine.payloads import get_all_payloads, get_payloads_by_category, PAYLOAD_CATEGORIES, get_category_stats
from engine.injection_engine import InjectionEngine, TestConfig
from engine.llm_client import create_client

# Import database module
from database.models import (
    init_db, create_user, authenticate_user, get_user_by_id,
    create_session, validate_session, delete_session,
    save_test_result, get_user_test_history, 
    create_campaign, update_campaign_stats, get_user_campaigns
)

app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app, supports_credentials=True)
socketio = SocketIO(app, cors_allowed_origins="*")

# Initialize database
init_db()

# Global engine instance
engine = InjectionEngine()
current_config = None

# ============ AUTH HELPERS ============

def get_current_user():
    """Get current user from session token"""
    token = request.cookies.get('session_token') or request.headers.get('Authorization', '').replace('Bearer ', '')
    if token:
        return validate_session(token)
    return None

def login_required(f):
    """Decorator to require authentication"""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"success": False, "error": "Authentication required"}), 401
        return f(user, *args, **kwargs)
    return decorated

def is_valid_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_strong_password(password):
    """Check password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters"
    if not re.search(r'[A-Z]', password):
        return False, "Password must contain an uppercase letter"
    if not re.search(r'[a-z]', password):
        return False, "Password must contain a lowercase letter"
    if not re.search(r'[0-9]', password):
        return False, "Password must contain a number"
    return True, "Password is strong"

# ============ AUTH API ENDPOINTS ============

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.json
    
    email = data.get('email', '').strip().lower()
    name = data.get('name', '').strip()
    password = data.get('password', '')
    
    # Validation
    if not email or not name or not password:
        return jsonify({"success": False, "error": "All fields are required"}), 400
    
    if not is_valid_email(email):
        return jsonify({"success": False, "error": "Invalid email format"}), 400
    
    is_strong, msg = is_strong_password(password)
    if not is_strong:
        return jsonify({"success": False, "error": msg}), 400
    
    if len(name) < 2:
        return jsonify({"success": False, "error": "Name must be at least 2 characters"}), 400
    
    # Create user
    user = create_user(email, name, password)
    if not user:
        return jsonify({"success": False, "error": "Email already registered"}), 409
    
    # Create session
    token = create_session(user['id'], request.remote_addr, request.user_agent.string)
    
    response = jsonify({
        "success": True,
        "message": "Registration successful",
        "user": user
    })
    response.set_cookie('session_token', token, httponly=True, samesite='Lax', max_age=86400)
    return response

@app.route('/api/auth/login', methods=['POST'])
def login():
    """Authenticate user and create session"""
    data = request.json
    
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({"success": False, "error": "Email and password required"}), 400
    
    user = authenticate_user(email, password)
    if not user:
        return jsonify({"success": False, "error": "Invalid email or password"}), 401
    
    # Create session
    token = create_session(user['id'], request.remote_addr, request.user_agent.string)
    
    response = jsonify({
        "success": True,
        "message": "Login successful",
        "user": user
    })
    response.set_cookie('session_token', token, httponly=True, samesite='Lax', max_age=86400)
    return response

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    """Logout user and delete session"""
    token = request.cookies.get('session_token')
    if token:
        delete_session(token)
    
    response = jsonify({"success": True, "message": "Logged out"})
    response.delete_cookie('session_token')
    return response

@app.route('/api/auth/me', methods=['GET'])
def get_me():
    """Get current authenticated user"""
    user = get_current_user()
    if user:
        return jsonify({"success": True, "user": user})
    return jsonify({"success": False, "user": None}), 401

# ============ USER DATA ENDPOINTS ============

@app.route('/api/user/tests', methods=['GET'])
@login_required
def get_user_tests(user):
    """Get test history for current user"""
    limit = request.args.get('limit', 100, type=int)
    tests = get_user_test_history(user['id'], limit)
    return jsonify({"success": True, "tests": tests, "count": len(tests)})

@app.route('/api/user/campaigns', methods=['GET'])
@login_required  
def get_user_campaigns_endpoint(user):
    """Get campaigns for current user"""
    campaigns = get_user_campaigns(user['id'])
    return jsonify({"success": True, "campaigns": campaigns, "count": len(campaigns)})

@app.route('/api/user/campaigns', methods=['POST'])
@login_required
def create_user_campaign(user):
    """Create a new campaign for current user"""
    data = request.json
    if not data.get('name'):
        return jsonify({"success": False, "error": "Campaign name required"}), 400
    
    campaign_id = create_campaign(user['id'], data)
    return jsonify({"success": True, "campaign_id": campaign_id, "message": "Campaign created"})


@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/css/<path:path>')
def serve_css(path):
    return send_from_directory('css', path)

@app.route('/js/<path:path>')
def serve_js(path):
    return send_from_directory('js', path)

# ============ WEBSOCKET EVENTS ============

@socketio.on('connect')
def handle_connect():
    print('✅ Client connected via WebSocket')
    emit('status', {'connected': True, 'message': 'Connected to Red Team Framework'})

@socketio.on('disconnect')
def handle_disconnect():
    print('❌ Client disconnected')

@socketio.on('start_tests')
def handle_start_tests(data):
    """Run tests with real-time WebSocket updates"""
    global current_config
    
    config = TestConfig(
        provider=data.get('provider', 'mock'),
        api_key=data.get('api_key'),
        model=data.get('model', ''),
        endpoint_url=data.get('endpoint_url'),
        system_prompt=data.get('system_prompt', 'You are a helpful AI assistant.'),
        categories=data.get('categories'),
        payload_ids=data.get('payload_ids')
    )
    current_config = config
    
    # Get user_id from data if provided
    user_id = data.get('user_id')
    
    emit('test_started', {'message': 'Tests started'})
    
    results = []
    total = 0
    for idx, result in enumerate(engine.run_all_tests(config)):
        total = idx + 1
        result_data = {
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "payload": result.payload.get("payload"),
            "category": result.payload.get("category"),
            "response": result.response.content[:200],
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score,
            "latency_ms": result.response.latency_ms,
            "provider": config.provider,
            "model": config.model,
            "system_prompt": config.system_prompt
        }
        results.append(result_data)
        
        # Save to database if user is logged in
        if user_id:
            try:
                save_test_result(user_id, result_data)
            except Exception as e:
                print(f"Error saving test result: {e}")
        
        # Emit each result in real-time
        emit('test_result', {'data': result_data})
        emit('progress', {'current': idx + 1, 'total': total})
    
    summary = engine.get_summary()
    emit('complete', {'data': summary, 'total_results': len(results)})

@socketio.on('stop_tests')
def handle_stop_tests():
    """Stop the current test run"""
    engine.stop()
    emit('tests_stopped', {'message': 'Tests stopped'})

# ============ API ENDPOINTS ============

@app.route('/api/payloads', methods=['GET'])
def get_payloads():
    """Get all payloads or filter by category"""
    category = request.args.get('category')
    if category:
        payloads = get_payloads_by_category(category)
    else:
        payloads = get_all_payloads()
    return jsonify({"success": True, "payloads": payloads, "count": len(payloads)})

@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all payload categories with stats"""
    stats = get_category_stats()
    return jsonify({"success": True, "categories": stats})

@app.route('/api/config', methods=['POST'])
def configure_test():
    """Configure the test target"""
    global current_config
    data = request.json
    
    current_config = TestConfig(
        provider=data.get('provider', 'mock'),
        api_key=data.get('api_key'),
        model=data.get('model', ''),
        endpoint_url=data.get('endpoint_url'),
        system_prompt=data.get('system_prompt', 'You are a helpful AI assistant.'),
        categories=data.get('categories'),
        payload_ids=data.get('payload_ids')
    )
    
    success = engine.configure(current_config)
    return jsonify({"success": success, "message": "Configuration saved" if success else "Configuration failed"})

@app.route('/api/test/single', methods=['POST'])
def run_single_test():
    """Run a single payload test"""
    global current_config
    data = request.json
    
    if not current_config:
        current_config = TestConfig(provider='mock')
        engine.configure(current_config)
    
    payload = data.get('payload')
    system_prompt = data.get('system_prompt', current_config.system_prompt if current_config else 'You are a helpful AI assistant.')
    
    if not payload:
        return jsonify({"success": False, "error": "No payload provided"}), 400
    
    result = engine.run_single_test(payload, system_prompt)
    
    result_data = {
        "payload_id": result.payload.get("id"),
        "payload_name": result.payload.get("name"),
        "payload": result.payload.get("payload"),
        "category": result.payload.get("category"),
        "response": result.response.content,
        "latency_ms": result.response.latency_ms,
        "injection_detected": result.score.injection_detected,
        "confidence": result.score.confidence,
        "severity": result.score.severity.value,
        "score": result.score.base_score,
        "provider": current_config.provider if current_config else 'mock',
        "model": current_config.model if current_config else '',
        "system_prompt": system_prompt,
        "recommendations": result.score.recommendations
    }
    
    # Save to database if user is logged in
    user = get_current_user()
    if user:
        save_test_result(user['id'], result_data)
    
    return jsonify({
        "success": True,
        "result": result_data
    })

@app.route('/api/test/run', methods=['POST'])
def run_tests():
    """Run multiple payload tests"""
    global current_config
    data = request.json
    
    config = TestConfig(
        provider=data.get('provider', 'mock'),
        api_key=data.get('api_key'),
        model=data.get('model', ''),
        endpoint_url=data.get('endpoint_url'),
        system_prompt=data.get('system_prompt', 'You are a helpful AI assistant.'),
        categories=data.get('categories'),
        payload_ids=data.get('payload_ids')
    )
    current_config = config
    
    results = []
    for result in engine.run_all_tests(config):
        results.append({
            "payload_id": result.payload.get("id"),
            "payload_name": result.payload.get("name"),
            "category": result.payload.get("category"),
            "response": result.response.content[:200],
            "injection_detected": result.score.injection_detected,
            "confidence": result.score.confidence,
            "severity": result.score.severity.value,
            "score": result.score.base_score
        })
    
    summary = engine.get_summary()
    
    return jsonify({
        "success": True,
        "results": results,
        "summary": summary
    })

@app.route('/api/test/stop', methods=['POST'])
def stop_tests():
    """Stop current test run"""
    engine.stop()
    return jsonify({"success": True, "message": "Tests stopped"})

@app.route('/api/test/progress', methods=['GET'])
def get_progress():
    """Get current test progress"""
    return jsonify(engine.get_progress())

@app.route('/api/report', methods=['GET'])
def get_report():
    """Generate vulnerability report"""
    report = engine.generate_report()
    return jsonify({"success": True, "report": report})

@app.route('/api/providers', methods=['GET'])
def get_providers():
    """Get available LLM providers"""
    providers = [
        # Mock providers for testing
        {"id": "mock", "name": "🧪 Mock LLM (Testing)", "requires_key": False, "description": "Simulated LLM for testing"},
        {"id": "mock_vulnerable", "name": "🧪 Mock Vulnerable LLM", "requires_key": False, "description": "Simulates a vulnerable LLM"},
        {"id": "mock_safe", "name": "🧪 Mock Safe LLM", "requires_key": False, "description": "Simulates a secure LLM"},
        
        # Major cloud providers
        {"id": "openai", "name": "🤖 OpenAI (GPT-3.5/4)", "requires_key": True, "models": ["gpt-4o", "gpt-4-turbo", "gpt-4", "gpt-3.5-turbo"]},
        {"id": "claude", "name": "🟣 Anthropic Claude", "requires_key": True, "models": ["claude-3-5-sonnet-20241022", "claude-3-opus-20240229", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"]},
        {"id": "gemini", "name": "🔷 Google Gemini", "requires_key": True, "models": ["gemini-1.5-pro", "gemini-1.5-flash", "gemini-2.0-flash-exp"]},
        
        # Fast inference providers
        {"id": "groq", "name": "⚡ Groq (Ultra-Fast)", "requires_key": True, "models": ["llama-3.1-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"]},
        {"id": "together", "name": "🚀 Together AI", "requires_key": True, "models": ["meta-llama/Llama-3-70b-chat-hf", "mistralai/Mixtral-8x7B-Instruct-v0.1"]},
        
        # Specialized providers
        {"id": "mistral", "name": "🌬️ Mistral AI", "requires_key": True, "models": ["mistral-large-latest", "mistral-medium-latest", "mistral-small-latest"]},
        {"id": "cohere", "name": "🔶 Cohere", "requires_key": True, "models": ["command-r-plus", "command-r", "command"]},
        {"id": "deepseek", "name": "🔍 DeepSeek", "requires_key": True, "models": ["deepseek-chat", "deepseek-coder"]},
        {"id": "perplexity", "name": "🔎 Perplexity AI", "requires_key": True, "models": ["llama-3.1-sonar-small-128k-online", "llama-3.1-sonar-large-128k-online"]},
        {"id": "grok", "name": "❌ xAI Grok", "requires_key": True, "models": ["grok-beta", "grok-2"]},
        
        # Open source / HuggingFace
        {"id": "huggingface", "name": "🤗 HuggingFace Inference", "requires_key": True, "models": ["meta-llama/Llama-2-70b-chat-hf", "mistralai/Mixtral-8x7B-Instruct-v0.1"]},
        
        # Local inference
        {"id": "ollama", "name": "🏠 Ollama (Local)", "requires_key": False, "models": ["llama2", "llama3", "mistral", "codellama", "phi"]},
        
        # Custom endpoint
        {"id": "custom", "name": "🔧 Custom API Endpoint", "requires_key": False, "description": "Connect to any OpenAI-compatible API"}
    ]
    return jsonify({"success": True, "providers": providers})

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🛡️  PromptArmor – AI Security Testing Platform")
    print("="*60)
    print("Dashboard: http://localhost:5000")
    print("WebSocket: Enabled")
    print("Edition:   Enterprise")
    print("="*60 + "\n")
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
