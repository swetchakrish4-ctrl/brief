import { buildBriefMarkdown, briefFileName } from './export';

export async function downloadBriefPdf(brief) {
  const { jsPDF } = await import('jspdf');
  const markdown = buildBriefMarkdown(brief);
  if (/[^\u0000-\u024F\u2000-\u206F₹€→•]/.test(markdown)) {
    await renderAsImages(new jsPDF({ unit: 'pt', format: 'a4' }), markdown, briefFileName(brief, 'pdf'));
    return;
  }
  const doc = new jsPDF({ unit: 'pt', format: 'a4' });
  let y = 100;
  const clean = (s) => s.replace(/[‘’]/g, "'").replace(/[“”]/g, '"').replace(/[–—]/g, '-').replace(/₹/g, 'Rs ').replace(/\*\*|__|`/g, '');
  doc.setFillColor(122, 22, 45).rect(0, 0, 595, 70, 'F');
  doc.setFont('helvetica', 'bold').setFontSize(18).setTextColor(255).text('Project Brief', 56, 44);
  const write = (value, { size = 11, bold = false, indent = 0, color = 40, gap = 4 } = {}) => {
    doc.setFont('helvetica', bold ? 'bold' : 'normal').setFontSize(size);
    for (const line of doc.splitTextToSize(value, 483 - indent)) {
      if (y > 780) { doc.addPage(); y = 56; }
      doc.setTextColor(color).text(line, 56 + indent, y);
      y += size + 4;
    }
    y += gap;
  };
  for (const raw of clean(markdown).split('\n')) {
    const line = raw.trim().replace(/^_(.*)_$/, '$1');
    if (!line || /^-{3,}$/.test(line)) continue;
    const heading = line.match(/^(#+)\s+(.*)$/);
    const item = line.match(/^(?:[-*•]|(\d+)\.)\s+(.*)$/);
    if (heading) { y += 8; if (y > 740) { doc.addPage(); y = 56; } doc.setFillColor(143, 174, 127).rect(44, y - 10, 4, 13, 'F'); write(heading[2], { size: heading[1].length === 1 ? 16 : 13, bold: true, color: 30 }); }
    else if (item) write(`${item[1] ? `${item[1]}.` : '-'} ${item[2]}`, { indent: 12, gap: 1 });
    else write(line);
  }
  const pages = doc.getNumberOfPages();
  for (let n = 1; n <= pages; n += 1) {
    doc.setPage(n).setFontSize(9).setTextColor(120).text(`Draft for client review - page ${n} of ${pages}`, 56, 815);
  }
  doc.save(briefFileName(brief, 'pdf'));
}

// jsPDF cannot shape Telugu, Hindi and similar scripts, so the browser draws the page.
// The whole brief is drawn once, then cut into pages between lines.
async function renderAsImages(doc, markdown, fileName) {
  const { default: html2canvas } = await import('html2canvas');
  const host = document.createElement('div');
  host.style.cssText = 'position:fixed;left:-9999px;top:0;width:640px;background:#fff;color:#222;font:15px/1.6 sans-serif';
  const add = (text, css) => {
    const block = document.createElement('div');
    block.textContent = text;
    block.style.cssText = css;
    host.appendChild(block);
  };
  for (const raw of markdown.split('\n')) {
    const line = raw.trim().replace(/^_(.*)_$/, '$1').replace(/\*\*|__|`/g, '');
    if (!line || /^-{3,}$/.test(line)) continue;
    const heading = line.match(/^#+\s+(.*)$/);
    add(heading ? heading[1] : line, heading
      ? 'font-size:19px;font-weight:700;color:#7a162d;border-left:5px solid #8fae7f;padding:2px 10px;margin-top:10px'
      : 'padding:2px 0');
  }
  document.body.appendChild(host);
  try {
    const canvas = await html2canvas(host, {
      scale: 2, logging: false, ignoreElements: (el) => el.id === 'root',
    });
    const ratio = canvas.width / 640;
    const top = host.getBoundingClientRect().top;
    const bottoms = [...host.children].map((c) => c.getBoundingClientRect().bottom - top);
    const room = (700 * 640) / 483;
    let start = 0;
    let page = 1;
    while (start < host.scrollHeight - 1) {
      const fits = bottoms.filter((b) => b > start && b - start <= room);
      const end = fits.length ? fits.at(-1) : Math.min(start + room, host.scrollHeight);
      const slice = document.createElement('canvas');
      slice.width = canvas.width;
      slice.height = Math.ceil((end - start) * ratio);
      slice.getContext('2d').drawImage(canvas, 0, -start * ratio);
      if (page > 1) doc.addPage();
      doc.setFillColor(122, 22, 45).rect(0, 0, 595, 70, 'F');
      doc.setFont('helvetica', 'bold').setFontSize(18).setTextColor(255).text('Project Brief', 56, 44);
      doc.addImage(slice.toDataURL('image/jpeg', 0.92), 'JPEG', 56, 90, 483, ((end - start) * 483) / 640);
      doc.setFont('helvetica', 'normal').setFontSize(9).setTextColor(120)
        .text(`Draft for client review - page ${page}`, 56, 815);
      start = end;
      page += 1;
    }
    doc.save(fileName);
  } finally {
    host.remove();
  }
}
