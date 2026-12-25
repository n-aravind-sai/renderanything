"""Package and verify the workshop clip after a full, monitored run."""
from statistics_report import HERE,WORK,summarize
from pathlib import Path
from PIL import Image
import json,subprocess,shutil,base64,os,csv

def ffmpeg():
    return next((Path.home()/'AppData/Local/Microsoft/WinGet/Packages').glob('Gyan.FFmpeg_*/ffmpeg-*/bin/ffmpeg.exe'),'ffmpeg')

def encode():
    video=HERE/'workshop.mp4'
    for i in range(150):
        with Image.open(WORK/'frames'/f'{i:03}.png') as im:
            assert im.size==(1080,1920)
            im.verify()
    shutil.copyfile(WORK/'frames/056.png',HERE/'workshop.png')
    subprocess.run([str(ffmpeg()),'-loglevel','error','-y','-filter_threads','2','-threads','2','-framerate','30',
        '-start_number','0','-i',str(WORK/'frames/%03d.png'),'-frames:v','150','-an',
        '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','fast',
        '-threads','4','-crf','14','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709',str(video)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(video)]))
    st=probe['streams'][0]
    assert len(probe['streams'])==1
    assert [st['width'],st['height'],st['avg_frame_rate'],int(st['nb_read_frames']),float(st['duration'])]==[1080,1920,'30/1',150,5.]
    assert st['codec_name']=='h264'
    (HERE/'measurements'/'decode.json').write_text(json.dumps(st,indent=2))
    review=WORK/'decoded'
    review.mkdir(exist_ok=True)
    subprocess.run([str(ffmpeg()),'-y','-v','error','-xerror','-threads','2','-filter_threads','2','-i',str(video),
        '-vf','scale=270:480:flags=lanczos','-threads','2','-start_number','0',str(review/'%03d.png')],check=True)
    print('Verified',video,st['nb_read_frames'],st['duration'],flush=True)

def report(stat,frames):
    page=(HERE/'template.html').read_text(encoding='utf8')
    html=page.replace('@DATA',json.dumps(dict(stats=stat,frames=frames),separators=(',',':')))
    preview=WORK/'report-preview.mp4'
    subprocess.run([str(ffmpeg()),'-v','error','-y','-threads','2','-i',str(HERE/'workshop.mp4'),
        '-vf','scale=540:960:flags=lanczos','-c:v','libx264','-crf','15','-preset','fast','-threads','3',
        '-g','15','-movflags','+faststart',str(preview)],check=True)
    html=html.replace('@VIDEO',base64.b64encode(preview.read_bytes()).decode('ascii'))
    (HERE/'workshop-report.html').write_text(html,encoding='utf8')

if __name__=='__main__':
    stat,frames=summarize(True)
    print(json.dumps(stat,indent=2),flush=True)
    encode()
    report(stat,frames)
