"""Phone-size titles, captions, and wordmark for new Motion LAB Shorts."""

from functools import lru_cache
from pathlib import Path

from PIL import ImageFont


FONT=Path('C:/Windows/Fonts/bahnschrift.ttf')
WHITE='#fffaf1'
AMBER='#ffcb74'
SHADOW='#192128'


@lru_cache(maxsize=36)
def face(size,variation):
    font=ImageFont.truetype(str(FONT),size)
    font.set_variation_by_name(variation)
    return font


def _draw(draw, position, text, font, color, anchor):
    x,y=position
    draw.text((x,y+3),text,fill=SHADOW,font=font,anchor=anchor,stroke_width=3,stroke_fill=SHADOW)
    draw.text(position,text,fill=color,font=font,anchor=anchor)


def wordmark(draw):
    x=89
    draw.rounded_rectangle((63,128,75,160),radius=4,fill=AMBER)
    font=face(31,'SemiBold')
    for character in 'THE MOTION LABS':
        _draw(draw,(x,153),character,font,WHITE,'ls')
        x+=font.getlength(character)+2.0


def cover_title(draw, lines):
    for index,line in enumerate(lines):
        _draw(draw,(85,261+86*index),line,face(75,'Bold SemiCondensed'),
              WHITE if index==0 else AMBER,'ls')


def caption(draw, words):
    size=65
    while size>51 and face(size,'SemiBold').getlength(words)>790:
        size-=2
    _draw(draw,(540,1585),words,face(size,'SemiBold'),WHITE,'ms')
