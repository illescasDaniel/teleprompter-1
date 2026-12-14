// Virtual time for scripts/demo_video.py (not used by the app): performance.now, setTimeout/setInterval and
// requestAnimationFrame only move when the recorder calls __advance(ms), so each screenshot is one exact frame.
(() => {
  let vt = 0, seq = 0; const timers = new Map(); let rafs = [];
  performance.now = () => vt;
  const add = (fn, ms, rep, args) => { const id = ++seq; timers.set(id, {fn, at: vt + Math.max(+ms || 0, 0), ms: Math.max(+ms || 0, 1), rep, args}); return id; };
  window.setTimeout = (fn, ms, ...a) => add(fn, ms, false, a);
  window.setInterval = (fn, ms, ...a) => add(fn, ms, true, a);
  window.clearTimeout = window.clearInterval = id => timers.delete(id);
  window.requestAnimationFrame = fn => { rafs.push(fn); return rafs.length; };
  window.cancelAnimationFrame = () => {};
  window.__advance = ms => {
    const end = vt + ms;
    for (;;) {
      let next = null;
      for (const [id, t] of timers) if (t.at <= end && (!next || t.at < next[1].at || (t.at === next[1].at && id < next[0]))) next = [id, t];
      if (!next) break;
      const [id, t] = next; vt = Math.max(vt, t.at);
      if (t.rep) t.at += t.ms; else timers.delete(id);
      try { typeof t.fn === 'function' ? t.fn(...t.args) : eval(t.fn); } catch (e) { console.error(e); }
    }
    vt = end;
    const r = rafs; rafs = []; r.forEach(f => { try { f(vt); } catch (e) { console.error(e); } });
  };
})();
