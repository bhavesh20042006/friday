// F.R.I.D.A.Y. HUD Dashboard — Advanced Interactive Client Logic
const API = '';
let threadId = localStorage.getItem('friday_thread_id') || ('web-' + Date.now());
localStorage.setItem('friday_thread_id', threadId);
let pendingApprovalData = null; // Stores task and thread info during safety intercepts

// ═══ CHAT HISTORY PERSISTENCE ═══
async function loadChatHistory() {
    try {
        const res = await fetch(API + '/api/chat/history?thread_id=' + threadId + '&limit=40');
        const data = await res.json();
        if (data.messages && data.messages.length > 0) {
            data.messages.forEach(msg => {
                const isUser = msg.role === 'user';
                addChatMsg(isUser ? 'BHAVESH' : 'F.R.I.D.A.Y.', msg.content, isUser);
            });
            addLog(`Recalled ${data.messages.length} messages from permanent conversation archive.`, 'success');
        }
    } catch (e) {
        console.debug('Chat history recall error:', e);
    }
}

// ═══ CLOCK & SYSTEM TIME ═══
function updateClock() {
    const now = new Date();
    document.getElementById('clock').textContent = now.toLocaleTimeString('en-US', { hour12: false });
    document.getElementById('date').textContent = now.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
}
setInterval(updateClock, 1000);
updateClock();
loadChatHistory();

// ═══ SYSTEM ANALYTICS ═══
async function fetchMetrics() {
    try {
        const res = await fetch(API + '/api/system');
        const data = await res.json();
        
        // Update bars
        document.getElementById('cpuBar').style.width = data.cpu.percent + '%';
        document.getElementById('memBar').style.width = data.memory.percent + '%';
        document.getElementById('diskBar').style.width = data.disk.percent + '%';
        
        // Update percentages
        document.getElementById('cpuPercentLabel').textContent = Math.round(data.cpu.percent) + '%';
        document.getElementById('memPercentLabel').textContent = Math.round(data.memory.percent) + '%';
        document.getElementById('diskPercentLabel').textContent = Math.round(data.disk.percent) + '%';
        
        // Update detail labels
        document.getElementById('cpuVal').textContent = `${Math.round(data.cpu.percent)}% (${data.cpu.cores} cores @ ${data.cpu.freq ? (data.cpu.freq/1000).toFixed(1) : 0} GHz)`;
        document.getElementById('memVal').textContent = `${data.memory.used_gb} / ${data.memory.total_gb} GB`;
        document.getElementById('diskVal').textContent = `${data.disk.used_gb} / ${data.disk.total_gb} GB`;
    } catch (e) { /* silent */ }
}
setInterval(fetchMetrics, 3000);
fetchMetrics();

// ═══ COGNITIVE ENGINE & SAFETY SYSTEMS STATUS ═══
async function fetchStatus() {
    try {
        const res = await fetch(API + '/api/status');
        const s = await res.json();
        
        document.getElementById('footerModel').textContent = s.llm.model.toUpperCase();
        document.getElementById('footerTools').textContent = 'TOOLS: ' + s.tools_count;
        document.getElementById('footerImports').textContent = 'IMPORTS: ' + s.imports_count;
        
        // AI Engines Hive Mind Listing
        const el = document.getElementById('aiEngines');
        let html = '';
        const engines = [
            { name: 'GROQ / LLAMA 3.3 70B', active: s.llm.provider === 'groq' },
            { name: 'GOOGLE / GEMINI-2.0', active: s.llm.provider === 'google' },
            { name: 'ANTHROPIC / CLAUDE 3.5', active: s.llm.provider === 'anthropic' },
            { name: 'OPENAI / GPT-4o', active: s.llm.provider === 'openai' }
        ];
        
        engines.forEach(e => {
            html += `<div class="engine-item ${e.active ? 'active' : 'inactive'}">
                <span>${e.active ? '◈' : '◇'} ${e.name}</span>
                <span>${e.active ? 'ACTIVE' : 'STANDBY'}</span>
            </div>`;
        });
        el.innerHTML = html;
        
        // Subsystems Status
        const sub = document.getElementById('subsystems');
        const subs = [
            { name: 'Cognitive LLM Core', on: s.llm.active },
            { name: 'Multi-AI Hive Mind (' + s.multi_ai.count + ')', on: s.multi_ai.consensus },
            { name: 'TTS Cartesia Sonic', on: s.tts.premium },
            { name: 'STT Whisper Acoustic', on: true },
            { name: 'Safety Sentinel: ' + s.safety_mode.toUpperCase(), on: true },
            { name: 'Smart IoT Assistant', on: s.iot.home_assistant },
            { name: 'MQTT Hardware Bridge', on: s.iot.mqtt },
        ];
        sub.innerHTML = subs.map(s =>
            `<div class="sub-item"><span>${s.name}</span><span class="sub-dot ${s.on ? 'on' : 'off'}"></span></div>`
        ).join('');
    } catch (e) { /* silent */ }
}
fetchStatus();
populateMicDevices();

// ═══ OMNISCIENT KNOWLEDGE STATUS ═══
async function fetchLearningStatus() {
    try {
        const res = await fetch(API + '/api/learn/status');
        const d = await res.json();
        if (d.omni_models && d.omni_models.healthy_endpoints !== undefined) {
            const countEl = document.getElementById('omniModelCount');
            if (countEl) countEl.textContent = `${d.omni_models.healthy_endpoints} Active`;
        }
        if (d.world_model && d.world_model.total_nodes !== undefined) {
            const nodeEl = document.getElementById('omniNodeCount');
            if (nodeEl) nodeEl.textContent = d.world_model.total_nodes;
        }
        if (d.learner_stats && d.learner_stats.total_facts_learned !== undefined) {
            const factEl = document.getElementById('omniFactCount');
            if (factEl) factEl.textContent = d.learner_stats.total_facts_learned;
        }
    } catch (e) { /* silent */ }
}
setInterval(fetchLearningStatus, 5000);
fetchLearningStatus();

// ═══ HARDWARE TOPOLOGY (CORTEX & MUSCLE) ═══
async function fetchHardwareTopology() {
    try {
        const res = await fetch(API + '/api/hardware/topology');
        const d = await res.json();
        if (d.local_cortex && d.local_cortex.gpu) {
            const gpuEl = document.getElementById('topologyLocalGpu');
            if (gpuEl) gpuEl.textContent = d.local_cortex.gpu.includes('RTX 4050') ? 'RTX 4050 6GB (Edge)' : d.local_cortex.gpu;
        }
        if (d.privacy_guard && d.privacy_guard.redactions_count !== undefined) {
            const privEl = document.getElementById('topologyPrivacyStatus');
            if (privEl && d.privacy_guard.redactions_count > 0) {
                privEl.textContent = `ARMED (${d.privacy_guard.redactions_count} Redacted)`;
            }
        }
    } catch (e) { /* silent */ }
}
setInterval(fetchHardwareTopology, 6000);
fetchHardwareTopology();

// ═══ EVALUATION & PERFORMANCE HEALTH ═══
async function fetchEvaluationMetrics() {
    try {
        const res = await fetch(API + '/api/evaluation/metrics');
        const d = await res.json();
        if (d.cot_latency_ms !== undefined) {
            const latEl = document.getElementById('evalCotLatency');
            if (latEl) latEl.textContent = `${d.cot_latency_ms} ms`;
        }
        if (d.patches_today !== undefined) {
            const pEl = document.getElementById('evalPatchesToday');
            if (pEl) pEl.textContent = `${d.patches_today} Verified`;
        }
        if (d.agentic_success_rate !== undefined) {
            const srEl = document.getElementById('evalSuccessRate');
            if (srEl) srEl.textContent = `${d.agentic_success_rate}%`;
        }
    } catch (e) { /* silent */ }
}
setInterval(fetchEvaluationMetrics, 5000);
fetchEvaluationMetrics();


// ═══ HIGH-TECH COGNITION LOGGER ═══
function addLog(text, type) {
    const log = document.getElementById('activityLog');
    const now = new Date().toLocaleTimeString('en-US', { hour12: false });
    const entry = document.createElement('div');
    entry.className = 'log-entry';
    
    let bullet = '◇';
    let color = 'var(--text)';
    if (type === 'success') { bullet = '◆'; color = 'var(--green)'; }
    else if (type === 'warning') { bullet = '⚠'; color = 'var(--gold)'; }
    else if (type === 'error') { bullet = '☠'; color = 'var(--red)'; }
    else if (type === 'info') { bullet = '◈'; color = 'var(--cyan)'; }
    
    entry.innerHTML = `<span class="log-time" style="color:${color}">${now}</span>
                       <span class="log-text" style="color:${color}">${bullet} ${text}</span>`;
    log.prepend(entry);
    if (log.children.length > 50) log.removeChild(log.lastChild);
}
addLog('FRIDAY Digital interface established', 'info');

// ═══ INTERACTIVE CHAT HUD ═══
const chatInput = document.getElementById('chatInput');
const sendBtn = document.getElementById('sendBtn');
const chatContainer = document.getElementById('chatContainer');

// Character-by-character high-tech reveal effect
function typeText(element, htmlContent, index = 0) {
    // Basic typing speed
    const charDelay = 1;
    
    // Create temporary div to parse HTML tokens
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = htmlContent;
    
    const textToType = tempDiv.innerHTML;
    element.innerHTML = '';
    
    let currentPos = 0;
    
    function step() {
        if (currentPos < textToType.length) {
            // If we encounter HTML tags, insert them instantly to prevent broken markup during typing
            if (textToType[currentPos] === '<') {
                const closingPos = textToType.indexOf('>', currentPos);
                if (closingPos !== -1) {
                    currentPos = closingPos + 1;
                }
            } else {
                currentPos++;
            }
            element.innerHTML = textToType.slice(0, currentPos) + '<span style="color:var(--cyan); animation: flashAlert 0.5s infinite">█</span>';
            chatContainer.scrollTop = chatContainer.scrollHeight;
            setTimeout(step, charDelay);
        } else {
            element.innerHTML = textToType; // Finish typing
            chatContainer.scrollTop = chatContainer.scrollHeight;
        }
    }
    step();
}

function addChatMsg(sender, text, isUser) {
    const msg = document.createElement('div');
    msg.className = 'chat-msg ' + (isUser ? 'user-msg' : 'friday-msg');
    const time = new Date().toLocaleTimeString('en-US', { hour12: false });
    
    const formattedText = isUser ? text : marked.parse(text);
    
    msg.innerHTML = `<div class="msg-sender">${sender}</div>
                     <div class="msg-text"></div>
                     <div class="msg-time">${time}</div>`;
    
    chatContainer.appendChild(msg);
    chatContainer.scrollTop = chatContainer.scrollHeight;
    
    const textContainer = msg.querySelector('.msg-text');
    if (isUser) {
        textContainer.innerHTML = formattedText;
    } else {
        typeText(textContainer, formattedText);
    }
}

function addTypingIndicator() {
    const msg = document.createElement('div');
    msg.className = 'chat-msg friday-msg';
    msg.id = 'typingIndicator';
    msg.innerHTML = `<div class="msg-sender">F.R.I.D.A.Y.</div>
                     <div class="msg-text" style="color:var(--text-dim)">
                         Analyzing synaptic directives<span class="dots">...</span>
                     </div>`;
    chatContainer.appendChild(msg);
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

function removeTypingIndicator() {
    const el = document.getElementById('typingIndicator');
    if (el) el.remove();
}

// ═══ MULTI-MODAL FILE & VOICE ATTACHMENTS ═══
let selectedFiles = []; 
let mediaRecorder = null;
let audioChunks = [];
let isRecording = false;
let recordedAudioBase64 = null;

const attachBtn = document.getElementById('attachBtn');
const fileInput = document.getElementById('fileInput');
const filePreviewContainer = document.getElementById('filePreviewContainer');
const micBtn = document.getElementById('micBtn');
const bioScanner = document.getElementById('bioScanner');
const bioScannerStatus = document.getElementById('bioScannerStatus');

if (attachBtn && fileInput) {
    attachBtn.addEventListener('click', () => fileInput.click());
    
    fileInput.addEventListener('change', async (e) => {
        const files = Array.from(e.target.files);
        for (const file of files) {
            const reader = new FileReader();
            reader.onload = (ev) => {
                selectedFiles.push({
                    name: file.name,
                    type: file.type,
                    data: ev.target.result
                });
                renderFilePreviews();
                addLog(`Loaded file: ${file.name}`, 'info');
            };
            reader.readAsDataURL(file);
        }
        fileInput.value = ''; 
    });
}

function renderFilePreviews() {
    if (selectedFiles.length === 0 && !recordedAudioBase64) {
        filePreviewContainer.style.display = 'none';
        filePreviewContainer.innerHTML = '';
        return;
    }
    
    filePreviewContainer.style.display = 'flex';
    let html = '';
    
    selectedFiles.forEach((f, idx) => {
        html += `<div style="background: rgba(0, 240, 255, 0.05); padding: 5px 10px; border-radius: 4px; border: 1px solid var(--cyan); font-size: 10px; display: flex; align-items: center; gap: 8px;">
            <span style="color: var(--cyan)">📄</span>
            <span style="max-width: 100px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color:var(--text)" title="${f.name}">${f.name}</span>
            <span style="color: var(--red); cursor: pointer; font-weight: bold; font-family:var(--font-hud)" onclick="removeFile(${idx})">✕</span>
        </div>`;
    });
    
    if (recordedAudioBase64) {
        html += `<div style="background: rgba(255, 170, 0, 0.05); padding: 5px 10px; border-radius: 4px; border: 1px solid var(--gold); color: var(--gold); font-size: 10px; display: flex; align-items: center; gap: 8px;">
            <span>🎤</span>
            <span style="color:var(--text)">Voice Authenticator Sample</span>
            <span style="color: var(--red); cursor: pointer; font-weight: bold; font-family:var(--font-hud)" onclick="removeAudio()">✕</span>
        </div>`;
    }
    
    filePreviewContainer.innerHTML = html;
}

window.removeFile = function(idx) {
    selectedFiles.splice(idx, 1);
    renderFilePreviews();
};

window.removeAudio = function() {
    recordedAudioBase64 = null;
    renderFilePreviews();
};

// ═══ ENUMERATE AUDIO SOURCES ═══
async function populateMicDevices() {
    const select = document.getElementById('micDeviceSelect');
    if (!select) return;
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        const devices = await navigator.mediaDevices.enumerateDevices();
        const mics = devices.filter(d => d.kind === 'audioinput');
        select.innerHTML = '';
        
        let selectedIdx = 0;
        mics.forEach((mic, idx) => {
            const opt = document.createElement('option');
            opt.value = mic.deviceId;
            opt.textContent = mic.label || `Microphone ${idx + 1}`;
            select.appendChild(opt);
            if (mic.label.toLowerCase().includes('nirvana') || mic.label.toLowerCase().includes('ion')) {
                selectedIdx = idx;
            }
        });
        
        if (mics.length > 0) {
            select.selectedIndex = selectedIdx;
            addLog(`Biometric audio scanner active: ${mics[selectedIdx].label}`, 'success');
        } else {
            select.innerHTML = '<option value="default">NO SCANNER FOUND</option>';
        }
        
        // Stop the temp stream we opened to fetch names
        stream.getTracks().forEach(track => track.stop());
    } catch (err) {
        addLog('Acoustic source scanner blocked: ' + err.message, 'warning');
    }
}

// ═══ BIOMETRIC SCAN & MIC INTEGRATION ═══
async function toggleVoiceRecording() {
    const scanner = document.getElementById('bioScanner');
    if (isRecording) {
        // Stop recording — will trigger onstop which transcribes
        mediaRecorder.stop();
        isRecording = false;
        micBtn.style.color = 'var(--cyan)';
        micBtn.style.boxShadow = 'none';
        bioScannerStatus.textContent = 'PROCESSING VOICE...';
        bioScannerStatus.style.color = 'var(--gold)';
        bioScannerStatus.style.textShadow = 'var(--gold-glow, 0 0 8px var(--gold))';
        addLog('Acoustic voice recording complete. Transcribing...', 'success');
    } else {
        // Start recording
        try {
            const select = document.getElementById('micDeviceSelect');
            const constraints = { video: false };
            if (select && select.value && select.value !== 'default') {
                constraints.audio = { deviceId: { exact: select.value } };
            } else {
                constraints.audio = true;
            }
            
            const stream = await navigator.mediaDevices.getUserMedia(constraints);
            mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
            audioChunks = [];

            mediaRecorder.ondataavailable = e => {
                if (e.data.size > 0) audioChunks.push(e.data);
            };

            mediaRecorder.onstop = async () => {
                stream.getTracks().forEach(track => track.stop());
                const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });

                // Convert to base64
                const reader = new FileReader();
                reader.onload = async (ev) => {
                    const audioB64 = ev.target.result; // data:audio/webm;base64,...
                    bioScannerStatus.textContent = 'TRANSCRIBING...';

                    try {
                        addLog('Sending audio to Whisper STT engine...', 'info');
                        const res = await fetch('/api/transcribe', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ audio: audioB64 })
                        });
                        const data = await res.json();

                        if (data.error) {
                            addLog('STT error: ' + data.error, 'error');
                            bioScannerStatus.textContent = 'TRANSCRIPTION FAILED';
                            bioScannerStatus.style.color = 'var(--red)';
                        } else if (!data.text) {
                            addLog('No speech detected — speak clearly and try again', 'warning');
                            bioScannerStatus.textContent = 'NO SPEECH DETECTED';
                            bioScannerStatus.style.color = 'var(--gold)';
                            setTimeout(() => {
                                bioScannerStatus.textContent = 'SECURE RETINA LOCK';
                                bioScannerStatus.style.color = 'var(--green)';
                            }, 3000);
                        } else {
                            addLog(`Voice decoded: "${data.text}"`, 'success');
                            chatInput.value = data.text;
                            bioScannerStatus.textContent = 'SECURE RETINA LOCK';
                            bioScannerStatus.style.color = 'var(--green)';
                            bioScannerStatus.style.textShadow = 'var(--green-glow)';
                            // Auto-send the transcribed command
                            sendMessage();
                        }
                    } catch (err) {
                        addLog('Voice transcription network error: ' + err.message, 'error');
                        bioScannerStatus.textContent = 'SECURE RETINA LOCK';
                        bioScannerStatus.style.color = 'var(--green)';
                    }
                };
                reader.readAsDataURL(audioBlob);
            };

            mediaRecorder.start();
            isRecording = true;
            micBtn.style.color = 'var(--red)';
            micBtn.style.boxShadow = 'var(--red-glow)';
            bioScannerStatus.textContent = 'SCANNING AUDIO BIOMETRICS...';
            bioScannerStatus.style.color = 'var(--red)';
            bioScannerStatus.style.textShadow = 'var(--red-glow)';
            addLog('Retina & audio scanning initialized...', 'warning');
        } catch (err) {
            addLog('Acoustic input device blocked: ' + err.message, 'error');
        }
    }
}

if (micBtn) micBtn.addEventListener('click', toggleVoiceRecording);
if (bioScanner) bioScanner.addEventListener('click', toggleVoiceRecording);


// ═══ MAIN CHAT DIRECTIVE TRANSCEIVER ═══
async function sendMessage(overrideApproved = null) {
    let text = chatInput.value.trim();
    
    // Check if we are re-sending an override directive
    let humanApprovedValue = null;
    let filesPayload = selectedFiles;
    let audioPayload = recordedAudioBase64;
    
    if (overrideApproved !== null) {
        text = pendingApprovalData.task;
        humanApprovedValue = overrideApproved;
        filesPayload = []; // Files were already processed or sent
        audioPayload = null;
        pendingApprovalData = null; // Clear queue
        
        // Hide Modal
        document.getElementById('overrideModalOverlay').classList.remove('active');
    }

    if (!text && filesPayload.length === 0 && !audioPayload) return;
    
    chatInput.value = '';
    sendBtn.disabled = true;

    // Display user message
    let displayHtml = text;
    if (overrideApproved === true) {
        displayHtml = `<span style="color:var(--red); font-weight:bold">[PROTOCOL OVERRIDE INITIATED]</span> Re-submitting directive: "${text}"`;
    } else if (overrideApproved === false) {
        displayHtml = `<span style="color:var(--gold); font-weight:bold">[OPERATION ABORTED]</span> Cancelling directive: "${text}"`;
    }
    
    if (filesPayload.length > 0) {
        displayHtml += `<br><span style="font-size:10px; color:var(--cyan)">[Attached ${filesPayload.length} quantum datasets]</span>`;
    }
    if (audioPayload) {
        displayHtml += `<br><span style="font-size:10px; color:var(--gold)">[Biometric Voice Authenticator Attached]</span>`;
    }
    
    addChatMsg('BHAVESH', displayHtml, true);
    addLog('System directive dispatched...', 'info');
    addTypingIndicator();

    const payload = {
        message: text,
        thread_id: threadId,
        files: filesPayload,
        audio: audioPayload,
        human_approved: humanApprovedValue
    };
    
    // Clear attachment state
    selectedFiles = [];
    recordedAudioBase64 = null;
    renderFilePreviews();

    const start = Date.now();
    try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 600000); // 10 mins safe headroom

        const res = await fetch(API + '/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
            signal: controller.signal,
        });
        clearTimeout(timeoutId);
        const data = await res.json();
        removeTypingIndicator();

        const latency = Date.now() - start;
        document.getElementById('footerLatency').textContent = 'SYNAPSE: ' + latency + 'ms';

        // 🛡️ CHECK IF CRITICAL OVERRIDE PROMPT IS DEMANDED BY SAFETY Sentinel
        if (data.status === 'needs_approval') {
            pendingApprovalData = {
                task: data.task,
                thread_id: data.thread_id
            };
            
            // Pop the High-Tech holograph override window
            document.getElementById('overrideReasons').innerHTML = data.reasons.map(r => `<div>⚠ [BREACH DETECTED]: ${r}</div>`).join('');
            document.getElementById('overrideCode').textContent = data.code;
            document.getElementById('overrideModalOverlay').classList.add('active');
            
            addLog('HOLOGRAPHIC SECURITY OVERRIDE REQUIRED.', 'error');
            return;
        }

        if (data.error) {
            addChatMsg('F.R.I.D.A.Y.', 'Quantum Error: ' + data.error, false);
            addLog('Synapse error: ' + data.error, 'error');
        } else {
            let responseText = data.response;
            
            // Holographic 3D render hook
            const holoMatch = responseText.match(/\/static\/holograms\/holo_[0-9-]+\.html/);
            if (holoMatch) {
                const holoUrl = holoMatch[0];
                document.getElementById('holoFrame').src = holoUrl;
                document.getElementById('holoContainer').style.display = 'block';
                responseText = responseText.replace(holoUrl, '[Holographic Matrix Rendered in HUD]');
                addLog('Holographic rendering compiled successfully.', 'success');
            }

            addChatMsg('F.R.I.D.A.Y.', responseText, false);
            speakText(responseText); 
            
            // Update HUD values
            if (data.emotional_state) {
                document.getElementById('emotionState').textContent = data.emotional_state.toUpperCase();
            }
            if (data.phi_score) {
                document.getElementById('phiVal').textContent = 'Φ ' + data.phi_score.toFixed(1);
            }
            
            addLog(`Cognitive result resolved | Synapse intent: ${data.intent || 'direct'}`, 'success');
        }
    } catch (e) {
        removeTypingIndicator();
        addLog(`Synaptic path disrupted (${e.message}). Engaging direct local neural fallback...`, 'warning');
        addChatMsg('F.R.I.D.A.Y.', '⚡ Heavy directive latency exceeded. Engaging local neural fallback engine...', false);
        try {
            const fallbackRes = await fetch(API + '/api/chat/fallback', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, thread_id: threadId })
            });
            const fallbackData = await fallbackRes.json();
            if (fallbackData && fallbackData.response) {
                addChatMsg('F.R.I.D.A.Y.', fallbackData.response, false);
                speakText(fallbackData.response);
                addLog('Local neural engine resolved directive successfully.', 'success');
                sendBtn.disabled = false;
                chatInput.focus();
                return;
            }
        } catch (fbErr) {
            console.error('Fallback error:', fbErr);
        }
        addChatMsg('F.R.I.D.A.Y.', 'Synaptic bridge encountered an interruption. Local neural core is active and standing by.', false);
    }
    sendBtn.disabled = false;
    chatInput.focus();
}

chatInput.addEventListener('keydown', e => { if (e.key === 'Enter') sendMessage(); });
sendBtn.addEventListener('click', () => sendMessage());

// Holo Frame Close Handler
const closeHoloBtn = document.getElementById('closeHoloBtn');
if (closeHoloBtn) {
    closeHoloBtn.addEventListener('click', () => {
        document.getElementById('holoContainer').style.display = 'none';
        document.getElementById('holoFrame').src = '';
    });
}

// 🛡️ HOLOGRAPHIC OVERRIDE MODAL ACTIONS ═══
document.getElementById('approveOverrideBtn').addEventListener('click', () => {
    addLog('OVERRIDE APPROVED. Re-dispatched to executor core.', 'success');
    sendMessage(true); // Re-sends with human_approved = True
});

document.getElementById('rejectOverrideBtn').addEventListener('click', () => {
    addLog('OVERRIDE REJECTED. Directive aborted.', 'error');
    sendMessage(false); // Re-sends with human_approved = False
});


// ═══ J.A.R.V.I.S. Legacy Protocol Theme Override ═══
const themeToggleBtn = document.getElementById('themeToggleBtn');
if (themeToggleBtn) {
    let isJarvis = false;
    themeToggleBtn.addEventListener('click', () => {
        isJarvis = !isJarvis;
        if (isJarvis) {
            document.body.classList.add('jarvis-theme');
            themeToggleBtn.textContent = 'RESTORE F.R.I.D.A.Y.';
            themeToggleBtn.style.border = '1px solid var(--cyan)';
            document.querySelector('.logo-text').textContent = 'J.A.R.V.I.S.';
            document.querySelector('.subtitle').textContent = 'STARK INDUSTRIES SYSTEMS';
            addLog('J.A.R.V.I.S. Legacy Protocol Online.', 'success');
        } else {
            document.body.classList.remove('jarvis-theme');
            themeToggleBtn.textContent = 'J.A.R.V.I.S. PROTOCOL';
            document.querySelector('.logo-text').textContent = 'F.R.I.D.A.Y.';
            document.querySelector('.subtitle').textContent = 'HYBRID COGNITIVE CORE v0.1.0';
            addLog('F.R.I.D.A.Y. Core Protocol Restored.', 'info');
        }
    });
}

// ═══ COGNITIVE AUDIO SYNTHESIS ENGINE (Speech API) ═══
let voiceEnabled = false;
const voiceToggleBtn = document.getElementById('voiceToggleBtn');
if (voiceToggleBtn) {
    voiceToggleBtn.addEventListener('click', () => {
        voiceEnabled = !voiceEnabled;
        if (voiceEnabled) {
            voiceToggleBtn.textContent = 'VOICE: ON';
            voiceToggleBtn.style.background = 'rgba(0, 240, 255, 0.2)';
            addLog('Acoustic voice synthesis active.', 'success');
        } else {
            voiceToggleBtn.textContent = 'VOICE: OFF';
            voiceToggleBtn.style.background = 'transparent';
            window.speechSynthesis.cancel();
            addLog('Acoustic voice synthesis offline.', 'warning');
        }
    });
}

function speakText(text) {
    if (!voiceEnabled || !window.speechSynthesis) return;
    
    window.speechSynthesis.cancel();
    
    let cleanText = text.replace(/[*_#`~]/g, '');
    cleanText = cleanText.replace(/\[.*?\]\(.*?\)/g, ''); // Clear markdown links
    
    const utterance = new SpeechSynthesisUtterance(cleanText);
    const voices = window.speechSynthesis.getVoices();
    let selectedVoice = voices.find(v => v.lang.includes('en') && (v.name.includes('Google UK English Male') || v.name.includes('David')));
    if (!selectedVoice) selectedVoice = voices.find(v => v.lang.includes('en'));
    
    if (selectedVoice) utterance.voice = selectedVoice;
    utterance.rate = 1.05;
    utterance.pitch = 0.88; // Sleek robotic baritone
    
    window.speechSynthesis.speak(utterance);
}

// ═══ HIGH-TECH HUD SPECTROGRAM GRAPH ═══
const canvas = document.getElementById('waveCanvas');
const ctx = canvas.getContext('2d');
let wavePhase = 0;

function drawWave() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    const w = canvas.width, h = canvas.height;
    
    // Switch color based on theme
    const isJarvisActive = document.body.classList.contains('jarvis-theme');
    const waveColorPrimary = isJarvisActive ? '#ff9900' : '#00f0ff';
    const waveColorSecondary = isJarvisActive ? 'rgba(255, 51, 0, 0.25)' : 'rgba(0, 102, 255, 0.2)';
    
    // Wave height scales based on recording state
    const amplitudeScale = isRecording ? 2.5 : 1.0;
    const waveSpeed = isRecording ? 0.18 : 0.05;
    
    ctx.strokeStyle = waveColorPrimary;
    ctx.lineWidth = 1.5;
    ctx.shadowColor = waveColorPrimary;
    ctx.shadowBlur = isRecording ? 10 : 4;
    ctx.beginPath();
    
    for (let x = 0; x < w; x++) {
        const y = h / 2 + Math.sin(x * 0.04 + wavePhase) * (12 * amplitudeScale) +
                  Math.sin(x * 0.02 + wavePhase * 0.7) * (8 * amplitudeScale) +
                  Math.sin(x * 0.08 + wavePhase * 1.3) * (4 * amplitudeScale);
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.shadowBlur = 0;
    
    // Secondary sub-wave
    ctx.strokeStyle = waveColorSecondary;
    ctx.beginPath();
    for (let x = 0; x < w; x++) {
        const y = h / 2 + Math.sin(x * 0.03 + wavePhase * 0.5) * (16 * amplitudeScale) +
                  Math.cos(x * 0.06 + wavePhase * 0.8) * (6 * amplitudeScale);
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.stroke();
    
    wavePhase += waveSpeed;
    requestAnimationFrame(drawWave);
}
drawWave();
chatInput.focus();
