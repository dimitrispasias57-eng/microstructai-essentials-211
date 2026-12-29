"""Synthetic-only acceptance checks. Run with python tests211.py from project root."""
from pathlib import Path
from legacy.accepted_beta6.research.product import runtime_profile
runtime_profile.configure()
import numpy as np
from PIL import Image
import studio,io,base64,zipfile,csv
S=Path(__file__).parent/'web'/'Samples'
def run(m,fs,c,skip=[]):
    d=studio.run(m,fs,c)
    if d.get('editor'):
        review=dict(token=d['token'],count=len(d['frames']),inspected=True,code='TEST',skip=skip)
        d=studio.run(m,fs,c,review)
    assert base64.b64decode(d['downloads']['pdf']).startswith(b'%PDF')
    z=zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['xlsx'])))
    assert z.testzip() is None
    t=list(csv.reader(io.StringIO(base64.b64decode(d['downloads']['csv']).decode('utf-8-sig'))))
    assert all(len(r)==len(t[0]) for r in t)
    return d
def must_fail(f):
    try:f()
    except ValueError:return
    raise AssertionError('Expected rejection')
def fields():
    ms=[]
    for i in range(6):
        a=np.zeros((100,100),bool);a[10:20,10:20]=1;a[40:50,40:50+i*10]=1
        ms.append(studio.png(a))
    cfg=dict(method='masks',input='images',design='groups',groupA=3)
    d=run('pro',ms,cfg)
    assert d['rows'][0]['v'][1:3]==[2.,100.] and d['sets'][1][3]==3 and d['sets'][30][3]==6
    assert len(d['cols'])==29 and d['matrix'][0][0][1]==6
    d=run('pro',ms,dict(cfg,design='series',fps=2,scale=.5,report=dict(first=2,last=5,skip=[4])))
    assert d['summary'][0][0]==3 and abs(d['sets'][1][-1]-2)<1e-6
    assert d['rows'][4]['t']==2 and d['rows'][1]['v'][29]==37.5
    cfg.update(design='independent',method='dark')
    d=run('pro',[(S/'Particles.png').read_bytes()]*3,cfg,[1])
    assert d['summary'][1]==[2,7.,7.,7.] and d['rows'][1]['filter']!='Original QC'
    d=run('pro',[(S/'Groups.mp4').read_bytes()],dict(cfg,design='series',input='video'))
    assert len(d['rows'])==12 and d['meta']['fps']==2
    print('PASS structure, groups, 29 metrics, scale, skip, video, slope',flush=True)
def gaps():
    fs=[x.read_bytes() for x in sorted((S/'Onset').glob('*.png'))]
    cfg=dict(input='images',method='embio',darkRegions=True,cleanup=True,crop=70,fps=1)
    original=fs
    fs=[x.read_bytes() for x in sorted((S/'Reference'/'Positive').glob('*.png'))]
    neg=run('movie',[fs[-1]]*len(fs),cfg)
    assert neg['summary'][5][0]==0 and 'Stable' in neg['interpretation']
    pos=run('movie',fs,cfg);assert pos['reference']['delta']>1
    ref=dict(negative=neg['reference'],positive=pos['reference'],confirmed=True)
    test=fs[:];test[4]=fs[5]
    adj=run('movie',test,dict(cfg,report=dict(reference=ref)))
    assert abs(adj['meta']['referenceResult']['relative']-100)<1e-6 and adj['summary'][5][0]==0
    d=run('movie',test,dict(cfg,report=dict(reference=dict(negative=neg['reference'],confirmed=True))))
    assert d['meta']['referenceResult']['relative'] is None
    must_fail(lambda:run('movie',fs,dict(cfg,report=dict(reference=ref))))
    must_fail(lambda:run('movie',test,dict(cfg,report=dict(reference=ref,first=2))))
    w=run('movie',original,dict(cfg,startMode='manual',startFrame=9,report=dict(last=14,skip=[10])))
    assert w['summary'][5][0]==5 and w['rows'][8]['v'][2] is None
    sample=run('movie',[f.read_bytes() for f in sorted((S/'Reference'/'Test').glob('*.png'))],dict(cfg,report=dict(reference=ref)))
    print('Reference fixture',sample['meta']['referenceResult'],flush=True)
    print('PASS calibration, flat signal, reference guardrails, manual window, motion pairs',flush=True)
    for m in ['gaps','dark','aggregate','texture','piv']:
        s='Groups' if m=='aggregate' else 'Motion' if m=='piv' else 'CellField' if m=='dark' else 'Gaps'
        c=dict(method=m,input='video',profile='original' if m=='gaps' else 'local' if m=='piv' else 'raw',crop=70 if m=='gaps' else 100,diameter=28,resolved=True,polarity='dark',window=48,report=dict(first=2,last=9,skip=[4]))
        r=run('movie',[(S/(s+'.mp4')).read_bytes()],c,[2] if m in ('gaps','dark','aggregate') else [])
        assert all(all(x==None for x in r['v']) for r in (r['rows'][0],r['rows'][3],r['rows'][-1]))
        if m=='gaps':assert not any(r['rows'][2]['v'])
        print('PASS',m,flush=True)
if __name__=='__main__':fields();gaps()

