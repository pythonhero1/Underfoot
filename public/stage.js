// Ties the scroll to the walk across the contract. Without 3D, still pictures of the same walk take its place.
import { split } from './split.js';
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
export async function story(text, doors) {
  const stage = $('#sky'), stops = $$('.scene'), soft = matchMedia('(prefers-reduced-motion: reduce)'), cover = $('#try'), strip = $('#strip');
  { const marks = split(text).map(([a, b]) => { const d = doors.find(d => a < d.b && b > d.a), i = document.createElement('i'); i.className = d ? d.level : ''; i.style.flexGrow = b - a; return i; }), man = document.createElement('b'); strip.append(...marks, man); }
  /** Where the story is, 0 to 5. -1 while other sections cover the scene. */
  const place = () => { const y = scrollY, h = innerHeight, end = stops[5].offsetTop, c = cover.offsetTop; if (y > c + 60 && y < end - h) return -1; if (y >= end - h) return 4 + Math.min(1, Math.max(0, (y - end + h * .7) / (h * 1.2))); for (let i = 4; i > 0; i--) { const s = stops[i].offsetTop; if (y > s - h) return i - 1 + Math.min(1, (y - s + h) / h); } return 0; };
  const near = p => { document.body.classList.toggle('away', p < 0); if (p < 0) return; document.body.dataset.at = Math.round(p); stops.forEach((s, i) => s.classList.toggle('on', Math.abs(p - i) < (i === 5 ? .24 : .28))); strip.style.setProperty('--at', p / 5); };
  let world, running = 0, last = 0, slow = 0; const canvas = document.createElement('canvas'); stage.append(canvas); document.body.classList.add('live');
  const pictures = () => { cancelAnimationFrame(running); world = null; canvas.remove(); stage.classList.add('flat'); const at = () => { const p = place(); near(p < 0 ? p : stage.dataset.at = Math.round(p)); }; at(); addEventListener('scroll', at, { passive: true }); addEventListener('resize', at); };
  const draw = () => { if (!world || !soft.matches) return; const p = place(); if (p < 0) return near(p); world.jump(Math.round(p)); world.frame(7.3, .016); near(Math.round(p)); };
  const loop = ms => { running = requestAnimationFrame(loop); const dt = Math.min(.6, (ms - last) / 1000); last = ms; slow = dt > .24 && !document.hidden ? slow + 1 : Math.max(0, slow - 1); if (slow > 12) return pictures(); const p = place(); if (p < 0 || document.hidden) return near(p); world.go(p); world.frame(ms / 1000, Math.min(dt, .1)); near(world.at); };
  try {
    const { walk } = await import('/walk.js'); world = await walk(canvas, { phone: innerWidth < 760, still: soft.matches, text, doors }); world.size(); world.jump(Math.max(0, place())); if (soft.matches) draw(); else running = requestAnimationFrame(loop); canvas.classList.add('in');
    new ResizeObserver(() => { if (world && canvas.clientWidth) { world.size(); draw(); } }).observe(canvas); addEventListener('scroll', draw, { passive: true }); addEventListener('pointermove', e => { if (e.pointerType !== 'touch') world?.look((e.clientX / innerWidth - .5) * 2, (e.clientY / innerHeight - .5) * 2); }, { passive: true });
  } catch (e) { console.warn('3D not available, showing pictures instead:', e.message); pictures(); }
}
