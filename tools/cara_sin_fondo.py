"""Recorta la cara de un jugador sin fondo para la web.

Uso: python tools/cara_sin_fondo.py FOTO x0,y0,x1,y1 caras/JUGADOR.webp vista_previa.png [contexto] [matting]

- x0,y0,x1,y1: recuadro de la cara (del pelo a la barbilla/cuello, sin camiseta).
- contexto: "ctx" quita el fondo mirando la foto entera y luego recorta la cara
  (va mejor cuando el pelo se parece al fondo, p. ej. pelo blanco y pared clara).
- matting: "matting" activa el alpha matting (por defecto no: borraba el pelo gris).
"""
import sys
from PIL import Image
from rembg import remove, new_session

src, box, out, prev = sys.argv[1], tuple(map(int, sys.argv[2].split(','))), sys.argv[3], sys.argv[4]
flags = sys.argv[5:]
am = 'matting' in flags
im = Image.open(src).convert('RGB')
sess = new_session('isnet-general-use')
if 'ctx' in flags:
    cut = remove(im, session=sess, alpha_matting=am).crop(box)
else:
    cut = remove(im.crop(box), session=sess, alpha_matting=am)
bb = cut.getchannel('A').point(lambda a: 255 if a > 40 else 0).getbbox()
cut = cut.crop(bb)
w, h = cut.size
S = max(w, h)
sq = Image.new('RGBA', (S, S), (0, 0, 0, 0))
sq.paste(cut, ((S - w) // 2, S - h), cut)
sq = sq.resize((360, 360), Image.LANCZOS)
sq.save(out, 'WEBP', quality=88, method=6)
bg = Image.new('RGBA', sq.size, (40, 26, 25, 255))
bg.alpha_composite(sq)
bg.convert('RGB').save(prev)
print(bb, S)
