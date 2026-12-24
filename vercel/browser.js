// Runs this project's server code inside the visitor's browser, for hosts that only serve files, such as Vercel.
// The server code is the same. The database is real SQLite, kept on the visitor's own device.
import initSqlJs from 'sql.js/dist/sql-wasm-browser.js';

/** A plain stand-in for Response: browsers hide set-cookie on theirs. */
export class Response {
  constructor(body = null, { status = 200, headers = {} } = {}) { this.body = body; this.status = status; this.ok = status >= 200 && status < 300; this.headers = new Headers(headers); }
  async text() { return this.body === null ? '' : typeof this.body === 'string' ? this.body : new TextDecoder().decode(this.body); }
  async json() { return JSON.parse(await this.text()); }
  static json(data, init = {}) { const r = new Response(JSON.stringify(data), init); r.headers.set('content-type', 'application/json'); return r; }
}

// ---- the part of Cloudflare's database that the server uses, on top of SQLite
class Statement {
  constructor(db, sql, values = []) { Object.assign(this, { db, sql, values }); }
  bind(...values) { if (values.includes(undefined)) throw new TypeError('A database value is missing'); return new Statement(this.db, this.sql, values); }
  now() {
    const before = this.db.exec('SELECT total_changes()')[0].values[0][0], s = this.db.prepare(this.sql), results = [];
    try { s.bind(this.values.map(v => typeof v === 'boolean' ? +v : v)); while (s.step()) results.push(s.getAsObject()); } finally { s.free(); }
    return { results, success: true, meta: { changes: this.db.exec('SELECT total_changes()')[0].values[0][0] === before ? 0 : this.db.exec('SELECT changes()')[0].values[0][0] } };
  }
  async all() { return this.now(); }
  async run() { return this.now(); }
  async first(column) { const row = this.now().results[0]; return row === undefined ? null : column ? row[column] : row; }
}
const wrap = db => ({
  prepare: sql => new Statement(db, sql),
  async batch(list) { db.run('BEGIN'); try { const out = list.map(s => s.now()); db.run('COMMIT'); return out; } catch (e) { db.run('ROLLBACK'); throw e; } },
});

// ---- keeping it between visits and between tabs
const open = name => new Promise((yes, no) => { const r = indexedDB.open(name, 1); r.onupgradeneeded = () => r.result.createObjectStore('kv'); r.onsuccess = () => yes(r.result); r.onerror = () => no(r.error); });
const ask = (idb, mode, f) => new Promise((yes, no) => { const t = idb.transaction('kv', mode), r = f(t.objectStore('kv')); t.oncomplete = () => yes(r.result); t.onerror = t.onabort = () => no(t.error); });

export function serve(worker, schema, name, env = {}) {
  let ready, SQL, idb, db, version = null, jar = {}, queue = Promise.resolve();
  const settle = () => db.run('PRAGMA foreign_keys = ON');
  const start = () => ready ??= (async () => {
    SQL = await initSqlJs({ locateFile: () => '/local/sqlite.wasm' });
    try { idb = await open(name); } catch { idb = null; } // private windows may refuse: it then lasts until the page closes
  })().catch(e => { ready = null; throw e; });
  async function load() {
    const saved = idb && await ask(idb, 'readonly', s => s.get('version')).catch(() => null);
    if (db && (!idb || saved === version)) return;
    const old = saved && await ask(idb, 'readonly', s => s.get('data')); db?.close();
    db = new SQL.Database(old?.bytes); jar = old?.jar || {}; version = saved || null; if (!old) db.run(schema); settle();
    const jobs = []; await worker.scheduled?.({}, { ...env, DB: wrap(db) }, { waitUntil: p => jobs.push(p) }); await Promise.all(jobs); // clears out copies older than a day, as the server does every hour
  }
  async function save() {
    if (!idb) return; const next = crypto.randomUUID(), bytes = db.export(); settle();
    try { await ask(idb, 'readwrite', s => { s.put({ bytes, jar }, 'data'); return s.put(next, 'version'); }); version = next; } catch (e) { console.warn('Not kept for next time:', e); }
  }
  async function answer(path, init) {
    await start(); await load();
    const url = new URL(path, location.origin), headers = new Headers(init.headers), now = Date.now(), jobs = [], body = init.body ?? null, was = JSON.stringify(jar), count = () => db.exec('SELECT total_changes()')[0].values[0][0], before = count();
    for (const k of Object.keys(jar)) if (jar[k].until < now) delete jar[k];
    headers.set('cookie', Object.entries(jar).map(([k, c]) => `${k}=${c.value}`).join('; ')); headers.set('origin', url.origin); if (body !== null) headers.set('content-length', String(body.length ?? body.size ?? body.byteLength ?? 0));
    const req = { url: url.href, method: init.method || 'GET', headers, text: async () => body ?? '', json: async () => JSON.parse(body), arrayBuffer: async () => new globalThis.Response(body).arrayBuffer() };
    const res = await worker.fetch(req, { ...env, DB: wrap(db) }, { waitUntil: p => jobs.push(p), passThroughOnException() {} }); await Promise.allSettled(jobs);
    for (const c of res.headers.getSetCookie()) { const [, k, value] = /^([^=]+)=([^;]*)/.exec(c), age = +(/max-age=(\d+)/i.exec(c)?.[1] ?? 86400); if (age && value) jar[k] = { value, until: now + age * 1000 }; else delete jar[k]; }
    if (count() !== before || JSON.stringify(jar) !== was || !version) await save();
    return res;
  }
  // One request at a time, across every tab that has this site open.
  return (path, init = {}) => { const go = () => answer(path, init), run = () => navigator.locks ? navigator.locks.request(name, go) : go(); const p = queue.then(run, run); queue = p.catch(() => {}); return p; };
}
