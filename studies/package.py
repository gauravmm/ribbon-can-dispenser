"""Stage the two CAD packages, verified videos, all replays and result tables."""
from pathlib import Path
import json,csv,zipfile,shutil,subprocess
root=Path(__file__).resolve().parents[1]
out=root/'studies/output'
out.mkdir(exist_ok=True)
shutil.copy(root/"studies/flat/index.html",out/"index.html")
sim=root/'sim'
for f in ['three.module.min.js','three.core.min.js','OrbitControls.js','BufferGeometryUtils.js','GLTFLoader.js','three-license.txt']:
    shutil.copy(root/'review'/f,out/f)
shutil.copy(sim/'first.json',out/'inputs.json')
for v in ['6','7','7fine']:
    runs=sim/'runs'/('v'+v)
    shutil.copy(runs/'report.html',out/f'v{v}-replay.html')
    shutil.copy(runs/('results.csv' if v=='7fine' else 'audit.csv'),out/f'v{v}.csv')
    if v=='7fine':continue
    folder=root/('revision'+v)
    title='v6 · Flat pickup' if v=='6' else 'v7 · R29 pickup'
    notes=(root/'revision5/Assembly.md').read_text()
    notes=notes.replace('Ribbon v5 · Internal joint','Ribbon '+title).split('From revision5')[0]
    notes+='\nUse Dispenser.sc for editing and the two files in print for slicing. SolidCraft command input is in Dispenser.json. The printed assembly has two parts. Both versions use the same rear geometry.\n'
    with zipfile.ZipFile(out/f'v{v}.zip','w',zipfile.ZIP_DEFLATED) as z:
        for f in ['Dispenser.sc','Dispenser.json','print/Front.stl','print/Turnaround.stl','pickup.png','empty.png']:
            z.write(folder/f,f)
        z.writestr('Assembly.md',notes)
    for f in ['Dispenser.glb','pickup.png','empty.png']:shutil.copy(folder/f,out/f'v{v}-{f}')
    for id in ['A-000','B-002','B-040','C-019','B-049','B-059']:
        video=out/f'v{v}-{id}.mp4'
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',video]))['streams'][0]
        duration=json.loads((runs/id/'result.json').read_text())['seconds']
        assert probe['avg_frame_rate']=='50/1' and abs(float(probe['duration'])-duration)<.041,(id,duration,probe['duration'])
        subprocess.run(['ffmpeg','-loglevel','error','-y','-sseof','-0.08','-i',video,'-frames:v','1',video.with_suffix('.jpg')],check=True)
with zipfile.ZipFile(out/'study03.zip','w',zipfile.ZIP_DEFLATED) as z:
    for glob in ['*.py','ribbon[67].json','ribbon1.json','ribbon2.json','cases.json','viewer.html','requirements.txt','first.json','paired*.sh','README.md']:
        for f in sim.glob(glob):z.write(f,'sim/'+f.name)
    for f in ['revision6/build.py','revision6/assembled.json','revision6/export.json','revision3/sweep.py','revision3/check.py','revision4/check_webs.py','revision5/check_joint.py','revision6/Dispenser.json','revision7/Dispenser.json','checkpoints/v5/Dispenser.sc','Makefile']:
        z.write(root/f,f)
