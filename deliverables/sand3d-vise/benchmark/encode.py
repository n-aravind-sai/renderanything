"""Build synchronized lossless-source comparison and individual MP4 files."""
import json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from measure import HERE,CACHE
scores=json.loads((HERE/'measurements/summary.json').read_text())
ff=['ffmpeg','-hide_banner','-loglevel','error','-y','-filter_complex_threads','2','-filter_threads','2']
ff[0]=str(next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('Gyan.FFmpeg_*/ffmpeg-*/bin/ffmpeg.exe'),'ffmpeg'))
output=['-frames:v','90','-an','-c:v','libx264','-threads','4','-crf','14','-preset','medium','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']
convert='scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
def label(d,x,y,s,size,color,bold=False,anchor='lm'):
    f=ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),size)
    d.text((x,y),s,font=f,fill=color,anchor=anchor)
inputs=[]
head=Image.new('RGB',(1920,88),'#0b151e')
h=ImageDraw.Draw(head)
for i,engine in enumerate(['cycles','eevee']):
    row=scores[engine]
    x=i*960
    accent=['#67d9d7','#f5bc72'][i]
    h.rectangle((x+31,25,x+36,63),fill=accent)
    label(h,x+54,42,engine.title(),35,'#f3f7f8',True)
    label(h,x+202,45,['16 samples   /   OptiX denoising','32 samples   /   Screen tracing'][i],22,'#bcd0de')
    label(h,x+929,42,f"{row['total']:.1f} s",32,accent,True,'rm')
    label(h,x+799,46,'90 frames',20,'#c4d1d9',False,'rm')
    src=['-threads','2','-framerate','30','-start_number','0','-i',str(CACHE/(engine+'-run')/'frames/%03d.png')]
    inputs+=src
    subprocess.run(ff+src+['-vf',convert]+output+[str(HERE/(engine+'.mp4'))],check=True)
h.line((959,17,959,71),fill='#2a414c',width=2)
head.save(CACHE/'head.png')
subprocess.run(ff+inputs+['-loop','1','-framerate','30','-i',str(CACHE/'head.png'),'-filter_complex','[0:v][1:v]hstack=inputs=2[ab];[2:v][ab]vstack=inputs=2:shortest=1,'+convert+'[v]','-map','[v]']+output+[str(HERE/'comparison.mp4')],check=True)
still=Image.new('RGB',(1920,728))
still.paste(head)
for i,engine in enumerate(['cycles','eevee']):
    still.paste(Image.open(CACHE/(engine+'-run')/'frames/020.png'),(i*960,88))
still.save(HERE/'comparison.png')
