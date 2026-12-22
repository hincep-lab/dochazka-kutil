"""Dlaždicovatelné kaustiky: lom světla na zvlněné hladině (sledování fotonů). python3 caustics.py VYSTUP.webp"""
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter
rng=np.random.default_rng(5); N=512; M=3072
u=(np.arange(M)+.5)/M; X,Y=np.meshgrid(u,u)
gx=np.zeros_like(X);gy=np.zeros_like(X)
for _ in range(60):
    kx,ky=rng.integers(-9,10,2)
    k=np.hypot(kx,ky)
    if k<3: continue
    a=rng.uniform(.6,1)/k**1.9; p=rng.uniform(0,2*np.pi)
    c=np.cos(2*np.pi*(kx*X+ky*Y)+p)*a*2*np.pi
    gx+=c*kx; gy+=c*ky
d=.0085
px=((X+d*gx)%1*N).astype(int)%N; py=((Y+d*gy)%1*N).astype(int)%N
h=np.bincount((py*N+px).ravel(),minlength=N*N).reshape(N,N)/(M/N)**2
h=gaussian_filter(h,.9,mode='wrap')+.35*gaussian_filter(h,5,mode='wrap')
a=np.clip((h-1.1)/3.6,0,1)**.8
o=np.zeros((N,N,4),np.uint8); o[...,0]=205+50*a;o[...,1]=232+23*a;o[...,2]=255;o[...,3]=a*255
Image.fromarray(o).save(sys.argv[1],quality=86)
