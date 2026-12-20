from PIL import Image, ImageDraw, ImageOps
from pathlib import Path
from random import Random
import math
P=Path('public')
scenes=[
 ('frost', '#354766','#9cbed1','#d0e3eb','#677e9e','#35546e','#647e91','#e0f2fb',0),
 ('aqueduct','#573a46','#d88b54','#d2a377','#a16c59','#583d45','#956b52','#f2ca84',1),
 ('mire','#172f34','#708f4b','#a3ad65','#47684e','#224448','#516147','#c9ed6f',2),
 ('observatory','#231c42','#766392','#c9abd2','#635785','#3e365c','#615876','#e8d4ff',3),
 ('veil','#0f273b','#367c87','#93dfc3','#485883','#1e3d55','#475073','#7cedd8',4)]
for name,sky,horizon,sun,mountain,far,ground,light,mode in scenes:
 r=Random(4440+mode); w,h=360,140; im=Image.new('RGB',(w,h)); d=ImageDraw.Draw(im)
 color=lambda h: tuple(int(h[i:i+2],16) for i in (1,3,5))
 mix=lambda a,b,t: tuple(int(x+(y-x)*t) for x,y in zip(color(a),color(b)))
 for y in range(97):
  a=y//3*3
  d.line((0,y,w,y),fill=mix(sky,horizon,(a/97)**1.1))
 orb=(268,25,9+mode)
 x,y,n=orb; d.ellipse((x-n,y-n,x+n,y+n),fill=sun)
 if mode>=3:
  for i in range(110):
   x,y=r.randrange(w),r.randrange(73); d.point((x,y),fill=r.choice([sun,light,far]))
 for j in range(22):
  x=j*21-10; peak=r.randrange(32,75); flank=x+r.randrange(8,21)
  d.polygon([(x-25,97),(flank,peak),(x+41,97)],fill=mountain)
  if mode==0:d.polygon([(flank-9,peak+10),(flank,peak),(flank+10,peak+13),(flank+2,peak+9)],fill=sun)
 for j in range(30):
  x=j*13; y=80+r.randrange(-8,7)
  d.line((x,y,x+16,y),fill=horizon)
 if mode==0 or mode==2:
  for i in range(28):
   x=r.randrange(w); y=r.randrange(80,95); a=r.randrange(13,36) if x<100 or x>280 else r.randrange(9,21)
   d.rectangle((x-1,y-a,x+1,y+3),fill=far)
   for dy in range(3,a,5):
    v=dy//4
    d.polygon([(x,y-a+dy-5),(x-v,y-a+dy+3),(x+v,y-a+dy+3)],fill=far)
    if mode==0:d.line((x-v,y-a+dy+3,x,y-a+dy),fill=light)
   if mode==2:
    for b in range(3):d.point((x+r.randrange(-10,11),y-r.randrange(0,26)),fill=light)
 elif mode==1:
  for x in [-16,17,53,89,125,161,197,233,269,305,341]:
   y=44+(9 if 125<=x<=197 else 0)
   if x==161:continue
   d.rectangle((x,y,x+7,96),fill=far); d.line((x+1,y+4,x+1,91),fill=sun,width=2)
   d.arc((x,y-14,x+41,y+22),180,360,fill=far,width=5);d.arc((x+2,y-14,x+39,y+21),187,352,fill=sun,width=1)
   for v in range(y+7,91,5):d.line((x+2,v,x+6,v),fill=mountain)
 elif mode==3:
  for x,hh in [(12,55),(40,39),(68,46),(289,42),(320,57),(346,32)]:
   y=95-hh; d.polygon([(x-8,y),(x+8,y),(x+11,y+7),(x+11,98),(x-11,98),(x-11,y+7)],fill=far)
   d.rectangle((x-2,y+14,x+1,y+21),fill=light);d.line((x+5,y+9,x+5,94),fill=mountain)
  d.arc((120,14,241,97),190,343,fill=mountain,width=3)
  d.arc((120,14,241,97),188,347,fill=light,width=1)
 elif mode==4:
  for x,y,n in [(10,44,18),(53,56,13),(89,51,10),(260,53,22),(309,54,14),(348,34,19)]:
   d.polygon([(x,y),(x+n,y+19),(x+n//2,98),(x-n,98),(x-n//2,y+18)],fill=far)
   d.polygon([(x,y),(x+n,y+19),(x+1,y+58),(x-n//2,y+18)],fill=mountain)
   d.line((x,y,x+1,y+47),fill=light,width=2)
 for y in range(96,h):
  d.line((0,y,w,y),fill=mix(ground,far,min(.61,((y-96)//4)*.055)))
 for i in range(400):
  x=r.randrange(w);y=r.randrange(94,h);v=r.choice([ground,far,mountain,light] if i<68 else [ground,far,mountain])
  d.rectangle((x,y,x+r.randrange(1,7),y+(i%4==0)),fill=v)
 for y in [104,117,132]:
  for x in range(-5,w,31 if mode in [1,3,4] else 45):
   x+=r.randrange(-6,7)
   d.line((x,y,x+20+r.randrange(0,12),y-1),fill=far)
 im.resize((1080,420),Image.Resampling.NEAREST).save(P/(name+'.webp'),lossless=True,method=4)
for name,base,a,b in [
 ('frostwolf','wolf','#101833','#c4f3ff'),('relicguard','knight','#291d29','#f2bd79'),
 ('bogbeast','bear','#112821','#b7dc61'),('starwarden','knight','#211739','#d9b9fa'),
 ('veilwyrm','dragon','#0b253b','#49f1ce')]:
 im=Image.open(P/(base+'.webp')).convert('RGBA')
 g=ImageOps.colorize(ImageOps.grayscale(im),a,b)
 g=Image.blend(im.convert('RGB'),g,.77);g.putalpha(im.getchannel('A'))
 g.save(P/(name+'.webp'),lossless=True,method=4)
