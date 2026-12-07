#!/usr/bin/env python3
from pathlib import Path
import subprocess,shutil,json,hashlib,sys,importlib.util
P=Path(__file__).resolve().parents[1]
def ver(cmd):
 try:
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=15);return {'exit_code':r.returncode,'output':(r.stdout+r.stderr).strip()}
 except Exception as e:return {'error':str(e)}
tools={n:shutil.which(n) for n in ['kicad-cli','python3','git','vivado','vitis','xsct','iverilog','verilator','yosys','tclsh','pdftotext']}
a={'audit_date':'2026-12-07','executables':tools,'versions':{n:ver(c) for n,c in {'kicad':['kicad-cli','version'],'python':['python3','--version'],'git':['git','--version']}.items()},'libraries':{n:{'path':v,'exists':Path(v).exists(),'count':len(list(Path(v).glob(glob))) if Path(v).exists() else 0} for n,v,glob in [('symbols','/usr/share/kicad/symbols','*.kicad_sym'),('footprints','/usr/share/kicad/footprints','*.pretty'),('3dmodels','/usr/share/kicad/3dmodels','*'),('packages3d','/usr/share/kicad/packages3d','*')]},'vivado_installer_destination':'/mnt/tools/2025.2','destination_exists':Path('/mnt/tools/2025.2').exists(),'notes':['Installer configuration is not proof of installation','License file contents were not inspected','No privileged installs performed','No simulator or synthesis results claimed']}
(P/'docs/setup/environment-audit.json').write_text(json.dumps(a,indent=2)+'\n')
files=list((P/'docs/references').glob('*.pdf'))+list((P/'docs/references').glob('*pkg.web.txt'))+list((P/'hardware/libraries').rglob('*.kicad_*'))
manifest={'tool_target':{'KiCad':'9.0.7','KiCad_MCP':'4.22.6','Vivado':'2025.1','part':'xc7z020clg400-1'},'build_locked':False,'reason':'Vivado and full ADI HDL commit/tool tuple absent; manufacturer DDR base datasheet absent','assets':[{'path':str(p.relative_to(P)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)]}
(P/'docs/setup/dependency-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps(a,indent=2))
