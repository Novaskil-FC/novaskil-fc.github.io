import sys
from PIL import Image,ImageEnhance
p=sys.argv[1]
im=Image.open(p).convert('RGBA');a=im.getchannel('A');rgb=im.convert('RGB')
rgb=rgb.point([min(255,int(255*((i/255)**1.35))) for i in range(256)]*3)
rgb=ImageEnhance.Contrast(ImageEnhance.Color(rgb).enhance(1.18)).enhance(1.08)
r,g,b=rgb.split();r=r.point(lambda v:min(255,int(v*1.04)));b=b.point(lambda v:int(v*0.95))
out=Image.merge('RGB',(r,g,b)).convert('RGBA');out.putalpha(a);out.save(p,'WEBP',quality=88,method=6)
bg=Image.new('RGBA',out.size,(40,26,25,255));bg.alpha_composite(out);bg.convert('RGB').save(sys.argv[2])
