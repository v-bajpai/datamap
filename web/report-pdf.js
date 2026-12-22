/* PDF companions are generated locally; native downloads remain lossless. */
async function downloadReportPdf(format,button){
 const previous=button.innerHTML;button.disabled=true;button.textContent='Preparing PDF…';
 try{
  const doc=await buildReportPdf(format);
  const slug=state.preferences.workspace.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'')||'repository';
  doc.save(`${slug}-${format}-report.pdf`);toast('PDF downloaded');
 }catch(error){console.error(error);toast('PDF could not be generated. The native export is still available.');}
 finally{button.disabled=false;button.innerHTML=previous;}
}
async function buildReportPdf(format){
 const landscape=false,doc=new window.jspdf.jsPDF({orientation:landscape?'landscape':'portrait',unit:'mm',format:'a4',compress:true});
 const css=Array.from(document.querySelectorAll('style')).map(s=>s.textContent).join('\n');
 for(const [weight,style] of [[400,'normal'],[700,'bold']]){
  const rule=css.match(new RegExp("@font-face\\{font-family:'PT Sans';font-style:normal;font-weight:"+weight+";[^}]*base64,([^)]*)"));
  if(!rule)throw new Error('Embedded report font missing');
  doc.addFileToVFS(`PTSans-${style}.ttf`,rule[1]);doc.addFont(`PTSans-${style}.ttf`,'Report',style);
 }
 const W=doc.internal.pageSize.getWidth(),H=doc.internal.pageSize.getHeight(),M=18,bodyW=W-M*2;
 let y=49,logo=null;
 try{const img=new Image();img.src=workspaceLogoUri();await img.decode();const c=document.createElement('canvas');c.width=c.height=160;const ctx=c.getContext('2d');ctx.drawImage(img,0,0,160,160);logo=c.toDataURL('image/png');}catch{}
 const titles={md:'Service inventory',csv:'Spreadsheet inventory',json:'Scan snapshot index',mermaid:'Data-flow diagram',questionnaire:'Questionnaire draft',html:'Workspace review report'};
 const title=titles[format]||titles.md;
 function pageHeader(){
  doc.setFillColor(22,18,38);doc.rect(0,0,W,33,'F');
  if(logo)doc.addImage(logo,'PNG',M,9,14,14);
  doc.setFont('Report','bold');doc.setFontSize(14);doc.setTextColor(255,255,255);
  doc.text(doc.splitTextToSize(state.preferences.workspace,bodyW-70).slice(0,2),M+(logo?20:0),15);
  doc.setFont('Report','normal');doc.setFontSize(8);doc.setTextColor(203,194,222);doc.text('DATAMAP  /  SOURCE REVIEW',M+(logo?20:0),26);
  doc.text('DRAFT · HUMAN REVIEW REQUIRED',W-M,15,{align:'right'});
 }
 function newPage(){doc.addPage();y=48;}
 function ensure(height){if(y+height>H-24)newPage();}
 function paragraph(text,size=10,color=[80,72,96]){
  doc.setFont('Report','normal');doc.setFontSize(size);doc.setTextColor(...color);
  const lines=doc.splitTextToSize(String(text||''),bodyW),lineH=size*.49;
  for(const line of lines){ensure(lineH+2);doc.text(line,M,y);y+=lineH;}y+=4;
 }
 function heading(text){ensure(17);doc.setFont('Report','bold');doc.setFontSize(14);doc.setTextColor(36,28,55);doc.text(text,M,y);y+=8;}
 function table(head,rows,widths){
  if(!rows.length){paragraph('No entries in this snapshot.');return;}
  ensure(22);
  doc.autoTable({startY:y,head:[head],body:rows,theme:'plain',margin:{left:M,right:M,top:44,bottom:24},styles:{font:'Report',fontStyle:'normal',fontSize:landscape?8:9,textColor:[61,52,77],cellPadding:2.2,overflow:'linebreak',lineColor:[225,220,232],lineWidth:.15},headStyles:{fillColor:[237,232,246],textColor:[37,28,56],fontStyle:'bold'},alternateRowStyles:{fillColor:[249,248,252]},columnStyles:widths||{},rowPageBreak:'avoid'});
  y=doc.lastAutoTable.finalY+11;
 }
 function scope(){heading('Review scope');paragraph('Static calls do not establish production execution. Data types are inferred from names. Storage regions, retention, contractual roles, and compliance are not determinable from this scan. Review findings with service owners before sharing.');}
 function inventory(){
  heading('Detected services');
  table(['Service / category','Inferred data','Source evidence'],active().map(f=>[`${f.service}\n${f.category}`,serviceDataTypes(f).map(shortType).join(', ')+(f.risk_flags.length?'\nFlagged for review':''),f.evidence.filter(e=>['sdk_call','http_call'].includes(e.kind)).map(e=>`${e.file}:${e.line}`).join('\n')]),{0:{cellWidth:46},1:{cellWidth:55}});
  const declared=scan.findings.filter(f=>f.status!=='active_call');
  if(declared.length){heading('Declared services');paragraph('No supported outbound call detected. These are excluded from the service count.');table(['Service','Signal','Evidence'],declared.map(f=>[f.service,f.status.replaceAll('_',' '),f.evidence.map(e=>`${e.file}:${e.line}`).join('\n')]));}
 }
 doc.setProperties({title:`${state.preferences.workspace} — ${title}`,subject:`Static source review ${scan.scan_id}`,author:'DataMap',creator:'DataMap browser PDF export'});
 doc.setFont('Report','bold');doc.setFontSize(26);doc.setTextColor(36,28,55);
 const titleLines=doc.splitTextToSize(title,bodyW);doc.text(titleLines,M,y);y+=titleLines.length*11+3;
 paragraph(`Snapshot ${scan.scan_id}  ·  ${scan.files_scanned} source files`,9);
 paragraph(`${active().length} Detected services  /  ${active().reduce((n,f)=>n+f.risk_flags.length,0)} scanner review flags  /  ${scan.findings.length-active().length} declared services`,10);y+=4;
 if(format==='csv'){
  paragraph('Readable companion to the eight-column CSV. Related fields are grouped below; the native CSV keeps its original columns.');
  table(['Service / category','Data clues','Status / confidence','Source evidence'],scan.findings.map(f=>[`${f.service}\n${f.category}`,serviceDataTypes(f).join(', '),`${f.status.replaceAll('_',' ')}\n${f.confidence} confidence`,f.evidence.map(e=>`${e.file}:${e.line}`).join('\n')]),{0:{cellWidth:32},1:{cellWidth:43},2:{cellWidth:33}});
  paragraph('All rows require human review. Static calls and name-based clues do not prove runtime data flow. Storage location: not determinable from code.');
 }else if(format==='questionnaire'){
  for(const [i,[q,a]] of reportQuestions().entries()){heading(`${i+1}. ${q}`);paragraph(a);}
  heading('Supporting source references');table(['Service','Call evidence'],active().map(f=>[f.service,f.evidence.filter(e=>['sdk_call','http_call'].includes(e.kind)).map(e=>`${e.file}:${e.line}`).join('\n')]));
 }else if(format==='mermaid'){
  paragraph('Arrows show detected source-level calls. Unconfirmed packages are excluded. Use the MMD download for editable Mermaid source.');
  const items=active();
  for(let start=0;start<Math.max(1,items.length);start+=6){
   const group=items.slice(start,start+6),height=Math.max(48,group.length*22);ensure(height+18);
   const top=y,center=top+height/2,left=M+42,right=M+70,nodeW=bodyW-70;
   doc.setFillColor(237,232,246);doc.setDrawColor(199,189,216);doc.roundedRect(M,center-13,42,26,3,3,'FD');
   doc.setFont('Report','bold');doc.setFontSize(10);doc.setTextColor(36,28,55);doc.text('Repository',M+21,center,{align:'center'});doc.setFont('Report','normal');doc.setFontSize(8);doc.text(`${items.length} services`,M+21,center+5,{align:'center'});
   group.forEach((f,i)=>{const ty=top+i*22+12;doc.setDrawColor(111,87,158);doc.setLineWidth(.4);doc.line(left,center,right-2,ty);doc.line(right-2,ty,right-5,ty-1);doc.line(right-2,ty,right-5,ty+1);doc.setFillColor(249,248,252);doc.setDrawColor(199,189,216);doc.roundedRect(right,ty-10,nodeW,21,2,2,'FD');doc.setFont('Report','bold');doc.setFontSize(9);doc.setTextColor(36,28,55);doc.text(doc.splitTextToSize(f.service,nodeW-7).slice(0,2),right+3,ty-3);doc.setFont('Report','normal');doc.setFontSize(8);doc.text(f.category,right+3,ty+6);});
   y=top+height+12;
  }
  heading('Service details');table(['Service','Data-name clues','Source'],items.map(f=>[f.service,serviceDataTypes(f).map(shortType).join(', '),f.evidence.filter(e=>['sdk_call','http_call'].includes(e.kind)).map(e=>`${e.file}:${e.line}`).join('\n')]));scope();
 }else if(format==='json'){
  paragraph('Readable index to the complete JSON snapshot. The native JSON export includes the captured source files and full machine-readable evidence records. This PDF lists every finding and evidence reference.');
  for(const f of scan.findings){heading(f.service);paragraph(`${f.category} · ${f.status.replaceAll('_',' ')} · ${f.confidence} confidence`);paragraph(`Data clues: ${serviceDataTypes(f).join(', ')||'None detected'}`);if(f.risk_flags.length)paragraph('Review flags: '+f.risk_flags.map(r=>riskInfo[r]?.title||r).join('; '));table(['Evidence kind','File and line'],f.evidence.map(e=>[e.kind.replaceAll('_',' '),`${e.file}:${e.line}${e.end_line&&e.end_line!==e.line?'–'+e.end_line:''}`]));}
  heading('Captured source index');table(['File','Lines captured'],Object.entries(scan.sources).map(([file,src])=>[file,String(sourceLines(src).length)]));scope();
 }else{
  inventory();
  if(format==='html'){
   scope();
   heading('Review signals');
   const flagged=active().filter(f=>f.risk_flags.length);
   for(const f of flagged){heading(f.service);for(const r of f.risk_flags){paragraph(riskInfo[r]?.title||r,11);paragraph(riskInfo[r]?.description||r);}}
   if(!flagged.length)paragraph('No supported risk rules triggered. This does not establish absence of risk.');
   newPage();heading('Source evidence appendix');
   for(const f of active()){
    heading(f.service);
    for(const e of f.evidence.filter(e=>['sdk_call','http_call'].includes(e.kind))){
     paragraph(`${e.file}:${e.line} · ${e.kind.replaceAll('_',' ')}`,9);
     const lines=sourceLines(scan.sources[e.file]),start=Math.max(0,e.line-3),end=Math.min(lines.length,Math.max(e.line+3,e.end_line||e.line));
     // AutoTable splits lengthy source blocks safely across pages.
     table(['Line','Captured source'],lines.slice(start,end).map((line,i)=>[String(start+i+1),line||' ']),{0:{cellWidth:12},1:{cellWidth:bodyW-12}});
    }
   }
  }
  if(format!=='html')scope();
 }
 const pages=doc.getNumberOfPages();
 for(let i=1;i<=pages;i++){doc.setPage(i);pageHeader();doc.setDrawColor(215,208,225);doc.line(M,H-18,W-M,H-18);doc.setFont('Report','normal');doc.setFontSize(8);doc.setTextColor(111,99,128);doc.text(`Snapshot ${scan.scan_id.slice(0,12)}  ·  ${format.toUpperCase()} companion`,M,H-12);doc.text(`${i} / ${pages}`,W-M,H-12,{align:'right'});}
 return doc;
}
