/**
 * Endee AI — Frontend Application Logic
 * Handles tab navigation, search, chat, document ingestion,
 * and all API interactions with the Flask backend.
 */

// ============================================
// Tab Navigation
// ============================================

document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
        // Deactivate all tabs & panels
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));

        // Activate clicked tab & corresponding panel
        btn.classList.add('active');
        const panelId = 'panel' + capitalize(btn.dataset.tab);
        document.getElementById(panelId).classList.add('active');
    });
});

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

// ============================================
// Health Check & Stats
// ============================================

async function checkHealth() {
    const badge = document.getElementById('statusBadge');
    const dot = badge.querySelector('.status-dot');
    const text = badge.querySelector('.status-text');

    try {
        const res = await fetch('/api/health');
        const data = await res.json();

        if (data.endee_connected) {
            dot.className = 'status-dot connected';
            text.textContent = 'Endee Connected';
        } else {
            dot.className = 'status-dot disconnected';
            text.textContent = 'Endee Offline';
        }
    } catch {
        dot.className = 'status-dot disconnected';
        text.textContent = 'Server Offline';
    }
}

async function loadStats() {
    try {
        const res = await fetch('/api/stats');
        const data = await res.json();
        const stats = data.stats || {};

        document.getElementById('statIndexName').textContent = stats.index_name || '—';
        document.getElementById('statDimension').textContent = stats.dimension || '—';
        document.getElementById('statSpace').textContent = stats.space_type || '—';
        document.getElementById('statStatus').textContent = stats.status || '—';
    } catch {
        // Stats unavailable
    }
}

// ============================================
// Semantic Search
// ============================================

async function performSearch() {
    const query = document.getElementById('searchInput').value.trim();
    if (!query) return showToast('Please enter a search query', 'error');

    const topK = parseInt(document.getElementById('searchTopK').value);
    const btn = document.getElementById('searchBtn');
    const container = document.getElementById('searchResults');

    setLoading(btn, true);
    container.innerHTML = '<div class="empty-state"><div class="spinner"></div><p style="margin-top:16px">Searching the knowledge base...</p></div>';

    try {
        const res = await fetch('/api/search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ query, top_k: topK })
        });
        const data = await res.json();

        if (data.success && data.results.length > 0) {
            container.innerHTML = renderSearchResults(data.results, query);
        } else if (data.results && data.results.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">📭</div>
                    <h3>No Results Found</h3>
                    <p>Try a different query or ingest some documents first.</p>
                </div>`;
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">⚠️</div>
                    <h3>Search Error</h3>
                    <p>${data.message || 'Something went wrong'}</p>
                </div>`;
        }
    } catch (err) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">❌</div>
                <h3>Connection Error</h3>
                <p>Could not reach the server. Make sure it's running.</p>
            </div>`;
    } finally {
        setLoading(btn, false);
    }
}

function renderSearchResults(results, query) {
    return results.map((r, i) => {
        const scorePercent = Math.round(r.score * 100);
        const highlightedText = highlightQuery(r.text, query);
        const delay = i * 80;
        return `
            <div class="result-card" style="animation-delay: ${delay}ms">
                <div class="result-header">
                    <div class="result-score">
                        <span class="result-rank">#${i + 1}</span>
                        <div class="score-bar">
                            <div class="score-fill" style="width: ${scorePercent}%"></div>
                        </div>
                        <span class="score-value">${(r.score).toFixed(4)}</span>
                    </div>
                    <span class="result-source">${escapeHtml(r.source)}</span>
                </div>
                <div class="result-text">${highlightedText}</div>
            </div>`;
    }).join('');
}

function highlightQuery(text, query) {
    if (!query) return escapeHtml(text);
    const escaped = escapeHtml(text);
    const words = query.split(/\s+/).filter(w => w.length > 2);
    let result = escaped;
    words.forEach(word => {
        const regex = new RegExp(`(${escapeRegex(word)})`, 'gi');
        result = result.replace(regex, '<mark style="background:rgba(167,139,250,0.25);color:#e8e8f0;padding:1px 3px;border-radius:3px">$1</mark>');
    });
    return result;
}

// Enter key for search
document.getElementById('searchInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') performSearch();
});

// ============================================
// RAG Chat
// ============================================

async function sendChat() {
    const input = document.getElementById('chatInput');
    const question = input.value.trim();
    if (!question) return;

    const btn = document.getElementById('chatBtn');
    const container = document.getElementById('chatMessages');

    // Add user message
    container.innerHTML += `
        <div class="message user-message">
            <div class="message-avatar user-avatar">You</div>
            <div class="message-content">
                <div class="message-text">${escapeHtml(question)}</div>
            </div>
        </div>`;

    input.value = '';
    scrollToBottom(container);

    // Add typing indicator
    const typingId = 'typing-' + Date.now();
    container.innerHTML += `
        <div class="message ai-message" id="${typingId}">
            <div class="message-avatar ai-avatar">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="3"/><path d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72 1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>
                </svg>
            </div>
            <div class="message-content">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        </div>`;
    scrollToBottom(container);

    setLoading(btn, true);

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question, top_k: 5 })
        });
        const data = await res.json();

        // Remove typing indicator
        const typingEl = document.getElementById(typingId);
        if (typingEl) typingEl.remove();

        // Build sources HTML
        let sourcesHtml = '';
        if (data.sources && data.sources.length > 0) {
            const sourceItems = data.sources.map(s =>
                `<div class="source-item">📄 ${escapeHtml(s.source)} — <span class="source-score">${s.score.toFixed(4)}</span></div>`
            ).join('');
            sourcesHtml = `
                <div class="message-sources">
                    <h4>📚 Sources (${data.sources.length})</h4>
                    ${sourceItems}
                </div>`;
        }

        // Format answer with markdown-like rendering
        const formattedAnswer = formatAnswer(data.answer || 'No answer received.');

        // Add AI response
        container.innerHTML += `
            <div class="message ai-message">
                <div class="message-avatar ai-avatar">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="3"/><path d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72 1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>
                    </svg>
                </div>
                <div class="message-content">
                    <div class="message-text">${formattedAnswer}</div>
                    ${sourcesHtml}
                </div>
            </div>`;

        scrollToBottom(container);

    } catch (err) {
        const typingEl = document.getElementById(typingId);
        if (typingEl) typingEl.remove();

        container.innerHTML += `
            <div class="message ai-message">
                <div class="message-avatar ai-avatar">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <circle cx="12" cy="12" r="3"/><path d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72 1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/>
                    </svg>
                </div>
                <div class="message-content">
                    <div class="message-text">⚠️ Could not reach the server. Please ensure the backend is running.</div>
                </div>
            </div>`;
        scrollToBottom(container);
    } finally {
        setLoading(btn, false);
    }
}

// Enter key for chat
document.getElementById('chatInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') sendChat();
});

// ============================================
// Document Ingestion
// ============================================

async function ingestDocument() {
    const text = document.getElementById('ingestText').value.trim();
    const source = document.getElementById('ingestSource').value.trim() || 'uploaded_document';

    if (!text) return showToast('Please enter some text to ingest', 'error');

    const btn = document.getElementById('ingestBtn');
    const status = document.getElementById('ingestStatus');

    setLoading(btn, true);
    status.innerHTML = `
        <div class="status-message status-loading">
            <div class="spinner"></div>
            Chunking, embedding, and storing in Endee...
        </div>`;

    try {
        const res = await fetch('/api/ingest', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text, source })
        });
        const data = await res.json();

        if (data.success) {
            status.innerHTML = `
                <div class="status-message status-success">
                    ✅ Successfully ingested <strong>${data.chunks}</strong> chunks from "${escapeHtml(data.source)}" into Endee.
                </div>`;
            showToast(`Ingested ${data.chunks} chunks successfully!`, 'success');
            loadStats(); // Refresh stats
        } else {
            status.innerHTML = `
                <div class="status-message status-error">
                    ❌ ${escapeHtml(data.message || 'Ingestion failed')}
                </div>`;
            showToast('Ingestion failed', 'error');
        }
    } catch (err) {
        status.innerHTML = `
            <div class="status-message status-error">
                ❌ Connection error — is the server running?
            </div>`;
    } finally {
        setLoading(btn, false);
    }
}

async function ingestSampleData() {
    const status = document.getElementById('ingestStatus');

    status.innerHTML = `
        <div class="status-message status-loading">
            <div class="spinner"></div>
            Loading sample AI/ML knowledge base...
        </div>`;

    try {
        const res = await fetch('/api/ingest/sample', { method: 'POST' });
        const data = await res.json();

        if (data.success) {
            status.innerHTML = `
                <div class="status-message status-success">
                    ✅ Sample data loaded! <strong>${data.chunks}</strong> chunks ingested from AI/ML knowledge base.
                </div>`;
            showToast(`Sample data: ${data.chunks} chunks ingested!`, 'success');
            loadStats();
        } else {
            status.innerHTML = `
                <div class="status-message status-error">
                    ❌ ${escapeHtml(data.message || 'Failed to load sample data')}
                </div>`;
        }
    } catch (err) {
        status.innerHTML = `
            <div class="status-message status-error">
                ❌ Connection error — is the server running?
            </div>`;
    }
}

// ============================================
// Utility Functions
// ============================================

function setLoading(btn, loading) {
    btn.disabled = loading;
    if (loading) {
        btn.dataset.originalHtml = btn.innerHTML;
        const label = btn.textContent.trim();
        btn.innerHTML = `<div class="spinner"></div> ${label}...`;
    } else if (btn.dataset.originalHtml) {
        btn.innerHTML = btn.dataset.originalHtml;
    }
}

function scrollToBottom(el) {
    setTimeout(() => {
        el.scrollTop = el.scrollHeight;
    }, 50);
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(50px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function escapeRegex(str) {
    return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function formatAnswer(text) {
    // Simple markdown-like formatting
    let formatted = escapeHtml(text);

    // Bold: **text**
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

    // Italic: *text*
    formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');

    // Newlines
    formatted = formatted.replace(/\n/g, '<br>');

    return formatted;
}

// ============================================
// Initialize on Load
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    loadStats();

    // Refresh health every 30 seconds
    setInterval(checkHealth, 30000);
});
