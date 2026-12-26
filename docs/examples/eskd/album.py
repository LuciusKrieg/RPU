"""Generate review drawings for RPU-D1, primary assembly, from a current KiCad export.
Run from this directory with the gost-drafting venv. See README.md for verification.
"""
from pathlib import Path
import collections as co, csv, itertools, re, os, sys, subprocess, xml.etree.ElementTree as ET
import importlib.util
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
HW=ROOT/'hardware'
D=OUT/'work'
D.mkdir(exist_ok=True)
for k,v in [('MPLCONFIGDIR',D/'mpl'),('XDG_CACHE_HOME',D/'cache'),('MPLBACKEND','Agg'),
            ('ESKD_FONT',Path.home()/'.local/share/fonts/gosttypeb.ttf')]:
    os.environ.setdefault(k,str(v))
sys.path[:0]=[str(Path.home()/'.codex/skills/gost-drafting/scripts'),str(ROOT/'scripts')]
import sexpr, eskd as E, normcheck as N, ugo as U, textdocs as T, ezdxf
import logging
logging.getLogger('fontTools').setLevel(logging.ERROR)
assert E.FONT_FILE and __debug__
W=0.35
BASE='ДЕМО.464514.001'
CODE=BASE+'Э3'
PE=BASE+'ПЭ3'
assert not (N.check_code(CODE) or N.check_code(PE))
files=OUT/'sheets'
files.mkdir(exist_ok=True)
def cmd(*args):
    subprocess.run(args,cwd=ROOT,check=True)
def readcsv(path):
    with open(path,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def nat(s):
    return [int(z) if z.isdigit() else z for z in re.split(r'(\d+)',s)]
def series(s):
    out=[]
    for part in s.split():
        if '-' not in part:out.append(part);continue
        prefix,a,b=re.fullmatch(r'([A-Z]+)(\d+)-(\d+)',part).groups()
        out.extend(prefix+str(i) for i in range(int(a),int(b)+1))
    return out

def load():
    xml=D/'project.xml'
    if not os.getenv('REUSE_XML') or not xml.exists():
        cmd('kicad-cli','sch','export','netlist','--format','kicadxml','-o',xml,HW/'RPU-1.kicad_sch')
        cmd('python3','tests/validate_structure.py','--netlist',xml)
        cmd('python3','tests/validate_root.py','--netlist',xml)
    doc=ET.parse(xml)
    comps={el.get('ref'):el for el in doc.findall('components/comp')}
    bom={}
    for path in sorted((HW/'bom').glob('*.csv')):
        if path.name.startswith('preliminary'):continue
        for row in readcsv(path):
            r=row['reference']
            assert r not in bom and row['value']==comps[r].findtext('value') and row['footprint']==comps[r].findtext('footprint'),r
            bom[r]=row
    assert comps.keys()-bom.keys()=={'U1'}
    pins=co.defaultdict(dict)
    for n in doc.findall('nets/net'):
        for p in n.findall('node'):
            r,pad=p.get('ref'),p.get('pin')
            assert pad not in pins[r]
            pins[r][pad]=n.get('name'),p.get('pinfunction',''),p.get('pintype')
    assert set(pins)==set(comps)
    sec={r:e.find('sheetpath').get('names').strip('/').split('/')[-1].split('_')[0] for r,e in comps.items()}
    multi={}
    for ref,lib,units in [('U1','Zynq','02 02 02 02 03 03 03 14 04 04'),('U43','AD9364','06 06 07 08 09')]:
        tree=sexpr.load(HW/f'libraries/symbols/RPU_{lib}.kicad_sym')
        part=next(x for x in sexpr.get(tree,'symbol') if x[1]==comps[ref].find('libsource').get('part'))
        for unit in sexpr.get(part,'symbol'):
            i=int(unit[1].split('_')[-2])
            for term in sexpr.get(unit,'pin'):
                pad=sexpr.get(term,'number')[0][1]
                assert (ref,pad) not in multi
                multi[ref,pad]=(i,units.split()[i-1])
        assert {k for a,k in multi if a==ref}==set(pins[ref])
    return comps,pins,bom,sec,multi
comps,pins,bom,sec,multi=load()
values={r:e.findtext('value') for r,e in comps.items()}
dnp={r for r,e in comps.items() if e.find('property[@name="dnp"]') is not None}
assert dnp=={'C202','C628','C629'}
def alias(r):
    a,i=re.fullmatch('([A-Z]+)([0-9]+)',r).groups()
    if a=='U':
        if int(i) in [7,41,50]:return 'VD'+i
        if int(i) in [1,2,3,4,5,6,8,10,22,40,44,46,48,49,51,52,53]:return 'DD'+i
        return 'DA'+i
    if a=='J': return ('XW' if i in '56' else 'XS' if i in '34' else 'XP')+i
    if r=='D4':return 'HL4'
    if r=='Y4':return 'ZQ4'
    return {'FB':'L','D':'VD','Q':'VT','JP':'XJ','TP':'X','Y':'G'}.get(a,a)+i
assert len(set(map(alias,comps)))==len(comps)
def short(n):
    if n=='GND':return 'Общий'
    if n.startswith('unconnected-'):return '×'
    return n.split('/')[-1].replace('Net-(','N(').replace('~{OE}','nOE')
netnames={n for pp in pins.values() for n,f,t in pp.values() if not n.startswith('unconnected-')}
assert len(netnames)==len({short(n) for n in netnames})
def net(r,p):
    return short(pins[r][str(p)][0])
def val(r,full=False):
    v=values[r]
    if v=='TBD':return 'Подбор'
    if r.startswith('FB'):return v.split('R')[0]+' Ом'+(' при 100 МГц' if full else '')
    if r=='Y4':return '30 МГц'
    if r[0] not in 'RLC':return v
    v=v.replace('3k9','3.9k').replace('6V3','6,3V')
    parts=v.split()
    m=re.fullmatch(r'([\d.]+)([a-zA-Z]*)',parts[0])
    unit={'R':'Ом','k':'кОм','uF':'мкФ','u':'мкФ','n':'нФ','nF':'нФ','pF':'пФ','uH':'мкГн','nH':'нГн'}[m[2]]
    label=m[1].replace('.',',')+' '+unit
    if full:
        for x in parts[1:]:
            label+=' '+('±' if '%' in x else '')+x.replace('V',' В').replace('%',' %').replace('.',',')
    return label
def fmtpin(s):
    if s in ('GND','Reserved','SHIELD'):return {'GND':'Общ.','Reserved':'Резерв','SHIELD':'Экран'}[s]
    return s.replace('~{','!').replace('_{','').replace('}','')
def fit(s,width,z=E.S35):
    size=min(z,(width-0.7)/max(E.tw(s),0.01))
    if size*3.5<1.8:raise ValueError((s,width,size))
    return size
def text(s,x,y,t,width=None,z=E.S35,ha='center',**kw):
    return s.text(x,y,t,size=fit(t,width,z) if width else z,ha=ha,**kw)
def ground(s,x,y):
    s.line((x,y),(x,y-3),W)
    s.line((x-3,y-3),(x+3,y-3),.7)
def dot(s,x,y):s.dot((x,y),.66)
def ln(s,x,y,a,b):s.line((x,y),(a,b),W)
def tag(s,x,y,label,w=42,ha='center',z=E.S25):
    text(s,x,y+(2.55 if z==E.S25 else 3.35),label,w,z,ha)
pages=[]
marks={}
def mark(r,p,name):
    key=(r,str(p))
    assert key not in marks and net(*key)==name,(key,name)
    assert multi.get(key,(0,sec[r]))[1]==current[0],(r,p,current)
    marks[key]=current[1]
def allrefs(key):
    return {r for r in comps if sec[r]==key and r not in ('U1','U43')}
def page(key,title,left=None,right=None,custom=None):
    pages.append((key,title,left or [],right or [],custom))

def partname(r):
    code={'U1':'ПЛИС','U2':'ОЗУ','U3':'ОЗУ','U4':'USB','U5':'HUB','U6':'PHY','U7':'ЭСР','U8':'FIFO','U9':'MUX',
          'U10':'PD','U20':'СН','U21':'КОМП','U22':'1','U33':'VTT','U36':'СБР','U40':'FLASH','U41':'ЭСР',
          'U42':'СБР','U43':'РЧ','U44':'&','U45':'СН','U46':'1','U47':'MUX','U51':'RTX','U52':'RTX','U53':'1',
          'U38':'СН','U39':'СН','D1':'ЭСР','Q1':'ПТ','Q2':'ПТ','JP1':'ПЕР'}
    return code.get(r, 'G' if r.startswith('Y') else 'DC/DC')
unitnames={'U2':['Данные и команды','Питание'],'U3':['Данные и команды','Питание'],'U1':['Банк 500','Банк 501','Данные памяти','Команды памяти','Банк 34','Банк 35','Банк 13','Конфигурация','Питание','Общий провод'],
           'U43':['Данные','Управление','Радиотракт','Питание','Опорная частота']}
def keypads(r,u):
    if r in ('U2','U3'):
        return [p for p in pins[r] if (net(r,p) in ('Общий','+1V35_DDR','DDR_VREF'))==(u==2)]
    return [p for p in pins[r] if not u or multi[r,p][0]==u]
def device(r,u=0,pitch=6):
    ps=keypads(r,u)
    def score(p):
        n,f,t=pins[r][p]
        k=0 if t=='input' else 1 if t=='power_in' and n!='GND' else 5 if t.startswith(('output','open_collector','power_out')) else 4 if t=='bidirectional' else 3 if n=='GND' else 2
        if n.startswith('unconnected-'):k=3
        return (k,nat(f),nat(p))
    ordered=sorted(ps,key=score)
    half=(len(ps)+1)//2
    def order(p):
        n,f,t=pins[r][p]
        return (n=='GND', n.startswith('unconnected-'), n.startswith('+'),nat(n),nat(p))
    groups=[sorted(ordered[:half],key=order),sorted(ordered[half:],key=order)]
    def render(s,x,top):
        mid=x+92
        label=alias(r)+(f'.{u}' if u else '')
        cap=values[r] if not u else values[r]+'   '+unitnames[r][u-1]
        if r=='JP1':cap='Выбор загрузки. Контакты 1 и 2 — QSPI, 2 и 3 — JTAG'
        text(s,mid,top-3,label,z=E.S50)
        text(s,mid,top-10,cap.replace('   ',' — '),168,E.S35)
        h=half*pitch+6
        y=top-16
        wm=19
        maxf=max(E.tw(fmtpin(pins[r][p][1]),E.S25) for p in ps)
        wa=max(15,min(39,maxf+3))
        if maxf>38:wa=39
        wide=wm/2+wa
        with s.group('ugo'):
            s.box(mid-wide,y-h,mid+wide,y,label)
            s.rect(mid-wide,y-h,2*wide,h,W,track=False)
            for sg in (-1,1):
                s.line((mid+sg*wm/2,y),(mid+sg*wm/2,y-h),W,track=False)
            text(s,mid,y-5,partname(r),wm-2,E.S35)
        for sg,group in zip((-1,1),groups):
            edge=mid+sg*wide
            end=mid+sg*91
            rows=[y-3-(j+.5)*pitch for j in range(len(group))]
            for i,p in enumerate(group):
                yy=rows[i]
                n,f,t=pins[r][p]
                a=net(r,p)
                mark(r,p,a)
                text(s,edge-sg*wa/2,yy,fmtpin(f),wa-2,E.S25,track=False)
                tag(s,edge+sg*4.6,yy,p,8)
                inv=f.startswith('~{') or (r in ['U22','U46','U53'] and f=='Y')
                if inv:s.circle((edge+sg*.85,yy),.85,W)
                e=edge+sg*(1.7 if inv else 0)
                bus=edge+sg*10
                if a=='×':
                    ln(s,e,yy,bus,yy)
                    for d in (-1,1):ln(s,bus-1,yy-d,bus+1,yy+d)
                    continue
                prev=i>0 and net(r,group[i-1])==a
                nxt=i+1<len(group) and net(r,group[i+1])==a
                ln(s,e,yy,end if not prev else bus,yy)
                if nxt:
                    ln(s,bus,yy,bus,rows[i+1])
                    dot(s,bus,yy)
                if not prev:tag(s,(bus+end)/2,yy,a,abs(bus-end)-1)
                if t=='bidirectional':
                    for dx,ds in [(2.1,1),(5,-1)]:
                        xx=edge+sg*(dx+(1.6 if inv else 0))
                        for v in [-.54,.54]:
                            ln(s,xx,yy,xx+sg*ds*1.25,yy+v)
    return (22 if r=='U1' and u in (5,7) else 24)+half*pitch,render

def conn(r):
    ps=sorted(pins[r],key=nat)
    def render(s,x,top):
        head=alias(r)+' — '+values[r]
        if r in ('J1','J2'):head+='    Контакт '+('1' if r=='J1' else '4')+' только для измерения напряжения'
        text(s,x+92,top-4,head,175,E.S35)
        cells=[]
        for p in ps:
            a=net(r,p)
            mark(r,p,a)
            func=fmtpin(pins[r][p][1])
            cells.append([p,func if not func.startswith('Pin_') else 'Контакт',a if a!='×' else 'Свободен'])
        s.table(x+15,top-10,['Конт.','Назначение','Цепь'],cells,[22,55,77],h=6.5,hh=8,size=E.S25)
    return 22+6.5*len(ps),render

def bank(rr):
    refs=series(rr)
    a=net(refs[0],1)
    assert len(refs)<=7 and all(net(k,1)==a and net(k,2)=='Общий' for k in refs),(rr,a)
    def render(s,x,top):
        y=top-10
        start=x+min(55,(184-len(refs)*24)/2+15)
        sep=min(31,(x+165-start)/max(1,len(refs)-1))
        xs=[start+i*sep for i in range(len(refs))]
        tag(s,x+2,y,a,65,'left',E.S35)
        ln(s,x+1,y,xs[-1],y)
        if len(xs)>1:ln(s,xs[0],y-18,xs[-1],y-18)
        for i,(r,xx) in enumerate(zip(refs,xs)):
            mark(r,1,a);mark(r,2,'Общий')
            if i<len(xs)-1:dot(s,xx,y)
            if 0<i<len(xs)-1:dot(s,xx,y-18)
            U.capacitor(s,(xx,y),-90,lead=8.25,polar=r=='C100')
            text(s,xx+5.4,y-6,alias(r)+('*' if r in dnp else ''),18,E.S25,'left')
            text(s,xx+5.4,y-12,val(r),18,E.S25,'left')
        ground(s,xs[0],y-18)
        if len(xs)>1:dot(s,xs[0],y-18)
    return 35,render

def strings(rr,pitch=16):
    refs=series(rr)
    def render(s,x,top):
        mid=x+92
        for j,r in enumerate(refs):
            y=top-j*pitch-pitch/2
            label=alias(r)+('*' if r in dnp else '')
            p1,p2=(2,1) if r.startswith('D') else (1,2)
            a,b=net(r,p1),net(r,p2)
            mark(r,p1,a);mark(r,p2,b)
            value=val(r)
            if r.startswith('JP'):
                for offset in (-4,4):s.circle((mid+offset,y),1,W)
                s.arc((mid,y),4,0,180,W)
                size=5;value='Замкнута'
            elif r.startswith('R'):
                size=10
                U.resistor(s,(mid-size,y))
            elif r.startswith('C'):
                size=5.75
                U.capacitor(s,(mid-size,y))
            elif r.startswith(('FB','L')):
                size=10
                U.inductor(s,(mid-10,y),core=r.startswith('FB'))
                if r.startswith('FB'):value+=' / 100 МГц'
            elif r=='Y4':
                size=6
                U.quartz(s,(mid-6,y))
            elif r.startswith('D'):
                size=5+2.5*3**.5/2
                U.diode(s,(mid-size,y),kind='led' if r=='D4' else 'zener')
            else:raise ValueError(r)
            ln(s,x+2,y,mid-size,y);ln(s,mid+size,y,x+182,y)
            tag(s,x+33,y,a,60,z=E.S35)
            tag(s,x+151,y,b,60,z=E.S35)
            text(s,mid-15,y+4.1,label,21,E.S35)
            text(s,mid+21,y+4.1,value,40,E.S25)
    return len(refs)*pitch,render
def notes(*lines):
    def render(s,x,t):
        for i,b in enumerate(lines):text(s,x+2,t-5-7*i,b,179,E.S35,'left')
    return len(lines)*7+4,render
def points(rr):
    refs=series(rr)
    def render(s,x,top):
        for i,r in enumerate(refs):
            xx=x+(i%2)*92
            y=top-11-15*(i//2)
            a=net(r,1);mark(r,1,a)
            ln(s,xx+4,y,xx+62,y)
            s.circle((xx+63.5,y),1.5,W)
            tag(s,xx+32,y,a,55,z=E.S35)
            text(s,xx+70,y,alias(r),19,E.S35,'left')
    return 15*((len(refs)+1)//2)+1,render

def title(t):
    def render(s,x,top):text(s,x+92,top-5,t,181,E.S50)
    return 12,render
def bands(key,name,a,b):
    page(key,name,a,b)
def layout(s,x,blocks):
    total=sum(b[0] for b in blocks)
    assert total<=249.001,(current,total)
    gap=(249-total)/(len(blocks)+1)
    top=272-gap
    for height,fn in blocks:
        fn(s,x,top)
        top-=height+gap

K=device
A=strings
B=bank
H=title
def plan():
    bands('02','Процессорная система Zynq. Мультиплексированные выводы',
          [K('U1',1,7),K('Y5'),A('R530 C820'),points('TP40-42')],
          [K('U1',2,5.5),K('JP1'),A('R5-8',15)])
    bands('02','Интерфейс памяти процессорной системы',
          [K('U1',3,8),A('R9 R10',17)],
          [K('U1',4,9),A('R11'),notes('R9–R11 задают уровни при запуске процессорной системы.',
          'Цепи данных и команд памяти продолжены в разделе 05.')])
    bands('03','Программируемая логика. Интерфейсы приёмопередатчика и USB',
          [K('U1',5,5.3),K('U1',7,5.0)],
          [K('U1',6,6),notes('Банки 34 и 35 работают от общей шины +1V8_PL_IO.',
          'Линии данных приёмопередатчика см. в разделе 06.',
          'Параллельная шина FIFO продолжена в разделе 10А.',
          'Входы и выходы синхронизации см. в разделе 15.')])
    bands('04','Питание и общие выводы Zynq',
          [K('U1',9,6.6)],[K('U1',10,7)])
    bands('04','Развязка питания и фильтры Zynq',
          [B('C100-105'),B('C106-109 C202'),B('C110-112 C118-120'),B('C113-117'),
           B('C121-126'),B('C127-132'),notes('* C202 не устанавливать.')],
          [B('C133-139'),B('C140-145'),B('C146-151'),A('FB1-2 C152'),B('C200-201'),B('C203-204')])
    bands('05','Оперативная память DDR3L. Две микросхемы по 16 разрядов',
          [K('U2',1,7.3)],[K('U3',1,7.3)])
    bands('05','Питание и опорные входы микросхем памяти',[K('U2',2,9)],[K('U3',2,9)])
    bands('05','Согласование командных и адресных линий DDR3L',
          [term(500)],[term(512)])
    bands('05','Питание, опорное напряжение и калибровка DDR3L',
          [B('C800-804'),B('C805-809'),B('C810-814'),B('C815-819')],
          [B('C1-3'),A('R1-4 R524-525',22)])
    bands('06','Цифровой интерфейс приёмопередатчика AD9364',
          [K('U43',1,8),A('R570-573',19)],[K('U43',2,9),A('R574-577',19)])
    page('07','Высокочастотные цепи приёма и передачи',custom=rf)
    bands('08','Аналоговое и цифровое питание AD9364',
          [K('U43',4,6.2)],[B('C850-855'),B('C856-861'),B('C862-868'),B('C869-874'),B('C875-878 C884')])
    bands('08','Контроль питания и сброс AD9364',
          [K('U42'),K('U44'),A('R563-567',18)],[A('R560-562 C879-883',22)])
    bands('09','Внутренний генератор и выбор опорной частоты',
          [K('U45'),K('Y6'),K('U46'),A('C890-894',17),points('TP50-51')],
          [K('U47'),K('U43',5),A('R580-588 C895-897',13)])
    bands('10','Вход USB Type-C. Защита и коммутация пар',
          [conn('J3'),A('C300 R102',19)],
          [K('U9',pitch=7),K('U7'),A('C420-424',16)])
    bands('10','Концентратор USB 5744 и контроллер физического уровня',
          [K('U5',pitch=7.3)],[K('U6',pitch=7),K('Y1'),K('Y2')])
    bands('10','Мост отладки USB. Цепи JTAG и последовательного порта',
          [K('U4',pitch=6.7)],[K('Y3'),A('JP2-7',18),B('C321-324'),notes('Перемычки XJ2–XJ7 замкнуты медью на плате.')])
    bands('10','Питание, сброс и конфигурация устройств USB',
          [B('C302-308'),B('C309 C314'),B('C310-313 C315'),B('C325-330'),B('C331-335'),A('C318-320')],
          [A('C301 C316 C317 R101 R105-115',16)])
    bands('10A','Контроллер FT601. Параллельный интерфейс FIFO',
          [K('U8',pitch=5.55)],[A('C400-403 Y4 C404 C405 C425',19),notes(
          'Ёмкости C404 и C405 в исходном проекте не заданы.',
          'Их выбирают по параметрам резонатора ZQ4 и монтажа.')])
    bands('10A','Цепи управления и питания FT601',
          [A('R200-209',21)],[B('C406-409'),B('C410-413'),B('C414-419')])
    bands('10B','Согласование питания USB Power Delivery',
          [K('U10',pitch=7),points('TP30-37'),A('R307-311',14)],
          [K('D1'),A('R302 C501-503',18),notes(
              'Выходы контроллера DD10 управляют ключами VT1 и VT2.',
              'Цепи стоков и затворов показаны на следующем листе.',
              'Контакты X30–X37 предназначены для измерений.')])
    page('10B','Входные ключи, защита и контроль напряжения USB',custom=fets)
    bands('12','Загрузочная память и карта памяти',
          [K('U40',pitch=8),conn('J4'),B('C830-833')],
          [K('U41',pitch=8),A('R540-546',19)])
    power()
    bands('14','Конфигурация, отладка и индикация',
          [K('U1',8,7),conn('J1'),conn('J2'),points('TP60-63')],
          [K('U53'),A('R640-644 D4 C920-924',17)])
    bands('14','Согласование уровней JTAG и последовательного порта',
          [K('U51'),A('R620 R621 R624-627 R630-633',16)],
          [K('U52'),A('R622 R623 R628-629 R634-639',16)])
    page('15','Синхронизация',custom='sync')

def converter(i,heading,parts,*caps):
    r=f'U{i}'
    assert values[r] in ('TPS62130ARGTR','TPS568215RNNR','LMR33640ADDAR')
    coil,hi,lo,*extra=series(parts)
    a=net(coil,1)
    out=net(coil,2)
    feedback=net(hi,2)
    boot=next((k for k in extra if net(k,2)==a),None)
    if boot:extra.remove(boot)
    def draw(s,x,top):
        mid=x+78
        left,right=x+54,x+102
        y=top-47
        text(s,mid,top-4,alias(r),z=E.S50)
        text(s,mid,top-11,values[r],120)
        s.rect(left,y-60,48,88,W)
        for xx in (left+15,right-15):ln(s,xx,y-60,xx,y+28)
        text(s,mid,y+21,'DC/DC',17)
        grouped=co.defaultdict(list)
        for p,(n,f,t) in pins[r].items():grouped[f].append(p)
        def pinrow(f,p,yy,sg,name):
            edge=right if sg==1 else left
            mark(r,p,name)
            text(s,edge-sg*7.5,yy,fmtpin(f),14,E.S25)
            tag(s,edge+sg*5,yy,p,8)
            ln(s,edge,yy,edge+sg*11,yy)
        rest=[]
        for f in ('VIN','EN','VCC','VREG5','MODE','SS','SS/TR','FSW','DEF','AGND','PGND','GND'):
            for p in sorted(grouped.get(f,[]),key=nat):
                rest.append((f,p,net(r,p)))
        pitch=min(10,76/(len(rest)-1))
        for j,(f,p,n) in enumerate(rest):
            yy=y+21-j*pitch
            pinrow(f,p,yy,-1,n)
            xx=left-11
            if j==0 or rest[j-1][2]!=n:
                ln(s,x+2,yy,xx,yy)
                tag(s,x+21,yy,n,39)
            if j+1<len(rest) and rest[j+1][2]==n:
                dot(s,xx,yy)
                ln(s,xx,yy,xx,yy-pitch)
        # Keep each physical switch pin separate up to the common node.
        xx=right+11
        for j,p in enumerate(sorted(grouped['SW'],key=nat)):
            yy=y-j*7
            pinrow('SW',p,yy,1,a)
            if j+1<len(grouped['SW']):
                ln(s,xx,yy,xx,yy-7);dot(s,xx,yy)
        if boot:
            name=net(boot,1)
            pinrow('BOOT',grouped['BOOT'][0],y+23,1,name)
            mark(boot,1,name);mark(boot,2,a)
            ln(s,xx,y+23,x+126,y+23)
            tag(s,x+118,y+23,name,17)
            U.capacitor(s,(x+126,y+23),-90,ref=boot,val=val(boot))
            ln(s,x+126,y+11.5,x+126,y)
            dot(s,x+126,y)
        mark(coil,1,a);mark(coil,2,out)
        ln(s,xx,y,x+127,y)
        tag(s,x+118,y,a,15)
        U.inductor(s,(x+127,y),ref=coil,val=val(coil))
        ln(s,x+147,y,x+182,y)
        tag(s,x+164,y,out,37,z=E.S35)
        nx=x+157
        dot(s,nx,y)
        ln(s,nx,y,nx,y-14)
        if 'VOS' in grouped:
            pinrow('VOS',grouped['VOS'][0],y-23,1,out)
            ln(s,xx,y-23,x+151,y-23)
            ln(s,x+151,y-23,x+151,y)
            dot(s,x+151,y)
        mark(hi,1,out);mark(hi,2,feedback)
        mark(lo,1,feedback);mark(lo,2,'Общий')
        pinrow('FB',grouped['FB'][0],y-38,1,feedback)
        U.resistor(s,(nx,y-14),-90,hi,val(hi))
        ln(s,nx,y-34,nx,y-42)
        dot(s,nx,y-38);ln(s,xx,y-38,nx,y-38)
        tag(s,x+134,y-38,feedback,39)
        U.resistor(s,(nx,y-42),-90,lo,val(lo))
        ground(s,nx,y-62)
        f='PGOOD' if i==26 else 'PG'
        p=grouped[f][0]
        pinrow(f,p,y-54,1,net(r,p))
        ln(s,xx,y-54,x+145,y-54)
        tag(s,x+129,y-54,net(r,p),31,z=E.S35)
        assert all((r,p) in marks for p in pins[r])
    blocks=[H(heading),(116,draw)]
    if extra:blocks.append(A(' '.join(extra),min(19,50/len(extra))))
    if len(extra)==1:blocks.append((19,lambda *args:None))
    return blocks+[B(cs) for cs in caps]

def power():
    def reg(i,head,rr,*banks):
        if rr.startswith('L'):return converter(i,head,rr,*banks)
        return [H(head),K('U'+str(i)),A(rr,15)]+[B(s) for s in banks]
    def pair(t,a,b):bands('13',t,a,b)
    pair('Дежурный источник и контроль входного напряжения',
         [K('U20'),K('U22'),A('C600-604 R400',19)],
         [K('U21'),A('R401-404',22),notes('Включение преобразователей разрешает цепь RUN_15.',
          'Сигнал PDO2_N поступает от контроллера питания DD10.')])
    pair('Основной источник и питание периферии USB',
         reg(23,'Системная шина 5 В','L20 R405-407 C611 C612','C605-608','C609-610'),
         reg(24,'Шина USB 5 В','L21 R408-409 C619 C620','C613-616','C617-618'))
    pair('Питание ядер процессора и программируемой логики',
         reg(25,'Ядро процессора','L22 R410 R411 C625','C621-622','C623-624'),
         reg(26,'Ядро программируемой логики','L23 R412-416 C636-638','C626-629','C630-635'))
    pair('Вспомогательные цепи и питание банков процессора',
         reg(28,'Вспомогательное питание','L25 R420-422 C648','C644-645','C646-647'),
         reg(29,'Ввод и вывод процессора','L26 R423-424 C653','C649-650','C651-652'))
    pair('Питание цепей конфигурации и банков ПЛИС',
         reg(30,'Конфигурация','L27 R425-427 C658','C654-655','C656-657'),
         reg(31,'Ввод и вывод ПЛИС','L28 R428 R429 C663','C659-660','C661-662'))
    pair('Источники питания памяти DDR3L',
         reg(32,'Питание памяти','L29 R430 R431 C668','C664-665','C666-667'),
         reg(33,'Согласование и опорное напряжение','R432 R433 C669 C672 C673','C670-671','C674-676'))
    pair('Вторичные источники питания USB',
         reg(34,'Ядро концентратора','L30 R434-436 C681','C677-678','C679-680'),
         reg(35,'Периферия USB','L31 R437 R438 C686','C682-683','C684-685'))
    pair('Сброс процессора и предварительный стабилизатор радиотракта',
         reg(36,'Контроль ядра процессора','R439-443 R452 C687'),
         reg(37,'Предварительный стабилизатор','L32 R444-446 C692','C688-689','C690-691'))
    pair('Линейные стабилизаторы радиотракта',
         reg(39,'Основная ветвь','R450 R451 R453 C697-700'),
         reg(38,'Гетеродины и синтезаторы','R447-449 C693-696'))

def make(key,i,name,count):
    s=E.Sheet('A3','Радиомодуль RPU-D1\nСхема электрическая\nпринципиальная',CODE,scale='',
              form='1' if i==1 else '2a',sheet=str(i),sheets=str(count),ver_cell=False)
    if i!=1:
        text(s,106,285,key,22,E.S50)
        text(s,126,285,name,240,E.S50,'left')
        text(s,405,285,'RPU-D1',33,E.S35,'right')
        ln(s,29,276,406,276)
        text(s,30,13,('Исходный лист '+key+' — '+name) if key!='И' else 'Обозначения расположены по возрастанию номеров внутри каждой группы сигналов.',186,E.S25,'left')
    return s
def draw_leaf(i,entry,count):
    global current
    k,n,left,right,cust=entry
    current=(k,i)
    if cust=='sync':
        spec=importlib.util.spec_from_file_location('synchro',OUT.parent/'sync15/draw.py')
        sync=importlib.util.module_from_spec(spec);spec.loader.exec_module(sync)
        bp={r:bom[r] for r in allrefs('15')}
        np={r+'.'+p:v[0] for r in pins for p,v in pins[r].items()
            if r in bp or (r=='U1' and p in ('R14','Y16','W14','Y17'))}
        sheet=sync.E.Sheet
        def cont(*a,**kw):
            canvas=sheet('A3','',CODE,scale='',form='2a',sheet=str(i),ver_cell=False)
            write=canvas.text
            def integrated(x,y,t,*args,**kw):
                t=str(t).replace('U1:', 'DD1:').replace('ПЛИС U1, лист 03','ПЛИС DD1, лист 4').replace('RPU-D1, лист 15','RPU-D1, раздел 15')
                return write(x,y,t,*args,**kw)
            canvas.text=integrated
            return canvas
        sync.E.Sheet=cont
        try:s=sync.schema(bp,np)
        finally:sync.E.Sheet=sheet
        for r in bp:
            for p in pins[r]:mark(r,p,net(r,p))
        text(s,30,13,'Исходный лист 15. Синхронизация',95,E.S25,'left')
    else:
        s=make(k,i,n,count)
        if cust:cust(s)
        else:
            layout(s,29,left)
            layout(s,222,right)
    return s

def review(s,i):
    errors=s.check()
    terms=N.lint_sheet(s)
    if errors:print('GEOM',i,len(errors),errors[:5],flush=True)
    if terms:print('TEXT',i,len(terms),terms,flush=True)
    return errors,terms

def term(first):
    def draw(s,x,top):
        bus=x+135
        y=top-13
        ln(s,bus,y,bus,y-198)
        ln(s,bus,y,x+178,y)
        tag(s,bus+21,y,'DDR_VTT',42,z=E.S35)
        for i in range(12):
            r='R'+str(first+i)
            a=net(r,1);b=net(r,2)
            assert b=='DDR_VTT'
            mark(r,1,a);mark(r,2,b)
            yy=y-18*i
            tag(s,x+25,yy,a,48,z=E.S35)
            ln(s,x+2,yy,x+73,yy)
            U.resistor(s,(x+73,yy),ref=r,val=val(r))
            ln(s,x+93,yy,bus,yy)
            if i<11:dot(s,bus,yy)
    return 222,draw

def fets(s):
    # The p-channel pair shares source and gate. All three source pads are present.
    for i,(r,x,netname,d) in enumerate([('Q1',130,'VBUS_USB_IN','D2'),('Q2',305,'PD_VSNK','D3')]):
        for n in ('1','2','3'):mark(r,n,'PMOS_SRC')
        mark(r,4,'PMOS_GATE');mark(r,5,netname)
        U.mosfet(s,(x-2.5,211),alias(r),values[r],ch='p')
        text(s,x+3,224,'5',z=E.S25)
        text(s,x+8,199,'1, 2, 3',z=E.S25)
        tag(s,x-10,208,'4',9)
        ln(s,x,221,x,242)
        edge=35 if not i else 398
        ln(s,edge,242,x,242)
        tag(s,(x+edge)/2,242,netname,68,z=E.S35)
        xx=65 if not i else 372
        dot(s,xx,242);ln(s,xx,242,xx,222)
        U.diode(s,(xx,222-10-2.5*3**.5),90,ref=alias(d),val=values[d],kind='zener')
        mark(d,2,'Общий');mark(d,1,netname)
        ln(s,xx,222-10-2.5*3**.5,xx,197)
        ground(s,xx,197)
        ln(s,x,201,x,185)
        ln(s,x-12.5,208,x-30,208)
        ln(s,x-30,208,x-30,154)
    ln(s,130,185,305,185);tag(s,216,185,'PMOS_SRC',60,z=E.S35)
    ln(s,100,154,275,154);tag(s,213,154,'PMOS_GATE',60,z=E.S35)
    for yy in (185,154):dot(s,165,yy)
    U.resistor(s,(165,179),-90,'R303',val('R303'))
    ln(s,165,185,165,179);ln(s,165,159,165,154)
    mark('R303',1,'PMOS_SRC');mark('R303',2,'PMOS_GATE')
    dot(s,100,154)
    ln(s,100,154,100,126);ln(s,100,126,82,126)
    U.resistor(s,(82,126),180,'R304',val('R304'))
    ln(s,62,126,32,126);tag(s,47,126,'SNK_EN_N',29)
    mark('R304',1,'PMOS_GATE');mark('R304',2,'SNK_EN_N')
    A('R300 R301 C500',22)[1](s,29,106)
    A('R305 C504 R306',22)[1](s,222,106)
    text(s,314,117,'Управление и разряд',z=E.S50)
    text(s,217,261,'Силовая цепь от разъёма XS3 к источникам питания',z=E.S50)

def rf(s):
    # Left-to-right receiver, right-to-left transmitter. Explicit phase marks on both windings.
    for i,(rr,j,y,primary,second) in enumerate([('T1','J5',226,6,(4,3)),('T2','J6',140,3,(6,4))]):
        name=['RX_IN','TX_OUT'][i]
        text(s,54,y+20,['Вход приёмника','Выход передатчика'][i],z=E.S50)
        text(s,42,y+9,alias(j))
        s.circle((42,y),5,W)
        s.circle((42,y),1.2,W)
        ln(s,43.2,y,100,y);tag(s,70,y,name,34,z=E.S35)
        tag(s,49,y,'1',5)
        ln(s,42,y-5,42,y-14)
        text(s,45,y-9,'2',z=E.S25)
        ground(s,42,y-14)
        mark(j,1,name);mark(j,2,'Общий')
        text(s,110,y+11,rr,z=E.S50)
        text(s,110,y-50,values[rr])
        mark(rr,primary,name);mark(rr,2,'Общий')
        tag(s,94,y,str(primary),6)
        for x,start in [(100,270),(120,90)]:
            ln(s,x,y,x,y-6)
            for k in range(4):s.arc((x,y-9-6*k),3,start,start+180,W)
            ln(s,x,y-30,x,y-36)
            dot(s,x+(-2.2 if x==100 else 2.2),y-4.1)
        ln(s,109,y-5,109,y-31);ln(s,111,y-5,111,y-31)
        ln(s,100,y-36,88,y-36)
        ground(s,88,y-36);tag(s,95,y-36,'2',6)
        for z,num in enumerate(second):
            yy=y-36*z
            idx=2*i+z
            ph='N' if z==0 else 'P'
            pad=['M2','M1','M8','M7'][idx]
            cap='C'+str(900+idx)
            coil='L'+str(40+idx)
            node=('TX' if i else 'RX')+'_BAL_'+ph
            port=('RF_TX_' if i else 'RF_RX_')+ph
            mark(rr,num,node)
            ln(s,120,yy,179.25,yy)
            tag(s,126,yy,str(num),6);tag(s,152,yy,node,42,z=E.S35)
            U.capacitor(s,(179.25,yy),ref=cap,val=val(cap))
            if not i:
                mid='RX_L_'+ph
                mark(cap,1,node);mark(cap,2,mid)
                mark(coil,1,mid);mark(coil,2,port)
                ln(s,190.75,yy,244,yy)
                tag(s,215,yy,mid,41,z=E.S35)
                U.inductor(s,(244,yy),ref=coil,val=val(coil))
                ln(s,264,yy,333,yy)
            else:
                mark(cap,2,node);mark(cap,1,port)
                mark(coil,1,'+1V3_RF_D');mark(coil,2,port)
                ln(s,190.75,yy,333,yy)
                x=220+40*z
                dot(s,x,yy)
                U.inductor(s,(x,yy+20),-90,ref=coil,val=val(coil))
                U.power_label(s,(x,yy+20),'+1V3_RF_D')
            tag(s,297,yy,port,44,z=E.S35)
            tag(s,327,yy,pad,9)
            mark('U43',pad,port)
            s.arrow((277,yy),(-1 if i else 1,0),L=3,Wd=1.6)
            text(s,347,yy,pins['U43'][pad][1],25)
    for r,p,a in [('T1',1,'×'),('T1',5,'Общий'),('T2',1,'×'),('T2',5,'×')]:mark(r,p,a)
    for j in (0,1):
        p=['M9','M10'][j]
        y=79-23*j
        a='TXB_'+('N' if j else 'P')+'_BIAS'
        r='R'+str(590+j)
        mark(r,1,a);mark(r,2,'+1V3_RF_D');mark('U43',p,a)
        ln(s,210,y,246,y);tag(s,227,y,'+1V3_RF_D',31)
        U.resistor(s,(246,y),ref=r,val=val(r))
        ln(s,266,y,333,y);tag(s,292,y,a,49,z=E.S35)
        tag(s,327,y,p,10)
        text(s,347,y,pins['U43'][p][1])
    text(s,366,251,'DA43.3',z=E.S50)
    text(s,366,243,values['U43'])
    s.rect(333,45,68,190,W)
    ln(s,361,45,361,235)
    text(s,381,225,'РЧ')
    spare=[p for p in keypads('U43',3) if ('U43',p) not in marks]
    for i,p in enumerate(spare):mark('U43',p,net('U43',p))
    ln(s,361,212,401,212)
    text(s,381,205,'Прочие выводы',36,E.S25)
    for j,p in enumerate(spare):
        y=193-11*j
        text(s,367,y,p,z=E.S25)
        text(s,387,y,net('U43',p) if net('U43',p)!='×' else 'Свободен',25,E.S25)
    B('C904-906')[1](s,29,74)
    text(s,31,28,'Вывод 5 трансформатора T1 соединён с общим проводом. Вывод 1 у T1 и выводы 1, 5 у T2 свободны.',287,E.S35,'left')

def span(numbers):
    out=[]
    for _,g in itertools.groupby(enumerate(sorted(set(numbers))),lambda z:z[1]-z[0]):
        group=[b for a,b in g]
        out.append(str(group[0]) if len(group)==1 else str(group[0])+'–'+str(group[-1]))
    return ', '.join(out)

def addresses():
    nets=co.defaultdict(set)
    for (r,p),i in marks.items():
        name=net(r,p)
        if name!='×':nets[name].add(i)
    return [[a,span(nets[a])] for a in sorted(nets,key=nat) if len(nets[a])>1]

def directory(seq,group,total):
    s=make('И',seq,'Указатель межлистовых соединений',total)
    for j in range(3):
        data=group[31*j:31*(j+1)]
        if data:s.table(30+129*j,268,['Обозначение цепи','Листы Э3'],data,[53,65],h=7.45,hh=9,size=E.S35)
    return s

chapters={'01':'Состав схемы и общие указания',
          '02':'Процессорная система и интерфейс памяти',
          '03':'Программируемая логика',
          '04':'Питание и развязка Zynq',
          '05':'Оперативная память DDR3L',
          '06':'Цифровой интерфейс AD9364',
          '07':'Радиочастотные цепи',
          '08':'Питание и сброс AD9364',
          '09':'Опорная частота',
          '10':'Вход, концентратор и мосты USB',
          '10A':'Контроллер FT601',
          '10B':'Согласование и защита питания USB',
          '12':'Загрузочная память и карта памяти',
          '13':'Преобразователи и стабилизаторы питания',
          '14':'Конфигурация, отладка и индикация',
          '15':'Синхронизация',
          'И':'Указатель межлистовых соединений'}

def front(total):
    s=make('01',1,'',total)
    text(s,106,284,'Радиомодуль RPU-D1',185,E.S70,'left')
    text(s,224,284,'Для проверки. В производство не передавать.',110,E.S35,'left')
    text(s,405,284,'Исполнение XC7Z020',102,E.S50,'right')
    ln(s,29,276,406,276)
    text(s,120,265,'Состав схемы',z=E.S50)
    rows=[]
    for section,name in chapters.items():
        ns=[i for i,page in enumerate(pages,2) if page[0]==section]
        if section=='01':ns=[1]
        if section=='И':ns=range(len(pages)+2,total+1)
        assert ns
        rows.append([section,name,span(ns)])
    s.table(30,256,['Раздел','Наименование','Листы'],rows,[22,132,27],h=10,hh=10,size=E.S35)
    text(s,318,265,'Подключение внешних устройств',z=E.S50)
    data=[['XP1','Отладочный интерфейс JTAG','34'],
          ['XP2','Последовательный порт','34'],
          ['XS3','Подключение USB и подача питания','16'],
          ['XS4','Карта памяти microSD','24'],
          ['XW5','Вход приёмника','12'],
          ['XW6','Выход передатчика','12'],
          ['XP7','Синхронизация и запуск','36']]
    for pos,_,i in data:
        assert {k for (r,p),k in marks.items() if alias(r)==pos}=={int(i)}
    s.table(229,256,['Поз. обозн.','Назначение','Лист'],data,[31,125,21],h=10,hh=10,size=E.S35)
    text(s,317,164,'Многосекционные микросхемы',z=E.S50)
    data=[]
    for ref,role in [('U1','Процессорная система и ПЛИС'),('U2','Оперативная память'),('U3','Оперативная память'),('U43','Приёмопередатчик')]:
        data.append([alias(ref),role,span(k for (r,p),k in marks.items() if r==ref)])
    s.table(229,155,['Поз. обозн.','Функция','Листы'],data,[31,90,56],h=10,hh=10,size=E.S35)
    text(s,229,94,'Номер после точки обозначает секцию микросхемы.',177,E.S35,'left')
    text(s,229,85,'В перечне каждый корпус учтён один раз.',177,E.S35,'left')
    text(s,229,72,'Перечень элементов '+PE,177,E.S35,'left')
    text(s,30,65,'Условные обозначения',190,E.S50,'left')
    for j,t in enumerate(['Проводники с одинаковыми именами электрически соединены.',
        '«Общий» и знак общего провода соответствуют цепи GND.',
        'Крест на конце линии обозначает свободный вывод.',
        'Звёздочкой отмечены неустанавливаемые C202, C628 и C629.',
        'Номиналы C404 и C405 подлежат подбору.',
        'Номера разделов соответствуют исходной схеме редакции 004-А.']):
        text(s,30,55-j*7.7,t,192,E.S35,'left')
    return s

def description(r):
    row=bom.get(r,{})
    footprint=comps[r].findtext('footprint').split(':')[-1]
    model=row.get('manufacturer_part') or row.get('candidate') or row.get('coil_series_value') or ''
    name=values[r]
    note=''
    if r.startswith(('C','R')):
        m=re.search(r'_(0402|0603|0805|1206|1210)',footprint)
        if not m:assert '1005' in footprint or r=='C100'
        case=m[1] if m else '7343' if r=='C100' else '0402'
        name=('Конденсатор ' if r[0]=='C' else 'Резистор ')+case
        if r=='C100':name='Конденсатор танталовый '+case
        if values[r]=='TBD':note='Подбор ёмкости'
        else:name+='  '+val(r,True)
        if model:name+='  '+model
    elif r.startswith('FB'):name='Фильтр ферритовый '+model+'  '+val(r,True)
    elif r.startswith('L'):name='Индуктивность '+model+'  '+val(r,True)
    elif r.startswith('TP'):name='Контактная площадка  '+short(values[r])
    elif r=='JP1':name='Перемычка выбора режима загрузки';note='1–2 или 2–3'
    elif r.startswith('JP'):name='Перемычка цепи отладки';note='Замкнута на плате'
    elif r=='J3':name='USB Type-C  12401548E4-2A'
    elif r=='J4':name='Держатель карты microSD  '+name
    elif r=='Y4':name='Резонатор кварцевый 30 МГц  ABM3'
    elif r=='D4':name='Светодиод '+name
    elif r.startswith('Q'):name='Транзистор полевой '+name
    elif r.startswith('T'):name='Трансформатор ВЧ '+name
    if r in dnp:note='Не устанавливать'
    return name.strip().replace('  ',' '),note

def components():
    T.GROUP_NAMES.update({'X':'Контрольные точки','XJ':'Перемычки','G':'Генераторы',
        'DA':'Микросхемы аналоговые и смешанного сигнала','VD':'Диоды и защитные сборки',
        'L':'Катушки индуктивности и ферритовые фильтры','ZQ':'Резонаторы кварцевые'})
    pe=T.PE('Радиомодуль RPU-D1',PE,heads=True,min_group=1,size=E.S25)
    for r in sorted(comps,key=nat):
        name,note=description(r)
        pe.add(alias(r),name.strip().replace('  ',' '),note)
    pe.build()
    assert sum(int(it['cells'][2]) for it in pe.rows if it['kind']=='item')==len(comps)
    chunks=[]
    rows=pe.rows.copy()
    while rows:
        stop=min(len(rows),T._sheet_rows(not chunks))
        if stop<len(rows):
            while rows[stop]['kind']=='cont':stop-=1
            while rows[stop-1]['kind'] in ('blank','group'):stop-=1
        assert stop>0
        chunks.append(rows[:stop])
        rows=rows[stop:]
        while rows and rows[0]['kind']=='blank':rows.pop(0)
    if len(chunks)>1 and len(chunks[-1])<10:
        end=chunks[-2]+chunks[-1]
        cut=min((j for j,row in enumerate(end) if row['kind']=='group' and 8<=j<len(end)-8),
                key=lambda j:abs(j-len(end)//2),default=None)
        if cut and len(end)-cut<=T._sheet_rows(False):
            chunks[-2]=end[:cut-1] if end[cut-1]['kind']=='blank' else end[:cut]
            chunks[-1]=end[cut:]
    return pe,chunks

def pe_page(pe,chunk,i,count):
    s=E.Sheet('A4',pe.title,PE,form='2' if i==1 else '2a',doc='text',sheet=str(i),
              sheets=str(count) if i==1 else '',ver_cell=False)
    pe._draw_page(s,chunk,i==1)
    return s

def output(s,code,i):
    errors,terms=review(s,(code,i))
    if errors:raise RuntimeError(errors)
    path=files/f'{code}_{i:02d}'
    dx=Path(str(path)+'.dxf')
    s.to_dxf(dx)
    doc=ezdxf.readfile(dx)
    doc.layers.get('ESKD_TEXT').color=7
    doc.layers.add('E3_CIRCUIT',color=7,lineweight=35)
    for ent,rec in zip(doc.modelspace(),s.rec,strict=True):
        if rec[0]=='T':
            ent.dxf.text=ent.dxf.text.replace('—','-').replace('–','-')
        if rec[0] in ('L','C') and rec[3]==W:
            ent.dxf.layer='E3_CIRCUIT'
    doc.saveas(dx)
    check=ezdxf.readfile(dx)
    assert not check.audit().has_errors
    assert code in {it.dxf.text for it in check.modelspace().query('TEXT')}
    s.save(pdf=str(path)+'.pdf')
    cmd('pdftoppm','-singlefile','-r','135','-png',str(path)+'.pdf',path)
    print('Rendered',code,i,flush=True)
    return {it[3] for it in s.rec if it[0]=='T'}

def export_links():
    with (OUT/'connections.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['E3_page','section','E3_ref','unit','KiCad_ref','pin','pin_function','E3_net','KiCad_net','pin_type','DNP'])
        for (r,p),i in sorted(marks.items(),key=lambda z:(z[1],nat(alias(z[0][0])),nat(z[0][1]))):
            n,f,t=pins[r][p]
            u,section=multi.get((r,p),('',sec[r]))
            if r in ('U2','U3'):u=1 if p in keypads(r,1) else 2
            writer.writerow([i,section,alias(r),u,r,p,f,net(r,p) if net(r,p)!='×' else 'NC',n,t,int(r in dnp)])
    with (OUT/'positions.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['E3_ref','KiCad_ref','E3_pages','PE3_name','PE3_note','KiCad_value','footprint','DNP'])
        for r in sorted(comps,key=lambda k:nat(alias(k))):
            writer.writerow([alias(r),r,span(marks[r,p] for p in pins[r]),*description(r),values[r],comps[r].findtext('footprint'),int(r in dnp)])

def navigation(code,count):
    import json
    links=[]
    if code==CODE:
        titles=[chapters['01']]+[key+'   '+name for key,name,*_ in pages]
        for j,k in enumerate(chapters):
            if k=='01':continue
            i=len(pages)+2 if k=='И' else next(i for i,row in enumerate(pages,2) if row[0]==k)
            links.append([1,i,[30,236-10*j,211,246-10*j]])
        for j,r in enumerate(['J1','J2','J3','J4','J5','J6','J7']):
            links.append([1,marks[r,next(iter(pins[r]))],[229,236-10*j,406,246-10*j]])
        for j,r in enumerate(['U1','U2','U3','U43']):
            links.append([1,min(marks[r,p] for p in pins[r]),[229,135-10*j,406,145-10*j]])
        for i in range(2,count+1):links.append([i,1,[20,278,90,292]])
        idx=addresses()
        for start in range(0,len(idx),93):
            block=idx[start:start+93]
            titles.append('Цепи от '+block[0][0]+' до '+block[-1][0])
    else:
        _,chunks=components()
        titles=[]
        for chunk in chunks:
            positions=[r for row in chunk if row['kind']=='item' for r in N.expand_refs(row['cells'][0])]
            titles.append(positions[0]+' — '+positions[-1])
    assert len(titles)==count
    index={'pages':[[i,str(i)+'.  '+name] for i,name in enumerate(titles,1)],'links':links}
    path=D/(code+'.json')
    path.write_text(json.dumps(index,ensure_ascii=False),encoding='utf-8')
    dest=D/(code+'-nav.pdf')
    cmd('mutool','run',OUT/'navigation.js',D/(code+'.pdf'),path,dest)
    outlines=subprocess.check_output(['mutool','show',dest,'outline']).decode()
    assert outlines.count('#page=')==count
    dest.replace(OUT/(code+'.pdf'))

def combine(code,count):
    inputs=[files/f'{code}_{i:02d}.pdf' for i in range(1,count+1)]
    target=OUT/(code+'.pdf')
    cmd('mutool','merge','-o',D/(code+'.pdf'),*inputs)
    navigation(code,count)
    info=subprocess.check_output(['pdfinfo','-f','1','-l',str(count),str(target)],env={**os.environ,'LC_ALL':'C'}).decode()
    assert len(re.findall(r'size:.+\('+('A3' if code==CODE else 'A4')+r'\)',info))==count,info[:600]

def export():
    plan()
    visible=set()
    for i,entry in enumerate(pages,2):
        s=draw_leaf(i,entry,None)
        labels=output(s,CODE,i)
        visible.update(labels)
        for r in {ref for (ref,p),num in marks.items() if num==i}:
            assert any(re.fullmatch(re.escape(alias(r))+r'(?:\.\d+|\*| — .+)?',t) for t in labels),(i,r)
    assert set(marks)=={(r,p) for r in pins for p in pins[r]}
    assert {short(n) for n in netnames}-visible=={'N(U48-1Y)','N(U49-B1)','N(U48-2A)','N(U48-1A)','N(U48-2Y)','N(U49-B2)'}
    index=addresses()
    count=len(pages)+1+(len(index)+92)//93
    output(front(count),CODE,1)
    for start in range(0,len(index),93):
        i=len(pages)+2+start//93
        output(directory(i,index[start:start+93],count),CODE,i)
    pe,chunks=components()
    schematic={t.split(' — ')[0].split('.')[0].rstrip('*') for t in visible}
    printed=[ref for row in pe.rows if row['kind']=='item' for ref in N.expand_refs(row['cells'][0])]
    assert len(printed)==len(comps)
    assert not N.check_refs(schematic & set(map(alias,comps)),printed)
    for i,chunk in enumerate(chunks,1):output(pe_page(pe,chunk,i,len(chunks)),PE,i)
    combine(CODE,count)
    combine(PE,len(chunks))
    export_links()
    cmd('kicad-cli','sch','erc','--format','json','--severity-all','-o',D/'erc.json',HW/'RPU-1.kicad_sch')
    cmd('kicad-cli','pcb','drc','--format','json','--severity-all','--schematic-parity','-o',D/'drc.json',HW/'RPU-1.kicad_pcb')
    print('Checked',len(comps),'references,',len(marks),'pins,',len(index),'cross-sheet nets,',count,'A3 and',len(chunks),'A4 sheets.')

if __name__=='__main__':export()
