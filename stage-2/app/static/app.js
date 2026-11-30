'use strict';
// Dossier screens. All text from the service is written with textContent, never as HTML.

const FIELDS = [
  ['legal_name', 'Legal name'], ['hq_city', 'Headquarters city'], ['ceo', 'Chief executive'],
  ['founded_year', 'Founded'], ['headcount_range', 'Headcount'], ['funding_total', 'Total funding'],
];
const LABELS = Object.fromEntries(FIELDS);
const PROVIDERS = {nimble: 'Nimble', tavily: 'Tavily', kernel: 'Kernel', browserbase: 'Browserbase'};
const KINDS = {own: 'Company site', filing: 'Filing registry', news: 'News report', aggregator: 'Aggregator'};
const STATUSES = {known: 'Known', contested: 'Contested', unknown: 'Unknown'};
const POLL_MS = 1500;

const session = {
  get token() { return localStorage.getItem('dossier.token'); },
  get name() { return localStorage.getItem('dossier.name') || ''; },
  start(data) {
    localStorage.setItem('dossier.token', data.token);
    localStorage.setItem('dossier.name', data.display_name);
  },
  end() {
    localStorage.removeItem('dossier.token');
    localStorage.removeItem('dossier.name');
  },
};

// ---------------------------------------------------------------- DOM and formatting

function h(tag, attributes, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else node.setAttribute(name, value === true ? '' : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

const testid = (id, attributes) => ({'data-testid': id, ...attributes});

function formatValue(field, value) {
  if (value === null || value === undefined) return 'Not established';
  if (field === 'funding_total') {
    return new Intl.NumberFormat('en-US', {style: 'currency', currency: 'USD', maximumFractionDigits: 0}).format(value);
  }
  if (field === 'headcount_range') {
    return `${String(value).replace(/\d+/g, (n) => Number(n).toLocaleString('en-US')).replace('-', '–')} employees`;
  }
  return String(value);
}

function formatTime(text) {
  const moment = new Date(text);
  if (Number.isNaN(moment.getTime())) return String(text);
  const written = new Intl.DateTimeFormat('en-GB', {
    day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'UTC',
  }).format(moment);
  return `${written} UTC`;
}

const timeElement = (text) => h('time', {datetime: text, title: text}, formatTime(text));

// Only web addresses become links; anything else is shown as text.
function sourceLink(url) {
  const safe = /^https?:\/\//i.test(url);
  return h('a', {href: safe ? url : undefined, class: 'source', rel: 'noreferrer noopener'}, url);
}

const badge = (kind, text, attributes) => h('span', {class: `badge is-${kind}`, ...attributes}, text);

function notice(kind, title, text, attributes, ...actions) {
  return h('div', {class: `notice is-${kind}`, role: kind === 'refused' || kind === 'failed' ? 'alert' : 'status', ...attributes},
    h('strong', null, title), ' ', h('span', null, text), actions);
}

const loading = (text) => h('p', {class: 'loading', role: 'status'}, text);

// While a retry is in flight the outcome is still unknown: that notice stays until an answer.
function sending(messages, text, retrying) {
  const unknown = retrying ? messages.querySelector('.notice.is-uncertain') : null;
  messages.replaceChildren(...[unknown, loading(text)].filter(Boolean));
}

// ---------------------------------------------------------------- requests

// status 0 means no answer arrived: the outcome is unknown.
async function api(method, path, {body, key} = {}) {
  const headers = {Accept: 'application/json'};
  const token = session.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (key) headers['Idempotency-Key'] = key;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 10000);
  try {
    const response = await fetch(path, {method, headers, body, signal: controller.signal, cache: 'no-store'});
    const text = await response.text();
    let data = null;
    try { data = JSON.parse(text); } catch { data = null; }
    return {status: response.status, data};
  } catch {
    return {status: 0, data: null};
  } finally {
    clearTimeout(timer);
  }
}

const succeeded = (answer) => answer.status >= 200 && answer.status < 300 && answer.data !== null;
const refused = (answer) => answer.status >= 400 && answer.status < 500;
const refusal = (answer) => (answer.data && answer.data.error && answer.data.error.message) || `The service answered ${answer.status}.`;

function newKey() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('');
}

function signIn() {
  session.end();
  location.replace(`/login?next=${encodeURIComponent(location.pathname)}`);
}

// ---------------------------------------------------------------- frame

function header(path) {
  const link = (href, text) => h('a', {href, 'aria-current': path === href ? 'page' : undefined}, text);
  const account = session.token
    ? [h('span', testid('current-user', {class: 'who'}), 'Signed in as ', h('strong', null, session.name)),
      h('button', testid('logout-button', {type: 'button', class: 'quiet', onclick: () => { session.end(); location.assign('/login'); }}), 'Log out')]
    : [link('/login', 'Log in'), link('/signup', 'Sign up')];
  document.getElementById('top').replaceChildren(h('div', {class: 'bar'},
    h('a', {href: '/', class: 'brand'}, 'Dossier'),
    h('nav', {'aria-label': 'Main'}, link('/', 'Companies'), link('/contested', 'Contested fields')),
    h('div', {class: 'account'}, account)));
}

function page(title, ...children) {
  document.title = `${title} · Dossier`;
  document.getElementById('main').replaceChildren(...children);
}

// ---------------------------------------------------------------- signup and login

function authScreen(kind) {
  const signup = kind === 'signup';
  const input = (name, label, type, autocomplete) => h('div', {class: 'control'},
    h('label', {for: `${kind}-${name}`}, label),
    h('input', testid(`${kind}-${name}`, {id: `${kind}-${name}`, name, type, autocomplete, spellcheck: 'false'})));
  const inputs = [
    input('email', 'Email', 'email', 'email'),
    input('password', signup ? 'Password (at least 8 characters)' : 'Password', 'password', signup ? 'new-password' : 'current-password'),
    signup ? input('display-name', 'Display name', 'text', 'name') : null,
  ];
  const messages = h('div');
  const submit = h('button', testid(`${kind}-submit`, {type: 'submit'}), signup ? 'Create account' : 'Log in');
  let busy = false;
  const form = h('form', {class: 'card narrow', novalidate: true, onsubmit: async (event) => {
    event.preventDefault();
    if (busy) return;
    busy = true;
    const read = (name) => document.getElementById(`${kind}-${name}`).value;
    const body = {email: read('email'), password: read('password')};
    if (signup) body.display_name = read('display-name');
    messages.replaceChildren(loading(signup ? 'Creating your account…' : 'Logging in…'));
    submit.setAttribute('aria-disabled', 'true'); // stays focusable, unlike `disabled`
    const answer = await api('POST', `/auth/${kind}`, {body: JSON.stringify(body)});
    busy = false;
    submit.removeAttribute('aria-disabled');
    if (succeeded(answer)) {
      session.start(answer.data);
      const next = new URL(new URLSearchParams(location.search).get('next') || '/', location.origin);
      location.assign(next.origin === location.origin && !/^\/(login|signup)/.test(next.pathname) ? next.pathname : '/');
      return;
    }
    const text = refused(answer) ? refusal(answer) : 'The service did not answer. Please try again.';
    messages.replaceChildren(notice('refused', signup ? 'Sign-up failed.' : 'Login failed.', text, testid('auth-error')));
  }}, inputs, messages, submit,
    h('p', {class: 'muted'}, signup ? 'Already registered? ' : 'New here? ',
      h('a', {href: signup ? '/login' : '/signup'}, signup ? 'Log in' : 'Create an account')));
  page(signup ? 'Sign up' : 'Log in', h('h1', null, signup ? 'Create your account' : 'Log in'), form);
}

// ---------------------------------------------------------------- dossier list

async function allDossiers(query) {
  const items = [];
  for (let offset = 0; ; offset += 200) {
    const search = new URLSearchParams({q: query, limit: '200', offset: String(offset)});
    const answer = await api('GET', `/dossiers?${search}`);
    if (!succeeded(answer)) return {answer};
    items.push(...answer.data.dossiers);
    if (!answer.data.has_more || !answer.data.dossiers.length) return {items, answer};
  }
}

function listScreen() {
  const results = h('div', null, loading('Loading companies…'));
  const messages = h('div');
  const domain = h('input', testid('research-domain', {id: 'research-domain', type: 'text', autocomplete: 'off', autocapitalize: 'none', spellcheck: 'false', placeholder: 'acme-robotics.com'}));
  const submit = h('button', testid('research-submit', {type: 'submit'}), 'Research company');
  let attempt = null; // the request to repeat while its outcome is unknown
  let busy = false;
  const research = h('form', {class: 'card', novalidate: true, onsubmit: async (event) => {
    event.preventDefault();
    if (busy) return;
    const body = JSON.stringify({domain: domain.value});
    const retrying = Boolean(attempt) && attempt.body === body;
    if (!retrying) attempt = {key: newKey(), body};
    busy = true;
    submit.setAttribute('aria-disabled', 'true');
    sending(messages, 'Sending your request…', retrying);
    const answer = await api('POST', '/dossiers', attempt);
    busy = false;
    submit.removeAttribute('aria-disabled');
    if (succeeded(answer)) {
      attempt = null;
      messages.replaceChildren(notice('success', 'Done.', 'Opening the dossier…'));
      if (answer.status === 202) sessionStorage.setItem('dossier.flash', 'Research started.');
      location.assign(`/dossiers/${encodeURIComponent(answer.data.domain)}`);
    } else if (answer.status === 401) {
      signIn();
    } else if (refused(answer)) {
      attempt = null;
      messages.replaceChildren(notice('refused', 'Request refused.', `Enter a company domain such as acme-robotics.com. (${refusal(answer)})`, testid('research-error')));
    } else {
      messages.replaceChildren(notice('uncertain', 'Outcome unknown.', 'No answer arrived, so the research may or may not have started. Press “Research company” again to retry safely; it will not start twice.', testid('research-uncertain')));
    }
  }},
    h('label', {for: 'research-domain'}, 'Company web domain'),
    h('div', {class: 'row'}, domain, submit), messages);

  let latest = 0;
  let wait;
  const search = h('input', testid('dossier-search', {id: 'dossier-search', type: 'search', autocomplete: 'off', oninput: () => {
    clearTimeout(wait);
    latest += 1; // an answer to an earlier search is now out of date
    wait = setTimeout(show, 150);
  }}));

  async function show() {
    const mine = ++latest;
    const query = search.value;
    const {items, answer} = await allDossiers(query);
    if (mine !== latest) return;
    if (answer.status === 401) { signIn(); return; }
    if (!items) {
      results.replaceChildren(notice('failed', 'Could not load companies.', 'Check your connection.', null,
        h('button', {type: 'button', class: 'quiet', onclick: show}, 'Try again')));
    } else if (!items.length) {
      results.replaceChildren(h('div', testid('empty-dossiers', {class: 'empty'}),
        h('strong', null, query ? 'No company matches your search.' : 'No dossiers yet.'),
        h('p', null, query ? 'Try part of a domain or legal name.' : 'Enter a company domain above to start the first one.')));
    } else {
      results.replaceChildren(h('div', testid('dossier-list', {class: 'list'}), items.map((item) =>
        h('a', testid(`dossier-item-${item.domain}`, {class: 'item', href: `/dossiers/${encodeURIComponent(item.domain)}`, 'data-state': item.state}),
          h('span', {class: 'item-main'},
            h('strong', null, item.legal_name || item.domain),
            h('span', {class: 'muted'}, item.legal_name ? item.domain : 'Legal name not established')),
          h('span', {class: 'item-side'}, badge(item.state, item.state),
            h('span', {class: 'muted'}, item.researched_at ? ['Researched ', timeElement(item.researched_at)] : 'Not yet researched'))))));
    }
  }

  page('Companies',
    h('h1', null, 'Company dossiers'),
    h('p', {class: 'lead'}, 'Six facts about a company, each with the sources that state it.'),
    research,
    h('section', {'aria-labelledby': 'all-heading'},
      h('h2', {id: 'all-heading'}, 'All companies'),
      h('div', {class: 'control'}, h('label', {for: 'dossier-search'}, 'Search by domain or legal name'), search),
      results));
  show();
}

// ---------------------------------------------------------------- reading one dossier

function normalised(raw) {
  return raw.trim().toLowerCase().replace(/\.$/, '').replace(/^www\./, '');
}

// Reads a dossier now, on demand, and every 1.5 s while it is building.
// Latest read wins: an answer older than one already shown is dropped.
function dossierReader(domain, view) {
  let issued = 0;
  let applied = 0;
  let shown = null;
  let timer = null;
  const poll = (wanted) => {
    if (wanted && !timer) timer = setInterval(read, POLL_MS);
    if (!wanted && timer) { clearInterval(timer); timer = null; }
  };
  async function read() {
    const mine = ++issued;
    const answer = await api('GET', `/dossiers/${encodeURIComponent(domain)}`);
    if (mine <= applied) return false;
    if (answer.status === 401) { signIn(); return false; }
    if (answer.status === 404 || answer.status === 422) {
      applied = mine; shown = null; poll(false); view.missing(); return true;
    }
    if (!succeeded(answer)) { view.failed(shown !== null); return false; }
    applied = mine;
    const text = JSON.stringify(answer.data);
    view.recovered();
    if (text !== shown) { shown = text; view.show(answer.data); } // unchanged data keeps focus in place
    poll(answer.data.state === 'building');
    return true;
  }
  return {
    read,
    // A write succeeded: reads sent before it must not be shown any more.
    barrier() { applied = issued; shown = null; },
    follow() { poll(true); },
  };
}

function notFound(domain) {
  return h('div', testid('dossier-not-found', {class: 'empty'}),
    h('strong', null, 'No dossier for this domain.'),
    h('p', null, `Nothing has been researched for ${domain}. `, h('a', {href: '/'}, 'Research a company')));
}

function fieldCard(name, field) {
  const status = field.status;
  const citations = field.citations.map((citation, index) => h('figure', testid(`citation-${name}-${index + 1}`, {class: 'citation', 'data-provider': citation.provider}),
    h('blockquote', null, citation.excerpt),
    h('figcaption', null, sourceLink(citation.url), h('span', {class: 'tag'}, `via ${PROVIDERS[citation.provider] || citation.provider}`))));
  return h('section', testid(`field-${name}`, {class: `field is-${status}`, 'data-status': status, 'aria-labelledby': `label-${name}`}),
    h('div', {class: 'field-main'},
      h('h2', {id: `label-${name}`}, LABELS[name]),
      field.value === null ? h('p', {class: 'value none'}, 'Not established')
        : h('p', testid(`field-value-${name}`, {class: 'value', 'data-value': String(field.value)}), formatValue(name, field.value)),
      status === 'contested' ? badge(status, STATUSES[status], testid(`field-contested-${name}`)) : badge(status, STATUSES[status] || status),
      status === 'contested' ? h('p', {class: 'muted'}, 'Sources disagree. The value shown is the highest ranked.') : null),
    h('div', {class: 'field-sources'},
      h('div', testid(`field-citations-${name}`), citations),
      citations.length ? null : h('p', {class: 'muted'}, 'No source states this.')));
}

function dossierScreen(domain) {
  const content = h('div', null, loading('Loading the dossier…'));
  const readError = h('div');
  const messages = h('div');
  const summary = h('div', {class: 'summary'});
  const refreshButton = h('button', testid('dossier-refresh', {type: 'button'}), 'Refresh research');
  const reloadButton = h('button', testid('dossier-reload', {type: 'button', class: 'quiet'}), 'Reload');
  const evidenceLink = h('a', testid('dossier-evidence-link', {href: `/dossiers/${encodeURIComponent(domain)}/evidence`}), 'View all evidence');
  const actions = h('div', {class: 'row actions'}, refreshButton, reloadButton, evidenceLink);
  // Reload is always available; the rest needs a dossier.
  const available = (present) => { refreshButton.hidden = !present; evidenceLink.hidden = !present; };
  const reader = dossierReader(domain, {
    show(data) {
      available(true);
      summary.replaceChildren(
        h('p', null, 'State ', badge(data.state, data.state, testid('dossier-state', {role: 'status'}))),
        h('p', null, 'Spent ', h('strong', testid('dossier-spent', {'data-units': String(data.spent_units)}), `${Number(data.spent_units).toLocaleString('en-US')} units`)),
        data.researched_at ? h('p', testid('dossier-researched-at'), 'Researched ', timeElement(data.researched_at))
          : h('p', {class: 'muted'}, 'Not yet researched'));
      content.replaceChildren(
        ...[data.state === 'building' ? notice('building', 'Research in progress.', data.researched_at ? 'The fields below are from the last completed research and will update by themselves.' : 'This page will update by itself.') : null,
          data.state === 'failed' ? notice('failed', 'The last research failed.', 'No source could be reached. Refresh to try again.') : null,
          h('div', {class: 'fields'}, FIELDS.map(([name]) => fieldCard(name, data.fields[name])))].filter(Boolean));
    },
    missing() { available(false); summary.replaceChildren(); readError.replaceChildren(); content.replaceChildren(notFound(domain)); },
    failed(haveData) {
      readError.replaceChildren(notice('failed', 'Could not read the dossier.', haveData ? 'What you see may be out of date. Press Reload.' : 'Press Reload to try again.'));
      if (!haveData) content.replaceChildren();
    },
    recovered() { readError.replaceChildren(); },
  });
  let attempt = null;
  let busy = false;
  refreshButton.addEventListener('click', async () => {
    if (busy) return;
    const retrying = Boolean(attempt);
    if (!retrying) attempt = {key: newKey()};
    busy = true;
    refreshButton.setAttribute('aria-disabled', 'true');
    sending(messages, 'Asking for a refresh…', retrying);
    const answer = await api('POST', `/dossiers/${encodeURIComponent(domain)}/refresh`, attempt);
    busy = false;
    refreshButton.removeAttribute('aria-disabled');
    if (succeeded(answer)) {
      attempt = null;
      messages.replaceChildren(notice('success', 'Refresh accepted.', 'The dossier below follows the research.'));
      reader.barrier();
      if (answer.status === 202) reader.follow();
      reader.read();
    } else if (answer.status === 401) {
      signIn();
    } else if (refused(answer)) {
      attempt = null;
      messages.replaceChildren(notice('refused', 'Refresh refused.', refusal(answer), testid('refresh-error')));
    } else {
      messages.replaceChildren(notice('uncertain', 'Outcome unknown.', 'No answer arrived, so the refresh may or may not have started. Press “Refresh research” again to retry safely; it will not start twice.', testid('refresh-uncertain')));
    }
  });
  reloadButton.addEventListener('click', () => reader.read());
  const flash = sessionStorage.getItem('dossier.flash');
  if (flash) { sessionStorage.removeItem('dossier.flash'); messages.replaceChildren(notice('success', flash, '')); }
  available(false);
  page(domain,
    h('p', {class: 'crumb'}, h('a', {href: '/'}, '← All companies')),
    h('h1', testid('dossier-domain'), domain),
    summary, actions, messages, readError, content);
  reader.read();
}

// ---------------------------------------------------------------- evidence

function candidateCard(name, candidate, index) {
  const published = candidate.published_at || '';
  return h('article', testid(`candidate-${name}-${index + 1}`, {
    class: `candidate${candidate.selected ? ' is-selected' : ''}`, 'data-value': String(candidate.value),
    'data-provider': candidate.provider, 'data-kind': candidate.kind || '', 'data-url': candidate.url,
    'data-published-at': published, 'data-selected': candidate.selected ? 'true' : 'false'}),
  h('div', {class: 'candidate-head'}, h('strong', {class: 'value small'}, formatValue(name, candidate.value)),
    candidate.selected ? badge('success', 'Selected') : badge('unknown', 'Not selected')),
  h('blockquote', null, candidate.excerpt),
  h('p', {class: 'meta'},
    h('span', {class: 'tag'}, candidate.kind ? KINDS[candidate.kind] || candidate.kind : 'Imported, kind not recorded'),
    h('span', {class: 'tag'}, published ? ['Published ', timeElement(published)] : 'No publication date'),
    h('span', {class: 'tag'}, `via ${PROVIDERS[candidate.provider] || candidate.provider}`),
    candidate.retrieved_at ? h('span', {class: 'tag'}, 'Retrieved ', timeElement(candidate.retrieved_at)) : null),
  h('p', null, sourceLink(candidate.url)));
}

function evidenceScreen(domain) {
  const content = h('div', null, loading('Loading the evidence…'));
  const readError = h('div');
  const reader = dossierReader(domain, {
    show(data) {
      content.replaceChildren(
        ...[data.state === 'building' ? notice('building', 'Research in progress.', 'This page will update by itself.') : null,
          data.state === 'failed' ? notice('failed', 'The last research failed.', 'Evidence shown is from earlier research, if any.') : null].filter(Boolean),
        ...FIELDS.map(([name, label]) => {
          const candidates = data.fields[name].candidates || [];
          return h('section', {class: 'evidence', 'aria-labelledby': `label-${name}`},
            h('h2', {id: `label-${name}`}, label, ' ', badge(data.fields[name].status, STATUSES[data.fields[name].status])),
            h('div', testid(`evidence-${name}`, {class: 'candidates'}),
              candidates.length ? candidates.map((c, i) => candidateCard(name, c, i))
                : h('p', testid(`evidence-empty-${name}`, {class: 'empty'}), 'No source states this.')));
        }));
    },
    missing() { readError.replaceChildren(); content.replaceChildren(notFound(domain)); },
    failed(haveData) {
      readError.replaceChildren(notice('failed', 'Could not read the evidence.', '', null,
        h('button', {type: 'button', class: 'quiet', onclick: () => reader.read()}, 'Try again')));
      if (!haveData) content.replaceChildren();
    },
    recovered() { readError.replaceChildren(); },
  });
  page(`Evidence for ${domain}`,
    h('p', {class: 'crumb'}, h('a', {href: `/dossiers/${encodeURIComponent(domain)}`}, '← Back to the dossier')),
    h('h1', null, 'Evidence'), h('p', {class: 'lead'}, domain,
      '. Every value a source states, best ranked first: company sites and filings, then news, then aggregators; newer first.'),
    readError, content);
  reader.read();
}

// ---------------------------------------------------------------- contested fields

async function contestedScreen() {
  const content = h('div', null, loading('Looking for disagreements…'));
  page('Contested fields', h('h1', null, 'Contested fields'),
    h('p', {class: 'lead'}, 'Fields where sources state different values.'), content);
  const fail = (status) => {
    if (status === 401) { signIn(); return; }
    content.replaceChildren(notice('failed', 'Could not load the contested fields.', '', null,
      h('button', {type: 'button', class: 'quiet', onclick: contestedScreen}, 'Try again')));
  };
  const {items, answer} = await allDossiers('');
  if (!items) { fail(answer.status); return; }
  const dossiers = new Array(items.length);
  let next = 0;
  let broken = null;
  await Promise.all(Array.from({length: 6}, async () => {
    while (next < items.length && broken === null) {
      const index = next++;
      const read = await api('GET', `/dossiers/${encodeURIComponent(items[index].domain)}`);
      if (succeeded(read)) dossiers[index] = read.data;
      else if (read.status !== 404) broken = read.status;
    }
  }));
  if (broken !== null) { fail(broken); return; }
  const entries = [];
  for (const dossier of dossiers.filter(Boolean)) {
    for (const [name, label] of FIELDS) {
      const field = dossier.fields[name];
      if (field.status !== 'contested') continue;
      const values = [...new Set((field.candidates || []).map((c) => c.value))];
      entries.push(h('a', testid(`contested-item-${dossier.domain}-${name}`, {class: 'item contested-item', href: `/dossiers/${encodeURIComponent(dossier.domain)}/evidence`, 'data-value': String(field.value)}),
        h('span', {class: 'item-main'}, h('strong', null, dossier.domain),
          h('span', null, label, ' ', h('code', null, name))),
        h('span', {class: 'values'}, values.map((value) => h('span', {class: `choice${value === field.value ? ' is-selected' : ''}`},
          formatValue(name, value), value === field.value ? h('em', null, ' (selected)') : null)))));
    }
  }
  content.replaceChildren(entries.length ? h('div', testid('contested-list', {class: 'list'}), entries)
    : h('div', testid('empty-contested', {class: 'empty'}), h('strong', null, 'Nothing is contested.'),
      h('p', null, 'Every established field has a single value across its sources.')));
}

// ---------------------------------------------------------------- routing

function route() {
  const path = location.pathname;
  header(path);
  if (path === '/login' || path === '/signup') { authScreen(path.slice(1)); return; }
  if (!session.token) { signIn(); return; }
  const parts = path.split('/');
  if (path === '/') listScreen();
  else if (path === '/contested') contestedScreen();
  else if (parts[1] === 'dossiers' && parts[2]) {
    let domain = parts[2];
    try { domain = decodeURIComponent(domain); } catch { /* shown as written */ }
    domain = normalised(domain);
    if (parts[3] === 'evidence') evidenceScreen(domain);
    else dossierScreen(domain);
  }
}

route();
