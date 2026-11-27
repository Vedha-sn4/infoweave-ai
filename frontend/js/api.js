
const API_BASE_URL =
    window.INFOWEAVE_CONFIG?.apiBaseUrl ||
    "http://127.0.0.1:8000";
const API_VERSION = `${API_BASE_URL}/api/v1`;

// --------------------------------------
// 1. Common API response handler
// --------------------------------------

async function handleAPIResponse(response) {
    let data;
    try {
        data = await response.json();
    } catch {
        throw new Error(`The backend returned an invalid response (${response.status}).`);
    }

    if (!response.ok) {
        throw new Error(
            (data && data.detail) || `Request failed with status ${response.status}`
        );
    }

    return data;
}

// --------------------------------------
// 2. Check backend health
// --------------------------------------

async function checkBackendHealth() {
    const statusText = document.getElementById("backend-status");
    const statusDots = document.querySelectorAll(".status-dot");
    const connectionLabel = document.getElementById("connection-label");

    try {
        const response = await fetch(`${API_VERSION}/health`);
        const data = await handleAPIResponse(response);

        const healthy = data.backend === "healthy";

        if (statusText) {
            statusText.textContent = healthy
                ? "Backend connected"
                : "Backend unavailable";
        }

        statusDots.forEach((dot) => {
            dot.style.backgroundColor = healthy ? "#63d8ad" : "#ff8491";
        });
        if (connectionLabel) {
            connectionLabel.textContent = healthy ? "Backend connected" : "Backend unavailable";
        }

        return data;

    } catch (error) {
        if (statusText) {
            statusText.textContent = "Backend disconnected";
        }

        statusDots.forEach((dot) => {
            dot.style.backgroundColor = "#ff8491";
        });
        if (connectionLabel) connectionLabel.textContent = "Backend disconnected";

        console.error("Backend connection error:", error);
        throw error;
    }
}

// --------------------------------------
// 3. Upload document and extract text
// --------------------------------------

async function uploadDocument(file) {
    const formData = new FormData();
    formData.append("file", file);

    const response = await fetch(
        `${API_VERSION}/documents/upload`,
        {
            method: "POST",
            body: formData
        }
    );

    return await handleAPIResponse(response);
}

// --------------------------------------
// 4. Upload and index document in Qdrant
// --------------------------------------

async function indexDocument(file, onProgress = () => {}) {
    const formData = new FormData();
    formData.append("file", file);

    return new Promise((resolve, reject) => {
        const request = new XMLHttpRequest();
        request.open("POST", `${API_VERSION}/knowledge/index`);
        request.upload.addEventListener("progress", (event) => {
            if (event.lengthComputable) {
                onProgress(Math.round((event.loaded / event.total) * 100));
            }
        });
        request.addEventListener("load", () => {
            let data;
            try {
                data = JSON.parse(request.responseText);
            } catch {
                reject(new Error(`The backend returned an invalid response (${request.status}).`));
                return;
            }

            if (request.status < 200 || request.status >= 300) {
                reject(new Error(data.detail || `Request failed with status ${request.status}`));
                return;
            }

            resolve(data);
        });
        request.addEventListener("error", () => {
            reject(new Error("Could not reach the backend while uploading the document."));
        });
        request.addEventListener("abort", () => {
            reject(new Error("The document upload was cancelled."));
        });
        request.send(formData);
    });
}

// --------------------------------------
// 5. Document history and deletion
// --------------------------------------

async function listDocuments(search = "") {
    const url = new URL(`${API_VERSION}/documents`);
    if (search.trim()) {
        url.searchParams.set("search", search.trim());
    }
    const response = await fetch(url);
    return await handleAPIResponse(response);
}

async function analyzeDocumentText(text) {
    const response = await fetch(`${API_VERSION}/documents/analyze`, {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Accept": "application/json"
        },
        body: JSON.stringify({ text })
    });

    const analysis = await handleAPIResponse(response);
    const hasPeopleOrOrganizations = (analysis.entities || []).some((entity) =>
        ["PERSON", "PER", "ORG"].includes(entity.label)
    );

    if (!hasPeopleOrOrganizations) {
        try {
            const entityResponse = await fetch(`${API_VERSION}/documents/analyze/huggingface`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                },
                body: JSON.stringify({ text })
            });
            const entityAnalysis = await handleAPIResponse(entityResponse);
            const entities = (entityAnalysis.entities || []).map((entity) => ({
                ...entity,
                label: entity.label === "PER" ? "PERSON" : entity.label
            }));
            analysis.entities = [...(analysis.entities || []), ...entities];
        } catch (error) {
            analysis.huggingface_error = error.message;
            console.error("Hugging Face entity fallback failed:", error);
        }
    }

    return analysis;
}

async function deleteDocument(documentId) {
    const response = await fetch(
        `${API_VERSION}/documents/${encodeURIComponent(documentId)}`,
        { method: "DELETE" }
    );

    return await handleAPIResponse(response);
}

// --------------------------------------
// 6. Check Qdrant database status
// --------------------------------------

async function getKnowledgeStatus() {
    const response = await fetch(
        `${API_VERSION}/knowledge/status`
    );

    return await handleAPIResponse(response);
}

// --------------------------------------
// 7. Ask questions using RAG
// --------------------------------------

async function askAIQuestion(question, topK = 5) {
    if (!question || !question.trim()) {
        throw new Error("Please enter a question.");
    }

    const response = await fetch(
        `${API_VERSION}/rag/ask`,
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            body: JSON.stringify({
                question: question.trim(),
                top_k: topK
            })
        }
    );

    return await handleAPIResponse(response);
}
