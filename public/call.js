// Talks to the project's server. Some hosts, such as Vercel, only serve files: there, the same server code runs in this browser instead.
let kind;
const remembered = () => { try { return localStorage.getItem('server') === 'here'; } catch { return false; } };
async function find() {
  if (remembered()) return 'here';
  const answer = await (await fetch('/api/where')).json().catch(() => null);
  if (answer?.server === 'there') return 'there';
  try { localStorage.setItem('server', 'here'); } catch { /* asked again next time */ }
  return 'here';
}
/** 'there' for a real server, 'here' for this browser. */
export const where = () => kind ??= find().catch(e => { kind = null; throw e; });
export async function call(path, init = {}) {
  if (await where() === 'there') return fetch(path, init);
  if (!navigator.onLine) throw new TypeError('No connection'); // behave as a real server would
  return (await import('/local/server.js')).handle(path, init);
}
where().then(k => { if (k === 'here') document.querySelector('.demo:not(#demo), .strip')?.append(' This online copy keeps everything in your own browser.'); }, () => {});
