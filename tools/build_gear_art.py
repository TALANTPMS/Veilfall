"""Normalize transparent, row-major 4x4 gear sheets to a predictable grid."""
from argparse import ArgumentParser
from pathlib import Path
from PIL import Image

def normalize(src, dest, *, native=False):
    im = Image.open(src).convert('RGBA')
    w, h = im.size
    cell = 128
    out = Image.new('RGBA', (cell*4, cell*4))
    for i in range(16):
        x, y = i % 4, i // 4
        area = im.crop((round(x*w/4), round(y*h/4), round((x+1)*w/4), round((y+1)*h/4)))
        a = area.getchannel('A')
        box = a.point(lambda p: 255 if p >= 16 else 0).getbbox()
        if box is None:
            raise ValueError(f'{src}: missing equip raster at cell {i}')
        area = area.crop(box)
        if native:
            # Fitted sprite crops occupy the full rectangle; geometry is authored separately.
            area = area.resize((cell, cell), Image.Resampling.LANCZOS)
            xy = (x*cell, y*cell)
        else:
            area.thumbnail((cell-16,cell-16), Image.Resampling.LANCZOS)
            xy = (x*cell+(cell-area.width)//2,y*cell+(cell-area.height)//2)
        out.paste(area, xy)
    out.save(dest, format='WEBP', lossless=True, method=6)

if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('destination',type=Path)
    cli.add_argument('--wear',action='store_true')
    options = cli.parse_args()
    normalize(options.source, options.destination, native=options.wear)
