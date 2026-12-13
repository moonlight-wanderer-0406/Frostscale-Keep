"""Produce an exact-camera two-column proof sheet from QA PNGs."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
if len(sys.argv)!=4: raise SystemExit('use: make_compare.py BEFORE_DIR AFTER_DIR OUTPUT_JPEG')
o=Path(sys.argv[3]); a,b=[Path(s) for s in sys.argv[1:3]]
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
try: title=ImageFont.truetype(font,31); small=ImageFont.truetype(font,20)
except OSError: title=ImageFont.load_default(size=31); small=ImageFont.load_default(size=20)
C=['峡湾全景','入城石桥','银龙栖台','北岭俯瞰']
W,H=600,338
canvas=Image.new('RGB',(W*2+50,105+len(C)*(H+38)),(15,20,28)); d=ImageDraw.Draw(canvas)
d.text((18,12),'霜鳞堡  /  FROSTSCALE KEEP',font=title,fill=(237,228,207))
d.text((18,60),'01 / 原版',font=small,fill=(178,196,217))
d.text((W+32,60),'02 / 写实重制',font=small,fill=(229,210,178))
for i,caption in enumerate(C):
    y=94+i*(H+38)
    for z,x,names in [(a,18,[f'view-{i}.png']),(b,W+32,[f'matched-{i}.png',f'view-{i}.png'])]:
        src=next(z/name for name in names if (z/name).is_file())
        im=Image.open(src).convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
        canvas.paste(im,(x,y))
    d.text((18,y+H+4),caption,font=small,fill=(178,196,217))
canvas.save(o,quality=91,optimize=True)
