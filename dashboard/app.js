(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let bearer = '';
  let base = '';
  const el = (tag, className, value) => { const node = document.createElement(tag); if (className) node.className = className; if (value !== undefined) node.textContent = String(value); return node; };
  const setConnection = (text) => { $('connection').textContent = text; };
  function apiUrl(path) { return `${base}${path}`; }
  async function request(path, options = {}) {
    const headers = new Headers(options.headers || {});
    headers.set('Authorization', `Bearer ${bearer}`);
    if (options.body) headers.set('Content-Type', 'application/json');
    const response = await fetch(apiUrl(path), { ...options, headers, cache: 'no-store', credentials: 'omit', redirect: 'error' });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    return data;
  }
  function renderStats(data) {
    const root = $('stats'); root.replaceChildren();
    const items = [['Regions', data.region_count], ['Servers', data.server_count], ['Open incidents', data.open_incident_count], ['Active players', (data.regions || []).reduce((n, r) => n + Number(r.active_players || 0), 0)], ['Active matches', (data.regions || []).reduce((n, r) => n + Number(r.active_matches || 0), 0)], ['Recovery states', Object.values(data.recovery_state_counts || {}).reduce((a,b) => a + Number(b || 0), 0)]];
    for (const [label, value] of items) { const card = el('div','stat'); card.append(el('span','',label),el('strong','',value ?? 0)); root.append(card); }
  }
  function renderRegions(data) {
    const root = $('regions'); root.replaceChildren();
    const regions = Array.isArray(data.regions) ? data.regions : [];
    const servers = Array.isArray(data.servers) ? data.servers : [];
    for (const region of regions) {
      const card = el('article','region'); card.append(el('h3','',region.region),el('p','muted',`${region.server_count} servers · ${region.active_players || 0} players · ${region.active_matches || 0} matches`));
      for (const server of servers.filter(s => s.region === region.region)) {
        const item = el('div','server'); const top = el('div','server-top'); top.append(el('strong','',server.server_id),el('span','status',server.status)); item.append(top);
        item.append(el('p','',`Latency: ${server.latency_ms ?? '—'} ms · CPU: ${server.cpu_percent ?? '—'}% · Memory: ${server.memory_percent ?? '—'}%`));
        item.append(el('small','',`Players: ${server.active_players ?? 0} · Matches: ${server.active_matches ?? 0} · Heartbeat age: ${server.heartbeat_age_seconds ?? '—'} s`)); card.append(item);
      }
      root.append(card);
    }
    if (!regions.length) root.append(el('p','muted','No region telemetry available.'));
  }
  function renderAudit(data) {
    const root = $('audit'); root.replaceChildren(); const events = Array.isArray(data.events) ? data.events : [];
    if (!events.length) { root.append(el('p','muted','No administrative events recorded.')); return; }
    const table = el('table'); const head = el('thead'); const tr = el('tr');
    for (const title of ['Time','Operator','Action','Region','Server','Outcome','Detail']) tr.append(el('th','',title));
    head.append(tr); table.append(head); const body = el('tbody');
    for (const event of events) { const row = el('tr'); const values = [event.occurred_at ? new Date(Number(event.occurred_at)*1000).toLocaleString() : '—',event.admin_id,event.action,event.region,event.server_id,event.outcome,event.detail_code]; for (const value of values) row.append(el('td','',value ?? '—')); body.append(row); }
    table.append(body); root.append(table);
  }
  async function refresh() {
    if (!bearer) return;
    try { const [fleet, audit] = await Promise.all([request('/v1/admin/fleet'), request('/v1/admin/audit')]); renderStats(fleet); renderRegions(fleet); renderAudit(audit); setConnection('Connected'); }
    catch (error) { setConnection('Connection error'); $('actionStatus').textContent = error.message; }
  }
  $('connect').addEventListener('click', async () => {
    const rawBase = $('apiBase').value.trim(); const parsed = new URL(rawBase || window.location.origin, window.location.origin);
    if (!['http:','https:'].includes(parsed.protocol) || parsed.username || parsed.password || parsed.search || parsed.hash) { setConnection('Invalid API URL'); return; }
    if (window.location.protocol === 'https:' && parsed.protocol !== 'https:') { setConnection('HTTPS required'); return; }
    const token = $('token').value; if (token.length < 32) { setConnection('Invalid token'); return; }
    base = parsed.origin + parsed.pathname.replace(/\/$/, ''); bearer = token; $('token').value = '';
    await refresh();
  });
  $('clear').addEventListener('click', () => { bearer = ''; base = ''; $('token').value = ''; $('stats').replaceChildren(); $('regions').replaceChildren(el('p','muted','Session cleared.')); $('audit').replaceChildren(); setConnection('Disconnected'); });
  $('refresh').addEventListener('click', refresh);
  $('execute').addEventListener('click', async () => {
    const action = $('actionName').value, region = $('actionRegion').value.trim(), server_id = $('actionServer').value.trim();
    if (!bearer || !region || !server_id) { $('actionStatus').textContent = 'Connect and provide a region and server ID.'; return; }
    if (!window.confirm(`Confirm ${action} for ${server_id} in ${region}?`)) return;
    try { const result = await request('/v1/admin/actions',{method:'POST',headers:{'X-Admin-Id':$('adminId').value.trim()},body:JSON.stringify({action,region,server_id})}); $('actionStatus').textContent = `Action ${result.status}: ${result.action} · ${result.server_id}`; await refresh(); }
    catch (error) { $('actionStatus').textContent = `Action failed: ${error.message}`; }
  });
})();
