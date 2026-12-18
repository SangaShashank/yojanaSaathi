/**
 * Yojana Saathi — Frontend Application Controller (Phase 9)
 * Orchestrates views, state reconciliation, multilingual localization,
 * voice interaction, and CSC/VLE mode.
 */

// =========================================================================
// 1. MULTILINGUAL LOCALIZATION DICTIONARY
// =========================================================================
const I18N = {
  en: {
    brand_name: "Yojana Saathi",
    nav_home: "Home",
    nav_chat: "Chat & voice",
    nav_profile: "Profile",
    nav_schemes: "Schemes",
    nav_applications: "Applications",
    nav_documents: "Documents",
    nav_readiness: "Readiness",
    nav_handoff: "Handoff",
    nav_recovery: "Recovery",
    hero_title: "Find welfare schemes and prepare to apply.",
    hero_desc: "Check eligibility, organize your documents and get help in English, Hindi or Telugu.",
    disclaimer_body: "Yojana Saathi covers selected schemes. Submit applications through the relevant government portal or office.",
    card_vle_title: "CSC/VLE workspace",
    card_vle_desc: "Review a case, track readiness and prepare handoff documents.",
    welcome_chat_msg: "Tell me which scheme you need help with, or share a little about your situation. You can type or record a message.",
    chat_input_placeholder: "Type your message",
    btn_send: "Send",
    transcript_label: "Transcript",
    profile_title: "Profile",
    profile_subtitle: "Review and update the details used to check eligibility.",
    confirmed_facts_title: "Confirmed details",
    unknown_facts_title: "Missing details",
    unknown_facts_desc: "Add a missing detail to help check eligibility.",
    pending_heading: "Review profile changes",
    pending_desc: "Review these details before they are used to check eligibility.",
    schemes_title: "Welfare schemes",
    schemes_subtitle: "Check eligibility using your confirmed profile.",
    apps_title: "Applications",
    apps_subtitle: "Choose an application to manage its documents and next steps.",
    docs_title: "Documents",
    docs_subtitle: "Upload records and review the details we find in them.",
    readiness_title: "Readiness",
    readiness_subtitle: "See what needs attention before the application is ready for handoff.",
    handoff_title: "Handoff",
    handoff_subtitle: "Prepare documents for your CSC visit.",
    recovery_title: "Recovery",
    recovery_subtitle: "Add an official rejection notice or code to find your next steps.",
    nav_workspace: "Workspace",
    nav_preparation: "Application tools",
    nav_voice: "Voice workspace",
    start_case: "Start a case",
    open_case: "Open a case",
    home_chat_title: "Get help in chat",
    home_chat_desc: "Type or speak to Saathi and review your profile details.",
    home_chat_action: "Open chat",
    home_schemes_title: "Explore the scheme catalog",
    home_schemes_desc: "Browse supported programs and check eligibility using your profile.",
    home_schemes_action: "Browse schemes",
    home_operator_action: "Switch to operator mode",
    chat_title: "Chat with Saathi",
    chat_subtitle: "Answer questions to build your profile and check eligibility.",
  },
  hi: {
    brand_name: "योजना साथी",
    nav_home: "होम",
    nav_chat: "चैट और वॉइस",
    nav_profile: "प्रोफ़ाइल",
    nav_schemes: "योजनाएँ",
    nav_applications: "आवेदन",
    nav_documents: "दस्तावेज़",
    nav_readiness: "तैयारी स्थिति",
    nav_handoff: "हैंडऑफ़ दस्तावेज़",
    nav_recovery: "अस्वीकृति एवं सुधार",
    hero_title: "कल्याणकारी योजनाएँ खोजें और आवेदन की तैयारी करें।",
    hero_desc: "पात्रता जाँचें, दस्तावेज़ व्यवस्थित करें और हिंदी, तेलुगु या अंग्रेज़ी में सहायता पाएँ।",
    disclaimer_body: "योजना साथी चुनिंदा योजनाओं में सहायता करता है। आवेदन संबंधित सरकारी पोर्टल या कार्यालय में जमा करें।",
    card_vle_title: "CSC/VLE कार्यस्थान",
    card_vle_desc: "केस की समीक्षा करें और सौंपने के लिए दस्तावेज़ तैयार करें।",
    welcome_chat_msg: "बताएँ कि किस योजना में सहायता चाहिए, या अपनी स्थिति के बारे में थोड़ा बताएँ। आप लिख सकते हैं या संदेश रिकॉर्ड कर सकते हैं।",
    chat_input_placeholder: "अपना संदेश लिखें",
    btn_send: "भेजें",
    transcript_label: "सुना गया:",
    profile_title: "नागरिक प्रोफ़ाइल",
    profile_subtitle: "पुष्टि किए गए विवरण, अज्ञात पैरामीटर और लंबित प्रस्तावित तथ्य।",
    confirmed_facts_title: "आधिकारिक पुष्टि किए गए तथ्य",
    unknown_facts_title: "अज्ञात / अनिर्दिष्ट पैरामीटर",
    unknown_facts_desc: "ये विवरण अभी तक प्रदान नहीं किए गए हैं। पात्रता इंजन इन्हें अज्ञात (UNKNOWN) मानता है (शून्य या असत्य नहीं)।",
    pending_heading: "प्रस्तावित प्रोफ़ाइल अद्यतन",
    pending_desc: "कृपया अपने बयानों से निकाले गए इन तथ्यों की समीक्षा करें। पुष्टि करने से प्रोफ़ाइल अद्यतन होगी।",
    schemes_title: "समर्थित कल्याणकारी योजनाएं",
    schemes_subtitle: "सभी 13 योजनाओं का तटस्थ मूल्यांकन किया जाता है। किसी भी योजना को रैंकिंग या वरीयता नहीं दी जाती।",
    apps_title: "स्वतंत्र आवेदन ट्रैक",
    apps_subtitle: "प्रत्येक चुनी गई योजना के लिए अलग आवेदन, दस्तावेज़ और सुधार चक्र बनता है।",
    docs_title: "दस्तावेज़ आवश्यकताएं एवं ओसीआर",
    docs_subtitle: "आवश्यक प्रमाण पत्र अपलोड करें। वास्तविक ओसीआर निष्कर्षण एवं विसंगति जांच बिना स्वचालित अस्वीकृति के।",
    readiness_title: "आवेदन तैयारी जांच",
    readiness_subtitle: "प्रोफ़ाइल पूर्णता, सत्यापित दस्तावेज़ों और हैंडऑफ़ आवश्यकताओं का व्यवस्थित ऑडिट।",
    handoff_title: "पूर्व-प्रस्तुति समीक्षा एवं सीएससी हैंडऑफ़",
    handoff_subtitle: "आधिकारिक संचालक प्रस्तुति के लिए सत्यापित आवेदन डोज़ियर और सीएससी संदर्भ पत्र संकलित करें।",
    recovery_title: "अस्वीकृति प्रमाण एवं स्थिति सुधार",
    recovery_subtitle: "अस्वीकृत सरकारी कल्याणकारी आवेदनों के मूल कारण की पहचान और सुधारात्मक कार्रवाई।",
    nav_workspace: "कार्यस्थान",
    nav_preparation: "आवेदन के साधन",
    nav_voice: "वॉइस कार्यस्थान",
    start_case: "नया केस शुरू करें",
    open_case: "केस खोलें",
    home_chat_title: "चैट में सहायता पाएँ",
    home_chat_desc: "साथी से लिखकर या बोलकर बात करें और अपनी प्रोफ़ाइल की समीक्षा करें।",
    home_chat_action: "चैट खोलें",
    home_schemes_title: "योजनाएँ देखें",
    home_schemes_desc: "हर योजना की पात्रता और आवश्यक दस्तावेज़ जानें।",
    home_schemes_action: "योजनाएँ ब्राउज़ करें",
    home_operator_action: "ऑपरेटर मोड खोलें",
    chat_title: "साथी से बात करें",
    chat_subtitle: "प्रोफ़ाइल बनाने और पात्रता जाँचने के लिए सवालों के जवाब दें।",
  },
  te: {
    brand_name: "యోజన సాథి",
    nav_home: "హోమ్",
    nav_chat: "చాట్ మరియు వాయిస్",
    nav_profile: "ప్రొఫైల్",
    nav_schemes: "పథకాలు",
    nav_applications: "దరఖాస్తులు",
    nav_documents: "పత్రాలు",
    nav_readiness: "సిద్ధత తనిఖీ",
    nav_handoff: "సమర్పణ పూర్వ పత్రాలు",
    nav_recovery: "తిరస్కరణ & పునరుద్ధరణ",
    hero_title: "సంక్షేమ పథకాలను కనుగొని దరఖాస్తుకు సిద్ధం కండి.",
    hero_desc: "అర్హతను తెలుసుకోండి, పత్రాలను సిద్ధం చేసుకోండి, తెలుగు, హిందీ లేదా ఆంగ్లంలో సహాయం పొందండి.",
    disclaimer_body: "యోజన సాథి ఎంపిక చేసిన పథకాలకు సహాయం అందిస్తుంది. సంబంధిత ప్రభుత్వ పోర్టల్ లేదా కార్యాలయంలో దరఖాస్తును సమర్పించండి.",
    card_vle_title: "CSC/VLE కార్యస్థలం",
    card_vle_desc: "కేసును సమీక్షించి, హ్యాండ్‌ఆఫ్ కోసం పత్రాలను సిద్ధం చేయండి.",
    welcome_chat_msg: "మీకు ఏ పథకంలో సహాయం కావాలో చెప్పండి లేదా మీ పరిస్థితి గురించి తెలియజేయండి. మీరు టైప్ చేయవచ్చు లేదా సందేశాన్ని రికార్డ్ చేయవచ్చు.",
    chat_input_placeholder: "మీ సందేశాన్ని టైప్ చేయండి",
    btn_send: "పంపండి",
    transcript_label: "విన్నది:",
    profile_title: "పౌర ప్రొఫైల్",
    profile_subtitle: "ధృవీకరించబడిన వివరాలు, తెలియని పారామితులు మరియు ప్రతిపాదిత అంశాలు.",
    confirmed_facts_title: "అధికారికంగా ధృవీకరించబడిన వాస్తవాలు",
    unknown_facts_title: "తెలియని / పేర్కొనబడని వివరాలు",
    unknown_facts_desc: "ఈ వివరాలు ఇంకా అందించబడలేదు. అర్హత ఇంజిన్ వీటిని UNKNOWN గా మాత్రమే పరిగణిస్తుంది.",
    pending_heading: "ప్రతిపాదిత ప్రొఫైల్ మార్పులు",
    pending_desc: "మీ మాటల నుండి సేకరించిన అంశాలను సమీక్షించండి. నిర్ధారించిన తర్వాత ప్రొఫైల్ అప్‌డేట్ అవుతుంది.",
    schemes_title: "మద్దతు ఉన్న సంక్షేమ పథకాలు",
    schemes_subtitle: "మొత్తం 13 పథకాలు నిష్పక్షపాతంగా అంచనా వేయబడతాయి. ఎటువంటి ర్యాంకింగ్ లేదా స్కోరింగ్ ఉండదు.",
    apps_title: "స్వతంత్ర దరఖాస్తు ట్రాక్స్",
    apps_subtitle: "ఎంచుకున్న ప్రతి పథకం స్వతంత్ర లైఫ్‌సైకిల్ మరియు పునరుద్ధరణ స్థితిని కలిగి ఉంటుంది.",
    docs_title: "పత్రాల అవసరాలు & OCR",
    docs_subtitle: "అవసరమైన పత్రాలను అప్‌లోడ్ చేయండి. స్వయంచాలక తిరస్కరణ లేకుండా నిజమైన OCR టెక్స్ట్ పరిశీలన.",
    readiness_title: "దరఖాస్తు సిద్ధత తనిఖీ",
    readiness_subtitle: "ప్రొఫైల్ సంపూర్ణత మరియు పత్రాల ధృవీకరణ కోసం క్రమబద్ధమైన సిద్ధత ఆడిట్.",
    handoff_title: "సమర్పణ పూర్వ సమీక్ష & CSC హ్యాండ్‌ఆఫ్",
    handoff_subtitle: "అధికారిక సమర్పణ కోసం డాసియర్ మరియు CSC రిఫరెన్స్ షీట్‌ను సిద్ధం చేయండి.",
    recovery_title: "తిరస్కరణ ఆధారాలు & పునరుద్ధరణ",
    recovery_subtitle: "తిరస్కరించబడిన దరఖాస్తుల మూల కారణాన్ని గుర్తించి సరిదిద్దే చర్యలు చేపట్టండి.",
    nav_workspace: "కార్యస్థలం",
    nav_preparation: "దరఖాస్తు సాధనాలు",
    nav_voice: "వాయిస్ కార్యస్థలం",
    start_case: "కొత్త కేసు ప్రారంభించండి",
    open_case: "కేసు తెరవండి",
    home_chat_title: "చాట్‌లో సహాయం పొందండి",
    home_chat_desc: "సాథితో టైప్ చేసి లేదా మాట్లాడి మీ ప్రొఫైల్ వివరాలను సమీక్షించండి.",
    home_chat_action: "చాట్ తెరవండి",
    home_schemes_title: "పథకాలను చూడండి",
    home_schemes_desc: "ప్రతి పథకం అర్హత మరియు అవసరమైన పత్రాలను తెలుసుకోండి.",
    home_schemes_action: "పథకాలను అన్వేషించండి",
    home_operator_action: "ఆపరేటర్ మోడ్ తెరవండి",
    chat_title: "సాథితో చాట్ చేయండి",
    chat_subtitle: "ప్రొఫైల్‌ను రూపొందించి అర్హతను తనిఖీ చేయడానికి ప్రశ్నలకు సమాధానం ఇవ్వండి.",
  }
};

// =========================================================================
// 2. APPLICATION STATE
// =========================================================================
class AppState {
  constructor() {
    this.question = null;
    this.skipped = new Set();
    this.focusScheme = null;
    this.reviewId = null;
    this.busy = false;
    this.promptRequest = 0;
    this.caseId = null;
    this.caseData = null;
    this.profile = null;
    this.evaluations = [];
    this.applications = {};
    this.activeApplicationId = null;
    this.selectedSchemeIds = new Set();
    this.activeView = 'landing';
    this.mode = 'citizen'; // 'citizen' or 'vle'
    this.language = 'en'; // 'en', 'hi', or 'te'
    this.audioRecorder = null;
    this.audioChunks = [];
    this.isRecording = false;
    this.recordingStartTime = null;
    this.recordingTimerId = null;
    this.currentAudioBlob = null;
    this.speechUtterance = null;
  }
}

const state = new AppState();

// =========================================================================
// 3. UI INITIALIZATION & EVENT BINDINGS
// =========================================================================
document.addEventListener('DOMContentLoaded', async () => {
  initUrlParams();
  bindNavigation();
  bindHeaderControls();
  bindLandingActions();
  bindChatControls();
  bindVoiceControls();
  bindProfileActions();
  bindSchemeActions();
  bindApplicationActions();
  bindDocumentActions();
  bindReadinessActions();
  bindHandoffActions();
  bindRecoveryActions();
  bindModals();
  applyLanguage(state.language);
  document.getElementById('chat-results').onclick = checkSchemes;
  await Promise.all([loadSchemesCatalog(), populateFieldsSelect()]);

  // If a case ID was passed or stored in localStorage, restore it
  const storedCaseId = state.caseId || localStorage.getItem('yojana_case_id');
  if (storedCaseId) {
    try {
      await loadCase(storedCaseId);
    } catch (e) {
      console.warn("Could not restore stored case:", e);
      localStorage.removeItem('yojana_case_id');
      state.caseId = null;
      updateCaseHeaderBadge();
    }
  } else {
    updateCaseHeaderBadge();
  }


});

function initUrlParams() {
  const urlParams = new URLSearchParams(window.location.search);
  const cid = urlParams.get('case_id');
  const lang = urlParams.get('lang');
  const mode = urlParams.get('mode');

  if (cid) state.caseId = cid;
  if (lang && ['en', 'hi', 'te'].includes(lang)) state.language = lang;
  if (mode && ['citizen', 'vle'].includes(mode)) state.mode = mode;

  const langSelect = document.getElementById('lang-select');
  if (langSelect) langSelect.value = state.language;

  applyMode(state.mode);
}

function updateUrlParams() {
  const url = new URL(window.location);
  if (state.caseId) url.searchParams.set('case_id', state.caseId);
  else url.searchParams.delete('case_id');
  url.searchParams.set('lang', state.language);
  url.searchParams.set('mode', state.mode);
  window.history.replaceState({}, '', url);
  const voiceLink = document.getElementById('voice-workspace-link');
  if (voiceLink) {
    const params = new URLSearchParams({ lang: state.language });
    if (state.caseId) params.set('case_id', state.caseId);
    voiceLink.href = `/voice?${params}`;
  }
}

// =========================================================================
// 4. NAVIGATION & VIEW SWITCHING
// =========================================================================
function bindNavigation() {
  const navTabs = [...document.querySelectorAll('.nav-tab')];
  const toggle = document.getElementById('nav-toggle');
  const sidebar = document.getElementById('workspace-sidebar');
  const backdrop = document.getElementById('nav-backdrop');
  const mobile = window.matchMedia('(max-width: 800px)');

  function setNavigationOpen(open, restoreFocus = false) {
    sidebar.classList.toggle('is-open', open);
    backdrop.hidden = !open;
    document.querySelector('.workspace-shell').inert = open;
    toggle.setAttribute('aria-expanded', String(open));
    if (open) sidebar.querySelector('[aria-selected="true"]')?.focus();
    else if (restoreFocus) toggle.focus();
  }

  toggle.addEventListener('click', () => setNavigationOpen(backdrop.hidden));
  backdrop.addEventListener('click', () => setNavigationOpen(false, true));
  mobile.addEventListener('change', () => setNavigationOpen(false));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !backdrop.hidden) setNavigationOpen(false, true);
  });

  function navigate(view) {
    const fromDrawer = !backdrop.hidden;
    setNavigationOpen(false);
    switchView(view);
    if (fromDrawer) document.getElementById('main-content').focus({ preventScroll: true });
  }

  navTabs.forEach((tab, index) => {
    tab.addEventListener('click', () => navigate(tab.dataset.view));
    tab.addEventListener('keydown', event => {
      const destinations = {
        ArrowUp: (index - 1 + navTabs.length) % navTabs.length,
        ArrowDown: (index + 1) % navTabs.length,
        Home: 0,
        End: navTabs.length - 1,
      };
      if (!(event.key in destinations)) return;
      event.preventDefault();
      navTabs[destinations[event.key]].focus();
    });
  });
  document.getElementById('brand-logo').addEventListener('click', () => navigate('landing'));
}

function switchView(viewName, ask = true) {
  state.activeView = viewName;

  document.querySelectorAll('.nav-tab').forEach(tab => {
    const isTarget = tab.getAttribute('data-view') === viewName;
    tab.classList.toggle('active', isTarget);
    tab.setAttribute('aria-selected', String(isTarget));
    tab.tabIndex = isTarget ? 0 : -1;
  });

  document.querySelectorAll('.view-panel').forEach(panel => {
    const isTarget = panel.id === `view-${viewName}`;
    panel.hidden = !isTarget;
    panel.classList.toggle('active', isTarget);
  });

  // Trigger view-specific refreshes
  if (viewName === 'chat' && state.caseId && ask) promptNextAgentQuestion();
  if (viewName === 'profile') renderProfileView();
  else if (viewName === 'schemes') renderSchemesView();
  else if (viewName === 'applications') renderApplicationsView();
  else if (viewName === 'documents') renderDocumentsView();
  else if (viewName === 'readiness') renderReadinessView();
  else if (viewName === 'handoff') renderHandoffView();
  else if (viewName === 'recovery') renderRecoveryView();

  window.scrollTo({ top: 0 });
}

// =========================================================================
// 5. LANGUAGE & LOCALIZATION
// =========================================================================
function applyLanguage(lang) {
  state.language = lang;
  const dict = I18N[lang] || I18N.en;
  document.getElementById('chat-results').textContent = words().results;
  if (state.question) renderAgentQuestionCard(state.question);
  else if (state.activeView === 'chat' && state.caseId) promptNextAgentQuestion();
  else if (state.reviewId && state.profile?.pending_confirmation) promptNextAgentQuestion();
  document.documentElement.lang = lang;

  document.querySelectorAll('[data-i18n]').forEach(el => {
    const key = el.getAttribute('data-i18n');
    if (dict[key]) el.textContent = dict[key];
  });

  document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
    const key = el.getAttribute('data-i18n-placeholder');
    if (dict[key]) el.placeholder = dict[key];
  });

  updateUrlParams();
}

function bindHeaderControls() {
  const langSelect = document.getElementById('lang-select');
  if (langSelect) {
    langSelect.addEventListener('change', (e) => {
      applyLanguage(e.target.value);
      showToast(`Language set to ${e.target.value.toUpperCase()}`, 'info');
    });
  }

  const modeBtn = document.getElementById('mode-toggle-btn');
  if (modeBtn) {
    modeBtn.addEventListener('click', () => {
      const newMode = state.mode === 'citizen' ? 'vle' : 'citizen';
      applyMode(newMode);
      showToast(newMode === 'vle' ? 'Switched to CSC/VLE Assisted Mode' : 'Switched to Citizen Mode', 'info');
    });
  }

  document.getElementById('btn-grant-operator')?.addEventListener('click', async () => {
    try {
      const result = await window.api.changeOperatorAccess(state.caseId, 'POST');
      showCaseKey(result.access_key, `Share this key and case ID ${state.caseId} with your chosen operator. It replaces any earlier operator key.`);
    } catch (err) {
      showToast(err.message, 'error');
    }
  });
  document.getElementById('btn-revoke-operator')?.addEventListener('click', async () => {
    try {
      await window.api.changeOperatorAccess(state.caseId, 'DELETE');
      showToast('Operator access revoked.', 'success');
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  const openModalBtn = document.getElementById('btn-open-case-modal');
  if (openModalBtn) openModalBtn.addEventListener('click', () => openModal('modal-open-case'));

  const newModalBtn = document.getElementById('btn-new-case-modal');
  if (newModalBtn) newModalBtn.addEventListener('click', () => openModal('modal-new-case'));

  const vleAuditBtn = document.getElementById('btn-view-audit-log');
  if (vleAuditBtn) vleAuditBtn.addEventListener('click', openAuditLogModal);

  const vleSyncBtn = document.getElementById('btn-refresh-state');
  if (vleSyncBtn) vleSyncBtn.addEventListener('click', async () => {
    if (state.caseId) {
      await refreshCaseState();
      showToast('Case updated', 'success');
    }
  });
}

function applyMode(mode) {
  state.mode = mode;
  const isVle = mode === 'vle';
  const vleBar = document.getElementById('vle-operator-bar');
  const modeLabel = document.getElementById('mode-label');

  if (vleBar) vleBar.style.display = isVle ? 'flex' : 'none';
  if (modeLabel) modeLabel.textContent = isVle ? 'Operator mode' : 'Citizen mode';
  document.getElementById('mode-toggle-btn')?.setAttribute('aria-pressed', String(isVle));

  document.body.classList.toggle('mode-vle-active', isVle);
  updateUrlParams();
}

function updateCaseHeaderBadge() {
  const badge = document.getElementById('case-status-badge');
  const badgeText = document.getElementById('case-badge-text');
  const badgeStage = document.getElementById('case-badge-stage');
  const vleCaseId = document.getElementById('vle-case-id');
  const vleStage = document.getElementById('vle-stage');
  const vleGaps = document.getElementById('vle-gaps-count');
  const vleApps = document.getElementById('vle-apps-count');
  for (const id of ['btn-grant-operator', 'btn-revoke-operator']) {
    const button = document.getElementById(id);
    if (button) button.hidden = !state.caseId || state.caseData?.access_role !== 'owner';
  }

  if (!state.caseId) {
    if (badge) badge.className = 'case-badge';
    if (badgeText) badgeText.textContent = 'No active case';
    if (badgeStage) badgeStage.textContent = '';
    if (vleCaseId) vleCaseId.textContent = 'None';
    return;
  }

  const shortId = state.caseId.replace(/^CASE-/, '').slice(0, 6);
  const stage = state.caseData ? state.caseData.stage : 'ACTIVE';
  if (badge) badge.className = 'case-badge active';
  if (badgeText) badgeText.textContent = `Case ${shortId}`;
  if (badgeStage) badgeStage.textContent = displayStatus(stage);
  if (vleCaseId) vleCaseId.textContent = state.caseId;
  if (vleStage) vleStage.textContent = stage;

  if (vleGaps && state.caseData) {
    vleGaps.textContent = (state.caseData.missing_information || []).length;
  }
  if (vleApps) {
    vleApps.textContent = Object.keys(state.applications || {}).length;
  }
}

// =========================================================================
// 6. CASE LIFECYCLE (CREATE / LOAD / REFRESH)
// =========================================================================
async function createNewCase(goal) {
  try {
    const res = await window.api.createCase(goal || 'Find schemes for me');
    state.caseId = res.case_id;
    state.caseData = res;
    localStorage.setItem('yojana_case_id', state.caseId);
    updateUrlParams();
    updateCaseHeaderBadge();
    closeModal('modal-new-case');
    
    // Clear chat and add welcome
    clearChatMessages();
    const request = schemeRequest(goal);
    state.focusScheme = request.id;
    const hasDetails = /\b(?:i am|i'm|i live|i earn|i own|my age|my daughter|my salary|my income|from|years? old|farmer|student|homemaker)\b/i.test(request.details);
    addChatMessage('agent', I18N[state.language].welcome_chat_msg);

    await refreshCaseState();
    switchView('chat', !hasDetails);
    if (hasDetails) await sendUserMessage(goal);
    showCaseKey(res.access_key, `Save this key and case ID ${res.case_id} to reopen the case on another browser.`);
  } catch (err) {
    showToast(`Failed to create case: ${err.message}`, 'error');
  }
}

function showCaseKey(key, instructions) {
  document.getElementById('case-key-value').value = key;
  document.getElementById('case-key-instructions').textContent = instructions;
  openModal('modal-case-key');
}

async function loadCase(caseId, key) {
  if (!caseId) return;
  try {
    if (key) await window.api.openCaseSession(caseId, key);
    const caseData = await window.api.getCase(caseId);
    if (state.caseId !== caseId) {
      clearChatMessages();
    }
    state.caseId = caseId;
    state.caseData = caseData;
    localStorage.setItem('yojana_case_id', caseId);
    updateUrlParams();
    updateCaseHeaderBadge();
    closeModal('modal-open-case');
    document.getElementById('open-case-key').value = '';
    showToast(`Loaded Case #${caseId.slice(0, 8)}`, 'success');

    await refreshCaseState();
    state.focusScheme = (sessionStorage.getItem('yojana_focus_' + caseId) ?? matchScheme(caseData.goal)) || null;
    switchView(state.mode === 'vle' ? 'profile' : 'chat');
  } catch (err) {
    showToast(`Could not load case '${caseId}': ${err.message}`, 'error');
    throw err;
  }
}

async function refreshCaseState() {
  if (!state.caseId) return;
  try {
    const current = state.caseId;
    const [caseData, profileData, schemesData, appsData] = await Promise.all([
      window.api.getCase(state.caseId),
      window.api.getProfile(state.caseId),
      window.api.getCaseSchemes(state.caseId).catch(() => ({ schemes: [] })),
      window.api.getApplications(state.caseId).catch(() => ({ applications: [] })),
    ]);

    if (state.caseId !== current) return;
    state.caseData = caseData;
    state.profile = profileData;
    state.reviewId = profileData.pending_confirmation?.confirmation_id || null;
    state.evaluations = schemesData.schemes || [];
    for (const sid of state.selectedSchemeIds) {
      if (!state.evaluations.some(s => s.scheme_id === sid && s.selectable)) state.selectedSchemeIds.delete(sid);
    }
    
    // Rebuild applications map
    state.applications = {};
    if (appsData.applications) {
      appsData.applications.forEach(app => {
        state.applications[app.application_id] = app;
      });
    }
    const activeId = caseData.active_application_id;
    state.activeApplicationId = state.applications[activeId] ? activeId : Object.keys(state.applications)[0] || null;

    updateCaseHeaderBadge();
    updatePendingConfirmationBanner();
    populateApplicationSelectors();

    // Re-render current active view
    if (state.activeView === 'profile') renderProfileView();
    else if (state.activeView === 'schemes') renderSchemesView();
    else if (state.activeView === 'applications') renderApplicationsView();
    else if (state.activeView === 'documents') renderDocumentsView();
    else if (state.activeView === 'readiness') renderReadinessView();
    else if (state.activeView === 'handoff') renderHandoffView();
    else if (state.activeView === 'recovery') renderRecoveryView();

  } catch (err) {
    console.error("Error refreshing case state:", err);
  }
}

// =========================================================================
// 7. LANDING PAGE ACTIONS
// =========================================================================
function bindLandingActions() {
  document.getElementById('btn-landing-start').addEventListener('click', () => openModal('modal-new-case'));
  document.getElementById('btn-landing-resume').addEventListener('click', () => openModal('modal-open-case'));
  document.getElementById('btn-home-chat').addEventListener('click', () => {
    if (state.caseId) switchView('chat');
    else openModal('modal-new-case');
  });
  document.getElementById('btn-home-schemes').addEventListener('click', () => switchView('schemes'));
  document.getElementById('btn-landing-vle').addEventListener('click', () => {
    applyMode('vle');
    if (state.caseId) switchView('profile');
    else openModal('modal-open-case');
  });
}

// =========================================================================
// 8. CHAT & CONVERSATIONAL WORKSPACE
// =========================================================================
function bindChatControls() {
  const form = document.getElementById('chat-form');
  const textarea = document.getElementById('chat-text-input');

  if (form && textarea) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const text = textarea.value.trim();
      if (!text || state.busy || state.isRecording) return;

      if (!state.caseId) {
        showToast("Please start or open a case first.", "warning");
        openModal('modal-new-case');
        return;
      }

      textarea.value = '';
      await sendUserMessage(text);
    });

    textarea.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        form.dispatchEvent(new Event('submit'));
      }
    });
  }
}

const chatLabels = {
  en: {check: 'Does this look right?', save: 'Yes, save', discard: 'Discard', edit: 'Change', saved: 'Saved', skip: 'Skip for now', listen: 'Listen', yes: 'Yes', no: 'No', results: 'Check schemes', help: 'You can type a correction before saving.'},
  hi: {check: 'क्या यह सही है?', save: 'हाँ, सेव करें', discard: 'हटाएँ', edit: 'बदलें', saved: 'सेव हो गया', skip: 'अभी छोड़ें', listen: 'सुनें', yes: 'हाँ', no: 'नहीं', results: 'योजनाएँ देखें', help: 'सेव करने से पहले आप जवाब बदल सकते हैं।'},
  te: {check: 'ఈ వివరాలు సరైనవేనా?', save: 'అవును, సేవ్ చేయి', discard: 'తీసివేయి', edit: 'మార్చు', saved: 'సేవ్ అయింది', skip: 'ఇప్పుడు దాటవేయి', listen: 'వినండి', yes: 'అవును', no: 'కాదు', results: 'పథకాలు చూడండి', help: 'సేవ్ చేసే ముందు మీ జవాబును మార్చవచ్చు.'}
};
const interviewWords = {
  State: ['राज्य', 'రాష్ట్రం'], Age: ['उम्र', 'వయసు'], Work: ['काम', 'పని'], Gender: ['लिंग', 'లింగం'],
  'Yearly family income': ['परिवार की सालाना आय', 'కుటుంబ వార్షిక ఆదాయం'],
  'Girl’s age': ['बच्ची की उम्र', 'బాలిక వయసు'], 'Relationship to the girl': ['बच्ची से रिश्ता', 'బాలికతో సంబంధం'],
  'Existing Sukanya accounts': ['पहले से खुले सुकन्या खाते', 'ఇప్పటికే ఉన్న సుకన్య ఖాతాలు'],
  'Owns farmland': ['अपनी खेती की ज़मीन', 'సొంత సాగు భూమి'], 'Land area': ['ज़मीन का क्षेत्रफल', 'భూమి విస్తీర్ణం'],
  'Farmer ID': ['किसान आईडी', 'రైతు ఐడీ'], 'Farming role': ['खेती से संबंध', 'వ్యవసాయంలో పాత్ర'],
  'Under one year': ['एक साल से कम', 'ఏడాది లోపు'], None: ['एक भी नहीं', 'ఏవీ లేవు'],
  'Telangana': ['तेलंगाना', 'తెలంగాణ'], 'Andhra Pradesh': ['आंध्र प्रदेश', 'ఆంధ్రప్రదేశ్'],
  'Daily Wage Worker': ['दिहाड़ी मज़दूर','రోజువారీ కూలీ'], Farmer: ['किसान','రైతు'],
  Student: ['विद्यार्थी','విద్యార్థి'], Weaver: ['बुनकर','చేనేత కార్మికులు'],
  Unemployed: ['बेरोज़गार','నిరుద్యోగి'], Homemaker: ['घर संभालता हूँ / संभालती हूँ','ఇంటి పని చేస్తాను'],
  Female: ['महिला','మహిళ'], Male: ['पुरुष','పురుషుడు'], Transgender: ['ट्रांसजेंडर','ట్రాన్స్‌జెండర్'],
  Other: ['अन्य','ఇతర'], Parent: ['माता या पिता', 'తల్లి లేదా తండ్రి'], 'Legal guardian': ['कानूनी अभिभावक','చట్టపరమైన సంరక్షకులు'],
  Neither: ['दोनों में से कोई नहीं', 'రెండూ కాదు'], mother: ['माँ','తల్లి'], father: ['पिता','తండ్రి'],
  'Back to review': ['जवाब फिर से देखें','జవాబులు చూడండి'], 'General questions': ['आम सवाल','సాధారణ ప్రశ్నలు'],
  'Back to general questions': ['आम सवालों पर लौटें','సాధారణ ప్రశ్నలకు తిరిగి వెళ్లండి'],
  'Answer skipped questions': ['छोड़े हुए सवालों के जवाब दें','దాటవేసిన ప్రశ్నలకు జవాబివ్వండి'],
  'Is this amount for one month or one year?': ['यह रकम एक महीने की है या एक साल की?', 'ఈ మొత్తం నెలకా లేదా సంవత్సరానికా?'],
  'Choose an amount or tell me in your own words.': ['रकम चुनें या अपने शब्दों में बताएँ।', 'మొత్తాన్ని ఎంచుకోండి లేదా మీ మాటల్లో చెప్పండి.'],
  'For example, Telangana, TS or Andhra Pradesh.': ['जैसे तेलंगाना, TS या आंध्र प्रदेश।','ఉదాహరణకు తెలంగాణ, TS లేదా ఆంధ్రప్రదేశ్.'],
  'You can say 35 or thirty-five.': ['आप 35 या ३५ लिख सकते हैं।','మీరు 35 లేదా ౩౫ అని చెప్పవచ్చు.'],
  'Choose an option or tell me in your own words.': ['एक विकल्प चुनें या अपने शब्दों में बताएँ।','ఒకటి ఎంచుకోండి లేదా మీ మాటల్లో చెప్పండి.'],
  'If there are no accounts yet, say none.': ['कोई खाता नहीं है तो 0 चुनें।','ఖాతాలు లేకపోతే 0 అని చెప్పండి.'],
  'You can say six years or eight months.': ['आप साल या महीने बता सकते हैं।','సంవత్సరాల్లో లేదా నెలల్లో చెప్పవచ్చు.'],
};
function interviewText(text) {
  if (state.language === 'en') return text;
  const ix = state.language === 'hi' ? 0 : 1;
  if (interviewWords[text]?.[ix]) return interviewWords[text][ix];
  return text.replace(/ a month$/, [' प्रति माह', ' నెలకు'][ix]).replace(/ a year$/, [' प्रति वर्ष', ' సంవత్సరానికి'][ix]);
}

function words() { return chatLabels[state.language] || chatLabels.en; }
function fieldMeta(key) { return cachedProfileFields.find(f => f.name === key); }
function fieldName(key) { return interviewText(fieldMeta(key)?.label || displayStatus(key)); }
function factValue(key, value) {
  if (value == null) return '';
  if (key === 'girl_child_age' && value === 0) return interviewText('Under one year');
  if (typeof value === 'boolean') return value ? words().yes : words().no;
  if (key === 'registration_days_after_lmp') return value + (Number(value) === 1 ? ' day' : ' days');
  if (key.endsWith('income_inr')) return '₹' + Number(value).toLocaleString('en-IN');
  if (['land_acres', 'land_holding_acres'].includes(key)) return value + (Number(value) === 1 ? ' acre' : ' acres');
  if (key.endsWith('_date') && /^\d{4}-\d{2}-\d{2}$/.test(value)) {
    return new Date(value + 'T00:00:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });
  }
  const label = Object.entries(fieldMeta(key)?.choices || {}).find(([, v]) => v === value)?.[0];
  return interviewText(label || String(value).replaceAll('_', ' '));
}

function answerContext() {
  return {answer_field: state.question?.field || null, review_id: state.reviewId || null};
}
function interviewContext() {
  return {scheme_id: state.focusScheme, skipped: [...state.skipped]};
}
function endPrompt() {
  state.question = null;
  document.querySelectorAll('#chat-messages .agent-question-card, #chat-messages .chat-inline-confirm-card, .chat-next').forEach(el => el.remove());
}
function setChatBusy(busy) {
  state.busy = busy;
  document.querySelectorAll('#chat-messages button, #btn-voice-mic, #btn-chat-send, #chat-results, #btn-send-transcript').forEach(btn => { btn.disabled = busy; });
}

function rememberQuestion() {
  const card = document.querySelector('#chat-messages .agent-question-card');
  if (!card) return;
  const question = card.querySelector('.agent-question-text').textContent;
  card.className = 'past-question';
  card.textContent = question;
}

function showClarification(res, previous) {
  const field = res.ambiguous_fields?.[0];
  const options = res.clarification_options || [];
  const meta = fieldMeta(field);
  if (!meta || (!options.length && previous?.field === field && !res.confirmation_required)) return false;
  const labels = options.length ? options : meta.kind === 'boolean' ? ['Yes','No'] : Object.keys(meta.choices || {});
  const period = options.length === 2 && options[0].endsWith(' a month');
  const question = period ? 'Is this amount for one month or one year?' : meta.question;
  const hint = options.length ? 'Choose an amount or tell me in your own words.' : res.message || res.response_text;
  renderAgentQuestionCard({field, question, hint, period, clarification: true,
    quick_replies: labels.map(text => ({text, label: text}))});
  return true;
}

function periodReply(reply) {
  if (!state.question?.period) return null;
  const prefix = /^(?:it is|it's|that's|that is|i meant) /;
  const unit = reply.trim().toLowerCase().replace(/[.!।]+$/, '').replace(prefix, '');
  if (/^(?:(?:per |a |every )?month(?:ly)?|हर महीने|महीने का|నెలకు)$/.test(unit)) return state.question.quick_replies[0].text;
  if (/^(?:(?:per |a |every )?year(?:ly)?|सालाना|साल का|సంవత్సరానికి)$/.test(unit)) return state.question.quick_replies[1].text;
  return null;
}

async function sendUserMessage(text, context = answerContext()) {
  if (state.busy || state.isRecording) return;
  const caseId = state.caseId;
  document.getElementById('transcript-bar').style.display = 'none';
  let message = text;
  const {id, details} = schemeRequest(text);
  if (id && !state.reviewId) {
    state.focusScheme = id;
    state.skipped.clear();
    sessionStorage.setItem('yojana_focus_' + caseId, id);
    if (!details || /^(?:please|help|ts|yojana|scheme|eligibility|apply)$/i.test(details)) {
      addChatMessage('user', text);
      return promptNextAgentQuestion();
    }
    message = details;
  }
  const reply = text.trim().toLowerCase().replace(/[.!।]+$/, '');
  if (!state.reviewId && ['show schemes','check eligibility','check schemes','what schemes can i get','which schemes can i get'].includes(reply.replace(/\?$/, ''))) {
    return checkSchemes();
  }
  if (state.question && ['skip','not sure','i don’t know',"i don't know",'i dont know','idk','पता नहीं','తెలియదు'].includes(reply)) {
    return skipQuestion();
  }
  message = periodReply(reply) || message;
  state.promptRequest++;
  setChatBusy(true);
  addChatMessage('user', text);
  showChatLoading();
  try {
    const res = await window.api.sendMessage(caseId, message, context);
    if (caseId !== state.caseId) return;
    hideChatLoading();
    const previous = state.question;
    rememberQuestion();
    endPrompt();
    await refreshCaseState();
    if (showClarification(res, previous)) return;
    if (res.status === 'UNCHANGED') addChatMessage('agent', res.message);
    if (!previous && !res.confirmation_required && state.profile?.pending_confirmation) {
      const pending = state.profile.pending_confirmation;
      return renderChatConfirmationCard(pending.changes, pending.confirmation_id, state.profile.version,
        'I couldn’t change that answer. Tap ' + words().edit + ' next to the detail you want to fix.');
    }
    if (res.confirmation_required && res.changes.length) {
      if (previous?.clarification && !res.changes.some(c => c.field === previous.field)) {
        return renderAgentQuestionCard(previous);
      }
      const feedback = res.message !== 'Message processed.' ? res.message : '';
      renderChatConfirmationCard(res.changes, res.confirmation_id, res.profile_version, feedback);
    } else if (previous && res.status !== 'UNCHANGED') {
      renderAgentQuestionCard({...previous, hint: res.message || previous.hint});
    } else {
      if (!previous && res.message && res.status !== 'UNCHANGED') addChatMessage('agent', res.message);
      await promptNextAgentQuestion();
    }
  } catch (err) {
    if (caseId !== state.caseId) return;
    hideChatLoading();
    document.getElementById('chat-text-input').value = text;
    showToast(err.message, 'error');
    if (err.status === 409) {
      await refreshCaseState();
      await promptNextAgentQuestion();
    }
  } finally {
    setChatBusy(false);
  }
}

async function skipQuestion() {
  if (!state.question || state.busy) return;
  if (!state.reviewId) state.skipped.add(state.question.field);
  endPrompt();
  await promptNextAgentQuestion();
}

function clearChatMessages() {
  state.skipped.clear();
  state.selectedSchemeIds.clear();
  document.getElementById('new-case-goal').value = '';
  state.focusScheme = null;
  state.reviewId = null;
  state.question = null;
  state.profile = null;
  state.promptRequest++;
  document.getElementById('chat-text-input').value = '';
  document.getElementById('transcript-bar').style.display = 'none';
  document.getElementById('chat-messages').replaceChildren();
}

function addChatMessage(sender, text) {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  const msgDiv = document.createElement('div');
  msgDiv.className = `chat-message ${sender === 'user' ? 'user-msg' : 'agent-msg'}`;

  const avatar = document.createElement('div');
  avatar.className = 'msg-avatar';
  avatar.textContent = sender === 'user' ? (state.mode === 'vle' ? 'OP' : 'ME') : 'YS';

  const content = document.createElement('div');
  content.className = 'msg-content';

  const senderRow = document.createElement('div');
  senderRow.className = 'msg-sender-row';

  const senderLabel = document.createElement('div');
  senderLabel.className = 'msg-sender';
  senderLabel.textContent = sender === 'user' ? (state.mode === 'vle' ? 'CSC Operator' : 'Citizen') : 'Saathi';
  senderRow.appendChild(senderLabel);

  if (sender === 'agent') {
    const listenBtn = document.createElement('button');
    listenBtn.className = 'btn-msg-listen';
    listenBtn.title = 'Listen to this message';
    listenBtn.textContent = 'Listen';
    listenBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      speakResponseText(text);
    });
    senderRow.appendChild(listenBtn);
  }

  const msgText = document.createElement('div');
  msgText.className = 'msg-text';
  msgText.textContent = text;

  content.appendChild(senderRow);
  content.appendChild(msgText);
  msgDiv.appendChild(avatar);
  msgDiv.appendChild(content);

  container.appendChild(msgDiv);
  container.scrollTop = container.scrollHeight;
}

function showChatLoading() {
  const container = document.getElementById('chat-messages');
  if (!container) return;
  const loading = document.createElement('div');
  loading.id = 'chat-loading-indicator';
  loading.className = 'chat-message agent-msg loading';
  loading.innerHTML = `
    <div class="msg-avatar">YS</div>
    <div class="msg-content">
      <div class="loading-dots">
        <span></span><span></span><span></span>
      </div>
    </div>
  `;
  container.appendChild(loading);
  container.scrollTop = container.scrollHeight;
}

function hideChatLoading() {
  const el = document.getElementById('chat-loading-indicator');
  if (el) el.remove();
}

function changeRow(c, editable = false) {
  const old = c.previous == null ? '' : `<span class="old-val">${escapeHtml(factValue(c.field,c.previous))} → </span>`;
  return `<div class="change-diff-row">
    <div><div class="field-name">${escapeHtml(fieldName(c.field))}</div>
    ${old}<span class="new-val">${escapeHtml(factValue(c.field,c.proposed))}</span></div>
    ${editable ? `<button class="btn btn-ghost btn-sm revise" data-key="${escapeHtml(c.field)}">${words().edit}</button>` : ''}
  </div>`;
}

function renderChatConfirmationCard(changes, confirmationId, version, feedback = '') {
  endPrompt();
  state.reviewId = confirmationId;
  const caseId = state.caseId;
  const container = document.getElementById('chat-messages');
  const card = document.createElement('div');
  card.className = 'chat-inline-confirm-card';
  card.innerHTML = `
    <div class="agent-question-header"><h3>${words().check}</h3>
      <button class="btn-question-listen">${words().listen}</button>
    </div>
    <p class="answer-hint">${escapeHtml(feedback || words().help)}</p>
    <div class="confirm-card-body">${changes.map(c => changeRow(c, true)).join('')}</div>
    <div class="confirm-card-actions">
      <button class="btn btn-success btn-chat-confirm">${words().save}</button>
      <button class="btn btn-secondary btn-chat-reject">${words().discard}</button>
    </div>`;
  card.querySelector('.btn-question-listen').onclick = () => speakResponseText(
    changes.map(c => fieldName(c.field) + ', ' + factValue(c.field,c.proposed)).join('. ') + '. ' + words().check
  );
  card.querySelectorAll('.revise').forEach(btn => {
    btn.onclick = () => {
      const meta = fieldMeta(btn.dataset.key);
      if (!meta) return;
      const labels = meta.kind === 'boolean' ? ['Yes','No'] : Object.keys(meta.choices);
      renderAgentQuestionCard({field: meta.name, question: meta.question,
        quick_replies: labels.map(label => ({label, text: label}))});
      document.getElementById('chat-text-input').focus();
    };
  });
  async function review(decision) {
    if (state.busy) return;
    setChatBusy(true);
    try {
      const res = await window.api.reviewProfile(caseId, decision, confirmationId, version, interviewContext());
      if (caseId !== state.caseId) return;
      state.reviewId = null;
      document.getElementById('transcript-bar').style.display = 'none';
      endPrompt();
      await refreshCaseState();
      if (decision === 'confirm') {
        const summary = changes.map(c => fieldName(c.field) + ' · ' + factValue(c.field,c.proposed)).join('\n');
        addChatMessage('agent', words().saved + '\n' + summary);
        if (res.agent_message) addChatMessage('agent', res.agent_message);
        if (res.agent_question?.has_question) return renderAgentQuestionCard(res.agent_question);
      } else {
        addChatMessage('agent', 'Discarded. Your saved details are unchanged.');
      }
      await promptNextAgentQuestion();
    } catch (err) {
      showToast(err.message, 'error');
      if (err.status === 409) {
        await refreshCaseState();
        await promptNextAgentQuestion();
      }
    } finally {
      setChatBusy(false);
    }
  }
  card.querySelector('.btn-chat-confirm').onclick = () => review('confirm');
  card.querySelector('.btn-chat-reject').onclick = () => review('reject');
  container.appendChild(card);
  scrollToPrompt(card);
}

function scrollToPrompt(card) {
  const log = card.parentElement;
  log.style.setProperty('--prompt-height', (card.offsetHeight + 26) + 'px');
  log.scrollTop += card.getBoundingClientRect().top - log.getBoundingClientRect().top - 12;
}

async function promptNextAgentQuestion() {
  if (!state.caseId) return;
  if (state.focusScheme) sessionStorage.setItem('yojana_focus_' + state.caseId, state.focusScheme);
  const request = ++state.promptRequest;
  const pending = state.profile?.pending_confirmation;
  if (pending) return renderChatConfirmationCard(pending.changes, pending.confirmation_id, state.profile.version);
  state.reviewId = null;
  try {
    const data = await window.api.getNextAgentQuestion(state.caseId, state.focusScheme, [...state.skipped]);
    if (request !== state.promptRequest || state.reviewId) return;
    if (data.has_question) return renderAgentQuestionCard(data);
    endPrompt();
    const next = document.createElement('div');
    next.className = 'chat-next';
    next.innerHTML = `<button class="btn btn-primary">${words().results}</button>`;
    next.firstChild.onclick = checkSchemes;
    const focus = allSchemesCatalog.find(s => s.scheme_id === state.focusScheme);
    if (focus) {
      const title = document.createElement('strong');
      title.textContent = focus['title_' + state.language] || focus.title_en;
      next.prepend(title);
      const back = document.createElement('button');
      back.className = 'btn btn-ghost leave-scheme';
      back.textContent = interviewText('Back to general questions');
      back.onclick = leaveScheme;
      next.appendChild(back);
    }
    if (state.skipped.size) {
      const retry = document.createElement('button');
      retry.className = 'btn btn-ghost';
      retry.textContent = interviewText('Answer skipped questions');
      retry.onclick = () => { state.skipped.clear(); endPrompt(); promptNextAgentQuestion(); };
      next.appendChild(retry);
    }
    document.getElementById('chat-messages').appendChild(next);
    scrollToPrompt(next);
  } catch (err) {
    showToast('Could not load the question. Reopen chat to try again.', 'warning');
  }
}

function renderAgentQuestionCard(data) {
  endPrompt();
  state.question = data;
  const meta = fieldMeta(data.field);
  const question = data.period ? interviewText(data.question) : state.language === 'en' ? data.question : meta?.translations?.[state.language] || data.question;
  const card = document.createElement('div');
  card.className = 'agent-question-card';
  const focus = allSchemesCatalog.find(s => s.scheme_id === state.focusScheme);
  const context = focus ? (focus['title_' + state.language] || focus.title_en) :
    data.scheme_context?.startsWith('Prerequisite') ? data.scheme_context : '';
  card.innerHTML = `
    <div class="agent-question-header">
      <span class="agent-question-context">${escapeHtml(context || 'Saathi')}</span>
      <button class="btn-question-listen">${words().listen}</button>
    </div>
    <div class="agent-question-text">${escapeHtml(question)}</div>
    ${data.hint ? `<p class="answer-hint">${escapeHtml(interviewText(data.hint))}</p>` : ''}
    <div class="agent-quick-replies"></div>
    <button class="btn btn-ghost btn-sm skip-question">${words().skip}</button>`;
  card.querySelector('.btn-question-listen').onclick = () => speakResponseText(question);
  const skip = card.querySelector('.skip-question');
  skip.onclick = skipQuestion;
  if (state.reviewId) skip.textContent = interviewText('Back to review');
  else if (state.focusScheme) {
    const back = document.createElement('button');
    back.className = 'btn btn-ghost btn-sm leave-scheme';
    back.textContent = interviewText('General questions');
    back.onclick = leaveScheme;
    card.appendChild(back);
  }
  for (const reply of data.quick_replies || []) {
    const btn = document.createElement('button');
    btn.className = 'btn-quick-reply';
    btn.textContent = reply.label === 'Yes' ? words().yes : reply.label === 'No' ? words().no : interviewText(reply.label);
    btn.onclick = () => sendUserMessage(reply.text);
    card.querySelector('.agent-quick-replies').appendChild(btn);
  }
  document.getElementById('chat-messages').appendChild(card);
  scrollToPrompt(card);
}

async function checkSchemes() {
  if (!state.caseId) return openModal('modal-new-case');
  if (state.profile?.pending_confirmation) {
    switchView('chat');
    showToast(words().check, 'info');
    return;
  }
  const caseId = state.caseId;
  setChatBusy(true);
  try {
    await window.api.evaluateSchemes(caseId);
    if (caseId !== state.caseId) return;
    await refreshCaseState();
    switchView('schemes');
  } catch (err) {
    showToast(err.message, 'warning');
  } finally {
    setChatBusy(false);
  }
}

// =========================================================================
// 9. PHASE 8 MULTILINGUAL VOICE INTEGRATION & BROWSER TTS
// =========================================================================
function bindVoiceControls() {
  const micBtn = document.getElementById('btn-voice-mic');
  const transcriptBar = document.getElementById('transcript-bar');
  const transcriptInput = document.getElementById('transcript-edit-input');
  const sendTranscriptBtn = document.getElementById('btn-send-transcript');
  const discardTranscriptBtn = document.getElementById('btn-discard-transcript');
  const replayTtsBtn = document.getElementById('btn-replay-tts');
  const muteTtsBtn = document.getElementById('btn-mute-tts');

  if (micBtn) {
    micBtn.addEventListener('click', async () => {
      if (!state.caseId) {
        showToast("Please start or open a case before using voice.", "warning");
        openModal('modal-new-case');
        return;
      }

      if (state.isRecording) {
        stopVoiceRecording();
      } else {
        await startVoiceRecording();
      }
    });
  }

  if (sendTranscriptBtn && transcriptInput) {
    sendTranscriptBtn.addEventListener('click', async () => {
      const text = transcriptInput.value.trim();
      if (!text || state.busy || state.isRecording) return;
      transcriptBar.style.display = 'none';
      await sendUserMessage(text, state.transcriptContext);
    });
  }

  if (discardTranscriptBtn) {
    discardTranscriptBtn.addEventListener('click', () => {
      if (transcriptBar) transcriptBar.style.display = 'none';
      state.currentAudioBlob = null;
      updateVoiceStateLabel('Record a voice message');
    });
  }

  if (replayTtsBtn) {
    replayTtsBtn.addEventListener('click', () => {
      if (state.lastSpokenText) speakResponseText(state.lastSpokenText);
    });
  }

  if (muteTtsBtn) {
    muteTtsBtn.addEventListener('click', () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      muteTtsBtn.style.display = 'none';
    });
  }
}

async function startVoiceRecording() {
  try {
    const recordingCase = state.caseId;
    const context = answerContext();
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    state.audioChunks = [];
    try {
      state.audioRecorder = new MediaRecorder(stream);
    } catch (error) {
      stream.getTracks().forEach(track => track.stop());
      throw error;
    }

    state.audioRecorder.ondataavailable = (event) => {
      if (event.data.size > 0) state.audioChunks.push(event.data);
    };

    state.audioRecorder.onstop = async () => {
      const audioBlob = new Blob(state.audioChunks, { type: state.audioRecorder.mimeType || 'audio/webm' });
      state.currentAudioBlob = audioBlob;
      stream.getTracks().forEach(t => t.stop());
      if (recordingCase === state.caseId) await processVoiceUpload(audioBlob, context);
    };

    state.audioRecorder.start(250);
    state.isRecording = true;
    state.recordingStartTime = Date.now();

    const micBtn = document.getElementById('btn-voice-mic');
    if (micBtn) {
      micBtn.classList.add('recording');
      micBtn.setAttribute('aria-label', 'Stop voice recording');
      document.getElementById('voice-button-label').textContent = 'Stop';
    }
    updateVoiceStateLabel('Recording... Speak now');

    const timer = document.getElementById('voice-timer');
    if (timer) {
      timer.style.display = 'inline-block';
      state.recordingTimerId = setInterval(() => {
        const sec = Math.floor((Date.now() - state.recordingStartTime) / 1000);
        const mm = String(Math.floor(sec / 60)).padStart(2, '0');
        const ss = String(sec % 60).padStart(2, '0');
        timer.textContent = `${mm}:${ss}`;
      }, 500);
    }

  } catch (err) {
    console.error("Microphone access failed:", err);
    showToast("Microphone access was denied or is unavailable. Please use the text input below.", "warning");
    updateVoiceStateLabel('Voice unavailable — use text');
  }
}

function stopVoiceRecording() {
  if (state.audioRecorder && state.isRecording) {
    state.audioRecorder.stop();
    state.isRecording = false;

    const micBtn = document.getElementById('btn-voice-mic');
    if (micBtn) {
      micBtn.classList.remove('recording');
      micBtn.setAttribute('aria-label', 'Start voice recording');
      document.getElementById('voice-button-label').textContent = 'Record';
    }

    clearInterval(state.recordingTimerId);
    const timer = document.getElementById('voice-timer');
    if (timer) timer.style.display = 'none';

    updateVoiceStateLabel('Transcribing audio...');
  }
}

async function processVoiceUpload(audioBlob, context) {
  const caseId = state.caseId;
  state.transcriptContext = context;
  setChatBusy(true);
  try {
    showChatLoading();
    const res = await window.api.uploadVoice(caseId, audioBlob, state.language, null, context);
    if (caseId !== state.caseId) return;
    hideChatLoading();

    // Show transcript preview bar so user can review or edit
    const transcriptBar = document.getElementById('transcript-bar');
    const transcriptInput = document.getElementById('transcript-edit-input');
    if (transcriptBar && transcriptInput) {
      transcriptBar.style.display = res.transcript ? 'flex' : 'none';
      transcriptInput.value = res.transcript || '';
    }

    if (!res.transcript) {
      showToast(res.response_text, 'warning');
      updateVoiceStateLabel('Try again or type your answer');
      return;
    }
    const spoken = schemeRequest(res.transcript);
    if (!state.reviewId && spoken.id) {
      state.focusScheme = spoken.id;
      state.skipped.clear();
      sessionStorage.setItem('yojana_focus_' + caseId, spoken.id);
    }
    if (!res.confirmation_required && (periodReply(res.transcript) || spoken.id)) {
      setChatBusy(false);
      updateVoiceStateLabel('Record a voice message');
      return sendUserMessage(res.transcript, context);
    }
    const previous = state.question;
    rememberQuestion();
    endPrompt();
    addChatMessage('user', `Voice: "${res.transcript}"`);

    const agentReply = res.response_text || (res.voice_response ? res.voice_response.speakable_text : (res.message || "Voice turn processed."));
    addChatMessage('agent', agentReply);
    await refreshCaseState();

    state.transcriptContext = {...context, review_id: res.confirmation_id};
    if (showClarification(res, previous)) {
      updateVoiceStateLabel('Record a voice message');
      speakResponseText(document.querySelector('.agent-question-text').textContent);
      return;
    }
    if (res.confirmation_required && res.changes && res.changes.length > 0) {
      renderChatConfirmationCard(res.changes, res.confirmation_id, res.profile_version);
    } else if (previous && res.status !== 'UNCHANGED') {
      renderAgentQuestionCard({...previous, hint: res.response_text || previous.hint});
    } else {
      await promptNextAgentQuestion();
    }

    updateVoiceStateLabel('Record a voice message');
    // Browser SpeechSynthesis playback
    speakResponseText(agentReply);

  } catch (err) {
    hideChatLoading();
    updateVoiceStateLabel('Record a voice message');
    showToast(`Voice transcription failed: ${err.message}. You can continue by typing.`, "warning");
    addChatMessage('agent', "I couldn’t hear that. Try typing or tap a choice.");
  } finally {
    setChatBusy(false);
  }
}

function updateVoiceStateLabel(text) {
  const label = document.getElementById('voice-state-label');
  if (label) label.textContent = text;
}

function speakResponseText(text) {
  if (!('speechSynthesis' in window)) return;
  state.lastSpokenText = text;

  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    
    // Select voice matching language
    const voices = window.speechSynthesis.getVoices();
    const langCode = state.language === 'hi' ? 'hi-IN' : (state.language === 'te' ? 'te-IN' : 'en-IN');
    const matchingVoice = voices.find(v => v.lang === langCode || v.lang.startsWith(state.language));
    if (matchingVoice) utterance.voice = matchingVoice;
    utterance.lang = langCode;
    utterance.rate = 1.0;

    const replayBtn = document.getElementById('btn-replay-tts');
    const muteBtn = document.getElementById('btn-mute-tts');

    utterance.onstart = () => {
      if (muteBtn) muteBtn.style.display = 'inline-block';
      if (replayBtn) replayBtn.style.display = 'inline-block';
    };

    utterance.onend = () => {
      if (muteBtn) muteBtn.style.display = 'none';
    };

    utterance.onerror = () => {
      if (muteBtn) muteBtn.style.display = 'none';
    };

    window.speechSynthesis.speak(utterance);
  } catch (e) {
    console.warn("SpeechSynthesis error:", e);
  }
}

// =========================================================================
// 10. CITIZEN PROFILE & MANUAL EDIT
// =========================================================================
function bindProfileActions() {
  const btnManualEdit = document.getElementById('btn-open-manual-edit');
  if (btnManualEdit) btnManualEdit.addEventListener('click', openManualEditModal);

  const btnConfirm = document.getElementById('btn-confirm-profile');
  if (btnConfirm) {
    btnConfirm.addEventListener('click', async () => {
      try {
        const proposal = state.profile?.pending_confirmation;
        if (!proposal) return;
        const res = await window.api.reviewProfile(state.caseId, 'confirm', proposal.confirmation_id, state.profile.version);
        showToast("Profile changes confirmed.", "success");
        await refreshCaseState();
        if (res.agent_message) addChatMessage('agent', res.agent_message);
        if (res.agent_question) renderAgentQuestionCard(res.agent_question);
      } catch (err) {
        showToast(`Confirmation failed: ${err.message}`, "error");
      }
    });
  }

  const btnReject = document.getElementById('btn-reject-profile');
  if (btnReject) {
    btnReject.addEventListener('click', async () => {
      try {
        const proposal = state.profile?.pending_confirmation;
        if (!proposal) return;
        const res = await window.api.reviewProfile(state.caseId, 'reject', proposal.confirmation_id, state.profile.version);
        showToast("Proposed changes rejected. Confirmed profile remains unchanged.", "info");
        let rejectMsg = res.message || "Proposed changes rejected. Confirmed profile unchanged.";
        addChatMessage('agent', rejectMsg);
        await refreshCaseState();
      } catch (err) {
        showToast(`Rejection failed: ${err.message}`, "error");
      }
    });
  }

  const nlForm = document.getElementById('nl-correction-form');
  const nlInput = document.getElementById('nl-correction-input');
  if (nlForm && nlInput) {
    nlForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const text = nlInput.value.trim();
      if (!text || state.busy || state.isRecording) return;
      if (!state.caseId) {
        showToast("Please create or open a case first.", "warning");
        return;
      }
      nlInput.value = '';
      await sendUserMessage(text, {review_id: state.profile?.pending_confirmation?.confirmation_id});
      switchView('chat');
    });
  }

  const submitManualEditBtn = document.getElementById('btn-submit-manual-edit');
  if (submitManualEditBtn) {
    submitManualEditBtn.addEventListener('click', async () => {
      const fieldSelect = document.getElementById('edit-field-select');
      const valInput = document.getElementById('edit-field-val');
      const autoConfirmCheck = document.getElementById('edit-auto-confirm');

      if (!fieldSelect || !valInput) return;
      const field = fieldSelect.value;
      let rawVal = valInput.value.trim();

      if (!rawVal) return showToast('Enter an answer first.', 'warning');
      try {
        const res = await window.api.editProfile(state.caseId, field, rawVal, autoConfirmCheck.checked);
        closeModal('modal-manual-edit-profile');
        showToast(res.confirmation_required ? 'Check your answer before saving.' : res.message || words().saved, 'success');
        await refreshCaseState();
        if (res.confirmation_required) switchView('chat');
      } catch (err) {
        showToast(`Manual edit failed: ${err.message}`, 'error');
      }
    });
  }
}

function renderProfileView() {
  const tbody = document.getElementById('confirmed-facts-tbody');
  const confirmedCountBadge = document.getElementById('confirmed-count-badge');
  const unknownChips = document.getElementById('unknown-fields-chips');
  const unknownCountBadge = document.getElementById('unknown-count-badge');

  if (!tbody || !state.profile) return;

  const confirmed = state.profile.confirmed_profile || {};
  const confirmedKeys = Object.keys(confirmed).filter(k => confirmed[k] !== null && confirmed[k] !== undefined);

  // 1. Confirmed Facts Table
  if (confirmedKeys.length === 0) {
    tbody.innerHTML = `<tr><td colspan="4" class="empty-cell">No confirmed profile facts yet. Chat with Saathi or use manual edit.</td></tr>`;
    if (confirmedCountBadge) confirmedCountBadge.textContent = '0 Confirmed';
  } else {
    if (confirmedCountBadge) confirmedCountBadge.textContent = `${confirmedKeys.length} Confirmed`;
    tbody.innerHTML = confirmedKeys.map(key => {
      const val = confirmed[key];
      const displayVal = factValue(key, val);
      return `
        <tr>
          <td><strong>${escapeHtml(fieldName(key))}</strong></td>
          <td><span class="fact-value">${escapeHtml(displayVal)}</span></td>
          <td><span class="badge badge-success">CONFIRMED</span></td>
          <td>
            <button class="btn btn-ghost btn-sm edit-field-trigger" data-field="${escapeHtml(key)}" data-val="${escapeHtml(String(val))}">
              Edit
            </button>
          </td>
        </tr>
      `;
    }).join('');

    tbody.querySelectorAll('.edit-field-trigger').forEach(btn => {
      btn.addEventListener('click', () => {
        const f = btn.getAttribute('data-field');
        const v = btn.getAttribute('data-val');
        openManualEditModalWithField(f, v);
      });
    });
  }

  // 2. Unknown Parameters Chips (Mandatory: NEVER represent unknown as 0, false, empty, or "no")
  if (unknownChips) {
    const unknownList = (state.caseData?.missing_information || []).filter(f => fieldMeta(f) && !confirmedKeys.includes(f));
    if (unknownCountBadge) unknownCountBadge.textContent = unknownList.length + ' missing';
    unknownChips.innerHTML = unknownList.map(f =>
      '<button class="unknown-chip" type="button">+ ' + escapeHtml(fieldName(f)) + '</button>'
    ).join('');
    if (!unknownList.length) unknownChips.textContent = 'Open a scheme to check which details it needs.';

    unknownChips.querySelectorAll('.unknown-chip').forEach((chip, i) => {
      chip.addEventListener('click', () => openManualEditModalWithField(unknownList[i], ''));
    });
  }

  updatePendingConfirmationBanner();
}

function updatePendingConfirmationBanner() {
  const banner = document.getElementById('profile-pending-banner');
  const list = document.getElementById('pending-changes-list');
  if (!banner || !list) return;

  const pending = state.profile ? state.profile.pending_confirmation : null;
  if (pending && pending.changes && pending.changes.length > 0) {
    banner.style.display = 'block';
    list.innerHTML = pending.changes.map(c => changeRow(c)).join('');
  } else {
    banner.style.display = 'none';
  }
}

let cachedProfileFields = [];

async function openManualEditModal() {
  if (state.profile?.pending_confirmation) return switchView('chat');
  document.getElementById('edit-auto-confirm').checked = false;
  await populateFieldsSelect();
  updateManualEditInputForCurrentField();
  openModal('modal-manual-edit-profile');
}

async function openManualEditModalWithField(field, value) {
  if (state.profile?.pending_confirmation) return switchView('chat');
  document.getElementById('edit-auto-confirm').checked = false;
  await populateFieldsSelect();
  const select = document.getElementById('edit-field-select');
  if (select) select.value = field;
  updateManualEditInputForCurrentField(value);
  openModal('modal-manual-edit-profile');
}

function updateManualEditInputForCurrentField(presetValue = null) {
  const select = document.getElementById('edit-field-select');
  const questionEl = document.getElementById('edit-field-question');
  const container = document.getElementById('edit-val-container');
  if (!select || !container) return;

  const currentFieldName = select.value;
  const meta = cachedProfileFields.find(f => f.name === currentFieldName);

  if (questionEl) {
    if (meta && meta.question) {
      questionEl.textContent = meta.question;
      questionEl.style.display = 'block';
    } else {
      questionEl.style.display = 'none';
    }
  }

  // Determine kind: boolean or string/number
  const isBool = meta && meta.kind === 'boolean';
  let currentVal = presetValue;
  if (currentVal === null) {
    currentVal = state.profile?.confirmed_profile?.[currentFieldName] ?? '';
  }

  if (meta && Object.keys(meta.choices || {}).length && currentFieldName !== 'occupation') {
    const options = Object.entries(meta.choices).map(([label, key]) => {
      const opt = new Option(label, key);
      opt.selected = key === currentVal;
      return opt;
    });
    const input = document.createElement('select');
    input.id = 'edit-field-val';
    input.className = 'form-select';
    input.append(new Option('Choose an answer', ''), ...options);
    input.value = currentVal || '';
    container.replaceChildren(input);
  } else if (isBool) {
    const isTrue = currentVal === true || String(currentVal).toLowerCase() === 'true' || currentVal === 'Yes';
    container.innerHTML = `
      <select id="edit-field-val" class="form-select">
        <option value="" disabled ${currentVal === '' ? 'selected' : ''}>Choose an answer</option>
        <option value="true" ${isTrue ? 'selected' : ''}>Yes</option>
        <option value="false" ${!isTrue && currentVal !== '' ? 'selected' : ''}>No</option>
      </select>
    `;
  } else {
    container.innerHTML = `
      <input type="text" id="edit-field-val" class="form-input" placeholder="Enter value" value="${escapeHtml(String(currentVal ?? ''))}">
    `;
  }
}

async function populateFieldsSelect() {
  const select = document.getElementById('edit-field-select');
  if (!select) return;
  if (select.children.length > 0 && cachedProfileFields.length > 0) return;

  try {
    const res = await window.api.getProfileFields();
    cachedProfileFields = res.fields || [];
    select.innerHTML = cachedProfileFields.map(f => `
      <option value="${escapeHtml(f.name)}">${escapeHtml(f.label || f.name)}</option>
    `).join('');

    select.addEventListener('change', () => {
      updateManualEditInputForCurrentField();
    });
  } catch (e) {
    console.warn("Could not load fields metadata, using fallback:", e);
  }
}

// =========================================================================
// 11. SCHEME DISCOVERY & MULTI-SCHEME SELECTION (NON-RANKED)
// =========================================================================
let allSchemesCatalog = [];

// Match complete scheme names, including the names printed on the cards.
// Longest first keeps PM Kisan Maandhan separate from PM Kisan.
function schemeRequest(text) {
  if (!text) return {id: null, details: ''};
  const aliases = {
    ts_rythu_bharosa_001: ['Rythu Bandhu'], ts_kcr_kit_001: ['Rajanna Kit'],
    ts_kalyana_lakshmi_001: ['Shaadi Mubarak'], sakhi_osc_001: ['Sakhi', 'One Stop Centre'],
    pm_kisan_maandhan_001: ['PM Kisan Mandhan'],
  };
  const patterns = [];
  for (const scheme of allSchemesCatalog) {
    const id = scheme.scheme_id;
    const title = scheme.title_en || '';
    const short = title.match(/\(([A-Z-]+)\)/)?.[1];
    const names = [id.replace(/^ts_/, '').replace(/_001$/, ''), short,
      title.split(' (')[0], scheme.title_hi, scheme.title_te, ...(aliases[id] || [])];
    for (const name of names.filter(Boolean)) {
      const parts = name.match(/[\p{L}\p{M}\d]+/gu);
      if (parts) patterns.push({id, pattern: parts.join('[\\s_./-]*')});
    }
  }
  for (const {id, pattern} of patterns.sort((a,b) => b.pattern.length - a.pattern.length)) {
    const match = new RegExp('(?<![\\p{L}\\p{M}\\d])' + pattern + '(?![\\p{L}\\p{M}\\d])','iu').exec(text);
    if (!match) continue;
    const before = text.slice(0,match.index).replace(/(?:^|\s+)(?:and )?(?:i )?(?:need|want|would like|looking for|help with|apply for|want to apply for|check|check eligibility for|for)(?: the)?\s*$/i,'');
    const after = text.slice(match.index + match[0].length).replace(/^\s*(?:\([A-Z-]+\)|yojana\b|scheme\b)/i,'');
    const details = [before,after].map(s => s.trim().replace(/^[\s,:.!?–-]+|[\s,:.!?–-]+$/g,'')).filter(Boolean).join(', ');
    return {id, details};
  }
  return {id: null, details: text};
}

function matchScheme(text) { return schemeRequest(text).id; }

function leaveScheme() {
  state.focusScheme = null;
  state.skipped.clear();
  sessionStorage.setItem('yojana_focus_' + state.caseId, '');
  if (state.activeView === 'chat') promptNextAgentQuestion();
  else renderSchemesView();
}

async function loadSchemesCatalog() {
  try {
    const res = await window.api.getSchemesCatalog();
    allSchemesCatalog = res.schemes || [];
    if (state.activeView === 'schemes') renderSchemesView();
  } catch (err) {
    console.warn("Schemes catalog load error:", err);
  }
}

function bindSchemeActions() {
  const btnEval = document.getElementById('btn-evaluate-schemes');
  if (btnEval) {
    btnEval.addEventListener('click', async () => {
      if (!state.caseId) {
        showToast("Please create or open a case first.", "warning");
        openModal('modal-new-case');
        return;
      }
      try {
        btnEval.disabled = true;
        btnEval.textContent = "Evaluating...";
        const res = await window.api.evaluateSchemes(state.caseId);
        state.evaluations = res.schemes || [];
        showToast(`Checked ${res.total_evaluated} schemes`, 'success');
        await refreshCaseState();
        renderSchemesView();
      } catch (err) {
        showToast(`Scheme evaluation failed: ${err.message}`, 'error');
      } finally {
        btnEval.disabled = false;
        btnEval.textContent = "Check eligibility";
      }
    });
  }

  const btnCreateApps = document.getElementById('btn-create-selected-apps');
  if (btnCreateApps) {
    btnCreateApps.addEventListener('click', async () => {
      const selected = Array.from(state.selectedSchemeIds);
      if (selected.length === 0) {
        showToast("Select at least one scheme first.", "warning");
        return;
      }
      try {
        btnCreateApps.disabled = true;
        btnCreateApps.textContent = "Creating applications…";
        const res = await window.api.selectSchemes(state.caseId, selected);
        showToast(`Created ${res.total_selected} ${res.total_selected === 1 ? 'application' : 'applications'}.`, 'success');
        state.selectedSchemeIds.clear();
        await refreshCaseState();

        // Check if there are missing information needed for these newly selected schemes
        if (state.caseData && state.caseData.missing_information && state.caseData.missing_information.length > 0) {
          state.focusScheme = null;
          sessionStorage.setItem('yojana_focus_' + state.caseId, '');
          state.skipped.clear();
          switchView('chat', false);
          addChatMessage('agent', 'Your applications are ready to review. Let’s fill in the missing details.');
          await promptNextAgentQuestion();
        } else {
          switchView('applications');
        }
      } catch (err) {
        showToast(`Could not create applications: ${err.message}`, 'error');
      } finally {
        btnCreateApps.disabled = false;
        btnCreateApps.innerHTML = `Create applications (<span id="selected-schemes-count">0</span>)`;
      }
    });
  }
}

function renderSchemesView() {
  const container = document.getElementById('schemes-cards-container');
  if (!container) return;

  // Use evaluations if available, otherwise display schemes from catalog
  const schemesList = state.evaluations.length > 0 ? state.evaluations : allSchemesCatalog;

  if (schemesList.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <h3>No schemes loaded</h3>
        <p>Use Check eligibility to compare supported schemes with your confirmed profile.</p>
      </div>
    `;
    return;
  }

  // Keep the catalogue order and highlight only the person's explicit choice.
  const focus = schemesList.find(item => item.scheme_id === state.focusScheme);
  const visible = focus ? [focus, ...schemesList.filter(item => item !== focus)] : schemesList;
  container.innerHTML = visible.map(item => {
    const schemeId = item.scheme_id;
    const catItem = allSchemesCatalog.find(c => c.scheme_id === schemeId) || item;
    
    // Multilingual scheme title
    let title = catItem.title_en || item.scheme_name || schemeId;
    if (state.language === 'hi' && catItem.title_hi) title = catItem.title_hi;
    else if (state.language === 'te' && catItem.title_te) title = catItem.title_te;

    const outcome = item.outcome || 'INCOMPLETE / UNKNOWN';
    const isSelectable = outcome === 'FULLY_ELIGIBLE' || outcome === 'ACTIONABLE_PREPARATION_REQUIRED';
    const isSelected = state.selectedSchemeIds.has(schemeId);

    // Existing application check
    const existingApp = Object.values(state.applications).find(a => a.scheme_id === schemeId);

    let outcomeBadgeClass = 'badge-neutral';
    if (outcome === 'FULLY_ELIGIBLE') outcomeBadgeClass = 'badge-success';
    else if (outcome === 'ACTIONABLE_PREPARATION_REQUIRED') outcomeBadgeClass = 'badge-warning';
    else if (outcome === 'NOT_ELIGIBLE') outcomeBadgeClass = 'badge-danger';
    else if (outcome === 'INCOMPLETE / UNKNOWN') outcomeBadgeClass = 'badge-info';

    const missing = (item.missing_information || []).map(m => `<span class="missing-tag">${escapeHtml(fieldName(m))}</span>`).join('');
    const summaryReason = catItem.benefit_summary || catItem.target_beneficiary || '';
    const needsOffice = item.outcome === "INCOMPLETE / UNKNOWN" && !missing;
    const officeChecks = (item.unknown_conditions || []).map(c => c.field === 'application_days_after_marriage'
      ? 'the deadline for applying after marriage' : fieldName(c.field)).join(', ');
    const failed = (item.failed_conditions || []).map(c => {
      const saved = state.profile?.confirmed_profile?.[c.field];
      return fieldName(c.field) + (saved == null ? '' : ' · ' + factValue(c.field, saved));
    }).join(', ');

    return `
      <div class="scheme-card ${isSelected ? 'selected' : ''}" data-scheme-id="${escapeHtml(schemeId)}">
        ${item === focus ? '<div class="scheme-focus">You asked about this <button class="btn btn-ghost btn-sm leave-scheme">Clear focus</button></div>' : ''}
        <div class="scheme-card-header">
          <div class="scheme-title-wrap">
            ${isSelectable && !existingApp ? `
              <input type="checkbox" class="scheme-select-cb" id="cb-scheme-${escapeHtml(schemeId)}"
                     data-scheme-id="${escapeHtml(schemeId)}" ${isSelected ? 'checked' : ''}>
              <label for="cb-scheme-${escapeHtml(schemeId)}" class="scheme-title">${escapeHtml(title)}</label>
            ` : `<h3 class="scheme-title">${escapeHtml(title)}</h3>`}
          </div>
          ${item.outcome ? `<span class="badge ${outcomeBadgeClass}">${escapeHtml(needsOffice ? 'Office check needed' : displayStatus(outcome))}</span>` : ''}
        </div>
        <div class="scheme-card-body">
          <div class="scheme-meta-row">
            <span class="meta-dep">${escapeHtml(catItem.department || 'Government Welfare')}</span>
          </div>
          <p class="scheme-desc">${escapeHtml(summaryReason)}</p>
          ${needsOffice ? '<p>Please check ' + escapeHtml(officeChecks || 'the remaining rules') + ' with the scheme office.</p>' : ''}
          ${failed ? '<p>These answers don’t meet the scheme rules</p><strong>' + escapeHtml(failed) + '</strong><div><button class="btn btn-ghost btn-sm review-details">Check my answers</button></div>' : ''}
          ${!needsOffice && !isSelectable && !existingApp && outcome !== 'NOT_ELIGIBLE' ? '<button class="btn btn-secondary btn-sm scheme-questions">Answer questions</button>' : ''}
          ${missing ? `<div class="missing-info-row"><strong>Missing details</strong> ${missing}</div>` : ''}
        </div>
        <div class="scheme-card-footer">
          <span class="footer-docs-count">${catItem.required_documents?.length ?? '—'} listed documents</span>
          ${existingApp ? `
            <button class="btn btn-ghost btn-sm btn-go-app" data-app-id="${escapeHtml(existingApp.application_id)}">
              View application
            </button>
          ` : ''}
        </div>
      </div>
    `;
  }).join('');

  container.querySelectorAll('.review-details').forEach(btn => {
    btn.onclick = () => switchView('profile');
  });
  const clear = container.querySelector('.leave-scheme');
  if (clear) clear.onclick = leaveScheme;
  container.querySelectorAll('.scheme-questions').forEach(btn => {
    btn.onclick = () => {
      const sid = btn.closest('.scheme-card').dataset.schemeId;
      if (!state.caseId) {
        document.getElementById('new-case-goal').value = sid.replace(/_001$/, '').replaceAll('_',' ');
        return openModal('modal-new-case');
      }
      state.focusScheme = sid;
      state.skipped.clear();
      switchView('chat');
    };
  });

  // Bind checkbox and card interactions
  container.querySelectorAll('.scheme-select-cb').forEach(cb => {
    cb.addEventListener('change', (e) => {
      const sid = e.target.getAttribute('data-scheme-id');
      if (e.target.checked) state.selectedSchemeIds.add(sid);
      else state.selectedSchemeIds.delete(sid);
      cb.closest('.scheme-card').classList.toggle('selected', cb.checked);
      updateSelectedSchemesCounter();
    });
  });

  container.querySelectorAll('.btn-go-app').forEach(btn => {
    btn.addEventListener('click', () => {
      void selectApplication(btn.getAttribute('data-app-id'), 'applications');
    });
  });

  updateSelectedSchemesCounter();
}

function updateSelectedSchemesCounter() {
  const countEl = document.getElementById('selected-schemes-count');
  const btnCreate = document.getElementById('btn-create-selected-apps');
  const count = state.selectedSchemeIds.size;
  if (countEl) countEl.textContent = count;
  if (btnCreate) {
    btnCreate.disabled = count === 0;
    btnCreate.hidden = count === 0;
  }
}

// =========================================================================
// 12. INDEPENDENT APPLICATION TRACKS
// =========================================================================
function bindApplicationActions() {
  const btnAddMore = document.getElementById('btn-switch-scheme-eval');
  if (btnAddMore) btnAddMore.addEventListener('click', () => switchView('schemes'));
}

function renderApplicationsView() {
  const sidebar = document.getElementById('apps-list-sidebar');
  const detailContainer = document.getElementById('app-detail-container');
  if (!sidebar || !detailContainer) return;

  const appIds = Object.keys(state.applications);
  if (appIds.length === 0) {
    sidebar.innerHTML = `<div class="empty-sidebar">Select a scheme to start an application.</div>`;
    detailContainer.innerHTML = `
      <div class="empty-state">
        <h3>No applications yet</h3>
        <p>Open Schemes and check your eligibility. Choose a scheme and select Create applications.</p>
        <button class="btn btn-primary" onclick="switchView('schemes')">Go to Scheme Discovery</button>
      </div>
    `;
    return;
  }

  // Sidebar List
  sidebar.innerHTML = appIds.map(aid => {
    const app = state.applications[aid];
    const isCurrent = aid === state.activeApplicationId;
    return `
      <button type="button" class="app-sidebar-item ${isCurrent ? 'active' : ''}" data-app-id="${escapeHtml(aid)}" aria-pressed="${isCurrent}">
        <span class="app-item-title">${escapeHtml(app.scheme_name || app.scheme_id)}</span>
        <span class="app-item-status badge badge-sm ${getLifecycleBadgeClass(app.status)}">${escapeHtml(displayStatus(app.status))}</span>
      </button>
    `;
  }).join('');

  sidebar.querySelectorAll('.app-sidebar-item').forEach(item => {
    item.addEventListener('click', () => {
      void selectApplication(item.getAttribute('data-app-id'), 'applications');
    });
  });

  // Current Application Detail
  const activeApp = state.applications[state.activeApplicationId] || state.applications[appIds[0]];
  if (!activeApp) return;

  detailContainer.innerHTML = `
    <div class="card app-card-detail">
      <div class="card-header">
        <div>
          <h3 class="card-header-title">${escapeHtml(activeApp.scheme_name || activeApp.scheme_id)}</h3>
        </div>
        <div class="status-wrap">
          <span class="badge ${getLifecycleBadgeClass(activeApp.status)}">${escapeHtml(displayStatus(activeApp.status))}</span>
        </div>
      </div>
      <div class="card-body">
        <div class="app-stats-row">
          <div class="stat-box">
            <span class="stat-lbl">Eligibility Status</span>
            <span class="stat-val ${activeApp.eligible ? 'green' : 'yellow'}">${activeApp.eligible ? 'ELIGIBLE' : 'ACTION REQUIRED'}</span>
          </div>
          <div class="stat-box">
            <span class="stat-lbl">Readiness State</span>
            <span class="stat-val">${escapeHtml(displayStatus(activeApp.readiness_status || 'NOT_READY'))}</span>
          </div>
          <div class="stat-box">
            <span class="stat-lbl">Documents Uploaded</span>
            <span class="stat-val">${activeApp.documents_count || 0}</span>
          </div>
          <div class="stat-box">
            <span class="stat-lbl">Last Modified</span>
            <span class="stat-val">${activeApp.updated_at ? new Date(activeApp.updated_at).toLocaleDateString() : 'Today'}</span>
          </div>
        </div>

        <div class="app-actions-panel">
          <h4>Application tools</h4>
          <div class="app-btn-flow">
            <button class="btn btn-secondary btn-sm" onclick="goToAppDocuments('${activeApp.application_id}')">Manage Documents</button>
            <button class="btn btn-secondary btn-sm" onclick="goToAppReadiness('${activeApp.application_id}')">Check Readiness</button>
            <button class="btn btn-primary btn-sm" onclick="goToAppHandoff('${activeApp.application_id}')">Pre-Submission Handoff</button>
            <button class="btn btn-danger btn-sm" onclick="goToAppRecovery('${activeApp.application_id}')">Report Rejection</button>
          </div>
        </div>
      </div>
    </div>
  `;
}

function getLifecycleBadgeClass(status) {
  if (status === 'READY_FOR_HANDOFF' || status === 'COMPLETED' || status === 'RECOVERED') return 'badge-success';
  if (status === 'REJECTED') return 'badge-danger';
  if (status === 'RECOVERY_IN_PROGRESS' || status === 'ACTION_REQUIRED') return 'badge-warning';
  return 'badge-info';
}

let applicationSwitchPending = false;

async function selectApplication(applicationId, view) {
  const caseId = state.caseId;
  if (!caseId || !state.applications[applicationId] || applicationSwitchPending) {
    populateApplicationSelectors();
    return;
  }

  applicationSwitchPending = true;
  try {
    if (applicationId !== state.activeApplicationId) {
      const result = await window.api.activateApplication(caseId, applicationId);
      if (caseId !== state.caseId) return;
      state.activeApplicationId = result.active_application_id;
    }
    populateApplicationSelectors();
    switchView(view);
  } catch (err) {
    if (caseId === state.caseId) populateApplicationSelectors();
    showToast(err.message, 'error');
  } finally {
    applicationSwitchPending = false;
  }
}

function goToAppDocuments(aid) { return selectApplication(aid, 'documents'); }
function goToAppReadiness(aid) { return selectApplication(aid, 'readiness'); }
function goToAppHandoff(aid) { return selectApplication(aid, 'handoff'); }
function goToAppRecovery(aid) { return selectApplication(aid, 'recovery'); }

function populateApplicationSelectors() {
  const selectors = [
    document.getElementById('docs-app-selector'),
    document.getElementById('readiness-app-selector'),
    document.getElementById('handoff-app-selector'),
    document.getElementById('recovery-app-selector'),
  ];

  const appIds = Object.keys(state.applications);
  selectors.forEach(sel => {
    if (!sel) return;
    if (appIds.length === 0) {
      sel.innerHTML = `<option value="">No Active Applications</option>`;
      return;
    }

    sel.innerHTML = appIds.map(aid => {
      const app = state.applications[aid];
      const isSelected = aid === state.activeApplicationId;
      return `<option value="${escapeHtml(aid)}" ${isSelected ? 'selected' : ''}>
        ${escapeHtml(app.scheme_name || app.scheme_id)} (#${escapeHtml(aid.slice(0, 6))})
      </option>`;
    }).join('');

    sel.onchange = event => selectApplication(event.target.value, state.activeView);
  });
}

// =========================================================================
// 13. DOCUMENTS & REAL OCR PROCESSING
// =========================================================================
function bindDocumentActions() {
  const upload = document.getElementById('btn-upload-doc-modal');
  upload?.addEventListener('click', async () => {
    if (!state.activeApplicationId) {
      showToast('Select an application first.', 'warning');
      return;
    }
    const caseId = state.caseId;
    const appId = state.activeApplicationId;
    try {
      const data = await window.api.getApplicationDocuments(caseId, appId);
      if (caseId !== state.caseId || appId !== state.activeApplicationId) return;
      const options = data.checklist.filter(item => item.source_status === 'VERIFIED' && item.document_type !== 'none_mandatory');
      const types = document.getElementById('upload-doc-type');
      types.innerHTML = options.map(item => `<option value="${escapeHtml(item.document_type)}">${escapeHtml(item.name)}</option>`).join('');
      if (!options.length) {
        showToast('This scheme has no configured document types to upload.', 'info');
        return;
      }
      openModal('modal-upload-doc');
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  const submit = document.getElementById('btn-submit-upload-doc');
  submit?.addEventListener('click', async () => {
    const fileInput = document.getElementById('upload-doc-file');
    const file = fileInput.files?.[0];
    if (!file) {
      showToast('Select a file to upload.', 'warning');
      return;
    }
    const caseId = state.caseId;
    const appId = state.activeApplicationId;
    const type = document.getElementById('upload-doc-type').value;
    submit.disabled = true;
    let uploaded = false;
    try {
      const documentRecord = await window.api.uploadDocument(caseId, appId, file, type);
      uploaded = true;
      fileInput.value = '';
      closeModal('modal-upload-doc');
      const result = await window.api.processDocument(caseId, appId, documentRecord.document_id);
      showToast(`Document status: ${result.verification_status}.`, 'info');
    } catch (err) {
      showToast(uploaded ? `File uploaded. Retry processing from the document list. ${err.message}` : err.message, 'error');
    } finally {
      submit.disabled = false;
      if (caseId === state.caseId && appId === state.activeApplicationId) await renderDocumentsView();
    }
  });
}

async function renderDocumentsView() {
  const checklist = document.getElementById('req-docs-checklist');
  const uploaded = document.getElementById('uploaded-docs-container');
  const reqCount = document.getElementById('docs-req-count');
  const upCount = document.getElementById('docs-uploaded-count');
  const alertBanner = document.getElementById('doc-discrepancy-alert');
  if (!checklist || !uploaded) return;

  const caseId = state.caseId;
  const appId = state.activeApplicationId;
  checklist.textContent = appId ? 'Loading checklist…' : 'Select an application to see its checklist.';
  uploaded.textContent = '';
  reqCount.textContent = '';
  upCount.textContent = '';
  alertBanner.style.display = 'none';
  if (!caseId || !appId) return;

  try {
    const data = await window.api.getApplicationDocuments(caseId, appId);
    if (caseId !== state.caseId || appId !== state.activeApplicationId) return;
    const required = data.checklist;
    const documents = data.uploaded_documents;
    reqCount.textContent = `${required.filter(item => item.required).length} required`;
    upCount.textContent = `${documents.length} uploaded`;
    checklist.innerHTML = required.map(item => `
      <div class="req-doc-item ${item.status === 'VERIFIED' ? 'uploaded' : 'missing'}">
        <strong>${escapeHtml(item.name)}</strong>
        <span class="badge">${escapeHtml(displayStatus(item.status))}</span>
      </div>`).join('') || '<p>No document requirements configured.</p>';
    alertBanner.style.display = documents.some(doc => doc.discrepancies.length) ? 'flex' : 'none';
    uploaded.innerHTML = documents.map(doc => {
      const pendingReview = required.some(item => item.document_id === doc.document_id && item.status !== 'VERIFIED');
      const status = doc.verification_status === 'VERIFIED' && pendingReview ? 'NEEDS REVIEW' : doc.status.replaceAll('_', ' ');
      const extracted = Object.entries(doc.extracted_data || {});
      return `
        <div class="uploaded-doc-item">
          <div class="doc-top-row">
            <strong class="doc-name">${escapeHtml(doc.original_filename || doc.document_type)}</strong>
            <span class="badge">${escapeHtml(displayStatus(status))}</span>
          </div>
          ${extracted.length ? `<dl class="ocr-fields">${extracted.map(([field, value]) => `
            <div><dt>${escapeHtml(displayStatus(field))}</dt><dd>${escapeHtml(value)}</dd></div>
          `).join('')}</dl>` : ''}
          ${doc.discrepancies.map(item => `
            <div class="ocr-facts-box">
              <strong>${escapeHtml(item.field_name.replaceAll('_', ' '))}</strong>
              <p>Profile ${escapeHtml(String(item.profile_value))} · Document ${escapeHtml(String(item.document_value))}</p>
              ${Object.entries({ KEEP_PROFILE: 'Keep Profile', USE_DOCUMENT: 'Use Document', ESCALATE: 'Escalate' }).map(([value, label]) => `
                <button class="btn btn-secondary btn-sm" data-doc="${escapeHtml(doc.document_id)}"
                        data-discrepancy="${escapeHtml(item.discrepancy_id)}" data-resolution="${value}">${label}</button>`
              ).join('')}
            </div>`).join('')}
          ${!doc.discrepancies.length && status !== 'VERIFIED'
            ? `<button class="btn btn-secondary btn-sm" data-doc="${escapeHtml(doc.document_id)}">Process Document</button>`
            : ''}
        </div>`;
    }).join('') || '<p>No documents uploaded.</p>';
    uploaded.querySelectorAll('button[data-doc]').forEach(button => {
      button.addEventListener('click', async () => {
        const { doc, discrepancy, resolution } = button.dataset;
        button.disabled = true;
        try {
          if (discrepancy) {
            await window.api.resolveDiscrepancy(caseId, appId, doc, discrepancy, resolution);
            await refreshCaseState();
          } else {
            await window.api.processDocument(caseId, appId, doc);
            await renderDocumentsView();
          }
        } catch (err) {
          showToast(err.message, 'error');
          button.disabled = false;
        }
      });
    });
  } catch (err) {
    if (caseId === state.caseId && appId === state.activeApplicationId) {
      checklist.textContent = `Could not load documents. ${err.message}`;
    }
  }
}

// =========================================================================
// 14. READINESS
// =========================================================================
function bindReadinessActions() {
  const btnRecheck = document.getElementById('btn-recheck-readiness');
  if (btnRecheck) {
    btnRecheck.addEventListener('click', async () => {
      if (!state.activeApplicationId) return;
      renderReadinessView();
      showToast("Readiness recalculated", "info");
    });
  }
}

async function renderReadinessView() {
  const pill = document.getElementById('readiness-status-pill');
  const heading = document.getElementById('readiness-summary-heading');
  const desc = document.getElementById('readiness-summary-desc');
  const statProfile = document.getElementById('readiness-profile-stat');
  const statDocs = document.getElementById('readiness-doc-stat');
  const statBlockers = document.getElementById('readiness-blocker-stat');
  const statAction = document.getElementById('readiness-action-stat');
  const blockersList = document.getElementById('readiness-blockers-list');
  const warningsList = document.getElementById('readiness-warnings-list');

  if (!state.activeApplicationId) {
    if (heading) heading.textContent = "Select an application to evaluate readiness";
    return;
  }

  try {
    const res = await window.api.getReadiness(state.caseId, state.activeApplicationId);
    const overall = res.status || res.overall_status || 'NOT_READY';

    if (pill) {
      pill.textContent = displayStatus(overall);
      pill.className = `readiness-status-badge ${overall === 'READY_FOR_HANDOFF' ? 'ready' : (overall === 'PARTIALLY_READY' || overall === 'PREPARATION_REQUIRED' ? 'partial' : 'not-ready')}`;
    }

    if (heading) {
      heading.textContent = overall === 'READY_FOR_HANDOFF' 
        ? "Application is Ready for CSC/VLE Handoff"
        : (overall === 'PARTIALLY_READY' || overall === 'PREPARATION_REQUIRED' ? "Actionable Preparation Required" : "Prerequisites Incomplete");
    }

    const verifiedDocs = res.verified_requirements !== undefined ? res.verified_requirements : (res.verified_documents_count || 0);
    const totalDocs = res.total_requirements !== undefined ? res.total_requirements : (res.required_documents_count || 0);
    const blockers = res.missing_documents || res.blocking_reasons || [];
    const warnings = res.unresolved_items || res.non_blocking_warnings || [];

    if (desc) desc.textContent = res.summary_explanation || (overall === 'READY_FOR_HANDOFF' ? 'All mandatory prerequisites verified.' : 'Mandatory certificates or eligibility criteria remain pending.');
    if (statProfile) statProfile.textContent = res.profile_readiness || (overall === 'READY_FOR_HANDOFF' ? 'Complete' : 'Pending Verification');
    if (statDocs) statDocs.textContent = `${verifiedDocs} / ${totalDocs} Verified`;
    if (statBlockers) statBlockers.textContent = `${blockers.length} Blockers`;
    if (statAction) statAction.textContent = res.next_recommended_action || (blockers.length > 0 ? `Upload ${blockers[0]}` : "Proceed to CSC Handoff");

    // Blockers
    if (blockersList) {
      if (blockers.length === 0) {
        blockersList.innerHTML = `<li class="empty-li">No critical submission blockers found.</li>`;
      } else {
        blockersList.innerHTML = blockers.map(b => `<li><strong>${escapeHtml(String(b))}</strong></li>`).join('');
      }
    }

    // Warnings
    if (warningsList) {
      if (warnings.length === 0) {
        warningsList.innerHTML = `<li class="empty-li">No warnings recorded.</li>`;
      } else {
        warningsList.innerHTML = warnings.map(w => `<li>${escapeHtml(String(w))}</li>`).join('');
      }
    }

  } catch (err) {
    console.error("Readiness check error:", err);
  }
}

// =========================================================================
// 15. PRE-SUBMISSION & CSC/VLE HANDOFF (PHASE 6)
// =========================================================================
function bindHandoffActions() {
  const btnRef = document.getElementById('btn-gen-ref-sheet');
  const btnDossier = document.getElementById('btn-gen-dossier');
  const btnPkg = document.getElementById('btn-gen-package');
  const btnClose = document.getElementById('btn-close-artifact');
  const btnDownloadPdf = document.getElementById('btn-download-pdf');

  if (btnRef) {
    btnRef.addEventListener('click', async () => {
      if (!state.activeApplicationId) return;
      try {
        btnRef.disabled = true;
        const res = await window.api.generateReferenceSheet(state.caseId, state.activeApplicationId);
        const previewText = `YOJANA SAATHI — PRE-SUBMISSION REFERENCE SHEET\nPackage ID: ${res.package_id}\nApplication: ${res.application_id}\nScheme: ${res.scheme_id}\nStatus: ${res.status}\n\nDISCLAIMER: NOT AN OFFICIAL GOVERNMENT FORM — PRE-SUBMISSION AID ONLY\n\nReference Sheet generated and archived successfully.`;
        showArtifactPreview("CSC/VLE Operator Reference Sheet", previewText);
        if (res.reference_sheet && res.reference_sheet.download_url && btnDownloadPdf) {
          btnDownloadPdf.style.display = 'inline-block';
          btnDownloadPdf.onclick = () => window.open(res.reference_sheet.download_url, '_blank');
        }
      } catch (err) {
        showToast(`Reference sheet error: ${err.message}`, 'error');
      } finally {
        btnRef.disabled = false;
      }
    });
  }

  if (btnDossier) {
    btnDossier.addEventListener('click', async () => {
      if (!state.activeApplicationId) return;
      try {
        btnDossier.disabled = true;
        const res = await window.api.generateDossier(state.caseId, state.activeApplicationId);
        const previewText = `YOJANA SAATHI — PRE-SUBMISSION APPLICATION DOSSIER\nPackage ID: ${res.package_id}\nApplication: ${res.application_id}\nScheme: ${res.scheme_id}\nStatus: ${res.status}\n\nDISCLAIMER: NOT AN OFFICIAL GOVERNMENT FORM — PRE-SUBMISSION AID ONLY\n\nDossier PDF compiled with citizen profile facts, scheme conditions audit, and verified document index.`;
        showArtifactPreview("Comprehensive Application Dossier", previewText);
        if (res.dossier && res.dossier.download_url && btnDownloadPdf) {
          btnDownloadPdf.style.display = 'inline-block';
          btnDownloadPdf.onclick = () => window.open(res.dossier.download_url, '_blank');
        }
      } catch (err) {
        showToast(`Dossier error: ${err.message}`, 'error');
      } finally {
        btnDossier.disabled = false;
      }
    });
  }

  if (btnPkg) {
    btnPkg.addEventListener('click', async () => {
      if (!state.activeApplicationId) return;
      try {
        btnPkg.disabled = true;
        const res = await window.api.generateHandoffPackage(state.caseId, state.activeApplicationId);
        showToast("Complete Handoff Package compiled successfully!", 'success');
        const previewText = `YOJANA SAATHI — COMPLETE CSC/VLE HANDOFF PACKAGE\nPackage ID: ${res.package_id}\nApplication: ${res.application_id}\nScheme: ${res.scheme_id}\nStatus: ${res.status}\nReadiness: ${res.readiness}\n\nDISCLAIMER: NOT AN OFFICIAL GOVERNMENT FORM — PRE-SUBMISSION AID ONLY\n\nIncluded Artifacts:\n- Reference Sheet: ${res.reference_sheet_available ? 'Ready' : 'Pending'}\n- Comprehensive Dossier: ${res.dossier_available ? 'Ready' : 'Pending'}`;
        showArtifactPreview("Complete Handoff Package Summary", previewText);
        
        if (res.reference_sheet && res.reference_sheet.download_url && btnDownloadPdf) {
          btnDownloadPdf.style.display = 'inline-block';
          btnDownloadPdf.onclick = () => window.open(res.reference_sheet.download_url, '_blank');
        }
      } catch (err) {
        showToast(`Package creation failed: ${err.message}`, 'error');
      } finally {
        btnPkg.disabled = false;
      }
    });
  }

  if (btnClose) {
    btnClose.addEventListener('click', () => {
      const container = document.getElementById('artifact-preview-container');
      if (container) container.style.display = 'none';
    });
  }
}

function showArtifactPreview(title, content) {
  const container = document.getElementById('artifact-preview-container');
  const titleEl = document.getElementById('artifact-preview-title');
  const bodyEl = document.getElementById('artifact-content-body');

  if (container && titleEl && bodyEl) {
    container.style.display = 'block';
    titleEl.textContent = title;
    bodyEl.innerHTML = `<pre class="artifact-pre">${escapeHtml(content)}</pre>`;
    container.scrollIntoView({ behavior: 'smooth' });
  }
}

function renderHandoffView() {
  const container = document.getElementById('artifact-preview-container');
  if (container) container.style.display = 'none';
}

// =========================================================================
// 16. REJECTION & STATEFUL RECOVERY (PHASE 7)
// =========================================================================
function bindRecoveryActions() {
  const btnClaimModal = document.getElementById('btn-claim-rejection-modal');
  if (btnClaimModal) {
    btnClaimModal.addEventListener('click', () => {
      if (!state.activeApplicationId) {
        showToast("Select an application first.", "warning");
        return;
      }
      openModal('modal-claim-rejection');
    });
  }

  const btnSubmitRejection = document.getElementById('btn-submit-rejection-claim');
  if (btnSubmitRejection) {
    btnSubmitRejection.addEventListener('click', async () => {
      const codeInput = document.getElementById('rejection-code-input');
      const textInput = document.getElementById('rejection-notice-text');

      const code = codeInput ? codeInput.value.trim() : '';
      const text = textInput ? textInput.value.trim() : '';

      const caseId = state.caseId;
      const appId = state.activeApplicationId;
      if (!caseId || !appId) return;
      try {
        btnSubmitRejection.disabled = true;
        const claim = await window.api.claimRejection(caseId, appId);
        if (code || text) {
          await window.api.addRejectionEvidence(caseId, appId, claim.event_id, text ? 'PORTAL_TEXT' : 'CODE', text, code);
          const decoded = await window.api.decodeRejection(caseId, appId, claim.event_id);
          showToast(decoded.requires_human_verification ? 'The notice needs human review.' : 'Rejection evidence decoded.', 'info');
        } else {
          showToast('Rejection reported. Add the official notice or code to continue.', 'info');
        }
        closeModal('modal-claim-rejection');
        codeInput.value = '';
        textInput.value = '';
        await refreshCaseState();

      } catch (err) {
        showToast(`Rejection decoding failed: ${err.message}`, 'error');
      } finally {
        btnSubmitRejection.disabled = false;
      }
    });
  }
}

async function renderRecoveryView() {
  const badge = document.getElementById('recovery-state-badge');
  const heading = document.getElementById('recovery-heading');
  const desc = document.getElementById('recovery-desc');
  const rootBox = document.getElementById('decoded-root-cause-box');
  const catVal = document.getElementById('decoded-category-val');
  const reasonVal = document.getElementById('decoded-reason-val');
  const actionContainer = document.getElementById('recovery-action-container');
  const stepsList = document.getElementById('recovery-steps-list');

  if (!state.activeApplicationId) {
    if (heading) heading.textContent = "Select an application to inspect recovery state";
    return;
  }

  try {
    const caseId = state.caseId;
    const appId = state.activeApplicationId;
    const res = await window.api.getRecoveryState(caseId, appId);
    if (caseId !== state.caseId || appId !== state.activeApplicationId) return;
    const recStatus = res.recovery_status || 'NONE';

    if (badge) {
      badge.textContent = recStatus === 'NONE' ? 'No rejection reported' : displayStatus(recStatus);
      badge.className = `recovery-badge ${recStatus === 'RECOVERED' ? 'badge-success' : (recStatus === 'NONE' ? 'badge-neutral' : 'badge-danger')}`;
    }

    if (recStatus === 'NONE') {
      if (heading) heading.textContent = "No active rejection event";
      if (desc) desc.textContent = "Application is in normal progression. If rejected by official portal, click 'Report Rejection'.";
      if (rootBox) rootBox.style.display = 'none';
      if (actionContainer) actionContainer.style.display = 'none';
    } else {
      if (heading) heading.textContent = displayStatus(recStatus);
      const messages = {
        REJECTION_EVIDENCE_REQUIRED: 'Add the official rejection notice or code to continue.',
        REJECTION_EVIDENCE_RECEIVED: 'Evidence received. Decode it to continue.',
        RECOVERY_REQUIRED: 'Review the identified issue and record the next recovery action.',
        RECOVERY_IN_PROGRESS: 'Follow up on the recovery action and record evidence of corrections.',
        HUMAN_VERIFICATION_REQUIRED: 'Have an operator review the official notice.',
        RECOVERY_COMPLETED: 'Recovery was recorded as complete.',
      };
      if (desc) desc.textContent = messages[recStatus] || recStatus.replaceAll('_', ' ');
      if (rootBox) rootBox.style.display = res.rejection_categories.length ? 'block' : 'none';
      if (catVal) catVal.textContent = res.rejection_categories.map(item => item.replaceAll('_', ' ')).join(', ');
      if (reasonVal) reasonVal.textContent = res.human_verification_required ? 'Human verification required.' : '';

      if (actionContainer && stepsList) {
        const labels = {
          DECODE_REJECTION: 'Decode Evidence',
          REQUEST_RECOVERY_DOCUMENT: 'Request Document',
          REQUEST_RECOVERY_CLARIFICATION: 'Request Clarification',
          REASSESS_APPLICATION: 'Request Reassessment',
          RESOLVE_REJECTION: 'Record Resolution',
        };
        const actions = res.next_action === 'DECODE_REJECTION' ? [res.next_action] : res.available_actions;
        actionContainer.style.display = actions.length ? 'block' : 'none';
        stepsList.innerHTML = actions.map(action => `
          <button class="btn btn-primary btn-sm btn-exec-action" data-action="${escapeHtml(action)}">
            ${escapeHtml(labels[action] || action)}
          </button>`).join('');
        stepsList.querySelectorAll('.btn-exec-action').forEach(button => {
          button.addEventListener('click', async () => {
            const action = button.dataset.action;
            let note = null;
            if (action === 'RESOLVE_REJECTION') {
              note = window.prompt('What evidence shows the issue was corrected?')?.trim();
              if (!note) return;
            }
            button.disabled = true;
            try {
              if (action === 'DECODE_REJECTION') {
                await window.api.decodeRejection(caseId, appId, res.event_id);
              } else {
                await window.api.executeRecoveryAction(caseId, appId, res.event_id, action, note);
              }
              await refreshCaseState();
            } catch (err) {
              showToast(err.message, 'error');
              button.disabled = false;
            }
          });
        });
      }
    }
  } catch (err) {
    console.error("Recovery check error:", err);
  }
}

// =========================================================================
// 17. CSC/VLE AUDIT LOG VIEWER
// =========================================================================
async function openAuditLogModal() {
  if (!state.caseId) {
    showToast("No active case to inspect audit log.", "warning");
    return;
  }

  const tbody = document.getElementById('audit-log-tbody');
  openModal('modal-activity-log');

  try {
    if (tbody) tbody.innerHTML = `<tr><td colspan="6" class="empty-cell">Loading audit trail from PostgreSQL...</td></tr>`;
    const res = await window.api.getActivityLog(state.caseId);
    const events = res.events || [];

    if (events.length === 0) {
      if (tbody) tbody.innerHTML = `<tr><td colspan="6" class="empty-cell">No audit events recorded for this case yet.</td></tr>`;
      return;
    }

    if (tbody) {
      tbody.innerHTML = events.map(ev => `
        <tr>
          <td><strong>${ev.iteration}</strong></td>
          <td><span class="badge badge-sm badge-info">${escapeHtml(ev.stage)}</span></td>
          <td>${escapeHtml(ev.action)}</td>
          <td><code>${escapeHtml(ev.reason_code || '—')}</code></td>
          <td>${escapeHtml(ev.selected_field || '—')}</td>
          <td class="time-col">${ev.created_at ? new Date(ev.created_at).toLocaleTimeString() : '—'}</td>
        </tr>
      `).join('');
    }
  } catch (err) {
    if (tbody) tbody.innerHTML = `<tr><td colspan="6" class="empty-cell">Error: ${escapeHtml(err.message)}</td></tr>`;
  }
}

// =========================================================================
// 18. MODALS & TOAST NOTIFICATIONS
// =========================================================================
function bindModals() {
  document.querySelectorAll('[data-close-modal]').forEach(btn => {
    btn.addEventListener('click', () => {
      const mid = btn.getAttribute('data-close-modal');
      closeModal(mid);
    });
  });
  document.querySelectorAll('.modal-overlay').forEach(modal => {
    modal.addEventListener('click', event => {
      if (event.target === modal) closeModal(modal.id);
    });
  });
  document.addEventListener('keydown', event => {
    const modal = document.querySelector('.modal-overlay.is-open');
    if (!modal) return;
    if (event.key === 'Escape') {
      closeModal(modal.id);
    } else if (event.key === 'Tab') {
      const controls = [...modal.querySelectorAll('button, input, select, textarea, a[href]')]
        .filter(control => !control.disabled && control.getClientRects().length);
      const first = controls[0];
      const last = controls.at(-1);
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    }
  });

  document.getElementById('btn-copy-case-key')?.addEventListener('click', async () => {
    const key = document.getElementById('case-key-value');
    try {
      await navigator.clipboard.writeText(key.value);
      showToast('Case access key copied.', 'success');
    } catch {
      key.select();
    }
  });

  const submitNewCaseBtn = document.getElementById('btn-submit-new-case');
  if (submitNewCaseBtn) {
    submitNewCaseBtn.addEventListener('click', async () => {
      const input = document.getElementById('new-case-goal');
      const goal = input ? input.value.trim() : null;
      await createNewCase(goal);
    });
  }

  const submitOpenCaseBtn = document.getElementById('btn-submit-open-case');
  if (submitOpenCaseBtn) {
    submitOpenCaseBtn.addEventListener('click', async () => {
      const input = document.getElementById('open-case-id');
      const cid = input ? input.value.trim() : null;
      if (!cid) {
        showToast("Please enter a valid Case ID", "warning");
        return;
      }
      try {
        await loadCase(cid, document.getElementById('open-case-key').value.trim());
      } catch {
        // loadCase displays the server error.
      }
    });
  }
}

const modalOpeners = new Map();

function openModal(id) {
  const modal = document.getElementById(id);
  if (modal) {
    modalOpeners.set(id, document.activeElement);
    modal.classList.add('is-open');
    modal.style.display = 'flex';
    (modal.querySelector('input, select, textarea') || modal.querySelector('button'))?.focus();
  }
}

function closeModal(id) {
  if (id === 'modal-case-key') document.getElementById('case-key-value').value = '';
  const modal = document.getElementById(id);
  if (modal) {
    modal.classList.remove('is-open');
    modal.style.display = 'none';
    modalOpeners.get(id)?.focus();
    modalOpeners.delete(id);
  }
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;

  container.appendChild(toast);
  setTimeout(() => {
    toast.classList.add('fade-out');
    setTimeout(() => toast.remove(), 400);
  }, 4000);
}

function displayStatus(value) {
  const labels = {
    INTAKE: 'Intake',
    MISSING_INFO_COLLECTION: 'Collecting details',
    WAITING_FOR_USER_INPUT: 'Awaiting a reply',
    WAITING_FOR_PROFILE_CONFIRMATION: 'Review required',
    FULLY_ELIGIBLE: 'Eligible',
    ACTIONABLE_PREPARATION_REQUIRED: 'Preparation needed',
    'INCOMPLETE / UNKNOWN': 'More details needed',
    READY_FOR_HANDOFF: 'Ready for handoff',
  };
  const text = String(value || '').replaceAll('_', ' ').toLowerCase();
  return labels[value] || text.charAt(0).toUpperCase() + text.slice(1);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}
