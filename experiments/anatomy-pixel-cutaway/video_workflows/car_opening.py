"""Pixel-art chase shot and hood reveal for the gasoline engine explainer."""

import math
import random

from PIL import ImageDraw


def ease(value):
    value = min(1, max(0, value))
    return value * value * (3 - 2 * value)


class HighwayOpening:
    def __init__(self, seed):
        rng = random.Random(seed)
        self.stars = [(rng.randrange(360), rng.randrange(153, 217), rng.choice(("#66677e", "#c9b5ab", "#cdc4ad")))
                      for _ in range(48)]
        self.buildings = [(x, rng.randrange(8, 29), rng.randrange(4, 25)) for x in range(-10, 366, 12)]

    def draw(self, canvas, time, progress, view, returning=False):
        draw = ImageDraw.Draw(canvas)
        push = ease(progress) if view == "hood_zoom" else 0
        approach = 1 if view == "hood_zoom" else ease(progress * 1.3)
        center_x = 181 + 5*math.sin(time*1.4)*(1-push)
        center_y = 314 + 39*(1-approach) - 3*push
        pitch = .50 + .11*approach + .35*push
        focal = 47 + 9*approach + 203*push
        target = .25 - 1.84*push
        if returning:
            center_y = 317 - 24*progress
            focal = 57 - 19*ease(progress)
        tilt = math.sqrt(1 - pitch**2)

        def project(x, y, z):
            sway = .045 * (1-push) * math.sin(time*.87)
            distance = focal / (1 - z * .070 * (1-push))
            return (round(center_x + (x + z*sway + .435*push)*distance),
                    round(center_y + ((z-target)*pitch - y*tilt)*distance))

        def surface(points, color, edge=None):
            draw.polygon([project(*point) for point in points], fill=color, outline=edge)

        def panel(x0, x1, z0, z1, height, fill, border=None):
            surface([(x0,height,z0), (x1,height,z0), (x1,height,z1), (x0,height,z1)], fill, border)

        sky = 222 - round(push*54)
        draw.rectangle((0, 128, 360, sky), fill="#221c38")
        draw.ellipse((266, sky-53, 310, sky-10), fill="#edaa78")
        for x,y,color in self.stars:
            if y < sky-4:
                draw.point((x,y), fill=color)
        draw.polygon([(0,sky-8),(28,sky-23),(68,sky-12),(126,sky-24),(151,sky-14),
                      (207,sky-26),(269,sky-14),(316,sky-21),(359,sky-12),(359,sky+40),(0,sky+40)], fill="#383049")
        for x, height, width in self.buildings:
            draw.rectangle((x, sky-height, x+width, sky+2), fill="#282539")
            for y in range(sky-height+3, sky-3, 5):
                if width > 7 and (x + y*5) % 7 > 2:
                    draw.point((x+3,y), fill="#b17b70")
        draw.rectangle((0, sky, 360, 464), fill="#262436")
        vanishing = 177 + round(14*math.sin(.50*time)*(1-push))
        draw.polygon([(vanishing-12,sky), (vanishing+12,sky), (543,463), (-184,463)], fill="#252a3c")
        for side in (-1, 1):
            draw.line((vanishing+side*12,sky,vanishing+side*355,464), fill="#807485", width=2)
            draw.line((vanishing+side*10,sky,vanishing+side*312,464), fill="#a6a1a5", width=2)
        for index in range(12):
            depth = (index/12 + time*1.02) % 1
            y = sky + (466-sky)*depth**2.1
            length = 1.5 + 26*depth**2
            for side in (-1, 1):
                x = vanishing + side*(4 + 90*depth**2.1)
                draw.line((x,y,x+side*length*.48,y+length), fill="#cac2a7", width=max(1, round(3*depth)))
                rail = vanishing + side*(24 + 380*depth**2.1)
                draw.line((rail,y,rail,y-(1+11*depth)), fill="#625876", width=max(1,round(2*depth)))
                draw.point((rail,y-(1+11*depth)), fill="#ffe0a1")

        if view == "highway" and not returning and .09 < progress < .88:
            traffic = ease((progress - .09) / .79)
            y = sky + 252 * traffic
            x = vanishing - (14 + 170 * traffic)
            w, h = 4 + 28 * traffic, 5 + 25 * traffic
            draw.polygon([(x-w*.67,y-h), (x+w*.62,y-h), (x+w,y), (x-w,y)], fill="#465777", outline="#1c1d31")
            draw.rectangle((x-w*.47,y-h*.69,x+w*.45,y-h*.36), fill="#202b46")
            for side in (-1,1):
                draw.line((x+side*w*.50,y-2,x+side*w*.84,y-2), fill="#ee836a", width=max(1,int(1+traffic)))

        surface([(-1.35,.025,-2.35),(1.35,.025,-2.35),(1.54,.025,2.43),(-1.54,.025,2.43)], "#151424")
        for side in (-1, 1):
            for axle in (-1.51, 1.39):
                a, b = sorted((side*.86, side*1.21))
                panel(a,b,axle-.40,axle+.40,.35,"#10111c", "#373443")
                panel(a,b,axle-.17,axle+.11,.36,"#2b2c39")
        surface([(-.90,.35,-2.34),(-1.10,.50,-1.12),(-1.12,.58,1.54),(-.90,.43,2.13),
                 (.90,.43,2.13),(1.12,.58,1.54),(1.10,.50,-1.12),(.90,.35,-2.34)], "#bc3e41", "#521e32")
        surface([(-1.10,.50,-1.12),(-1.12,.58,1.54),(-1.05,.18,1.52),(-1.00,.18,-1.31)], "#833245", "#541f37")
        surface([(1.10,.50,-1.12),(1.12,.58,1.54),(1.05,.18,1.52),(1.00,.18,-1.31)], "#8d3a46", "#541f37")
        surface([(-.90,.43,2.13),(.90,.43,2.13),(.90,.19,2.09),(-.90,.19,2.09)], "#612b40", "#321b32")
        for side in (-1, 1):
            a, b = sorted((side*.47, side*.81))
            surface([(a,.32,2.14),(b,.32,2.14),(b,.40,2.15),(a,.40,2.15)], "#ffd194", "#ff695f")
        panel(-.27,.27,1.93,2.14,.45,"#763344")

        hood = [(-.89,.53,-2.27),(.89,.53,-2.27),(.98,.64,-.65),(-.98,.64,-.65)]
        surface(hood, "#ed6760", "#ff956f")
        for side in (-1, 1):
            surface([(side*.74,.559,-2.14),(side*.65,.559,-2.11),(side*.68,.64,-.78),(side*.81,.64,-.76)], "#ff9569")
        surface([(-.86,.66,-.65),(.86,.66,-.65),(.72,1.09,-.13),(-.72,1.09,-.13)], "#28374b", "#adb3b0")
        surface([(-.70,1.10,-.15),(.70,1.10,-.15),(.74,1.08,.66),(-.74,1.08,.66)], "#df625d", "#fa8c6b")
        surface([(-.73,1.07,.66),(.73,1.07,.66),(.94,.60,1.42),(-.94,.60,1.42)], "#293347", "#9f99a4")
        for row in range(3):
            z = .81 + row*.16
            y = 1.07 - (z-.66)*.62
            surface([(-.68,y,z),(.66,y,z),(.66,y-.009,z+.021),(-.68,y-.009,z+.021)], "#596477")
        panel(-.91,.91,1.50,1.67,.65,"#e56a62", "#ff9476")

        reveal = ease((progress-.17)/.31) if view == "hood_zoom" else 0
        if reveal:
            end = -2.17 + 1.45 * reveal
            panel(-.81,.81,-2.17,end,.657,"#202735", "#5ba7a2")
            if end > -1.80:
                panel(-.66,.64,-1.89,min(end,-.85),.683,"#414653", "#8e9d9d")
            if end > -1.68:
                panel(-.52,.49,-1.70,min(end,-.96),.700,"#626f77", "#c6caba")
            if end > -1.52:
                for col in range(4):
                    x = -.435 + col*.265
                    panel(x-.083,x+.080,-1.52,min(end,-1.19),.728,"#e47959" if col == 0 else "#292f3c", "#bdaea0")
                    if end > -1.36:
                        panel(x-.075,x+.077,-1.39,-1.35,.739,"#ffe29e" if col == 0 else "#758881")
            if reveal < 1:
                draw.line((*project(-.85,.68,end),*project(.85,.68,end)), fill="#a4ffda", width=2)
        return project(-.435,.740,-1.37)
