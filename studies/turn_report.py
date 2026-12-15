"""Bundle the three locked CAD builds and compare matched trial records offline."""
import base64,csv,json,subprocess,zipfile,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1]
out=root/'studies/turn'
runs=root/'sim/runs'
names=['Split slopes','Steep heel','Rear guide']
text=['4.45° lower race and 2.25° upper race. The steeper return helps the lower queue start moving. The shallower feed reduces pressure on the can at the turn.','The last section of each lower lip rises at 11.5° from x = 356 mm. This helps can 7 move forward. The divider ends at 350 mm and leaves 6 mm extra clearance for a 58 mm can.','A 16 mm guide spans the rear opening to limit skew. The divider extends 3 mm farther to delay release. The remaining extra clearance is 3 mm.']
def embed(f,mime):
    return 'data:'+mime+';base64,'+base64.b64encode(f.read_bytes()).decode()
def panel(title,body):
    return f'<section><h2>{title}</h2>{body}</section>'
page="""<!doctype html><html lang="en"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ribbon · Turnaround trials</title><style>
body{font:17px/1.55 system-ui;background:#faf9f5;color:#133d41;max-width:1100px;margin:auto;padding:4vw}section{border-top:1px solid #bccacc;padding:1.4rem 0}h1,h2{line-height:1.06;letter-spacing:-.04em}h1{font-size:clamp(2rem,5vw,4rem)}h2{font-size:1.8rem}small{font:bold 14px monospace;color:#ac420d}p{max-width:78ch}.grid,.pair{display:grid;grid-template-columns:repeat(3,1fr);gap:1.2em}.pair{grid-template-columns:repeat(2,1fr)}img,video{width:100%;border-radius:10px}figure{margin:0;min-width:0}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{padding:.65em .25em;text-align:left;border-bottom:1px solid #c7d1cb}tr.best{background:#d8efe5}button{font:bold 15px system-ui;border:0;padding:.7em;background:#13575b;color:white;cursor:pointer;border-radius:6px;margin-bottom:1em}@media(max-width:720px){.grid,.pair{grid-template-columns:1fr}table{font-size:12px}}
</style><small>100PLUS &nbsp; / &nbsp; RIBBON &nbsp; / &nbsp; STUDY 04</small><h1>Print v9 first</h1><p>The steep heel and rear guide tied overall. The simpler v9 cleared every full-rack pickup and leaves more room at the turn. Choose v10 if two consecutive pickups matter more.</p>"""
cards=''
rows=''
inputs={}
counts={}
for n in range(8,11):
    d=root/f'revision{n}'
    cards+=f'<figure><img alt="Turnaround of v{n}" src="{embed(d/"turn.png","image/png")}"><h3>v{n} · {names[n-8]}</h3>{text[n-8]}</figure>'
    notes=(root/'revision5/Assembly.md').read_text().split('## Checks')[0].replace('v5 · Internal joint',f'v{n} · {names[n-8]}').replace('158.5 mm','163.5 mm')
    notes+='\n## Turnaround\n\n'+text[n-8]+'\n\nUse both prints from this version. Print orientation is already set. Use a brim on the tall front if needed and check local overhangs in the slicer. The 3D reference cans are for clearance checks only. This design has not been physically printed or load tested.\n'
    with zipfile.ZipFile(out/f'v{n}.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in ['Dispenser.sc','Dispenser.json','Dispenser.glb','empty.png','turn.png','print/Front.stl','print/Turnaround.stl']:
            z.write(d/f,f)
        z.writestr('Assembly.md',notes)
    scores=[]
    for suffix in ['','fresh']:
        folder=runs/f'v{n}{suffix}'
        audit=list(csv.DictReader((folder/'audit.csv').open()))
        assert len(audit)==183 and all(r['status']=='pass' for r in audit if r['id'].endswith('000'))
        for r in audit:
            c=json.loads((folder/r['id']/'case.json').read_text())
            assert c.pop('cad')['sha256']==hashlib.sha256((d/'Dispenser.sc').read_bytes()).hexdigest()
            assert c==inputs.setdefault((suffix,r['id']),c)
        scores.append([sum(r['status']=='pass' for r in audit if r['id'].startswith(s) and not r['id'].endswith('000')) for s in 'ABC'])
    total=[sum(t) for t in zip(*scores)]
    counts[n]=scores
    rows+=f'<tr class="{"best" if n==9 else ""}"><th>v{n}</th>'+''.join(f'<td>{x}/120</td>'for x in total)+f'<th>{sum(total)}/360</th></tr>'
print(counts)
assert counts=={8:[[59,53,60],[57,50,59]],9:[[59,60,59],[56,60,59]],10:[[60,59,60],[54,60,60]]}
page+=panel('Matched randomized sequences','<table><tr><th>Build</th><th>Load 4 onto 5</th><th>Take 1 of 13</th><th>Take 2 of 8</th><th>Total</th></tr>'+rows+'</table><p>Each scenario uses 60 variations from seed 100325 and 60 fresh variations from 100326. All 18 nominal controls passed separately. On the original inputs the earlier flat v6 cleared 37/60 full racks. The same inputs gave 53/60 on v8, 60/60 on v9 and 59/60 on v10. The fresh set gave 50, 60 and 60 full-rack passes respectively.</p><p>Across all three tasks, v9 cleared 178/180 original and 175/180 fresh sequences. The corresponding counts for v10 were 179 and 174. The results are paired and share inputs across scenarios. They are not field reliability estimates.</p>')
page+=panel('Three iterations','<div class="grid">'+cards+'</div>')
page+='<h2>Recorded replays</h2><p>MuJoCo side views at 50 fps. The darker dashed line follows the inclined seam. Orange highlights cans 6–8. The two videos start at setup and end independently.</p>'
for title,descr,ids in [
    ('Full rack · B-002','v8 leaves a gap behind can 6. The steeper heel clears the same input on v9.',['v8-B-002','v9-B-002']),
    ('Loading · A-047','Can 6 skews by almost 10° on v9. It clears on v10.',['v9-A-047','v10-A-047']),
    ('Two pickups · C-015','Can 8 rests against can 7 and the divider on v9. Both pickups complete on v10.',['v9-C-015','v10-C-015']),
    ('Full rack · B-030','On v10 the next can remains near x = 90 mm against the front brace. The rear cans remain in contact too. These contacts alone cannot identify the cause.',['v9-B-030','v10-B-030']),
    ('Fresh loading failures','Different trials. The v9 can skews near the joint. The incoming v10 can stalls at the top of the turn.',['v9fresh-A-050','v10fresh-A-045']),
    ('Fresh gap failures','Different trials. The second pickup leaves a 15.5 mm gap on v9. On v10 the next load stops on the upper ramp.',['v9fresh-C-047','v10fresh-A-044'])]:
    body='<p>'+descr+'</p><button onclick="this.parentElement.querySelectorAll(\'video\').forEach(v=>{v.currentTime=0;v.play()})">Replay both</button><div class="pair">'
    for id in ids:
        v,k=id.split('-',1)
        f=out/(id+'.mp4')
        probe=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_streams','-of','json',f]))['streams'][0]
        r=json.loads((runs/v/k/'result.json').read_text())
        assert probe['avg_frame_rate']=='50/1' and abs(float(probe['duration'])-r['seconds'])<.041
        body+=f'<figure><b>{v} · {k}</b> · {r["status"].replace("_"," ")}<video playsinline muted controls preload="metadata" src="{embed(f,"video/mp4")}"></video></figure>'
    page+=panel(title,body+'</div>')
page+=panel('Before printing','''<p>The assembled rack is 418 × 152 mm with an approximate loaded height of 163.5 mm. The largest recorded height was 163.7 mm. Check handling room carefully against the 165 mm limit. Print both pieces seam down. The v9 front is about 301 mm tall. Two Ø2 × 12 pins locate the upper joint and two M4 × 30 button heads clamp the base.</p>
<p>All runs used a 0.125 ms timestep. Each action had 8 seconds to form an ordered queue with no gap above 5 mm and stay below 40 mm/s for 0.4 s with the next can at pickup. The model inserts new cans at the frontmost upper design station and removes settled cans instantly. It excludes hand clearance, liquid slosh, flex and printing defects.</p>
<p>The v9 collision model approximated the rear centre web as a slightly higher slope than the CAD. It had no contact at 179,016 saved poses. Between-sample contact cannot be excluded. The v10 model uses the CAD web slope. This comparison includes several changes together.</p>''')
(out/'Comparison.html').write_text(page+'</html>')
with zipfile.ZipFile(out/'Trial-records.zip','w',zipfile.ZIP_DEFLATED) as z:
    for n in ['8','9','10']:
        for suffix in ['','fresh']:
            v='v'+n+suffix
            for f in ['audit.csv','report.html','config.json','versions.json']:
                z.write(runs/v/f,v+'/'+f)
    z.write(out/'Comparison.html','Comparison.html')
