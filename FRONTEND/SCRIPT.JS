const fileInput = document.getElementById('file-input');
const fileNameDisplay = document.getElementById('file-name');
const analyzeBtn = document.getElementById('analyze-btn');
const uploadSection = document.getElementById('upload-section');
const loadingSpinner = document.getElementById('loading-spinner');
const resultsDashboard = document.getElementById('results-dashboard');

let selectedFile = null;

// Handle file selection
fileInput.addEventListener('change', (event) => {
    selectedFile = event.target.files[0];
    if (selectedFile) {
        fileNameDisplay.textContent = `Selected: ${selectedFile.name}`;
        analyzeBtn.disabled = false;
    }
});

// Handle the API call
analyzeBtn.addEventListener('click', async () => {
    if (!selectedFile) return;

    // UI transitions
    uploadSection.classList.add('hidden');
    loadingSpinner.classList.remove('hidden');

    // Prepare the file for sending
    const formData = new FormData();
    formData.append('file', selectedFile);

    try {
        // Send to your local Python Server
        const response = await fetch('http://127.0.0.1:8000/api/audit', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) throw new Error("Server error occurred.");

        const data = await response.json();
        
        // Hide spinner, show dashboard
        loadingSpinner.classList.add('hidden');
        resultsDashboard.classList.remove('hidden');
        
        // Build the UI with the AI report
        renderReport(data.report);

    } catch (error) {
        console.error("Error:", error);
        alert("Failed to analyze document. Ensure your FastAPI server is running.");
        location.reload();
    }
});

function renderReport(report) {
    const gdprContainer = document.getElementById('gdpr-results');
    const nistContainer = document.getElementById('nist-results');

    // Clear previous results
    gdprContainer.innerHTML = '';
    nistContainer.innerHTML = '';

    // Render GDPR
    report.GDPR.forEach(rule => {
        gdprContainer.appendChild(createRuleCard(rule));
    });

    // Render NIST
    report.NIST_CSF.forEach(rule => {
        nistContainer.appendChild(createRuleCard(rule));
    });
}

function createRuleCard(rule) {
    // We now read the exact status sent by the Python LLM
    const passed = rule.status === "PASS";
    const card = document.createElement('div');
    
    card.className = `rule-item ${passed ? 'pass' : 'fail'}`;
    
    let htmlContent = `
        <div class="rule-header">
            <span>${rule.category}</span>
            <span class="status-badge">${passed ? 'COMPLIANT' : 'MISSING'}</span>
        </div>
        <div class="excerpt" style="color: ${passed ? '#94a3b8' : '#ef4444'};">
            <strong>AI Auditor:</strong> ${rule.reason}
        </div>
    `;

    card.innerHTML = htmlContent;
    return card;
}