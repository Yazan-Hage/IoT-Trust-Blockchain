const CHART_COLORS = {
    normal: '#38bdf8',
    faulty: '#f59e0b',
    malicious: '#ef4444'
};

const DYNAMIC_COLORS = [
    '#a855f7', '#10b981', '#f43f5e', '#f97316', 
    '#8b5cf6', '#06b6d4', '#eab308', '#14b8a6',
    '#ec4899', '#6366f1', '#84cc16', '#0ea5e9'
];

function getColorForDevice(devId) {
    if (devId === 'dev_normal') return CHART_COLORS.normal;
    if (devId.includes('faulty')) return CHART_COLORS.faulty;
    if (devId.includes('malicious')) return CHART_COLORS.malicious;
    
    let hash = 0;
    for (let i = 0; i < devId.length; i++) {
        hash = devId.charCodeAt(i) + ((hash << 5) - hash);
    }
    return DYNAMIC_COLORS[Math.abs(hash) % DYNAMIC_COLORS.length];
}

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

let lastAlertedEventType = {};

function showToast(title, message, isError = false) {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.style.background = isError ? 'rgba(239, 68, 68, 0.9)' : 'rgba(34, 197, 94, 0.9)';
    toast.style.color = 'white';
    toast.style.padding = '15px 20px';
    toast.style.borderRadius = '8px';
    toast.style.boxShadow = '0 4px 6px rgba(0,0,0,0.3)';
    toast.style.backdropFilter = 'blur(10px)';
    toast.style.border = '1px solid rgba(255,255,255,0.2)';
    toast.style.animation = 'slideIn 0.3s ease forwards';
    toast.innerHTML = `
        <h4 style="margin: 0 0 5px 0; font-size: 1rem;">${isError ? '🚨' : '✅'} ${title}</h4>
        <p style="margin: 0; font-size: 0.9rem;">${message}</p>
    `;
    container.appendChild(toast);
    
    // Animate out after 5 seconds
    setTimeout(() => {
        toast.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 5000);
}

// Add CSS keyframes for toasts
const style = document.createElement('style');
style.innerHTML = `
    @keyframes slideIn { from { transform: translateX(100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
    @keyframes slideOut { from { transform: translateX(0); opacity: 1; } to { transform: translateX(100%); opacity: 0; } }
`;
document.head.appendChild(style);

function processData(history) {
    if (!history || history.length === 0) return;

    const latestState = {};
    const chartData = {};
    window.lastHistory = history; // Save globally for modal
    
    // Process history
    history.forEach(entry => {
        const devId = entry.device_id;
        
        // Update latest state
        latestState[devId] = {
            reputation: entry.reputation,
            isolated: entry.isolated,
            lastData: entry.data,
            lastTime: entry.timestamp,
            battery: entry.battery || 0.0,
            event_type: entry.event_type || 'Normal'
        };

        // Prepare chart data
        if (!chartData[devId]) chartData[devId] = [];
        chartData[devId].push({ x: entry.timestamp, y: entry.reputation });
    });

    // Detect Security Breaches and show Toasts (only check the latest state to avoid duplicate loops)
    Object.keys(latestState).forEach(devId => {
        const state = latestState[devId];
        if (state.event_type && state.event_type.includes("Security Breach")) {
            if (lastAlertedEventType[devId] !== state.event_type) {
                showToast("SECURITY BREACH DETECTED", `Device ${devId} attempted an attack: ${state.event_type.replace('Security Breach: ', '')}. Device isolated immediately!`, true);
                lastAlertedEventType[devId] = state.event_type;
            }
        } else if (!state.isolated) {
            lastAlertedEventType[devId] = null; // reset if restored
        }
    });

    window.latestState = latestState; // Save globally for modal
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
        
        let statusClass = isIsolated ? 'status-isolated' : 'status-trusted';
        let statusText = isIsolated ? 'ISOLATED' : 'TRUSTED';
        
        // Show Strike 1 instead of ISOLATED if it's a temp ban
        if (isIsolated && state.event_type && state.event_type.includes("Strike 1")) {
            statusClass = 'status-warning'; // Orange warning style
            statusText = 'STRIKE 1';
        }
        
        const repColor = isIsolated ? 'text-red' : 'text-green';

        let footerContent = `
            Last Data: ${state.lastData.toFixed(2)} <br>
            Step: ${state.lastTime}
        `;
        
        if (isIsolated) {
            footerContent += `<br><button onclick="event.stopPropagation(); restoreDevice('${devId}')" style="margin-top: 10px; padding: 0.3rem 0.6rem; border-radius: 6px; border: none; background: var(--accent-green); color: white; cursor: pointer; font-size: 0.8rem; font-weight: 600;">🔄 Restore Device</button>`;
        }

        // Battery Logic
        const batt = state.battery || 0;
        let batteryIcon = 'fa-battery-full';
        let batteryColor = '#22c55e'; // Green
        
        if (batt <= 10) {
            batteryIcon = 'fa-battery-empty';
            batteryColor = '#ef4444'; // Red
        } else if (batt <= 20) {
            batteryIcon = 'fa-battery-quarter';
            batteryColor = '#f59e0b'; // Orange
        } else if (batt <= 50) {
            batteryIcon = 'fa-battery-half';
        } else if (batt <= 80) {
            batteryIcon = 'fa-battery-three-quarters';
        }

        const batteryHtml = `<div style="position: absolute; bottom: 15px; right: 15px; font-size: 1rem; font-weight: 700; color: ${batteryColor}; text-shadow: 0 0 10px ${batteryColor}60; display: flex; align-items: center; gap: 5px;">
            ${Math.round(batt)}% <i class="fa-solid ${batteryIcon} fa-lg"></i>
        </div>`;

        const card = document.createElement('div');
        card.className = `device-card glass-panel`;
        card.style.position = 'relative'; // Ensure absolute positioning works for battery
        card.style.cursor = 'pointer'; // Make clickable
        card.style.transition = 'transform 0.2s';
        card.onmouseover = () => card.style.transform = 'scale(1.02)';
        card.onmouseout = () => card.style.transform = 'scale(1)';
        card.onclick = () => openDeviceDetails(devId);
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
            ${batteryHtml}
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
        if (entry.event_type && entry.event_type.includes("Security Breach")) {
            action = `<span class="badge-isolate" style="background: rgba(239, 68, 68, 0.2); color: #ef4444;">🚨 ${entry.event_type.replace('Security Breach: ', '')}</span>`;
        } else if (entry.isolated) {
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
        let color = getColorForDevice(devId);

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
    let macAddress = document.getElementById('new-device-mac').value.trim();
    if (!devId) {
        showToast("Error", "Please enter a device ID first!", true);
        return;
    }
    
    // Generate a random MAC if empty
    if (!macAddress) {
        macAddress = "00:" + [...Array(5)].map(() => Math.floor(Math.random() * 256).toString(16).padStart(2, '0').toUpperCase()).join(':');
    }

    try {
                        const response = await fetch('/api/add_device', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ device_id: devId, mac_address: macAddress })
        });
        const result = await response.json();
        if (response.ok && result.success) {
            showToast("Success", "Device " + devId + " [" + macAddress + "] added to the network!");
            document.getElementById('new-device-id').value = '';
            document.getElementById('new-device-mac').value = '';
        } else {
            showToast("Error", result.error || 'Failed to add device.', true);
        }
    } catch (e) {
        showToast("Error", 'Error connecting to backend.', true);
    }
}

// Device Details Modal Functions
let currentModalDevice = null;

async function openDeviceDetails(devId) {
    if (!window.latestState || !window.latestState[devId]) return;
    
    currentModalDevice = devId;
    const state = window.latestState[devId];
    const events = (window.lastHistory || []).filter(h => h.device_id === devId).length;
    
    document.getElementById('modal-dev-id').innerText = devId;
    document.getElementById('modal-dev-mac-address').innerText = "Loading...";
    
    // Fetch MAC address
    try {
        const response = await fetch('/api/device_macs');
        const macs = await response.json();
        document.getElementById('modal-dev-mac-address').innerText = macs[devId] || "Unknown";
    } catch (e) {
        document.getElementById('modal-dev-mac-address').innerText = "Error";
    }
    
    const statusSpan = document.getElementById('modal-dev-status');
    if (state.isolated) {
        statusSpan.innerText = 'ISOLATED';
        statusSpan.style.background = 'rgba(239, 68, 68, 0.2)';
        statusSpan.style.color = '#ef4444';
        document.getElementById('modal-restore-btn-container').style.display = 'block';
    } else {
        statusSpan.innerText = 'TRUSTED';
        statusSpan.style.background = 'rgba(34, 197, 94, 0.2)';
        statusSpan.style.color = '#22c55e';
        document.getElementById('modal-restore-btn-container').style.display = 'none';
    }
    
    document.getElementById('modal-dev-rep').innerText = state.reputation;
    document.getElementById('modal-dev-batt').innerText = Math.round(state.battery || 0) + '%';
    document.getElementById('modal-dev-temp').innerText = state.lastData.toFixed(2) + ' °C';
    document.getElementById('modal-dev-step').innerText = state.lastTime;
    document.getElementById('modal-dev-events').innerText = events;
    
    // Colorize reputation
    const repEl = document.getElementById('modal-dev-rep');
    if (state.reputation >= 80) repEl.style.color = '#22c55e';
    else if (state.reputation <= 30) repEl.style.color = '#ef4444';
    else repEl.style.color = 'var(--text-primary)';
    
    document.getElementById('device-details-modal').style.display = 'flex';
}

function closeDeviceDetails() {
    document.getElementById('device-details-modal').style.display = 'none';
    currentModalDevice = null;
}

function restoreDeviceFromModal() {
    if (currentModalDevice) {
        restoreDevice(currentModalDevice);
        closeDeviceDetails();
    }
}

// Blacklist Modal Functions
async function openBlacklistDetails() {
    try {
        const response = await fetch('/api/logs');
        const logs = await response.json();
        
        // Find all currently isolated devices from latestState
        const isolatedDevices = Object.keys(window.latestState || {}).filter(devId => window.latestState[devId].isolated);
        
        const tbody = document.getElementById('blacklist-modal-body');
        tbody.innerHTML = '';
        
        if (isolatedDevices.length === 0) {
            tbody.innerHTML = '<tr><td colspan="3" style="text-align: center; padding: 1rem; color: var(--text-secondary);">No devices are currently isolated.</td></tr>';
        } else {
            isolatedDevices.forEach(devId => {
                // Find the latest log for this device that caused isolation (or just the latest log where it is isolated)
                const devLogs = logs.filter(l => l.device_id === devId && l.is_isolated);
                let reason = "Unknown Violation";
                let exactTime = "Unknown Time";
                
                if (devLogs.length > 0) {
                    const isolatingLog = devLogs.find(l => l.event_type && l.event_type.includes("Security Breach")) || devLogs[0];
                    reason = isolatingLog.event_type;
                    if (reason.includes("Security Breach: ")) {
                        reason = `<span style="color: #ef4444; font-weight: bold;">🚨 ${reason.replace('Security Breach: ', '')}</span>`;
                    }
                    exactTime = isolatingLog.real_time || 'N/A';
                }
                
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td style="padding: 0.8rem 0.5rem; border-bottom: 1px solid var(--border-color); font-weight: bold; color: #fff;">${devId}</td>
                    <td style="padding: 0.8rem 0.5rem; border-bottom: 1px solid var(--border-color);">${reason}</td>
                    <td style="padding: 0.8rem 0.5rem; border-bottom: 1px solid var(--border-color); font-family: monospace; color: var(--text-secondary);">${exactTime}</td>
                `;
                tbody.appendChild(tr);
            });
        }
        
        document.getElementById('blacklist-modal').style.display = 'flex';
    } catch (e) {
        console.error("Error fetching blacklist details:", e);
        showToast("Error", "Could not fetch detailed logs from SQLite database.", true);
    }
}

function closeBlacklistDetails() {
    document.getElementById('blacklist-modal').style.display = 'none';
}

// System Logs Modal Functions
function openLogsModal() {
    document.getElementById('logs-modal').style.display = 'flex';
    fetchLogs();
}

function closeLogsModal() {
    document.getElementById('logs-modal').style.display = 'none';
}

async function fetchLogs() {
    try {
        const response = await fetch('/api/logs');
        const logs = await response.json();
        const tbody = document.getElementById('db-logs-body');
        tbody.innerHTML = '';
        
        if (logs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" style="text-align: center; padding: 1rem;">No logs found. Is the simulator running?</td></tr>';
            return;
        }

        logs.forEach(log => {
            const tr = document.createElement('tr');
            
            // Format reputation with colors
            let repColor = 'var(--text-primary)';
            if (log.reputation >= 80) repColor = 'var(--accent-green)';
            else if (log.reputation <= 30) repColor = '#ef4444'; // Red
            else repColor = 'var(--accent-blue)';
            
            // Format isolated status
            const isolatedBadge = log.is_isolated ? 
                '<span style="background: rgba(239, 68, 68, 0.2); color: #ef4444; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">YES</span>' : 
                '<span style="background: rgba(34, 197, 94, 0.2); color: #22c55e; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.8rem; font-weight: 600;">NO</span>';
                
            // Format event type
            let eventTypeBadge = log.event_type || 'Normal';
            if (eventTypeBadge.includes("Security Breach")) {
                eventTypeBadge = `<span style="color: #ef4444; font-weight: bold;">🚨 ${eventTypeBadge.replace('Security Breach: ', '')}</span>`;
            }

            tr.innerHTML = `
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color); color: var(--text-secondary);">${log.id}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color); color: var(--text-secondary);">Step ${log.timestamp}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color); font-family: monospace;">${log.real_time || 'N/A'}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color); font-weight: 600;">${log.device_id}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color);">${log.temperature.toFixed(2)} °C</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color); color: ${repColor}; font-weight: bold;">${log.reputation}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color);">${isolatedBadge}</td>
                <td style="padding: 0.5rem; border-bottom: 1px solid var(--border-color);">${eventTypeBadge}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error("Error fetching logs:", e);
    }
}

// Export Functions
async function exportToCSV() {
    try {
        const response = await fetch('/api/logs');
        const logs = await response.json();
        
        if (logs.length === 0) {
            alert("No logs to export!");
            return;
        }

        let csvContent = "data:text/csv;charset=utf-8,";
        csvContent += "ID,Step,Real Time,Device ID,Temperature,Reputation,Isolated,Event Type\n";
        
        logs.forEach(row => {
            const rowStr = [
                row.id,
                row.timestamp,
                row.real_time || 'N/A',
                row.device_id,
                row.temperature,
                row.reputation,
                row.is_isolated ? "YES" : "NO",
                row.event_type || 'Normal'
            ].join(",");
            csvContent += rowStr + "\n";
        });

        const encodedUri = encodeURI(csvContent);
        const link = document.createElement("a");
        link.setAttribute("href", encodedUri);
        link.setAttribute("download", "security_audit_logs.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
        showToast("Export Success", "CSV Report Downloaded Successfully!");
    } catch (e) {
        console.error(e);
        alert("Failed to export CSV");
    }
}

async function exportToPDF() {
    try {
        const response = await fetch('/api/logs');
        const logs = await response.json();
        
        if (logs.length === 0) {
            alert("No logs to export!");
            return;
        }

        const { jsPDF } = window.jspdf;
        const doc = new jsPDF();
        
        // Add Title
        doc.setFontSize(18);
        doc.text("IoT Trust & Reputation Audit Report", 14, 22);
        
        doc.setFontSize(11);
        doc.setTextColor(100);
        doc.text("Generated: " + new Date().toLocaleString(), 14, 30);
        
        const tableColumn = ["ID", "Step", "Real Time", "Device ID", "Temp", "Rep", "Isolated", "Event Type"];
        const tableRows = [];

        logs.forEach(row => {
            const rowData = [
                row.id,
                row.timestamp,
                row.real_time || 'N/A',
                row.device_id,
                row.temperature.toFixed(2),
                row.reputation,
                row.is_isolated ? "YES" : "NO",
                row.event_type || 'Normal'
            ];
            tableRows.push(rowData);
        });

        doc.autoTable({
            head: [tableColumn],
            body: tableRows,
            startY: 40,
            theme: 'grid',
            styles: { fontSize: 8 },
            headStyles: { fillColor: [15, 23, 42] }
        });

        doc.save('security_audit_logs.pdf');
        showToast("Export Success", "PDF Report Downloaded Successfully!");
    } catch (e) {
        console.error(e);
        alert("Failed to export PDF");
    }
}

async function openAllDevicesModal() {
    document.getElementById('all-devices-modal').style.display = 'flex';
    const tbody = document.getElementById('all-devices-body');
    tbody.innerHTML = '<tr><td colspan="2" style="text-align: center; padding: 2rem;">Loading devices...</td></tr>';
    
    try {
        const response = await fetch('/api/device_macs');
        const macs = await response.json();
        
        tbody.innerHTML = '';
        if (Object.keys(macs).length === 0) {
            tbody.innerHTML = '<tr><td colspan="2" style="text-align: center; padding: 2rem; color: var(--text-secondary);">No devices found</td></tr>';
            return;
        }
        
        for (const [devId, macAddress] of Object.entries(macs)) {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td style="padding: 1rem; border-bottom: 1px solid rgba(255,255,255,0.1); font-weight: bold; color: #fff;">
                    <i class="fa-solid fa-server" style="color: var(--accent-blue); margin-right: 8px;"></i> ${devId}
                </td>
                <td style="padding: 1rem; border-bottom: 1px solid rgba(255,255,255,0.1); font-family: monospace; color: var(--accent-green);">
                    ${macAddress}
                </td>
            `;
            tbody.appendChild(tr);
        }
    } catch (e) {
        tbody.innerHTML = '<tr><td colspan="2" style="text-align: center; padding: 2rem; color: #ef4444;">Failed to load devices</td></tr>';
    }
}

function closeAllDevicesModal() {
    document.getElementById('all-devices-modal').style.display = 'none';
}


// Logout Handlerm
document.getElementById('logoutBtn')?.addEventListener('click', async () => { try { await fetch('/api/logout', {method: 'POST'}); window.location.href = '/login'; } catch(e) { console.error(e); } });



