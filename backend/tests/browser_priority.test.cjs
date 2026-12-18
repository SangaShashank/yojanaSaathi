const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const scripts = path.join(__dirname, '../app/static/js');

function browserPage(fetch) {
  const elements = new Map();
  const getElementById = id => {
    if (!elements.has(id)) {
      elements.set(id, {
        value: '', textContent: '', innerHTML: '', style: {}, events: {},
        querySelectorAll: () => [],
        addEventListener(name, handler) { this.events[name] = handler; },
      });
    }
    return elements.get(id);
  };
  const context = vm.createContext({
    window: {}, document: { addEventListener() {}, getElementById },
    FormData, fetch, console,
  });
  for (const filename of ['api.js', 'app.js']) {
    vm.runInContext(fs.readFileSync(path.join(scripts, filename), 'utf8'), context);
  }
  vm.runInContext(
    "state.caseId = 'CASE-A'; state.activeApplicationId = 'APP-A'; showToast = () => {}; refreshCaseState = async () => {};",
    context,
  );
  return { context, getElementById };
}

function json(data) {
  return new Response(JSON.stringify(data), { headers: { 'content-type': 'application/json' } });
}

test('document view fetches the selected application and displays pending evidence', async () => {
  const requests = [];
  const page = browserPage(async url => {
    requests.push(url);
    return json({
      checklist: [{ document_id: 'DOC-A', name: 'Income Certificate', required: true, status: 'UPLOADED' }],
      uploaded_documents: [{
        document_id: 'DOC-A', original_filename: 'income.pdf', status: 'NEEDS_REVIEW',
        verification_status: 'NOT_VERIFIED', extracted_data: { name: 'Review Person' }, discrepancies: [],
      }],
    });
  });
  await vm.runInContext('renderDocumentsView()', page.context);
  assert.deepEqual(requests, ['/api/cases/CASE-A/applications/APP-A/documents']);
  assert.match(page.getElementById('req-docs-checklist').innerHTML, /Income Certificate/);
  assert.match(page.getElementById('uploaded-docs-container').innerHTML, /Needs review/);
  assert.match(page.getElementById('uploaded-docs-container').innerHTML, /Process Document/);
});

test('rejection form submits evidence and decode requests for the returned event', async () => {
  const requests = [];
  const page = browserPage(async (url, options) => {
    requests.push({ url, body: options.body && JSON.parse(options.body) });
    if (url.endsWith('/rejection')) return json({ event_id: 'EVENT-A' });
    if (url.endsWith('/evidence')) return json({ status: 'RECEIVED' });
    if (url.endsWith('/decode')) return json({ categories: ['INVALID_BANK_OR_IFSC'] });
    throw new Error('Unexpected request ' + url);
  });
  page.getElementById('rejection-notice-text').value = 'Invalid IFSC';
  vm.runInContext('bindRecoveryActions()', page.context);
  await page.getElementById('btn-submit-rejection-claim').events.click();

  const base = '/api/cases/CASE-A/applications/APP-A/rejection';
  assert.deepEqual(requests.map(request => request.url), [base, base + '/EVENT-A/evidence', base + '/EVENT-A/decode']);
  assert.deepEqual(requests[1].body, { source_type: 'PORTAL_TEXT', raw_text: 'Invalid IFSC', rejection_code: '' });
});

test('profile review submits the reviewed proposal and version', async () => {
  let request;
  const { context } = browserPage(async (url, options) => {
    request = { url, method: options.method, body: JSON.parse(options.body) };
    return json({ status: 'CONFIRMED' });
  });
  await vm.runInContext("window.api.reviewProfile('CASE-A', 'confirm', 'CONF-A', 2)", context);
  assert.deepEqual(request, {
    url: '/api/cases/CASE-A/profile/confirm', method: 'POST',
    body: { confirmation_id: 'CONF-A', expected_version: 2 },
  });
});

test('switching applications records the selection before opening its workspace', async () => {
  const requests = [];
  const { context } = browserPage(async (url, options) => {
    requests.push([options.method, url]);
    return json({ active_application_id: 'APP-B' });
  });
  vm.runInContext(
    "state.applications['APP-B'] = { scheme_name: 'Second application' }; switchView = view => { state.activeView = view; };",
    context,
  );
  await vm.runInContext("selectApplication('APP-B', 'documents')", context);
  assert.deepEqual(requests, [['POST', '/api/cases/CASE-A/applications/APP-B/activate']]);
  assert.equal(vm.runInContext('state.activeApplicationId', context), 'APP-B');
  assert.equal(vm.runInContext('state.activeView', context), 'documents');
});


test('scheme names leave volunteered answers available for review', () => {
  const {context} = browserPage();
  const catalogue = JSON.parse(fs.readFileSync(path.join(scripts, '../../data/schemes_dataset_v2.json'), 'utf8'));
  context.catalogue = Array.isArray(catalogue) ? catalogue : catalogue.schemes;
  vm.runInContext('allSchemesCatalog = catalogue', context);
  const parse = text => vm.runInContext('schemeRequest(' + JSON.stringify(text) + ')', context);
  assert.equal(parse('Kisan Credit Card').id, 'kcc_001');
  assert.equal(parse('SSY').id, 'sukanya_samriddhi_001');
  assert.equal(parse('PM Kisan Maandhan').id, 'pm_kisan_maandhan_001');
  assert.equal(parse('PM Kisan, I am 37').details, 'I am 37');
  assert.equal(parse('I need PM Kisan, I am 37, a farmer from Telangana').details, 'I am 37, a farmer from Telangana');
  assert.equal(parse('I live in Telangana and want PM Kisan').details, 'I live in Telangana');
  assert.equal(parse('messy').id, null);
  for (const item of context.catalogue) {
    assert.equal(parse(item.title_en).id, item.scheme_id, item.title_en);
  }
});

test('short pay periods refer only to the active amount question', () => {
  const {context} = browserPage();
  const run = code => vm.runInContext(code, context);
  assert.equal(run('periodReply("monthly")'), null);
  run('state.question = {period:true, quick_replies:[{text:"₹12,500 a month"}, {text:"₹12,500 a year"}]}');
  assert.equal(run('periodReply("per month")'), '₹12,500 a month');
  assert.equal(run('periodReply("that is yearly")'), '₹12,500 a year');
  assert.equal(run('periodReply("last year")'), null);
  assert.equal(run('periodReply("नहीं")'), null);
});
