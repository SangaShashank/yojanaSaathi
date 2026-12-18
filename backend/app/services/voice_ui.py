"""
Yojana Saathi - Voice Interface Template
========================================
Interactive client-side Voice & Audio interface for Phase 8.
Features:
- Browser-native MediaRecorder audio capture
- Live state transitions: IDLE, LISTENING, UPLOADING, TRANSCRIBING, PROCESSING, SPEAKING, ERROR
- Multilingual language selection (English, हिन्दी, తెలుగు)
- Editable transcript review before confirmation
- Client-side SpeechSynthesis TTS with regional voices (en-IN, hi-IN, te-IN)
- Permanent typed text fallback
"""

VOICE_UI_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Yojana Saathi — Multilingual Voice & Audio</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Sans+Devanagari:wght@400;600&family=Noto+Sans+Telugu:wght@400;600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/static/css/styles.css">
</head>
<body class="voice-page">
    <main class="container">
        <header>
            <a href="/" id="voice-back" class="voice-back">Back to Yojana Saathi</a>
            <h1>Voice workspace</h1>
            <p>Record a message or type a reply in English, Hindi or Telugu.</p>
        </header>

        <!-- Case & Language Selector -->
        <div class="card">
            <div class="controls-row">
                <div>
                    <label for="case-id">Case ID</label>
                    <input type="text" id="case-id" placeholder="CASE-…">
                </div>
                <div>
                    <label for="voice-case-key">Access key</label>
                    <input type="password" id="voice-case-key" autocomplete="off" placeholder="For a new browser">
                </div>
                <div>
                    <label for="lang-select">Spoken language</label>
                    <select id="lang-select">
                        <option value="en" selected>English</option>
                        <option value="hi">हिन्दी (Hindi)</option>
                        <option value="te">తెలుగు (Telugu)</option>
                    </select>
                </div>
            </div>
        </div>

        <!-- Voice Interaction Hub -->
        <div class="card">
            <div class="mic-section">
                <button id="mic-btn" class="mic-btn" type="button" aria-label="Start voice recording">
                    <span class="mic-mark" aria-hidden="true"></span>
                    <span id="voice-record-label">Record</span>
                </button>
                <span id="status-badge" class="status-badge" role="status">Ready</span>
                <span id="tts-voice-indicator" class="info-pill"></span>
            </div>

            <!-- Dialogue & Transcript Box -->
            <div class="dialogue-box">
                <div>
                    <label for="transcript-box">Transcript</label>
                    <textarea id="transcript-box" rows="2" placeholder="Review and edit your transcript"></textarea>
                    <div class="actions-bar">
                        <button id="submit-transcript-btn" class="btn btn-secondary">Send transcript</button>
                        <button id="clear-btn" class="btn btn-secondary">Clear</button>
                    </div>
                </div>

                <!-- Spoken Response Display -->
                <div id="response-panel" class="response-panel" style="display: none;">
                    <div class="response-title">
                        <span>Saathi’s response</span>
                        <button id="replay-btn" class="btn btn-secondary">Replay audio</button>
                    </div>
                    <div id="response-content" class="response-content"></div>
                    <div id="confirmation-buttons" class="actions-bar" style="display: none; margin-top: 1rem;">
                        <button id="voice-confirm-btn" class="btn btn-confirm">Confirm Details</button>
                        <button id="voice-reject-btn" class="btn btn-reject">Reject / Correct</button>
                    </div>
                </div>
            </div>

            <!-- Fallback Typed Input -->
            <label class="fallback-divider" for="typed-input">Or type a message</label>
            <div class="typed-input-group">
                <input type="text" id="typed-input" placeholder="Type your message">
                <button id="typed-send-btn" class="btn btn-primary">Send</button>
            </div>
        </div>
    </main>

    <script>
        // State Machine
        const AppState = {
            IDLE: 'IDLE',
            LISTENING: 'LISTENING',
            UPLOADING: 'UPLOADING',
            TRANSCRIBING: 'TRANSCRIBING',
            PROCESSING: 'PROCESSING',
            SPEAKING: 'SPEAKING',
            ERROR: 'ERROR'
        };

        let currentState = AppState.IDLE;
        let mediaRecorder = null;
        let audioChunks = [];
        let lastSpokenText = '';
        let lastSpokenLang = 'en';

        const micBtn = document.getElementById('mic-btn');
        const statusBadge = document.getElementById('status-badge');
        const transcriptBox = document.getElementById('transcript-box');
        const responsePanel = document.getElementById('response-panel');
        const responseContent = document.getElementById('response-content');
        const langSelect = document.getElementById('lang-select');
        const caseInput = document.getElementById('case-id');
        const caseKeyInput = document.getElementById('voice-case-key');
        const pageParams = new URLSearchParams(window.location.search);
        caseInput.value = pageParams.get('case_id') || '';
        const preferredLanguage = pageParams.get('lang');
        if (['en', 'hi', 'te'].includes(preferredLanguage)) langSelect.value = preferredLanguage;
        document.getElementById('voice-back').href = '/' + (pageParams.size ? '?' + pageParams.toString() : '');
        let reviewedProposal = null;

        function caseHeaders(json = false) {
            const headers = json ? { 'Content-Type': 'application/json' } : {};
            const key = caseKeyInput.value.trim();
            if (key) headers.Authorization = 'Bearer ' + key;
            return headers;
        }

        function displayProposal(caseId, data) {
            reviewedProposal = data.confirmation_required && data.confirmation_id
                ? { caseId, confirmation_id: data.confirmation_id, expected_version: data.profile_version }
                : null;
            confirmationBtns.style.display = reviewedProposal ? 'flex' : 'none';
        }
        const replayBtn = document.getElementById('replay-btn');
        const confirmationBtns = document.getElementById('confirmation-buttons');
        const voiceConfirmBtn = document.getElementById('voice-confirm-btn');
        const voiceRejectBtn = document.getElementById('voice-reject-btn');
        const submitTranscriptBtn = document.getElementById('submit-transcript-btn');
        const clearBtn = document.getElementById('clear-btn');
        const typedInput = document.getElementById('typed-input');
        const typedSendBtn = document.getElementById('typed-send-btn');
        const ttsIndicator = document.getElementById('tts-voice-indicator');

        function setStatus(state, message) {
            currentState = state;
            statusBadge.className = 'status-badge status-' + state.toLowerCase();
            statusBadge.innerText = message || state;
            const isListening = state === AppState.LISTENING;
            micBtn.classList.toggle('listening', isListening);
            micBtn.setAttribute('aria-label', isListening ? 'Stop voice recording' : 'Start voice recording');
            document.getElementById('voice-record-label').textContent = isListening ? 'Stop' : 'Record';
        }

        // Initialize SpeechSynthesis Voices
        let availableVoices = [];
        function loadVoices() {
            if ('speechSynthesis' in window) {
                availableVoices = window.speechSynthesis.getVoices();
                const lang = langSelect.value;
                const match = findBestVoice(lang);
                if (match) {
                    ttsIndicator.innerText = `TTS: ${match.name} (${match.lang})`;
                } else {
                    ttsIndicator.innerText = `TTS: Default Voice (Fallback)`;
                }
            } else {
                ttsIndicator.innerText = `TTS: SpeechSynthesis not supported`;
            }
        }
        if ('speechSynthesis' in window) {
            window.speechSynthesis.onvoiceschanged = loadVoices;
            loadVoices();
        }

        function findBestVoice(langCode) {
            if (!availableVoices.length) return null;
            const targetLocales = {
                'en': ['en-IN', 'en-GB', 'en-US', 'en'],
                'hi': ['hi-IN', 'hi'],
                'te': ['te-IN', 'te']
            }[langCode] || ['en-IN', 'en'];

            for (const loc of targetLocales) {
                const found = availableVoices.find(v => v.lang.toLowerCase().replace('_', '-') === loc.toLowerCase());
                if (found) return found;
            }
            return availableVoices[0] || null;
        }

        function speakResponse(text, lang) {
            if (!('speechSynthesis' in window)) {
                console.warn('SpeechSynthesis unavailable.');
                return;
            }
            window.speechSynthesis.cancel();
            const utterance = new SpeechSynthesisUtterance(text);
            const voice = findBestVoice(lang);
            if (voice) utterance.voice = voice;
            utterance.rate = 1.0;
            utterance.pitch = 1.0;

            utterance.onstart = () => setStatus(AppState.SPEAKING, 'Speaking Response...');
            utterance.onend = () => setStatus(AppState.IDLE, 'Ready');
            utterance.onerror = () => setStatus(AppState.IDLE, 'Ready');

            window.speechSynthesis.speak(utterance);
        }

        // Microphone Capture
        async function startRecording() {
            audioChunks = [];
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream);

                mediaRecorder.ondataavailable = (event) => {
                    if (event.data.size > 0) audioChunks.push(event.data);
                };

                mediaRecorder.onstop = async () => {
                    const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType || 'audio/webm' });
                    stream.getTracks().forEach(track => track.stop());
                    await uploadAudio(audioBlob);
                };

                mediaRecorder.start();
                setStatus(AppState.LISTENING, 'Listening... (Speak Now)');
            } catch (err) {
                console.error('Microphone error:', err);
                setStatus(AppState.ERROR, 'Microphone Permission Denied');
                alert('Microphone access is unavailable. You can use the typed text box below.');
            }
        }

        function stopRecording() {
            if (mediaRecorder && mediaRecorder.state !== 'inactive') {
                mediaRecorder.stop();
                setStatus(AppState.UPLOADING, 'Uploading audio...');
            }
        }

        micBtn.addEventListener('click', () => {
            if (currentState === AppState.LISTENING) {
                stopRecording();
            } else {
                startRecording();
            }
        });

        // Audio Upload to Backend
        async function uploadAudio(audioBlob) {
            const caseId = caseInput.value.trim();
            if (!caseId) {
                setStatus(AppState.ERROR, 'Enter your case ID.');
                return;
            }
            const lang = langSelect.value;
            const turnId = 'turn-' + Math.random().toString(36).substring(2, 10);

            const formData = new FormData();
            const ext = {'audio/mp4': 'm4a', 'audio/ogg': 'ogg', 'audio/wav': 'wav'}[audioBlob.type.split(';')[0]] || 'webm';
            formData.append('audio', audioBlob, 'recording.' + ext);
            formData.append('language', lang);
            formData.append('turn_id', turnId);

            setStatus(AppState.TRANSCRIBING, 'Transcribing & Processing...');

            try {
                const res = await fetch(`/api/cases/${encodeURIComponent(caseId)}/voice`, {
                    method: 'POST',
                    headers: caseHeaders(),
                    body: formData
                });

                if (!res.ok) {
                    const err = await res.json();
                    throw new Error(err.detail || 'Voice processing failed');
                }

                const data = await res.json();
                handleVoiceResponse(caseId, data);
            } catch (err) {
                console.error(err);
                setStatus(AppState.ERROR, 'Error: ' + err.message);
            }
        }

        function handleVoiceResponse(caseId, data) {
            transcriptBox.value = data.transcript || '';
            responsePanel.style.display = 'block';
            responseContent.innerText = data.response_text || '(No response text)';

            lastSpokenText = data.response_text;
            lastSpokenLang = data.response_language || langSelect.value;

            displayProposal(caseId, data);

            if (data.tts_available && data.response_text) {
                speakResponse(data.response_text, lastSpokenLang);
            } else {
                setStatus(AppState.IDLE, 'Ready');
            }
        }

        replayBtn.addEventListener('click', () => {
            if (lastSpokenText) speakResponse(lastSpokenText, lastSpokenLang);
        });

        // Confirmation Actions
        async function sendConfirmation(decision) {
            const caseId = caseInput.value.trim();
            if (!reviewedProposal || reviewedProposal.caseId !== caseId) return;
            const { confirmation_id, expected_version } = reviewedProposal;
            const endpoint = decision ? `/api/cases/${encodeURIComponent(caseId)}/profile/confirm` : `/api/cases/${encodeURIComponent(caseId)}/profile/reject`;
            try {
                const res = await fetch(endpoint, {
                    method: 'POST',
                    headers: caseHeaders(true),
                    body: JSON.stringify({ confirmation_id, expected_version })
                });
                const resData = await res.json();
                if (!res.ok) throw new Error(resData.detail || 'Profile review failed');
                displayProposal(caseId, {});
                responseContent.innerText = decision ? 'Confirmed and applied to profile.' : 'Proposed changes rejected.';
                const followUp = resData.agent_question?.question || resData.agent_message;
                if (followUp) responseContent.innerText += ' ' + followUp;
                speakResponse(responseContent.innerText, langSelect.value);
            } catch (err) {
                alert('Confirmation action failed: ' + err.message);
            }
        }

        voiceConfirmBtn.addEventListener('click', () => sendConfirmation(true));
        voiceRejectBtn.addEventListener('click', () => sendConfirmation(false));

        // Submit Edited Transcript / Typed Text Fallback
        async function sendTextMessage(text) {
            if (!text.trim()) return;
            const caseId = caseInput.value.trim();
            setStatus(AppState.PROCESSING, 'Processing message...');
            try {
                const res = await fetch(`/api/cases/${encodeURIComponent(caseId)}/messages`, {
                    method: 'POST',
                    headers: caseHeaders(true),
                    body: JSON.stringify({ message: text.trim(),
                            review_id: reviewedProposal?.caseId === caseId ? reviewedProposal.confirmation_id : null })
                });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Message failed');
                responsePanel.style.display = 'block';
                responseContent.innerText = data.message || 'Message processed.';
                lastSpokenText = data.message;
                lastSpokenLang = langSelect.value;

                displayProposal(caseId, data);
                if (reviewedProposal) {
                    responseContent.innerText += '\\n' + data.changes.map(change =>
                        change.field.replaceAll('_', ' ') + ' · ' + (typeof change.proposed === 'boolean'
                              ? (change.proposed ? 'Yes' : 'No') : String(change.proposed).replaceAll('_', ' '))
                    ).join('\\n');
                }
                speakResponse(data.message, langSelect.value);
            } catch (err) {
                setStatus(AppState.ERROR, 'Failed: ' + err.message);
            }
        }

        submitTranscriptBtn.addEventListener('click', () => sendTextMessage(transcriptBox.value));
        clearBtn.addEventListener('click', () => {
            transcriptBox.value = '';
            responsePanel.style.display = 'none';
        });

        typedSendBtn.addEventListener('click', () => {
            sendTextMessage(typedInput.value);
            typedInput.value = '';
        });
        typedInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                sendTextMessage(typedInput.value);
                typedInput.value = '';
            }
        });
        langSelect.addEventListener('change', loadVoices);
    </script>
</body>
</html>
"""
