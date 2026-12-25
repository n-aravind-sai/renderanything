from measure import HERE
import json,base64,csv
data=HERE/'measurements'
rows=json.loads((data/'summary.json').read_text())
def chart(engine,color):
    times=[json.loads(s) for s in (data/engine/'time.jsonl').read_text().splitlines()]
    start=times[0]['start']
    series=[[float(v) for v in r] for r in list(csv.reader((data/engine/'cpu.csv').open()))[1:]]
    series=[(t-start,b,s) for t,b,s in series if 0<=t-start<=rows[engine]['elapsed']]
    svg='<svg viewBox="0 0 470 181" role="img" aria-label="'+engine+' CPU use over time">'
    def x(t):return 43+t*7.7
    def y(p):return 144-1.22*p
    svg+=f'<rect x="43" y="22" width="{x(times[0]["seconds"])-43}" height="122" fill="{color}" opacity=".08"/>'
    for p in (0,50,100):
        svg+=f'<path d="M43 {y(p)}H453" stroke="#30404e"/><text x="35" y="{y(p)+4}" text-anchor="end">{p}%</text>'
    for t in range(0,51,10):svg+=f'<text x="{x(t)}" y="168" text-anchor="middle">{t}s</text>'
    for i,c in [(2,'#a6b3bf'),(1,color)]:
        pts=' '.join(f'{x(s[0]):.2f},{y(s[i]):.2f}' for s in series)
        svg+=f'<polyline points="{pts}" stroke="{c}" fill="none" stroke-width="2.1"/>'
    return svg+'</svg>'
table=''
for name,key,fmt in [('All 90 frames','total','.2f'),('First frame','first','.2f'),('Mean, frames 2–90','steady','.3f'),('Blender CPU average','proc','.1f'),('Blender CPU after first frame','cpu_after','.1f'),('Blender CPU peak','peak_proc','.1f'),('System CPU average','system','.1f'),('System CPU peak','peak_system','.1f'),('GPU start temperature','start_temp','d'),('GPU peak temperature','peak_temp','d'),('Peak GPU memory in use','peak_vram',',d')]:
    unit=' s' if key in ['total','first','steady'] else ' °C' if 'temp' in key else ' MiB' if key=='peak_vram' else '%'
    table+='<tr><td>'+name+'</td>'+''.join('<td>'+format(row[key],fmt)+unit+'</td>' for row in rows.values())+'</tr>'
movie=base64.b64encode((HERE/'comparison.mp4').read_bytes()).decode()
page=(HERE/'report.template.html').read_text(encoding='utf8')
(HERE/'V100-report.html').write_text(page.replace('@table',table).replace('@cycles',chart('cycles','#6de3d9')).replace('@eevee',chart('eevee','#ffc071')).replace('@movie',movie),encoding='utf8')
