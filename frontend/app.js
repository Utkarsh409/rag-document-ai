/**
 * app.js
 * ------
 * Frontend logic for RAG Document Intelligence System.
 * Handles file upload, document listing, and Q&A chat.
 */

const API_URL = "http://127.0.0.1:8000";

// ============== Init ==============

document.addEventListener("DOMContentLoaded", () => {
    setupUploadArea();
    setupChatInput();
    loadStats();
    loadDocuments();
});

// ============== Stats ==============

async function loadStats() {
    try {
        const res = await fetch(`${API_URL}/api/stats`);
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById("docCount").textContent = data.total_documents;
        document.getElementById("chunkCount").textContent = data.total_chunks;
        document.getElementById("modelName").textContent = data.llm_model;
    } catch (err) {
        document.getElementById("modelName").textContent = "Offline";
        console.error("Stats fetch failed:", err);
    }
}

// ============== Upload ==============

function setupUploadArea() {
    const uploadArea = document.getElementById("uploadArea");
    const fileInput = document.getElementById("fileInput");

    // Click to open file picker
    uploadArea.addEventListener("click", () => fileInput.click());

    // File selected via picker
    fileInput.addEventListener("change", (e) => {
        if (e.target.files[0]) uploadFile(e.target.files[0]);
    });

    // Drag and drop
    uploadArea.addEventListener("dragover", (e) => {
        e.preventDefault();
        uploadArea.classList.add("drag-over");
    });

    uploadArea.addEventListener("dragleave", () => {
        uploadArea.classList.remove("drag-over");
    });

    uploadArea.addEventListener("drop", (e) => {
        e.preventDefault();
        uploadArea.classList.remove("drag-over");
        const file = e.dataTransfer.files[0];
        if (file && file.name.endsWith(".pdf")) {
            uploadFile(file);
        } else {
            showUploadStatus("Only PDF files are supported", "error");
        }
    });
}

async function uploadFile(file) {
    if (!file.name.endsWith(".pdf")) {
        showUploadStatus("❌ Only PDF files are supported", "error");
        return;
    }

    showUploadStatus(`⏳ Uploading and processing "${file.name}"...`, "info");
    showLoading("Processing your PDF...");

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res = await fetch(`${API_URL}/api/upload`, {
            method: "POST",
            body: formData
        });

        const data = await res.json();

        if (res.ok) {
            if (data.status === "already_exists") {
                showUploadStatus(`⚠️ "${file.name}" is already uploaded`, "info");
            } else {
                showUploadStatus(
                    `✅ "${file.name}" processed! Created ${data.chunks_created} chunks`,
                    "success"
                );
                enableChat();
            }
            loadDocuments();
            loadStats();
        } else {
            showUploadStatus(`❌ Error: ${data.detail}`, "error");
        }
    } catch (err) {
        showUploadStatus("❌ Server is offline. Start the backend first.", "error");
    } finally {
        hideLoading();
        // Reset file input so same file can be uploaded again after delete
        document.getElementById("fileInput").value = "";
    }
}

function showUploadStatus(message, type) {
    const el = document.getElementById("uploadStatus");
    el.innerHTML = `<div class="status-msg status-${type}">${message}</div>`;
}

// ============== Documents ==============

async function loadDocuments() {
    try {
        const res = await fetch(`${API_URL}/api/documents`);
        if (!res.ok) return;
        const data = await res.json();
        renderDocuments(data.documents);

        if (data.count > 0) enableChat();
    } catch (err) {
        console.error("Documents fetch failed:", err);
    }
}

function renderDocuments(documents) {
    const container = document.getElementById("documentsList");

    if (!documents || documents.length === 0) {
        container.innerHTML = `<p class="empty-state">No documents uploaded yet</p>`;
        return;
    }

    container.innerHTML = documents.map(doc => `
        <div class="doc-item" id="doc-${btoa(doc)}">
            <span class="doc-name">
                📄 ${doc}
            </span>
            <button class="doc-delete-btn" onclick="deleteDocument('${doc}')" title="Delete">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"></path>
                    <path d="M10 11v6M14 11v6"></path>
                </svg>
            </button>
        </div>
    `).join("");
}

async function deleteDocument(docName) {
    if (!confirm(`Delete "${docName}"? This cannot be undone.`)) return;

    try {
        const res = await fetch(`${API_URL}/api/documents/${encodeURIComponent(docName)}`, {
            method: "DELETE"
        });

        if (res.ok) {
            loadDocuments();
            loadStats();
            appendMessage("assistant", `🗑️ Document "${docName}" has been deleted.`, []);
        } else {
            const data = await res.json();
            alert(`Error: ${data.detail}`);
        }
    } catch (err) {
        alert("Server error while deleting document.");
    }
}

// ============== Chat ==============

function setupChatInput() {
    const input = document.getElementById("questionInput");
    const button = document.getElementById("askButton");

    button.addEventListener("click", sendQuestion);

    input.addEventListener("keypress", (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendQuestion();
        }
    });
}

async function sendQuestion() {
    const input = document.getElementById("questionInput");
    const question = input.value.trim();

    if (!question) return;

    // Clear input and show user message
    input.value = "";
    clearWelcomeMessage();
    appendMessage("user", question, []);
    showTypingIndicator();
    setInputEnabled(false);

    try {
        const res = await fetch(`${API_URL}/api/ask`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: question })
        });

        const data = await res.json();
        removeTypingIndicator();

        if (res.ok) {
            appendMessage("assistant", data.answer, data.sources);
        } else {
            appendMessage("assistant", `❌ Error: ${data.detail}`, []);
        }
    } catch (err) {
        removeTypingIndicator();
        appendMessage("assistant", "❌ Could not connect to the server. Is the backend running?", []);
    } finally {
        setInputEnabled(true);
        document.getElementById("questionInput").focus();
    }
}

function appendMessage(role, text, sources) {
    const container = document.getElementById("chatMessages");

    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${role}`;

    const label = document.createElement("div");
    label.className = "message-label";
    label.textContent = role === "user" ? "You" : "🤖 AI";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    // Format text with line breaks
    bubble.innerHTML = text.replace(/\n/g, "<br>");

    msgDiv.appendChild(label);
    msgDiv.appendChild(bubble);

    // Add sources for assistant messages
    if (role === "assistant" && sources && sources.length > 0) {
        const sourcesSection = buildSourcesSection(sources);
        msgDiv.appendChild(sourcesSection);
    }

    container.appendChild(msgDiv);
    container.scrollTop = container.scrollHeight;
}

function buildSourcesSection(sources) {
    const section = document.createElement("div");
    section.className = "sources-section";

    const toggle = document.createElement("button");
    toggle.className = "sources-toggle";
    toggle.textContent = `📎 ${sources.length} source${sources.length > 1 ? "s" : ""}`;

    const list = document.createElement("div");
    list.className = "sources-list";

    sources.forEach(src => {
        const item = document.createElement("div");
        item.className = "source-item";
        item.innerHTML = `
            <div class="source-header">
                <span class="source-badge">S${src.source_number}</span>
                <span class="source-doc">${src.document}</span>
                <span class="source-score">Score: ${(src.similarity_score * 100).toFixed(0)}%</span>
            </div>
            <div class="source-preview">${src.preview}</div>
        `;
        list.appendChild(item);
    });

    toggle.addEventListener("click", () => {
        list.classList.toggle("visible");
        toggle.textContent = list.classList.contains("visible")
            ? `▲ Hide sources`
            : `📎 ${sources.length} source${sources.length > 1 ? "s" : ""}`;
    });

    section.appendChild(toggle);
    section.appendChild(list);
    return section;
}

function showTypingIndicator() {
    const container = document.getElementById("chatMessages");
    const indicator = document.createElement("div");
    indicator.className = "message assistant";
    indicator.id = "typingIndicator";

    const dots = document.createElement("div");
    dots.className = "typing-indicator";
    dots.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    indicator.appendChild(dots);
    container.appendChild(indicator);
    container.scrollTop = container.scrollHeight;
}

function removeTypingIndicator() {
    const indicator = document.getElementById("typingIndicator");
    if (indicator) indicator.remove();
}

function clearWelcomeMessage() {
    const welcome = document.querySelector(".welcome-message");
    if (welcome) welcome.remove();
}

function enableChat() {
    document.getElementById("questionInput").disabled = false;
    document.getElementById("askButton").disabled = false;
    document.getElementById("questionInput").placeholder = "Ask a question about your documents...";
}

function setInputEnabled(enabled) {
    document.getElementById("questionInput").disabled = !enabled;
    document.getElementById("askButton").disabled = !enabled;
}

// ============== Loading Overlay ==============

function showLoading(text = "Processing...") {
    document.getElementById("loadingText").textContent = text;
    document.getElementById("loadingOverlay").style.display = "flex";
}

function hideLoading() {
    document.getElementById("loadingOverlay").style.display = "none";
}
