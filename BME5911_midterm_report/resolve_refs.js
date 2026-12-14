// Numbers figures and tables by order of appearance and replaces the <<F:key>> / <<T:key>> tokens in every string.
// A figure is defined by the token in its own caption, a table by the token in its own title.
function resolveRefs(blocks) {
  const num = { F: {}, T: {} };
  let nf = 0, nt = 0;
  for (const b of blocks) {
    if (b.t === 'figure') {
      const m = /<<F:(\w+)>>/.exec(b.en);
      if (!m) throw new Error('figure without a <<F:key>> in its caption: ' + b.files[0]);
      if (num.F[m[1]]) throw new Error('figure key defined twice: ' + m[1]);
      num.F[m[1]] = ++nf;
    } else if (b.t === 'table' && /<<T:/.test(b.title.en)) {
      const m = /<<T:(\w+)>>/.exec(b.title.en);
      if (num.T[m[1]]) throw new Error('table key defined twice: ' + m[1]);
      num.T[m[1]] = ++nt;
    }
  }
  const sub = (s) => s.replace(/<<([FT]):(\w+)>>/g, (all, k, key) => {
    const v = num[k][key];
    if (!v) throw new Error('undefined reference ' + all);
    return String(v);
  });
  const walk = (o) => {
    if (typeof o === 'string') return sub(o);
    if (Array.isArray(o)) return o.map(walk);
    if (o && typeof o === 'object') { const r = {}; for (const k of Object.keys(o)) r[k] = walk(o[k]); return r; }
    return o;
  };
  return { blocks: walk(blocks), num };
}
module.exports = resolveRefs;
