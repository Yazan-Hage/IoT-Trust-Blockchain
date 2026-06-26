const CHART_COLORS = {
    normal: '#38bdf8',
    faulty: '#f59e0b',
    malicious: '#ef4444'
};

let reputationChart = null;

async function fetchDashboardData() {
    try {
        // Cache busting to ensure we get fresh data
        const response = await fetch(`dashboard_data.json?t=${new Date().getTime()}`);
        if (!response.ok) return null;
        return await response.json();
    } catch (e) {
        console.log("Waiting for data...");
        return null;
    }
}

function processData(history) {
    if (!history || history.length === 0) return;

    const latestState = {};
    const chartData = {};
    
    // Process history
    history.forEach(entry => {
        const devId = entry.device_id;
        
        // Update latest state
        latestState[devId] = {
            reputation: entry.reputation,
            isolated: entry.isolated,
            lastData: entry.data,
            lastTime: entry.timestamp
        };

        // Prepare chart data
        if (!chartData[devId]) chartData[devId] = [];
        chartData[devId].push({ x: entry.timestamp, y: entry.reputation });
    });

    updateStats(latestState);
    updateDeviceCards(latestState);
    updateTable(history);
    updateChart(chartData);
}

function updateStats(latestState) {
    const devices = Object.keys(latestState);
    const total = devices.length;
    let isolated = 0;
    
    devices.forEach(d => {
        if (latestState[d].isolated) isolated++;
    });

    document.getElementById('total-devices').innerText = total;
    document.getElementById('trusted-devices').innerText = total - isolated;
    document.getElementById('isolated-devices').innerText = isolated;
}

function updateDeviceCards(latestState) {
    const grid = document.getElementById('devices-grid');
    grid.innerHTML = ''; // Clear

    Object.keys(latestState).sort().forEach(devId => {
        const state = latestState[devId];
        const isIsolated = state.isolated;
        const statusClass = isIsolated ? 'status-isolated' : 'status-trusted';
        const statusText = isIsolated ? 'ISOLATED' : 'TRUSTED';
        const repColor = isIsolated ? 'text-red' : 'text-green';

        let footerContent = `
            Last Data: ${state.lastData.toFixed(2)} <br>
            Step: ${state.lastTime}
        `;
        
        if (isIsolated) {
            footerContent += `<br><button onclick="restoreDevice('${devId}')" style="margin-top: 10px; padding: 0.3rem 0.6rem; border-radius: 6px; border: none; background: var(--accent-green); color: white; cursor: pointer; font-size: 0.8rem; font-weight: 600;">🔄 Restore Device</button>`;
        }

        const card = document.createElement('div');
        card.className = `device-card glass-panel`;
        card.innerHTML = `
            <div class="device-header">
                <span class="device-id">${devId}</span>
                <span class="device-status ${statusClass}">${statusText}</span>
            </div>
            <div class="device-rep ${repColor}">
                ${state.reputation}
            </div>
            <div class="device-footer" style="color: var(--text-secondary); font-size: 0.9rem;">
                ${footerContent}
            </div>
        `;
        grid.appendChild(card);
    });
}

function updateTable(history) {
    const tbody = document.getElementById('events-body');
    tbody.innerHTML = '';

    // Show last 10 events reversed
    const recent = history.slice(-10).reverse();

    recent.forEach(entry => {
        const tr = document.createElement('tr');
        
        let action = `<span class="badge-update">Reputation Update</span>`;
        if (entry.isolated) {
            action = `<span class="badge-isolate">Device Isolated!</span>`;
        }

        tr.innerHTML = `
            <td>Step ${entry.timestamp}</td>
            <td style="font-family: monospace;">${entry.device_id}</td>
            <td>${action}</td>
            <td>${entry.reputation}</td>
        `;
        tbody.appendChild(tr);
    });
}

function updateChart(chartData) {
    const ctx = document.getElementById('reputationChart').getContext('2d');
    
    const datasets = Object.keys(chartData).map(devId => {
        let color = CHART_COLORS.normal;
        if (devId.includes('faulty')) color = CHART_COLORS.faulty;
        if (devId.includes('malicious')) color = CHART_COLORS.malicious;

        return {
            label: devId,
            data: chartData[devId],
            borderColor: color,
            backgroundColor: color,
            tension: 0.2, // Make it slightly more jagged like a real graph
            borderWidth: 2,
            pointRadius: 3, // Show points clearly
            pointBackgroundColor: color
        };
    });

    if (reputationChart) {
        reputationChart.data.datasets = datasets;
        // Keep x-axis moving smoothly
        const allTimestamps = datasets[0].data.map(d => d.x);
        reputationChart.data.labels = allTimestamps;
        reputationChart.update('none'); // Update without animation for smoother live data
    } else {
        const allTimestamps = datasets[0] ? datasets[0].data.map(d => d.x) : [];
        reputationChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: allTimestamps,
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 105,
                        grid: { color: 'rgba(255, 255, 255, 0.1)' },
                        ticks: { color: '#94a3b8' },
                        title: {
                            display: true,
                            text: 'Reputation Score (Y)',
                            color: '#f8fafc',
                            font: { size: 14 }
                        }
                    },
                    x: {
                        grid: { color: 'rgba(255, 255, 255, 0.05)' },
                        ticks: { color: '#94a3b8' },
                        title: {
                            display: true,
                            text: 'Simulation Step / Time (X)',
                            color: '#f8fafc',
                            font: { size: 14 }
                        }
                    }
                },
                plugins: {
                    legend: {
                        labels: { color: '#f8fafc' }
                    }
                }
            }
        });
    }
}

// Poll every 1 second
setInterval(async () => {
    const data = await fetchDashboardData();
    if (data) {
        processData(data);
    }
}, 1000);

// Initial load
fetchDashboardData().then(data => {
    if (data) processData(data);
});

// API Calls to Flask Backend
async function restoreDevice(devId) {
    try {
        const response = await fetch('/api/restore', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device_id: devId })
        });
        const result = await response.json();
        if (result.success) {
            alert(`Restore command sent for ${devId}! Wait for the next simulation step.`);
        } else {
            alert('Failed to send restore command.');
        }
    } catch (e) {
        alert('Error connecting to backend.');
    }
}

async function updateConfig() {
    const maxTemp = document.getElementById('threshold-input').value;
    try {
        const response = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ max_threshold: maxTemp })
        });
        const result = await response.json();
        if (result.success) {
            alert(`Config applied! Max Temp is now ${maxTemp}.`);
        } else {
            alert('Failed to apply config.');
        }
    } catch (e) {
        alert('Error connecting to backend.');
    }
}

async function addDevice() {
    const devId = document.getElementById('new-device-id').value.trim();
    if (!devId) {
        alert("Please enter a device ID first!");
        return;
    }
    try {
        const response = await fetch('/api/add_device', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device_id: devId })
        });
        const result = await response.json();
        if (result.success) {
            alert(`Device ${devId} added to the network!`);
            document.getElementById('new-device-id').value = '';
        } else {
            alert('Failed to add device.');
        }
    } catch (e) {
        alert('Error connecting to backend.');
    }
}
