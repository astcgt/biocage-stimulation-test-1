// Export the report body (Parts 1-4 and the references, without the two preparation pages) to Markdown,
// one file per language, for publication next to the models. Usage: node export_md.js <out_dir> <figure_prefix>
const fs = require('fs');
const path = require('path');
const HERE = __dirname;
const { blocks } = require(path.join(HERE, 'resolve_refs.js'))(require(path.join(HERE, 'content.js')));
const OUT = process.argv[2];
const FIGPRE = process.argv[3] || '../figures/';

const NOTE = {
  en: 'Simulation section of a course midterm report (BME 5911), evidence cut-off 2026-12-15. ' +
      'Numbers are intermediate results of a platform that is still being verified and may change. ' +
      'Citations [9] to [14] point to the project repositories and records. The figures are in English in both language versions.',
  zh: '課程期中報告（BME 5911）的模擬部分，證據截止日 2026-12-15。' +
      '數字是仍在驗證中的平台的中間結果，之後可能改變。' +
      '引用 [9] 到 [14] 指向專案的程式庫與紀錄。兩種語言版本的圖都是英文。',
  other: { en: '中文版：[SIMULATION_REPORT_2026-12.zh-TW.md](SIMULATION_REPORT_2026-12.zh-TW.md)',
           zh: 'English version: [SIMULATION_REPORT_2026-12.md](SIMULATION_REPORT_2026-12.md)' },
};

const inline = (s) => s.replace(/\{\{(https?:\/\/[^}]+)\}\}/g, '<$1>');
const cell = (s) => inline(s).replace(/\|/g, '\\|').replace(/\n/g, ' ');

function exportLang(lang) {
  const L = (o) => o[lang];
  const start = blocks.findIndex((b) => b.t === 'h1');
  const endPrep = blocks.findIndex((b, i) => i > start && b.t === 'prephead');
  const body = blocks.slice(start, endPrep < 0 ? blocks.length : endPrep);
  const out = [];
  out.push('# ' + L(blocks[0]), '', '*' + L(blocks[1]) + '*', '', NOTE[lang], '', NOTE.other[lang], '');
  for (const b of body) {
    switch (b.t) {
      case 'h1': out.push('## ' + inline(L(b)), ''); break;
      case 'h2': out.push('### ' + inline(L(b)), ''); break;
      case 'h3': out.push('#### ' + inline(L(b)), ''); break;
      case 'p': out.push(inline(L(b)), ''); break;
      case 'status': out.push('*' + inline(L(b)) + '*', ''); break;
      case 'bullets': b.items.forEach((it) => out.push('- ' + inline(L(it)))); out.push(''); break;
      case 'numbered': b.items.forEach((it, i) => out.push((i + 1) + '. ' + inline(L(it)))); out.push(''); break;
      case 'figure':
        b.files.forEach((f) => out.push('![' + path.basename(f) + '](' + FIGPRE + path.basename(f) + ')'));
        out.push('', inline(L(b)), ''); break;
      case 'table':
        out.push('**' + inline(L(b.title)) + '**', '');
        out.push('| ' + b.header.map((o) => cell(L(o))).join(' | ') + ' |');
        out.push('|' + b.header.map(() => '---').join('|') + '|');
        b.rows.forEach((r) => out.push('| ' + r.map((o) => cell(L(o))).join(' | ') + ' |'));
        out.push(''); break;
      case 'refs': b.items.forEach((r, i) => out.push('[' + (i + 1) + '] ' + inline(r), '')); break;
      case 'pagebreak': break;
      default: throw new Error('unknown block ' + b.t);
    }
  }
  const figs = new Set();
  body.filter((b) => b.t === 'figure').forEach((b) => b.files.forEach((f) => figs.add(f)));
  return { text: out.join('\n').replace(/\n{3,}/g, '\n\n'), figs: [...figs] };
}

const en = exportLang('en'), zh = exportLang('zh');
fs.writeFileSync(path.join(OUT, 'SIMULATION_REPORT_2026-12.md'), en.text);
fs.writeFileSync(path.join(OUT, 'SIMULATION_REPORT_2026-12.zh-TW.md'), zh.text);
console.log(JSON.stringify(en.figs));
