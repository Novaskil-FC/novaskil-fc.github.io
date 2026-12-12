import sys
from PIL import Image
from rembg import remove, new_session
src,box,out,prev=sys.argv[1],tuple(map(int,sys.argv[2].split(','))),sys.argv[3],sys.argv[4]
im=Image.open(src).convert('RGB').crop(box)
am=len(sys.argv)>5 and sys.argv[5]=='matting'  # por defecto sin alpha matting: conserva mejor el pelo
cut=remove(im,session=new_session('isnet-general-use'),alpha_matting=am)
bb=cut.getchannel('A').point(lambda a:255 if a>40 else 0).getbbox()
cut=cut.crop(bb)
w,h=cut.size;S=max(w,h)
sq=Image.new('RGBA',(S,S),(0,0,0,0));sq.paste(cut,((S-w)//2,S-h),cut)
sq=sq.resize((360,360),Image.LANCZOS)
sq.save(out,'WEBP',quality=88,method=6)
bg=Image.new('RGBA',sq.size,(40,26,25,255));bg.alpha_composite(sq);bg.convert('RGB').save(prev)
print(bb,S)
