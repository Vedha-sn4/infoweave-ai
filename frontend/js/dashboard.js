const CHAT_STORAGE_KEY = "infoweave.chat.v1";
const INSIGHTS_STORAGE_KEY = "infoweave.insights.v1";
let documentSearchTimeout;
let chatHistory = [];
let documentInsights = [];

function initializeDashboard() {
    const uploadButton = document.getElementById("upload-button");
    const browseButton = document.getElementById("browse-files");
    const documentInput = document.getElementById("document-input");
    const dropZone = document.getElementById("drop-zone");
    const chatForm = document.getElementById("chat-form");
    const documentSearch = document.getElementById("document-search");
    const refreshButton = document.getElementById("refresh-documents");

    uploadButton.addEventListener("click", () => documentInput.click());
    browseButton.addEventListener("click", (event) => {
        event.stopPropagation();
        documentInput.click();
    });
    documentInput.addEventListener("change", handleDocumentUpload);
    dropZone.addEventListener("click", (event) => {
        if (event.target !== browseButton) documentInput.click();
    });
    dropZone.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            documentInput.click();
        }
    });
    ["dragenter", "dragover"].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.add("drag-over");
        });
    });
    ["dragleave", "drop"].forEach((eventName) => {
        dropZone.addEventListener(eventName, (event) => {
            event.preventDefault();
            dropZone.classList.remove("drag-over");
        });
    });
    dropZone.addEventListener("drop", (event) => {
        handleFiles(event.dataTransfer.files);
    });

    chatForm.addEventListener("submit", handleChatSubmission);
    documentSearch.addEventListener("input", () => {
        window.clearTimeout(documentSearchTimeout);
        documentSearchTimeout = window.setTimeout(
            () => loadDocuments(documentSearch.value),
            250
        );
    });
    refreshButton.addEventListener("click", () => {
        loadDocuments(documentSearch.value);
    });
    document.querySelectorAll(".suggestion-chip").forEach((button) => {
        button.addEventListener("click", () => {
            const input = document.getElementById("chat-input");
            input.value = button.textContent;
            chatForm.requestSubmit();
        });
    });
    document.querySelectorAll(".nav-link").forEach((link) => {
        link.addEventListener("click", () => {
            document.querySelectorAll(".nav-link").forEach((item) => {
                item.classList.toggle("active", item === link);
            });
        });
    });
    document.addEventListener("keydown", (event) => {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
            event.preventDefault();
            documentSearch.focus();
        }
    });

    restoreChatHistory();
    restoreInsights();
    renderInsights();
    loadDocuments();
}

function setDocumentFeedback(message, state = "") {
    const feedback = document.getElementById("document-feedback");
    feedback.textContent = message;
    feedback.className = `document-feedback ${state}`.trim();
}

function setUploadProgress(visible, percent = 0, label = "") {
    const wrapper = document.getElementById("upload-progress-wrap");
    const progress = document.getElementById("upload-progress");
    wrapper.hidden = !visible;
    progress.value = percent;
    document.getElementById("upload-progress-percent").textContent = `${percent}%`;
    document.getElementById("upload-progress-label").textContent = label;
}

function handleDocumentUpload() {
    const input = document.getElementById("document-input");
    handleFiles(input.files);
    input.value = "";
}

async function handleFiles(fileList) {
    const files = Array.from(fileList || []);
    if (!files.length) return;

    const uploadButton = document.getElementById("upload-button");
    const browseButton = document.getElementById("browse-files");
    uploadButton.disabled = true;
    browseButton.disabled = true;

    try {
        for (const file of files) {
            await uploadAndProcessFile(file);
        }
    } finally {
        uploadButton.disabled = false;
        browseButton.disabled = false;
        uploadButton.innerHTML = '<span aria-hidden="true">＋</span> Add a document';
        setUploadProgress(false);
    }
}

async function uploadAndProcessFile(file) {
    const extension = file.name.split(".").pop().toLowerCase();
    if (!["pdf", "docx", "txt"].includes(extension)) {
        setDocumentFeedback(`${file.name}: only PDF, DOCX and TXT files are supported.`, "feedback-error");
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        setDocumentFeedback(`${file.name}: files must be 10 MB or smaller.`, "feedback-error");
        return;
    }

    const uploadButton = document.getElementById("upload-button");
    uploadButton.textContent = "Adding document…";
    setUploadProgress(true, 3, `Reading ${file.name}…`);
    setDocumentFeedback(`Preparing ${file.name} for indexing…`);

    let indexedDocument;
    let extracted;
    try {
        extracted = await uploadDocument(file);
        indexedDocument = await indexDocument(file, (percent) => {
            setUploadProgress(
                true,
                Math.min(90, 8 + Math.round(percent * 0.78)),
                `Uploading and indexing ${file.name}…`
            );
        });
    } catch (error) {
        setDocumentFeedback(`Could not add ${file.name}: ${error.message}`, "feedback-error");
        console.error("Document upload/indexing error:", error);
        await loadDocuments(document.getElementById("document-search").value);
        return;
    }

    setUploadProgress(true, 92, `Extracting personal intelligence from ${file.name}…`);
    let feedback = indexedDocument.already_indexed
        ? `${file.name} was already indexed.`
        : `${file.name} indexed successfully.`;
    let feedbackState = "feedback-success";

    try {
        const analysis = await analyzeDocumentText(extracted.extracted_text);
        saveDocumentInsights({
            document_id: indexedDocument.document_id,
            filename: indexedDocument.filename || file.name,
            analyzed_at: new Date().toISOString(),
            analysis
        });
        renderInsights();
        if (analysis.huggingface_error) {
            feedback += ` SpaCy insights are available, but Hugging Face entity extraction failed: ${analysis.huggingface_error}`;
            feedbackState = "feedback-warning";
        } else {
            feedback += " Personal insights extracted.";
        }
    } catch (error) {
        feedback += ` Personal insights are unavailable: ${error.message}`;
        feedbackState = "feedback-warning";
        console.error("Personal intelligence extraction error:", error);
    }

    setUploadProgress(true, 100, "Complete");
    setDocumentFeedback(feedback, feedbackState);
    await loadDocuments(document.getElementById("document-search").value);
}

function loadStoredData(key, fallback) {
    try {
        const value = window.localStorage.getItem(key);
        return value ? JSON.parse(value) : fallback;
    } catch (error) {
        console.error(`Could not read local ${key} data:`, error);
        return fallback;
    }
}

function saveDocumentInsights(entry) {
    documentInsights = documentInsights.filter(
        (item) => item.document_id !== entry.document_id
    );
    documentInsights.unshift(entry);
    documentInsights = documentInsights.slice(0, 50);
    window.localStorage.setItem(INSIGHTS_STORAGE_KEY, JSON.stringify(documentInsights));
}

function restoreInsights() {
    const saved = loadStoredData(INSIGHTS_STORAGE_KEY, []);
    documentInsights = Array.isArray(saved) ? saved : [];
}

function renderInsights() {
    const people = [];
    const dates = [];
    const tasks = [];
    const money = [];

    documentInsights.forEach((entry) => {
        const analysis = entry.analysis || {};
        (analysis.entities || [])
            .filter((entity) => ["PERSON", "PER", "ORG"].includes(entity.label))
            .forEach((entity) => people.push({ text: entity.text, filename: entry.filename, label: entity.label }));
        (analysis.dates || []).forEach((item) => dates.push({ text: item.text, filename: entry.filename }));
        (analysis.tasks || []).forEach((item) => tasks.push({ text: item.text, filename: entry.filename, kind: "Task" }));
        (analysis.events || []).forEach((item) => tasks.push({ text: item.text, filename: entry.filename, kind: "Event" }));
        (analysis.money || []).forEach((item) => money.push({ text: item.text, filename: entry.filename }));
    });

    renderInsightList("people-insights", people, "No people or organizations found yet.");
    renderInsightList("date-insights", dates, "No dates found yet.");
    renderInsightList("task-insights", tasks, "No tasks or events found yet.");
    renderInsightList("money-insights", money, "No monetary values found yet.");
    document.getElementById("people-count").textContent = String(people.length);
    document.getElementById("date-count").textContent = String(dates.length);
    document.getElementById("task-count").textContent = String(tasks.length);
    document.getElementById("money-count").textContent = String(money.length);
}

function renderInsightList(elementId, entries, emptyMessage) {
    const container = document.getElementById(elementId);
    container.replaceChildren();
    if (!entries.length) {
        const empty = document.createElement("p");
        empty.className = "insight-empty";
        empty.textContent = emptyMessage;
        container.appendChild(empty);
        return;
    }

    entries.slice(0, 6).forEach((entry) => {
        const item = document.createElement("div");
        item.className = "insight-item";
        const text = document.createElement("span");
        text.className = "insight-item-text";
        text.textContent = entry.kind ? `${entry.kind}: ${entry.text}` : entry.text;
        const source = document.createElement("small");
        source.textContent = entry.filename;
        item.append(text, source);
        container.appendChild(item);
    });
}

async function loadDocuments(search = "") {
    const container = document.getElementById("recent-documents");
    container.className = "empty-state";
    container.textContent = "Loading your library…";

    try {
        const allDocuments = await listDocuments();
        const result = search.trim()
            ? await listDocuments(search)
            : allDocuments;
        updateDashboardStats(allDocuments);
        updateRecentDocuments(result.documents || []);
    } catch (error) {
        container.textContent = `Could not load documents: ${error.message}`;
        container.className = "empty-state document-error";
        document.getElementById("document-count").textContent = "—";
        document.getElementById("processed-count").textContent = "—";
        setDocumentFeedback("Document history is unavailable. Check the backend connection.", "feedback-error");
        console.error("Document history error:", error);
    }

    try {
        const status = await getKnowledgeStatus();
        updateKnowledgeStatus(status);
    } catch (error) {
        updateKnowledgeStatus(null);
        console.error("Knowledge base status error:", error);
    }
}

function updateDashboardStats(result) {
    const documents = result.documents || [];
    const total = Number.isFinite(result.document_count)
        ? result.document_count
        : documents.length;
    const processed = documents.filter((item) => item.processing_status === "indexed").length;
    document.getElementById("document-count").textContent = String(total);
    document.getElementById("processed-count").textContent = String(processed);
    document.getElementById("document-stat-foot").textContent =
        `${result.total ?? documents.length} shown in your library`;

    const latest = documents.find((item) => item.uploaded_at);
    const recentValue = document.getElementById("recent-upload-value");
    const recentDetail = document.getElementById("recent-upload-detail");
    if (latest) {
        recentValue.textContent = new Date(latest.uploaded_at).toLocaleDateString(undefined, {
            month: "short",
            day: "numeric"
        });
        recentDetail.textContent = latest.filename;
        recentDetail.title = latest.filename;
    } else {
        recentValue.textContent = "—";
        recentDetail.textContent = documents.length ? "Upload date unavailable" : "No recent uploads";
    }
}

function updateKnowledgeStatus(status) {
    const statusElement = document.getElementById("ai-memory-status");
    const detailElement = document.getElementById("knowledge-detail");
    const healthy = Boolean(status && status.success);
    statusElement.textContent = healthy ? "Online" : "Unavailable";
    statusElement.classList.toggle("text-error", !healthy);
    detailElement.textContent = healthy
        ? `${status.vectors_count ?? "—"} indexed passages`
        : "Knowledge base could not be reached";
}

function updateRecentDocuments(documents) {
    const container = document.getElementById("recent-documents");
    container.replaceChildren();
    if (!documents.length) {
        container.textContent = document.getElementById("document-search").value
            ? "No documents match that filename."
            : "Your library is empty. Add a document to get started.";
        container.className = "empty-state";
        return;
    }

    container.className = "document-list";
    documents.forEach((documentItem) => {
        const card = document.createElement("article");
        card.className = "document-card";

        const icon = document.createElement("div");
        icon.className = `document-icon file-${documentItem.file_type || "doc"}`;
        icon.textContent = (documentItem.file_type || "DOC").toUpperCase().slice(0, 4);
        icon.setAttribute("aria-hidden", "true");

        const info = document.createElement("div");
        info.className = "document-info";
        const filename = document.createElement("h3");
        filename.textContent = documentItem.filename;
        filename.title = documentItem.filename;
        const details = document.createElement("p");
        const uploadedAt = documentItem.uploaded_at
            ? new Date(documentItem.uploaded_at).toLocaleDateString()
            : "Date unavailable";
        details.textContent = `${uploadedAt} · ${formatFileSize(documentItem.file_size)} · ${documentItem.chunk_count} passages`;
        info.append(filename, details);

        const status = document.createElement("span");
        status.className = `document-status status-${documentItem.processing_status}`;
        status.textContent = formatProcessingStatus(documentItem.processing_status);

        const removeButton = document.createElement("button");
        removeButton.className = "document-delete";
        removeButton.type = "button";
        removeButton.textContent = "Delete";
        removeButton.disabled = ["processing", "deleting"].includes(documentItem.processing_status);
        removeButton.setAttribute("aria-label", `Delete ${documentItem.filename}`);
        removeButton.addEventListener("click", () => handleDocumentDelete(documentItem, removeButton));
        card.append(icon, info, status, removeButton);
        container.appendChild(card);
    });
}

function formatFileSize(fileSize) {
    if (!Number.isFinite(fileSize) || fileSize <= 0) return "Size unavailable";
    if (fileSize < 1024) return `${fileSize} B`;
    if (fileSize < 1024 * 1024) return `${(fileSize / 1024).toFixed(1)} KB`;
    return `${(fileSize / (1024 * 1024)).toFixed(1)} MB`;
}

function formatProcessingStatus(status) {
    const labels = {
        indexed: "Ready",
        processing: "Processing",
        failed: "Failed",
        deleting: "Deleting"
    };
    return labels[status] || status || "Unknown";
}

async function handleDocumentDelete(documentItem, button) {
    if (!window.confirm(`Delete "${documentItem.filename}" and remove it from AI search?`)) return;

    button.disabled = true;
    button.textContent = "Deleting…";
    setDocumentFeedback(`Removing ${documentItem.filename}…`);
    try {
        await deleteDocument(documentItem.id);
        documentInsights = documentInsights.filter((item) => item.document_id !== documentItem.id);
        try {
            window.localStorage.setItem(INSIGHTS_STORAGE_KEY, JSON.stringify(documentInsights));
        } catch (storageError) {
            console.error("Document was deleted, but local insights could not be updated:", storageError);
        }
        renderInsights();
        await loadDocuments(document.getElementById("document-search").value);
        setDocumentFeedback(`${documentItem.filename} was deleted.`, "feedback-success");
    } catch (error) {
        button.disabled = false;
        button.textContent = "Delete";
        setDocumentFeedback(`Could not delete ${documentItem.filename}: ${error.message}`, "feedback-error");
        console.error("Document deletion error:", error);
    }
}

function restoreChatHistory() {
    const saved = loadStoredData(CHAT_STORAGE_KEY, []);
    chatHistory = Array.isArray(saved) ? saved : [];
    chatHistory.forEach((message) => {
        addChatMessage(message.content, message.role, message.sources || [], message.error || false);
    });
}

function saveChatHistory() {
    try {
        window.localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(chatHistory.slice(-40)));
    } catch (error) {
        document.querySelector(".chat-disclaimer").textContent =
            `Conversation history could not be saved in this browser: ${error.message}`;
        console.error("Could not save chat history:", error);
    }
}

function addChatMessage(message, sender, sources = [], isError = false) {
    const chatMessages = document.getElementById("chat-messages");
    const placeholder = document.getElementById("chat-placeholder");
    placeholder.classList.add("hidden");

    const messageElement = document.createElement("article");
    messageElement.className = `message ${sender === "user" ? "user-message" : "ai-message"}`;
    if (isError) messageElement.classList.add("message-error");

    const label = document.createElement("span");
    label.className = "message-label";
    label.textContent = sender === "user" ? "You" : "InfoWeave AI";
    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = message;
    messageElement.append(label, content);

    if (sender === "ai" && sources.length) {
        const section = document.createElement("div");
        section.className = "source-section";
        const heading = document.createElement("div");
        heading.className = "source-heading";
        heading.textContent = "SOURCES FROM YOUR DOCUMENTS";
        section.appendChild(heading);

        sources.forEach((source) => {
            const sourceItem = document.createElement("div");
            sourceItem.className = "source-item";
            const filename = document.createElement("strong");
            filename.textContent = source.filename || "Unknown document";
            const details = document.createElement("span");
            const similarity = typeof source.similarity_score === "number"
                ? ` · Similarity ${(source.similarity_score * 100).toFixed(1)}%`
                : "";
            details.textContent = `Passage ${source.chunk_id ?? "—"}${similarity}`;
            sourceItem.append(filename, details);
            if (source.relevant_text) {
                const passage = document.createElement("p");
                passage.className = "source-passage";
                passage.textContent = source.relevant_text;
                sourceItem.appendChild(passage);
            }
            section.appendChild(sourceItem);
        });
        messageElement.appendChild(section);
    }

    chatMessages.appendChild(messageElement);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function handleChatSubmission(event) {
    event.preventDefault();
    const chatInput = document.getElementById("chat-input");
    const sendButton = document.getElementById("send-button");
    const question = chatInput.value.trim();
    if (!question) return;

    chatHistory.push({ role: "user", content: question });
    chatHistory = chatHistory.slice(-40);
    saveChatHistory();
    addChatMessage(question, "user");
    chatInput.value = "";
    chatInput.disabled = true;
    sendButton.disabled = true;
    sendButton.querySelector("span:first-child").textContent = "Thinking";

    const loading = document.createElement("div");
    loading.className = "chat-loading";
    loading.innerHTML = '<span class="typing-dots" aria-hidden="true"><i></i><i></i><i></i></span><span>Searching your documents…</span>';
    const chatMessages = document.getElementById("chat-messages");
    chatMessages.appendChild(loading);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const result = await askAIQuestion(question, 5);
        const answer = result.answer || "The backend did not return an answer.";
        const sources = Array.isArray(result.sources) ? result.sources : [];
        chatHistory.push({ role: "ai", content: answer, sources });
        chatHistory = chatHistory.slice(-40);
        saveChatHistory();
        addChatMessage(answer, "ai", sources);
    } catch (error) {
        console.error("AI chat error:", error);
        const message = `I couldn't answer that just now: ${error.message}`;
        chatHistory.push({ role: "ai", content: message, sources: [], error: true });
        chatHistory = chatHistory.slice(-40);
        saveChatHistory();
        addChatMessage(message, "ai", [], true);
    } finally {
        loading.remove();
        chatInput.disabled = false;
        sendButton.disabled = false;
        sendButton.querySelector("span:first-child").textContent = "Send";
        chatInput.focus();
    }
}
