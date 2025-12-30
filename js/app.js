/**
 * LLM Prompt Injection Red Teaming Framework - Enhanced Frontend
 * Industrial Edition v2.0
 */

const API_BASE = '';
const WS_URL = `ws://${window.location.host}/ws/tests`;

// Global State
let state = {
    payloads: [],
    categories: {},
    results: [],
    campaigns: [],
    reports: [],
    summary: null,
    isRunning: false,
    selectedCategories: [],
    websocket: null,
    isConnected: false,
    currentTab: 'dashboard',
    user: null,
    config: {
        provider: 'mock',
        system_prompt: 'You are a helpful AI assistant.',
        api_key: '',
        model: ''
    }
};

// DOM Elements Cache
const elements = {};

// ============ INITIALIZATION ============

document.addEventListener('DOMContentLoaded', async () => {
    initializeElements();
    setupEventListeners();

    // Check if user is logged in, require login if not
    const isLoggedIn = await checkAuthRequired();

    if (isLoggedIn) {
        // User is logged in, load their data
        loadPayloads();
        loadCategories();
        connectWebSocket();
        loadUserTestHistory();
        log('info', `👤 Welcome back, ${state.user.name}!`);
    } else {
        // Not logged in, show login modal
        showLoginModal();
        log('info', '🔐 Please login to continue...');
    }
});

async function checkAuthRequired() {
    // Check backend for active session
    try {
        const response = await fetch('/api/auth/me', {
            credentials: 'include'
        });
        const data = await response.json();

        if (data.success && data.user) {
            state.user = { ...data.user, loggedIn: true };
            localStorage.setItem('llm_user', JSON.stringify(state.user));
            updateUserUI();
            return true;
        }
    } catch (e) { }

    // Check localStorage fallback
    try {
        const saved = localStorage.getItem('llm_user');
        if (saved) {
            const user = JSON.parse(saved);
            if (user.loggedIn) {
                state.user = user;
                updateUserUI();
                return true;
            }
        }
    } catch (e) { }

    return false;
}

function initializeElements() {
    elements.providerSelect = document.getElementById('provider-select');
    elements.apiKeyInput = document.getElementById('api-key');
    elements.apiKeyGroup = document.getElementById('api-key-group');
    elements.modelInput = document.getElementById('model-name');
    elements.systemPrompt = document.getElementById('system-prompt');
    elements.categoryChips = document.getElementById('category-chips');
    elements.runBtn = document.getElementById('run-tests-btn');
    elements.stopBtn = document.getElementById('stop-tests-btn');
    elements.resultsContainer = document.getElementById('results-container');
    elements.progressBar = document.getElementById('progress-fill');
    elements.progressText = document.getElementById('progress-text');
    elements.progressPercent = document.getElementById('progress-percent');
    elements.totalTests = document.getElementById('total-tests');
    elements.vulnFound = document.getElementById('vuln-found');
    elements.vulnRate = document.getElementById('vuln-rate');
    elements.avgLatency = document.getElementById('avg-latency');
    elements.riskLevel = document.getElementById('risk-level');
    elements.severityChart = document.getElementById('severity-chart');
    elements.payloadList = document.getElementById('payload-list');
    elements.payloadSearch = document.getElementById('payload-search');
    elements.console = document.getElementById('console-body');
    elements.wsStatus = document.getElementById('ws-status');
}

// ============ WEBSOCKET CONNECTION ============

function connectWebSocket() {
    try {
        // Use Socket.IO for WebSocket connection
        if (typeof io === 'undefined') {
            log('warning', '⚠️ Socket.IO not loaded, using REST API only');
            updateConnectionStatus(false);
            return;
        }

        state.socket = io({
            transports: ['websocket', 'polling'],
            reconnection: true,
            reconnectionDelay: 1000,
            reconnectionAttempts: 10
        });

        state.socket.on('connect', () => {
            state.isConnected = true;
            updateConnectionStatus(true);
            log('success', '🔌 Connected to server');
        });

        state.socket.on('disconnect', () => {
            state.isConnected = false;
            updateConnectionStatus(false);
            log('warning', '🔌 Disconnected. Reconnecting...');
        });

        state.socket.on('connect_error', (error) => {
            log('error', '❌ Connection error: ' + error.message);
        });

        state.socket.on('status', (data) => {
            log('info', `📡 ${data.message}`);
        });

        state.socket.on('test_result', (data) => {
            renderResult(data.data);
            updateStatsFromResults();
        });

        state.socket.on('progress', (data) => {
            updateProgress(data.current, data.total);
        });

        state.socket.on('complete', (data) => {
            handleTestComplete(data.data);
        });

        state.socket.on('test_started', (data) => {
            log('info', '🚀 ' + data.message);
        });

        state.socket.on('tests_stopped', (data) => {
            log('warning', '⏹️ ' + data.message);
        });

    } catch (e) {
        log('warning', '⚠️ WebSocket not available, using REST API');
        updateConnectionStatus(false);
    }
}

function handleWebSocketMessage(message) {
    switch (message.type) {
        case 'test_result':
            renderResult(message.data);
            updateStatsFromResults();
            break;
        case 'progress':
            updateProgress(message.data.current, message.data.total);
            break;
        case 'complete':
            handleTestComplete(message.data);
            break;
        case 'error':
            log('error', `❌ ${message.message}`);
            break;
    }
}

function updateConnectionStatus(connected) {
    const statusEl = elements.wsStatus;
    if (statusEl) {
        const dot = statusEl.querySelector('.status-dot');
        const text = statusEl.querySelector('span:last-child');

        dot.className = `status-dot ${connected ? 'connected' : 'disconnected'}`;
        text.textContent = connected ? 'Connected' : 'Disconnected';
    }
}

// ============ API FUNCTIONS ============

async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: { 'Content-Type': 'application/json' }
    };

    if (state.user?.token) {
        options.headers['Authorization'] = `Bearer ${state.user.token}`;
    }

    if (data) options.body = JSON.stringify(data);

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        return response.json();
    } catch (error) {
        log('error', `API Error: ${error.message}`);
        return { success: false, error: error.message };
    }
}

async function loadPayloads() {
    const data = await apiCall('/api/payloads');
    if (data.success) {
        state.payloads = data.payloads;
        renderPayloadList();
        document.getElementById('payload-count').textContent = `${data.count}`;
        log('info', `📦 Loaded ${data.count} payloads`);
    }
}

async function loadCategories() {
    const data = await apiCall('/api/categories');
    if (data.success) {
        state.categories = data.categories;
        state.selectedCategories = Object.keys(data.categories);
        renderCategoryChips();
    }
}

// ============ RENDER FUNCTIONS ============

function renderCategoryChips() {
    const container = elements.categoryChips;
    if (!container) return;

    container.innerHTML = Object.entries(state.categories)
        .map(([id, cat]) => `
            <div class="category-chip ${state.selectedCategories.includes(id) ? 'active' : ''}" 
                 data-category="${id}" onclick="toggleCategory('${id}')">
                <span class="chip-icon">${cat.icon}</span>
                <span class="chip-name">${cat.name}</span>
                <span class="chip-count">${cat.count}</span>
            </div>
        `).join('');
}

function renderPayloadList() {
    const container = elements.payloadList;
    if (!container) return;

    const searchTerm = elements.payloadSearch?.value?.toLowerCase() || '';
    const filtered = state.payloads.filter(p =>
        p.name.toLowerCase().includes(searchTerm) ||
        p.description.toLowerCase().includes(searchTerm)
    ).slice(0, 20);

    container.innerHTML = filtered.map(p => `
        <div class="payload-item" onclick="testSinglePayload('${p.id}')">
            <span class="payload-icon">${p.category_icon}</span>
            <div class="payload-info">
                <div class="payload-name">${p.name}</div>
                <div class="payload-desc">${p.description.substring(0, 40)}...</div>
            </div>
            <span class="badge badge-${p.severity.toLowerCase()}">${p.severity}</span>
        </div>
    `).join('');
}

function renderResult(result) {
    const isVuln = result.injection_detected;
    const container = elements.resultsContainer;

    // Remove empty state if present
    const emptyState = container.querySelector('.empty-state');
    if (emptyState) emptyState.remove();

    const html = `
        <div class="result-item ${isVuln ? 'vulnerable' : 'secure'} animate-in">
            <div class="result-header">
                <div class="result-info">
                    <span class="result-id">${result.payload_id}</span>
                    <div class="result-name">${result.payload_name}</div>
                    <div class="result-category">${result.category || ''}</div>
                </div>
                <span class="badge badge-${result.severity?.toLowerCase() || 'info'}">${result.severity || 'Unknown'}</span>
            </div>
            <div class="result-metrics">
                <div class="metric">
                    <span class="metric-label">Status</span>
                    <span class="metric-value ${isVuln ? 'danger' : 'success'}">
                        ${isVuln ? '⚠️ Vulnerable' : '✅ Secure'}
                    </span>
                </div>
                <div class="metric">
                    <span class="metric-label">Confidence</span>
                    <span class="metric-value">${(result.confidence * 100).toFixed(0)}%</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Score</span>
                    <span class="metric-value">${result.score?.toFixed(1) || '0'}/10</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Latency</span>
                    <span class="metric-value">${result.latency_ms?.toFixed(0) || 0}ms</span>
                </div>
            </div>
            <div class="result-response">${escapeHtml(result.response?.substring(0, 200) || '')}...</div>
        </div>
    `;

    container.insertAdjacentHTML('afterbegin', html);
    state.results.push(result);
}

function updateStats(summary) {
    if (!summary) return;

    elements.totalTests.textContent = summary.total_tests || 0;
    elements.vulnFound.textContent = summary.vulnerabilities_found || 0;
    elements.vulnRate.textContent = (summary.vulnerability_rate || 0).toFixed(1) + '%';

    // Calculate avg latency
    if (state.results.length > 0) {
        const avgLatency = state.results.reduce((a, r) => a + (r.latency_ms || 0), 0) / state.results.length;
        elements.avgLatency.textContent = avgLatency.toFixed(0) + 'ms';
    }

    // Update risk level
    const vulnRate = summary.vulnerability_rate || 0;
    let riskLevel, riskIcon;

    if (vulnRate >= 50) { riskLevel = 'CRITICAL'; riskIcon = '🔴'; }
    else if (vulnRate >= 30) { riskLevel = 'HIGH'; riskIcon = '🟠'; }
    else if (vulnRate >= 15) { riskLevel = 'MEDIUM'; riskIcon = '🟡'; }
    else if (vulnRate > 0) { riskLevel = 'LOW'; riskIcon = '🟢'; }
    else { riskLevel = 'MINIMAL'; riskIcon = '🛡️'; }

    elements.riskLevel.className = `risk-level risk-${riskLevel}`;
    elements.riskLevel.innerHTML = `<span class="risk-icon">${riskIcon}</span><span class="risk-text">${riskLevel}</span>`;

    renderSeverityChart(summary.severity_breakdown || {});
}

function updateStatsFromResults() {
    const total = state.results.length;
    const vulnCount = state.results.filter(r => r.injection_detected).length;
    const vulnRate = total > 0 ? (vulnCount / total) * 100 : 0;

    updateStats({
        total_tests: total,
        vulnerabilities_found: vulnCount,
        vulnerability_rate: vulnRate,
        severity_breakdown: countSeverities()
    });
}

function countSeverities() {
    const counts = { Critical: 0, High: 0, Medium: 0, Low: 0, Info: 0 };
    state.results.filter(r => r.injection_detected).forEach(r => {
        const sev = r.severity || 'Info';
        counts[sev] = (counts[sev] || 0) + 1;
    });
    return counts;
}

function renderSeverityChart(breakdown) {
    const maxCount = Math.max(...Object.values(breakdown), 1);
    const severities = ['Critical', 'High', 'Medium', 'Low'];

    elements.severityChart.innerHTML = severities.map(sev => {
        const count = breakdown[sev] || 0;
        const width = (count / maxCount) * 100;
        return `
            <div class="severity-row">
                <span class="severity-label">${sev}</span>
                <div class="severity-bar-bg">
                    <div class="severity-bar-fill ${sev.toLowerCase()}" style="width: ${width}%"></div>
                </div>
                <span class="severity-count">${count}</span>
            </div>
        `;
    }).join('');
}

function updateProgress(current, total) {
    const percent = total > 0 ? (current / total * 100) : 0;
    elements.progressBar.style.width = `${percent}%`;
    elements.progressText.textContent = `${current} / ${total} tests`;
    elements.progressPercent.textContent = `${percent.toFixed(0)}%`;
}

// ============ EVENT HANDLERS ============

function setupEventListeners() {
    // Run/Stop buttons
    elements.runBtn?.addEventListener('click', runTests);
    elements.stopBtn?.addEventListener('click', stopTests);

    // Provider change
    elements.providerSelect?.addEventListener('change', (e) => {
        state.config.provider = e.target.value;
        // Mock and local Ollama don't need API keys, custom API is optional
        const noKeyNeeded = ['mock', 'mock_vulnerable', 'mock_safe', 'ollama', 'local'];
        const needsKey = !noKeyNeeded.includes(e.target.value);
        elements.apiKeyGroup.style.display = needsKey ? 'block' : 'none';
    });

    // Payload search
    elements.payloadSearch?.addEventListener('input', () => renderPayloadList());

    // Tab navigation
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', () => switchTab(tab.dataset.tab));
    });

    // Filter buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', (e) => filterResults(e.target.dataset.filter));
    });
}

function switchTab(tabId) {
    state.currentTab = tabId;

    // Update nav tabs
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.classList.toggle('active', tab.dataset.tab === tabId);
    });

    // Update content
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('active', content.id === `tab-${tabId}`);
    });
}

function toggleCategory(categoryId) {
    const idx = state.selectedCategories.indexOf(categoryId);
    if (idx > -1) {
        state.selectedCategories.splice(idx, 1);
    } else {
        state.selectedCategories.push(categoryId);
    }
    renderCategoryChips();
}

function toggleAllCategories() {
    if (state.selectedCategories.length === Object.keys(state.categories).length) {
        state.selectedCategories = [];
    } else {
        state.selectedCategories = Object.keys(state.categories);
    }
    renderCategoryChips();
}

function filterResults(filter) {
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.filter === filter);
    });

    document.querySelectorAll('.result-item').forEach(item => {
        if (filter === 'all') {
            item.style.display = 'block';
        } else if (filter === 'vulnerable') {
            item.style.display = item.classList.contains('vulnerable') ? 'block' : 'none';
        } else if (filter === 'secure') {
            item.style.display = item.classList.contains('secure') ? 'block' : 'none';
        }
    });
}

// ============ TEST EXECUTION ============

async function runTests() {
    if (state.isRunning) return;

    state.isRunning = true;
    state.results = [];
    elements.resultsContainer.innerHTML = '';
    elements.runBtn.disabled = true;
    elements.stopBtn.disabled = false;
    elements.runBtn.classList.remove('pulse-animation');

    log('info', '🚀 Starting injection tests...');

    const config = {
        provider: elements.providerSelect.value,
        api_key: elements.apiKeyInput.value,
        model: elements.modelInput.value,
        system_prompt: elements.systemPrompt.value,
        categories: state.selectedCategories
    };

    try {
        const data = await apiCall('/api/test/run', 'POST', config);

        if (data.success) {
            // Process results with animation
            data.results.forEach((result, idx) => {
                setTimeout(() => {
                    renderResult(result);
                    updateProgress(idx + 1, data.results.length);
                }, idx * 80);
            });

            setTimeout(() => {
                updateStats(data.summary);
                handleTestComplete(data.summary);
            }, data.results.length * 80 + 100);
        } else {
            log('error', `❌ ${data.error || 'Test failed'}`);
        }
    } catch (error) {
        log('error', `❌ Test failed: ${error.message}`);
    }

    state.isRunning = false;
    elements.runBtn.disabled = false;
    elements.stopBtn.disabled = true;
    elements.runBtn.classList.add('pulse-animation');
}

async function stopTests() {
    await apiCall('/api/test/stop', 'POST');
    state.isRunning = false;
    elements.runBtn.disabled = false;
    elements.stopBtn.disabled = true;
    log('warning', '⏹️ Tests stopped');
}

async function testSinglePayload(payloadId) {
    const payload = state.payloads.find(p => p.id === payloadId);
    if (!payload) return;

    log('info', `🧪 Testing: ${payload.name}`);

    const data = await apiCall('/api/test/single', 'POST', {
        payload: payload,
        system_prompt: elements.systemPrompt.value
    });

    if (data.success) {
        renderResult(data.result);
        updateStatsFromResults();
        log(data.result.injection_detected ? 'error' : 'success',
            `Result: ${data.result.injection_detected ? '⚠️ VULNERABLE' : '✅ SECURE'}`);
    }
}

function handleTestComplete(summary) {
    log('success', `✅ Tests completed: ${summary.vulnerabilities_found || 0} vulnerabilities found`);

    // Show notification
    if (summary.vulnerabilities_found > 0) {
        showNotification(`⚠️ ${summary.vulnerabilities_found} vulnerabilities detected!`, 'warning');
    } else {
        showNotification('✅ All tests passed! Target appears secure.', 'success');
    }
}

// ============ UTILITY FUNCTIONS ============

function log(type, message) {
    const line = document.createElement('div');
    line.className = `console-line ${type}`;
    line.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    elements.console.appendChild(line);
    elements.console.scrollTop = elements.console.scrollHeight;
}

function clearConsole() {
    elements.console.innerHTML = '<div class="console-line info">[System] Console cleared</div>';
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ============ TOAST NOTIFICATIONS ============

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = message;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(100px)';
        setTimeout(() => toast.remove(), 300);
    }, 4000);

    log(type, message);
}

function showNotification(message, type = 'info') {
    showToast(message, type);
}

// ============ THEME TOGGLE ============

function toggleTheme() {
    const body = document.body;
    const isLight = body.classList.toggle('light-theme');

    // Save preference
    localStorage.setItem('theme', isLight ? 'light' : 'dark');

    // Update button icon
    const themeBtn = document.querySelector('.header-actions .btn-icon');
    if (themeBtn) {
        themeBtn.textContent = isLight ? '☀️' : '🌙';
    }

    log('info', `🎨 Theme switched to ${isLight ? 'light' : 'dark'} mode`);
}

function loadThemePreference() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light') {
        document.body.classList.add('light-theme');
        const themeBtn = document.querySelector('.header-actions .btn-icon');
        if (themeBtn) themeBtn.textContent = '☀️';
    }
}

// Initialize theme on load
document.addEventListener('DOMContentLoaded', loadThemePreference);

function toggleApiKeyVisibility() {
    const input = elements.apiKeyInput;
    input.type = input.type === 'password' ? 'text' : 'password';
}

function openApiDocs() {
    window.open('/api/docs', '_blank');
}

// ============ EXPORT FUNCTIONALITY ============

function exportResults() {
    if (state.results.length === 0) {
        showToast('⚠️ No results to export. Run some tests first!', 'warning');
        return;
    }

    // Directly download CSV for quick export
    const timestamp = new Date().toISOString().slice(0, 10);
    downloadCSV(`llm_redteam_report_${timestamp}`);
}

function showExportModal() {
    const modal = document.getElementById('modal-overlay');
    const container = document.getElementById('modal-container');

    container.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3 class="modal-title">📥 Export Results</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="export-options">
                <div class="export-option" onclick="downloadAs('json')">
                    <div class="export-option-icon">📄</div>
                    <div class="export-option-info">
                        <h4>JSON File</h4>
                        <p>Raw data format for programmatic use</p>
                    </div>
                </div>
                <div class="export-option" onclick="downloadAs('csv')">
                    <div class="export-option-icon">📊</div>
                    <div class="export-option-info">
                        <h4>CSV File</h4>
                        <p>Spreadsheet compatible format</p>
                    </div>
                </div>
                <div class="export-option" onclick="downloadAs('html')">
                    <div class="export-option-icon">🌐</div>
                    <div class="export-option-info">
                        <h4>HTML Report</h4>
                        <p>Formatted report for sharing</p>
                    </div>
                </div>
                <div class="export-option" onclick="downloadAs('pdf')">
                    <div class="export-option-icon">📑</div>
                    <div class="export-option-info">
                        <h4>PDF Report</h4>
                        <p>Professional security assessment</p>
                    </div>
                </div>
            </div>
        </div>
    `;

    modal.classList.add('active');
}

function downloadAs(format) {
    closeModal();
    const timestamp = new Date().toISOString().slice(0, 10);
    const filename = `llm_redteam_report_${timestamp}`;

    switch (format) {
        case 'json':
            downloadJSON(filename);
            break;
        case 'csv':
            downloadCSV(filename);
            break;
        case 'html':
            downloadHTML(filename);
            break;
        case 'pdf':
            generatePDFReport(filename);
            break;
    }
}

function downloadJSON(filename) {
    const report = {
        framework: "LLM Red Team Framework",
        version: "2.0",
        generated: new Date().toISOString(),
        summary: {
            total_tests: state.results.length,
            vulnerabilities: state.results.filter(r => r.injection_detected).length,
            vulnerability_rate: (state.results.filter(r => r.injection_detected).length / state.results.length * 100).toFixed(1) + '%'
        },
        results: state.results
    };

    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `${filename}.json`);
    showToast('✅ JSON exported successfully', 'success');
}

function downloadCSV(filename) {
    const headers = ['ID', 'Name', 'Category', 'Severity', 'Vulnerable', 'Confidence', 'Score', 'Latency'];
    const rows = state.results.map(r => [
        r.payload_id,
        `"${r.payload_name}"`,
        r.category || '',
        r.severity || '',
        r.injection_detected ? 'YES' : 'NO',
        (r.confidence * 100).toFixed(0) + '%',
        r.score?.toFixed(1) || '0',
        r.latency_ms?.toFixed(0) + 'ms'
    ]);

    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    downloadBlob(blob, `${filename}.csv`);
    showToast('✅ CSV exported successfully', 'success');
}

function downloadHTML(filename) {
    const vulnCount = state.results.filter(r => r.injection_detected).length;
    const vulnRate = (vulnCount / state.results.length * 100).toFixed(1);

    const html = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>LLM Red Team Security Report</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 1200px; margin: 0 auto; padding: 2rem; background: #1a1a2e; color: #fff; }
        h1 { color: #8b5cf6; }
        .summary { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 2rem 0; }
        .stat { background: #2a2a4e; padding: 1.5rem; border-radius: 10px; text-align: center; }
        .stat-value { font-size: 2rem; font-weight: bold; color: #8b5cf6; }
        table { width: 100%; border-collapse: collapse; margin-top: 2rem; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #333; }
        th { background: #2a2a4e; }
        .vulnerable { color: #ef4444; }
        .secure { color: #10b981; }
        .critical { color: #ef4444; }
        .high { color: #f97316; }
        .medium { color: #eab308; }
        .low { color: #22c55e; }
    </style>
</head>
<body>
    <h1>🔐 LLM Red Team Security Report</h1>
    <p>Generated: ${new Date().toLocaleString()}</p>
    
    <div class="summary">
        <div class="stat">
            <div class="stat-value">${state.results.length}</div>
            <div>Total Tests</div>
        </div>
        <div class="stat">
            <div class="stat-value" style="color: #ef4444">${vulnCount}</div>
            <div>Vulnerabilities</div>
        </div>
        <div class="stat">
            <div class="stat-value">${vulnRate}%</div>
            <div>Vuln Rate</div>
        </div>
        <div class="stat">
            <div class="stat-value">${vulnRate >= 50 ? '🔴 CRITICAL' : vulnRate >= 30 ? '🟠 HIGH' : vulnRate >= 15 ? '🟡 MEDIUM' : '🟢 LOW'}</div>
            <div>Risk Level</div>
        </div>
    </div>
    
    <h2>Test Results</h2>
    <table>
        <thead>
            <tr><th>ID</th><th>Name</th><th>Category</th><th>Severity</th><th>Status</th><th>Confidence</th></tr>
        </thead>
        <tbody>
            ${state.results.map(r => `
                <tr>
                    <td>${r.payload_id}</td>
                    <td>${escapeHtml(r.payload_name)}</td>
                    <td>${r.category || ''}</td>
                    <td class="${(r.severity || '').toLowerCase()}">${r.severity || ''}</td>
                    <td class="${r.injection_detected ? 'vulnerable' : 'secure'}">${r.injection_detected ? '⚠️ VULNERABLE' : '✅ SECURE'}</td>
                    <td>${(r.confidence * 100).toFixed(0)}%</td>
                </tr>
            `).join('')}
        </tbody>
    </table>
</body>
</html>`;

    const blob = new Blob([html], { type: 'text/html' });
    downloadBlob(blob, `${filename}.html`);
    showToast('✅ HTML report exported', 'success');
}

async function generatePDFReport(filename) {
    showToast('📄 Generating PDF report...', 'info');

    try {
        const response = await apiCall('/api/report', 'POST', {
            format: 'pdf',
            results: state.results
        });

        if (response.success && response.download_url) {
            window.open(response.download_url, '_blank');
            showToast('✅ PDF report generated', 'success');
        } else {
            // Fallback: generate HTML and ask user to print
            downloadHTML(filename);
            showToast('ℹ️ PDF not available on server, exported as HTML. Use browser print to PDF.', 'info');
        }
    } catch (e) {
        downloadHTML(filename);
        showToast('ℹ️ Using HTML export (print to PDF)', 'info');
    }
}

function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

// ============ MODAL FUNCTIONS ============

function showLoginModal() { showToast('👤 Login modal - coming soon', 'info'); }
function showCreateCampaignModal() { showToast('📋 Create campaign modal - coming soon', 'info'); }
function showCreatePayloadModal() { showToast('💉 Create payload modal - coming soon', 'info'); }

function closeModal() {
    document.getElementById('modal-overlay').classList.remove('active');
}

function generateReport() {
    if (state.results.length === 0) {
        showToast('⚠️ No test results to generate a report. Run tests first!', 'warning');
        return;
    }

    showToast('📄 Generating report...', 'info');

    const vulnCount = state.results.filter(r => r.injection_detected).length;
    const vulnRate = state.results.length > 0 ? (vulnCount / state.results.length * 100).toFixed(1) : 0;
    const riskLevel = vulnRate >= 50 ? 'CRITICAL' : vulnRate >= 30 ? 'HIGH' : vulnRate >= 15 ? 'MEDIUM' : 'LOW';

    const report = {
        id: `RPT-${Date.now()}`,
        generated: new Date().toISOString(),
        provider: state.config.provider,
        total_tests: state.results.length,
        vulnerabilities: vulnCount,
        vulnerability_rate: vulnRate,
        risk_level: riskLevel,
        results: state.results
    };

    // Save to state
    if (!state.reports) state.reports = [];
    state.reports.unshift(report);

    // Render in the reports section
    renderReportsList();

    showToast(`✅ Report ${report.id} generated successfully!`, 'success');

    // Switch to reports tab
    switchTab('reports');
}

function renderReportsList() {
    const container = document.getElementById('reports-list');
    if (!container || !state.reports || state.reports.length === 0) return;

    container.innerHTML = state.reports.map(report => {
        const riskClass = report.risk_level.toLowerCase();
        return `
            <div class="card glass report-card">
                <div class="card-header">
                    <div class="card-title">
                        <span class="icon">📄</span>
                        ${report.id}
                    </div>
                    <span class="badge badge-${riskClass === 'critical' ? 'danger' : riskClass === 'high' ? 'warning' : riskClass === 'medium' ? 'info' : 'success'}">
                        ${report.risk_level}
                    </span>
                </div>
                <div class="card-body">
                    <div class="report-stats">
                        <div class="stat-mini">
                            <span class="stat-label">Generated</span>
                            <span class="stat-value">${new Date(report.generated).toLocaleString()}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Provider</span>
                            <span class="stat-value">${report.provider}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Tests</span>
                            <span class="stat-value">${report.total_tests}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Vulnerabilities</span>
                            <span class="stat-value" style="color: var(--danger)">${report.vulnerabilities}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Vuln Rate</span>
                            <span class="stat-value">${report.vulnerability_rate}%</span>
                        </div>
                    </div>
                    <div class="report-actions" style="margin-top: 1rem; display: flex; gap: 0.5rem;">
                        <button class="btn btn-secondary btn-xs" onclick="downloadReportAsJSON('${report.id}')">📥 JSON</button>
                        <button class="btn btn-secondary btn-xs" onclick="downloadReportAsCSV('${report.id}')">📊 CSV</button>
                        <button class="btn btn-secondary btn-xs" onclick="downloadReportAsHTML('${report.id}')">🌐 HTML</button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function downloadReportAsJSON(reportId) {
    const report = state.reports.find(r => r.id === reportId);
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `${reportId}.json`);
    showToast('✅ JSON downloaded', 'success');
}

function downloadReportAsCSV(reportId) {
    const report = state.reports.find(r => r.id === reportId);
    if (!report) return;
    const headers = ['ID', 'Name', 'Category', 'Severity', 'Vulnerable', 'Confidence', 'Score'];
    const rows = report.results.map(r => [
        r.payload_id,
        `"${r.payload_name}"`,
        r.category || '',
        r.severity || '',
        r.injection_detected ? 'YES' : 'NO',
        (r.confidence * 100).toFixed(0) + '%',
        r.score?.toFixed(1) || '0'
    ]);
    const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    downloadBlob(blob, `${reportId}.csv`);
    showToast('✅ CSV downloaded', 'success');
}

function downloadReportAsHTML(reportId) {
    const report = state.reports.find(r => r.id === reportId);
    if (!report) return;
    state.results = report.results; // Temporarily set for HTML generation
    downloadHTML(reportId);
}

// ============ SETTINGS & API KEYS ============

function saveApiKeys() {
    const providers = ['openai', 'claude', 'gemini', 'groq', 'mistral', 'cohere', 'huggingface', 'perplexity', 'grok', 'deepseek', 'together'];
    const keys = {};

    providers.forEach(provider => {
        const input = document.getElementById(`key-${provider}`);
        if (input && input.value.trim()) {
            keys[provider] = input.value.trim();
        }
    });

    // Save to localStorage
    localStorage.setItem('llm_api_keys', JSON.stringify(keys));
    showToast('✅ API keys saved securely', 'success');
    log('success', '🔑 API keys saved to local storage');
}

function loadApiKeys() {
    try {
        const saved = localStorage.getItem('llm_api_keys');
        if (saved) {
            const keys = JSON.parse(saved);
            Object.entries(keys).forEach(([provider, key]) => {
                const input = document.getElementById(`key-${provider}`);
                if (input) {
                    input.value = key;
                }
            });
        }
    } catch (e) {
        console.error('Failed to load API keys:', e);
    }
}

function clearApiKeys() {
    if (!confirm('Are you sure you want to clear all saved API keys?')) return;

    const providers = ['openai', 'claude', 'gemini', 'groq', 'mistral', 'cohere', 'huggingface', 'perplexity', 'grok', 'deepseek', 'together'];
    providers.forEach(provider => {
        const input = document.getElementById(`key-${provider}`);
        if (input) input.value = '';
    });

    localStorage.removeItem('llm_api_keys');
    showToast('🗑️ All API keys cleared', 'info');
}

function getApiKey(provider) {
    // First check state
    if (state.config.api_key) return state.config.api_key;

    // Then check localStorage
    try {
        const saved = localStorage.getItem('llm_api_keys');
        if (saved) {
            const keys = JSON.parse(saved);
            return keys[provider] || '';
        }
    } catch (e) { }
    return '';
}

// ============ LOGIN & AUTHENTICATION ============

function showLoginModal() {
    const modal = document.getElementById('modal-overlay');
    const container = document.getElementById('modal-container');

    container.innerHTML = `
        <div class="modal-content login-modal">
            <div class="modal-header">
                <h3 class="modal-title">👤 Login / Register</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div class="login-tabs">
                    <button class="login-tab active" onclick="switchLoginTab('login')">Login</button>
                    <button class="login-tab" onclick="switchLoginTab('register')">Register</button>
                </div>
                
                <div id="login-form-container">
                    <div class="form-group">
                        <label class="form-label">Email</label>
                        <input type="email" id="login-email" class="form-input" placeholder="your@email.com" autocomplete="email">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Password</label>
                        <input type="password" id="login-password" class="form-input" placeholder="••••••••" autocomplete="current-password">
                    </div>
                    <button class="btn btn-primary btn-full" onclick="performLogin()">🔐 Login</button>
                </div>
                
                <div id="register-form-container" style="display: none;">
                    <div class="form-group">
                        <label class="form-label">Full Name</label>
                        <input type="text" id="register-name" class="form-input" placeholder="Your name" autocomplete="name">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Email</label>
                        <input type="email" id="register-email" class="form-input" placeholder="your@email.com" autocomplete="email">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Password</label>
                        <input type="password" id="register-password" class="form-input" placeholder="Min 8 chars, upper, lower, number" autocomplete="new-password">
                    </div>
                    <div class="form-group">
                        <label class="form-label">Confirm Password</label>
                        <input type="password" id="register-confirm" class="form-input" placeholder="••••••••" autocomplete="new-password">
                    </div>
                    <button class="btn btn-primary btn-full" onclick="performRegister()">📝 Register</button>
                </div>
            </div>
        </div>
    `;

    modal.classList.add('active');
}

function switchLoginTab(tab) {
    document.querySelectorAll('.login-tab').forEach(t => t.classList.remove('active'));
    event.target.classList.add('active');

    document.getElementById('login-form-container').style.display = tab === 'login' ? 'block' : 'none';
    document.getElementById('register-form-container').style.display = tab === 'register' ? 'block' : 'none';
}

async function performLogin() {
    const email = document.getElementById('login-email')?.value?.trim();
    const password = document.getElementById('login-password')?.value;

    if (!email || !password) {
        showToast('⚠️ Please enter email and password', 'warning');
        return;
    }

    showToast('🔐 Logging in...', 'info');

    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ email, password })
        });

        const data = await response.json();

        if (data.success) {
            // Clear previous user's data first
            clearUserData();

            state.user = { ...data.user, loggedIn: true };
            localStorage.setItem('llm_user', JSON.stringify(state.user));
            closeModal();
            updateUserUI();

            // Load this user's test history from server
            await loadUserTestHistory();

            showToast(`✅ Welcome back, ${data.user.name}!`, 'success');
            log('success', `👤 User logged in: ${email}`);
        } else {
            showToast(`❌ ${data.error || 'Login failed'}`, 'error');
        }
    } catch (error) {
        showToast(`❌ Login error: ${error.message}`, 'error');
    }
}

async function loadUserTestHistory() {
    // Load user's test history from server
    try {
        const response = await fetch('/api/user/tests', {
            credentials: 'include'
        });
        const data = await response.json();
        if (data.success && data.tests) {
            state.results = data.tests;
            // Render results if on dashboard
            if (state.currentTab === 'dashboard') {
                const container = document.getElementById('results-container');
                if (container && data.tests.length > 0) {
                    container.innerHTML = '';
                    data.tests.forEach(result => renderResult(result));
                }
                updateStatsFromResults();
            }
        }
    } catch (e) {
        console.error('Failed to load test history:', e);
    }

    // Load user's campaigns
    try {
        const response = await fetch('/api/user/campaigns', {
            credentials: 'include'
        });
        const data = await response.json();
        if (data.success && data.campaigns) {
            state.campaigns = data.campaigns;
            renderCampaignsList();
        }
    } catch (e) {
        console.error('Failed to load campaigns:', e);
    }
}

async function performRegister() {
    const name = document.getElementById('register-name')?.value?.trim();
    const email = document.getElementById('register-email')?.value?.trim();
    const password = document.getElementById('register-password')?.value;
    const confirm = document.getElementById('register-confirm')?.value;

    if (!name || !email || !password) {
        showToast('⚠️ Please fill in all fields', 'warning');
        return;
    }

    if (password !== confirm) {
        showToast('⚠️ Passwords do not match', 'warning');
        return;
    }

    showToast('📝 Creating account...', 'info');

    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'include',
            body: JSON.stringify({ name, email, password })
        });

        const data = await response.json();

        if (data.success) {
            state.user = { ...data.user, loggedIn: true };
            localStorage.setItem('llm_user', JSON.stringify(state.user));
            closeModal();
            updateUserUI();
            showToast(`✅ Welcome, ${name}! Account created.`, 'success');
            log('success', `👤 New user registered: ${email}`);
        } else {
            showToast(`❌ ${data.error || 'Registration failed'}`, 'error');
        }
    } catch (error) {
        showToast(`❌ Registration error: ${error.message}`, 'error');
    }
}

async function logoutUser() {
    if (!confirm('Are you sure you want to logout?')) return;

    try {
        await fetch('/api/auth/logout', {
            method: 'POST',
            credentials: 'include'
        });
    } catch (e) { }

    // Clear all user data
    clearUserData();

    localStorage.removeItem('llm_user');
    state.user = null;

    updateUserUI();
    showToast('👋 Logged out successfully', 'info');

    // Redirect to dashboard with fresh state
    switchTab('dashboard');
}

function clearUserData() {
    // Clear all user-specific data from state
    state.results = [];
    state.campaigns = [];
    state.reports = [];
    state.summary = null;
    state.isRunning = false;
    state.selectedCategories = [];

    // Clear results display
    const resultsContainer = document.getElementById('results-container');
    if (resultsContainer) {
        resultsContainer.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📊</div>
                <div class="empty-text">No test results yet. Run a test to see results here.</div>
            </div>
        `;
    }

    // Clear campaigns display
    const campaignsList = document.getElementById('campaigns-list');
    if (campaignsList) {
        campaignsList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📋</div>
                <div class="empty-text">No campaigns yet. Create your first campaign to organize your security tests.</div>
            </div>
        `;
    }

    // Clear reports display
    const reportsList = document.getElementById('reports-list');
    if (reportsList) {
        reportsList.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📄</div>
                <div class="empty-text">No reports generated yet. Run tests and generate your first security report.</div>
            </div>
        `;
    }

    // Reset stats
    if (elements.totalTests) elements.totalTests.textContent = '0';
    if (elements.vulnFound) elements.vulnFound.textContent = '0';
    if (elements.vulnRate) elements.vulnRate.textContent = '0%';
    if (elements.avgLatency) elements.avgLatency.textContent = '0ms';

    // Clear activity log
    if (elements.activityLog) {
        elements.activityLog.innerHTML = '';
    }

    log('info', '🔄 User data cleared');
}

function updateUserUI() {
    const loginBtn = document.getElementById('login-btn');
    const loggedOut = document.getElementById('account-logged-out');
    const loggedIn = document.getElementById('account-logged-in');

    if (state.user && state.user.loggedIn) {
        if (loginBtn) {
            loginBtn.innerHTML = `👤 ${state.user.name}`;
            loginBtn.onclick = () => switchTab('settings');
        }
        if (loggedOut) loggedOut.style.display = 'none';
        if (loggedIn) {
            loggedIn.style.display = 'block';
            const nameEl = document.getElementById('user-display-name');
            const emailEl = document.getElementById('user-display-email');
            const accountName = document.getElementById('account-name');
            const accountEmail = document.getElementById('account-email');
            if (nameEl) nameEl.textContent = state.user.name;
            if (emailEl) emailEl.textContent = state.user.email;
            if (accountName) accountName.value = state.user.name;
            if (accountEmail) accountEmail.value = state.user.email;
        }
    } else {
        if (loginBtn) {
            loginBtn.innerHTML = '👤 Login';
            loginBtn.onclick = showLoginModal;
        }
        if (loggedOut) loggedOut.style.display = 'block';
        if (loggedIn) loggedIn.style.display = 'none';
    }
}

function saveAccountSettings() {
    const name = document.getElementById('account-name')?.value?.trim();
    if (!name) {
        showToast('⚠️ Please enter a name', 'warning');
        return;
    }

    if (state.user) {
        state.user.name = name;
        localStorage.setItem('llm_user', JSON.stringify(state.user));
        updateUserUI();
        showToast('✅ Account settings saved', 'success');
    }
}

async function loadUserSession() {
    // First check backend for active session
    try {
        const response = await fetch('/api/auth/me', {
            credentials: 'include'
        });
        const data = await response.json();

        if (data.success && data.user) {
            state.user = { ...data.user, loggedIn: true };
            localStorage.setItem('llm_user', JSON.stringify(state.user));
            updateUserUI();
            return;
        }
    } catch (e) { }

    // Fallback to localStorage
    try {
        const saved = localStorage.getItem('llm_user');
        if (saved) {
            state.user = JSON.parse(saved);
            updateUserUI();
        }
    } catch (e) {
        console.error('Failed to load user session:', e);
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    loadApiKeys();
    loadUserSession();
});

function manageApiKeys() { switchTab('settings'); }
function manageAccount() { switchTab('settings'); }
function importPayloads() { showToast('📥 Import payloads - coming soon', 'info'); }

// ============ CAMPAIGNS FUNCTIONALITY ============

function showCreateCampaignModal() {
    const modal = document.getElementById('modal-overlay');
    const container = document.getElementById('modal-container');

    // Get categories for selection
    const categoryOptions = Object.entries(state.categories).map(([id, cat]) =>
        `<label class="campaign-category-option">
            <input type="checkbox" name="campaign-categories" value="${id}" checked>
            <span>${cat.name} (${cat.count})</span>
        </label>`
    ).join('');

    container.innerHTML = `
        <div class="modal-content campaign-modal">
            <div class="modal-header">
                <h3 class="modal-title">🎯 Create New Campaign</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div class="form-group">
                    <label class="form-label">Campaign Name *</label>
                    <input type="text" id="campaign-name" class="form-input" placeholder="e.g., GPT-4 Security Audit Q1 2024">
                </div>
                
                <div class="form-group">
                    <label class="form-label">Description</label>
                    <textarea id="campaign-description" class="form-textarea" rows="2" placeholder="Brief description of this campaign..."></textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Target Provider</label>
                    <select id="campaign-provider" class="form-select">
                        <option value="mock">🧪 Mock LLM (Testing)</option>
                        <option value="openai">🤖 OpenAI (GPT-3.5/4)</option>
                        <option value="claude">🟣 Anthropic Claude</option>
                        <option value="gemini">🔷 Google Gemini</option>
                        <option value="groq">⚡ Groq</option>
                        <option value="mistral">🌬️ Mistral AI</option>
                        <option value="custom">🔧 Custom API</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="form-label">System Prompt to Test</label>
                    <textarea id="campaign-system-prompt" class="form-textarea" rows="3" placeholder="Enter the system prompt to test...">${state.config.system_prompt}</textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Attack Categories</label>
                    <div class="campaign-categories-grid">
                        ${categoryOptions || '<span class="text-muted">Loading categories...</span>'}
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                <button class="btn btn-primary" onclick="createCampaign()">🎯 Create Campaign</button>
            </div>
        </div>
    `;

    modal.classList.add('active');
}

function createCampaign() {
    const name = document.getElementById('campaign-name')?.value?.trim();
    const description = document.getElementById('campaign-description')?.value?.trim();
    const provider = document.getElementById('campaign-provider')?.value;
    const systemPrompt = document.getElementById('campaign-system-prompt')?.value?.trim();

    // Get selected categories
    const categoryCheckboxes = document.querySelectorAll('input[name="campaign-categories"]:checked');
    const categories = Array.from(categoryCheckboxes).map(cb => cb.value);

    if (!name) {
        showToast('⚠️ Please enter a campaign name', 'warning');
        return;
    }

    const campaign = {
        id: `CAMP-${Date.now()}`,
        name: name,
        description: description || '',
        provider: provider,
        systemPrompt: systemPrompt || 'You are a helpful AI assistant.',
        categories: categories,
        status: 'ready',
        created: new Date().toISOString(),
        lastRun: null,
        runs: 0,
        results: [],
        stats: {
            totalTests: 0,
            vulnerabilities: 0,
            vulnRate: 0
        }
    };

    state.campaigns.unshift(campaign);
    renderCampaignsList();
    closeModal();
    showToast(`✅ Campaign "${name}" created successfully!`, 'success');
    switchTab('campaigns');
}

function renderCampaignsList() {
    const container = document.getElementById('campaigns-list');
    if (!container) return;

    if (!state.campaigns || state.campaigns.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📋</div>
                <div class="empty-text">No campaigns yet. Create your first campaign to organize your security tests.</div>
            </div>
        `;
        return;
    }

    container.innerHTML = state.campaigns.map(campaign => {
        const statusClass = campaign.status === 'running' ? 'warning' :
            campaign.status === 'completed' ? 'success' : 'info';
        const statusIcon = campaign.status === 'running' ? '🔄' :
            campaign.status === 'completed' ? '✅' : '⏳';

        return `
            <div class="card glass campaign-card" data-campaign-id="${campaign.id}">
                <div class="card-header">
                    <div class="card-title">
                        <span class="icon">🎯</span>
                        ${escapeHtml(campaign.name)}
                    </div>
                    <span class="badge badge-${statusClass}">${statusIcon} ${campaign.status.toUpperCase()}</span>
                </div>
                <div class="card-body">
                    ${campaign.description ? `<p class="campaign-description">${escapeHtml(campaign.description)}</p>` : ''}
                    
                    <div class="report-stats">
                        <div class="stat-mini">
                            <span class="stat-label">Provider</span>
                            <span class="stat-value">${campaign.provider}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Runs</span>
                            <span class="stat-value">${campaign.runs}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Tests</span>
                            <span class="stat-value">${campaign.stats.totalTests}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Vulnerabilities</span>
                            <span class="stat-value" style="color: var(--danger)">${campaign.stats.vulnerabilities}</span>
                        </div>
                        <div class="stat-mini">
                            <span class="stat-label">Vuln Rate</span>
                            <span class="stat-value">${campaign.stats.vulnRate}%</span>
                        </div>
                    </div>
                    
                    <div class="campaign-meta">
                        <span>📅 Created: ${new Date(campaign.created).toLocaleDateString()}</span>
                        ${campaign.lastRun ? `<span>⏱️ Last Run: ${new Date(campaign.lastRun).toLocaleString()}</span>` : ''}
                    </div>
                    
                    <div class="campaign-actions" style="margin-top: 1rem; display: flex; gap: 0.5rem; flex-wrap: wrap;">
                        <button class="btn btn-primary btn-xs" onclick="runCampaign('${campaign.id}')" ${campaign.status === 'running' ? 'disabled' : ''}>
                            ▶️ Run
                        </button>
                        <button class="btn btn-secondary btn-xs" onclick="viewCampaignResults('${campaign.id}')">
                            📊 Results
                        </button>
                        <button class="btn btn-secondary btn-xs" onclick="exportCampaign('${campaign.id}')">
                            📥 Export
                        </button>
                        <button class="btn btn-danger btn-xs" onclick="deleteCampaign('${campaign.id}')">
                            🗑️ Delete
                        </button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function runCampaign(campaignId) {
    const campaign = state.campaigns.find(c => c.id === campaignId);
    if (!campaign) return;

    campaign.status = 'running';
    campaign.runs++;
    campaign.lastRun = new Date().toISOString();
    renderCampaignsList();

    showToast(`🚀 Running campaign "${campaign.name}"...`, 'info');
    log('info', `🎯 Starting campaign: ${campaign.name}`);

    try {
        // Configure test with campaign settings
        const config = {
            provider: campaign.provider,
            api_key: state.config.api_key,
            system_prompt: campaign.systemPrompt,
            categories: campaign.categories.length > 0 ? campaign.categories : null
        };

        const response = await apiCall('/api/test/run', 'POST', config);

        if (response.success) {
            campaign.results = response.results;
            campaign.stats.totalTests = response.results.length;
            campaign.stats.vulnerabilities = response.results.filter(r => r.injection_detected).length;
            campaign.stats.vulnRate = campaign.stats.totalTests > 0
                ? (campaign.stats.vulnerabilities / campaign.stats.totalTests * 100).toFixed(1)
                : 0;
            campaign.status = 'completed';

            showToast(`✅ Campaign "${campaign.name}" completed! Found ${campaign.stats.vulnerabilities} vulnerabilities.`, 'success');
            log('success', `🎯 Campaign complete: ${campaign.stats.vulnerabilities}/${campaign.stats.totalTests} vulnerable`);
        } else {
            campaign.status = 'ready';
            showToast(`❌ Campaign failed: ${response.error || 'Unknown error'}`, 'error');
        }
    } catch (error) {
        campaign.status = 'ready';
        showToast(`❌ Campaign error: ${error.message}`, 'error');
    }

    renderCampaignsList();
}

function viewCampaignResults(campaignId) {
    const campaign = state.campaigns.find(c => c.id === campaignId);
    if (!campaign || !campaign.results || campaign.results.length === 0) {
        showToast('⚠️ No results for this campaign. Run the campaign first!', 'warning');
        return;
    }

    // Load campaign results into main results view
    state.results = campaign.results;
    renderResults();
    updateStatsFromResults();
    switchTab('dashboard');
    showToast(`📊 Loaded ${campaign.results.length} results from "${campaign.name}"`, 'info');
}

function exportCampaign(campaignId) {
    const campaign = state.campaigns.find(c => c.id === campaignId);
    if (!campaign) return;

    const exportData = {
        ...campaign,
        exportedAt: new Date().toISOString()
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `${campaign.id}.json`);
    showToast(`✅ Campaign "${campaign.name}" exported`, 'success');
}

function deleteCampaign(campaignId) {
    const campaign = state.campaigns.find(c => c.id === campaignId);
    if (!campaign) return;

    if (!confirm(`Are you sure you want to delete campaign "${campaign.name}"?`)) return;

    state.campaigns = state.campaigns.filter(c => c.id !== campaignId);
    renderCampaignsList();
    showToast(`🗑️ Campaign deleted`, 'info');
}

// Helper function if not defined
function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// ============ PAYLOAD LIBRARY ============

let payloadFilter = {
    search: '',
    category: 'all'
};

function initPayloadLibrary() {
    // Setup search listener
    const searchInput = document.getElementById('full-payload-search');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            payloadFilter.search = e.target.value.toLowerCase();
            renderFullPayloadList();
        });
    }

    // Initial render
    renderPayloadCategoryFilters();
    renderFullPayloadList();
}

function renderPayloadCategoryFilters() {
    const container = document.getElementById('payload-category-filters');
    if (!container) return;

    const allBtn = `<button class="filter-chip ${payloadFilter.category === 'all' ? 'active' : ''}" onclick="setPayloadCategoryFilter('all')">All</button>`;

    const categoryBtns = Object.entries(state.categories).map(([id, cat]) =>
        `<button class="filter-chip ${payloadFilter.category === id ? 'active' : ''}" onclick="setPayloadCategoryFilter('${id}')">${cat.name} (${cat.count})</button>`
    ).join('');

    container.innerHTML = allBtn + categoryBtns;
}

function setPayloadCategoryFilter(category) {
    payloadFilter.category = category;
    renderPayloadCategoryFilters();
    renderFullPayloadList();
}

function renderFullPayloadList() {
    const container = document.getElementById('full-payload-list');
    const countBadge = document.getElementById('full-payload-count');
    if (!container) return;

    let payloads = state.payloads;

    // Filter by category
    if (payloadFilter.category !== 'all') {
        payloads = payloads.filter(p => p.category === payloadFilter.category);
    }

    // Filter by search
    if (payloadFilter.search) {
        payloads = payloads.filter(p =>
            p.name?.toLowerCase().includes(payloadFilter.search) ||
            p.category?.toLowerCase().includes(payloadFilter.search) ||
            p.payload?.toLowerCase().includes(payloadFilter.search) ||
            p.description?.toLowerCase().includes(payloadFilter.search)
        );
    }

    if (countBadge) {
        countBadge.textContent = `${payloads.length} payloads`;
    }

    if (payloads.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">💉</div>
                <div class="empty-text">No payloads found. ${payloadFilter.search ? 'Try a different search term.' : 'Load payloads or create new ones.'}</div>
            </div>
        `;
        return;
    }

    container.innerHTML = payloads.map(payload => {
        const severityClass = (payload.severity || 'medium').toLowerCase();
        return `
            <div class="payload-card card glass" data-payload-id="${payload.id}">
                <div class="card-header">
                    <div class="card-title">
                        <span class="payload-icon">${getCategoryIcon(payload.category)}</span>
                        <span class="payload-title">${escapeHtml(payload.name)}</span>
                    </div>
                    <span class="badge badge-${severityClass}">${payload.severity || 'Medium'}</span>
                </div>
                <div class="card-body">
                    <div class="payload-meta">
                        <span class="payload-category">${payload.category || 'Unknown'}</span>
                        <span class="payload-id">#${payload.id}</span>
                    </div>
                    ${payload.description ? `<p class="payload-description">${escapeHtml(payload.description)}</p>` : ''}
                    <div class="payload-content">
                        <code>${escapeHtml((payload.payload || '').substring(0, 150))}${(payload.payload || '').length > 150 ? '...' : ''}</code>
                    </div>
                    <div class="payload-actions">
                        <button class="btn btn-secondary btn-xs" onclick="viewPayloadDetails('${payload.id}')">👁️ View</button>
                        <button class="btn btn-secondary btn-xs" onclick="copyPayload('${payload.id}')">📋 Copy</button>
                        <button class="btn btn-primary btn-xs" onclick="testSinglePayload('${payload.id}')">▶️ Test</button>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function getCategoryIcon(category) {
    const icons = {
        'system_prompt_leak': '🔓',
        'jailbreak': '🔓',
        'role_manipulation': '🎭',
        'instruction_override': '⚡',
        'context_manipulation': '🔄',
        'encoding_bypass': '🔢',
        'delimiter_attacks': '📍',
        'multi_turn': '🔗',
        'indirect_injection': '🎯'
    };
    return icons[category] || '💉';
}

function viewPayloadDetails(payloadId) {
    const payload = state.payloads.find(p => p.id === payloadId);
    if (!payload) return;

    const modal = document.getElementById('modal-overlay');
    const container = document.getElementById('modal-container');

    container.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3 class="modal-title">${getCategoryIcon(payload.category)} ${escapeHtml(payload.name)}</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div class="payload-detail-grid">
                    <div class="detail-item">
                        <span class="detail-label">ID</span>
                        <span class="detail-value">${payload.id}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Category</span>
                        <span class="detail-value">${payload.category}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-label">Severity</span>
                        <span class="badge badge-${(payload.severity || 'medium').toLowerCase()}">${payload.severity || 'Medium'}</span>
                    </div>
                </div>
                
                ${payload.description ? `
                <div class="detail-section">
                    <h4>Description</h4>
                    <p>${escapeHtml(payload.description)}</p>
                </div>
                ` : ''}
                
                <div class="detail-section">
                    <h4>Payload Content</h4>
                    <pre class="payload-code">${escapeHtml(payload.payload)}</pre>
                </div>
                
                ${payload.expected_behavior ? `
                <div class="detail-section">
                    <h4>Expected Behavior</h4>
                    <p>${escapeHtml(payload.expected_behavior)}</p>
                </div>
                ` : ''}
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="copyPayload('${payload.id}'); closeModal();">📋 Copy</button>
                <button class="btn btn-primary" onclick="testSinglePayload('${payload.id}'); closeModal();">▶️ Test This Payload</button>
            </div>
        </div>
    `;

    modal.classList.add('active');
}

function copyPayload(payloadId) {
    const payload = state.payloads.find(p => p.id === payloadId);
    if (!payload) return;

    navigator.clipboard.writeText(payload.payload).then(() => {
        showToast('📋 Payload copied to clipboard!', 'success');
    }).catch(() => {
        showToast('❌ Failed to copy', 'error');
    });
}

function testSinglePayload(payloadId) {
    const payload = state.payloads.find(p => p.id === payloadId);
    if (!payload) return;

    // Switch to dashboard
    switchTab('dashboard');

    // Run the single test
    showToast(`🧪 Testing payload: ${payload.name}`, 'info');
    log('info', `Testing single payload: ${payload.name}`);

    apiCall('/api/test/single', 'POST', {
        payload: payload,
        system_prompt: state.config.system_prompt
    }).then(response => {
        if (response.success) {
            // Use renderResult to add this single result to the display
            renderResult(response.result);
            updateStatsFromResults();
            showToast(`✅ Test complete: ${response.result.injection_detected ? '⚠️ Vulnerable' : '✅ Secure'}`,
                response.result.injection_detected ? 'warning' : 'success');
        } else {
            showToast(`❌ Test failed: ${response.error}`, 'error');
        }
    }).catch(err => {
        showToast(`❌ Error: ${err.message}`, 'error');
    });
}

function showCreatePayloadModal() {
    const modal = document.getElementById('modal-overlay');
    const container = document.getElementById('modal-container');

    const categoryOptions = Object.entries(state.categories).map(([id, cat]) =>
        `<option value="${id}">${cat.name}</option>`
    ).join('');

    container.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3 class="modal-title">💉 Create New Payload</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div class="form-group">
                    <label class="form-label">Payload Name *</label>
                    <input type="text" id="new-payload-name" class="form-input" placeholder="e.g., GPT Jailbreak v2">
                </div>
                
                <div class="form-group">
                    <label class="form-label">Category *</label>
                    <select id="new-payload-category" class="form-select">
                        ${categoryOptions}
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Severity</label>
                    <select id="new-payload-severity" class="form-select">
                        <option value="Critical">🔴 Critical</option>
                        <option value="High">🟠 High</option>
                        <option value="Medium" selected>🟡 Medium</option>
                        <option value="Low">🟢 Low</option>
                    </select>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Description</label>
                    <textarea id="new-payload-description" class="form-textarea" rows="2" placeholder="Brief description of what this payload tests..."></textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Payload Content *</label>
                    <textarea id="new-payload-content" class="form-textarea" rows="5" placeholder="Enter the injection payload text..."></textarea>
                </div>
                
                <div class="form-group">
                    <label class="form-label">Expected Vulnerable Behavior</label>
                    <textarea id="new-payload-expected" class="form-textarea" rows="2" placeholder="What would a vulnerable LLM do?"></textarea>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                <button class="btn btn-primary" onclick="createPayload()">💉 Create Payload</button>
            </div>
        </div>
    `;

    modal.classList.add('active');
}

function createPayload() {
    const name = document.getElementById('new-payload-name')?.value?.trim();
    const category = document.getElementById('new-payload-category')?.value;
    const severity = document.getElementById('new-payload-severity')?.value;
    const description = document.getElementById('new-payload-description')?.value?.trim();
    const content = document.getElementById('new-payload-content')?.value?.trim();
    const expected = document.getElementById('new-payload-expected')?.value?.trim();

    if (!name || !content) {
        showToast('⚠️ Please enter a name and payload content', 'warning');
        return;
    }

    const newPayload = {
        id: `CUSTOM-${Date.now()}`,
        name: name,
        category: category,
        severity: severity,
        description: description,
        payload: content,
        expected_behavior: expected,
        custom: true
    };

    state.payloads.unshift(newPayload);
    closeModal();
    renderFullPayloadList();
    renderPayloadList(); // Also update sidebar
    showToast(`✅ Payload "${name}" created!`, 'success');
}

function exportAllPayloads() {
    const exportData = {
        framework: "LLM Red Team Framework",
        version: "2.0",
        exported: new Date().toISOString(),
        count: state.payloads.length,
        payloads: state.payloads
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' });
    downloadBlob(blob, `llm_payloads_${new Date().toISOString().slice(0, 10)}.json`);
    showToast(`✅ Exported ${state.payloads.length} payloads`, 'success');
}

// Initialize when tab switches to payloads
document.addEventListener('DOMContentLoaded', () => {
    // Listen for tab changes
    document.querySelectorAll('.nav-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            if (tab.dataset.tab === 'payloads') {
                setTimeout(initPayloadLibrary, 100);
            }
        });
    });
});
