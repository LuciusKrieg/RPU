#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,collections
P=Path(__file__).resolve().parents[1];old=json.loads((P/'docs/validation/FILE-MANIFEST.json').read_text());prev={x['path']:x for x in old['files']}
owner={'docs/references/ug865-Zynq-7000-Pkg-Pinout.pdf','docs/references/ug933-Zynq-7000-PCB.pdf','docs/references/ds187-XC7Z010-XC7Z020-Data-Sheet.pdf','docs/references/ug471_7Series_SelectIO.pdf'}
files=[]
for f in sorted(P.rglob('*')):
 if not f.is_file() or any(x in f.parts for x in ['.git','.kicad-mcp','__pycache__']) or f.name=='fp-info-cache' or f.name.endswith(('.pyc','.lck','.bak','.kicad_prl')):continue
 name=f.relative_to(P).as_posix()
 if name=='docs/validation/TASK-002-FILE-MANIFEST.json':continue
 digest=hashlib.sha256(f.read_bytes()).hexdigest()
 status='preexisting_owner_reference_preserved' if name in owner else 'unchanged_task001_manifest' if name=='docs/validation/FILE-MANIFEST.json' else 'unchanged_task001' if name in prev and prev[name]['sha256']==digest else 'modified_task001' if name in prev else 'created_task002'
 files.append(dict(path=name,bytes=f.stat().st_size,sha256=digest,status=status))
out={'date':'2026-12-07','scope':'RPU-1 only; excludes self/git/ignored MCP/runtime/font/footprint caches','compared_to':'docs/validation/FILE-MANIFEST.json','files':files,'removed_from_original_path':[n for n in prev if not (P/n).exists()],'owner_reference_files_not_claimed_as_agent_created':sorted(owner)}
(P/'docs/validation/TASK-002-FILE-MANIFEST.json').write_text(json.dumps(out,indent=2)+'\n')
print('Manifest:',dict(collections.Counter(f['status'] for f in files)))
