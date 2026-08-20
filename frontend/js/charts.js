// Real-time Chart.js manager for Agent WAF SOC Dashboard
let trafficChart = null;
let threatPieChart = null;

const MAX_CHART_POINTS = 20;

function initCharts() {
    // 1. Traffic Timeline Chart (Compact Fixed Height)
    const canvasTraffic = document.getElementById('trafficChart');
    if (!canvasTraffic) return;
    const ctxTraffic = canvasTraffic.getContext('2d');
    
    // Gradient backgrounds
    const gradAllowed = ctxTraffic.createLinearGradient(0, 0, 0, 140);
    gradAllowed.addColorStop(0, 'rgba(16, 185, 129, 0.25)');
    gradAllowed.addColorStop(1, 'rgba(16, 185, 129, 0.0)');

    const gradBlocked = ctxTraffic.createLinearGradient(0, 0, 0, 140);
    gradBlocked.addColorStop(0, 'rgba(244, 63, 94, 0.25)');
    gradBlocked.addColorStop(1, 'rgba(244, 63, 94, 0.0)');

    const gradShadow = ctxTraffic.createLinearGradient(0, 0, 0, 140);
    gradShadow.addColorStop(0, 'rgba(245, 158, 11, 0.25)');
    gradShadow.addColorStop(1, 'rgba(245, 158, 11, 0.0)');

    trafficChart = new Chart(ctxTraffic, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Allowed',
                    data: [],
                    borderColor: '#10b981',
                    backgroundColor: gradAllowed,
                    borderWidth: 2,
                    tension: 0.35,
                    fill: true,
                    pointRadius: 3,
                    pointHoverRadius: 5
                },
                {
                    label: 'Blocked',
                    data: [],
                    borderColor: '#f43f5e',
                    backgroundColor: gradBlocked,
                    borderWidth: 2,
                    tension: 0.35,
                    fill: true,
                    pointRadius: 3,
                    pointHoverRadius: 5
                },
                {
                    label: 'Shadow',
                    data: [],
                    borderColor: '#f59e0b',
                    backgroundColor: gradShadow,
                    borderWidth: 2,
                    tension: 0.35,
                    fill: true,
                    pointRadius: 3,
                    pointHoverRadius: 5
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: { duration: 250 },
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    display: false // Custom pills in UI
                },
                tooltip: {
                    backgroundColor: 'rgba(10, 15, 26, 0.95)',
                    titleFont: { family: 'JetBrains Mono', size: 11 },
                    bodyFont: { family: 'Inter', size: 11 },
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1,
                    padding: 8
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.03)' },
                    ticks: { color: '#64748b', font: { family: 'JetBrains Mono', size: 9 }, maxTicksLimit: 6 }
                },
                y: {
                    beginAtZero: true,
                    grid: { color: 'rgba(255, 255, 255, 0.04)' },
                    ticks: { color: '#64748b', stepSize: 1, font: { family: 'JetBrains Mono', size: 9 } }
                }
            }
        }
    });

    // 2. Threat Doughnut Chart
    const canvasPie = document.getElementById('threatPieChart');
    if (!canvasPie) return;
    const ctxPie = canvasPie.getContext('2d');
    threatPieChart = new Chart(ctxPie, {
        type: 'doughnut',
        data: {
            labels: ['Rate Limits', 'Param / SQLi', 'Data Scope', 'Sequence Violations'],
            datasets: [{
                data: [1, 1, 1, 1],
                backgroundColor: ['#f59e0b', '#f43f5e', '#a855f7', '#06b6d4'],
                borderColor: '#080c14',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { 
                        color: '#94a3b8', 
                        font: { family: 'Inter', size: 10 },
                        boxWidth: 10,
                        padding: 8
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(10, 15, 26, 0.95)',
                    bodyFont: { family: 'Inter', size: 11 },
                    borderColor: 'rgba(255, 255, 255, 0.1)',
                    borderWidth: 1
                }
            },
            cutout: '68%'
        }
    });
}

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

function formatISTTime(timestamp) {
    const d = parseISTDate(timestamp);
    return d.toLocaleTimeString('en-IN', {
        timeZone: 'Asia/Kolkata',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: true
    }).toLowerCase();
}

function initChartWithHistory(events) {
    if (!trafficChart || !events || !events.length) return;
    
    const labels = [];
    const allowed = [];
    const blocked = [];
    const shadow = [];

    const recent = events.slice(-MAX_CHART_POINTS);
    for (const evt of recent) {
        labels.push(formatISTTime(evt.timestamp));
        allowed.push(evt.disposition === 'ALLOW' ? 1 : 0);
        blocked.push(evt.disposition === 'BLOCK' ? 1 : 0);
        shadow.push(evt.disposition === 'SHADOW_BLOCK' ? 1 : 0);
    }
    
    trafficChart.data.labels = labels;
    trafficChart.data.datasets[0].data = allowed;
    trafficChart.data.datasets[1].data = blocked;
    trafficChart.data.datasets[2].data = shadow;
    trafficChart.update();
}

function updateChartsWithEvent(event) {
    if (!trafficChart) return;

    const timeLabel = formatISTTime(event.timestamp || Date.now());

    if (trafficChart.data.labels.length >= MAX_CHART_POINTS) {
        trafficChart.data.labels.shift();
        trafficChart.data.datasets[0].data.shift();
        trafficChart.data.datasets[1].data.shift();
        trafficChart.data.datasets[2].data.shift();
    }

    trafficChart.data.labels.push(timeLabel);
    trafficChart.data.datasets[0].data.push(event.disposition === 'ALLOW' ? 1 : 0);
    trafficChart.data.datasets[1].data.push(event.disposition === 'BLOCK' ? 1 : 0);
    trafficChart.data.datasets[2].data.push(event.disposition === 'SHADOW_BLOCK' ? 1 : 0);

    trafficChart.update('none');
}

function updateThreatPieChart(topThreats) {
    if (!threatPieChart || !topThreats || topThreats.length === 0) return;

    const labels = topThreats.map(t => {
        const name = t.rule_name || '';
        return name.length > 22 ? name.substring(0, 20) + '..' : name;
    });
    const data = topThreats.map(t => t.count);

    threatPieChart.data.labels = labels;
    threatPieChart.data.datasets[0].data = data;
    threatPieChart.update();
}

function switchChartTab(tab) {
    const container = document.getElementById('chartsContainer');
    const timelineBox = document.getElementById('timelineBox');
    const threatsBox = document.getElementById('threatsBox');

    document.querySelectorAll('.chart-tab-btn').forEach(btn => btn.classList.remove('active'));

    if (tab === 'timeline') {
        document.getElementById('btnChartTimeline').classList.add('active');
        container.className = 'charts-compact-container';
        timelineBox.style.display = 'flex';
        threatsBox.style.display = 'none';
    } else if (tab === 'threats') {
        document.getElementById('btnChartThreats').classList.add('active');
        container.className = 'charts-compact-container';
        timelineBox.style.display = 'none';
        threatsBox.style.display = 'flex';
    } else {
        document.getElementById('btnChartBoth').classList.add('active');
        container.className = 'charts-compact-container charts-split';
        timelineBox.style.display = 'flex';
        threatsBox.style.display = 'flex';
    }
}
