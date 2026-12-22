import fs from 'node:fs';
const payload=JSON.parse(fs.readFileSync('payload.json','utf8'));
fs.mkdirSync('dist/server',{recursive:true});fs.mkdirSync('dist/.openai',{recursive:true});
fs.writeFileSync('dist/server/index.js',fs.readFileSync('worker/handler.mjs','utf8')+'\nexport default createHandler('+JSON.stringify(payload)+');\n');
fs.copyFileSync('.openai/hosting.json','dist/.openai/hosting.json');
