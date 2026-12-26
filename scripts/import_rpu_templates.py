#!/usr/bin/env python3
"""RPU-1 reference importer. Python 3.9+, Git. Run from repository root.
Downloads shallow, unmodified snapshots. No checkout, submodules,
Git LFS downloads, builds, or edits to the RPU-1 hardware and Git configuration.
"""
import argparse, datetime, json, os, re, shutil, stat, subprocess
import sys, tempfile, zipfile
from pathlib import Path, PurePosixPath

# A target is a search hint, not proof of an installed component.
REPOS = {
 "zynq-ddr": ("findasifrahman/zynq_soc_board_v1","XC7Z020-2CLG400I, 2 x MT41K256M16TW-107 IT:P, USB3320C. W25Q128, RTL8211F."),
 "murphy": ("MillePoels/MurPhySDR","AD9364 + FT601Q-B-T, Artix-7, hardware/kicad."),
 "zynq-sdr": ("kangyuzhe666/ZYNQ7010-7020_AD9363","Zynq CLG400 + AD9363. Check PCB revision and impedance."),
 "usb-hub": ("shyver/Industrial-USB3-Hub-USB5744","USB5744 hub. Check upstream connector and power topology."),
 "ftdi": ("antmicro/ftdi-toolkit","FT2232H/FT4232H, level shifting. Verify Vivado separately."),
 "ss-mux": ("TheHexaCube/hexahub","HD3SS3212IRKSR SuperSpeed mux."),
 "cc": ("xmyoot/custom-round-pcb-led-flash","TUSB320LAI mentioned in design description. CC only."),
 "ethernet": ("azonenberg/latentpacket","DP83867 family, QFN48. Do not copy PAP64 pin numbers."),
 "flash": ("PTR-projects/PTR_mega_hardware","W25Q256JV. Check ordering code and boot mode."),
 "ulpi": ("twam/PmodUsbUlpi","USB3320 PHY on separate module."),
 "sdr5": ("gabriel-tenma-white/sdr5","Zynq + DDR3 x32 + AD9363, gEDA. Symbols: https://github.com/gabriel-tenma-white/sym"),
 "dongle": ("john-luan/SDR-dongle","Zynq + AD936x. Read README about layout problems."),
 "som": ("pinguz97/Zynq-SoM","Zynq 7020 + DDR3L, KiCad."),
 "hub-alt": ("bluesatunsw/owr","USB5744/2G alternative board."),
 "eagle": ("zkf0100007/EagleSDR-Pi","Zynq SDR. Verify actual schematic and CAD availability."),
}
DEFAULT = list(REPOS)[:9]
PARTS = "XC7Z020 XC7Z010 AD9364 AD9363 FT601Q-B FT601 FT2232HL FT2232H USB5744 USB3320 DP83867IR DP83867 MT41K256M16TW W25Q256JV W25Q128 HD3SS3212 TUSB320LAI TUSB320".split()
CAD = {".kicad_pcb",".kicad_sch",".pcb",".sch",".brd",".pcbdoc",".schdoc"}
KEEP = CAD | {".kicad_pro",".kicad_prl",".kicad_sym",".kicad_mod",".pro",".lib",".dcm",".mod",".sym",".fp",".prjpcb",".schlib",".pcblib",".pdf",".csv",".xlsx",".ods",".md",".txt",".kicad_dru",".kicad_wks",".step",".stp",".wrl",".kicad_jobset",".json",".dsn"}
SKIP = {"node_modules","__pycache__",".git","build",".venv"}
META = ".rpu-source.json"

def git(*args,cwd=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    p = subprocess.run(["git","-c","core.hooksPath="+os.devnull,*args], cwd=cwd,
        env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=360)
    if p.returncode:
        raise RuntimeError(p.stderr.decode(errors="replace").strip()[-600:])
    return p.stdout.decode().strip()

def extract(zpath, target):
    count = size = 0
    with zipfile.ZipFile(zpath) as z:
        for i in z.infolist():
            p = PurePosixPath(i.filename)
            if (i.is_dir() or p.is_absolute() or ".." in p.parts or
                set(p.parts) & SKIP or ":" in i.filename or "\\" in i.filename or
                stat.S_ISLNK(i.external_attr >> 16) or p.name == META):
                continue
            n = p.name.lower()
            if not (p.suffix.lower() in KEEP or n in ("sym-lib-table","fp-lib-table")
                    or n.startswith(("license","licence","copying","notice","readme","copyright"))):
                continue
            size += i.file_size
            if size > 1024**3:
                raise ValueError("Selected files exceed 1 GiB")
            out = target.joinpath(*p.parts)
            out.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src, out.open("xb") as dst:
                shutil.copyfileobj(src,dst)
            count += 1
    return count

def inspect(root):
    files, hits, licenses, lfs = [], {}, [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file(): continue
        rel = p.relative_to(root).as_posix()
        if p.name.lower().startswith(("license","licence","notice","copying","copyright")):
            licenses.append(rel)
        ext = p.suffix.lower()
        with p.open("rb") as f:
            if f.read(50).startswith(b"version https://git-lfs.github.com/spec/"):
                lfs.append(rel)
                continue
        if ext not in CAD | {".csv"}: continue
        if ext in CAD: files.append(rel)
        if p.stat().st_size > 128*1024**2: continue
        # Search text only. Paths and evidence types allow manual verification.
        found = set()
        with p.open("rb") as f:
            tail = b""
            for buf in iter(lambda:f.read(1024*1024),b""):
                data = tail + buf.upper()
                found.update(x for x in PARTS if x.encode() in data)
                tail = data[-64:]
        for x in sorted(found): hits.setdefault(x,[]).append(rel)
    return dict(cad=files, mentions=hits, license_files=licenses, lfs_pointers=lfs)

def save(path, data):
    with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=path.parent,delete=False) as t:
        t.write(data)
    Path(t.name).replace(path)

def snapshot(root,key,refresh):
    repo,note=REPOS[key]
    url="https://github.com/"+repo
    folder=root/key
    if folder.is_symlink(): raise RuntimeError("Refusing symlink directory")
    if folder.exists() and not refresh:
        if not (folder/META).is_file(): raise RuntimeError("Unmanaged folder preserved")
        info=json.loads((folder/META).read_text(encoding="utf-8"))
        if info.get("repo") != repo: raise RuntimeError("Unexpected repository, preserved")
        return "existing",info
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp)
        local=tmp/"git"
        git("clone","--depth=1","--single-branch","--no-tags","--no-checkout",url+".git",str(local))
        sha=git("rev-parse","HEAD",cwd=local)
        if not re.fullmatch("[0-9a-f]{40,64}",sha): raise ValueError("Invalid commit")
        if folder.exists():
            folder=root/(key+"-"+sha[:12])
            if folder.exists():
                if folder.is_symlink(): raise RuntimeError("Refusing symlink directory")
                info=json.loads((folder/META).read_text(encoding="utf-8"))
                if info.get("commit")!=sha: raise RuntimeError("Existing folder preserved")
                return "existing",info
            if (root/key/META).is_file():
                info=json.loads((root/key/META).read_text(encoding="utf-8"))
                if info.get("commit")==sha: return "existing",info
        zipfile_path=tmp/"snapshot.zip"
        git("archive","--format=zip","-0","--output="+str(zipfile_path),"HEAD",cwd=local)
        stage=tmp/"out"
        stage.mkdir()
        count=extract(zipfile_path,stage)
        info=dict(repo=repo,url=url,commit=sha,note=note,folder=folder.name,
            imported_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            selected_files=count,**inspect(stage))
        if not info["cad"] and not any(stage.rglob("*.pdf")):
            raise RuntimeError("No accessible CAD/PDF files. Check submodules or LFS.")
        save(stage/META,json.dumps(info,ensure_ascii=False,indent=2))
        if folder.exists(): raise RuntimeError("Destination appeared; preserved")
        stage.rename(folder)
        return "imported",info

def report(root,errors):
    rows=[]
    for f in sorted(root.glob("*/"+META)):
        if f.parent.is_symlink() or f.is_symlink(): continue
        try:
            a=json.loads(f.read_text(encoding="utf-8"))
            if not isinstance(a,dict) or not all(k in a for k in ("repo","commit","url","note")): continue
            a.update(inspect(f.parent),folder=f.parent.name)
            rows.append(a)
        except (ValueError,OSError) as exc: errors[f.parent.name]=str(exc)
    save(root/"REFERENCES.json",json.dumps(dict(projects=rows,errors=errors),indent=2,ensure_ascii=False))
    lines=["# RPU-1 · аппаратные референсы","","Совпадения по тексту CAD и CSV требуют сверки с BOM и схемой. Уточните корпус, ревизию и лицензию перед переносом.","","## Упоминания компонентов",""]
    for part in PARTS:
        matches=[a["folder"] for a in rows if part in a["mentions"]]
        lines.append("- **"+part+"** — "+(", ".join(matches) or "нет текстовых совпадений"))
    for a in rows:
        lines.extend(["","## ["+a["repo"]+"]("+a["url"]+"/tree/"+a["commit"]+")","",a["note"],"",
            "Лицензии и уведомления — "+(", ".join(a["license_files"]) or "проверить вручную"),
            "","Файлы CAD",""])
        for f in a["cad"]:
            lines.append("- ["+f+"](<"+a["folder"]+"/"+f+">) "+", ".join(k for k,v in a["mentions"].items() if f in v))
        if not a["cad"]: lines.append("Исходники CAD не найдены. Проверьте PDF.")
        if a["lfs_pointers"]: lines.append("Есть незагруженные файлы Git LFS. Список в REFERENCES.json.")
    if errors: lines.extend(["","## Ошибки",""]+["- "+k+" — "+v for k,v in errors.items()])
    save(root/"INDEX.md","\n".join(lines)+"\n")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=Path("templates/github-rpu"))
    p.add_argument("--list",action="store_true")
    p.add_argument("--all",action="store_true",help="Include optional projects")
    p.add_argument("--only",nargs="+",choices=list(REPOS))
    p.add_argument("--refresh",action="store_true",help="New commit goes into a separate directory")
    p.add_argument("--index-only",action="store_true",help="Offline rescan, no Git required")
    a=p.parse_args()
    if a.list:
        for k,(repo,note) in REPOS.items(): print("*" if k in DEFAULT else "-",k,repo,note)
        return 0
    root=a.output.expanduser().resolve()
    root.mkdir(exist_ok=True,parents=True)
    errors={}
    if not a.index_only:
        if not shutil.which("git"): p.error("Install Git first")
        for key in a.only or (list(REPOS) if a.all else DEFAULT):
            print("Checking",REPOS[key][0],flush=True)
            try:
                status,info=snapshot(root,key,a.refresh)
                print(status,info["folder"],info["commit"][:12],len(info["cad"]),"CAD files",flush=True)
            except Exception as exc:
                errors[key]=str(exc)
                print("ERROR",key,exc,file=sys.stderr,flush=True)
    report(root,errors)
    print(root/"INDEX.md","Errors:",len(errors))
    return int(bool(errors))

if __name__=="__main__":
    sys.exit(main())
