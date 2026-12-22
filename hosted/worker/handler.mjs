// Frozen synthetic Python scan. These tools do not perform a fresh scan.
export function createHandler(payload){
 const {scan,html,markdown,mermaid}=payload;
 const tool=(name,description,properties={},required=[])=>({name,description,inputSchema:{type:'object',properties,required,additionalProperties:false},annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false}});
 const catalog=[tool('inspect_demo_repository','Inspect the saved deterministic Python scan of synthetic NoteWell. No fresh scan or local folder access.'),tool('get_evidence','Return saved source evidence using an exact service/file/line from the demo scan.',{service:{type:'string'},file:{type:'string'},line:{type:'integer'}},['service','file','line']),tool('generate_report','Generate a report and inventory from the saved synthetic scan. Returns working report URLs.')];
 const json=(body,status=200)=>new Response(JSON.stringify(body),{status,headers:{'content-type':'application/json','cache-control':'no-store','x-content-type-options':'nosniff'}});
 async function record(env,tool,input){if(!env.BUCKET)throw Error('Tool activity storage unavailable');const timestamp=new Date().toISOString();await env.BUCKET.put('calls/'+timestamp+'-'+crypto.randomUUID()+'.json',JSON.stringify({timestamp,tool,input,transport:'mcp',error:null,scan_id:scan.scan_id}));}
 async function activity(env){if(!env.BUCKET)return [];let objects=[],cursor;do{const p=await env.BUCKET.list({prefix:'calls/',cursor,limit:1000});objects.push(...p.objects);cursor=p.truncated?p.cursor:undefined;}while(cursor&&objects.length<3000);return Promise.all(objects.sort((a,b)=>b.key.localeCompare(a.key)).slice(0,80).map(async o=>JSON.parse(await(await env.BUCKET.get(o.key)).text())));}
 function evidence(a){const f=scan.findings.find(f=>f.service===a.service),e=f?.evidence.find(e=>e.file===a.file&&e.line===a.line);if(!e)throw Error('Use an exact service, file and line returned by this snapshot');const lines=scan.sources[e.file].split(/\r?\n/),start=Math.max(1,e.line-2),end=Math.min(lines.length,Math.max(e.line+3,e.end_line||e.line));return {scan_id:scan.scan_id,service:f.service,file:e.file,line:e.line,start_line:start,snippet:lines.slice(start-1,end).join('\n'),lines:lines.slice(start-1,end).map((text,i)=>({line:start+i,text,highlight:start+i===e.line}))};}
 return {async fetch(request,env){const url=new URL(request.url),p=url.pathname;
 if(request.method==='GET'){
 if(p==='/favicon.ico'||p==='/favicon.svg'){const encoded=html.match(/rel="icon"[^>]*href="data:image\/svg\+xml;base64,([^"]+)"/)?.[1];return encoded?new Response(Uint8Array.from(atob(encoded),c=>c.charCodeAt(0)),{headers:{'content-type':'image/svg+xml','cache-control':'public,max-age=86400'}}):new Response(null,{status:204});}
 if(p==='/'||p==='/report.html')return new Response(html,{headers:{'content-type':'text/html;charset=utf-8','x-content-type-options':'nosniff'}});
 if(p==='/api/status')return json({app:'DataMap',mode:'hosted-synthetic-snapshot',scanner:false,plugin:true});
 if(p==='/api/activity')return json(await activity(env));
 if(p==='/api/history')return json([{scan_id:scan.scan_id,files:scan.files_scanned,services:scan.findings.filter(f=>f.status==='active_call').length,risks:scan.findings.reduce((n,f)=>n+f.risk_flags.length,0),seconds:scan.elapsed_seconds}]);
 if(p==='/api/snapshot/'+scan.scan_id)return json(scan);
 if(p==='/subprocessors.md')return new Response(markdown,{headers:{'content-type':'text/markdown;charset=utf-8'}});
 if(p==='/diagram.mmd')return new Response(mermaid,{headers:{'content-type':'text/plain;charset=utf-8'}});
 return json({error:'Not found'},404);
 }
 if(request.method==='POST'&&p==='/mcp'){
 let rpc;try{const text=await request.text();if(text.length>64000)throw Error();rpc=JSON.parse(text);}catch{return json({jsonrpc:'2.0',id:null,error:{code:-32700,message:'Invalid JSON'}},400);}
 const reply=result=>json({jsonrpc:'2.0',id:rpc.id??null,result});
 if(rpc.method==='server/discover')return reply({supportedVersions:['2026-07-28'],capabilities:{tools:{}}});
 if(rpc.method==='initialize')return reply({protocolVersion:rpc.params?.protocolVersion||'2025-03-26',serverInfo:{name:'DataMap',version:'1.0.0'},capabilities:{tools:{}},instructions:'Use only saved evidence. Active calls are detected recipients; declarations are unconfirmed. Name-based data clues require human review. Do not infer storage regions. This is a synthetic saved scan.'});
 if(rpc.method?.startsWith('notifications/'))return new Response(null,{status:202});
 if(rpc.method==='ping')return reply({});
 if(rpc.method==='tools/list')return reply({tools:catalog});
 if(rpc.method==='tools/call'){const name=rpc.params?.name,args=rpc.params?.arguments||{};let output,input={};try{
 if(name==='inspect_demo_repository'){const {sources,...summary}=scan;output={...summary,mode:'saved-synthetic-snapshot',report_url:url.origin+'/report.html#map'};}
 else if(name==='get_evidence'){output=evidence(args);input={service:output.service,file:output.file,line:output.line};}
 else if(name==='generate_report')output={scan_id:scan.scan_id,report_url:url.origin+'/report.html#reports',inventory_url:url.origin+'/subprocessors.md',diagram_url:url.origin+'/diagram.mmd',markdown,mode:'saved-synthetic-snapshot'};
 else throw Error('Unknown tool');
 await record(env,name,input);return reply({content:[{type:'text',text:JSON.stringify(output)}],isError:false});
 }catch(e){return reply({content:[{type:'text',text:e.message}],isError:true});}}
 return json({jsonrpc:'2.0',id:rpc.id??null,error:{code:-32601,message:'Method not found'}});
 }
 return json({error:'Hosted mode displays a saved demo snapshot. Use Python locally for new scans.'},405);
 }};
}
