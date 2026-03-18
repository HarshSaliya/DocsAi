// File upload handling
const fileInput = document.getElementById('fileInput');
const fileInfo = document.getElementById('fileInfo');
const uploadLoading = document.getElementById('uploadLoading');
const uploadError = document.getElementById('uploadError');
const errorMsg = document.getElementById('errorMsg');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const pdfFrame = document.getElementById('pdfFrame');
const pdfArea = document.getElementById('pdfArea');

// Chat elements
const chatMessages = document.getElementById('chatMessages');
const questionInput = document.getElementById('questionInput');
const sendBtn = document.getElementById('sendBtn');
const clearBtn = document.getElementById('clearBtn');

let isFileUploaded = false;
let currentPdfPath = null;

// File Input Change Handler
fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        uploadFile(e.target.files[0]);
    }
});

// Upload File Function
async function uploadFile(file) {
    // Validate file
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        showError('Only PDF files are allowed');
        return;
    }

    if (file.size > 50 * 1024 * 1024) {
        showError('File size exceeds 50MB limit');
        return;
    }

    // Show loading state
    fileInfo.classList.add('hidden');
    uploadError.classList.add('hidden');
    uploadLoading.classList.remove('hidden');

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.status === 'success') {
            isFileUploaded = true;
            currentPdfPath = `/static/pdfs/${data.filename}`;
            
            fileName.textContent = data.filename;
            fileSize.textContent = `${data.size}`;
            
            uploadLoading.classList.add('hidden');
            fileInfo.classList.remove('hidden');
            
            // Show PDF in viewer
            pdfArea.classList.add('hidden');
            pdfFrame.classList.remove('hidden');
            pdfFrame.src = `${currentPdfPath}#toolbar=0`;
            
            // Enable chat
            questionInput.disabled = false;
            sendBtn.disabled = false;
            
            // Clear any previous messages
            addSystemMessage(`📄 Loaded: ${data.filename}. Ready to answer questions!`);
        } else {
            showError(data.message);
        }
    } catch (error) {
        showError(`Upload error: ${error.message}`);
    }
}

// Show Error
function showError(message) {
    fileInfo.classList.add('hidden');
    uploadLoading.classList.add('hidden');
    errorMsg.textContent = message;
    uploadError.classList.remove('hidden');
}

// Add System Message
function addSystemMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'chat-bubble mb-4 p-4 bg-blue-50 border border-blue-200 rounded-lg';
    messageDiv.innerHTML = `<p class="text-sm text-gray-700">${message}</p>`;
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Send Question Handler
document.querySelector('label[for="fileInput"]').addEventListener('click', () => {
    fileInput.click();
});

sendBtn.addEventListener('click', sendQuestion);
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !sendBtn.disabled) {
        sendQuestion();
    }
});

// Send Question Function
async function sendQuestion() {
    const question = questionInput.value.trim();
    if (!question) return;

    // Disable input while sending
    questionInput.disabled = true;
    sendBtn.disabled = true;

    // Add user message
    const userDiv = document.createElement('div');
    userDiv.className = 'chat-bubble mb-4 flex justify-end';
    userDiv.innerHTML = `
        <div class="bg-blue-600 text-white px-4 py-3 rounded-lg max-w-xl">
            <p class="text-sm">${escapeHtml(question)}</p>
        </div>
    `;
    chatMessages.appendChild(userDiv);

    // Add loading indicator
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'chat-bubble mb-4 p-4 bg-gray-100 rounded-lg';
    loadingDiv.innerHTML = `
        <div class="flex items-center gap-2">
            <i class="fas fa-spinner text-blue-600 animate-spin"></i>
            <p class="text-sm text-gray-700">Thinking...</p>
        </div>
    `;
    chatMessages.appendChild(loadingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch('/api/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question })
        });

        const data = await response.json();

        // Remove loading indicator
        loadingDiv.remove();

        if (data.status === 'success') {
            // Add AI response
            const aiDiv = document.createElement('div');
            aiDiv.className = 'chat-bubble mb-4';
            aiDiv.innerHTML = `
                <div class="bg-white border border-gray-200 rounded-lg p-4 max-w-xl">
                    <div class="flex items-start gap-2 mb-2">
                        <i class="fas fa-robot text-indigo-600 text-lg mt-0.5"></i>
                        <div class="flex-1">
                            <p class="font-semibold text-gray-800 text-sm mb-2">Answer:</p>
                            <div class="text-sm text-gray-700 whitespace-pre-wrap break-words">${escapeHtml(data.answer)}</div>
                        </div>
                    </div>
                    <button class="mt-3 text-xs text-blue-600 hover:text-blue-700 flex items-center gap-1 transition">
                        <i class="fas fa-copy"></i>
                        Copy
                    </button>
                </div>
            `;
            chatMessages.appendChild(aiDiv);

            // Add copy functionality
            const copyBtn = aiDiv.querySelector('button');
            copyBtn.addEventListener('click', () => {
                navigator.clipboard.writeText(data.answer);
                copyBtn.innerHTML = '<i class="fas fa-check"></i> Copied!';
                setTimeout(() => {
                    copyBtn.innerHTML = '<i class="fas fa-copy"></i> Copy';
                }, 2000);
            });
        } else {
            // Show error
            const errorDiv = document.createElement('div');
            errorDiv.className = 'chat-bubble mb-4 p-4 bg-red-50 border border-red-200 rounded-lg';
            errorDiv.innerHTML = `
                <p class="text-sm text-red-600 font-semibold">Error:</p>
                <p class="text-sm text-red-700">${escapeHtml(data.message)}</p>
            `;
            chatMessages.appendChild(errorDiv);
        }
    } catch (error) {
        // Remove loading indicator
        loadingDiv.remove();

        const errorDiv = document.createElement('div');
        errorDiv.className = 'chat-bubble mb-4 p-4 bg-red-50 border border-red-200 rounded-lg';
        errorDiv.innerHTML = `
            <p class="text-sm text-red-600 font-semibold">Error:</p>
            <p class="text-sm text-red-700">${escapeHtml(error.message)}</p>
        `;
        chatMessages.appendChild(errorDiv);
    }

    // Reset input
    questionInput.value = '';
    questionInput.disabled = false;
    sendBtn.disabled = false;
    questionInput.focus();
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Clear Session Handler
clearBtn.addEventListener('click', async () => {
    if (!confirm('Clear all messages and session?')) return;

    try {
        await fetch('/api/clear', { method: 'POST' });
        
        // Reset UI
        isFileUploaded = false;
        currentPdfPath = null;
        chatMessages.innerHTML = `
            <div class="text-center text-gray-400 py-12">
                <i class="fas fa-comments text-5xl mb-4 block opacity-20"></i>
                <p>Upload a PDF to start asking questions</p>
            </div>
        `;
        
        questionInput.value = '';
        questionInput.disabled = true;
        sendBtn.disabled = true;
        
        fileInfo.classList.add('hidden');
        uploadError.classList.add('hidden');
        pdfFrame.classList.add('hidden');
        pdfArea.classList.remove('hidden');
        pdfFrame.src = '';
        
        fileInput.value = '';
    } catch (error) {
        alert('Error clearing session: ' + error.message);
    }
});

// Utility: Escape HTML
function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// Initial state
console.log('✅ RAG Chat UI loaded');
