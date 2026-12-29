"""Run from the application directory. No private input is required."""
import studio
import json,base64,io,zipfile,csv
from pathlib import Path
import numpy as np,pandas as pd
from PIL import Image
from geometry29 import recover


def test_gate():
    def case(n=9,change=None):
        data=[dict(areaFrac=.22+i/500,nObjects=125,noStartSafetyTriggered=True,isAnaFinal=False,
                   background28=dict(qc='Pass',enabled=True,diam_raw=9.,xi_raw=4.,diam_reason='before stable start',xi_reason='before stable start')) for i in range(n)]
        if change:change(data)
        extra=[[[None]*6,'Withheld',''] for _ in data]
        return recover(pd.DataFrame(data),extra)
    assert all(v==[None,None,4,9,None,None] and status=='Withheld' for v,status,_ in case())
    assert all(not any(r[0]) for r in case(4))
    for k,v in [('isAnaFinal',True),('noStartSafetyTriggered',False),('nObjects',2),('hugeGapFlag',True),('areaFrac',.77),('sparseMaskMorphologyFiltered',True),('hardBadMaskFlag',True)]:
        assert all(not any(r[0]) for r in case(change=lambda a:a[4].update({k:v})))
    for k,v in [('enabled',False),('qc','Review'),('qc','Withheld'),('diam_raw',None)]:
        assert all(not any(r[0]) for r in case(change=lambda a:a[4]['background28'].update({k:v})))
    assert case(change=lambda a:a[4]['background28'].update(xi_raw=None))[4][0][2:4]==[None,9]
    print('PASS onset and morphology guards')

def masks(d):
    z=zipfile.ZipFile(io.BytesIO(base64.b64decode(d['downloads']['evidence'])))
    assert z.testzip() is None
    ids=list(csv.DictReader(io.StringIO(z.read('dark-labels.csv').decode())))
    assert len(ids)==len(d['rows'])
    for j,(r,row) in enumerate(zip(d['rows'],ids),1):
        a=np.array(Image.open(io.BytesIO(z.read(row['label_map']))))
        b=np.array(Image.open(io.BytesIO(z.read(f'dark/{j:03}.png'))))
        assert np.array_equal(a>0,b>0) and a.dtype.itemsize>=2
        sizes=np.bincount(a.ravel())[1:]
        frac,count,diam,area=r['v'][d['meta']['dark_index']:d['meta']['dark_index']+4]
        if count is None:
            assert r['darkQC']=='Low contrast' and len(sizes)==0 and not row['regions']
        else:
            assert np.isclose(frac,(a>0).mean()*100) and count==int(row['regions'])==len(sizes)
            assert all((sizes>=26)&(sizes<=360))
            if count:assert np.isclose(2*np.mean(np.sqrt(sizes/np.pi)),diam) and np.median(sizes)==area
    print('PASS numbered masks',len(ids))
if __name__=='__main__':
    test_gate()
    d=json.loads(Path('web/examples/Dense.json').read_bytes())
    masks(d)
    f=Path('web/Samples/Dense.png').read_bytes()
    for data in ([f]*10,[studio.b.native.png_bytes(np.full((480,640),150,np.uint8))]*6):
        result=studio.run('movie',data,dict(method='embio',input='images',fps=1,crop=70,darkRegions=True,cleanup=True,practice=True))
        masks(result)
        rows=result['rows']
        print('QC',result['meta'].get('noRiseNote'),rows[-1]['background'],rows[-1]['v'][:15])
        assert all(r['v'][5] is None for r in rows)
        if data[0]==f:assert all(r['v'][4] and r['v'][12] and r['background']['geometryReview'] for r in rows)
        else:assert all(r['v'][4] is None and r['v'][12] is None for r in rows)
    print('PASS no-rise and low-contrast end-to-end')
