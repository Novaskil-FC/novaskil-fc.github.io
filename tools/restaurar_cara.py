"""Mejora la nitidez de una cara borrosa con GFPGAN (modelo en ~/.novaskil_models/gfpgan_1.4.onnx).

Uso: python tools/restaurar_cara.py FOTO SALIDA.png ojo_izq_x,y ojo_der_x,y boca_x,y [escala]

Amplía la foto (x4 por defecto), alinea la cara con los ojos y la boca indicados
(en píxeles de FOTO), la restaura y la vuelve a pegar con los bordes suavizados.
"""
import os
import sys
import cv2
import numpy as np
import onnxruntime as ort

src, out = sys.argv[1], sys.argv[2]
pts = np.array([list(map(float, a.split(','))) for a in sys.argv[3:6]], dtype=np.float32)
k = int(sys.argv[6]) if len(sys.argv) > 6 else 4

img = cv2.imread(src)
img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4)
pts *= k
tpl = np.array([[0.37691676, 0.46864664], [0.62285697, 0.46912813], [0.50220, 0.72516]], dtype=np.float32) * 512
M, _ = cv2.estimateAffinePartial2D(pts, tpl, method=cv2.LMEDS)
face = cv2.warpAffine(img, M, (512, 512), borderMode=cv2.BORDER_REFLECT)

sess = ort.InferenceSession(os.path.expanduser('~/.novaskil_models/gfpgan_1.4.onnx'), providers=['CPUExecutionProvider'])
x = face[:, :, ::-1].astype(np.float32) / 255.0
x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
y = sess.run(None, {'input': x})[0][0]
y = (np.clip(y, -1, 1) + 1) / 2
y = (y.transpose(1, 2, 0) * 255).round().astype(np.uint8)[:, :, ::-1]

mask = np.zeros((512, 512), np.float32)
cv2.rectangle(mask, (24, 24), (488, 488), 1.0, -1)
mask = cv2.GaussianBlur(mask, (0, 0), 18)
Mi = cv2.invertAffineTransform(M)
h, w = img.shape[:2]
back = cv2.warpAffine(y, Mi, (w, h), flags=cv2.INTER_LANCZOS4)
m = cv2.warpAffine(mask, Mi, (w, h))[:, :, None]
res = (back * m + img * (1 - m)).astype(np.uint8)
cv2.imwrite(out, res)
print('ok', res.shape)
