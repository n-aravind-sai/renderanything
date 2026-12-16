"""Finish, verify, and deliver the widescreen Motion LAB pushback episode."""

import argparse
from bisect import bisect_left
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from pushback_episode import FPS, ROOT, SIZE, SLUG, TITLE, WORK


ASSET_SOURCES = (
    'https://terbergaviation.co.uk/a-goldhofer-phoenix-e-has-landed-for-demonstrations-around-the-uk/goldhofer-phoenix-e-the-inimitable-all-electric-towbarless-aircraft-pushback-tractor/',
    'https://patents.google.com/patent/US5860785A/en',
    'https://www.goldhofer.com/fileadmin/user_upload/BRO_Atlas-2_EN-met_2025-10.pdf',
    'https://www.easa.europa.eu/sites/default/files/dfu/NPA%202011-09.pdf',
)
DELIVERY = Path('C:/clipping/The motion lab')
COVER_FRAME = 3395
ACTION = {
    'gate':'Track the complete aircraft, the retracting bridge, and the tug arriving at the same gate.',
    'approach':'Follow the tug to wheel height and keep the painted pavement line and nose strut in view.',
    'pickup':'Fade the near fender. Show arms, cradle, cylinders, tires, and pavement through contact and lift.',
    'traction':'Pull back around the nose into a low wide view. Show the tire contact and sketch the force path.',
    'turn':'Hold the overhead view while the nose and tail trace distinct paths against the fixed pavement lines.',
    'stop':'Keep the same vehicles in view as they slow, and illustrate the change in cradle load.',
    'release':'Return to the matched side view. Show the gap close before the arms open and the tug moves away.',
    'outro':'Hold the complete aircraft at rest and let the tug leave the wide frame.',
}


def run(*args, capture=False):
    return subprocess.run(args, check=True, capture_output=capture, text=capture,
                          cwd=WORK, encoding='utf-8' if capture else None)


def anchors(directory):
    return {int(frame): record for batch in (directory/'anchors.jsonl').read_text(encoding='utf-8').splitlines()
            for frame, record in json.loads(batch).items()}


def contact_sheet(folder, destination, frames, width=384):
    size = width, round(width*9/16)
    sheet = Image.new('RGB',(4*size[0],((len(frames)+3)//4)*(size[1]+20)), '#121921')
    draw = ImageDraw.Draw(sheet)
    for index, frame in enumerate(frames):
        x, y = index%4*size[0], index//4*(size[1]+20)
        with Image.open(folder/f'{frame:05}.jpg') as picture:
            sheet.paste(picture.resize(size,Image.Resampling.LANCZOS),(x,y+20))
        draw.text((x+7,y+3),f'{frame/FPS:.2f} s  |  {frame:05}',fill='white')
    sheet.save(destination,quality=92)


def proof(plan, revision):
    e = plan['events']
    folders = (WORK/f'proof-{revision}', WORK/'opening-b')
    outputs = (
        ('opening-wide', folders[0], [(0,5)]),
        ('opening-close', folders[1], [(0,4.1)]),
        ('contact-proof', folders[0], [(e['arms']-.8,e['gap']+2), (e['touch']-1,e['unclamp']+1.35)]),
    )
    for name, folder, sections in outputs:
        plates = sorted(anchors(folder))
        movie = WORK/f'{name}.mp4'
        encoder = subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate','7.5',
                                    '-vcodec','mjpeg','-i','-','-an','-c:v','libx264','-vf','scale=720:406',
                                    '-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],stdin=subprocess.PIPE)
        with encoder.stdin as pipe:
            for a,b in sections:
                for frame in range(round(a*FPS),round(b*FPS),4):
                    at = min(len(plates)-1,bisect_left(plates, frame))
                    pipe.write((folder/f'{plates[at]:05}.jpg').read_bytes())
        if encoder.wait():
            raise RuntimeError(f'Could not create {movie.name}.')
    folder = folders[0]
    frames = sorted(anchors(folder))
    targets = [b['frame'] for b in plan['beats']]+[int((s+add)*FPS) for s,add in
              ((e['arms'],1.2),(e['cradle'],1.2),(e['lift'],2),(e['gap'],1), (e['roll'],6),
               (e['tail'],2),(e['slow'],3),(e['touch'],-.9),(e['touch'],.8),(e['depart'],2))]
    contact_sheet(folder,WORK/'picture-proof.jpg',sorted({min(frames,key=lambda n:abs(n-t)) for t in targets}))


def audio(plan):
    import numpy as np
    for folder in ('', 'shorts_v2'):
        sys.path.insert(0,str(ROOT/'video_workflows'/folder))
    from master_audio import master
    from short_audio import RATE, add, cue_sound, write_wav

    e = plan['events']
    rng = np.random.default_rng(11826)
    time = np.arange(round(RATE*plan['duration']),dtype=np.float32)/RATE
    noise = rng.normal(0,1,len(time)).astype('float32')
    air = np.convolve(noise,np.hanning(125).astype('float32')/62,mode='same')

    def window(begin,end,attack=.5,release=.6):
        return np.clip(np.minimum((time-begin)/attack,(end-time)/release),0,1)

    bridge = (.040*np.sin(2*np.pi*77*time)+.017*np.sin(2*np.pi*116*time)) * window(.13,e['bridge']+4.8)
    run_motor = (.028*np.sin(2*np.pi*82*time)+.018*np.sin(2*np.pi*146*time+.10*np.sin(2*np.pi*.77*time)))
    movement = window(e['bridge']+1,e['enter']+2) + window(e['roll']-.65,e['at_rest']+.57,2,2.5) + window(e['depart'],151.6,1,2.4)
    drive = run_motor*movement + .090*air*movement
    cylinder = window(e['lift']-.25,e['gap']+.53,1.2,1.2)+window(e['lower']-.12,e['touch']+.2,1.2,1.2)
    slow_hydraulic = cylinder*(.024*np.sin(2*np.pi*116*time)+.077*air)
    mono = .075*air + bridge + drive + slow_hydraulic
    mono *= window(0,plan['duration'],.12,1.15)
    stereo = np.stack((mono, .94*np.roll(mono,51)),axis=1)
    cues = [('arm_contact',e['cradle']-.05,'catch',108,.22), ('loaded_cradle',e['cradle']+1.1,'thud',83,.17),
            ('lift_start',e['lift']-.19,'metal',118,.11), ('touchdown',e['touch']+.24,'landing',73,.24),
            ('release',e['unclamp']+.81,'metal',172,.15)]
    for _, second, style, frequency, gain in cues:
        add(stereo,second,cue_sound(style,frequency,rng)*gain,-.16)
    write_wav(WORK/'foley.wav',stereo,RATE)
    (WORK/'foley-cues.json').write_text(json.dumps([{'cue':n,'second':s,'frame':round(s*FPS)}
                                                  for n,s,*_ in cues],indent=2),encoding='utf-8')
    master(WORK/'foley.wav',WORK/'voice.wav',WORK,plan['duration'],control_foley=True)


def stamp(frames, ass):
    if ass:
        units = round(frames*100/FPS)
        t, sub = divmod(units,100)
        return f'{t//3600}:{t//60%60:02}:{t%60:02}.{sub:02}'
    units = round(frames*1000/FPS)
    t, sub = divmod(units,1000)
    return f'{t//3600:02}:{t//60%60:02}:{t%60:02},{sub:03}'


ASS_HEADER = r'''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
YCbCr Matrix: TV.709
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Segoe UI,51,&H00FFFFFF,&H00FFFFFF,&H000E1821,&H820D1820,-1,0,0,0,100,100,0,0,1,3.2,0,2,72,72,63,1
Style: Brand,Segoe UI,26,&H00FFFFFF,&H00FFFFFF,&H000E1821,&H82132130,-1,0,0,0,100,100,1.1,0,1,1.7,0,7,67,65,50,1
Style: Title,Segoe UI,54,&H00FFFFFF,&H00FFFFFF,&H00221914,&H800D1720,-1,0,0,0,100,100,0,0,1,2.4,0,7,67,60,105,1
Style: Label,Segoe UI,31,&H00E6F8FF,&H00FFFFFF,&H00142028,&H82132130,-1,0,0,0,100,100,0,0,1,2.1,0,7,73,60,50,1
Style: Draw,Segoe UI,25,&H00FCEAC1,&H00FFFFFF,&H00221914,&H00000000,0,0,0,0,100,100,0,0,1,1.6,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''


def captions_and_overlays(plan, projection):
    words = json.loads((WORK/'words.json').read_text(encoding='utf-8'))
    pages, phrase = [], []
    for word in words:
        if phrase and (len(' '.join(w['word'] for w in [*phrase,word]))>47 or len(phrase)>=8 or
                       phrase[-1]['word'].endswith(('.', '?', '!')) or word['start']-phrase[-1]['end']>.38):
            pages.append(phrase)
            phrase = []
        phrase.append(word)
    if phrase:
        pages.append(phrase)
    captions = []
    for index, page in enumerate(pages):
        start = round(page[0]['start']*FPS)
        end = min(round(pages[index+1][0]['start']*FPS) if index+1<len(pages) else plan['count'],
                  max(start+15,round(page[-1]['end']*FPS)+3))
        captions.append((start,end,' '.join(w['word'] for w in page)))
    (WORK/'captions.srt').write_text('\n\n'.join(f'{index}\n{stamp(a,False)} --> {stamp(b,False)}\n{line}'
                                                     for index,(a,b,line) in enumerate(captions,1))+'\n',encoding='utf-8')

    e = plan['events']
    count = plan['count']
    lines = []

    def add_line(style, a, b, value, layer=0):
        lines.append(f'Dialogue: {layer},{stamp(a,True)},{stamp(b,True)},{style},,0,0,0,,{value}\n')

    def draw(frame, path, color, layer=0):
        add_line('Draw', frame, frame+1, r'{\an7\pos(0,0)\1c&H'+color+r'&\p1}'+path+r'{\p0}',layer)

    def bar(x,y,xx,yy,weight):
        return f'm {x} {y} l {xx} {y} {xx} {yy+weight} {x} {yy+weight}'

    def stroke(points, thick):
        import math
        pieces = []
        for (ax,ay),(bx,by) in zip(points,points[1:]):
            magnitude = max(1,math.hypot(bx-ax,by-ay))
            dx,dy = round((by-ay)/magnitude*thick),round((ax-bx)/magnitude*thick)
            pieces.append(f'm {ax+dx} {ay+dy} l {bx+dx} {by+dy} {bx-dx} {by-dy} {ax-dx} {ay-dy}')
        return ' '.join(pieces)

    def xy(row,name):
        return tuple(round(u) for u in row['points'][name][:2])

    add_line('Brand',0,count,'THE MOTION LABS',2)
    add_line('Title',16,round(4.4*FPS),r'{\fad(180,420)}How a Tiny Tug Moves\NA Whole Airliner',2)
    for a,b,p in captions:
        add_line('Caption',a,b,p,3)

    a = round((e['gap']+.12)*FPS)
    b = round((e['gap']+3.0)*FPS)
    for f in range(a,b):
        row = projection[f]
        x,y = xy(row,'gap')
        _,ground = xy(row,'ground')
        x += 120
        shade = '67E4FA'
        draw(f,bar(x-11,y,x+10,y,3)+f' m {x-2} {y} l {x+2} {y} {x+2} {ground} {x-2} {ground} '
             +bar(x-11,ground,x+10,ground,3),shade)
        add_line('Label',f,f+1,rf'{{\pos({x+28},{(y+ground)//2-16})}}TIRES CLEAR',1)

    a = round((e['force']-.65)*FPS)
    b = round((e['force']+3.40)*FPS)
    for f in range(a,b):
        current = [xy(projection[f],item) for item in ('drive','frame','cradle','nose')]
        n = min(len(current),2+(f-a)//23)
        draw(f,stroke(current[:n],4),'65DFFF')
        x,y = current[2]
        add_line('Label',f,f+1,rf'{{\pos({max(72,x-115)},{max(125,y-124)})}}FORCE THROUGH THE CRADLE',1)

    a = round((e['curve']+.8)*FPS)
    b = plan['beats'][5]['frame']
    for f in range(a,b):
        history = range(max(a,f-320),f,10)
        for item,color in (('near_nose','61E9FA'),('tail','EFCD69')):
            positions = [xy(projection[source],item) for source in history]+[xy(projection[f],item)]
            if len(positions)>1:
                draw(f,stroke(positions,3),color)
        if f >= round((e['tail']-.5)*FPS):
            x,y = xy(projection[f],'tail')
            add_line('Label',f,f+1,rf'{{\pos({min(x+14,1665)},{max(94,y-41)})}}TAIL SWEEP',1)

    a = round((e['slow']+.72)*FPS)
    b = round((e['sensor']+3.7)*FPS)
    for f in range(a,b):
        load = projection[f]['braking']
        x,y = 1320,180
        add_line('Label',f,f+1,rf'{{\pos({x},{y-40})}}LOAD AT THE CRADLE',1)
        draw(f,bar(x,y,x+268,y,6),'7C898E')
        draw(f,bar(x,y,x+round(36+221*load),y,6),'62E4FA',1)

    (WORK/'titles.ass').write_text(ASS_HEADER+''.join(lines),encoding='utf-8-sig')


def cover(folder):
    source = folder/f'{COVER_FRAME:05}.jpg'
    with Image.open(source) as photo:
        picture = photo.convert('RGB').resize((1280,720),Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(picture)
    fonts = Path('C:/Windows/Fonts')
    main = ImageFont.truetype(str(fonts/'segoeuib.ttf'),68)
    brand = ImageFont.truetype(str(fonts/'segoeuib.ttf'),23)
    draw.text((53,40),'THE MOTION LABS',font=brand,fill='#FFFFFF',stroke_width=2,stroke_fill='#141D24')
    draw.multiline_text((51,91),'TINY TUG\nWHOLE AIRLINER',font=main,spacing=0,fill='#FFFFFF',
                        stroke_width=3,stroke_fill='#101D29')
    picture.save(WORK/'cover.png')


def apply_picture_retakes(folder):
    retake_plan = WORK/'picture-retake.json'
    if not retake_plan.is_file():
        return
    from pushback_render import render

    spec = json.loads(retake_plan.read_text(encoding='utf-8'))
    frames = list(range(spec['first'],spec['end']))
    revision = spec['revision']
    render('frames',frames,revision)
    retake = WORK/f'frames-{revision}'
    part = anchors(retake)
    for frame in frames:
        shutil.copyfile(retake/f'{frame:05}.jpg',folder/f'{frame:05}.jpg')
    with (folder/'anchors.jsonl').open('a',encoding='utf-8') as index:
        index.write(json.dumps({frame:part[frame] for frame in frames},separators=(',',':'))+'\n')


def finish(plan, revision):
    folder = WORK/('frames' if revision is None else f'frames-{revision}')
    apply_picture_retakes(folder)
    projection = anchors(folder)
    if set(projection)!=set(range(plan['count'])):
        raise RuntimeError('Full-resolution frame coverage is incomplete.')
    captions_and_overlays(plan,projection)
    cover(folder)
    candidate = WORK/'encoded-review.mp4'
    filters = 'scale=in_color_matrix=bt601:out_color_matrix=bt709:in_range=full:out_range=tv,format=yuv420p,ass=titles.ass'
    run('ffmpeg','-v','error','-y','-framerate',str(FPS),'-i',str(folder/'%05d.jpg'),
        '-i','mastered.m4a','-map','0:v:0','-map','1:a:0','-vf',filters,
        '-frames:v',str(plan['count']),'-c:v','libx264','-preset','veryfast','-crf','17',
        '-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:a','copy','-movflags','+faststart',str(candidate))
    command = [sys.executable,str(Path(__file__).resolve()),'verify']
    if revision is not None:
        command.extend(('--revision',str(revision)))
    subprocess.run(command,check=True)


def finalize(plan, revision):
    # Load verification independently of the Blender CLI's same-named render module.
    folder = WORK/('frames' if revision is None else f'frames-{revision}')
    projection = anchors(folder)
    candidate = WORK/'encoded-review.mp4'
    output = WORK/f'{SLUG}.mp4'
    report = verify(candidate, plan, projection)
    candidate.replace(output)
    plan_rows = [{**beat,'picture':ACTION[beat['id']]} for beat in plan['beats']]
    (WORK/'shot-plan.json').write_text(json.dumps(plan_rows,indent=2),encoding='utf-8')
    (WORK/'qa.json').write_text(json.dumps(report,indent=2),encoding='utf-8')


def verify(movie, plan, projection):
    from types import SimpleNamespace
    from finish import check_voice_sync
    from master_audio import levels, measure, report

    data = json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(movie),capture=True).stdout)
    video,audio_stream = data['streams']
    assert (video['codec_name'],video['width'],video['height'],video['r_frame_rate'],int(video['nb_frames'])) == (
        'h264',*SIZE,'30/1',plan['count'])
    assert (audio_stream['codec_name'],audio_stream['sample_rate'],audio_stream['channels']) == ('aac','48000',2)
    duration = float(data['format']['duration'])
    assert duration>=150 and abs(duration-plan['duration'])<=.04
    playback = run('ffmpeg','-hide_banner','-v','info','-nostats','-xerror','-i',str(movie),
                   '-map','0:v:0','-map','0:a:0','-vf','blackdetect=d=0.03:pix_th=0.08:pic_th=0.98',
                   '-f','null','-',capture=True)
    if 'black_start:' in playback.stderr:
        raise RuntimeError('Playback verification found a black frame.')
    lufs, peak = levels(measure(movie))
    report(lufs,peak)
    sync = check_voice_sync(movie, SimpleNamespace(work=WORK,plan=plan))
    e = plan['events']
    before_touch = round((e['touch']-1.0)*FPS)
    after_touch = round((e['touch']+.6)*FPS)
    lift = max(row['height'] for row in projection.values())
    assert lift>.27 and projection[plan['count']-1]['height']==0
    assert projection[before_touch]['height']>0 and projection[after_touch]['height']==0
    assert all(projection[n+1]['travel']+1e-5>=row['travel'] for n,row in projection.items() if n+1<len(projection))
    review = [0, 3395, *(round((e[name]+offset)*FPS) for name,offset in
                        (('enter',0),('arms',1.0),('lift',2.0),('gap',1.0),('roll',2.0),
                         ('tail',1.0),('slow',1.0),('touch',-.95),('touch',.65),('depart',1.2)))]
    selection = '+'.join(rf'eq(n\,{frame})' for frame in sorted(set(review)))
    run('ffmpeg','-v','error','-y','-i',str(movie),'-vf',
        f'select={selection},scale=384:216,tile=4x3','-frames:v','1','encoded-contact-sheet.png')
    return {'duration_seconds':duration,'frames':plan['count'],'video':f'{SIZE[0]}x{SIZE[1]} H.264 at 30 fps',
            'audio':'AAC stereo 48 kHz','loudness_lufs':lufs,'true_peak_dbtp':peak,'fully_decoded':True,'black_frames':False,
            'narration_sync':sync,'nose_tire_max_clearance_m':lift}


def deliver():
    qa = json.loads((WORK/'qa.json').read_text(encoding='utf-8'))
    movie = WORK/f'{SLUG}.mp4'
    files = ((movie,DELIVERY/movie.name),(WORK/'cover.png',DELIVERY/'thumbnails'/f'{SLUG}-cover.png'),
             (WORK/'captions.srt',DELIVERY/'captions'/f'{SLUG}.srt'))
    for source,destination in files:
        destination.parent.mkdir(exist_ok=True)
        pending = destination.with_suffix('.pending'+destination.suffix)
        shutil.copyfile(source,pending)
        pending.replace(destination)
    publishing = DELIVERY/'YouTube Publishing.md'
    heading = f'## {TITLE}'
    if heading not in publishing.read_text(encoding='utf-8-sig'):
        notes = (f'\n\n{heading}\n\nA towbarless tug picks up just the nose wheels. Follow the same airplane from the gate '
                 'to the turn and watch the cradle take the weight, move the aircraft, and set the tires down again.\n\n'
                 '#Engineering #Aviation #HowItWorks #MotionLAB\n\n'
                 f'[Master MP4]({SLUG}.mp4) · [English captions](captions/{SLUG}.srt) · '
                 f'[Thumbnail](thumbnails/{SLUG}-cover.png) · [QA report](<{WORK.as_posix()}/qa.json>)\n\n'
                 f'- Widescreen 3D long form, version 1. Runtime {qa["duration_seconds"]:.2f}s. Cover at 1:53.17. '
                 'Original Blender imagery and Foley. Kokoro narration. Editorial score 8.5/10.\n'
                 '- Manufacturer film informs staging. The film uses original rendered imagery.\n'
                 +'\n'.join(f'- [Reference {index}]({url})' for index,url in enumerate(ASSET_SOURCES,1))+'\n')
        with publishing.open('a',encoding='utf-8',newline='') as handle:
            handle.write(notes)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind',choices=('proof','audio','finish','verify','deliver'))
    parser.add_argument('--revision',type=int)
    args = parser.parse_args()
    plan = json.loads((WORK/'timing.json').read_text(encoding='utf-8'))
    if args.kind=='proof':
        proof(plan,args.revision or 2)
    elif args.kind=='audio':
        audio(plan)
    elif args.kind=='finish':
        finish(plan,args.revision)
    elif args.kind=='verify':
        finalize(plan,args.revision)
    else:
        deliver()
