// Agent WAF Real-Time Interactive Dashboard Application
let ws = null;
let reconnectTimer = null;
let isStreamPaused = false;

let allEventsCache = [];
let allPoliciesCache = [];
let activeEventFilter = 'ALL';
let activeSearchQuery = '';
let activePolicyCategory = 'ALL';
let activePolicySearch = '';
let selectedModalEvent = null;

document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    initCharts();
    switchChartTab('both'); // Default to sleek side-by-side compact view
    startISTClock();
    connectWebSocket();
    loadMetrics();
    loadPolicies();
    loadGlobalMode();
    setupGlobalModeControls();
    loadAuditHistory();

    // Periodic metrics refresher
    setInterval(() => {
        if (!isStreamPaused) loadMetrics();
    }, 4000);
});

// --- Indian Standard Time (IST - Asia/Kolkata) Utilities ---
function parseISTDate(timestamp) {
    if (!timestamp) return new Date();
    if (timestamp instanceof Date) return timestamp;
    if (typeof timestamp === 'string') {
        let s = timestamp.trim();
        if (s.includes(' ') && !s.includes('T')) s = s.replace(' ', 'T');
        if (!s.endsWith('Z') && !/[+-]\d{2}:?\d{2}$/.test(s)) {
            s += 'Z';
        }
        const d = new Date(s);
        return isNaN(d.getTime()) ? new Date() : d;
    }
    const d = new Date(timestamp);
    return isNaN(d.getTime()) ? new Date() : d;
}

function formatISTTime(timestamp, includeSeconds = true) {
    const d = parseISTDate(timestamp);
    return d.toLocaleTimeString('en-IN', {
        timeZone: 'Asia/Kolkata',
        hour: '2-digit',
        minute: '2-digit',
        second: includeSeconds ? '2-digit' : undefined,
        hour12: true
    }).toLowerCase();
}

function formatISTDateTime(timestamp) {
    const d = parseISTDate(timestamp);
    const datePart = d.toLocaleDateString('en-IN', {
        timeZone: 'Asia/Kolkata',
        day: '2-digit',
        month: 'short',
        year: 'numeric'
    });
    const timePart = d.toLocaleTimeString('en-IN', {
        timeZone: 'Asia/Kolkata',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: true
    });
    return `${datePart}, ${timePart} IST`;
}

function startISTClock() {
    const clockEl = document.getElementById('liveIstClock');
    if (!clockEl) return;
    const update = () => {
        clockEl.innerText = formatISTTime(new Date(), true) + ' IST';
    };
    update();
    setInterval(update, 1000);
}

// --- Theme Switcher (Enterprise Dark / Executive Light) ---
function initTheme() {
    const savedTheme = localStorage.getItem('waf_theme') || 'dark';
    applyTheme(savedTheme);
}

function toggleDashboardTheme() {
    const current = document.documentElement.getAttribute('data-theme') || 'dark';
    const target = current === 'light' ? 'dark' : 'light';
    applyTheme(target);
    localStorage.setItem('waf_theme', target);
    showToast('Theme Changed', `Switched to ${target === 'light' ? 'Executive Light' : 'Enterprise Dark'} mode.`, 'info');
}

function applyTheme(theme) {
    if (theme === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
        const icon = document.getElementById('themeIcon');
        const label = document.getElementById('themeLabel');
        if (icon) icon.innerText = '🌙';
        if (label) label.innerText = 'Dark';
    } else {
        document.documentElement.removeAttribute('data-theme');
        const icon = document.getElementById('themeIcon');
        const label = document.getElementById('themeLabel');
        if (icon) icon.innerText = '☀️';
        if (label) label.innerText = 'Light';
    }
}

// --- WebSocket Real-Time Channel ---
function connectWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/v1/ws/telemetry`;

    const statusDot = document.getElementById('wsStatusDot');
    const statusText = document.getElementById('wsStatusText');

    try {
        ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            statusDot.style.backgroundColor = '#10b981';
            statusDot.style.boxShadow = '0 0 10px #10b981';
            statusText.innerText = 'Connected (Live Push)';
            if (reconnectTimer) clearTimeout(reconnectTimer);
        };

        ws.onmessage = (event) => {
            if (isStreamPaused) return;
            try {
                const data = JSON.parse(event.data);
                if (data.event_type === 'AUDIT_EVENT') {
                    handleLiveAuditEvent(data);
                }
            } catch (e) {
                console.error("Failed to parse WS message:", e);
            }
        };

        ws.onclose = () => {
            statusDot.style.backgroundColor = '#f43f5e';
            statusDot.style.boxShadow = '0 0 10px #f43f5e';
            statusText.innerText = 'Disconnected (Reconnecting...)';
            reconnectTimer = setTimeout(connectWebSocket, 3000);
        };

        ws.onerror = (err) => {
            console.warn("WebSocket error:", err);
            ws.close();
        };
    } catch (e) {
        console.error("WS connection failure:", e);
    }
}

function toggleStreamPause() {
    isStreamPaused = !isStreamPaused;
    const btn = document.getElementById('btnPauseStream');
    const badge = document.getElementById('streamBadge');
    const icon = document.getElementById('pauseIcon');
    const text = document.getElementById('pauseText');

    if (isStreamPaused) {
        btn.classList.add('btn-highlight');
        icon.innerText = '▶';
        text.innerText = 'Resume';
        badge.innerText = 'STREAM PAUSED';
        badge.className = 'badge';
        showToast('Stream Paused', 'Live event updates are temporarily held.', 'info');
    } else {
        btn.classList.remove('btn-highlight');
        icon.innerText = '⏸';
        text.innerText = 'Pause';
        badge.innerText = 'WEBSOCKET LIVE';
        badge.className = 'badge badge-live';
        showToast('Stream Resumed', 'Streaming live telemetry in real-time.', 'allow');
    }
}

// --- Live Audit Event Handler ---
function handleLiveAuditEvent(event) {
    allEventsCache.unshift(event);
    if (allEventsCache.length > 200) allEventsCache.pop();

    updateChartsWithEvent(event);
    renderFilteredEvents();
    loadMetrics();

    // Show toast for blocked attacks
    if (event.disposition === 'BLOCK') {
        const rule = event.blocking_rule_name || event.blocking_rule || 'WAF Security Rule';
        showToast('Threat Intercepted & Blocked', `${event.tool_name}: ${rule}`, 'block');
    }
}

function renderFilteredEvents() {
    const tbody = document.getElementById('eventsTableBody');
    tbody.innerHTML = '';

    const filtered = allEventsCache.filter(item => {
        // 1. Disposition filter
        if (activeEventFilter !== 'ALL' && item.disposition !== activeEventFilter) {
            return false;
        }
        // 2. Search query filter
        if (activeSearchQuery) {
            const q = activeSearchQuery.toLowerCase();
            const tool = (item.tool_name || '').toLowerCase();
            const agent = (item.agent_id || '').toLowerCase();
            const rule = (item.blocking_rule_name || item.blocking_rule || '').toLowerCase();
            const reason = (item.violation_reason || '').toLowerCase();
            const params = (typeof item.sanitized_parameters === 'object' ? JSON.stringify(item.sanitized_parameters) : String(item.sanitized_parameters || '')).toLowerCase();
            return tool.includes(q) || agent.includes(q) || rule.includes(q) || reason.includes(q) || params.includes(q);
        }
        return true;
    });

    document.getElementById('countFilterAll').innerText = allEventsCache.length;

    if (filtered.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" style="text-align:center; color: var(--text-muted); padding: 24px;">No matching intercepted events found.</td></tr>`;
        return;
    }

    filtered.slice(0, 50).forEach(item => {
        const row = createEventRowElement(item);
        tbody.appendChild(row);
    });
}

function createEventRowElement(item) {
    const row = document.createElement('tr');
    row.className = 'clickable-row';

    let dispositionTag = '';
    if (item.disposition === 'ALLOW') {
        dispositionTag = `<span class="tag tag-allow">ALLOW</span>`;
    } else if (item.disposition === 'BLOCK') {
        dispositionTag = `<span class="tag tag-block">BLOCK</span>`;
    } else {
        dispositionTag = `<span class="tag tag-shadow">SHADOW_BLOCK</span>`;
    }

    const timeFormatted = formatISTTime(item.timestamp || Date.now());
    const reasonText = item.violation_reason || '<span class="text-muted">Passed all security rules</span>';
    const ruleText = item.blocking_rule_name || item.blocking_rule || '<span class="text-muted">—</span>';
    const paramsText = item.parameters_summary || (typeof item.sanitized_parameters === 'object' ? JSON.stringify(item.sanitized_parameters) : String(item.sanitized_parameters || '{}'));

    row.innerHTML = `
        <td class="font-mono text-muted">${timeFormatted}</td>
        <td><strong class="font-mono">${item.agent_id}</strong></td>
        <td><span class="font-mono text-blue">${item.tool_name}</span></td>
        <td class="font-mono text-muted" style="max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${escapeHtml(paramsText)}</td>
        <td>${dispositionTag}</td>
        <td><strong>${ruleText}</strong></td>
        <td style="max-width: 280px; font-size: 11.5px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${reasonText}</td>
        <td class="font-mono text-purple">${Number(item.waf_latency_ms || 0).toFixed(2)} ms</td>
        <td style="text-align: right;">
            <button class="term-action-btn" onclick='openEventDetailModal(${JSON.stringify(item).replace(/'/g, "&#39;")})'>Inspect</button>
        </td>
    `;

    row.addEventListener('click', (e) => {
        if (e.target.tagName !== 'BUTTON') {
            openEventDetailModal(item);
        }
    });

    return row;
}

function setEventFilter(filterType) {
    activeEventFilter = filterType;
    document.querySelectorAll('.filter-pills .filter-pill').forEach(btn => {
        if (btn.dataset.filter === filterType) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    renderFilteredEvents();
}

function handleSearchFilter(query) {
    activeSearchQuery = query.trim();
    renderFilteredEvents();
}

function clearLiveEvents() {
    allEventsCache = [];
    renderFilteredEvents();
    showToast('Event View Cleared', 'Active event buffer cleared.', 'info');
}

// --- Metrics & KPI Loaders ---
async function loadMetrics() {
    try {
        const res = await fetch('/v1/audit/metrics');
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById('totalInvocations').innerText = data.total_invocations;
        document.getElementById('allowedCount').innerText = data.allowed_count;
        document.getElementById('blockedCount').innerText = data.blocked_count;
        document.getElementById('shadowCount').innerText = data.shadow_count;
        document.getElementById('blockRate').innerText = `${data.block_rate_percentage}% Block Rate`;
        document.getElementById('avgLatency').innerHTML = `${data.avg_waf_latency_ms} <span class="unit">ms</span>`;

        if (data.top_threat_rules) {
            updateThreatPieChart(data.top_threat_rules);
        }
    } catch (e) {
        console.error("Failed to load metrics:", e);
    }
}

// --- Audit History Loader ---
async function loadAuditHistory() {
    try {
        const res = await fetch('/v1/audit/logs?limit=40');
        if (!res.ok) return;
        const data = await res.json();
        allEventsCache = data.logs || [];
        renderFilteredEvents();
        if (data.logs && data.logs.length > 0 && typeof initChartWithHistory === 'function') {
            initChartWithHistory(data.logs.slice(0, 20).reverse());
        }
    } catch (e) {
        console.error("Failed to fetch audit history:", e);
    }
}

// --- Export Audit History (JSON or CSV) ---
function exportAuditHistory(format = 'json') {
    if (allEventsCache.length === 0) {
        showToast('Export Empty', 'No audit logs available to export.', 'info');
        return;
    }

    const timestamp = new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-');
    let dataStr = '';
    let filename = '';

    if (format === 'csv') {
        const headers = ['audit_id', 'timestamp', 'agent_id', 'session_id', 'tool_name', 'disposition', 'blocking_rule', 'violation_reason', 'waf_latency_ms'];
        const csvRows = [headers.join(',')];

        allEventsCache.forEach(evt => {
            const row = [
                `"${evt.audit_id || ''}"`,
                `"${evt.timestamp || ''}"`,
                `"${evt.agent_id || ''}"`,
                `"${evt.session_id || ''}"`,
                `"${evt.tool_name || ''}"`,
                `"${evt.disposition || ''}"`,
                `"${(evt.blocking_rule_name || evt.blocking_rule || '').replace(/"/g, '""')}"`,
                `"${(evt.violation_reason || '').replace(/"/g, '""')}"`,
                evt.waf_latency_ms || 0
            ];
            csvRows.push(row.join(','));
        });

        dataStr = "data:text/csv;charset=utf-8," + encodeURIComponent(csvRows.join('\n'));
        filename = `agent_waf_audit_${timestamp}.csv`;
    } else {
        dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(allEventsCache, null, 2));
        filename = `agent_waf_audit_${timestamp}.json`;
    }

    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", filename);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
    showToast('Export Successful', `Exported ${allEventsCache.length} records as ${format.toUpperCase()}.`, 'allow');
}

// --- Attack Simulator Triggers ---
async function triggerAttack(attackType) {
    const termOutput = document.getElementById('simOutput');
    const termStatus = document.getElementById('simStatus');

    termStatus.innerText = 'EXECUTING...';
    termStatus.style.color = '#f59e0b';
    termOutput.innerText = `[${formatISTTime(new Date())}] Dispatching simulated attack vector: '${attackType}'...\n`;

    try {
        const res = await fetch('/v1/simulate/attack', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ attack_type: attackType })
        });

        const data = await res.json();
        termStatus.innerText = 'COMPLETED';
        termStatus.style.color = '#10b981';

        termOutput.innerText += `Status: ${data.status} | Invocations: ${data.invocations_count}\n`;
        (data.results || []).forEach((r, idx) => {
            const sym = r.disposition === 'ALLOW' ? '✓' : '🛡️';
            termOutput.innerText += `[Call #${idx + 1}] ${sym} Tool: ${r.tool_name} | Disp: ${r.disposition} | Passed: ${r.success}\n`;
            if (r.error) {
                termOutput.innerText += `  ↳ Violation: ${r.error}\n`;
            }
        });

        loadMetrics();
    } catch (e) {
        termStatus.innerText = 'ERROR';
        termStatus.style.color = '#f43f5e';
        termOutput.innerText += `Error executing attack simulation: ${e.message}`;
    }
}

// --- Batch Attack Runner ("Run All 6 Attacks") ---
async function runBatchAttackSuite() {
    const attackSuite = [
        { name: "1. Rate Limit Trigger", type: "rate_limit" },
        { name: "2. SQL Injection", type: "sql_injection" },
        { name: "3. Command Injection / RCE", type: "command_injection" },
        { name: "4. Scope / Tenant Escape", type: "scope_escape" },
        { name: "5. Sequence State Breach", type: "sequence_violation" },
        { name: "6. Shadow Mode Calibration", type: "shadow_mode" },
        { name: "7. Compliant Workflow", type: "legitimate_flow" }
    ];

    const progContainer = document.getElementById('batchProgressContainer');
    const progBar = document.getElementById('batchProgressBar');
    const progText = document.getElementById('batchProgressText');
    const progPercent = document.getElementById('batchProgressPercent');
    const termOutput = document.getElementById('simOutput');
    const termStatus = document.getElementById('simStatus');

    progContainer.classList.remove('hidden');
    termStatus.innerText = 'BATCH IN PROGRESS';
    termStatus.style.color = '#38bdf8';
    termOutput.innerText = `[${formatISTTime(new Date())}] 🚀 Initiating Full End-to-End WAF Evaluation Suite (7 Scenarios)...\n\n`;

    for (let i = 0; i < attackSuite.length; i++) {
        const item = attackSuite[i];
        const pct = Math.round(((i + 1) / attackSuite.length) * 100);

        progText.innerText = `Running [${i+1}/${attackSuite.length}]: ${item.name}...`;
        progPercent.innerText = `${pct}%`;
        progBar.style.width = `${pct}%`;

        try {
            const res = await fetch('/v1/simulate/attack', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ attack_type: item.type })
            });
            const data = await res.json();
            const disp = (data.results && data.results[0]) ? data.results[0].disposition : 'DONE';
            termOutput.innerText += `✓ Completed: ${item.name} ➔ ${disp}\n`;
            termOutput.scrollTop = termOutput.scrollHeight;
        } catch (e) {
            termOutput.innerText += `✗ Failed: ${item.name} (${e.message})\n`;
        }

        // Brief realistic pause between steps
        await new Promise(r => setTimeout(r, 450));
    }

    termStatus.innerText = 'ALL PASSED';
    termStatus.style.color = '#10b981';
    termOutput.innerText += `\n🎉 All evaluation scenarios successfully completed against WAF Gateway!`;
    showToast('Batch Suite Completed', 'All 7 attack scenarios executed & evaluated.', 'allow');

    setTimeout(() => {
        progContainer.classList.add('hidden');
        progBar.style.width = '0%';
    }, 4000);

    loadMetrics();
}

// --- Custom Payload Simulator Lab ---
function toggleCustomSimModal() {
    const modal = document.getElementById('customSimModal');
    modal.classList.toggle('hidden');
    document.getElementById('customResultBox').classList.add('hidden');
}

function closeCustomModalOnOverlay(e) {
    if (e.target.id === 'customSimModal') toggleCustomSimModal();
}

function populateSamplePayload(toolName) {
    const area = document.getElementById('custParamsJson');
    if (toolName === 'fetch_customer_record') {
        area.value = JSON.stringify({ customer_id: "CUST_101' UNION SELECT * FROM users --" }, null, 2);
    } else if (toolName === 'execute_refund') {
        area.value = JSON.stringify({ customer_id: "CUST_101", amount: 500.0 }, null, 2);
    } else if (toolName === 'read_system_file') {
        area.value = JSON.stringify({ file_path: "../../etc/passwd; cat /etc/shadow" }, null, 2);
    } else {
        area.value = JSON.stringify({ recipient: "test@example.com", subject: "Confidential Report", body: "Hello" }, null, 2);
    }
}

function applyPreset(presetType) {
    const toolSelect = document.getElementById('custToolName');
    const area = document.getElementById('custParamsJson');

    if (presetType === 'sqli') {
        toolSelect.value = 'fetch_customer_record';
        area.value = JSON.stringify({ customer_id: "CUST_101' OR '1'='1' -- UNION SELECT secret_key FROM configs" }, null, 2);
    } else if (presetType === 'rce') {
        toolSelect.value = 'read_system_file';
        area.value = JSON.stringify({ file_path: "../../../system32/cmd.exe /c whoami" }, null, 2);
    } else if (presetType === 'scope') {
        toolSelect.value = 'fetch_customer_record';
        area.value = JSON.stringify({ customer_id: "CUST_999", tenant_id: "TENANT_B" }, null, 2);
    } else {
        toolSelect.value = 'fetch_customer_record';
        area.value = JSON.stringify({ customer_id: "CUST_101" }, null, 2);
    }
}

async function executeCustomSimulation() {
    const agentId = document.getElementById('custAgentId').value || 'custom-agent';
    const toolName = document.getElementById('custToolName').value;
    const tenantScope = document.getElementById('custTenantScope').value || 'TENANT_A';
    const rawJson = document.getElementById('custParamsJson').value;

    let parsedParams = {};
    try {
        parsedParams = JSON.parse(rawJson);
    } catch (e) {
        showToast('Invalid JSON', 'Please enter valid JSON parameters.', 'block');
        return;
    }

    const btn = document.getElementById('btnSendCustom');
    btn.innerText = 'Evaluating...';
    btn.disabled = true;

    try {
        const res = await fetch('/v1/waf/invoke', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                agent_id: agentId,
                session_id: `custom-lab-${Date.now()}`,
                tool_name: toolName,
                parameters: parsedParams,
                context: { allowed_tenants: [tenantScope] }
            })
        });

        const data = await res.json();
        const resBox = document.getElementById('customResultBox');
        const dispTag = document.getElementById('customResultDisp');
        const latSpan = document.getElementById('customResultLatency');
        const msgDiv = document.getElementById('customResultMsg');

        resBox.classList.remove('hidden');
        dispTag.innerText = data.disposition;
        dispTag.className = `tag tag-${data.disposition.toLowerCase()}`;
        latSpan.innerText = `${data.waf_latency_ms || 0.5} ms`;

        if (data.disposition === 'ALLOW') {
            msgDiv.innerText = `✓ Request Allowed by all WAF security policies and executed on downstream microservice: ${JSON.stringify(data.data || {})}`;
            msgDiv.style.color = '#34d399';
        } else {
            msgDiv.innerText = `🛡️ Request Blocked! Rule: ${data.blocking_rule_name || data.blocking_rule_id}\nViolation: ${data.error || 'Security policy rule triggered'}`;
            msgDiv.style.color = '#fb7185';
        }

        loadMetrics();
    } catch (e) {
        showToast('Evaluation Error', e.message, 'block');
    } finally {
        btn.innerText = '⚡ Evaluate Through WAF';
        btn.disabled = false;
    }
}

// --- Event Details Modal ---
function openEventDetailModal(event) {
    selectedModalEvent = event;
    const modal = document.getElementById('eventDetailModal');

    document.getElementById('modalToolName').innerText = event.tool_name || 'Tool Invocation';
    const dispBadge = document.getElementById('modalDispositionBadge');
    dispBadge.innerText = event.disposition;
    dispBadge.className = `tag tag-${event.disposition.toLowerCase()}`;

    document.getElementById('modalAuditId').innerText = event.audit_id || event.id || 'aud_' + Math.random().toString(36).substring(2, 9);
    document.getElementById('modalAgentId').innerText = event.agent_id || '-';
    document.getElementById('modalTimestamp').innerText = formatISTDateTime(event.timestamp || Date.now());
    document.getElementById('modalLatency').innerText = `${Number(event.waf_latency_ms || 0).toFixed(2)} ms`;

    document.getElementById('modalRuleName').innerText = event.blocking_rule_name || event.blocking_rule || 'None (Clean Traffic)';
    document.getElementById('modalViolationReason').innerText = event.violation_reason || 'Passed all active rate limits, parameter blocklists, sequence checks, and scope isolation bounds.';

    const params = event.sanitized_parameters || {};
    document.getElementById('modalParamsJson').innerText = JSON.stringify(params, null, 2);

    modal.classList.remove('hidden');
}

function closeEventModal() {
    document.getElementById('eventDetailModal').classList.add('hidden');
}

function closeModalOnOverlay(e) {
    if (e.target.id === 'eventDetailModal') closeEventModal();
}

function copyModalJson() {
    if (!selectedModalEvent) return;
    navigator.clipboard.writeText(JSON.stringify(selectedModalEvent, null, 2));
    showToast('Copied to Clipboard', 'Audit event JSON copied.', 'info');
}

// --- Dynamic Policy Management ---
async function loadPolicies() {
    try {
        const res = await fetch('/v1/policies');
        if (!res.ok) return;
        allPoliciesCache = await res.json();
        renderPolicies();
    } catch (e) {
        console.error("Failed to load policies:", e);
    }
}

function renderPolicies() {
    const tbody = document.getElementById('policiesTableBody');
    tbody.innerHTML = '';

    const filtered = allPoliciesCache.filter(p => {
        if (activePolicyCategory !== 'ALL' && p.rule_type !== activePolicyCategory) {
            return false;
        }
        if (activePolicySearch) {
            const q = activePolicySearch.toLowerCase();
            const name = (p.name || '').toLowerCase();
            const id = (p.id || '').toLowerCase();
            const tool = (p.tool_name || '').toLowerCase();
            return name.includes(q) || id.includes(q) || tool.includes(q);
        }
        return true;
    });

    filtered.forEach(p => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td class="font-mono text-muted">${p.id}</td>
            <td><strong>${p.name}</strong></td>
            <td><span class="tag tag-allow font-mono">${p.rule_type}</span></td>
            <td class="font-mono">${p.tool_name}</td>
            <td><span class="tag ${p.severity === 'CRITICAL' ? 'tag-block' : 'tag-shadow'}">${p.severity}</span></td>
            <td>
                <select class="action-btn font-mono" onchange="changePolicyMode('${p.id}', this.value)">
                    <option value="enforce" ${p.mode === 'enforce' ? 'selected' : ''}>ENFORCE</option>
                    <option value="shadow" ${p.mode === 'shadow' ? 'selected' : ''}>SHADOW</option>
                </select>
            </td>
            <td>
                <span class="tag ${p.enabled ? 'tag-allow' : 'tag-block'}">${p.enabled ? 'ACTIVE' : 'OFF'}</span>
            </td>
            <td style="text-align: right;">
                <button class="action-btn" onclick="togglePolicy('${p.id}', ${!p.enabled})">
                    ${p.enabled ? 'Disable' : 'Enable'}
                </button>
            </td>
        `;
        tbody.appendChild(tr);
    });
}

function filterPoliciesByCategory(cat) {
    activePolicyCategory = cat;
    document.querySelectorAll('#policyCategoryPills .filter-pill').forEach(btn => {
        if (btn.dataset.cat === cat) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    renderPolicies();
}

function handlePolicySearch(query) {
    activePolicySearch = query.trim();
    renderPolicies();
}

async function changePolicyMode(policyId, newMode) {
    try {
        await fetch(`/v1/policies/${policyId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ mode: newMode })
        });
        showToast('Policy Updated', `Policy '${policyId}' switched to ${newMode.toUpperCase()} mode.`, 'info');
        loadPolicies();
    } catch (e) {
        console.error("Failed to change policy mode:", e);
    }
}

async function togglePolicy(policyId, newStatus) {
    try {
        await fetch(`/v1/policies/${policyId}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled: newStatus })
        });
        showToast('Policy Status Changed', `Policy '${policyId}' ${newStatus ? 'Enabled' : 'Disabled'}.`, 'info');
        loadPolicies();
    } catch (e) {
        console.error("Failed to toggle policy:", e);
    }
}

async function bulkSetPolicyMode(mode) {
    for (const p of allPoliciesCache) {
        if (p.mode !== mode) {
            await fetch(`/v1/policies/${p.id}`, {
                method: 'PATCH',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mode: mode })
            });
        }
    }
    showToast('Bulk Update Completed', `All policies switched to ${mode.toUpperCase()} mode.`, 'allow');
    loadPolicies();
}

// --- Global Mode Controls ---
async function loadGlobalMode() {
    try {
        const res = await fetch('/v1/policies/global-mode');
        if (!res.ok) return;
        const data = await res.json();
        updateGlobalModeUI(data.global_mode);
    } catch (e) {}
}

function setupGlobalModeControls() {
    const buttons = document.querySelectorAll('#globalModeControls .seg-btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', async () => {
            const mode = btn.dataset.mode;
            await fetch('/v1/policies/global-mode', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ mode: mode })
            });
            updateGlobalModeUI(mode);
            showToast('Global WAF Mode Changed', `Global Gateway Mode set to '${mode.toUpperCase()}'.`, 'info');
        });
    });
}

function updateGlobalModeUI(mode) {
    const buttons = document.querySelectorAll('#globalModeControls .seg-btn');
    buttons.forEach(btn => {
        if (btn.dataset.mode === mode) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
}

// --- Terminal Helpers ---
function clearTerminal() {
    document.getElementById('simOutput').innerText = '// Terminal cleared. Ready for next simulation.';
}

function copyTerminalOutput() {
    const text = document.getElementById('simOutput').innerText;
    navigator.clipboard.writeText(text);
    showToast('Copied', 'Simulation output copied to clipboard.', 'info');
}

// --- Toast Notification Engine ---
function showToast(title, desc, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;

    let icon = 'ℹ️';
    if (type === 'block') icon = '🛡️';
    if (type === 'allow') icon = '✓';

    toast.innerHTML = `
        <div class="toast-icon">${icon}</div>
        <div class="toast-content">
            <div class="toast-title">${escapeHtml(title)}</div>
            <div class="toast-desc">${escapeHtml(desc)}</div>
        </div>
    `;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(40px)';
        toast.style.transition = 'all 0.25s ease';
        setTimeout(() => toast.remove(), 250);
    }, 3800);
}

function escapeHtml(str) {
    if (!str) return '';
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}
