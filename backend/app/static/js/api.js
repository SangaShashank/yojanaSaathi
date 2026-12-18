/**
 * Yojana Saathi — Centralized API Client Layer
 * Phase 9: Unified backend data access, error normalization, and case session handling.
 */

class YojanaAPI {
  constructor(baseUrl = '') {
    this.baseUrl = baseUrl;
  }

  async _request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = options.headers || {};

    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    try {
      const response = await fetch(url, { ...options, headers });
      const contentType = response.headers.get('content-type') || '';

      if (!response.ok) {
        let errorDetail = 'Request failed';
        if (contentType.includes('application/json')) {
          const errData = await response.json();
          errorDetail = Array.isArray(errData.detail)
            ? errData.detail.map(item => item.msg).join('; ')
            : errData.detail || errData.message || JSON.stringify(errData);
        } else {
          errorDetail = await response.text();
        }
        const error = new Error(errorDetail || `HTTP ${response.status}`);
        error.status = response.status;
        throw error;
      }

      if (contentType.includes('application/json')) {
        return await response.json();
      } else if (contentType.includes('application/pdf')) {
        return await response.blob();
      }
      return await response.text();
    } catch (err) {
      console.error(`API Error [${endpoint}]:`, err);
      throw err;
    }
  }

  // --- Case Management ---
  async createCase(goal = "Identify applicable welfare schemes and orchestrate readiness", candidateSchemes = []) {
    return this._request('/api/cases', {
      method: 'POST',
      body: JSON.stringify({ goal, candidate_schemes: candidateSchemes }),
    });
  }

  async openCaseSession(caseId, accessKey) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/access/session`, {
      method: 'POST',
      body: JSON.stringify({ access_key: accessKey }),
    });
  }

  async changeOperatorAccess(caseId, method) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/access/operator`, { method });
  }

  async getCase(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}`);
  }

  // --- Messaging & Agent Chat ---
  async sendMessage(caseId, message, context = {}) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/messages`, {
      method: 'POST',
      body: JSON.stringify({ message, ...context }),
    });
  }

  async getActivityLog(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/activity`);
  }

  async getNextAgentQuestion(caseId, schemeId = null, skipped = []) {
    const query = new URLSearchParams();
    if (schemeId) query.set('scheme_id', schemeId);
    if (skipped.length) query.set('skip', skipped.join(','));
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/agent/next-question?${query}`);
  }

  // --- Citizen Profile & Confirmation ---
  async getProfile(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/profile`);
  }

  async reviewProfile(caseId, decision, confirmationId, version, context = {}) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/profile/${decision}`, {
      method: 'POST',
      body: JSON.stringify({ confirmation_id: confirmationId, expected_version: version, ...context }),
    });
  }

  async editProfile(caseId, field, value, autoConfirm = false) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/profile/edit`, {
      method: 'POST',
      body: JSON.stringify({ field, value, auto_confirm: autoConfirm }),
    });
  }

  async getProfileFields() {
    return this._request('/api/profile/fields');
  }

  // --- Schemes & Evaluation ---
  async getSchemesCatalog() {
    return this._request('/api/schemes/catalog');
  }

  async evaluateSchemes(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/schemes/evaluate`, {
      method: 'POST',
    });
  }

  async getCaseSchemes(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/schemes`);
  }

  async selectSchemes(caseId, schemeIds) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/schemes/select`, {
      method: 'POST',
      body: JSON.stringify({ selected_scheme_ids: schemeIds }),
    });
  }

  // --- Applications ---
  async getApplications(caseId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications`);
  }

  async getApplication(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}`);
  }

  async activateApplication(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/activate`, {
      method: 'POST',
    });
  }

  async updateApplicationStatus(caseId, applicationId, status) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/status`, {
      method: 'POST',
      body: JSON.stringify({ status }),
    });
  }

  // --- Documents & Readiness ---
  async getApplicationDocuments(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/documents`);
  }

  async uploadDocument(caseId, applicationId, file, documentType) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('document_type', documentType);
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/documents`, {
      method: 'POST',
      body: formData,
    });
  }

  async processDocument(caseId, applicationId, documentId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/documents/${encodeURIComponent(documentId)}/process`, {
      method: 'POST',
    });
  }

  async resolveDiscrepancy(caseId, applicationId, documentId, discrepancyId, resolution) {
    const url = `/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/documents/${encodeURIComponent(documentId)}/resolve`;
    return this._request(`${url}?discrepancy_id=${encodeURIComponent(discrepancyId)}`, {
      method: 'POST',
      body: JSON.stringify({ resolution }),
    });
  }

  async getReadiness(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/readiness`);
  }

  // --- Pre-Submission & Handoff ---
  async getPreSubmissionVerification(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/pre-submission-verification`);
  }

  async generateReferenceSheet(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/reference-sheet`, {
      method: 'POST',
    });
  }

  async generateDossier(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/dossier`, {
      method: 'POST',
    });
  }

  async generateHandoffPackage(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/handoff-package`, {
      method: 'POST',
    });
  }

  async getHandoffPackage(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/handoff-package`);
  }

  getArtifactDownloadUrl(caseId, applicationId, packageId, artifact) {
    return `/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/handoff-package/${encodeURIComponent(packageId)}/${encodeURIComponent(artifact)}`;
  }

  // --- Rejection & Recovery ---
  async claimRejection(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/rejection`, {
      method: 'POST',
    });
  }

  async addRejectionEvidence(caseId, applicationId, eventId, evidenceType, noticeText, rejectionCode) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/rejection/${encodeURIComponent(eventId)}/evidence`, {
      method: 'POST',
      body: JSON.stringify({
        source_type: evidenceType,
        raw_text: noticeText,
        rejection_code: rejectionCode,
      }),
    });
  }

  async decodeRejection(caseId, applicationId, eventId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/rejection/${encodeURIComponent(eventId)}/decode`, {
      method: 'POST',
    });
  }

  async getRecoveryState(caseId, applicationId) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/recovery`);
  }

  async executeRecoveryAction(caseId, applicationId, eventId, action, evidenceNote = null) {
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/applications/${encodeURIComponent(applicationId)}/rejection/${encodeURIComponent(eventId)}/recovery/action`, {
      method: 'POST',
      body: JSON.stringify({ action, evidence_note: evidenceNote }),
    });
  }

  // --- Voice & Languages ---
  async getSupportedLanguages() {
    return this._request('/api/voice/languages');
  }

  async uploadVoice(caseId, audioBlob, language = 'en', turnId = null, context = {}) {
    const formData = new FormData();
    const type = audioBlob.type.split(';')[0];
    const ext = { 'audio/mp4': 'm4a', 'audio/ogg': 'ogg', 'audio/wav': 'wav' }[type] || 'webm';
    formData.append('audio', audioBlob, 'recording.' + ext);
    for (const [field, value] of Object.entries(context)) {
      if (value) formData.append(field, value);
    }
    formData.append('language', language);
    if (turnId) formData.append('turn_id', turnId);
    return this._request(`/api/cases/${encodeURIComponent(caseId)}/voice`, {
      method: 'POST',
      body: formData,
    });
  }
}

// Global API singleton
window.api = new YojanaAPI();
