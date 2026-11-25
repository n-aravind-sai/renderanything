"""Original props, sets, and frame timing for the remaining history pilots."""

from bisect import bisect_right
from functools import lru_cache
from PIL import Image, ImageDraw

from reverse_decision_blockbuster_art import (
    CENTER, FPS, GOLD, INK, MINT, SIZE, WHITE,
    Picture as CaptionPicture, cat, city, controls, executive, mix, pixel_texture,
    push_in, ramp, reach, sample_sheet, shade, tag, title, wipe,
)

PALETTES = {
    "apple": ((33, 23, 34), (59, 31, 37), "#a36a51", "#5e3b3a", "#e8a877"),
    "yahoo": ((20, 18, 55), (34, 26, 64), "#43436b", "#292743", "#af9ac6"),
    "kodak": ((9, 34, 43), (21, 44, 53), "#486268", "#233a4a", "#90a3a0"),
}


@lru_cache(maxsize=3)
def backdrop(kind):
    base, bottom, desk, side, edge = PALETTES[kind]
    im = Image.new("RGB", SIZE)
    d = ImageDraw.Draw(im)
    shade(d, 0, 640, base, bottom)
    if kind == "apple":
        d.rectangle((16, 165, 324, 326), fill="#493033")
        for x in range(18, 330, 19):
            d.line((x, 165, x, 327), fill="#63433d")
        d.rectangle((92, 169, 255, 282), fill=INK)
        city(d, (97, 174, 250, 276), 76)
        d.line((174,174,174,276), fill="#593e3e", width=5)
        for x in (29, 301):
            d.rectangle((x,210,x+15,269), fill="#392a30")
            d.line((x+5,220,x+10,253), fill="#b07a5e", width=3)
    elif kind == "yahoo":
        for x in range(9, 360, 29):
            d.line((x,155,x,372), fill="#3c315d")
        d.rectangle((69, 174, 267, 303), fill="#181730")
        city(d, (74,179,262,298), 2009)
        for x in (131, 197):
            d.line((x,179,x,299), fill="#282440", width=6)
    else:
        for x in (22, 214):
            d.rectangle((x, 189, x+132, 314), fill="#172d3a")
            for k, color in enumerate(("#4b6870", "#5b6069", "#4b526b", "#775f65")):
                d.rectangle((x+5+k*31, 243-k*5, x+24+k*31, 295), fill=color)
                d.rectangle((x+8+k*31, 252-k*5, x+19+k*31, 255-k*5), fill="#9c8778")
            d.line((x,296,x+132,296), fill="#3e5963", width=4)
    d.polygon([(93,49),(235,49),(257,73),(73,73)], fill=side)
    d.line((74,74,257,74), fill=edge, width=4)
    d.polygon([(0,341),(360,330),(360,468),(0,480)], fill=desk)
    d.line((0,342,359,331), fill=edge, width=3)
    d.polygon([(0,476),(360,464),(360,490),(0,510)], fill=side)
    pixel_texture(d, 910, 482, 637, (side, "#3a354e", "#4e3d4e"))
    return im


def header(d, flag, line, sub="", color=GOLD):
    tag(d, flag, 103, color)
    title(d, line, 145, 35)
    if sub:
        title(d, sub, 184, 25, color)


def card(d, x, y, w, h, color="#e3b995", edge="#916357"):
    d.rectangle((x+4,y+6,x+w+4,y+h+6), fill="#33283a")
    d.polygon([(x,y),(x+w-9,y),(x+w,y+9),(x+w,y+h),(x,y+h)], fill=color, outline=INK, width=2)
    d.polygon([(x+w-10,y+1),(x+w-10,y+11),(x+w-1,y+11)], fill=edge)
    d.line((x+9,y+h-9,x+w-12,y+h-9), fill=edge)


def contract(d, x, y, amount, *, dim=False):
    card(d, x, y, 139, 103, "#baa08c" if dim else "#f7dcb3")
    title(d, "PARTNERSHIP", y+12, 15, "#453041", x=x+70, mono=True)
    title(d, amount, y+35, 32, "#83405d" if dim else "#6d3449", x=x+70, width=124)
    d.line((x+16,y+73,x+104,y+73), fill="#a66e67", width=2)
    d.line((x+16,y+80,x+76,y+80), fill="#b18170", width=2)


def cash(d, x, y):
    for j in range(4):
        d.rectangle((x+j*2,y-j*3,x+66+j*2,y+21-j*3), fill="#8dbe91", outline=INK, width=2)
    d.rectangle((x+27,y-6,x+46,y+11), fill="#dce4aa")
    d.line((x+3,y-3,x+21,y-5), fill="#dbdea3", width=2)


def apple(shot, t, q):
    im = backdrop("apple").copy()
    d = ImageDraw.Draw(im)
    action = ramp(q, .02, .72)
    if shot in (0, 5):
        executive(d, 70, 305, 1, t, netflix=True, action=.45)
        executive(d, 263, 307, -1, t, action=.25)
        # Cover the lower torso with the front surface before adding each reach.
        d.polygon([(42,333),(315,333),(360,454),(0,454)], fill="#9c6050")
        d.line((42,333,315,333), fill="#e1a980", width=2)
        x = mix(97, 124 if shot == 0 else 92, action)
        contract(d, x, 304, "10%")
        cash(d, mix(233, 175 if shot == 0 else 240, action), 402)
        reach(d, 73, 360, 1, .40 + .32*action, netflix=True)
        reach(d, 260, 357, -1, .34+.32*action)
        pen_x = mix(233, 253, ramp(q, .71, .91))
        d.line((pen_x,364,pen_x+19,363), fill="#334156", width=3)
        cat(d, 274, 369, t, paw=ramp(q,.59,.72)*(1-ramp(q,.90,1)))
        if shot == 0:
            header(d, "APPLE COMPUTER  /  1976", "HE GAVE UP 10%", "FOR $800")
        else:
            header(d, "WHAT IF?  /  1976", "KEEP THE SHARE", "KEEP THE RISK", MINT)
        return im
    if shot == 1:
        header(d, "THE ORIGINAL AGREEMENT", "ELEVEN DAYS", "FROM IN TO OUT")
        card(d, 44,249,245,142)
        title(d, "APR 1976", 266, 21, "#57354b", mono=True)
        for n in range(1,13):
            x,y = 65+(n-1)%6*37, 306+(n-1)//6*36
            hot = n <= mix(1,12,action)
            d.rectangle((x,y,x+31,y+27), fill="#9e4a57" if hot else "#d2ae96")
            title(d, str(n), y+5, 16, WHITE if hot else "#78596a", x=x+16, mono=True)
    elif shot in (2, 6):
        header(d, "WHAT IF?  /  THE TRADEOFF" if shot == 6 else "WHY WAYNE LEFT",
               "WHO PAYS THE BILL?", "PARTNERSHIP RISK", MINT if shot == 6 else GOLD)
        for i in range(3):
            p = ramp(q, .08+i*.14, .23+i*.16)
            if p:
                x, y = mix(305,61+i*26,p), 311-i*13
                card(d, x, y, 117, 75, "#f0c29e")
                title(d, ("PARTS", "SUPPLY", "PAST DUE")[i], y+18, 14, "#843d57", x=x+58, mono=True)
        if shot == 6:
            contract(d, 157, 289, "10%")
    elif shot == 3:
        header(d, "AFTER THE WITHDRAWAL", "APPLE WENT ON", "WAYNE'S SHARE WAS GONE")
        contract(d, 90, 280, "10%", dim=True)
        line = mix(102, 219, ramp(q,.40,.81))
        d.line((103,350,line,350), fill="#b33152", width=6)
        d.rectangle((68,393,267,398), fill="#d4876e")
        title(d, "OUT OF THE PARTNERSHIP", 410, 14, GOLD, mono=True)
    else:
        header(d, "YOUR CALL", "WHAT WOULD YOU KEEP?")
        contract(d, 40,269, "10%")
        cash(d, mix(226,201,action), 349)
        title(d, "$800", 290, 33, MINT, x=234)
    return im


def monitor(d, y, state, q):
    d.polygon([(57,y),(250,y),(278,y+14),(278,y+143),(58,y+143),(49,y+129),(49,y+13)],
              fill="#a79ab4", outline=INK, width=3)
    d.rectangle((62,y+13,251,y+129), fill="#423850", outline=INK, width=2)
    d.rectangle((68,y+19,245,y+119), fill="#e5dbe9")
    d.rectangle((68,y+19,245,y+41), fill="#622a82")
    title(d, "YAHOO!", y+24, 15, WHITE, x=156, mono=True)
    d.rectangle((80,y+50,230,y+72), fill="#fffbeb", outline="#786182")
    title(d, "video games"[:max(1,round(11*q))], y+54, 12, "#543960", x=149, mono=True)
    if state:
        for j in range(3):
            d.rectangle((88,y+80+j*11,179-j*12,y+84+j*11), fill="#57619b")


def rack(d, name, x, y, color, t):
    d.rectangle((x,y,x+90,y+112), fill=INK)
    d.rectangle((x+5,y+6,x+85,y+105), fill="#3c3b5d")
    title(d, name, y+14, 19, color, x=x+45, mono=True)
    for i in range(4):
        row = y+44+i*14
        d.rectangle((x+12,row,x+77,row+9), fill="#23223f")
        d.point((x+20,row+4), fill=WHITE)
        d.rectangle((x+62,row+3,x+69,row+4), fill=color if (int(t*5)+i)%3 else "#57536d")


def yahoo(shot, t, q):
    im = backdrop("yahoo").copy()
    d = ImageDraw.Draw(im)
    if shot in (0, 5):
        alt = shot == 5
        header(d, "WHAT IF?  /  2009" if alt else "BEHIND THE SEARCH BOX",
               "YAHOO RUNS SEARCH" if alt else "YOU TYPE IN YAHOO",
               "ENGINE STAYS IN-HOUSE" if alt else "BING FINDS THE LINKS", MINT if alt else GOLD)
        monitor(d, 217, q > .41, ramp(q,.02,.39))
        hit = ramp(q,.25,.46)
        x = mix(103,242,hit)
        d.polygon([(69,375),(206,372),(230,394),(78,398)], fill="#b6acc4", outline=INK)
        for col in range(11):
            d.line((81+col*11,381,89+col*11,381), fill="#534566", width=2)
        d.rectangle((181,380,208,389), fill="#6b3989", outline=INK)
        cat(d, 235, 383, t, paw=ramp(q,.17,.33)*(1-ramp(q,.38,.52)))
        if hit:
            d.line((81,409,x,409), fill=MINT if alt else GOLD, width=3)
            title(d, "YAHOO ENGINE" if alt else "BING ENGINE", 414, 13, MINT if alt else GOLD, mono=True)
    elif shot == 2:
        header(d, "WHAT THE DEAL CHANGED", "SAME YAHOO PAGE", "RESULTS POWERED BY BING")
        monitor(d, 227, q > .64, ramp(q,.02,.22))
        # The query's pulse travels from the page to the engine before the results appear.
        d.line((158,366,158,391,242,391), fill=INK, width=8)
        d.line((158,366,158,391,242,391), fill="#b094c8", width=3)
        progress = ramp(q,.35,.63)
        if q > .35:
            d.rectangle((mix(157,237,progress),388,mix(164,244,progress),394), fill=GOLD)
        d.rectangle((233,376,297,405), fill="#222341", outline=INK)
        title(d, "BING", 382, 17, GOLD, x=265, mono=True)
    elif shot in (1,3):
        header(d, "SEARCH ALLIANCE  /  2009", "ONE SEARCH ENGINE",
               "MORE SEARCH TRAFFIC" if shot == 3 else "YAHOO + MICROSOFT")
        rack(d, "YAHOO", 60, 246, "#d9acff", t)
        rack(d, "BING", 185, 246, GOLD, t)
        d.line((151,303,184,303), fill="#b5a5bd", width=4)
        for i in range(3):
            x = 151 + int((t*.95+i/3)%1*33)
            d.rectangle((x,301,x+5,305), fill=GOLD)
        if shot == 3:
            title(d, "ENGINE SHARED", 390, 19, GOLD, mono=True)
    elif shot == 6:
        header(d, "WHAT IF?  /  THE TRADEOFF", "CONTROL HAS A COST", "SERVERS. STAFF. UPDATES.", MINT)
        rack(d, "YAHOO", 54, 240, MINT, t)
        for i, text in enumerate(("SERVERS", "STAFF", "UPDATES")):
            enter = ramp(q, .12+i*.18, .29+i*.18)
            x = mix(312,164,enter)
            card(d, x, 245+i*45, 125, 39, "#ac91ba")
            title(d, text, 255+i*45, 15, "#34264a", x=x+64, mono=True)
    else:
        header(d, "YOUR CALL", "WHO RUNS SEARCH?")
        rack(d, "BUILD", 56, 253, MINT, t)
        rack(d, "PARTNER", 181, 253, GOLD, t)
    return im


def camera(d, x, y, *, compact=False):
    w = 106 if compact else 132
    d.rectangle((x+4,y+12,x+w+8,y+84), fill="#172630")
    d.polygon([(x,y+11),(x+25,y+11),(x+36,y),(x+77,y),(x+87,y+11),(x+w,y+11),
               (x+w,y+74),(x,y+74)], fill="#343c4b", outline=INK, width=3)
    d.rectangle((x+5,y+18,x+w-5,y+25), fill="#7f888f")
    d.rectangle((x+w-30,y+32,x+w-8,y+64), fill="#424253")
    cx, cy = x+49, y+45
    for radius, color in ((34,"#191627"),(30,"#667385"),(25,"#242438"),(20,"#43556a"),(14,"#121e32"),(8,"#363b64")):
        d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius), fill=color)
    d.ellipse((cx-11,cy-13,cx-5,cy-8), fill="#a6cdcf")
    d.rectangle((x+w-20,y+33,x+w-10,y+36), fill=GOLD)


def box(d, x, y, opened=False):
    if opened:
        d.polygon([(x,y),(x+81,y),(x+92,y-34),(x+14,y-34)], fill="#233640", outline=INK, width=2)
        d.rectangle((x+16,y-29,x+75,y-12), fill="#5b635c")
    d.rectangle((x,y,x+86,y+49), fill="#2b3e44", outline=INK, width=3)
    d.line((x+4,y+7,x+82,y+7), fill="#86978d", width=3)
    d.rectangle((x+8,y+19,x+60,y+37), fill="#112835")
    d.rectangle((x+12,y+23,x+56,y+33), fill="#639285")
    d.rectangle((x+66,y+22,x+77,y+32), fill=GOLD)


def kodak(shot, t, q):
    im = backdrop("kodak").copy()
    d = ImageDraw.Draw(im)
    if shot in (0,1,2,5):
        alt = shot == 5
        if shot == 0:
            header(d, "KODAK  /  1991", "A DIGITAL CAMERA", "STARTING AT $20,000")
        elif shot == 1:
            header(d, "KODAK PROFESSIONAL DCS", "IT HAD A CABLE", "AND A STORAGE UNIT")
        elif shot == 2:
            header(d, "FOLLOW THE CABLE", "WHERE THE PHOTO WENT", "A SEPARATE STORAGE BOX")
        else:
            header(d, "WHAT IF?  /  1991", "MAKE IT SMALLER", "START WITH STORAGE", MINT)
        lift = ramp(q,.03,.44)
        zoom = ramp(q,.17,.58) if alt else 0
        x, y = 51, mix(308,257,lift)
        bx, by = mix(223,204,lift), mix(366,350,lift)
        if zoom < .84:
            cord = (x+115,y+48,x+140,y+68,bx-18,by+30,bx+5,by+14)
            d.line(cord, fill=INK, width=7, joint="curve")
            d.line(cord, fill="#91ada8", width=3, joint="curve")
            if shot == 2:
                p = (t*1.55)%1*3
                segment = int(p)*2
                a = mix(cord[segment],cord[segment+2],p%1)
                b = mix(cord[segment+1],cord[segment+3],p%1)
                d.rectangle((a-4,b-3,a+4,b+3), fill=MINT, outline=INK)
            if not alt:
                box(d, bx, by)
        camera(d, x, y, compact=zoom>.64)
        if alt:
            box(d, bx, by, opened=True)
            if q > .51:
                cat(d, 251, mix(by+42,by+6,ramp(q,.51,.73)), t)
                d.rectangle((bx+4,by+14,bx+82,by+44), fill="#293e42", outline=INK)
    elif shot == 3:
        header(d, "WHO IT WAS BUILT FOR", "THE NEWSROOM", "SEND THE SHOT FAST")
        camera(d, 41, 270)
        card(d, mix(188,165,ramp(q,.15,.5)), 278, 124, 112, "#d4cfaf")
        title(d, "NEWS DESK", 292, 15, "#3b454e", x=227, mono=True)
        d.rectangle((187,321,263,362), fill="#4b666e")
        d.polygon([(189,358),(214,329),(231,342),(246,329),(262,359)], fill="#91aaa0")
    elif shot == 6:
        header(d, "REAL HISTORY  /  1995", "KODAK DC40", "A CONSUMER POINT-AND-SHOOT")
        camera(d, mix(97,113,ramp(q,.12,.43)), 274, compact=True)
        d.rectangle((92,371,243,400), fill="#213a48")
        title(d, "1991     >     1995", 379, 15, MINT, mono=True)
    else:
        header(d, "YOUR CALL", "WHO GOES FIRST?")
        card(d, 35,268,116,114,"#a89f86")
        card(d, 181,268,116,114,"#91b8ac")
        title(d, "NEWSROOM", 310, 16, "#252e43", x=93, mono=True)
        title(d, "FAMILIES", 310, 16, "#252e43", x=239, mono=True)
    return im


DIRECTORS = {"apple": apple, "yahoo": yahoo, "kodak": kodak}
SOUND = {
    "apple": "foley/foley-paper-slide.wav",
    "yahoo": "interface/click-button-medium.wav",
    "kodak": "mechanical/mechanical-slider-light.wav",
}


class Picture:
    caption = CaptionPicture.caption

    def __init__(self, key, story, captions):
        self.kind = next(name for name in DIRECTORS if name in key)
        self.count = story["count"]
        self.beats = story["beats"]
        self.starts = [beat["frame"] for beat in self.beats]
        self.captions = captions
        foley = SOUND[self.kind]
        self.foley = [(self.starts[n]/FPS + self.length(n)*part, foley, .22, pan)
                      for n, part, pan in ((0,.11,-.24),(1,.31,.18),(2,.34,0),(3,.48,0),(5,.36,-.2),(6,.45,.2))]
        self.foley.append((self.starts[7]/FPS+.15, "foley/foley-card-slide.wav", .17, .1))

    def length(self, shot):
        return self.beats[shot]["count"]/FPS

    def art(self, shot, t):
        if shot != 4:
            length = self.length(shot)
            image = DIRECTORS[self.kind](shot, t, min(1,t/length))
            if shot in (0,2,5):
                image = push_in(image, .46*ramp(t,.46,length*.74))
            return image
        n = round(t*FPS)
        if n < 24:
            return controls(self.art(3, self.length(3)-1/FPS), n)
        cut, frame_count = ((3,17),(2,15),(0,19))[(n>=41)+(n>=56)]
        local = n-(24 if cut==3 else 41 if cut==2 else 56)
        image = controls(self.art(cut, (self.length(cut)-1/FPS)*(1-local/frame_count)), n)
        if n >= 68:
            image = Image.blend(image, self.art(5,0), ramp(n,68,74))
        return image

    def frame(self, number, captions=True):
        shot = bisect_right(self.starts, number)-1
        t = (number-self.starts[shot])/FPS
        image = self.art(shot,t)
        if shot not in (0,4,5) and t < .27:
            image = wipe(self.art(shot-1,self.length(shot-1)-1/FPS), image, ramp(t,0,.27))
        if captions:
            self.caption(image,number)
        return image


def review(picture, folder):
    s = picture.starts
    samples = [0,23,s[1]+26,s[2]+30,s[3]+32,s[4]+18,s[4]+48,s[5]+24,
               s[5]+round(.62*picture.length(5)*FPS),s[6]+34,s[7]+14,picture.count-9]
    frames = [(f"{n/FPS:.2f}s",picture.frame(n)) for n in samples]
    sample_sheet([frames[i:i+4] for i in range(0,len(frames),4)],folder/"review.png")
    sample_sheet([[("A / decision", picture.frame(0)), ("A / in motion", picture.frame(26)),
                   ("B / consequence", picture.art(3, .2)), ("B / at payoff", picture.art(3,2.8))]],
                 folder/"opening-review.png")

