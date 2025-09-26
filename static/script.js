const API_BASE = 'http://localhost:8000';
const results = document.getElementById('results');

function showResult(data, isError = false) {
    results.textContent = JSON.stringify(data, null, 2);
    results.className = isError ? 'error' : 'success';
}

// Create Project
document.getElementById('projectForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = document.getElementById('title').value;
    const description = document.getElementById('description').value;
    
    try {
        const response = await fetch(`${API_BASE}/projects`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description })
        });
        const data = await response.json();
        showResult(data, !response.ok);
        if (response.ok) e.target.reset();
    } catch (error) {
        showResult({ error: error.message }, true);
    }
});

// Upload Asset
document.getElementById('assetForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const projectId = document.getElementById('projectId').value;
    const file = document.getElementById('assetFile').files[0];
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/projects/${projectId}/assets`, {
            method: 'POST',
            body: formData
        });
        const data = await response.json();
        showResult(data, !response.ok);
        if (response.ok) e.target.reset();
    } catch (error) {
        showResult({ error: error.message }, true);
    }
});

// Render Project
document.getElementById('renderForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const projectId = document.getElementById('renderProjectId').value;
    
    try {
        const response = await fetch(`${API_BASE}/projects/${projectId}/render`, {
            method: 'POST'
        });
        const data = await response.json();
        showResult(data, !response.ok);
        if (response.ok) e.target.reset();
    } catch (error) {
        showResult({ error: error.message }, true);
    }
});

// Check Job Status
document.getElementById('jobForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const jobId = document.getElementById('jobId').value;
    
    try {
        const response = await fetch(`${API_BASE}/jobs/${jobId}`);
        const data = await response.json();
        showResult(data, !response.ok);
    } catch (error) {
        showResult({ error: error.message }, true);
    }
});

// Log Analytics
document.getElementById('analyticsForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const project_id = parseInt(document.getElementById('analyticsProjectId').value);
    const event_type = document.getElementById('eventType').value;
    
    try {
        const response = await fetch(`${API_BASE}/analytics`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ project_id, event_type })
        });
        const data = await response.json();
        showResult(data, !response.ok);
        if (response.ok) e.target.reset();
    } catch (error) {
        showResult({ error: error.message }, true);
    }
});