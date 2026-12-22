#!/usr/bin/env python3
"""Wardrobe variants from the supplied pixels. Run from the repository root.

python tools/tudung.py aisyah               # one complete character
python tools/tudung.py melur -o kebaya -k 0-idle0
python tools/tudung.py sasha --audit        # check the exported files again

Coordinates in the registration tables refer to the original 1024px canvases.
All colour triples in this file are RGB. Only the upper part is resampled.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

cv2.setNumThreads(1)
BG = np.array([235, 227, 214],np.uint8)
ACTIONS = ('idle0','idle1','walk0','walk1','walk2','walk3','talk0','talk1',
           'sit0','sittalk0','sittalk1')
KEYS = [str(d)+'-'+a for d in range(4) for a in ACTIONS]
CHARS = ('aisyah','melur','kavitha','sasha','serianggerik','nadia')
H = 630
L, R = 150, 874
Y, X = np.mgrid[0:H, L:R].astype(np.float32)
def title(c):
    return c+('-rambut' if c=='aisyah' else '-tudung')

def target(c,o,k):
    return Path('hasil')/title(c)/o/f'{title(c)}-{o}-{k}.png'

def body(c,o,k):
    return Path('badan')/c/o/f'{c}-{o}-{k}.webp'

def read(f,rgba=False):
    with Image.open(f) as im:
        assert im.size==(1024,1024), f
        return np.asarray(im.convert('RGBA' if rgba else 'RGB'))

def upper(a):
    return a[:H,L:R]

def u8(a):
    return np.clip(a+0.5,0,255).astype(np.uint8)

def ramp(a,start,end):
    a=np.clip((a-start)/(end-start),0,1).astype(np.float32)
    return a*a*(3-2*a)

def mix(a,b,t):
    t=np.float32(t)
    if a.ndim==3 and a.dtype==np.uint8 and a.shape[:2]==t.shape and t.size>120000:
        # Work only inside the feathered matte. Unaffected RGB pixels stay
        # byte-identical, including those of the original face.
        x,y,w,h=cv2.boundingRect(np.uint8(t!=0))
        if w*h<t.size*.7:
            out=a.copy()
            if w and h:
                sl=np.s_[y:y+h,x:x+w]
                p=t[sl][...,None]
                q=b[sl] if b.shape==a.shape else b
                out[sl]=u8(a[sl]*(1-p)+q*p)
            return out
    return u8(a*(1-t[...,None])+b*t[...,None])

def blur(a,sigma):
    return cv2.GaussianBlur(np.float32(a),(0,0),sigma)

def clip(a):
    return np.clip(a,0,1)

@lru_cache(None)
def disk(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r*2+1,r*2+1))

def dil(mask,r=1):
    return cv2.dilate(np.uint8(mask),disk(r)).astype(bool)

def erode(mask,r=1):
    return cv2.erode(np.uint8(mask),disk(r)).astype(bool)

def close(mask,r=2):
    return cv2.morphologyEx(np.uint8(mask),cv2.MORPH_CLOSE,disk(r)).astype(bool)

def biggest(mask,minimum=None):
    n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(mask),8)
    if n<2:return mask
    if minimum is None:return labels==1+np.argmax(stats[1:,4])
    good=stats[:,4]>=minimum
    good[0]=False
    return good[labels]

def dist(mask):
    return cv2.distanceTransform(np.uint8(mask),cv2.DIST_L2,5)

def fill(mask):
    a=np.uint8(~mask)
    cv2.floodFill(a,None,(0,0),0)
    return mask|(a>0)

def background(im):
    # The WebP background is often one level off in G. Only reset exterior
    # pixels connected to the border. Leave even small enclosed highlights.
    near=cv2.inRange(im,(220,214,199),(250,240,229))
    cv2.floodFill(near,None,(0,0),64)
    out=cv2.copyTo(im,np.uint8(near!=64),np.full_like(im,BG))
    return out

def foreground_exact(im):
    # Ivory lace, satin and pink highlights can be nearly the colour of
    # the canvas. The exterior was already flood-filled with exact BG.
    return cv2.inRange(im,(235,227,214),(235,227,214))==0

def fg(a):
    return cv2.inRange(a,(209,204,188),(255,250,240))==0

@lru_cache(None)
def points(folder,c):
    return json.loads((Path(folder)/c/'titik-muka.json').read_text())

def landmarks(folder,c,k):
    item=points(folder,c)[k]
    if not item:return None
    pts=np.array([np.mean(item[z],axis=0) for z in ('el','er','lo')],np.float32)
    if pts.shape==(3,2) and np.isfinite(pts).all():return pts

def similarity(src,dst):
    # Least squares oriented similarity using all three centres with equal weight.
    if src is None or dst is None:return None
    a,b=src-src.mean(0),dst-dst.mean(0)
    z=np.sum(a*a)
    if z<1:return None
    u=np.sum(a*b)/z
    v=np.sum(a[:,0]*b[:,1]-a[:,1]*b[:,0])/z
    mat=np.array([[u,-v],[v,u]],np.float32)
    return np.column_stack((mat,dst.mean(0)-mat@src.mean(0)))

def sample(a,x,y,bg=tuple(int(i) for i in BG),method=cv2.INTER_LINEAR):
    return cv2.remap(a,np.float32(x-L),np.float32(y),method,borderValue=bg)

def affine(a,m,bg=0):
    t=m.copy()
    t[:,2]+=m[:,0]*L-[L,0]
    return cv2.warpAffine(a,t,(R-L,H),flags=cv2.INTER_LINEAR,borderValue=bg)

def warp_layer(rgb,alpha,m):
    # Premultiply before interpolation so transparent black never rims a cut.
    a=affine(np.float32(alpha),m)
    col=affine(np.float32(rgb)*alpha[...,None],m)
    return u8(col/np.maximum(a[...,None],.0001)),a

@lru_cache(6)
def source(c,k):
    name='tudung' if c=='tudung-contoh' else c
    p=Path('kepala')/c/(name+'-'+k)
    a=upper(read(str(p)+'.webp',True)).copy()
    mask=upper(read(str(p)+'-mask.png')).copy()
    return a[:,:,:3],a[:,:,3].astype(np.float32)/255,mask

def centre(mask,y):
    x=np.where(mask[int(y)])[0]+L
    return (x[0]+x[-1])*.5

# Neck cross sections on the two originals: centre x, height y; the
# second pair belongs to the same-key Seri Anggerik donor. The last
# four values are the left and right shoulder/bust anchors respectively,
# at the first full cross section below the collar.
FITS=[
(524,230,523,235,418,618,431,616),
(524,230,519,235,413,619,424,611),
(524,230,523,237,410,618,431,619),
(523,230,523,245,414,629,430,618),
(523,230,521,232,409,630,427,618),
(524,230,520,234,414,628,425,617),
(547,230,554,234,435,643,461,648),
(546,230,553,233,435,643,460,648),
(523,230,539,245,407,650,442,646),
(544,234,554,253,458,664,448,668),
(545,234,538,255,458,664,439,646),
(525,222,529,231,430,601,440,579),
(525,222,530,231,430,598,445,582),
(528,233,547,227,431,592,454,608),
(529,230,525,228,425,594,450,611),
(517,230,527,232,427,553,454,610),
(522,230,529,224,426,555,450,605),
(574,225,575,222,488,651,499,626),
(574,225,570,233,487,650,488,632),
(559,240,573,258,480,659,504,661),
(551,234,573,252,475,675,505,661),
(552,234,567,251,476,670,503,658),
(520,220,525,224,431,587,442,579),
(520,220,527,221,429,588,444,578),
(521,222,531,221,429,549,461,592),
(516,222,503,220,427,571,432,579),
(518,222,479,227,431,588,418,555),
(514,222,517,219,429,590,442,579),
(559,226,560,225,476,625,484,625),
(556,226,553,224,472,627,480,606),
(568,248,601,252,516,706,533,673),
(549,248,590,250,506,680,515,670),
(537,248,584,264,506,682,510,668),
(527,221,530,218,433,620,445,610),
(527,221,529,229,432,619,438,614),
(510,219,517,218,406,608,434,595),
(495,226,514,220,398,581,438,595),
(516,221,530,221,416,600,446,611),
(512,221,519,219,412,597,436,605),
(550,224,544,218,454,649,465,627),
(552,224,544,231,450,638,465,626),
(526,256,562,257,477,719,478,687),
(546,262,546,274,463,706,453,659),
(542,260,535,259,463,704,455,663)
]

def aisyah_pose(k,orig):
    i=KEYS.index(k)
    sx,sy,nx,ny,al,ar,dl,dr=FITS[i]
    rgb,alpha,mask=source('aisyah',k)
    # A straight similarity is unstable when the far eye is nearly occluded.
    # Bound the off-axis tilt, and check the result against the actual crown.
    p=landmarks('kepala','aisyah',k)
    q=landmarks('badan','aisyah',k)
    m=similarity(p,q)
    base=centre(fg(orig),120)-centre(alpha>.5,120)
    scale=1. if i<19 else (.96 if i<22 else (1.08 if i>40 else 1.))
    if k.startswith('2-sit'):scale=1.04
    dx=base
    v=0.
    if m is not None:
        scale=float(np.clip(np.hypot(*m[0,:2]),scale*.96,scale*1.04))
        v=float(np.clip(m[1,0],-.024,.024))
        dx=float(np.clip(q[:,0].mean()-p[:,0].mean(),base-10,base+5))
    m=np.array([[scale,-v,sx+dx-scale*sx+v*160],
                [v,scale,77-scale*77-v*sx]],np.float32)
    tx,ty=m@np.array([sx,sy,1])
    # Cut across the neck only. Keep the original alpha on the loose lock,
    # on the jaw, and round the bun. The neck seam is below the chin.
    h=sy+(X-sx)*(-.14 if i>10 else -.035)
    if i>=33:h=sy-(X-sx)*.17
    if i==19:h-=7
    if i in (30,31,32):h-=4
    a=alpha*ramp(Y-h,4,-3)
    a[(Y>sy-16)&(mask[:,:,2]>95)&(np.abs(X-sx)>29)]=0
    hair,ha=warp_layer(rgb,a,m)
    return hair,ha,tx,ty

def donor_torso(k,donor,tx,ty):
    # Transform a succession of horizontal sections, tapering the warp from
    # the neck to the shoulders. Avoid sampling the donor's cheek or bun.
    i=KEYS.index(k)
    sx,sy,nx,ny,al,ar,dl,dr=FITS[i]
    t=ramp(Y,ty+3,ty+94)
    ac,dc=(al+ar)*.5,(dl+dr)*.5
    ratio=(ar-al)/(dr-dl)
    # Keep neck width close to the source and distribute scale gradually.
    offset=tx-nx
    scale=(1-t)*(1.14 if i not in [30,31,32] else 1.06)+t*ratio
    xx=(X-(tx+(ac-tx)*t))/scale+nx+(dc-nx)*t
    yy=Y-ty+ny
    # Remove the head above the collar, then extend the exposed neck upwards.
    slope=-.20 if i>=11 else -.06
    cut=ny+slope*(xx-nx)
    # A narrow strip above the seam is needed behind semi-transparent edges.
    warp=sample(donor,xx,np.maximum(yy,cut))
    keep=(np.abs(xx-nx)<30+np.maximum(0,yy-ny)*3.7)|(yy>ny+26)
    warp[~keep]=BG
    warp[Y<ty-17]=BG
    # Transfer warm shadows and skin hue by sampling the source neck.
    r,g,b=cv2.split(warp.astype(np.float32))
    skin=(r>130)&(r-g>16)&(g-b>9)&(g-b<72)&(np.abs(xx-nx)<37)&(yy<ny+43)
    skin=biggest(skin)
    neck=source('aisyah',k)[0][sy-9:sy-2,sx-L-8:sx-L+8]
    if skin.sum()>50:
        diff=np.clip(np.median(neck,axis=(0,1))-np.median(warp[skin],axis=0),-42,42)
        warp=mix(warp,u8(warp+diff),blur(skin,1)*ramp(yy-ny,45,0))
    return warp

@lru_cache(4)
def drape(k):
    # The pink scarf is the common layer of the twelve inputs. The green
    # everyday outfit gives high contrast even when the target outfit is lace.
    a=upper(read(body('aisyah','harian',k))).astype(np.int16)
    r,g,b=cv2.split(a)
    pink=(r>145)&(r-g>=16)&(r-b>=15)&(b>=g-24)&(b>=91)
    pink&=~((X<445)&(Y>245)&('talk' in k))
    pink&=Y<536
    return close(biggest(close(pink,4)),5)


# At the back of the arm the pink tail is outside the sleeve in these
# views. Points follow its *inner* outline, at 25 pixel vertical intervals.
# Where the far arm continues behind the scarf, follow that arm instead.
TAIL = {
11:(300,[600,602,601,598,595,590,587]),
12:(300,[594,595,594,591,587,583,580]),
13:(300,[605,610,619,627,639,649]),
14:(300,[586,591,601,612,621,629]),
15:(300,[537,544,552,555,553,554,560]),
16:(300,[537,544,554,557,546,545]),
17:(300,[645,646,647,646,644,639]),
18:(300,[645,646,647,646,647,645,641]),
19:(325,[664,664,661,657,653,648,644]),
20:(325,[672,671,668,664,659,655,649,647]),
21:(325,[666,665,664,660,657,654,651]),
22:(300,[584,582,580,577,573,571,574]),
23:(325,[600,599,592,588,584,582]),
24:(300,[542,548,552,553,546,550]),
25:(300,[543,555,569,573,569]),
26:(300,[594,598,605,613,622,627]),
27:(300,[592,596,602,610,617]),
28:(300,[631,630,624,611,607,605,610]),
29:(300,[624,628,622,610,601,602,611]),
30:(350,[705,708,706,704,700,698,697]),
31:(325,[679,681,681,678,677,676,679]),
32:(350,[687,690,687,690,690,685,672])
}

def boundary(a,expected,y,left=True):
    # Closest outside boundary in a narrow band, with isolated extrema
    # suppressed. Preserve edges of a raised arm crossing the body.
    binary=biggest(fg(a))
    if left:
        edge=binary & ~np.roll(binary,1,axis=1)
    else:
        edge=binary & ~np.roll(binary,-1,axis=1)
    dx=np.abs(X-expected)
    ix=np.argmin(np.where(edge,dx,9999),axis=1)
    err=np.where(edge[np.arange(H),ix],ix+L-expected,9999.)
    take=(np.abs(err)<38)&(np.arange(H)>=y-30)&(np.arange(H)<y+34)
    if not take.any():return expected
    return float(expected+np.median(err[take]))

def match_edges(a,d,al,ar,y,i):
    # Use the same anchors to pin the visible sleeve outline on both pieces.
    for left,edge in [(True,al),(False,ar)]:
        dest=boundary(a,edge,y,left)
        if (i in TAIL and not left):
            y0,v=TAIL[i]
            dest=np.interp(y,np.arange(len(v))*25+y0,v)
        if i in (13,14,15,16,24,25,26,27) and not left:continue
        if (i in (9,10,19,20,21,30,31,32) and left):dest=edge
        if left and i in (9,10):continue
        start=boundary(d,edge,y,left)
        sign=1 if left else -1
        wt=ramp((X-edge)*sign,70,5)*ramp(Y,y-67,y-6)
        d=sample(d,X+np.float32(np.clip(start-dest,-30,30))*wt,Y)
    return d

def remove_scarf(k,o,im):
    i=KEYS.index(k)
    hair,ha,tx,ty=aisyah_pose(k,im)
    donor=upper(background(read(body('serianggerik',o,k))))
    cloth=donor_torso(k,donor,tx,ty)
    old=drape(k)
    sx,sy,nx,ny,al,ar,dl,dr=FITS[i]
    y=round(ty+89)
    if i in (19,20,21,30,31,32,41,42):y+=15
    if i in (13,14,15,16,24,25,26,27):y=284
    if i in (35,36,37,38):y-=12
    cloth=match_edges(im,cloth,al,ar,y,i)
    core=im.copy()
    side=np.zeros_like(old)
    if i in TAIL:
        y0,vals=TAIL[i]
        ex=np.interp(Y[:,0],np.arange(len(vals))*25+y0,vals).astype(np.float32)[:,None]
        behind=(X>=ex-9)&(Y<y0+25*(len(vals)-1))&(Y>=y0-40)
        side=behind & (X<ar+100)
        # Replace only the exposed portion. Carry the sleeve colour right up
        # to its edge, and keep the dark painted contour at that boundary.
        tail=side & (X>ex+1)
        core[tail]=BG
        if i not in (13,14,26,27):
            row=sample(im,np.minimum(X,ex-6),Y)
            edge=side&(X>ex-5)&(X<ex+1.5)&dil(old,4)
            line=mix(row,row*.32,ramp(X-ex,-3,0))
            core=mix(core,line,edge)
            core=mix(core,BG,side*ramp(X-ex,.1,1.5))
    if i==25:
        cut=439+clip((Y-343)/45)*6
        a=(X<cut+8)&(Y>=341)&(Y<440)&(X>406)
        core=mix(core,sample(im,np.maximum(X,cut+7),Y),a)
        core=mix(core,BG,a*ramp(X-cut,0,-2))
        core=mix(core,core*.3,a*ramp(X-cut,-2,0)*ramp(X-cut,4,0))
    # Upper yoke, through the shoulder line. Change over at the dark
    # exterior contour in a single short feather, never a blurred double edge.
    top=ramp(Y,y+18,y-8)
    inside=ramp(X,al-22,al-7)*ramp(X,ar+46,ar+16)
    if i in (9,10):
        inside=np.maximum(ramp(X,al-65,al-46),ramp(X,al-55,al-30))*ramp(X,ar+46,ar+16)
        top*=np.maximum(ramp(X,al-8,al+8),ramp(Y,322,290))
    # Paint only the front tail and the part of the fold on the upper chest
    # below the shoulder line. Keep both hands and the whole lower torso.
    central=old & ~side
    if 11<=i<=32:
        central&=X<ar-30
    if i in (15,16,24,25,26,27):central&=X<al+70
    if i in (13,14):central&=Y<y-18
    if i in (17,18,28,29):central&=Y<354
    end={8:482,9:494,10:495,19:491,30:506,32:514}.get(i,550)
    if i==32:central&=(X<562)|(Y<396)
    if i==25:central&=Y<325
    if i in (13,14,15,16,24,25,26,27):central&=(X<al+92)
    if i in (15,16,24,25):central|=(old&(X<al+117)&(Y<305))
    if i in (11,12,22,23):central&=(X<ar-28)
    if i==32:end=528
    if i in (13,14,26,27):
        central&=(Y<320)
    main=ramp(dist(~central),27,7)*ramp(Y,end+6,end-4)
    if i in (9,10):main*=ramp(X,al,al+18)*ramp(Y,504,496)
    if i in (20,21,31,32,17,18,28,29):main*=ramp(X,al-5,al+9)
    if i in (8,9,10,19,30,32):
        # The second arm on the donor may cross the bottom of the tie.
        # Extend clean fabric instead of bringing in the donor's hand.
        pivot={8:449,9:422,10:425,19:405,30:447,32:393}[i]
        low={8:477,9:499,10:499,19:480,30:507,32:522}[i]
        q=ramp(Y,pivot-113,low)
        shift={8:0,9:23,10:18,19:0,30:2,32:10}[i]
        cloth=sample(cloth,X+shift*q,Y-(low-pivot)*q)
        main*=ramp(X,al+140,al+103)+ramp(X,al+103,al+140)*ramp(Y,pivot,pivot-30)
        # Do not bring a hole between the donor's arm and waist across
        # the continuous seated torso.
        if i in (9,10,32):
            x0={9:491,10:489,32:537}[i]
            edge=np.maximum(X,x0+6)
            fix=sample(cloth,edge,Y)
            zone=(Y>365)&(Y<515)&(X>x0-38)&(X<x0+8)
            cloth=mix(cloth,fix,zone*(~fg(cloth)|((X<x0)&(Y>402))))
            main*=np.maximum(ramp(Y,399,374),ramp(X,x0-14,x0-6))
    if i in (11,12,22,23):
        # Keep the far sleeve visible to the left at the hip.
        edge={11:432,12:427,22:433,23:433}[i]-.33*(Y-400)
        main*=np.maximum(ramp(X-edge,-4,5),ramp(Y,406,364))
    if i in (13,14,15,16,24,25,26,27):
        # The arm swings in the opposite direction on some donors.
        # Transition at the top of the existing sleeve.
        top*=np.maximum(ramp(X,al+65,al+27),ramp(Y,294,265))
        if i in (13,14,26,27):
            main*=np.maximum(ramp(X,al+104,al+58),ramp(Y,302,274))
    top*=inside
    alpha=np.maximum(top,main)
    # At the outer silhouette, avoid translucent backgrounds and preserve
    # the existing body wherever there was no scarf.
    diff=fg(core)^fg(cloth)
    trans=(Y>y-6)&(Y<y+22)
    alpha=np.where(dil(diff,2)&(alpha<.995)&~dil(central,6),
                   ramp(alpha,.35,.65),alpha)
    alpha[Y<ty+10]=1
    if i in (9,10):main=np.maximum(main,ramp(Y,451,470)*ramp(Y,508,500)*ramp(abs(X-514),30,13))
    alpha=np.maximum(alpha,main)
    if i==32:
        alpha=np.maximum(alpha,ramp(X,505,514)*ramp(X,578,562)*ramp(Y,533,514))
    out=mix(core,cloth,alpha)
    if i in (13,14,15,16,24,25,26,27):
        # At the seam the donor's far arm can be on the other side of the
        # figure. Fit its shoulder to the curve of the original upper arm.
        anchors={13:[578,594,599,602,604,606,610,613,616],
                 14:[566,577,580,582,584,586,588,591,594],
                 15:[561,565,566,564,561,557,553,550,548],
                 16:[557,563,565,564,561,558,555,551,548],
                 24:[562,563,562,559,557,554,551,549,550],
                 25:[569,574,576,575,572,569,565,563,563],
                 26:[574,579,582,584,586,588,591,595,598],
                 27:[567,572,574,576,578,580,583,586,589]}[i]
        curve=np.interp(Y[:,0],np.arange(250,331,10),anchors).astype(np.float32)[:,None]
        # An upper sleeve may be entirely behind the scarf. Use the matching
        # sleeve on the donor, ending exactly where the original one appears.
        src=donor_torso(k,donor,tx,ty)
        long=i in (13,14,26,27)
        if long:
            arm={13:[617,623,631,638,646,655],14:[598,604,610,616,622,629],
                 26:[602,608,613,618,623,630],27:[595,601,606,610,614,619]}[i]
            curve=np.interp(Y[:,0],list(range(250,331,10))+[345,360,375,390,405,420],
                            anchors+arm).astype(np.float32)[:,None]
        else:
            curve=np.where(Y>330,ex,curve)
        curve=blur(curve,2)
        # Interpolate the original sleeve folds along the seam instead of
        # blurring across the cream ground.
        ys=Y-ramp(Y,277,386)*({13:-4,14:-5,26:-4,27:2}.get(i,0))
        src_edge=R-1-np.argmax(fg(src)[:,::-1],1)
        dx=np.interp(ys[:,0],np.arange(H),src_edge).astype(np.float32)[:,None]-curve
        ww=ramp(Y,242,269)*ramp(X-curve,-112,-16)
        arm=sample(src,X+dx*ww,ys)
        if long:
            end_arm={13:400,14:386,26:403,27:391}[i]
            begin={13:497,14:481,26:496,27:493}[i]+.31*(Y-265)
            a=ramp(X-begin,-23,3)*ramp(Y,end_arm+9,end_arm-6)
            a=np.maximum(a,ramp(Y,319,273)*ramp(X,455,480))
            a=np.maximum(a,ramp(X-curve,-20,-4)*ramp(Y,end_arm+12,end_arm-2))
        else:
            a=ramp(X,457,496)*ramp(Y,347,311)
            a=np.maximum(a,ramp(X-curve,-30,-10)*ramp(Y,369,334))
        out=mix(out,arm,a*ramp(Y,234,252))
        if i in (26,27):
            out=mix(out,src,ramp(X,483,446)*ramp(Y,395,352)*ramp(Y,241,272))
        if i==25:
            out=mix(out,src,ramp(X,485,449)*ramp(Y,387,357)*ramp(Y,245,275))
    if i==32:
        base=donor_torso(k,donor,tx,ty)
        # Tighten the shirt front to the torso behind the raised hand.
        loc=Y-ramp(Y,374,517)*86
        u=sample(base,np.maximum(X+1,529-ramp(Y,329,375)*10),loc)
        region=ramp(X,514,521)*ramp(X,626,586)*ramp(Y,323,386)*ramp(Y,526,510)
        out=mix(out,u,region)
        out=mix(out,im,ramp(X,523,517)*ramp(Y,356,392))
        out=mix(out,base,ramp(Y,288,316)*ramp(Y,398,370)*ramp(X,493,507))
        out=mix(out,im,ramp(Y,518,530))
        out=mix(out,im,ramp(X,520,516)*ramp(Y,385,423))
    if i in (11,12,22,23,16,24):
        # Aisyah's far sleeve is visible lower down than on the donor.
        lip={11:431,12:426,22:431,23:434,16:410,24:416}[i]-.32*(Y-399)
        restore=ramp(Y,340,388)*ramp(X-lip,27,12)*(X>lip-35)
        restore*=ramp(Y,450,429)
        out=mix(out,im,restore*(~dil(old,2)))
    if i in (11,12,22,23,16,24,30):
        # Carry the far sleeve into the torso where the scarf used to end.
        x0,y0={11:(433,392),12:(432,396),22:(434,414),23:(434,413),
               16:(415,395),24:(429,392),30:(537,479)}[i]
        move=clip((y0+22-Y)/50)
        u=sample(im,X-14*move,Y+38*move)
        section=ramp(X,x0+21,x0+1)*ramp(X,x0-35,x0-23)*ramp(Y,y0-30,y0-11)*ramp(Y,y0+33,y0+15)
        out=mix(out,u,section*fg(u))
        if i==30:out=mix(out,cloth,ramp(X,612,570)*ramp(Y,316,347)*ramp(Y,462,424))
    if i in (11,12,19,20,21,22,23,30,31,32):
        # Remove any last pink strip on the far outline. The actual hem can
        # differ from the everyday reference by several pixels across outfits.
        r,g,b=cv2.split(out.astype(np.int16))
        residue=(r>103)&(r-g>12)&(b>g-29)&(b<g+7)&(r-b<106)
        residue&=(X>ex-15)&(X<ex+18)&(Y>325)&(Y<472)
        if o not in ('kebaya-mawar','kebaya-seri-kuning','kebaya','raya'):
            dirty=dil(biggest(residue,9),3)
            if dirty.any():
                out[dirty]=BG
                rim=dil(dirty,2)&(~dirty)&fg(out)
                out[rim]=u8(out[rim]*.49)
    if i in TAIL:
        # Feather the edge into the hip or cuff even on wide formal outfits.
        right=R-1-np.argmax(fg(out)[:,::-1],axis=1)
        cont=right.astype(np.float32)[:,None]
        soft=blur(cont,6)
        ix=ramp(Y,259,281)*ramp(Y,522,492)*ramp(X-cont,-30,-6)
        out=sample(out,X+np.clip(cont-soft,-14,14)*ix,Y)
    if i==35:
        # One forward fold of the donor collar is higher than the hairline.
        ha[(X>450)&(Y>217)&(X<470)]=0
        ha[(X>=470)&(Y>219)]=0
        z=(Y>296)&(Y<345)&(X>436)&(X<511)&(im[:,:,0]>im[:,:,1].astype(int)+15)
        out=mix(out,cloth,ramp(dist(~z),13,5))
        out=mix(out,cloth,ramp(X,441,462)*ramp(X,535,517)*ramp(Y,365,335)*ramp(Y,270,302))
    if o in ('baju-kurung','raya') and i<33:
        # On some bodies the pendant sat over the old scarf. Only retain
        # the correctly positioned pendant from the new neckline.
        r,g,b=cv2.split(im.astype(np.int16))
        gold=(r>120)&(r-b>48)&(g-b>12)&(r-g>7)&(Y>310)&(Y<446)&(X>al+4)&(X<ar-44)
        gold &= (X<al+126)&(X>al+15) if i!=13 else (X>419)
        if i in (6,7,9,10,17,18,28,29):gold&=(Y<398)
        if i in (28,29):gold&=(Y<350)
        gold=biggest(gold,14)&(b<180)
        if i in [13,18,20,21,31] and o=='baju-kurung':
            x0,y0={13:(443,319),18:(518,369),20:(530,395),21:(518,391),31:(532,390)}[i]
            gold=(np.abs(X-x0)<14)&(np.abs(Y-y0)<19)
        elif i in (8,9,10,19,30,32):gold[:]=False
        if 0<gold.sum()<1950:
            zone=dil(fill(close(gold,7)),5)&erode(fill(fg(out)),2)
            if zone.any():out=cv2.inpaint(out,np.uint8(zone),4,cv2.INPAINT_TELEA)
    if o=='baju-kurung':
        # Buttons and a brooch attached to the old scarf on the front.
        spots={1:((546,345),),6:((508,427),),7:((501,455),),10:((566,370),)}
        for cx,cy in spots.get(i,()):
            spot=(X-cx)**2+(Y-cy)**2<17**2
            out=cv2.inpaint(out,np.uint8(spot),4,cv2.INPAINT_TELEA)
    if i in (11,12,19,20,21,22,23,25,27,30,31,32):
        out=join_contours(out,im,i)
    if i==30 and o=='kerja-pejabat':
        edge=492+np.maximum(Y-420,0)*.56
        patch=sample(out,edge+np.maximum(X-edge,9),np.minimum(Y,428))
        patch=mix(patch,patch*.28,ramp(X-edge,3,0))
        patch=mix(patch,BG,ramp(X-edge,0,-2))
        out=mix(out,patch,ramp(Y,417,433)*ramp(Y,481,466)*ramp(X-edge,19,9)*ramp(X-edge,-33,-20))
    if i==32:
        # Restore the original bent elbow and skirt silhouette below the tip.
        out=mix(out,im,ramp(Y,452,487)*ramp(X,554,584))
    # Remove unconnected edge flecks where an old outline projected.
    silhouette=biggest(fg(out))
    out[(Y<470)&~dil(fill(silhouette),2)]=BG
    return mix(out,hair,ha)

def join_contours(out,orig,i):
    # Join the two sleeve edges where a loose tip overlapped the contour.
    # Positions at 20px increments, read on the 1024px original.
    left={
      11:(348,[446,446,438,430,423,418]),12:(344,[440,443,441,435,429,422,414]),
      16:(344,[435,431,421,409,397,386]),19:(305,[500,491,486,482,480,476]),
      22:(358,[439,440,437,432,426,419,413]),23:(349,[443,449,448,442,435,429,423,417]),
      24:(320,[431,437,422,398,378,359]),25:(331,[433,439,444,447,445,442]),
      26:(333,[427,436,443,447,452]),27:(325,[425,431,438,442,445]),
      30:(420,[549,550,545,535,518,505])}
    if i in left and i not in (30,24,16,26):
        y0,anchors=left[i]
        y1=y0+20*(len(anchors)-1)
        ys=np.arange(len(anchors))*20+y0
        curve=blur(np.interp(np.arange(H),ys,anchors).astype(np.float32)[:,None],3)
        band=ramp(Y,y0,y0+17)*ramp(Y,y1,y1-18)*ramp(X-curve,-29,-22)
        if i in (11,12,16,22,23):
            band*=ramp(X-curve,38,23)
            # Carry the visible fabric up the sleeve on the far side.
            lift=ramp(Y,y1-7,y0+14)
            sx=X-25*lift
            sy=Y+48*lift
            z=sample(orig,sx,sy)
            alt=sample(out,curve+np.maximum(X-curve,38),Y)
            z=mix(alt,z,ramp(Y,y1-20,y1)*blur(fg(z),1.2))
        else:
            band*=ramp(X-curve,18,7)
            z=sample(out,curve+np.maximum(13,X-curve),Y)
        z=mix(z,z*.26,ramp(X-curve,3,0))
        z=mix(z,BG,ramp(X-curve,0,-1.6))
        out=mix(out,z,band)
    if i in (11,12,19,20,21,22,23,30,31,32):
        y0,anchors=TAIL[i]
        y1=y0+25*(len(anchors)-1)
        if i==19:anchors=anchors[:-2]+[651,660]
        if i==20:anchors=anchors[:-2]+[655,661]
        if i==21:anchors=anchors[:-2]+[654,660]
        if i==32:anchors=[684,687,688,689,689,686,679]
        x=np.interp(np.arange(H),np.arange(len(anchors))*25+y0,anchors)
        x=blur(np.float32(x[:,None]),5)
        band=ramp(Y,y0-13,y0+12)*ramp(Y,y1+3,y1-14)*ramp(X-x,59,41)
        # Sample slightly inside the sleeve, to avoid pulling the scarf's
        # dark outline into the fill. Supersede only the final narrow strip.
        strip=sample(out,x+np.minimum(-27,X-x),Y)
        strip=mix(strip,strip*.28,ramp(X-x,-3,0))
        strip=mix(strip,BG,ramp(X-x,-.6,1.3))
        out=mix(out,strip,band*ramp(X-x,-24,-11))
    return out

def low_tail(im,o,k):
    # Only two walking frames have a separate pink tip below the waist.
    if k!='1-walk0' or o not in ('baju-kurung','baju-tidur'):return
    a=im[399:662,394:568]
    r,g,b=cv2.split(a.astype(np.int16))
    m=biggest((r>142)&(r-g>10)&(r-b>8))
    m=dil(fill(close(m,4)),9)
    if o=='baju-kurung':
        # Follow the flared pleats on the right of the tip.
        yy,xx=np.indices(m.shape,dtype=np.float32)
        dst=cv2.remap(a,xx+68,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        a[:]=mix(a,dst,blur(m,3))
    else:
        # Extend the unbroken hem from the right half of the tunic.
        yy,xx=np.indices(m.shape,dtype=np.float32)
        edge=64-.22*(yy-69)
        sx=124+(xx-edge)*.37
        fabric=cv2.remap(a,sx,yy+4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        fabric=mix(fabric,BG,ramp(xx-edge,1,-1))
        fabric=mix(fabric,fabric*.26,ramp(abs(xx-edge-1),3,0))
        a[:]=mix(a,fabric,blur(m,2))


def outfits(c):
    return sorted(p.name for p in (Path('badan')/c).iterdir() if p.is_dir())

def review(c,k,o,before,after):
    """Verify each export against its body, source and untouched lower part."""
    assert after.shape==before.shape==(1024,1024,3)
    limit=662 if c=='aisyah' and k=='1-walk0' else H
    assert np.array_equal(before[limit:],after[limit:]),(k,o,'lower body')
    assert np.array_equal(before[:,:L],after[:,:L])
    assert np.array_equal(before[:,R:],after[:,R:])
    assert (after[:12]==BG).all() and (after[-12:]==BG).all()
    assert (after[:,:12]==BG).all() and (after[:,-12:]==BG).all()
    a=upper(after)
    s=foreground_exact(a) if c=='nadia' else fg(a)
    main=biggest(s)
    assert main[:190].sum()>2000 and main[400:520].sum()>2000,(k,o,'disconnected')
    flags=[]
    if biggest(s&~dil(fill(main),3),95).any():flags.append('detached')
    if c=='aisyah':
        h,alpha,_,_=aisyah_pose(k,upper(before))
        test=(alpha>.99)&(Y<200)
        if np.any(np.abs(a[test].astype(int)-h[test])>4):flags.append('head')
        m=drape(k)&(Y>260)&(Y<510)&(X>400)
        match=(cv2.absdiff(upper(before),a).max(2)<8)&m
        if erode(match,3).sum()>8:flags.append('check-drape')
    else:
        flags+=review_scarf(c,k,o,before,a)
    if flags:print('CHECK',k,o,*flags,flush=True)

def render_key(spec):
    c,k,oo,audit=spec
    for o in oo:
        original=background(read(body(c,o,k)))
        path=target(c,o,k)
        if audit:
            result=read(path)
        else:
            result=original.copy()
            f=remove_scarf(k,o,upper(original)) if c=='aisyah' else add_scarf(c,k,o,upper(original))
            upper(result)[:]=f
            if c=='aisyah':low_tail(result,o,k)
        review(c,k,o,original,result)
        if not audit:
            path.parent.mkdir(parents=True,exist_ok=True)
            Image.fromarray(result).save(path,compress_level=4)
    return k

def contact(c):
    names=outfits(c)
    cols=2 if len(names)<15 else 3
    w,h=186,306
    sheet=Image.new('RGB',(cols*(4*w+10),((len(names)+cols-1)//cols)*(h+30)),(250,248,245))
    draw=ImageDraw.Draw(sheet)
    for j,o in enumerate(names):
        x=j%cols*(4*w+10)
        y=j//cols*(h+30)
        draw.text((x+8,y+7),o,fill=(52,36,24),font_size=14)
        for d in range(4):
            im=Image.open(target(c,o,str(d)+'-idle0'))
            tile=im.crop((202,0,822,1020)).resize((w,h),Image.Resampling.LANCZOS)
            sheet.paste(tile,(x+4+d*w,y+25))
    folder=Path('hasil/semak')
    folder.mkdir(parents=True,exist_ok=True)
    sheet.save(folder/(title(c)+'.jpg'),quality=94,subsampling=0)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('character',choices=CHARS)
    ap.add_argument('-o','--outfit',action='append')
    ap.add_argument('-k','--key',choices=KEYS,action='append')
    ap.add_argument('-j','--jobs',type=int,default=4)
    ap.add_argument('--audit',action='store_true')
    ap.add_argument('--sheet',action='store_true',help='contact sheet only')
    args=ap.parse_args()
    c=args.character
    oo=args.outfit or outfits(c)
    assert set(oo)<=set(outfits(c))
    if not args.sheet:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            for k in pool.map(render_key,[(c,k,oo,args.audit) for k in (args.key or KEYS)]):
                print('Checked',k,len(oo),flush=True)
    if args.sheet or not (args.key or args.outfit):
        contact(c)


# Job A. RGB highlight colours are fixed per outfit. The ratio of the
# original light and dark folds is preserved by the luminance transfer.
PALETTE={
 'baju-kurung':(211,235,207), 'baju-tidur':(205,228,248),
 'harian':(242,230,204), 'kebaya':(255,212,207),
 'kebaya-biru-laut':(183,226,229),'kebaya-mawar':(255,220,224),
 'kebaya-seri-kuning':(255,233,189),'kerja-kilang':(205,222,241),
 'kerja-pejabat':(240,232,217),'kerja-sukan':(195,236,227),
 'kurung-moden':(255,231,176),'raya':(239,215,246)
}

def scarf_source(c):
    return 'tudung-contoh' if c in ('melur','serianggerik') else c

def polygon(coords,dx=0):
    a=np.zeros(X.shape,np.uint8)
    pts=np.int32(np.rint(np.array(coords)+[dx-L,0]))
    cv2.fillPoly(a,[pts],1)
    return a>0

def nearest(im,valid,region):
    # Use the closest reliable sample for extending the cut at the edge.
    x,y,w,h=cv2.boundingRect(np.uint8(region|valid))
    sl=np.s_[y:y+h,x:x+w]
    src=valid[sl]
    if not src.any():return im
    _,labels=cv2.distanceTransformWithLabels(np.uint8(~src),cv2.DIST_L2,5,
                                             labelType=cv2.DIST_LABEL_PIXEL)
    values=np.zeros((labels.max()+1,3),np.uint8)
    out=im.copy()
    values[labels[src]]=im[sl][src]
    out[sl][region[sl]]=values[labels[region[sl]]]
    return out

def cloth_texture(c,k,green,alpha,rgb):
    """Repair holes in the matte using only green-labelled colour samples."""
    i=KEYS.index(k)
    # Restrict green to the drape connected to the crown. The supplied masks
    # include stray specks on sleeves, outlines and in transparent areas.
    core=biggest(close(green,4))
    if c=='tudung-contoh':
        # Some masks misclassify a fold as skin, or lose the shadow half of
        # the veil. Use the silhouette up to the seam of the yellow top.
        r,g,b=cv2.split(rgb.astype(np.int16))
        cloth=(g-b>44)&(r-b>65)&(g>83)
        cloth=biggest(close(cloth,3),70)
        drape=(alpha>.4)&(Y<256)&~cloth
        # Continue the silhouette into pink folds lost by the green matte.
        pink=(alpha>.6)&(Y<503)&(b>120)&(g-b<31)&(r-g>2)&(r>165)
        pink=biggest(close(pink,3),220)
        if i in (13,14,15,16,17,18,21,24,25,26,27) and i<33:
            pink&=(Y<302)|(X>centre(alpha>.5,130))
        core|=pink
        if i in (17,18,24,30,38,40):drape|=(alpha>.4)&(Y<310)&~dil(cloth,2)
        core|=drape
        if i in (11,12,19,20,21,22,23,30,31,32):
            core=close(core,8)
        if i in (17,18,24,30,38,40):
            # Rejoin the gap over the shoulder, without sampling red or blue.
            core=close(core,11)
        core=biggest(close(core,4))&(alpha>.19)
    else:
        core=own_cut(c,k,rgb,alpha,green,core)
    # Build a closed cloth base. The original face silhouette will form the
    # aperture. No face or neck colour is sampled from the source.
    core=biggest(close(core,4))
    mask=fill(core)
    for y in range(83,242 if i%11>=8 else 215):
        z=np.flatnonzero(mask[y])
        if len(z)>20:mask[y,z[0]:z[-1]+1]=True
    hcx=centre(alpha>.45,130)
    if 11<=i<33:
        # In profile the face area touches the outside of the source matte.
        # Keep some fabric under the jaw and over the forehead.
        left=(X>hcx-42)&(X<hcx+25)
        mask|=left&(alpha>.43)&(Y>113)&(Y<(250 if i%11>=8 else 225))
    mask=fill(biggest(close(mask,4)))
    good=green&mask&(alpha>.48)
    good&=Y<555
    if c=='tudung-contoh':
        good&=(b>95)&(g-b<39)&(r>146)&(r-g<92)
        mask=blur(mask,3.8)>.46
        if i>=33:
            # Close the missing lower fold over the arm in the back views.
            mask=blur(close(mask,25),5)>.44
            for j in range(228,330 if i<41 else 377):
                q=np.flatnonzero(mask[j])
                if len(q)>10:
                    lo=int(hcx-L-54+(j-225)*.37)
                    mask[j,min(lo,q[0]):q[0]]=True
            mask=blur(mask,8)>.47
        mask=biggest(mask)
    if c=='kavitha':
        r,g,b=cv2.split(rgb.astype(np.int16))
        good&=(r>129)&(r-g>10)&(g-b<18)&(b>81)&(r-b<113)
    if c=='sasha':
        r,g,b=cv2.split(rgb.astype(np.int16))
        good&=(r>120)&(r-g>11)&(g-b<23)&(b>74)
        good&=(Y>243)|((b>100)&(g-b<20))
    if c=='nadia':
        r,g,b=cv2.split(rgb.astype(np.int16))
        good&=(b>78)&(b-g>2)&(r-g>3)&(r-b<32)
        mask=blur(mask,2.3)>.43
    # Exclude mask contamination near the red face and small black holes.
    good=biggest(close(good,1),8)&good
    tex=nearest(rgb,good,dil(mask,5)&~good)
    smooth=blur(tex,2.8)
    tex=mix(tex,smooth,blur(dil(mask,4)&~good,1.7))
    if c=='nadia':
        soft=blur(tex,13)
        tex=mix(tex,soft,ramp(dist(~good),1,20))
        if i==7:
            # Continue the three folds through the area occluded by a hand.
            fl=sample(tex,X,335+.5*(Y-360))
            tex=mix(tex,fl,ramp(Y,356,383)*ramp(Y,479,447))
    if c=='sasha' and i in (9,15,17,18,26,28,37,39,41,43):
        # Ease the change into the extrapolated shading where an entire
        # horizontal strip of the original veil was labelled as garment.
        d=dist(~good)
        soft=blur(tex,9)
        tex=mix(tex,soft,ramp(d,4,36))
    return tex,mask

@lru_cache(6)
def fabric(c,k):
    s=scarf_source(c)
    rgb,a,mask=source(s,k)
    r,g,b=cv2.split(mask)
    green=(g>92)&(g>r)&(g>b)&(a>.15)
    tex,m=cloth_texture(s,k,green,a,rgb)
    return tex,m,centre(a>.5,130)

# Aperture contours in local head coordinates. A light closing rounds the
# lip of the scarf while leaving the body pixels within it untouched.
M0=[(-39,169),(-33,145),(-18,135),(-5,130),(9,130),(20,137),(34,151),(41,170),(35,193),(26,207),(10,219),(0,223),(-11,219),(-26,206),(-34,191)]
M1=[(-48,164),(-43,143),(-38,135),(-25,133),(-16,136),(-5,155),(18,174),(19,201),(9,213),(-13,224),(-28,227),(-37,220),(-47,198)]
M2=[(-45,136),(-38,153),(-30,164),(-8,179),(4,186),(-2,202),(-18,218),(-36,225),(-43,224),(-47,213),(-49,204),(-58,191),(-50,180),(-50,153)]
def melur_face(i):
    if i<=7:return M0
    if i==8:return [(x*1.05,y*1.06) for x,y in M0]
    if i in (9,10):
        return [(-46,189),(-42,161),(-29,145),(-14,144),(4,151),(33,183),(39,199),
                (33,219),(12,241),(-10,251),(-22,248),(-42,228)]
    if i<=18:return M1
    if i<=21:
        return [(-60,193),(-56,167),(-40,146),(-27,145),(-12,158),(4,176),
                (23,197),(25,219),(11,239),(-25,256),(-44,257),(-57,228)]
    if i<=29:return M2
    return [(-62,182),(-54,155),(-43,150),(-34,158),(-18,187),(6,209),
            (10,226),(-2,242),(-32,258),(-49,258),(-57,241),(-69,226),(-59,209)]

@lru_cache(8)
def ref_frame(c,k):
    return upper(read(body(c,'h_denim' if c=='nadia' else 'harian',k))).copy()

def head_frame(c,k,im,o=None):
    if c=='nadia' and o=='laut':
        i=KEYS.index(k)
        dy=-17 if i in (0,1,6,7,9,10,11,12,17,18,19,20,21,28,29) else -4
        if i>=33:dy=0
        return int(centre(fg(im),130)),dy,1.
    a=ref_frame(c,k)
    refx=int(centre(fg(a),130))
    if c=='melur':return refx,0,1.
    return register(c,k,im,a,refx)

def face_cut(c,k,im,cx,dy,z,o=None):
    i=KEYS.index(k)
    if i>=33:return np.zeros_like(X)
    pts=melur_face(i) if c=='melur' else aperture(c,i)
    if c=='nadia' and o=='laut':
        if i<=7:pts=adjust(pts,-5,0,1.02)
        if i in (8,9,10):pts=adjust(pts,-10,5,1.04 if i==8 else 1.10)
        if i in (11,12,17,18):pts=adjust(pts,1,4,1.025)
        if i==12:pts=adjust(pts,1,-5)
        if i in (7,9,10):pts=adjust(pts,-2,0,1.035)
        if i in (13,14,15,16):pts=adjust(pts,-2,0,1.06)
        if i in (19,20,21):pts=adjust(pts,-8,6,1.1)
        if i in (22,23):pts=adjust(aperture(c,13),-2,1,1.02)
        if i in (28,29):pts=adjust(aperture(c,29),-4,4,1.06)
        if i>=30:pts=adjust(pts,-11,-2,1.03)
    pts=[(x*z,77+(y-77)*z+dy) for x,y in pts]
    a=polygon(pts,cx)
    # Trim to the painted skin at the hairline and jaw. Keep eye and lip
    # strokes in the interior including the tip of the nose in profile.
    r,g,b=cv2.split(im.astype(np.int16))
    skin=(r>137)&(r-g>9)&(g-b>-1)&(b>58)
    if c in ('kavitha','nadia'):skin=(r>111)&(r-g>23)&(g-b>4)
    if c=='serianggerik':
        skin|=(r>79)&(r-g>36)&(r-b>27)&(Y>172)
    if c=='sasha':skin=(r>190)&(r-g>30)&(g-b>14)
    skin=fill(biggest(close(skin&dil(a,4),4)))
    hull=close((a&dil(skin,1))|erode(a,7),3)
    if c in ('kavitha','sasha','serianggerik','nadia'):
        hull=close(a&dil(skin,1),9)
        if 28<=i<=32:
            hull&=~((X>cx-23)&(Y<184)&(r<95)&~dil(skin,1))
            hull=fill(biggest(close(hull,3)))
    if c=='nadia':
        skin=fill(biggest(close((r>143)&(r-g>30)&(g-b>5)&dil(a,4),3)))
        hull=fill(biggest(close(a&skin,4)))
        # Restore the eyes where the lashes divide the skin region at
        # the side of the opening. Do not let this change the lower lip.
        if i<11 or (o=='laut' and i<24):
            cnt=cv2.findNonZero(np.uint8(hull))
            if cnt is not None:
                poly=cv2.convexHull(cnt).reshape((-1,2))
                convex=polygon(poly,L)
                hull|=convex&(Y<dy+77+124*z)&(Y>dy+77+78*z)&fg(im)
                if i>=11:hull&=dil(skin,9)
        if i<11:
            hull|=erode(a,10)&dil(skin,5)
            hull=close(hull,7)
    if c=='nadia' and i>=11:
        # Recover the tip of the nose and lips in front of the scarf.
        outline=(X<cx-18)&(Y>174+dy)&(Y<dy+77+(166 if i<30 else 188)*z)
        nose=fg(im)&outline&(X>cx-117)&(r>135)&(r-g>34)&(g-b>8)
        hull|=dil(biggest(nose),1)&fg(im)&outline
        hull=close(biggest(hull),5)
        hull=(blur(hull,3.3)>.46)|(hull&(X<cx-39)&(Y>174+dy))
        if i>=22 and not (o=='laut' and i<24):
            hull&=((r>=110)|dil(skin,1)|(Y>dy+77+103*z)|(X>cx-44))
            hull=close(biggest(hull),3)
        hull&=(X<cx-21)|(Y>dy+77+113*z)|(r>109)|dil(skin,1)
        hull=biggest(hull)
    if c=='nadia' and 11<=i<=21 and o!='laut':
        # Locate the whites of the far eye. The dark lashes may run
        # directly into the hairline. Keep a narrow border around the eye.
        cy=77+dy+z*({11:89,17:88,18:88,19:103,20:101,21:101}.get(i,96))
        roi=(abs(Y-cy)<13)&(X<cx-37*z)&(X>cx-85*z)
        sclera=roi&(r>179)&(g>161)&(b>137)&fg(im)&dil(hull,5)
        edge=dil(biggest(sclera,4),4)&fg(im)&dil(hull,6)
        if i<20:
            convex=polygon(cv2.convexHull(cv2.findNonZero(np.uint8(hull))).reshape(-1,2),L)
            hull=close(hull|edge|(convex&roi),4)
        if i in (20,21):
            cap=(X-cx)>(Y-dy-119)*.68-33
            hull&=~(cap&(Y<142+dy))
        hull=blur(biggest(hull),2)>.44
    if c=='nadia' and o=='laut':
        if i in (7,9):
            hull&=Y<=(228 if i==7 else 258)-.69*abs(X-cx+(5 if i==7 else 6))
        if i in (13,14,15,16,19,20,21):
            # The far eyelashes are on the outer contour of this painting.
            row=171 if i<17 else 177
            left={13:-62,14:-65,15:-64,16:-68,19:-71,20:-81,21:-81}[i]
            hull|=fg(im)&(X>=cx+left)&(X<cx-38)&(abs(Y-row)<12)
            hull=blur(biggest(close(hull,4)),2.25)>.42
    if c=='serianggerik' and 17<=i<=32:
        # In profile the nose and lips actually touch the silhouette.
        # Extend each row out to its painted contour, including the lipstick.
        miny=[171,176,182,182,182][i-17] if i<22 else 164
        chin={17:220,18:230,19:266,20:249,21:249,30:253,31:252,32:260}.get(i,224)
        near=fg(im)&(X>cx-100)&(X<cx-7)&(Y>miny)&(Y<chin+dy)
        near&=((r>169)&(r-g>17))|((r>79)&(r-g>37)&(r-b>28))
        lip=biggest(near)
        outline=(X<=cx+7)&(Y>miny)&(Y<=(chin+dy-.54*np.maximum(0,X-cx+39)))&fg(im)
        hull|=dil(lip,2)&outline
        hull=close(biggest(hull),7)
        hull=(blur(hull,2.8)>.46)|(hull&(X<cx-29)&(Y>miny))
    if c=='sasha':
        # Keep the fringe and the hoop earrings outside the opening.
        if i<9:
            hull&=X>cx-39+np.maximum(0,Y-174)*.17
        if i>=11:
            cap=np.interp(Y,[114,135,150,169,183,196,217],
                          [-3,-2,7,18,21,14,2] if i<19 else
                          [-31,-22,-12,-1,12,15,11] if i<=21 else
                          [-43,-39,-32,-23,-8,1,-6] if i<=29 else
                          [-33,-28,-20,-10,5,8,5])
            hull&=X<cx+cap*z
            if 22<=i<30:
                hull|=a&(Y>185)&(Y<216)&(X<cx-29)&dil(skin,4)&fg(im)
        hull=biggest(close(hull,3))
    return ramp(blur(hull,1.6),.26,.76)

def scarf_matrix(c,k,cx,dy,z,sx):
    i=KEYS.index(k)
    m=similarity(landmarks('kepala',scarf_source(c),k),landmarks('badan',c,k))
    # Limit side-on fits using the actual head position. Missing profiles
    # and backs use a two-anchor fit at the crown and base of the skull.
    zoom=1.
    shift=0
    top=77
    if c=='melur':
        top=96
        zoom=1.04
        shift=6 if i<9 else (-6 if i<=10 else (-8 if i<=21 else 0))
        if i%11>=8:zoom=1.11
        if i in (9,10):shift=-6
        if i in (13,14,15,16):shift=-13
        if i>=33:shift=7
        if i>40:zoom=1.08
        if i in (42,43):shift=-4
        if 11<=i<=21:shift=-2
        if i in (13,14,15,16):shift=6
    else:shift,top,zoom=scarf_fit(c,i)
    u=zoom*z
    v=0.
    tx=cx+shift*z
    ty=top+dy
    if m is not None:
        x,y=m@np.array([sx,77.,1.])
        tx+=float(np.clip(x-tx,-6,6))
        ty+=float(np.clip(y-ty,-5,5))
        u+=float(np.clip(np.hypot(*m[0,:2])-u,-.04,.04))
        v=float(np.clip(m[1,0],-.035,.035))
    return np.array([[u,-v,tx-sx*u+77*v],[v,u,ty-sx*v-77*u]],np.float32)

def tiara(im,k,cx):
    # The silver pixels are achromatic, the surrounding hair is warm brown.
    i=KEYS.index(k)
    a=im[64:182,int(cx)-L-92:int(cx)-L+92]
    r,g,b=cv2.split(a.astype(np.int16))
    lum=(r+g+b)/3
    metal=(abs(r-b)<18)&(abs(g-b)<12)&(lum>76)&(lum<248)
    metal|=(lum>=240)&(abs(r-b)<20)
    metal&=fg(a)
    val=biggest(close(metal,3))
    val=fill(close(val,3))
    val|=dil(val,2)&metal
    # Retain the open-work dark lines between the bright pieces.
    mask=np.zeros_like(X)
    val&=dil(metal,2)
    mask[64:182,int(cx)-L-92:int(cx)-L+92]=blur(dil(val,1),.58)
    return mask

def melur_width(i):
    # Expected garment edges under the hair at shoulder, chest and waist.
    if i<=8:return ([-78,-97,-99,-105],[80,104,108,114],370)
    if i<=10:return ([-65,-89,-90,-80],[89,118,120,120],415)
    if i<=18:
        right=([74,80,103,112] if i in (13,14,16) else [63,64,58,55])
        return ([-42,-68,-62,-60],right,381 if i in (17,18) else 406)
    if i<=21:return ([-19,-56,-56,-53],[93,112,111,106],471)
    if i<=29:return ([-8,-59,-50,-46],[42,65,66,69] if i not in (24,25,26,27) else [44,66,101,115],445)
    if i<=32:return ([-4,-51,-55,-46],[68,90,93,88],520)
    if i<=40:return ([-53,-78,-77,-85],[89,105,114,117],445)
    if i==41:return ([-63,-97,-107,-112],[80,91,94,95],541)
    return ([-93,-128,-124,-119],[58,84,92,104],539)

def hair_pixels(c,i,a):
    r,g,b=cv2.split(a.astype(np.int16))
    if c=='melur':return (r<149)&(g<109)&(b<94)&(r>g+6)&(g>=b-3)&(r-b<82)
    return classify_hair(c,i,r,g,b)

def width(c,i):
    return melur_width(i) if c=='melur' else fitted_width(c,i)

def shape_curve(xx,ys):
    return blur(np.interp(np.arange(H),ys,xx).astype(np.float32)[:,None],6)

def erase_hair(c,k,im,cx,dy,z,cloth,o=None):
    i=KEYS.index(k)
    if c=='serianggerik':
        # The bun lies wholly above the collar, with no trailing locks.
        # Retain the original garment under the drape.
        y=238 if i%11<8 else 260
        if i==19:y=275
        base=im.copy()
        base[(Y<y+dy)&(abs(X-cx)<175)]=BG
        return base
    left,right,stop=width(c,i)
    cut=239+dy
    if i%11>=8:cut+=26
    if c=='melur':
        ys=[254,318,390,452]
        if i%11>=8:ys=[280,344,418,490]
    else:
        cut,ys=base_y(c,i,dy,z)
    a=shape_curve(left,ys)*z+cx
    b=shape_curve(right,ys)*z+cx
    # Body guide: restrict changes to the area occupied by head and hair.
    hair=hair_pixels(c,i,im)
    ref=im if c=='nadia' and o=='laut' else ref_frame(c,k)
    refhair=hair_pixels(c,i,ref)
    if c!='melur':
        rx=centre(fg(ref),130)
        refhair=sample(np.uint8(refhair),(X-cx)/z+rx,(Y-77-dy)/z+77,0)>0
    hair=(hair&dil(refhair,13)) | (refhair&~fg(im))
    outer=(X>a-125)&(X<b+140)&(Y<stop+18)
    if c=='melur':
        r0,g0,b0=cv2.split(im.astype(np.int16))
        delta=dil(refhair,6)
        proximity=dist(~delta)<(54 if i>=41 else 24)
        solid=(r0<142)&(g0<100)&(b0<87)&(r0>=g0)&(r0-b0<69)&(g0-b0>=2)
        hair=(hair|refhair)&delta
        hair|=biggest(close(solid&proximity,2),40)
        if i in (24,25,26,27):
            # Some variants have a trailing sleeve, some have only the
            # curls here. Test for a painted cuff below the ends of the hair.
            px=int(cx)-L
            if fg(im[432:453,px+90:px+119]).sum()<112:
                b=shape_curve([47,57,53,66],ys)+cx
        if i==43: outer&=X<cx+158
        if i in (31,32):outer&=~((Y>419)&(X<cx-37))
        if i<=8:hair|=(X>cx+63)&(X<cx+87)&(Y>305)&(Y<388)&(ref[:,:,0]<80)&(ref[:,:,1]<37)
        if i in (17,18):outer&=Y<380
        if i in (39,40):outer&=X>cx-83
        if i==42:outer&=X<cx+108
    if c=='nadia':
        x=X-cx
        hair=refhair|(hair_pixels(c,i,im)&(dist(~refhair)<22))
        if i>=41:outer&=Y<524
        if i in (19,20,21):outer&=Y<391
        if i in (17,18):b=shape_curve([58,80,60,47],ys)+cx
        if i in (13,14,15,16,24,25,26,27):b=shape_curve([47,94,107,126],ys)+cx
        if i<11:outer&=abs(x)<129
        if i in (17,18,20,21,28,29,31,32):outer&=(x>-78)|(Y<311)
        if i in (39,40,42,43):outer&=x>-95
        if i in (17,18):outer&=Y<354+.23*(x+81)
        if i in (28,29):outer&=(Y<359)|(x>8)
        if i==35:a=shape_curve([-43,-91,-93,-95],ys)+cx
    if c=='sasha':
        x=X-cx
        # The green harian garment separates the curls from the torso.
        # Use it as a guide, following the hair colour on the actual body.
        r0,g0,b0=cv2.split(im.astype(np.int16))
        brown=(r0<149)&(g0<94)&(r0>g0+6)&(b0<75)&(g0>=b0)&(r0-b0<96)
        hair=refhair|(brown&(dist(~refhair)<22))
        if i in (6,7):outer&=(x>-138)|(Y<300)
        if i in (9,10):outer&=x>-137
        if i in (17,18,20,21):outer&=x>-94
        if i in (28,29,31,32):outer&=(x>-74)|(Y<340)
        if i in (39,40,42,43):outer&=x>-89
        if i<11:outer&=(Y<(337 if i<9 else 376))
        if i in (9,10):outer&=(Y<364)
    if c=='kavitha':
        zone=braid_zone(i,X-cx)
        outer&=zone|(Y<cut+19)
        hair=(refhair|hair_pixels(c,i,im))&outer
        hair&=(dist(~refhair)<20)
        if i in (17,18):hair&=Y<391
        if i in (28,29):b=shape_curve([39,61,55,50],ys)+cx
        if i in (26,27):a=shape_curve([-30,-89,-80,-51],ys)+cx
    hair=biggest(close(hair&outer,3),28)
    old=dil(hair,4)&outer
    # Curls tend to leave isolated highlights. Span short interruptions.
    old=fill(close(old,5))
    old|=(Y<cut+12)&(abs(X-cx)<160)
    old|=(Y<cut)&(X>cx-156)&(X<cx+165)
    if c=='nadia':
        # The low-contrast hair tips in some webp files are pure black.
        # Complete the two locks under the leading edge of the veil.
        x=X-cx
        if i<33:
            old|=(Y<cut+49)&(abs(x)<80)
            if o=='laut':
                # This group has sweeping locks outside the shoulder and a
                # shorter neck. The teal fabric makes a clean local guide.
                if i<11:
                    a=shape_curve([-118,-126,-115,-109],ys)+cx
                    b=shape_curve([123,134,131,122],ys)+cx
                    sweep=(x>72)&(x<162)&(Y<379)
                    if i<9:sweep|=(x<-85)&(x>-148)&(Y<330)
                    tail=(im[:,:,0].astype(np.int16)>im[:,:,1].astype(np.int16)+2)&(im[:,:,0]<135)
                    old|=dil(sweep&tail,3)
                    if i>=8:old|=(abs(x)<125)&(Y<322)
                    if i<=7:
                        old&=~((~tail)&(im[:,:,1]>im[:,:,0])&(Y>270))
                if 11<=i<=21:
                    a=shape_curve([-108,-110,-95,-79],ys)+cx
                    b=shape_curve([85,107,111,120],ys)+cx
                    if i>=19:b+=16
                if 22<=i<=32:
                    a=shape_curve([-75,-91,-78,-69],ys)+cx
                    if i in (28,29):a-=15
                    b=shape_curve([85,103,112,118],ys)+cx
                    if i>=30:b+=22
                if 11<=i<=32:old|=(Y<307)&(x>-85)&(x<89)
            if i in (22,23) and o!='laut':b=shape_curve([65,91,84,84],ys)+cx
            if i<11:
                # Do not square off the shoulder with an arbitrary patch.
                # Keep the sleeve up to the boundary of the dark lock.
                old|=(abs(x)<72)&(Y<331)
                if o!='laut':old&=(Y<300)|(x>-77)&(x<76)
                if o=='laut' and i<=7:
                    b=shape_curve([84,99,106,117],ys)+cx
            if i in (11,12,13,14,15,16,19,20,21):
                old|=(x>-87)&(x<35)&(Y<(331 if i<19 else 361))
                if i>=19 and o!='laut':old|=(x>77)&(x<168)&(Y<365)
                if o=='laut':
                    old|=(x>81)&(x<145)&(Y<292)
            if i in (22,23,24,25,26,27,28,29):old|=(x>-70)&(x<28)&(Y<339)
            if i in (30,31,32):old|=(x>-52)&(x<43)&(Y<385)
        if i>=33:old|=(Y<307)&(x>-64)&(x<85)
        if o=='laut' and i in (37,38):
            b=shape_curve([96,124,128,133],ys)+cx
        if i in (42,43):
            old|=(x>0)&(x<144)&(Y<449)
            old|=(x>38)&(x<155)&(Y<497)
            b=shape_curve([86,141,148,151],ys)+cx
    if c=='kavitha':
        x=X-cx
        # The gold tie and the tapered, nearly black brush at the end
        # of the plait escape a midtone-only hair matte.
        if i in (17,18,28,29):
            if i in (17,18):
                old|=(x>-54)&(x<1)&(Y>333)&(Y<374+.20*x)
                if i==18:old|=(x>-58)&(x<-17)&(Y>421+.27*(x+42))&(Y<475)
            else:
                old|=(x>-68)&(x<-16)&(Y>310)&(Y<390+.4*(x+45))
                if i==28:old|=(x>-64)&(x<-29)&(Y>456+.4*(x+47))&(Y<494)
                old|=(x>53)&(x<116)&(Y<409)
        elif i not in (13,14,35):
            brush=braid_zone(i,x)&(dist(~refhair)<14)&(Y>250)
            brushed=biggest(close(brush,5),450)
            old|=brushed&dil(hair,12)
        if 41<=i:
            old|=(x>55)&(x<155)&(Y<452)
            b=shape_curve([104,136,153,158],ys)+cx
        if i in (24,25,26,27):
            b=shape_curve([70,80,91,101],ys)+cx
            if i==25:b=shape_curve([54,53,52,54],ys)+cx
            a=shape_curve([-44,-80,-67,-58],ys)+cx
        if i in (30,31,32):
            b=shape_curve([82,102,106,107],ys)+cx
            a=shape_curve([-21,-56,-53,-36],ys)+cx
        if i in (17,18):
            end=(396+.10*(x+50) if i==17 else 401+.046*(x+44))
            old|=(x>-60)&(x<10)&(Y>303)&(Y<end)
            old&=~((Y>=end)&(Y<435+.17*(x+60))&(x<24))
            if i==18:
                old|=(x>-56)&(x<0)&(Y>=437+.22*(x+58))&(Y<480)
        if i in (28,29):
            end=391+.29*(x+68)
            old|=(x>-67)&(x<-3)&(Y>290)&(Y<end)
            old&=~((Y>=end)&(Y<436+.41*(x+68))&(x<20))
            if i==28:old|=(x>-62)&(x<-24)&(Y>438+.41*(x+68))&(Y<492)
            else:old&=~((Y>=end)&(x<20))
        if i<11:
            old|=(x>23)&(x<79)&(Y>245)&(Y<(456 if i!=10 else 482))
        if i in (11,12,15,16,19,20,21,22,23,24,25,26,27,30,31,32):
            brush={11:-12,12:-19,15:-18,16:-6,19:17,20:16,21:17,22:-52,23:-59,
                   24:-27,25:-40,26:-63,27:-67,30:-13,31:-6,32:-4}[i]
            end=460 if i<19 else (497 if i<=21 else 468 if i<26 else 425 if i<=27 else 498)
            old|=(abs(x-brush)<25)&(Y>320)&(Y<end)
        if i in (26,27):old&=~((x<-44)&(Y>436+.76*(x+57)))
        if i==24:old&=~((x<-56)&(Y>375))
        if i in (11,12,15,16,19,20,21):
            old&=~((x>49)&(Y>305)&(i!=16))
            if i==16:
                old|=(x>-50)&(x<17)&(Y<466)
                b=shape_curve([59,72,80,94],ys)+cx
        if i in (22,23,25):
            a=shape_curve([-26,-83,-71,-79] if i<24 else [-34,-67,-61,-61],ys)+cx
            old|=(x>-125)&(x<-28)&(Y>268)&(Y<466)&((Y<371)|(X>a-8))
            if i==25:b=shape_curve([55,67,62,62],ys)+cx
        if i==27:
            b=shape_curve([51,58,60,58],ys)+cx
            a=shape_curve([-35,-79,-72,-69],ys)+cx
            old|=((x>-102)&(x<-31)&(Y<455))|((x>52)&(x<128)&(Y<430))
        if i>40:
            old|=(x>84)&(x<169)&(Y>=355)&(Y<502)
            # The right contour is the outside of the far sleeve.
            rows=np.where(fg(im)&(x>60)&(x<195),X,0).max(1)
            b=np.maximum(blur(rows.astype(np.float32)[:,None],5),cx+123)
        if i in (30,31,32):
            old&=~((x<-24)&(Y>465))
            old|=(x>-80)&(x<51)&(Y>247)&(Y<340)
            a=np.minimum(a,cx-47)
        if i in (28,29):
            a=shape_curve([-22,-78,-76,-71],ys)+cx
            old&=~((x<-57)&(Y>424))
        if i in (17,18):
            old|=(x>-54)&(x<-16)&(Y>431+.25*(x+49))&(Y<469)&(i==18)
        if i in (24,26):old&=~((Y>392)&(x<-62))
    if c=='sasha':
        old|=(Y<cut+24)&(abs(X-cx)<112)
        if i in (9,10):
            old|=(Y<385)&(x>-130)&(x<-49)
            old&=~((Y>337)&(x<(-118 if i==9 else -104)+.56*(Y-337)))
            hand=(r0>187)&(r0-g0>45)&(g0-b0>23)&(x<-96)&(Y>273)
            old&=~dil(biggest(hand,120),4)
        if i in (6,7):
            old|=(x>-136)&(x<-64)&(Y<(347 if i==7 else 337))
            hand=(r0>178)&(r0-g0>38)&(g0-b0>14)&(x<-104)&(Y>253)
            old&=~(dil(biggest(hand,90),4)|((x<-102+.39*(Y-321))&(Y>321)))
        if i in (31,32):old|=(x>-117)&(x<-51)&(Y<352)
        if i in (19,20,21):old&=~((x<-75)&(Y>336))
        if i in (22,23,28,29):b=shape_curve([35,47,48,55],ys)+cx
        if i in (24,25,26,27):old&=~((x<-43)&(Y>334))
        if i in (33,34,35):
            a=shape_curve([-36,-78,-87,-91],[255,307,352,386])+cx
            old|=(Y<325)&(x<-38)&(x>-113)
    # Hands in front of the hair must remain visible.
    r,g,bch=cv2.split(im.astype(np.int16))
    skin=(r>155)&(r-g>24)&(g-bch>10)&(Y>cut+27)
    if 'talk' in k and c not in ('melur','kavitha','sasha'):
        old&=~(dil(biggest(skin,100),2)&((X<a+10)|(X>b-10)))
    if c=='melur':
        if i in (19,20,21):old&=~((Y>430)&(X<cx-31))
        if i in (17,18):
            old&=~((Y>352)&(X<cx-83))
            hand=(r>167)&(r-g>20)&(g-bch>8)&(X<cx-80)&(Y>290)&(Y<380)
            old&=~dil(biggest(hand,45),4)
        if i in (9,10,20,21,31,32):old&=~((Y>302)&(X<cx-104))
        if i in (6,7):
            hand=(r>163)&(r-g>23)&(g-bch>8)&(X<cx-97)&(Y>312)&(Y<392)
            old&=~(dil(biggest(hand,45),4)|((X<cx-101)&(Y>=359)))
        if i==31:old&=~((Y>=407)&(X<cx-65))
        if i in (28,29):old&=~((Y>315)&(X<cx-61))
        if i==43:
            a=np.minimum(a,cx-112)
            b=np.maximum(b,cx+119)
    if c=='kavitha' and i in (30,31,32):
        a=shape_curve([-21,-39,-56,-32,-37],[264,330,409,453,495])+cx
        b=shape_curve([86,103,105,104,123],[264,330,409,458,491])+cx
        old&=~((X<cx-36)&(Y>404))
    w=1-.67*ramp(Y,cut+52,cut-20)
    if c=='nadia' and o=='laut':
        w=1-.45*ramp(Y,cut+36,cut-28)
    a=cx+(a-cx)*w
    b=cx+(b-cx)*w
    torso=(X>=a)&(X<=b)&(Y>=cut-6)
    # Sample only from painted textile, excluding background, skin and hair.
    painted=foreground_exact(im) if c=='nadia' else fg(im)
    valid=painted&~old&~hair&torso&~(skin&((X<a+10)|(X>b-10)))
    hole=old&torso
    near=nearest(im,erode(valid,2),hole)
    out=im.copy()
    # Small holes: fast marching on the original textile. Large holes:
    # carry the nearest fold into the repair, then soften its interior.
    if hole.any():
        val=blur(near,3)
        patch=mix(near,val,ramp(dist(hole),.2,7))
        if c=='melur' and i>=41:
            strip=sample(im,cx+(X-cx)*.63,569+(Y-496)*.18)
            patch=mix(patch,strip,ramp(dist(hole),2,23))
        if c=='sasha' and i in (6,7):
            shoulder=sample(im,cx-80+.72*(X-cx+84),Y+55)
            patch=mix(patch,shoulder,ramp(cx-X,56,70)*ramp(dist(hole),1,6))
        if c=='kavitha':
            # Diffuse missing folds from the surrounding garment inside
            # the braid outline. Only use interior donors for this pass.
            small=hole&(Y>292)&(Y<518)&(X>cx-101)&(X<cx+91)
            sl=np.s_[251:539,cx-L-133:cx-L+154]
            bg=~fg(im[sl])
            holes=small[sl]
            src=im[sl].copy()
            src[bg]=patch[sl][bg]
            fix=cv2.inpaint(src,np.uint8(holes),4,cv2.INPAINT_NS)
            patch[sl]=mix(patch[sl],fix,ramp(dist(~bg),12,30)*ramp(dist(holes),1,8))
            x=X-cx
            # Restore directional detail with clean cloth on the same body.
            if i<9:
                mirror=sample(im,cx-x*.87,Y)
                patch=mix(patch,mirror,ramp(dist(hole),1,9)*ramp(Y,292,327))
            if i in (11,12,15,16,19,20,21):
                textile=sample(im,cx+45+.20*x,Y)
                patch=mix(patch,textile,ramp(Y,341,395)*ramp(dist(hole),0,9))
            if i in (17,18,28,29):
                textile=sample(im,cx+9+.31*(x+40),350+.52*(Y-350))
                patch=mix(patch,textile,ramp(Y,308,333)*ramp(Y,418,386)*ramp(dist(hole),0,3))
                if i in (18,28):
                    textile=sample(im,cx-6+.4*(x+30),495+.4*(Y-464))
                    patch=mix(patch,textile,ramp(Y,423,441)*ramp(dist(hole),0,5))
            if i in (22,23,24,25,26,27,30,31,32):
                textile=sample(im,cx+20+.36*(x+35),Y)
                patch=mix(patch,textile,ramp(Y,293,343)*ramp(dist(hole),.5,7)*ramp(x,22,-21))
            if i in (22,23,25,27):
                textile=sample(im,cx+21+.21*(x+60),Y)
                patch=mix(patch,textile,ramp(x,-21,-38)*ramp(Y,268,319))
            if i in (30,31,32):
                textile=sample(im,cx+42+.11*(x+40),Y+19)
                patch=mix(patch,textile,ramp(Y,360,321))
            if i>=41:
                textile=sample(im,cx+62+.56*(x-136),Y)
                patch=mix(patch,textile,ramp(dist(hole),0,7))
            if i in (24,26):
                textile=sample(im,cx+73+.53*(x-86),437+.3*(Y-389))
                patch=mix(patch,textile,ramp(x,53,74)*ramp(dist(hole),0,6))
        edge=np.minimum(X-a,b-X)
        patch=mix(patch,patch*.25,ramp(edge,3,0))
        out=mix(im,patch,blur(hole,.7))
    out[old&~torso]=BG
    out[(Y<cut-6)&(X>cx-154)&(X<cx+160)]=BG
    return out

def add_scarf(c,k,o,im):
    cx,dy,z=head_frame(c,k,im,o)
    tex,m,sx=fabric(c,k)
    trans=scarf_matrix(c,k,cx,dy,z,sx)
    if c in ('melur','serianggerik'):
        lum=cv2.cvtColor(tex,cv2.COLOR_RGB2GRAY).astype(np.float32)
        tone=np.float32(PALETTE[o])
        tex=u8((lum/220.)[...,None]*tone)
    if c in ('kavitha','sasha','nadia'):m,tex=lengthen(c,KEYS.index(k),m,tex,sx)
    if c=='serianggerik':
        i=KEYS.index(k)
        x=sx+(X-sx)*(1-.025*ramp(Y,154,276))
        y=Y-.07*np.maximum(0,Y-207)
        if i in (17,18,28,29):y+=.37*np.maximum(0,Y-270)
        if i in (8,9,10,19,20,21,30,31,32):
            # The loose end stops before the seated hands and forearms.
            y+=(1.55 if i in (31,32) else .73)*np.maximum(0,Y-287)
        if i>=33:x+=ramp(Y,182,341)*10
        if i==15:y-=24*ramp(Y,174,290)*ramp(X-sx,48,-12)
        m=sample(np.float32(m),x,y,0)
        tex=sample(tex,x,y)
    if c=='melur' and KEYS.index(k) in (42,43):
        trans[:,0]*=-1
        trans[:,2]-=2*sx*trans[:,0]
    if c=='melur' and k[0]=='3':
        # Extend the lower drape toward the bottom of the original tresses.
        i=KEYS.index(k)
        y=Y-ramp(Y,164,450)*(97 if i<41 else (165 if i==43 else 62))
        x=X+(13 if i<41 else (29 if i==41 else -22))*ramp(Y,219,365)
        if i>=41:
            t=ramp(Y,181,424)
            x=sx+(X-sx)*(1-.26*t)+(33 if i==41 else (19 if i==43 else 13))*t
        if i==43:y=Y-.59*np.maximum(0,Y-154)
        m=sample(np.float32(m),x,y,0)
        tex=sample(tex,x,y)
    if c in ('melur','serianggerik') and KEYS.index(k) in (13,14,16):
        # Cover the V neck where the movement of the shoulders differs.
        y=Y-44*ramp(Y,169,299)*ramp(X-sx,47,-18)
        tex=sample(tex,X,y)
        m=sample(np.float32(m),X,y,0)
    veil,alpha=warp_layer(tex,blur(m,.77),trans)
    face=face_cut(c,k,im,cx,dy,z,o)
    base=erase_hair(c,k,im,cx,dy,z,alpha,o)
    if c=='nadia' and o in ('kuning','pink'):
        # The two soft-focus gowns have longer hair than the denim guide.
        # The loose ends are silhouetted against the background between
        # the sleeve and waist, and just outside the upper arm.
        i=KEYS.index(k)
        x=X-cx
        r,g,b=cv2.split(base.astype(np.int16))
        brown=(r<142)&(g<103)&(b<81)&(r>=g-4)
        space=np.zeros_like(brown)
        if i<=7:
            space|=(abs(x)>86)&(abs(x)<139)&(Y<360)
            space|=(abs(x)>57)&(abs(x)<78)&(Y>355)&(Y<405)
            if i in (6,7):space&=(x>-129)&((Y<346)|(x>-110))
            if o=='kuning' and i==4:space|=(x>88)&(x<148)&(Y<383)
        elif i<=16:
            space|=(x>21)&(x<77)&(Y>347)&(Y<425)
            space|=(x>82)&(x<149)&(Y<383)
        elif i==19:
            space|=(x>94)&(x<162)&(Y<450)
        cut=biggest(close(space&brown,2),6)
        if cut.any():
            expanded=dil(cut,6)
            pale=(r>154)&(r-g>21)&(b>72)
            clear=(dil(cut,2)|(expanded&~pale))
            # Cover high-key antialiasing left around the soft outlines.
            clear=blur(close(clear,5),2.2)>.34
            base=mix(base,BG,blur(clear,.84))
        if i<=7:
            # Fit a smooth top seam under the veil, continuing the cloth
            # from each sleeve. This is separate from the raised wrist.
            dx=abs(x)
            band=(dx>54)&(dx<143)&(Y>245)&(Y<386)
            if i in (6,7):band&=~((x<-124)&(Y>340))
            r,g,b=cv2.split(base.astype(np.int16))
            edge=shape_curve([84,99,107,114,119],[253,296,323,355,381])*z
            edge=edge-ramp(-x,0,79)*ramp(Y,278,350)*(8 if i<6 else 14)
            valid=band&(r>146)&(g>92)&(r-g>19)&(b>75)
            valid&=(dx>70)&(dx<edge-2)
            inside=(dx<edge)&(dx>56)&band
            patch=nearest(base,erode(valid,2),inside)
            cloth=mix(patch,blur(patch,1.85),blur(~valid,1))
            cloth=mix(cloth,cloth*.68,ramp(edge-dx,3,0))
            sleeve=mix(np.full_like(im,BG),cloth,blur(inside,1.1))
            base=mix(base,sleeve,blur(band,1.2)*ramp(Y,373,351)*ramp(dx,56,71))
        if 11<=i<=16:
            # Round the negative space where an end of the hair hung
            # behind the arm rather than leave a serrated edge.
            region=(x>19)&(x<77)&(Y>320)&(Y<438)
            gap=(~foreground_exact(base))&region
            rounded=blur(gap,4.1)>.44
            r,g,b=cv2.split(base.astype(np.int16))
            valid=region&(r>142)&(r-g>18)&(b>71)
            patch=nearest(base,erode(valid,1),dil(gap,3))
            base=mix(base,patch,blur(dil(gap,2)&~erode(rounded,3),1))
            base=mix(base,BG,blur(rounded,1.1))
        if i in (8,9,10):
            # The seated lock on the far side lies outside the usual braid.
            r,g,b=cv2.split(im.astype(np.int16))
            reg=(x<-47)&(x>-139)&(Y>247)&(Y<387)
            use=reg&(r>165)&(g>95)&(r-g>19)&(b>89)
            fore=reg&(x>shape_curve([-93,-103,-109,-116],[260,315,345,370]))
            pat=nearest(im,erode(use,1),reg)
            pat=mix(pat,blur(pat,3),blur(~use,2.1))
            pat=mix(np.full_like(im,BG),pat,blur(fore,1.2))
            base=mix(base,pat,blur(reg,1)*ramp(Y,365,351))
            sleeve=(x>78)&(x<161)&(Y>301)&(Y<400)
            textile=sleeve&(r>151)&(g>92)&(b>73)&(r-g>18)
            base=mix(base,im,blur(dil(textile,2),1.1))
        if i==22:base[(x<-74)&(Y<331)]=BG
    if c=='nadia' and o in ('h_flanel','k_kedai','pink','t_mawar','ke_sweater','h_kardigan','kuning'):
        # Warm sleeve colours overlap the hair classifier. Keep the original
        # painted seam on the outside of the arm in the rear walk cycle.
        i=KEYS.index(k)
        x=X-cx
        if i in (33,34,35,36,37,38):
            r,g,b=cv2.split(im.astype(np.int16))
            arm=(Y>285)&(Y<480)&(x>62)&(x<164)
            colour=((r>131)&(g<204)&(b>49))|((r-g>72)&(r>116))
            core=biggest(arm&colour,45)
            use=(dil(core,5)&arm&~((r>g+11)&(g<65)&(r<90)&(b<64)))|core
            base=mix(base,im,blur(use,.75))
    if c=='nadia' and o=='laut':
        i=KEYS.index(k)
        x=X-cx
        # Trim only the extended shoulder, keeping the original sleeve
        # and the arm that rises in the foreground.
        if 11<=i<=32:
            left=shape_curve([-21,-39,-82,-121],[209,254,302,336])
            if i>=22:left=shape_curve([-20,-40,-68,-107],[222,275,308,345])
            if i in (19,20,21):left=shape_curve([-17,-41,-73,-121],[233,281,323,373])
            if i>=30:left=shape_curve([-19,-36,-54,-115],[240,298,345,387])
            strip=(x<left)&(x>-118)&(Y<376)
            if i in (28,29):strip&=Y<324
            base=mix(base,BG,blur(strip,.76))
        if i in (9,10):
            left=shape_curve([-74,-94,-111,-120],[194,253,286,328])
            base[(x<left)&(x>-128)&(Y<329)]=BG
        if i in (37,38):
            base=mix(base,BG,blur((x>shape_curve([94,109,141,167],[240,282,312,346]))&(Y<354),.72))
        if i in (9,10):
            base=mix(base,BG,blur((x<shape_curve([-90,-101,-126],[273,308,354]))&(x>-127)&(Y<351),.78))
    if c=='nadia' and KEYS.index(k) in (19,20,21):
        limit=shape_curve([109,122,127,158],[297,353,396,456])
        base=mix(base,BG,blur((X>cx+limit)&(X<cx+176)&(Y<431),.8))
    # One-pixel dark seam on the fabric side of the opening and outer edge.
    area=alpha>.4
    if face.any():
        hf=face>.45
        area|=dil(hf,5)
        if k[0] in '12':
            rows=np.flatnonzero(hf.any(1))
            left=np.argmax(hf[rows],1)+L
            limit=np.interp(np.arange(H),rows,left)[:,None]-3.5
            above=np.maximum(0,rows[0]+5-Y)
            below=np.maximum(0,Y-rows[-1]+4)
            limit=limit-np.minimum(15,above*.49)-np.minimum(24,below*.42)-np.maximum(0,below-53)*.9
            if c=='serianggerik':
                limit+=1.5
            if c=='kavitha':
                limit=np.maximum(limit,np.interp(np.arange(H),rows,left)[:,None]-2.1-
                                 np.minimum(9,above*.36)+np.minimum(12,below*.64)-
                                 np.maximum(0,below-10)*.89)
            if c=='kavitha' and 30<=KEYS.index(k)<=32:
                limit=np.maximum(limit,cx-65+np.minimum(26,below*1.7)-np.maximum(0,below-29)*.43-(np.maximum(0,rows[-1]-Y)*2))
            limit=blur(limit.astype(np.float32),3)
            area&=X>=limit
    if c in ('melur','serianggerik') and KEYS.index(k) in (13,14,16):
        # Continue across the upper chest to prevent a notch behind the tip.
        x=cx-41-22*ramp(Y,223,319)
        area|=(X>x)&(X<cx+19)&(Y>217)&(Y<303-.35*(X-cx))
        area=blur(close(area,14),5)>.46
    if c=='nadia':
        i=KEYS.index(k)
        x=X-cx
        if i<11:
            # Align the front folds over the two locks and the V neckline.
            t=ramp(Y,194+dy,289+dy)
            area|=(abs(x)<(57+42*t)*z)&(Y>168+dy)&(Y<308+dy)
            if o=='laut':
                area|=(abs(x)<shape_curve([74,103,116,94],[166,219,259,324]))&(Y>169)&(Y<301)
                if i==8:area|=(x>-115)&(x<86)&(Y>245)&(Y<315)
            if o!='laut':
                span=shape_curve([69,98,97,83,74,59],[210,278,303,328,354,376])
                area|=(abs(x)<span*z)&(Y>203)&(Y<370)
            area=blur(close(area,11),5)>.49
        if 11<=i<=32:
            # Close the wedge between the original face and the front fold.
            # In profile the jaw projects beyond the front of the neck.
            d=rows[-1]
            j=int(np.min(left[rows>d-9]))
            l=min(j+7,cx-38)
            # The shoulder on these bodies sits farther forward than the
            # matching source's shoulder, particularly in the walking keys.
            fw=98 if i<22 else 79
            if i in (17,18):fw=80
            if i in (11,12,13,14,15,16):fw=89
            if i in (19,20,21):fw=91
            if i>=30:fw=71
            front=shape_curve([j+7,l,cx-fw+9,cx-fw,cx-fw+6,cx-fw+22],
                              [d-9,d+6,d+45,d+71,d+104,d+128])
            field=(X>front)&(x<23)&(Y>d-6)&(Y<d+123-.44*np.maximum(x+fw-16,0))
            area|=field
            area&=(Y<d+3)|(X>=front-6-np.maximum(0,Y-d-80))
            if i in (22,23):
                area|=(x>40)&(x<shape_curve([73,120,118,91],[193,287,342,407]))&(Y>210)&(Y<363)
            if i in (19,20,21,30,31,32):
                right=shape_curve([84,116,146,131,91],[190,240,318,359,403])
                area|=(x>42)&(x<right)&(Y>210)&(Y<347+.29*(x-44))
            if o=='laut' and i in (11,12,13,14,15,16,17,18,19,20,21):
                area|=(x>34)&(x<shape_curve([70,108,127,107],[153,227,282,341]))&(Y>180)&(Y<312)
            if o=='laut' and i in (22,23,28,29):
                area|=(x>73)&(x<shape_curve([86,129,141,110],[204,280,337,390]))&(Y>212)&(Y<377)
            area=blur(close(area,19),7)>.47
        if i>=33:
            side=shape_curve([61,86,121,101,76],[161,224,296,342,404])
            if i==35:
                area|=(Y>180)&(Y<353)&(x>-side)&(x<62)
            elif i<41:
                area|=(Y>180)&(Y<363)&(x>-57)&(x<side)
            else:
                area|=(Y>182)&(Y<337)&(x>-65)&(x<114)
            area=blur(close(area,13),5)>.48
    area=biggest(blur(close(area,6),2.25)>.47)
    extra=area&(alpha<.2)
    if extra.any():
        veil=nearest(veil,alpha>.8,dil(extra,2))
        if c=='nadia':
            veil=nearest(veil,alpha>.83,dil(extra,13))
            veil=mix(veil,blur(veil,5),ramp(dist(alpha<.81),1,9))
    alpha=blur(area,.72)
    edge=ramp(dist(area),3.45,.63)
    edge=np.maximum(edge,ramp(dist(face<.5),2.7,.6))
    veil=mix(veil,veil*.23,clip(edge))
    out=mix(base,veil,alpha)
    out=mix(out,im,face)
    if c=='melur':out=mix(out,im,tiara(im,k,cx))
    if c=='melur':
        i=KEYS.index(k)
        if i in (17,18,28,29):
            left=-65 if i<19 else -96
            hand=((X<cx+11)&(X>cx+left-4)&(Y>383)&(Y<435)) if i<19 else ((X<cx-65)&(Y>320)&(Y<420))
            hand&=fg(im)
            out=mix(out,im,blur(hand,.77))
    if c=='kavitha' and KEYS.index(k) in (17,18,28,29):
        i=KEYS.index(k)
        x=X-cx
        if i<19:
            y=(396+.10*(x+50) if i==17 else 401+.046*(x+44))
            wrist=(Y>=y+1)&(Y<424+.28*(x+60))&(x>-77)&(x<42)
        else:
            y=391+.29*(x+68)
            wrist=(Y>=y+1)&(Y<432+.41*(x+68))&(x>-78)&(x<34)
        out=mix(out,im,blur(wrist&fg(im),.95))
    if c=='nadia':
        # These two actions have the arm in front of the chest on the
        # Koleksi body, whereas the laut arm reaches out to the left.
        if o!='laut' and i in (17,18,28,29):
            top={17:343,18:343,28:393,29:381}[i]
            slope=.47 if i<19 else .30
            y0=top+slope*(x+78)
            wrist=(Y>=y0)&(Y<=y0+60)&(x>-123)&(x<31)
            wrist|=(x<-77)&(x>-165)&(Y>top-30)&(Y<top+36)
            out=mix(out,im,blur(wrist&foreground_exact(im),.78))
    if c=='sasha' and KEYS.index(k)<8:
        # A separate lock can be visible through the opening between the
        # right sleeve and the waist. Continue the negative space upwards.
        r,g,b=cv2.split(out.astype(np.int16))
        region=(X>cx+40)&(X<cx+83)&(Y>334)&(Y<419)
        dark=(r<99)&(g<62)&(b<54)&(r>=g)&(g>=b-3)
        curl=biggest(close(dark&region,3),51)
        gap=(~fg(out))&region
        spot=curl&(dist(~gap)<51)
        if spot.any():
            part=close(spot|gap,4)
            out=mix(out,BG,blur(erode(part,1),.85))
    comp=foreground_exact(out) if c=='nadia' else fg(out)
    keep=dil(fill(biggest(comp,240)),4)
    out[(~keep)&(Y<545)&(abs(X-cx)<265)]=BG
    return out

def review_scarf(c,k,o,before,out):
    im=upper(before)
    cx,dy,z=head_frame(c,k,im,o)
    face=face_cut(c,k,im,cx,dy,z,o)
    flags=[]
    inner=face>.999
    if k[0]!='3':
        if inner.sum()<1250:flags.append('small-face')
        if np.any(out[inner]!=im[inner]):flags.append('face-changed')
    return flags


# Frame-local cutlines. Template registration refines the common landmarks
# for changes between outfits, even where the landmark file has no entry.
def register(c,k,im,ref,rx):
    cx=int(centre(fg(im),130))
    if k.startswith("3"):return cx,0,1.
    x0=rx-L
    u=(-48 if k.startswith('0') else -81)
    v=45 if k.startswith('0') else 12
    patch=cv2.cvtColor(ref[114:218,x0+u:x0+v],cv2.COLOR_RGB2GRAY)
    left=cx-L+u-18
    crop=cv2.cvtColor(im[96:245,left:cx-L+v+18],cv2.COLOR_RGB2GRAY)
    best=(-1,cx,0,1.)
    for z in (1.,.97,1.03,.94,1.06,.89,1.11):
        test=cv2.resize(patch,None,fx=z,fy=z)
        score=cv2.matchTemplate(crop,test,cv2.TM_CCOEFF_NORMED)
        _,q,_,(x,y)=cv2.minMaxLoc(score)
        if q>best[0]:
            best=(q,int(round(left+x+L-u*z)),round(y+19-37*z),z)
        if q>.976:break
    if best[0]<.55:return cx,0,1.
    return best[1:]

K0=[(-47,159),(-38,140),(-20,120),(-4,114),(10,115),(25,124),(42,149),
    (45,174),(39,199),(18,216),(0,225),(-10,225),(-29,214),(-43,197)]
K1=[(-66,158),(-63,132),(-58,119),(-50,113),(-39,115),(-19,145),
    (10,168),(17,188),(11,201),(-15,218),(-42,224),(-52,218),(-59,199),(-67,188)]
K2=[(-67,142),(-61,116),(-55,103),(-45,112),(-30,142),(-7,176),
    (-11,201),(-24,216),(-50,224),(-65,222),(-66,207),(-72,198),(-82,184),(-68,166)]

def adjust(pts,x=0,y=0,z=1.):
    return [(x+a*z,77+y+(b-77)*z) for a,b in pts]

def aperture(c,i):
    if c=='nadia':
        if i<11:
            p=[(-44,177),(-25,147),(-14,130),(-4,124),(9,124),(20,131),(42,168),
               (43,190),(37,213),(26,226),(6,244),(-5,245),(-24,233),(-39,216)]
            if i in (6,7):return adjust(p,-1,2)
            if i>=8:return adjust(p,-1,2,1.04 if i!=9 else 1.075)
            return p
        if i<20:
            p=[(-64,162),(-56,139),(-43,121),(-30,115),(-21,119),(-7,144),
               (18,177),(18,197),(8,213),(-15,225),(-37,232),(-50,232),
               (-56,222),(-66,202)]
            if i==11:return adjust(p,2,1)
            if i in (17,18):return adjust(p,1,-3,.985)
            if i==19:return adjust(p,0,1,1.065)
            return adjust(p,0,4)
        if i<=21:
            return [(-66,175),(-59,133),(-45,117),(-27,117),(-9,148),(17,182),
                    (19,203),(9,222),(-17,242),(-42,253),(-57,254),(-68,235),
                    (-70,216),(-79,200)]
        if i<28:
            p=[(-59,134),(-51,119),(-42,120),(-27,144),(9,180),(9,202),
               (-17,224),(-44,235),(-59,236),(-71,214),(-74,201),(-85,189),
               (-71,172),(-62,162)]
            return adjust(p,0,3 if i in (23,26,27) else 0)
        p=[(-72,131),(-60,113),(-51,119),(-38,146),(-8,181),(-6,204),
           (-19,224),(-48,238),(-68,238),(-75,224),(-82,204),(-94,192),
           (-75,168)]
        if i==29:return p
        if i==28:return adjust(p,9,2,1.045)
        return adjust(p,8,3,1.10)
    if c=='serianggerik':
        if i<11:
            p=[(-53,170),(-39,146),(-28,125),(-10,116),(11,115),(25,124),(42,153),
               (44,183),(38,202),(21,218),(-3,232),(-16,230),(-38,211),(-46,194)]
            if i==8:return adjust(p,0,4,1.045)
            if i>8:return adjust(p,-1,4,1.105)
            return p
        if i<=16:
            return [(-57,163),(-53,139),(-40,121),(-20,117),(-6,118),(12,143),
                    (29,166),(29,186),(11,208),(-22,229),(-34,229),(-43,215),(-56,194)]
        if i==18:
            return [(-59,161),(-53,139),(-38,120),(-18,117),(-10,119),(18,151),(26,178),
                    (18,205),(-12,226),(-42,231),(-49,221),(-54,198),(-61,185)]
        if i<=18:
            return [(-54,146),(-50,131),(-38,117),(-18,112),(-9,114),(8,137),(22,161),
                    (23,178),(9,196),(-26,219),(-39,218),(-50,190),(-57,179)]
        if i==19:
            return [(-68,172),(-64,147),(-53,131),(-34,124),(-18,126),(21,173),
                    (35,197),(30,217),(-8,249),(-35,264),(-50,259),(-66,225)]
        if i<=21:
            return [(-58,163),(-56,137),(-43,122),(-26,120),(-15,125),(5,155),
                    (25,172),(26,195),(2,222),(-30,240),(-42,238),(-54,213),(-65,199)]
        if i<=29:
            p=[(-58,141),(-54,123),(-45,113),(-36,113),(-19,137),(-1,158),
               (2,186),(-7,205),(-34,221),(-48,221),(-56,199),(-69,183),(-56,165)]
            return adjust(p,3,0,1.035) if i in (26,28) else p
        return [(-64,151),(-59,129),(-50,117),(-40,115),(-28,130),(-9,156),
                (11,175),(12,200),(-2,218),(-35,243),(-48,251),(-62,244),(-67,220),
                (-78,203),(-61,184)]
    if c=='sasha':
        if i<11:
            p=[(-42,165),(-27,146),(-9,124),(0,117),(16,116),(24,123),(41,157),
               (42,184),(33,202),(17,215),(2,222),(-16,214),(-32,202),(-40,187)]
            if i==8:return adjust(p,-2,-6,1.15)
            if i in (9,10):
                return [(-53,180),(-37,148),(-25,128),(-10,120),(13,120),(24,127),
                        (49,167),(44,197),(33,222),(-4,255),(-24,246),(-48,217)]
            return p
        if i<19:
            return [(-52,163),(-40,136),(-36,120),(-25,114),(-9,114),(0,121),
                    (13,151),(30,172),(26,193),(6,212),(-18,222),(-30,218),(-48,195)]
        if i<=21:
            return [(-62,161),(-57,133),(-43,119),(-28,119),(-15,132),(7,168),
                    (22,179),(17,209),(-13,232),(-35,238),(-46,229),(-63,202),(-68,192)]
        if i<=29:
            p=[(-55,148),(-50,128),(-40,115),(-33,121),(-21,151),(-6,168),
               (8,182),(3,203),(-15,214),(-39,221),(-47,217),(-55,197),(-64,184),(-54,169)]
            return p if i<=23 else adjust(p,4,0,1.06)
        return [(-57,163),(-54,131),(-43,118),(-32,114),(-26,124),(-15,152),
                (7,175),(15,192),(13,213),(-13,231),(-48,243),(-60,234),(-63,211),(-73,198)]
    if c=='kavitha':
        if i<9:return K0
        if i<11:return adjust(K0,-2,0,1.06 if i==9 else 1.1)
        if i<17:return K1
        if i<19:return adjust(K1,-4)
        if i<22:return adjust(K1,-3,0,1.09)
        if i in (23,24,25,26,27):return adjust(K2,5,0,1.03)
        if i in (28,29):
            return [(-64,121),(-55,113),(-46,134),(-33,152),(-12,175),(-15,211),
                    (-37,226),(-61,235),(-67,229),(-70,205),(-85,187),(-70,167)]
        if i==22:return K2
        return [(-75,129),(-68,116),(-55,142),(-37,162),(0,192),(-4,226),
                (-28,247),(-59,257),(-69,253),(-77,227),(-86,217),(-90,207),(-77,189)]
    raise ValueError(c)

def scarf_fit(c,i):
    if c=='nadia':
        if i<11:return 0,74,1.13 if i<8 else 1.18
        if i<=21:return -3,74,1.13 if i<19 else 1.17
        if i<=32:return -5,74,1.11 if i<30 else 1.16
        return 1,74,1.10
    if c=='serianggerik':
        if i<=7:return 0,75,1.10
        if i<=10:return -4,75,1.13
        if i<=18:return -1,76,1.095
        if i<=21:return 5,75,1.17
        if i<=29:return 0,76,1.08
        if i<=32:return 0,75,1.15
        return 3,75,1.085
    if c=='sasha':
        if i<=10:return -1,74,1.09 if i<8 else 1.15
        if i<=18:return 1,75,1.05
        if i<=21:return -3,76,1.11
        if i<=29:return -2,75,1.06
        if i<=32:return -2,75,1.09
        return 0,75,1.11
    if c=='kavitha':
        if i<=7:return 0,74,1.065
        if i<=10:return 0,74,1.12
        if i<=18:return -4,74,1.07
        if i<=21:return -4,75,1.11
        if i<=29:return -1,74,1.075
        if i<=32:return -6,74,1.17
        return 4,74,1.1 if i<=40 else 1.09
    raise ValueError(c)

def own_cut(c,k,rgb,alpha,green,core):
    i=KEYS.index(k)
    sx=centre(alpha>.45,130)
    if c=='nadia':
        # The exposed hand splits one of the folds on the talking frame.
        # Continue the same edges across the gap using the fabric above it.
        field=core|((alpha>.45)&(Y<241))
        if i==7:
            field|=polygon([(-76,349),(44,345),(41,466),(-81,468)],sx)
        if i in (17,18,28,29):
            field=close(field,8)
        if i>=41:
            field&=Y<565-.72*abs(X-sx-85)
        return biggest(close(field,5))
    if c=='sasha':
        # Several of the lower folds are labelled blue. Infer the edge
        # from the transition between pink and cream. Sample green only.
        r,g,b=cv2.split(rgb.astype(np.int16))
        pink=(r>105)&(r-g>26)&(g-b<22)&(alpha>.42)
        pink=biggest(close(pink,5),280)
        if i<=10:
            hem=[(-123,244),(-92,254),(-57,277),(-22,284),(15,280),(82,267),(110,245)]
        elif i<=32:
            lo=38 if i%11>=8 else 0
            hem=[(-147,261+lo),(-64,279+lo),(-38,282+lo),(21,268+lo),
                 (48,278+lo),(66,295+lo),(101,367+lo),(150,386+lo)]
        else:
            lo=33 if i>=41 else 0
            hem=[(-125,262+lo),(-69,257+lo),(-44,262+lo),(-6,305+lo),
                 (39,354+lo),(63,365+lo),(75,359+lo),(106,309+lo),(145,267+lo)]
        edge=np.interp(X-sx,*zip(*hem))
        field=(alpha>.45)&(Y<edge)
        field|=pink&(Y<edge+5)
        return biggest(blur(close(field,5),4)>.43)
    if c=='kavitha':
        # Pink sleeves touch the pink shawl in this matte. Trace the painted
        # seam before extending its lower folds past the horizontal mask cut.
        if i<11:
            hem=[(-106,256),(-91,265),(-68,310),(-46,334),(-20,345),(0,344),
                 (21,329),(43,308),(71,267),(92,249),(110,248)]
            if i>=8:hem=[(x,y-6) for x,y in hem]
        elif i<33:
            hem=[(-122,306),(-84,333),(-69,338),(-53,335),(-34,318),
                 (-11,295),(16,278),(36,271),(48,271),(62,278),(86,313),
                 (109,336),(157,337)]
            if i in (19,20,21,30,31,32):
                hem=[(x+18,min(337,y+16)) for x,y in hem]
        else:
            hem=[(-110,276),(-87,262),(-69,256),(-47,257),(-28,266),
                 (-7,289),(20,322),(33,336),(50,337),(70,319),(95,275),(133,251)]
            if i>40:hem=[(x+8,min(337,y+14)) for x,y in hem]
        edge=np.interp(X-sx,*zip(*hem))
        field=(alpha>.45)&(Y<edge)
        return biggest(blur(field,2.8)>.48)
    raise ValueError(c)

def classify_hair(c,i,r,g,b):
    if c=='nadia':
        return (r<151)&(g<98)&(r>g+7)&(g>=b-2)&(r-b<108)
    if c=='sasha':
        return (r<221)&(r>g+5)&(g>b-3)&(b<144)&(g<160)&(r-b<111)
    if c=='kavitha':
        return (r<108)&(g<94)&(b<82)&(r>=g-2)&(g>=b-5)&(r-b<48)
    raise ValueError(c)

def base_y(c,i,dy,z):
    y=235+(19 if i%11>=8 else 0)+dy
    return y,[y+12,y+68,y+151,y+218]

def fitted_width(c,i):
    if c=='nadia':
        if i<11:return ([-59,-93,-91,-96],[58,97,95,94],366)
        if i<=18:return ([-26,-73,-80,-76],[55,88,92,94],381)
        if i<=21:return ([-26,-65,-67,-63],[57,99,102,106],418)
        if i<=29:return ([-16,-43,-56,-55],[53,93,100,101],389)
        if i<=32:return ([-5,-49,-56,-58],[65,103,113,111],454)
        if i<=40:return ([-56,-92,-89,-83],[53,86,90,89],395)
        return ([-49,-67,-61,-68],[86,121,124,126],477)
    if c=='sasha':
        if i<11:return ([-57,-94,-100,-109],[72,101,103,115],347 if i<9 else 390)
        if i<=18:return ([-41,-73,-64,-55],[57,78,81,82],321)
        if i<=21:return ([-32,-69,-71,-69],[83,114,114,111],369)
        if i<=29:return ([-14,-55,-48,-42],[49,66,66,69],407)
        if i<=32:return ([-2,-52,-56,-49],[79,99,96,89],442)
        if i<=40:return ([-54,-84,-89,-90],[57,88,96,98],372)
        return ([-46,-70,-83,-78],[80,117,122,126],448)
    if c=='kavitha':
        if i<11:return ([-67,-100,-103,-108],[70,98,102,115],473)
        if i<22:return ([-31,-80,-71,-75],[57,85,84,85],471)
        if i<30:return ([-15,-74,-69,-62],[50,74,79,72],478)
        if i<33:return ([-26,-64,-58,-54],[73,100,99,101],507)
        if i<41:return ([-54,-91,-86,-84],[74,105,110,103],477)
        return ([-60,-96,-104,-106],[88,121,139,154],503)
    raise ValueError(c)

def braid_zone(i,x):
    # The braid may cross the front, the back, or both. Restrict to the
    # corresponding paths so the dark outlines on raised hands are safe.
    if i<11:
        return (x>4)&(x<92)&(Y<(479 if i==10 else 450))
    if i<22:
        zone=(x>shape_curve([-31,-50,-60,-53],[242,310,375,461]))&(x<60)
        if i in (13,14):zone=x>35
        if i in (13,14,15,16):zone|=x>56
        if i in (17,18):zone&=(Y<397)&(x>-58)
        return zone&(Y<(495 if i>=19 else 465))
    if i<=29:
        zone=(x>-95)&(x<35)&(Y<456)
        if i>=24:zone|=(x>45)&(x<157)&(Y<416)
        if i in (28,29):zone&=~((Y>382)&(x<22)&(Y<448))
        return zone
    if i<=32:return ((x>-47)&(x<63)&(Y<516))|((x>60)&(Y<461))
    if i==35:return (Y<283)
    if i<=40:return (x>-1)&(x<99)&(Y<(390 if i in (36,37,38) else 471))
    return (x>11)&(x<184)&(Y<500)

def lengthen(c,i,m,tex,sx):
    # Map along the folds, keeping the crown and face coordinates fixed.
    if c=='nadia':
        t=ramp(Y,205,344)
        xx=sx+(X-sx)*(1+.045*t)-(24 if i<8 else 31)*ramp(Y,249,354)
        yy=Y+(.88 if i<8 else 1.12)*np.maximum(0,Y-262)
        if 11<=i<33:
            x=X-sx
            side=ramp(x,19,83)
            xx=X+t*(side*20-(1-side)*(8 if i<22 else 24))
            if i in (19,20,21,30,31,32):
                xx=X+t*(side*18-(1-side)*20)
            yy=Y+.76*np.maximum(0,Y-258)
            yy-=26*ramp(Y,188,290)
            if i in (11,12,13,14,15,16,19,20,21,30,31,32):
                yy+=ramp(x,43,-38)*ramp(Y,181,234)*ramp(Y,365,259)*(22 if i<17 else 41)
            if i in (17,18,28,29):yy=Y+.47*np.maximum(0,Y-241)-21*t
            if i in (22,23,28,29):xx-=24*ramp(x,44,111)*t
        if i>=33:
            xx=sx+(X-sx)*(1-.22*t)+t*(12 if i<39 else 0)
            if i==35:xx-=t*57
            if i>=41:xx=sx+(X-sx)*(1-.13*t)+t*(11 if i==41 else 31)
            yy=Y+.11*np.maximum(0,Y-268)
            if i>=41:yy=Y+.39*np.maximum(0,Y-277)
            if i==35:xx=2*sx-xx
        return sample(np.float32(m),xx,yy,0),sample(tex,xx,yy)
    if c=='sasha':
        t=ramp(Y,185,323)
        xx=sx+(X-sx)*(1-.10*t)
        if i>=33:
            xx+=t*(35 if i<36 else 6)
            yy=Y-.145*np.maximum(0,Y-217)
        else:
            yy=Y-(.31 if i<11 else .245*ramp(X-sx,104,9))*np.maximum(0,Y-199)
            if i in (9,10):
                xx+=3*t
                yy-=33*ramp(Y,206,361)
            if i in (19,20,21,30,31,32):yy=Y-.1*np.maximum(0,Y-199)
        return sample(np.float32(m),xx,yy,0),sample(tex,xx,yy)
    if c=='kavitha':
        x=X-sx
        if i<11:
            scale=.10+.29*ramp(x,-44,37)
            xx=X-19*ramp(Y,234,426)
        elif i<33:
            scale=.23+.08*ramp(x,45,-33)
            if i in (17,18,28,29):scale=.24
            xx=X+(6 if i<22 else -5)*ramp(Y,226,402)
        else:
            scale=.42
            xx=X-7*ramp(Y,230,436)
            if i>40:xx=sx+(X-sx)*(1-.22*ramp(Y,215,402))-16*ramp(Y,217,406)
        if i in (11,12,15,16,19,20,21,22,23,24,25,27,30,31,32):
            front=ramp(x,67,-14)
            ofs=(41 if i<17 else (29 if i<=21 else (-2 if i<=27 else 12)))
            xx=X-ofs*front*ramp(Y,225,465)
            scale=.22+.28*front
        yy=Y-scale*np.maximum(0,Y-217)
        return sample(np.float32(m),xx,yy,0),sample(tex,xx,yy)
    return m,tex


if __name__=='__main__':
    main()
