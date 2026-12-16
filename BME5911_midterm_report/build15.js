// Build the 15-page English and Chinese Word files from content15.js (same blocks, same figures).
// Usage: NODE_PATH=<dir with node_modules> node build15.js <out_dir> [en|zh|both]
// Layout for about 15 US Letter pages: 0.75 in margins, 10 pt body, compact tables, references in two columns.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, ImageRun, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, LineRuleType, LevelFormat, ExternalHyperlink, Footer, PageNumber,
  SectionType, VerticalAlign,
} = require('docx');

const HERE = __dirname;
const { blocks } = require(path.join(HERE, 'resolve_refs.js'))(require(path.join(HERE, 'content15.js')));
const OUT = process.argv[2] || path.join(HERE, 'out15');
const WHICH = process.argv[3] || 'both';
fs.mkdirSync(OUT, { recursive: true });

const pngSize = (file) => { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const MARGIN = 1008;              // 0.7 in
const CONTENT_W = 12240 - 2 * MARGIN; // 10224 DXA = 7.1 in
const FULL_PX = 672;              // 7.0 in at 96 px per inch

function build(lang) {
  const zh = lang === 'zh';
  const latin = 'Calibri', east = 'Microsoft JhengHei';
  const font = { ascii: latin, hAnsi: latin, eastAsia: east, cs: latin };
  const ink = '1D2329';
  const L = (o) => (zh ? o.zh : o.en);

  function runs(text, base = {}) {
    const out = []; const re = /(\*\*[^*]+\*\*|\{\{[^}]+\}\}|\[\[[^\]]+\]\])/g; let last = 0, m;
    while ((m = re.exec(text)) !== null) {
      if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font, ...base }));
      const tok = m[0];
      if (tok.startsWith('**')) out.push(new TextRun({ text: tok.slice(2, -2), bold: true, font, ...base }));
      else if (tok.startsWith('[[')) {           // [[label|url]] = hyperlink with its own label
        const [label, url] = tok.slice(2, -2).split('|');
        out.push(new ExternalHyperlink({ link: url, children: [new TextRun({ text: label, style: 'Hyperlink', font, ...base })] }));
      } else {
        const url = tok.slice(2, -2);
        out.push(new ExternalHyperlink({ link: url, children: [new TextRun({ text: url, style: 'Hyperlink', font, ...base })] }));
      }
      last = m.index + tok.length;
    }
    if (last < text.length) out.push(new TextRun({ text: text.slice(last), font, ...base }));
    return out;
  }

  const main = []; const refsSection = [];
  let target = main;
  const border = { style: BorderStyle.SINGLE, size: 4, color: 'BFC7CF' };
  const borders = { top: border, bottom: border, left: border, right: border };
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const noBorders = { top: none, bottom: none, left: none, right: none, insideHorizontal: none, insideVertical: none };

  for (const b of blocks) {
    switch (b.t) {
      case 'linkbox': {            // repository links: compact shaded grid at the top
        const cols = b.cols || 3; const rows = [];
        for (let i = 0; i < b.items.length; i += cols) rows.push(b.items.slice(i, i + cols));
        const w = Math.floor(CONTENT_W / cols);
        const cell = (it) => new TableCell({
          width: { size: w, type: WidthType.DXA }, borders: noBorders, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'EEF3F8' },
          margins: { top: 30, bottom: 30, left: 90, right: 60 },
          children: [new Paragraph({ spacing: { after: 0, line: 228, lineRule: LineRuleType.AUTO }, children: [
            new TextRun({ text: L(it.label) + '  ', bold: true, font, size: 15, color: '14324F' }),
            new ExternalHyperlink({ link: it.url, children: [new TextRun({ text: it.show, style: 'Hyperlink', font, size: 15 })] })] })],
        });
        target.push(new Paragraph({ spacing: { after: 30 }, children: [new TextRun({ text: L(b.head), bold: true, font, size: 16, color: '14324F' })] }));
        target.push(new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: Array(cols).fill(w), borders: noBorders,
          rows: rows.map((r) => new TableRow({ children: r.map(cell).concat(Array(cols - r.length).fill(0).map(() => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: noBorders, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'EEF3F8' }, children: [new Paragraph('')] }))) })) }));
        target.push(new Paragraph({ spacing: { after: 60 }, children: [] }));
        break;
      }
      case 'h1': target.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs(L(b)) })); break;
      case 'h2': target.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(L(b)) })); break;
      case 'h3': target.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs(L(b)) })); break;
      case 'p': target.push(new Paragraph({ style: 'Body', children: runs(L(b)) })); break;
      case 'status': target.push(new Paragraph({ style: 'Status', children: runs(L(b), { italics: true, color: '3B5A7A' }) })); break;
      case 'bullets':
        for (const it of b.items) target.push(new Paragraph({ style: 'Body', numbering: { reference: 'bullets', level: 0 }, spacing: { after: 30 }, children: runs(L(it)) }));
        break;
      case 'figure': {
        const file = path.join(HERE, b.files[0]); const s = pngSize(file);
        const w = Math.round(FULL_PX * (b.width || 1)); const h = Math.round(s.h * w / s.w);
        target.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 60, after: 20, line: 240, lineRule: LineRuleType.AUTO },
          children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: w, height: h },
            altText: { title: path.basename(file), description: L(b).replace(/\*\*/g, '').slice(0, 250), name: path.basename(file) } })] }));
        target.push(new Paragraph({ style: 'Caption', children: runs(L(b)) }));
        break;
      }
      case 'table': {
        const total = b.widths.reduce((a, c) => a + c, 0);
        const scaled = b.widths.map((x) => Math.floor(x * CONTENT_W / total));
        scaled[scaled.length - 1] += CONTENT_W - scaled.reduce((a, c) => a + c, 0);
        target.push(new Paragraph({ style: 'TableTitle', keepNext: true, children: runs(L(b.title)) }));
        const mkCell = (o, i, head) => new TableCell({
          width: { size: scaled[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
          shading: head ? { type: ShadingType.CLEAR, color: 'auto', fill: 'E6ECF2' } : (o.fill ? { type: ShadingType.CLEAR, color: 'auto', fill: o.fill } : undefined),
          margins: { top: 25, bottom: 25, left: 60, right: 60 },
          children: [new Paragraph({ style: 'TableText', alignment: o.center ? AlignmentType.CENTER : AlignmentType.LEFT, children: runs(L(o), head ? { bold: true } : {}) })],
        });
        const rows = [new TableRow({ tableHeader: true, children: b.header.map((o, i) => mkCell(o, i, true)) })]
          .concat(b.rows.map((r) => new TableRow({ cantSplit: true, children: r.map((o, i) => mkCell(o, i, false)) })));
        target.push(new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: scaled, rows }));
        if (b.note) target.push(new Paragraph({ style: 'TableNote', children: runs(L(b.note)) }));
        else target.push(new Paragraph({ spacing: { after: 60 }, children: [] }));
        break;
      }
      case 'refshead': target = refsSection; target.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs(L(b)) })); break;
      case 'refs':
        b.items.forEach((r) => target.push(new Paragraph({ style: 'Ref', numbering: { reference: 'refs', level: 0 }, children: runs(r) })));
        break;
      default: throw new Error('unknown block ' + b.t);
    }
  }

  const hd = (size, before, after, color, lvl) => ({ run: { font, size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true, outlineLevel: lvl } });
  const page = { size: { width: 12240, height: 15840 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN, footer: 500 } };
  const footer = { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font, size: 16, color: '5B6670' })] })] }) };
  return new Document({
    creator: 'austonliuyi',
    title: zh ? 'BIOCAGE 模擬與計算工程（BME 5911 期中報告，精簡版）' : 'BIOCAGE simulation and computational engineering (BME 5911 midterm report, short version)',
    styles: {
      default: { document: { run: { font, size: 20, color: ink }, paragraph: { spacing: { after: 80, line: 252, lineRule: LineRuleType.AUTO } } } },
      paragraphStyles: [
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(26, 160, 80, '14324F', 0) },
        { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(22, 140, 50, '1F4E79', 1) },
        { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(20, 100, 40, '1F4E79', 2) },
        { id: 'Body', name: 'Body', basedOn: 'Normal', run: { font, size: 20 }, paragraph: { spacing: { after: 70, line: 244, lineRule: LineRuleType.AUTO }, alignment: AlignmentType.JUSTIFIED } },
        { id: 'Status', name: 'Status', basedOn: 'Normal', run: { font, size: 18 }, paragraph: { spacing: { after: 60 }, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'EEF3F8' } } },
        { id: 'Caption', name: 'Caption', basedOn: 'Normal', run: { font, size: 17, color: '3A434B' }, paragraph: { spacing: { before: 20, after: 120, line: 228, lineRule: LineRuleType.AUTO }, alignment: AlignmentType.JUSTIFIED } },
        { id: 'TableTitle', name: 'Table Title', basedOn: 'Normal', run: { font, size: 18, bold: true }, paragraph: { spacing: { before: 100, after: 40 } } },
        { id: 'TableText', name: 'Table Text', basedOn: 'Normal', run: { font, size: 16 }, paragraph: { spacing: { after: 0, line: 216, lineRule: LineRuleType.AUTO } } },
        { id: 'TableNote', name: 'Table Note', basedOn: 'Normal', run: { font, size: 15, color: '3A434B' }, paragraph: { spacing: { before: 20, after: 100, line: 216, lineRule: LineRuleType.AUTO } } },
        { id: 'Ref', name: 'Reference', basedOn: 'Normal', run: { font, size: 15 }, paragraph: { spacing: { after: 20, line: 210, lineRule: LineRuleType.AUTO } } },
      ],
      characterStyles: [{ id: 'Hyperlink', name: 'Hyperlink', run: { color: '1F5FBF', underline: {} } }],
    },
    numbering: { config: [
      { reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 220 } } } }] },
      { reference: 'refs', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '[%1]', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 400 } } } }] },
    ] },
    sections: [
      { properties: { page }, footers: footer, children: main },
      { properties: { page, type: SectionType.CONTINUOUS, column: { count: 2, space: 360 } }, footers: footer, children: refsSection },
    ],
  });
}

(async () => {
  for (const lang of (WHICH === 'both' ? ['en', 'zh'] : [WHICH])) {
    const name = lang === 'en' ? 'BME5911_Midterm_Simulation_Report_15p_EN.docx' : 'BME5911_Midterm_Simulation_Report_15p_ZH.docx';
    fs.writeFileSync(path.join(OUT, name), await Packer.toBuffer(build(lang)));
    console.log('wrote', path.join(OUT, name));
  }
})().catch((e) => { console.error(e); process.exit(1); });
