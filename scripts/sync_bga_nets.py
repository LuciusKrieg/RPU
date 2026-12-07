#!/usr/bin/env python3
"""Refresh existing preliminary BGA pad nets from native KiCad XML; preserve placement."""
from pathlib import Path
import xml.etree.ElementTree as E
from sexpr import *
P=Path(__file__).resolve().parents[1];f=P/'hardware/RPU-1.kicad_pcb';b=load(f);r=E.parse(P/'docs/validation/task002/core-netlist.xml').getroot();mapping={}
b[:]=[z for z in b if not(isinstance(z,list) and z and z[0]=='net')];netdefs=[['net','0',Q('')]]
for i,n in enumerate(r.findall('./nets/net'),1):
 net=(str(i),Q(n.attrib['name']));netdefs.append(['net',*net])
 for p in n.findall('node'):mapping[(p.attrib['ref'],p.attrib['pin'])]=net
for fp in get(b,'footprint'):
 ref=next(p[2] for p in get(fp,'property') if p[1]=='Reference')
 for pad in get(fp,'pad'):
  pad[:]=[z for z in pad if not(isinstance(z,list) and z and z[0]=='net')]
  if (ref,pad[1]) in mapping:pad.append(['net',*mapping[(ref,pad[1])]])
idx=next(i for i,x in enumerate(b) if isinstance(x,list) and x and x[0]=='footprint')
b[idx:idx]=netdefs
save(f,b);print('Synchronized existing BGA pad nets with current KiCad netlist; placement unchanged.')
