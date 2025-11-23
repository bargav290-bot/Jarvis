// API base URL
const API_BASE = '/api';

// DOM elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const statusText = document.getElementById('statusText');
const micButton = document.getElementById('micButton');
const chatInputContainer = document.getElementById('chatInputContainer');
const homePage = document.getElementById('homePage');
const chatPage = document.getElementById('chatPage');
const navItems = document.querySelectorAll('.nav-item');

// State
let isRecording = false;
let currentPage = 'home';

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkStatus();
    setupNavigation();
    setupMicButton();
    setupChatInput();
    
    // Send message on button click
    if (sendButton) {
        sendButton.addEventListener('click', sendMessage);
    }
    
    // Send message on Enter key
    if (messageInput) {
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                sendMessage();
            }
        });
    }
});

// Setup navigation
function setupNavigation() {
    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            const page = item.dataset.page;
            switchPage(page);
            
            // Update active state
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active');
        });
    });
}

// Switch between pages
function switchPage(page) {
    currentPage = page;
    
    if (page === 'home') {
        homePage.classList.add('active');
        chatPage.classList.remove('active');
        chatInputContainer.style.display = 'none';
    } else if (page === 'chat') {
        homePage.classList.remove('active');
        chatPage.classList.add('active');
        chatInputContainer.style.display = 'flex';
    }
}

// Setup microphone button
function setupMicButton() {
    micButton.addEventListener('click', () => {
        if (isRecording) {
            stopRecording();
        } else {
            startRecording();
        }
    });
}

// Start recording
function startRecording() {
    isRecording = true;
    micButton.classList.add('recording');
    statusText.textContent = 'Listening...';
    
    // Switch to chat page if on home
    if (currentPage === 'home') {
        switchPage('chat');
        navItems.forEach(nav => {
            if (nav.dataset.page === 'chat') {
                nav.classList.add('active');
            } else {
                nav.classList.remove('active');
            }
        });
    }
    
    // TODO: Implement actual voice recording
    console.log('Recording started...');
}

// Stop recording
function stopRecording() {
    isRecording = false;
    micButton.classList.remove('recording');
    statusText.textContent = 'Available...';
    
    // TODO: Process recorded audio
    console.log('Recording stopped...');
}

// Setup chat input
function setupChatInput() {
    // Show input when chat page is active
    if (currentPage === 'chat') {
        chatInputContainer.style.display = 'flex';
    }
}

// Check API status
async function checkStatus() {
    try {
        const response = await fetch(`${API_BASE}/status`);
        const data = await response.json();
        
        if (statusText) {
            statusText.textContent = 'Available...';
        }
        
        return true;
    } catch (error) {
        console.error('Status check failed:', error);
        if (statusText) {
            statusText.textContent = 'Offline';
        }
        return false;
    }
}

// Send message
async function sendMessage() {
    if (!messageInput) return;
    
    const message = messageInput.value.trim();
    if (!message) return;
    
    // Add user message to chat
    addMessage(message, 'user');
    messageInput.value = '';
    
    // Show loading indicator
    const loadingId = addMessage('Thinking...', 'bot');
    
    try {
        const response = await fetch(`${API_BASE}/chat`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        
        // Remove loading message
        removeMessage(loadingId);
        
        // Add bot response
        addMessage(data.response, 'bot');
        
        // Log intent if available
        if (data.intent) {
            console.log('Intent:', data.intent, 'Entities:', data.entities);
        }
    } catch (error) {
        console.error('Chat error:', error);
        removeMessage(loadingId);
        addMessage('Sorry, I encountered an error. Please try again.', 'bot');
    }
}

// Add message to chat
function addMessage(text, type) {
    if (!chatMessages) return null;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}-message`;
    messageDiv.id = `msg-${Date.now()}`;
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    
    const p = document.createElement('p');
    p.textContent = text;
    
    contentDiv.appendChild(p);
    messageDiv.appendChild(contentDiv);
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return messageDiv.id;
}

// Remove message
function removeMessage(messageId) {
    const message = document.getElementById(messageId);
    if (message) {
        message.remove();
    }
}

// Clear context
async function clearContext() {
    if (!confirm('Are you sure you want to clear the conversation context?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/memory/context`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        alert('Context cleared successfully!');
        
        // Clear chat messages (except first bot message)
        if (chatMessages) {
            chatMessages.innerHTML = `
                <div class="message bot-message">
                    <div class="message-content">
                        <p>Hello! I'm Jarvis, your AI assistant. How can I help you today?</p>
                    </div>
                </div>
            `;
        }
    } catch (error) {
        console.error('Failed to clear context:', error);
        alert('Failed to clear context');
    }
}

// View context
async function viewContext() {
    try {
        const response = await fetch(`${API_BASE}/memory/context`);
        const data = await response.json();
        
        if (data.context && data.context.length > 0) {
            const contextText = data.context.map(msg => 
                `${msg.role}: ${msg.content}`
            ).join('\n\n');
            alert('Conversation Context:\n\n' + contextText);
        } else {
            alert('No context available');
        }
    } catch (error) {
        console.error('Failed to get context:', error);
        alert('Failed to retrieve context');
    }
}

// Window controls (placeholder)
document.querySelectorAll('.window-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
        const action = e.target.textContent;
        if (action === '✕') {
            // Close window (in Electron app)
            console.log('Close window');
        } else if (action === '□') {
            // Maximize/Restore
            console.log('Maximize/Restore window');
        } else if (action === '─') {
            // Minimize
            console.log('Minimize window');
        }
    });
});
