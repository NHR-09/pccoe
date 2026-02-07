// Tab switching
function showTab(tabName, event) {
    const tabs = document.querySelectorAll('.tab');
    const contents = document.querySelectorAll('.tab-content');
    
    tabs.forEach(tab => tab.classList.remove('active'));
    contents.forEach(content => content.classList.remove('active'));
    
    event.target.classList.add('active');
    document.getElementById(tabName).classList.add('active');
}

// Evidence click handler - XSS protection
function openEvidence(filePath, lineStart, lineEnd) {
    const sanitizedPath = String(filePath).replace(/[<>"']/g, '');
    alert(`Open in IDE:\n${sanitizedPath}\nLines: ${lineStart}-${lineEnd}`);
}

// Confidence badge
function getConfidenceBadge(confidence) {
    const safeConfidence = Number(confidence) || 0;
    const level = safeConfidence > 0.7 ? 'high' : safeConfidence > 0.4 ? 'medium' : 'low';
    const label = safeConfidence > 0.7 ? 'High' : safeConfidence > 0.4 ? 'Medium' : 'Low';
    return `<span class="confidence confidence-${level}">${label} (${(safeConfidence * 100).toFixed(0)}%)</span>`;
}

// Evidence link - XSS protection
function createEvidenceLink(ev) {
    if (!ev || !ev.file_path) return '';
    const sanitizedPath = String(ev.file_path).replace(/[<>"'&]/g, (c) => {
        return {'<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;','&':'&amp;'}[c];
    });
    const lineStart = Number(ev.line_start) || 0;
    const lineEnd = Number(ev.line_end) || 0;
    return `<span class="evidence" onclick="openEvidence('${sanitizedPath}', ${lineStart}, ${lineEnd})">${sanitizedPath}:${lineStart}-${lineEnd}</span>`;
}

// Sanitize HTML
function sanitizeHTML(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

// Render macro analysis
function renderMacro(data) {
    const container = document.getElementById('macro-content');
    if (!data || !Array.isArray(data) || data.length === 0) {
        container.innerHTML = '<div class="empty-state">No macro analysis available</div>';
        return;
    }
    
    let html = '';
    data.forEach(item => {
        if (!item) return;
        html += `<div class="card">
            <strong>${sanitizeHTML(item.point)}</strong><br>
            <div style="margin-top: 10px;">
                ${Array.isArray(item.evidence) ? item.evidence.map(ev => createEvidenceLink(ev)).join('') : ''}
            </div>
        </div>`;
    });
    container.innerHTML = html;
}

// Render architecture
function renderArchitecture(data) {
    const container = document.getElementById('architecture-content');
    if (!data || !Array.isArray(data) || data.length === 0) {
        container.innerHTML = '<div class="empty-state">No architectural hypotheses available</div>';
        return;
    }
    
    let html = '';
    data.forEach(hyp => {
        if (!hyp) return;
        html += `<div class="card hypothesis">
            <h3>${sanitizeHTML(hyp.style)}</h3>
            ${getConfidenceBadge(hyp.confidence)}
            <div style="margin-top: 10px;">
                ${Array.isArray(hyp.evidence) ? hyp.evidence.map(ev => `
                    ${createEvidenceLink(ev)}
                    ${ev.note ? `<br><small>${sanitizeHTML(ev.note)}</small>` : ''}
                `).join('') : ''}
            </div>
        </div>`;
    });
    container.innerHTML = html;
}

// Render violations
function renderViolations(data) {
    const container = document.getElementById('violations-content');
    if (!data || !Array.isArray(data) || data.length === 0) {
        container.innerHTML = '<div class="empty-state">No violations detected</div>';
        return;
    }
    
    let html = '';
    data.forEach(v => {
        if (!v) return;
        html += `<div class="card violation">
            <h3>${sanitizeHTML(String(v.type || '').replace(/_/g, ' ').toUpperCase())}</h3>
            <p>${sanitizeHTML(v.description)}</p>
            <div style="margin-top: 10px;">
                ${Array.isArray(v.evidence) ? v.evidence.map(ev => createEvidenceLink(ev)).join('') : ''}
            </div>
        </div>`;
    });
    container.innerHTML = html;
}

// Render risks
function renderRisks(data) {
    const container = document.getElementById('risks-content');
    if (!data || !Array.isArray(data) || data.length === 0) {
        container.innerHTML = '<div class="empty-state">No high-risk nodes identified</div>';
        return;
    }
    
    let html = '';
    data.forEach(risk => {
        if (!risk) return;
        const riskScore = Number(risk.risk_score) || 0;
        html += `<div class="card risk">
            <h3>${sanitizeHTML(risk.qualified_name)}</h3>
            <span class="risk-score">Risk: ${(riskScore * 100).toFixed(0)}%</span>
            <ul>
                ${Array.isArray(risk.reasons) ? risk.reasons.map(r => `<li>${sanitizeHTML(r)}</li>`).join('') : ''}
            </ul>
        </div>`;
    });
    container.innerHTML = html;
}

// Render micro/impact
function renderMicro(data) {
    const container = document.getElementById('micro-content');
    if (!data || !data.target_node_id) {
        container.innerHTML = '<div class="empty-state">No impact analysis available</div>';
        return;
    }
    
    const blastScore = Number(data.blast_radius_score) || 0;
    let html = `
        <div class="card">
            <h3>Target: ${sanitizeHTML(data.target_node_id)}</h3>
            <p>${sanitizeHTML(data.role)}</p>
        </div>
        
        <div class="blast-radius">
            <h3>Blast Radius: ${(blastScore * 100).toFixed(0)}%</h3>
            <ul>
                ${Array.isArray(data.blast_radius_detail) ? data.blast_radius_detail.map(d => `<li>${sanitizeHTML(d)}</li>`).join('') : ''}
            </ul>
        </div>
        
        <h3>Direct Consumers</h3>
    `;
    
    if (Array.isArray(data.direct_consumers)) {
        data.direct_consumers.forEach(consumer => {
            if (!consumer) return;
            html += `<div class="card">
                <strong>${sanitizeHTML(consumer.qualified_name)}</strong><br>
                <div style="margin-top: 10px;">
                    ${Array.isArray(consumer.evidence) ? consumer.evidence.map(ev => createEvidenceLink(ev)).join('') : ''}
                </div>
            </div>`;
        });
    }
    
    container.innerHTML = html;
}

// Load data from JSON
async function loadData() {
    try {
        const response = await fetch('final_result.json');
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        
        document.getElementById('timestamp').textContent = `Generated: ${new Date().toLocaleString()}`;
        
        renderMacro(data.macro || []);
        renderArchitecture(data.architecture?.architectural_hypotheses || []);
        renderViolations(data.architecture?.violations || []);
        renderRisks(data.top_risks || data.analysis?.top_risks || []);
        renderMicro(data.micro || {});
    } catch (error) {
        console.error('Error loading data:', error);
        document.querySelector('.container').innerHTML = `
            <div class="empty-state">
                <h2>Error Loading Report</h2>
                <p>Could not load final_result.json: ${sanitizeHTML(error.message)}</p>
            </div>
        `;
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', loadData);
