"""Public synthetic checks. Run with python onset_tests.py from the app directory."""
import studio
import onset
import pandas as pd
from pathlib import Path
from copy import deepcopy

def rejected(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('Expected an invalid start to be rejected')

def gates():
    for value in (False,True,None,-1,0,2.1,7,'1'):
        rejected(onset.request,dict(startMode='manual',startFrame=value),10)
    for mode in ('auto','suggested','unknown'):
        rejected(onset.request,dict(startMode=mode,startFrame=1),10)
    assert onset.request(dict(startFrame=6),10)==('manual',6)
    table=pd.DataFrame([dict(areaFrac=.18,nObjects=100,gapMeanDiam_px=6,
        background28=dict(qc='Pass',enabled=True),isAnaFinal=False,
        noStartSafetyTriggered=True) for i in range(15)])
    rows=[dict(v=[a,b]+[None]*9+[100],background={'qc':'Pass'})
          for a,b in zip([1,3,7,12,13]+[18]*9+[19],[1,2,3,4,5]+[6]*10)]
    assert onset.choose(table,rows,{},2.5)==dict(mode='auto',frame=None,seconds=None,automatic=None,suggestion=6)
    assert onset.choose(table,rows,dict(startMode='suggested'),2.5)['seconds']==2
    assert onset.choose(table,rows,dict(startFrame=1),2.5)['seconds']==0
    assert onset.choose(table,rows,dict(startFrame=3),2.5)['seconds']==.8
    for field in ('hugeGapFlag','hardBadMaskFlag','sparseMaskMorphologyFiltered'):
        assert onset.suggest(table.assign(**{field:True}),rows) is None
    for bg in (dict(qc='Pass',enabled=False),dict(qc='Review',enabled=True)):
        assert onset.suggest(table.assign(background28=[bg]*15),rows) is None
    for k in (0,1,11):
        bad=deepcopy(rows)
        for t,r in enumerate(bad):
            r['v'][k]=100+t if k==11 else 5
        assert onset.suggest(table,bad) is None
    assert onset.suggest(table,rows[:1]*5+rows[-10:]) is None
    flat=rows[-1:]*15
    rejected(onset.choose,table,flat,dict(startMode='suggested'),1)
    rejected(onset.choose,table,flat,dict(startFrame=6),1)
    table.loc[2:,'isAnaFinal']=True
    assert onset.choose(table,rows,{},1)['suggestion'] is None
    rows[2]['background']['qc']='Withheld'
    rejected(onset.choose,table,rows,dict(startFrame=3),1)
    print('PASS selection and suggestion guards')

def end_to_end():
    cfg=dict(method='embio',input='video',practice=True,crop=70,darkRegions=True,cleanup=True)
    clip=[Path('web/Samples/Dense.mp4').read_bytes()]
    result=studio.run('movie',clip,dict(cfg,startMode='manual',startFrame=3))
    assert result['meta']['analysisStart']['frame']==3
    for i,r in enumerate(result['rows']):
        assert all((r['v'][j] is None)==(i<2) for j in (5,6,13,14))
        assert r['gapQC']==('Withheld' if i<2 else 'Review')
    flat=[Path('web/Samples/Dense.png').read_bytes()]*10
    rejected(studio.run,'movie',flat,dict(cfg,input='images',fps=1,startFrame=3))
    print('PASS video window and flat recording')

if __name__=='__main__':
    gates()
    end_to_end()
