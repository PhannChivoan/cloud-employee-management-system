// ── Auth ─────────────────────────────────────────────────────────────────────
const EMS_TOKEN = 'ems_token';

function getToken() { return localStorage.getItem(EMS_TOKEN); }
function setToken(t) { localStorage.setItem(EMS_TOKEN, t); }
function clearToken() { localStorage.removeItem(EMS_TOKEN); localStorage.removeItem('ems_user'); }

async function apiFetch(path, opts = {}) {
    const token = getToken();
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (token) headers['Authorization'] = 'Bearer ' + token;
    try {
        const res = await fetch(path, { ...opts, headers });
        if (res.status === 401 && path !== '/auth/login') { clearToken(); location.href = '/login'; return null; }
        return res;
    } catch (e) {
        showToast('Network error: ' + e.message, 'error');
        return null;
    }
}

function authGuard() { if (!getToken()) location.href = '/login'; }

function logout() { clearToken(); location.href = '/login'; }

// ── Navigation ────────────────────────────────────────────────────────────────
const NAV_MAP = {
    'Dashboard':    '/dashboard',
    'Directory':    '/directory',
    'Departments':  '/departments',
    'Onboarding':   '/onboarding',
    'Attendance':   '/attendance',
    'Leave':        '/leave',
    'Payroll':      '/payroll',
    'Performance':  '/performance',
    'Recruitment':  '/recruitment',
    'Training':     '/training',
    'Org Chart':    '/org-chart',
    'Documents':     '/documents',
    'Benefits':      '/benefits',
    'Reports':       '/reports',
    'Settings':      '/settings',
    'Notifications': '/notifications',
    'Profile':       '/profile',
    'Support':       '#',
    'Sign Out':      '#',
};

function _navLabel(anchor) {
    // Try to find a span that is NOT a material icon
    const labelSpan = Array.from(anchor.querySelectorAll('span'))
        .find(s => !s.classList.contains('material-symbols-outlined'));
    if (labelSpan) return labelSpan.textContent.trim();

    // Fallback: clone, strip icon spans, read remaining text
    const clone = anchor.cloneNode(true);
    clone.querySelectorAll('.material-symbols-outlined').forEach(s => s.remove());
    return clone.textContent.trim();
}

function initNav() {
    const currentPath = window.location.pathname;

    document.querySelectorAll('nav a, aside a').forEach(a => {
        const text = _navLabel(a);
        if (!(text in NAV_MAP)) return;

        if (text === 'Sign Out') {
            a.href = '#';
            a.addEventListener('click', e => { e.preventDefault(); logout(); });
            return;
        }

        const url = NAV_MAP[text];
        if (url !== '#') a.href = url;

        // Highlight active item
        if (url !== '#' && currentPath === url) {
            a.classList.remove('text-secondary', 'hover:bg-surface-container-high', 'hover:text-primary');
            a.classList.add('border-l-4', 'border-primary', 'text-primary', 'font-bold', 'bg-secondary-container/30');
        }
    });
}

async function loadCurrentUser() {
    const res = await apiFetch('/auth/me');
    if (!res || !res.ok) return null;
    const user = await res.json();
    const name = user.employee
        ? `${user.employee.first_name} ${user.employee.last_name}`
        : user.email.split('@')[0];
    document.querySelectorAll('[data-user-name]').forEach(el => el.textContent = name);
    document.querySelectorAll('[data-user-role]').forEach(el => {
        el.textContent = user.role.charAt(0).toUpperCase() + user.role.slice(1);
    });
    return user;
}

// ── Formatters ────────────────────────────────────────────────────────────────
function fmtDate(d) {
    if (!d) return '—';
    return new Date(d).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

function fmtCurrency(n) {
    if (n == null) return '$0.00';
    return '$' + Number(n).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

function fmtNum(n) {
    if (n == null) return '0';
    return Number(n).toLocaleString();
}

function initials(name) {
    return (name || '').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);
}

function statusBadge(status) {
    const map = {
        active:     'bg-green-100 text-green-700',
        inactive:   'bg-gray-100 text-gray-600',
        'on leave': 'bg-orange-100 text-orange-700',
        pending:    'bg-yellow-100 text-yellow-700',
        approved:   'bg-green-100 text-green-700',
        rejected:   'bg-red-100 text-red-700',
        paid:       'bg-green-100 text-green-700',
        draft:      'bg-blue-100 text-blue-700',
        open:       'bg-green-100 text-green-700',
        closed:     'bg-gray-100 text-gray-600',
        present:    'bg-green-100 text-green-700',
        absent:     'bg-red-100 text-red-700',
        late:       'bg-orange-100 text-orange-700',
        completed:  'bg-green-100 text-green-700',
        cancelled:  'bg-gray-100 text-gray-600',
        interview:  'bg-blue-100 text-blue-700',
        offered:    'bg-purple-100 text-purple-700',
        hired:      'bg-green-100 text-green-700',
        enrolled:   'bg-blue-100 text-blue-700',
    };
    const s = (status || '').toLowerCase();
    const cls = map[s] || 'bg-gray-100 text-gray-600';
    return `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${cls}">${status || '—'}</span>`;
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg, type = 'success') {
    const color = type === 'error' ? 'bg-red-600' : type === 'warning' ? 'bg-orange-500' : 'bg-green-600';
    const toast = document.createElement('div');
    toast.className = `fixed bottom-6 right-6 z-[9999] ${color} text-white px-4 py-3 rounded-lg shadow-lg text-sm font-medium`;
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3500);
}

// ── Modal helpers ─────────────────────────────────────────────────────────────
function openModal(id) {
    const m = document.getElementById(id);
    if (m) { m.classList.remove('hidden'); m.classList.add('flex'); }
}

function closeModal(id) {
    const m = document.getElementById(id);
    if (m) { m.classList.add('hidden'); m.classList.remove('flex'); }
}

document.addEventListener('click', e => {
    if (e.target.classList.contains('modal-backdrop')) {
        e.target.classList.add('hidden');
        e.target.classList.remove('flex');
    }
});
