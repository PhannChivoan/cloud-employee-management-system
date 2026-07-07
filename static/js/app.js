// ── Auth ──────────────────────────────────────────────────────────────────────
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
    } catch (e) { showToast('Network error: ' + e.message, 'error'); return null; }
}

function authGuard() { if (!getToken()) location.href = '/login'; }
function logout() { clearToken(); location.href = '/login'; }

// ── Legacy nav (kept for old templates that call initNav) ─────────────────────
function initNav() { /* handled by base.html DOMContentLoaded */ }

// ── User ──────────────────────────────────────────────────────────────────────
async function loadCurrentUser() {
    const res = await apiFetch('/auth/me');
    if (!res || !res.ok) return null;
    const user = await res.json();
    // Fallback: if the JWT-embedded employee is missing, fetch it directly
    if (!user.employee) {
        const empRes = await apiFetch('/employees/me');
        if (empRes && empRes.ok) user.employee = await empRes.json();
    }
    const name = user.employee ? `${user.employee.first_name} ${user.employee.last_name}` : user.email.split('@')[0];
    const ini = name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase();
    document.querySelectorAll('[data-user-name]').forEach(el => el.textContent = name);
    document.querySelectorAll('[data-user-role]').forEach(el => {
        el.textContent = user.role.charAt(0).toUpperCase() + user.role.slice(1);
    });
    const av = document.getElementById('header-avatar');
    if (av) {
        if (user.employee?.photo_url) {
            // photo_url in DB: "photos/uuid.ext"  →  serve at /uploads/photos/uuid.ext
            // strip any leading slashes or "uploads/" so we always build a clean URL
            const raw = user.employee.photo_url.replace(/^\/?(uploads\/)?/, '');
            av.innerHTML = `<img src="/uploads/${raw}" class="w-full h-full rounded-full object-cover" alt="${name}" onerror="this.parentElement.textContent='${ini}'"/>`;
        } else {
            av.textContent = ini;
        }
    }
    return user;
}

// ── Formatters ────────────────────────────────────────────────────────────────

// Local YYYY-MM-DD for a Date (NOT toISOString, which is UTC and can land on
// the wrong calendar day depending on the viewer's timezone offset).
function localDateStr(d = new Date()) {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

// Returns "YYYY-MM-DD" for the last day of the given LOCAL month.
// FIX: previously used new Date(year, month, 0).toISOString().slice(0,10),
// which builds the correct local date but then converts it to UTC before
// slicing — for any timezone ahead of UTC (e.g. UTC+7) this silently rolls
// the result back a day (returned the 29th for June instead of the 30th).
// That caused queries like `end_date=<that value>` to exclude *today's*
// attendance row, making the attendance table/clock-widget look empty or
// reset to "not clocked in" even when a session was open or completed.
function lastDayOfMonth(year, month) {
    return localDateStr(new Date(year, month, 0));
}

// Parses a server timestamp as UTC even if the JSON string has no
// 'Z'/offset suffix (FastAPI's datetime.utcnow() is naive UTC, and some
// serializations omit the zone marker). Without this, `new Date(str)`
// treats the string as local time and every displayed hour is off by your
// UTC offset.
function parseServerUTC(str) {
    if (!str) return null;
    const s = String(str).trim();
    if (/[Zz]|[+-]\d{2}:?\d{2}$/.test(s)) return new Date(s); // already has a zone
    return new Date(s.replace(' ', 'T') + 'Z');
}

function fmtDate(d) {
    if (!d) return '—';
    try { return new Date(d).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' }); }
    catch { return '—'; }
}
function fmtTime(d) {
    return d ? `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}` : '—';
}
function fmtCurrency(n) {
    if (n == null) return '$0.00';
    return '$' + Number(n).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}
function fmtNum(n) { return n == null ? '0' : Number(n).toLocaleString(); }
function initials(name) { return (name || '').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2); }

function statusBadge(status) {
    const map = {
        active:'bg-green-100 text-green-700', inactive:'bg-gray-100 text-gray-600',
        'on leave':'bg-orange-100 text-orange-700', pending:'bg-yellow-100 text-yellow-700',
        approved:'bg-green-100 text-green-700', rejected:'bg-red-100 text-red-700',
        paid:'bg-green-100 text-green-700', draft:'bg-blue-100 text-blue-700',
        open:'bg-green-100 text-green-700', closed:'bg-gray-100 text-gray-600',
        present:'bg-green-100 text-green-700', absent:'bg-red-100 text-red-700',
        late:'bg-orange-100 text-orange-700', completed:'bg-green-100 text-green-700',
        cancelled:'bg-gray-100 text-gray-600', interview:'bg-blue-100 text-blue-700',
        offered:'bg-purple-100 text-purple-700', hired:'bg-green-100 text-green-700',
        enrolled:'bg-blue-100 text-blue-700', screening:'bg-purple-100 text-purple-700',
    };
    const s = (status || '').toLowerCase();
    return `<span class="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${map[s] || 'bg-gray-100 text-gray-600'}">${status || '—'}</span>`;
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg, type = 'success') {
    const colors = { success: 'bg-green-600', error: 'bg-red-600', warning: 'bg-orange-500', info: 'bg-blue-600' };
    const icons = { success: 'check_circle', error: 'error', warning: 'warning', info: 'info' };
    const el = document.createElement('div');
    el.className = `fixed bottom-6 right-6 z-[9999] ${colors[type] || colors.success} text-white px-4 py-3 rounded-xl shadow-xl text-sm font-medium flex items-center gap-2`;
    el.innerHTML = `<span class="material-symbols-outlined text-[18px]">${icons[type] || 'check_circle'}</span>${msg}`;
    document.body.appendChild(el);
    setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity 0.3s'; setTimeout(() => el.remove(), 300); }, 3200);
}

// ── Modals ────────────────────────────────────────────────────────────────────
function openModal(id) {
    const m = document.getElementById(id);
    if (!m) return;
    m.style.display = 'flex';
    m.classList.remove('hidden');
    m.classList.add('open');
}
function closeModal(id) {
    const m = document.getElementById(id);
    if (!m) return;
    m.style.display = 'none';
    m.classList.remove('open');
    m.classList.add('hidden');
}
document.addEventListener('click', e => {
    if (e.target.classList.contains('modal-backdrop')) closeModal(e.target.id);
});