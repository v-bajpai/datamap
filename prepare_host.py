from pathlib import Path
import sys,json,re
sys.path.insert(0,'datamap')
import report
p=Path('datamap/hosted');scan=json.loads(Path('datamap/artifacts/scan.json').read_text())
scan['root']='Synthetic NoteWell demo';scan['repository_url']=None
html=report.interactive_document(scan)
html=html.replace('Local demo access. No password or account required.','Synthetic demo access. No password or account required.').replace('Your repository stays on your machine. No code is uploaded and no paid APIs are called.','Only synthetic NoteWell source is included. No paid API calls.').replace('datamap / tool_calls.jsonl','datamap / hosted tool log').replace('Reading the local tool log…','Reading tool activity…').replace('Local log','Tool log').replace('Full output is preserved in tool_calls.jsonl.','This record tracks a hosted tool invocation.').replace('The log is unavailable offline','No tool calls recorded yet').replace('Open the local Python app server to read recorded calls.','Call a DataMap plugin tool, then refresh this log.')
(p/'payload.json').write_text(json.dumps({'scan':scan,'html':html,'markdown':Path('datamap/artifacts/subprocessors.md').read_text(),'mermaid':Path('datamap/artifacts/diagram.mmd').read_text()}))
