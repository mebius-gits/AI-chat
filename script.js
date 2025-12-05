// 應用程式狀態
const app = {
    currentChatId: null,
    chats: {},
    messageContextMenu: null,
};

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
    setupEventListeners();
    loadChatsFromStorage();
    createNewChat();
});

// ===== 應用程式初始化 =====
function initializeApp() {
    const messagesContainer = document.getElementById('messagesContainer');
    const messageInput = document.getElementById('messageInput');

    // 自動調整文本框高度
    messageInput.addEventListener('input', () => {
        messageInput.style.height = 'auto';
        messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
    });

    // 訊息容器滾動到底部
    messagesContainer.addEventListener('DOMNodeInserted', () => {
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    });
}

// ===== 事件監聽 =====
function setupEventListeners() {
    const newChatBtn = document.getElementById('newChatBtn');
    const sendBtn = document.getElementById('sendBtn');
    const messageInput = document.getElementById('messageInput');
    const clearBtn = document.getElementById('clearBtn');
    const menuBtn = document.getElementById('menuBtn');
    const contextMenu = document.getElementById('contextMenu');

    // 新建對話
    newChatBtn.addEventListener('click', createNewChat);

    // 發送訊息
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // 清除歷史
    clearBtn.addEventListener('click', clearAllChats);

    // 菜單切換（手機版）
    menuBtn.addEventListener('click', () => {
        document.querySelector('.sidebar').classList.toggle('open');
    });

    // 關閉右鍵菜單
    document.addEventListener('click', (e) => {
        if (!contextMenu.contains(e.target)) {
            contextMenu.classList.remove('show');
        }
    });
}

// ===== 聊天管理 =====
function createNewChat() {
    const chatId = 'chat_' + Date.now();
    app.chats[chatId] = {
        id: chatId,
        title: '新對話',
        messages: [],
        createdAt: new Date(),
    };
    app.currentChatId = chatId;

    renderChatHistory();
    clearMessages();
    saveChatToStorage();
}

function clearMessages() {
    const messagesContainer = document.getElementById('messagesContainer');
    messagesContainer.innerHTML = `
        <div class="welcome-message">
            <div class="welcome-icon">👋</div>
            <h2>歡迎使用 AI 助手</h2>
            <p>開始一段智能對話吧</p>
            <div class="quick-prompts">
                <button class="prompt-btn" onclick="setPrompt('解釋人工智能是什麼')">
                    解釋人工智能
                </button>
                <button class="prompt-btn" onclick="setPrompt('寫一個簡短的故事')">
                    寫個故事
                </button>
                <button class="prompt-btn" onclick="setPrompt('給我幾個有趣的事實')">
                    有趣的事實
                </button>
            </div>
        </div>
    `;
}

function setPrompt(text) {
    document.getElementById('messageInput').value = text;
    document.getElementById('messageInput').focus();
    document.getElementById('messageInput').style.height = 'auto';
    const input = document.getElementById('messageInput');
    input.style.height = Math.min(input.scrollHeight, 120) + 'px';
}

function renderChatHistory() {
    const historyList = document.getElementById('historyList');
    historyList.innerHTML = '';

    Object.values(app.chats)
        .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
        .forEach((chat) => {
            const item = document.createElement('button');
            item.className = 'history-item';
            if (chat.id === app.currentChatId) {
                item.classList.add('active');
            }

            const title = chat.messages.length > 0
                ? chat.messages[0].text.substring(0, 30)
                : chat.title;

            item.innerHTML = `
                <span>${title}</span>
                <button class="history-item-close">×</button>
            `;

            item.addEventListener('click', () => {
                selectChat(chat.id);
            });

            item.querySelector('.history-item-close').addEventListener('click', (e) => {
                e.stopPropagation();
                deleteChat(chat.id);
            });

            historyList.appendChild(item);
        });
}

function selectChat(chatId) {
    app.currentChatId = chatId;
    renderChatHistory();
    renderMessages();
    document.querySelector('.sidebar').classList.remove('open');
}

function deleteChat(chatId) {
    delete app.chats[chatId];
    saveChatToStorage();

    if (app.currentChatId === chatId) {
        const remainingChats = Object.keys(app.chats);
        if (remainingChats.length > 0) {
            selectChat(remainingChats[0]);
        } else {
            createNewChat();
        }
    } else {
        renderChatHistory();
    }
}

function clearAllChats() {
    if (confirm('確定要清除所有對話嗎？此操作無法撤銷。')) {
        app.chats = {};
        app.currentChatId = null;
        saveChatToStorage();
        createNewChat();
    }
}

// ===== 訊息管理 =====
function sendMessage() {
    const messageInput = document.getElementById('messageInput');
    const text = messageInput.value.trim();

    if (!text) return;

    // 移除歡迎訊息
    const welcomeMessage = document.querySelector('.welcome-message');
    if (welcomeMessage) {
        welcomeMessage.remove();
    }

    // 添加用戶訊息
    const userMessage = {
        id: 'msg_' + Date.now(),
        text: text,
        sender: 'user',
        timestamp: new Date(),
    };

    app.chats[app.currentChatId].messages.push(userMessage);
    renderMessages();

    // 更新標題
    if (app.chats[app.currentChatId].messages.length === 1) {
        app.chats[app.currentChatId].title = text.substring(0, 30);
        renderChatHistory();
    }

    messageInput.value = '';
    messageInput.style.height = 'auto';
    saveChatToStorage();

    // 模擬 AI 回應
    simulateAIResponse(text);
}

async function simulateAIResponse(userText) {
    // 添加加載指示
    const messagesContainer = document.getElementById('messagesContainer');
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message ai';
    loadingDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-bubble">
                <div class="loading">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        </div>
    `;
    messagesContainer.appendChild(loadingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;

    try {
        const response = await fetch('http://localhost:8000/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message: userText }),
        });

        if (!response.ok) {
            throw new Error('API request failed');
        }

        const data = await response.json();
        const responseText = data.response;

        loadingDiv.remove();

        const aiMessage = {
            id: 'msg_' + Date.now(),
            text: responseText,
            sender: 'ai',
            timestamp: new Date(),
        };

        app.chats[app.currentChatId].messages.push(aiMessage);
        renderMessages();
        saveChatToStorage();
    } catch (error) {
        console.error('Error:', error);
        loadingDiv.remove();

        // Show error message in chat
        const errorMessage = {
            id: 'msg_' + Date.now(),
            text: 'Error: Could not connect to the AI server. Please ensure the backend is running and GITHUB_TOKEN is set.',
            sender: 'ai',
            timestamp: new Date(),
        };
        app.chats[app.currentChatId].messages.push(errorMessage);
        renderMessages();
        saveChatToStorage();
    }
}

function renderMessages() {
    const messagesContainer = document.getElementById('messagesContainer');
    const messages = app.chats[app.currentChatId].messages;

    if (messages.length === 0) {
        clearMessages();
        return;
    }

    messagesContainer.innerHTML = '';

    messages.forEach((message) => {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${message.sender}`;
        messageDiv.dataset.messageId = message.id;

        const avatar = message.sender === 'user' ? '👤' : '🤖';
        const timestamp = new Date(message.timestamp).toLocaleTimeString('zh-TW', {
            hour: '2-digit',
            minute: '2-digit',
        });

        const contentHtml = message.sender === 'ai'
            ? marked.parse(message.text)
            : escapeHtml(message.text);

        messageDiv.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-bubble markdown-body">
                    <div class="message-actions">
                        <button class="action-btn" title="複製" onclick="copyMessage('${message.id}')">📋</button>
                        <button class="action-btn" title="編輯" onclick="editMessage('${message.id}')" ${message.sender === 'ai' ? 'disabled' : ''}>✏️</button>
                        <button class="action-btn" title="刪除" onclick="deleteMessage('${message.id}')">🗑️</button>
                    </div>
                    ${contentHtml}
                </div>
                <div class="message-time">${timestamp}</div>
            </div>
        `;

        messagesContainer.appendChild(messageDiv);
    });

    // Apply syntax highlighting
    document.querySelectorAll('pre code').forEach((block) => {
        hljs.highlightElement(block);
    });
}

// ===== 訊息操作 =====
function copyMessage(messageId) {
    const chat = app.chats[app.currentChatId];
    const message = chat.messages.find((m) => m.id === messageId);

    if (message) {
        navigator.clipboard.writeText(message.text).then(() => {
            alert('已複製到剪貼板');
        });
    }
}

function editMessage(messageId) {
    const chat = app.chats[app.currentChatId];
    const messageIndex = chat.messages.findIndex((m) => m.id === messageId);

    if (messageIndex === -1) return;

    const message = chat.messages[messageIndex];
    const newText = prompt('編輯訊息:', message.text);

    if (newText && newText.trim()) {
        message.text = newText.trim();
        message.timestamp = new Date();
        renderMessages();
        saveChatToStorage();
    }
}

function deleteMessage(messageId) {
    const chat = app.chats[app.currentChatId];
    const messageIndex = chat.messages.findIndex((m) => m.id === messageId);

    if (messageIndex !== -1) {
        chat.messages.splice(messageIndex, 1);
        renderMessages();
        saveChatToStorage();
    }
}

// ===== 本地存儲 =====
function saveChatToStorage() {
    const chatsData = Object.values(app.chats).map((chat) => ({
        ...chat,
        createdAt: chat.createdAt.toISOString(),
    }));

    localStorage.setItem('ai_chats', JSON.stringify(chatsData));
    localStorage.setItem('current_chat_id', app.currentChatId);
}

function loadChatsFromStorage() {
    const chatsData = localStorage.getItem('ai_chats');
    const currentChatId = localStorage.getItem('current_chat_id');

    if (chatsData) {
        const chats = JSON.parse(chatsData);
        chats.forEach((chat) => {
            app.chats[chat.id] = {
                ...chat,
                createdAt: new Date(chat.createdAt),
            };
        });

        if (currentChatId && app.chats[currentChatId]) {
            app.currentChatId = currentChatId;
            renderMessages();
        }
    }

    renderChatHistory();
}

// ===== 工具函式 =====
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
