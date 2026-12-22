import assert from 'node:assert/strict';import fs from 'node:fs';import {createHandler} from './worker/handler.mjs';
const payload=JSON.parse(fs.readFileSync('payload.json','utf8')),handler=createHandler(payload),objects=new Map();
const env={BUCKET:{put:async(k,v)=>objects.set(k,v),list:async()=>({objects:[...objects.keys()].map(key=>({key})),truncated:false}),get:async k=>({text:async()=>objects.get(k)})}};
const call=async(method,params)=>{const r=await handler.fetch(new Request('https://demo.test/mcp',{method:'POST',body:JSON.stringify({jsonrpc:'2.0',id:1,method,params})}),env);return r.json();};
assert.equal((await call('tools/list')).result.tools.length,3);
let r=await call('tools/call',{name:'inspect_demo_repository'});assert.equal(r.result.isError,false);assert.equal(JSON.parse(r.result.content[0].text).findings.filter(f=>f.status==='active_call').length,6);
r=await call('tools/call',{name:'get_evidence',arguments:{service:'Sentry',file:'telemetry.py',line:12}});assert.match(JSON.parse(r.result.content[0].text).snippet,/request_body/);
r=await call('tools/call',{name:'get_evidence',arguments:{service:'Sentry',file:'../secret',line:12}});assert.equal(r.result.isError,true);
r=await call('tools/call',{name:'generate_report'});assert.match(JSON.parse(r.result.content[0].text).report_url,/#reports$/);
const log=await(await handler.fetch(new Request('https://demo.test/api/activity'),env)).json();assert.equal(log.length,3);assert.ok(log.every(e=>e.transport==='mcp'));
assert.ok(!payload.html.includes('/Users/ravenaananth'));
console.log('Passed: discovery, six recipients, exact evidence, invalid evidence rejection, report links, persistent-log contract, no local username paths. Test calls used isolated mock storage.');

const icon=await handler.fetch(new Request('https://demo.test/favicon.ico'),env);assert.equal(icon.status,200);assert.match(icon.headers.get('content-type'),/image\/svg/);assert.match(await icon.text(),/<svg/);
const exportedInventory=await(await handler.fetch(new Request('https://demo.test/subprocessors.md'),env)).text();assert.match(exportedInventory,/^# Service inventory/);assert.match(exportedInventory,/Service credential \(own API key\)/);
console.log('Passed: fallback favicon and consistent exported inventory wording.');
