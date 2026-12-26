#!/usr/bin/env python3
"""Квазистатика USB HS для 10L PCBWay Regular 2. Геометрия в мкм, выход CSV."""
import csv
import sys
import math
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

# На половине поперечного сечения решаем div(eps grad V)=0.
# Медная полоса +1 В, плоскость нечётной симметрии и опорная медь 0 В.
# По энергии считаем C_odd с диэлектриком и в вакууме. Сетка сгущена у металла.
def axis(edges, pitch):
    values = np.unique(edges)
    return np.concatenate([[values[0]], *[np.linspace(a, b, math.ceil((b-a)/pitch)+1)[1:]
                                         for a, b in zip(values, values[1:])]])


def impedance(w, gap, h, t, inside=False, cover=False, mask=15, pitch=5, inner_dk=(4.6,4.74)):
    m = 0 if inside else mask
    # Для одиночной полосы по x=0 проходит её середина. Поток через эту грань нулевой.
    single = gap is None
    l, r = (0, w/2) if single else (gap/2, gap/2+w)
    x = axis([0, max(0,l-m), l, r, r+m, 950], pitch)
    y = axis([0, h, h+m, h+t, h+t+m, h+t+(161 if cover else 800)], pitch)
    X,Y = np.meshgrid(x,y)
    fixed = (Y==0) | ((X==0) & (not single)) | ((Y==y[-1]) & cover)
    trace = (X>=l)&(X<=r)&(Y>=h)&(Y<=h+t)
    cols = ((x[:-1]+x[1:])/2)[None,:]
    rows = ((y[:-1]+y[1:])/2)[:,None]
    if inside:
        eps = np.where(rows<h,*inner_dk)+np.zeros_like(cols)
    else:
        film = (rows<h+m) | ((cols>=l-m)&(cols<r+m)&(rows<h+t+m))
        eps = np.where(rows<h,4.45,np.where(film,3.5,1.0))
    node = np.arange(X.size).reshape(X.shape)
    free = np.flatnonzero(~(fixed|trace))
    signal = np.flatnonzero(trace)

    def capacity(e):
        # Вклад каждого прямоугольника в проводимости его четырёх рёбер.
        ratio = np.diff(y)[:,None] / np.diff(x)[None,:]
        gx = (np.pad(e*ratio,((1,0),(0,0)))+np.pad(e*ratio,((0,1),(0,0))))/2
        gy = (np.pad(e/ratio,((0,0),(1,0)))+np.pad(e/ratio,((0,0),(0,1))))/2
        g = sparse.coo_matrix((np.r_[gx.ravel(),gy.ravel()],
            (np.r_[node[:,:-1].ravel(),node[:-1].ravel()],np.r_[node[:,1:].ravel(),node[1:].ravel()])),
            shape=(X.size,X.size))
        lap = sparse.csgraph.laplacian(g+g.T).tocsr()
        v = trace.ravel().astype(float)
        v[free] = spsolve(lap[free][:,free],-(lap@v)[free])
        return (lap@v)[signal].sum()*8.8541878128e-12
    c, air = capacity(eps), capacity(np.ones_like(eps))
    # Заряд половины одиночной полосы удваивается. Для пары Zdiff = 2 Zodd.
    return (0.5 if single else 2)/(299792458*math.sqrt(c*air)), math.sqrt(c/air)/.299792458


if __name__ == '__main__':
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('layer width_um gap_um h_um copper_um mask_um mesh_um Zdiff_ohm delay_ps_mm Z0_isolated_ohm'.split())
    for name,w,g,h,t,m in [('L1/L10',140,210,85.5,35,15),('L8_L7_copper',115,385,130,35,0),
                            ('L8_L7_clear',140,360,130,35,0)]:
        for step,delta in [(5,0),(2.5,0),(2.5,-10),(2.5,10), (2.5,-w*.1),(2.5,w*.1), (2.5,-w*.2),(2.5,w*.2)]:
            z,dt=impedance(w+delta,g-delta,h,t,name.startswith('L8'),name.endswith('copper'),m,step)
            single=''
            if name=='L1/L10':
                z0,_=impedance(w+delta,None,h,t,mask=m,pitch=step)
                single=round(z0,3)
            writer.writerow([name,round(w+delta,2),round(g-delta,2),h,t,m,step,round(z,3),round(dt,4),single])
