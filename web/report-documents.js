/* Readable companions to the native exports, always built from the current scan. */
function reportQuestions(){return [
 ['Which services have detected outbound calls?',active().map(f=>`${f.service} (${f.category})`).join('; ')||'No supported outbound calls were detected.'],
 ['What data may be shared?',active().map(f=>`${f.service}: ${serviceDataTypes(f).map(shortType).join(', ')||'No supported data-name clues'}.`).join('\n')],
 ['Which findings need attention?',active().filter(f=>f.risk_flags.length).map(f=>`${f.service}: ${f.risk_flags.map(r=>riskInfo[r]?.title||r).join('; ')}.`).join('\n')||'No supported risk rules triggered. This does not establish absence of risk.'],
 ['Are there declared services?',scan.findings.filter(f=>f.status!=='active_call').map(f=>`${f.service}: ${f.status.replaceAll('_',' ')}.`).join('\n')||'No declared services in this snapshot.'],
 ['Where is data stored, and for how long?','Storage regions, retention periods, contracts, and compliance status are not determinable from this source scan. Confirm them with the service owners.'],
 ['How should these results be used?','This is a draft based on static source evidence. Calls do not prove production execution; data categories are inferred from names. A person must review the results before sharing.']
 ];}
function reportLetterhead(title,subtitle){return `<div class="report-letterhead"><div class="report-company">${workspaceLogo()}<div><strong>${esc(state.preferences.workspace)}</strong><span>Source review</span></div></div><span class="report-draft">Draft · review required</span></div><header class="report-heading"><h2>${esc(title)}</h2><p>${esc(subtitle)}</p></header>`;}
function reportEvidenceRows(){return scan.findings.flatMap(f=>f.evidence.map(e=>[f.service,e.kind,`${e.file}:${e.line}`,f.confidence]));}
function reportDocumentPreview(format){
 if(format==='md')return inventoryDocumentPreview();
 if(format==='csv')return csvSheetPreview();
 let body='',title='',subtitle='';
 if(format==='questionnaire'){
  title='Questionnaire draft';subtitle='Answers grounded in the current source snapshot, with unknowns left visible.';
  body=reportQuestions().map(([q,a],i)=>`<section class="report-answer"><small>QUESTION ${String(i+1).padStart(2,'0')}</small><h3>${esc(q)}</h3><p>${esc(a)}</p></section>`).join('');
 }else if(format==='mermaid'){
  title='Data-flow diagram';subtitle='Detected outbound calls. Unconfirmed declarations are excluded from this flow.';
  const fs=active(),height=Math.max(240,fs.length*75+25);
  body=`<svg class="report-flow" viewBox="0 0 540 ${height}" role="img" aria-label="${esc(state.preferences.workspace)} outbound service diagram"><defs><marker id="pdf-preview-arrow" markerWidth="7" markerHeight="7" refX="7" refY="3.5" orient="auto"><path d="M0 0L7 3.5L0 7Z" fill="#6254aa"/></marker></defs><rect x="0" y="${height/2-33}" width="170" height="66" rx="8" fill="#eeebf6" stroke="#c8bfdc"/><text x="85" y="${height/2}" text-anchor="middle" fill="#251e3b" font-size="12">Repository</text><text x="85" y="${height/2+18}" text-anchor="middle" fill="#625a75" font-size="9">${fs.length} Detected services</text>${fs.map((f,i)=>{const y=20+i*75;return `<path d="M170 ${height/2} C230 ${height/2} 230 ${y+23} 285 ${y+23}" fill="none" stroke="#6254aa" marker-end="url(#pdf-preview-arrow)"/><rect x="290" y="${y}" width="245" height="52" rx="6" fill="#fff" stroke="#c8bfdc"/><text x="302" y="${y+21}" fill="#251e3b" font-size="12">${esc(f.service)}</text><text x="302" y="${y+39}" fill="#625a75" font-size="10">${esc(f.category)}</text>`;}).join('')}</svg><section class="report-review-note"><strong>Reading the diagram</strong><p>Arrows represent source-level calls, not observed network traffic. The native MMD download contains editable Mermaid source.</p></section>`;
 }else if(format==='json'){
  title='Scan snapshot';subtitle='A readable index to the structured export. The native JSON includes the complete captured source.';
  body=`<dl class="report-metadata"><dt>Snapshot</dt><dd>${esc(scan.scan_id)}</dd><dt>Source files</dt><dd>${scan.files_scanned}</dd><dt>Detected calls</dt><dd>${active().length} services</dd><dt>Unconfirmed</dt><dd>${scan.findings.length-active().length} services</dd></dl>${scan.findings.map(f=>`<section class="report-answer"><small>${esc(f.status.replaceAll('_',' ').toUpperCase())}</small><h3>${esc(f.service)}</h3><p>${esc(f.category)} · ${esc(f.confidence)} confidence</p><p>${esc(serviceDataTypes(f).map(shortType).join(', '))}</p><ul>${f.evidence.map(e=>`<li><code>${esc(e.file)}:${e.line}</code> · ${esc(e.kind.replaceAll('_',' '))}</li>`).join('')}</ul></section>`).join('')}<details class="report-raw"><summary>View complete JSON</summary><pre>${esc(JSON.stringify(scan,null,2))}</pre></details>`;
 }else{
  return inventoryDocumentPreview()+`<article class="inventory-document report-appendix"><h2>Evidence appendix</h2><p>Source excerpts for the detected calls. The HTML download preserves the interactive workspace.</p>${active().map(f=>{const e=f.evidence.find(e=>['sdk_call','http_call'].includes(e.kind))||f.evidence[0];return `<section class="report-answer"><h3>${esc(f.service)}</h3><p>${esc(e.file)}:${e.line}</p><pre>${esc(sourceLines(scan.sources[e.file]).slice(Math.max(0,e.line-2),Math.max(e.line+2,e.end_line||e.line)).join('\n'))}</pre></section>`;}).join('')}</article>`;
 }
 return `<article class="inventory-document">${reportLetterhead(title,subtitle)}${body}<footer class="report-document-footer"><span>Snapshot <code>${esc(scan.scan_id.slice(0,12))}</code></span><span>Prepared with <b>datamap</b></span></footer></article>`;
}
