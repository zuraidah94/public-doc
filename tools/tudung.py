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
    t=np.float32(t)[...,None]
    return u8(a*(1-t)+b*t)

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
    out=im.copy()
    out[near==64]=BG
    return out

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
    s=fg(a)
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

if __name__=='__main__':
    main()
