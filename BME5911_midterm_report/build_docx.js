// Build the English and the Chinese Word file from content.js (same blocks, same figures).
// Usage: NODE_PATH=<dir with node_modules> node build_docx.js <out_dir>
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, ImageRun, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, LineRuleType, LevelFormat, ExternalHyperlink, PageBreak, Footer, PageNumber,
} = require('docx');

const HERE = __dirname;
const { blocks } = require(path.join(HERE, 'resolve_refs.js'))(require(path.join(HERE, 'content.js')));
const OUT = process.argv[2] || HERE;

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function build(lang) {
  const zh = lang === 'zh';
  const latin = 'Calibri';
  const east = 'Microsoft JhengHei';
  const font = { ascii: latin, hAnsi: latin, eastAsia: east, cs: latin };
  const ink = '1D2329';

  // inline markup: **bold**, {{url}}
  function runs(text, base = {}) {
    const out = [];
    const re = /(\*\*[^*]+\*\*|\{\{[^}]+\}\})/g;
    let last = 0, m;
    while ((m = re.exec(text)) !== null) {
      if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), font, ...base }));
      const tok = m[0];
      if (tok.startsWith('**')) out.push(new TextRun({ text: tok.slice(2, -2), bold: true, font, ...base }));
      else {
        const url = tok.slice(2, -2);
        out.push(new ExternalHyperlink({ link: url, children: [new TextRun({ text: url, style: 'Hyperlink', font, ...base })] }));
      }
      last = m.index + tok.length;
    }
    if (last < text.length) out.push(new TextRun({ text: text.slice(last), font, ...base }));
    return out;
  }
  const L = (o) => (zh ? o.zh : o.en);

  const children = [];
  const CONTENT_W = 9360; // DXA, US Letter with 1-inch margins
  const MAX_W_PX = 600, MAX_H_PX = 760;
  let tableNo = 0;

  for (const b of blocks) {
    switch (b.t) {
      case 'title':
        children.push(new Paragraph({ heading: HeadingLevel.TITLE, children: runs(L(b)) })); break;
      case 'subtitle':
        children.push(new Paragraph({ style: 'Subtitle', children: runs(L(b)) })); break;
      case 'prephead':
        children.push(new Paragraph({ style: 'PrepHeading', children: runs(L(b)) })); break;
      case 'h1':
        children.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs(L(b)) })); break;
      case 'h2':
        children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(L(b)) })); break;
      case 'h3':
        children.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs(L(b)) })); break;
      case 'p':
        children.push(new Paragraph({ style: 'Body', children: runs(L(b)) })); break;
      case 'status':
        children.push(new Paragraph({ style: 'Status', children: runs(L(b), { italics: true, color: '3B5A7A' }) })); break;
      case 'bullets':
        for (const it of b.items) children.push(new Paragraph({ style: 'Body', numbering: { reference: 'bullets', level: 0 }, children: runs(L(it)) }));
        break;
      case 'numbered': {
        const ref = 'num' + (children.length);
        numberingConfigs.push({ reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] });
        for (const it of b.items) children.push(new Paragraph({ style: 'Body', numbering: { reference: ref, level: 0 }, children: runs(L(it)) }));
        break;
      }
      case 'figure': {
        for (const f of b.files) {
          const file = path.join(HERE, f);
          const s = pngSize(file);
          let w = MAX_W_PX, h = Math.round(s.h * w / s.w);
          if (h > MAX_H_PX) { h = MAX_H_PX; w = Math.round(s.w * h / s.h); }
          children.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60, line: 240, lineRule: LineRuleType.AUTO },
            children: [new ImageRun({ type: 'png', data: fs.readFileSync(file), transformation: { width: w, height: h },
              altText: { title: path.basename(f), description: L(b).replace(/\*\*/g, '').slice(0, 250), name: path.basename(f) } })] }));
        }
        children.push(new Paragraph({ style: 'Caption', children: runs(L(b)) }));
        break;
      }
      case 'table': {
        tableNo += 1;
        const widths = b.widths;
        const total = widths.reduce((a, c) => a + c, 0);
        const scaled = widths.map((x) => Math.floor(x * CONTENT_W / total));
        scaled[scaled.length - 1] += CONTENT_W - scaled.reduce((a, c) => a + c, 0);
        children.push(new Paragraph({ style: 'TableTitle', keepNext: true, children: runs(L(b.title)) }));
        const border = { style: BorderStyle.SINGLE, size: 4, color: 'BFC7CF' };
        const borders = { top: border, bottom: border, left: border, right: border };
        const mkCell = (o, i, head) => new TableCell({
          width: { size: scaled[i], type: WidthType.DXA }, borders,
          shading: head ? { type: ShadingType.CLEAR, color: 'auto', fill: 'E6ECF2' } : undefined,
          margins: { top: 60, bottom: 60, left: 90, right: 90 },
          children: [new Paragraph({ style: 'TableText', children: runs(L(o), head ? { bold: true } : {}) })],
        });
        const rows = [new TableRow({ tableHeader: true, children: b.header.map((o, i) => mkCell(o, i, true)) })]
          .concat(b.rows.map((r) => new TableRow({ cantSplit: true, children: r.map((o, i) => mkCell(o, i, false)) })));
        children.push(new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: scaled, rows }));
        children.push(new Paragraph({ style: 'Body', children: [] }));
        break;
      }
      case 'refs':
        b.items.forEach((r) => children.push(new Paragraph({ style: 'Body', numbering: { reference: 'refs', level: 0 }, children: runs(r, { size: 19 }) })));
        break;
      case 'pagebreak':
        children.push(new Paragraph({ children: [new PageBreak()] })); break;
      default:
        throw new Error('unknown block ' + b.t);
    }
  }

  const hd = (size, before, after, color = ink) => ({ run: { font, size, bold: true, color }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true } });
  const doc = new Document({
    creator: 'austonliuyi',
    title: zh ? 'BIOCAGE 模擬與計算工程貢獻（BME 5911 期中報告）' : 'BIOCAGE simulation and computational engineering contribution (BME 5911 midterm report)',
    description: zh ? 'BME 5911 期中報告模擬部分（中文版）' : 'BME 5911 midterm report, simulation section (English version)',
    styles: {
      default: { document: { run: { font, size: 22, color: ink }, paragraph: { spacing: { after: 120, line: 276, lineRule: LineRuleType.AUTO } } } },
      paragraphStyles: [
        { id: 'Title', name: 'Title', basedOn: 'Normal', run: { font, size: 40, bold: true, color: '14324F' }, paragraph: { spacing: { before: 0, after: 120 } } },
        { id: 'Subtitle', name: 'Subtitle', basedOn: 'Normal', run: { font, size: 26, color: '5B6670' }, paragraph: { spacing: { before: 0, after: 240 } } },
        { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(32, 240, 160, '14324F'), paragraph: { spacing: { before: 240, after: 160 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
        { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(26, 240, 100, '1F4E79'), paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
        { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Body', quickFormat: true, ...hd(23, 200, 80, '1F4E79'), paragraph: { spacing: { before: 200, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
        { id: 'PrepHeading', name: 'Preparation Heading', basedOn: 'Normal', run: { font, size: 28, bold: true, color: '8A5A00' }, paragraph: { spacing: { before: 120, after: 160 }, keepNext: true, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: 'C99A2E', space: 4 } } } },
        { id: 'Body', name: 'Body', basedOn: 'Normal', run: { font, size: 22 }, paragraph: { spacing: { after: 120, line: 276, lineRule: LineRuleType.AUTO } } },
        { id: 'Status', name: 'Status', basedOn: 'Normal', run: { font, size: 20 }, paragraph: { spacing: { after: 100 }, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'EEF3F8' } } },
        { id: 'Caption', name: 'Caption', basedOn: 'Normal', run: { font, size: 19, color: '3A434B' }, paragraph: { spacing: { before: 40, after: 200 } } },
        { id: 'TableTitle', name: 'Table Title', basedOn: 'Normal', run: { font, size: 20, bold: true }, paragraph: { spacing: { before: 160, after: 60 } } },
        { id: 'TableText', name: 'Table Text', basedOn: 'Normal', run: { font, size: 18 }, paragraph: { spacing: { after: 0, line: 240, lineRule: LineRuleType.AUTO } } },
      ],
      characterStyles: [{ id: 'Hyperlink', name: 'Hyperlink', run: { color: '1F5FBF', underline: {} } }],
    },
    numbering: { config: numberingConfigs },
    sections: [{
      properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font, size: 18, color: '5B6670' })] })] }) },
      children,
    }],
  });
  return doc;
}

let numberingConfigs;
(async () => {
  for (const lang of ['en', 'zh']) {
    numberingConfigs = [
      { reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
      { reference: 'refs', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '[%1]', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 600, hanging: 600 } } } }] },
    ];
    const doc = build(lang);
    const name = lang === 'en' ? 'BME5911_Midterm_Simulation_Report_EN.docx' : 'BME5911_Midterm_Simulation_Report_ZH.docx';
    fs.writeFileSync(path.join(OUT, name), await Packer.toBuffer(doc));
    console.log('wrote', name);
  }
})().catch((e) => { console.error(e); process.exit(1); });
