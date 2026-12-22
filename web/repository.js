/* ZIP contents and Python AST analysis stay in the visitor's browser. */
function repositoryPath(name){return !name.startsWith('/')&&!name.includes('\\')&&!name.split('/').some(p=>p==='..'||p==='.')&&!/^[A-Za-z]:/.test(name);}
function repoFiles(bytes){
 let total=0,count=0;
 const raw=fflate.unzipSync(bytes,{filter(entry){if(!repositoryPath(entry.name))throw Error('Archive has an unsafe path.');if(entry.name.endsWith('/')||/(^|\/)(\.git|\.venv|venv|node_modules|__pycache__|dist|build|__MACOSX)(\/|$)/.test(entry.name))return false;if(++count>1200)throw Error('Use a smaller repository: at most 1,200 files.');if(entry.originalSize>512000)return false;total+=entry.originalSize;if(total>15000000)throw Error('Repository exceeds the 15 MB uncompressed limit.');return true;}});
 const names=Object.keys(raw),first=names[0]?.split('/')[0];const strip=first&&names.every(n=>n.startsWith(first+'/'))?first+'/':'';
 return Object.fromEntries(names.map(n=>[n.slice(strip.length),raw[n]]));
}
function repositoryBrand(files,fallback){
 const read=p=>files[p]?new TextDecoder().decode(files[p]):'';
 let config={},pkg={};try{config=JSON.parse(read('datamap.json')||'{}');}catch{}try{pkg=JSON.parse(read('package.json')||'{}');}catch{}
 const readme=Object.keys(files).find(n=>/^readme\.md$/i.test(n));const heading=read(readme).match(/^#\s+([^\n<\[!]+)/m)?.[1]?.trim();
 const pyproject=read('pyproject.toml').match(/\[project\][\s\S]*?\bname\s*=\s*["']([^"']+)/)?.[1];
 const rawName=config.name||pkg.productName||pkg.displayName||heading||pkg.name?.replace(/^@[^/]+\//,'')||pyproject||fallback.replace(/\.zip$/i,'').replace(/[-_](main|master)$/,'');
 const name=String(rawName||'Workspace').replace(/[\x00-\x1f]/g,'').slice(0,60).trim();
 let logoPath=typeof config.logo==='string'&&files[config.logo]?config.logo:null;
 if(!logoPath){const candidates=Object.keys(files).filter(n=>/(^|\/)(logo|brandmark|wordmark)([-_.][^/]*)?\.(svg|png|webp|jpe?g)$/i.test(n));logoPath=candidates.sort((a,b)=>(/(^|\/)(public|assets|static|brand)\//.test(b)?20:0)-(/(^|\/)(public|assets|static|brand)\//.test(a)?20:0)||a.length-b.length)[0];}
 let logo=null;
 if(logoPath&&files[logoPath].length<=256000){const bytes=files[logoPath];if(/\.svg$/i.test(logoPath))logo=safeRepositorySvg(new TextDecoder().decode(bytes));else {let binary='';for(const n of bytes)binary+=String.fromCharCode(n);const mime=/\.png$/i.test(logoPath)?'png':/\.webp$/i.test(logoPath)?'webp':'jpeg';logo='data:image/'+mime+';base64,'+btoa(binary);}}
 return {name,logo,logo_path:logoPath||null,name_source:config.name?'datamap.json':pkg.productName||pkg.displayName?'package.json':heading?readme:pkg.name?'package.json':pyproject?'pyproject.toml':'repository filename'};
}
function safeRepositorySvg(text){
 const doc=new DOMParser().parseFromString(text,'image/svg+xml'),root=doc.documentElement;if(root.localName!=='svg'||doc.querySelector('parsererror'))return null;
 const allowed=new Set(['svg','g','path','rect','circle','ellipse','line','polyline','polygon','defs','linearGradient','radialGradient','stop','clipPath','title','desc']);
 for(const el of [...root.querySelectorAll('*')])if(!allowed.has(el.localName))el.remove();
 for(const el of [root,...root.querySelectorAll('*')])for(const a of [...el.attributes]){if(/^on/i.test(a.name)||['href','xlink:href','style'].includes(a.name)||/url\(\s*(?!#)/i.test(a.value))el.removeAttribute(a.name);}
 return 'data:image/svg+xml,'+encodeURIComponent(new XMLSerializer().serializeToString(root));
}
async function scanRepositoryInBrowser(files,onStatus){
 const sources={};for(const [name,data] of Object.entries(files)){if(/\.(py|js|ts|tsx|jsx|rb|go|json|toml|ya?ml|ini|cfg|env)$/i.test(name)||/(^|\/)(requirements\.txt|Gemfile|go\.mod|\.env[^/]*)$/.test(name)){try{sources[name]=new TextDecoder('utf-8',{fatal:true}).decode(data);}catch{}}}
 if(!Object.keys(sources).length)throw Error('No supported source or configuration files found in this ZIP.');
 onStatus('Loading Python scanner… First scan downloads the runtime.');
 const code=`self.onmessage=async({data})=>{try{importScripts('https://cdn.jsdelivr.net/pyodide/v0.29.3/full/pyodide.js');const py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.29.3/full/'});postMessage({status:'Reading Python call sites…'});py.FS.mkdirTree('/app');py.FS.mkdirTree('/repo');py.FS.writeFile('/app/scanner.py',data.scanner);py.FS.writeFile('/app/services.json',data.catalog);for(const [name,source] of Object.entries(data.files)){if(name.startsWith('/')||name.split('/').includes('..'))throw Error('Unsafe path');const path='/repo/'+name;py.FS.mkdirTree(path.slice(0,path.lastIndexOf('/')));py.FS.writeFile(path,source);}const result=await py.runPythonAsync("import sys, json\\nsys.path.insert(0, '/app')\\nimport scanner\\njson.dumps(scanner.scan_repo('/repo'))");postMessage({result:JSON.parse(result)});}catch(e){postMessage({error:String(e.message||e)});}};`;
 const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'})),worker=new Worker(url);URL.revokeObjectURL(url);
 return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{worker.terminate();reject(Error('Scanner timed out. Try a smaller ZIP or check your network connection.'));},120000);const done=(error,result)=>{clearTimeout(timer);worker.terminate();error?reject(Error(error)):resolve(result);};worker.onerror=e=>done(e.message||'Python runtime could not load.');worker.onmessage=({data})=>{if(data.status)onStatus(data.status);if(data.result)done(null,data.result);if(data.error)done(data.error);};worker.postMessage({files:sources,scanner:repositoryScannerSource(),catalog:repositoryServiceCatalog()});});
}
function repositoryDatabase(){return new Promise((resolve,reject)=>{const r=indexedDB.open('datamap-repositories',1);r.onupgradeneeded=()=>r.result.createObjectStore('snapshots',{keyPath:'scan_id'});r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
async function savedRepositories(){const db=await repositoryDatabase();return new Promise((resolve,reject)=>{const tx=db.transaction('snapshots'),r=tx.objectStore('snapshots').getAll();r.onsuccess=()=>resolve(r.result.sort((a,b)=>b.saved_at.localeCompare(a.saved_at)));r.onerror=()=>reject(r.error);tx.oncomplete=()=>db.close();});}
async function saveRepositorySnapshot(result){const db=await repositoryDatabase();return new Promise((resolve,reject)=>{const tx=db.transaction('snapshots','readwrite');tx.objectStore('snapshots').put(result);tx.oncomplete=()=>{db.close();resolve();};tx.onerror=()=>{db.close();reject(tx.error);};});}
function applyRepositorySnapshot(result){storeWrite('active-repository',result.scan_id);scan=result;state.preferences.workspace=result.workspace?.name||'NoteWell';delete state.preferences.workspaceLogo;state.selected=null;state.explorerQuery='';state.explorerLens='all';state.explorerType='all';state.mapType='all';state.zoom=1;document.title='DataMap — '+state.preferences.workspace+' workspace';}
function validateRepositoryScan(result,files) {
 if(!result||!Array.isArray(result.findings)||!/^[a-f0-9]{16}$/.test(result.scan_id))throw Error('The scanner did not return a valid source snapshot.');
 const entries=Object.entries(result.sources||{});
 if(entries.length!==result.files_scanned)throw Error('The source snapshot file count does not match.');
 for(const [path,text] of entries){if(!Object.hasOwn(files,path)||new TextDecoder('utf-8',{fatal:true}).decode(files[path])!==text)throw Error('Source verification failed: '+path);}
 for(const finding of result.findings)for(const evidence of finding.evidence){const source=result.sources[evidence.file];if(typeof source!=='string'||evidence.line<1||evidence.line>source.split(/\r?\n/).length)throw Error('Evidence does not belong to the imported source: '+evidence.file);}
 return result;
}
async function uploadRepository(file){
 if(!file||state.busy)return;if(!/\.zip$/i.test(file.name)||file.size>10000000){toast('Choose a repository ZIP under 10 MB.',true);return;}
 state.busy=true;modal('Importing repository',`<p id="repository-progress">Opening ZIP…</p><p>Repository contents stay in this browser. Source is parsed, never executed.</p>`);
 const progress=text=>{const el=$('#repository-progress');if(el)el.textContent=text;};
 try{const files=repoFiles(new Uint8Array(await file.arrayBuffer())),brand=repositoryBrand(files,file.name);const result=await scanRepositoryInBrowser(files,progress);validateRepositoryScan(result,files);result.root=file.name;result.source_archive=file.name;result.workspace=brand;result.uploaded=true;result.saved_at=new Date().toISOString();result.local_activity=[{timestamp:result.saved_at,tool:'scan_repo',input:{repository:file.name},transport:'browser',scan_id:result.scan_id}];
 if(brand.logo){try{const img=new Image();img.src=brand.logo;await img.decode();}catch{brand.logo=null;}}
 if(!state.user){state.user={name:'Workspace user'};storeWrite('session',state.user,true);}
 applyRepositorySnapshot(result);try{await saveRepositorySnapshot(result);}catch{toast('Scan ready. Browser storage is full, so this snapshot will not survive reload.',true);}
 closeModal();state.page='map';location.hash='map';toast(brand.name+' imported · '+result.findings.filter(f=>f.status==='active_call').length+' detected services');
 }catch(e){closeModal();toast(e.message==='invalid zip data'?'This ZIP is damaged or is not a valid ZIP archive.':e.message||'Repository import failed.',true);}finally{state.busy=false;render();}
}
async function restoreRepositorySnapshot(){if(location.protocol==='file:')return;try{if(storeRead('active-repository',null)==='demo')return;const rows=await savedRepositories();const chosen=rows.find(r=>r.scan_id===storeRead('active-repository',null))||rows[0];if(chosen&&!state.busy){applyRepositorySnapshot(chosen);render();}}catch{}}
restoreRepositorySnapshot();

function openDemoRepository(){if(!state.user){state.user={name:'Demo user'};storeWrite('session',state.user,true);}storeWrite('active-repository','demo');scan=JSON.parse($('#scan-data').textContent);state.preferences.workspace=scan.workspace?.name||'NoteWell';delete state.preferences.workspaceLogo;state.selected=null;state.explorerQuery='';state.explorerLens='all';state.explorerType='all';state.zoom=1;document.title='DataMap — '+state.preferences.workspace+' workspace';closeModal();state.page='map';location.hash='map';render();window.scrollTo(0,0);toast('Demo workspace opened');}
