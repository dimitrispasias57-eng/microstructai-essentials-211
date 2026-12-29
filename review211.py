"""Second-stage reporting filters. Never overwrite upstream QC or rescale the original scores."""
from contextvars import ContextVar
import hashlib,json,math
from statistics import median
import numpy as np
from PIL import Image
import base64,io
current=ContextVar('report_settings',default=None)

def controlled(run,mode,files,c,review=None):
    cfg=dict(c);settings=cfg.pop('report',{}) or {}
    if not isinstance(settings,dict):raise ValueError('Check report settings.')
    token=current.set((settings,cfg))
    try:return run(mode,files,cfg,review)
    finally:current.reset(token)

def number(x,lo,hi):
    if type(x) not in (int,float) or not lo<=x<=hi:raise ValueError('Check the QC threshold range.')
    return x

def apply(d):
    rows=d['rows'];n=len(rows);meta=d['meta'];view=meta.get('view')
    if not current.get() or n<2 or d['mode'] not in ('movie','track','pro'):return
    opt,c=current.get()
    first=opt.get('first',1);last=opt.get('last',n);skip=opt.get('skip',[])
    if type(first)!=int or type(last)!=int or not 1<=first<=last<=n:raise ValueError('Check first and last observations.')
    if not isinstance(skip,list) or any(type(i)!=int or not 1<=i<=n for i in skip):raise ValueError('Invalid exclusion.')
    floor=number(opt.get('contrast',0),0,255)
    ceiling=number(opt.get('loss',100),0,100)
    low=number(opt.get('minArea',0),0,100);high=number(opt.get('maxArea',100),low,100)
    minCount=number(opt.get('count',0),0,100000)
    names=[v[0] for v in d['cols']]
    gap='Gap coverage' in names and 'AggIndex' in names
    area=next((names.index(k) for k in ('Coverage','Gap coverage','Cell coverage') if k in names),None)
    count=next((names.index(k) for k in ('Region count','Gap count','Detected regions','Cell candidates') if k in names),None)
    blocked=set()
    for i,r in enumerate(rows,1):
        reasons=[];b=r.get('background',{})
        if i<first or i>last:reasons.append('outside selected window')
        if d.get('history') and d['history'][i-1]['action']=='Excluded':reasons.append('excluded at mask review')
        if i in skip:reasons.append('manual exclusion')
        if opt.get('passOnly') and r['status']!='Pass':reasons.append('Pass only')
        if b.get('qc')=='Withheld' and opt.get('strictBG'):reasons.append('background failure')
        if b and (b.get('removed_pct') or 0)>ceiling:reasons.append('background removal above limit')
        if floor and r['pics']:
            im=Image.open(io.BytesIO(base64.b64decode(r['pics'][0].split(',')[1]))).convert('L')
            if np.ptp(np.percentile(np.asarray(im),[1,99]))<floor:reasons.append('preview contrast below limit')
        if area is not None and r['v'][area]!=None and not low<=r['v'][area]<=high:reasons.append('coverage outside limits')
        if count is not None and (r['v'][count] or 0)<minCount:reasons.append('too few objects')
        if not any(x is not None for x in r['v']):reasons.append('no usable values')
        if reasons:
            blocked.add(i);r['status']='Withheld';r['v']=[None]*len(names)
            r['note']='Excluded: '+', '.join(reasons)+'. '+r['note']
            if view=='embio':r.update(gapQC='Withheld',motionQC='Withheld',darkQC='Withheld')
        r['filter']=', '.join(reasons) or 'Original QC'
    if len(blocked)==n and opt:raise ValueError('All observations would be excluded. Reset the filters or choose a wider window.')
    for i in blocked:
        if i<n and d['mode']=='track':
            for j,k in enumerate(names):
                if k in ('Centroid step','Centroid speed'):rows[i]['v'][j]=None
        if i>1 and view=='embio':
            prev=rows[i-2]
            for k in meta['motion_indices']:prev['v'][k]=None
            prev['motionQC']='Withheld';prev['note']+=' Motion pair touches excluded frame.'
    meta['reportQC']=dict(first=first,last=last,skip=skip,passOnly=bool(opt.get('passOnly')),contrast=floor,loss=ceiling,minArea=low,maxArea=high,count=minCount,strictBG=bool(opt.get('strictBG')))
    msg=f'Report window {first}-{last}. {len(blocked)} of {n} observations excluded. Original timestamps and score normalization retained. Source overlays and evidence ZIPs show original detections.'
    if blocked:
        d.pop('timing',None)
        d['notes']=[x for x in d['notes'] if not x.startswith(('t10 =','t50 =','t90 ='))]
        d['notes'].insert(0,'Counts in original detector notes describe the full input. Use Results for the retained observations. Half-time is withheld after exclusions.')
    d['notes'].insert(0,msg)
    if view=='pro':groups(d)
    if gap:interpret(d,c,opt,blocked)
    reasons=[['Observation','Decision','Status','Metric','Value','Reason']]
    for i,r in enumerate(rows,1):
        b=r.get('background',{})
        for k,name in enumerate(names):
            v=r['v'][k]
            why=r['filter'] if i in blocked else 'Available' if v is not None else (
                b.get('xi_reason') if name.startswith('Correlation length') else
                b.get('diam_reason') if name.startswith('Mean gap diameter') else
                r.get('motionQC') if k in meta.get('motion_indices',[]) else
                'No eligible start, outside the score window or gap QC withheld. '+r['note'] if name in ('AggIndex','PTI','SASI','GapScore') else
                'Undefined or component QC withheld. '+r['note'])
            reasons.append([i,r['filter'],r['status'],name,v,str(why or r['note'])[:430]])
    d['metricQC']=reasons

def groups(d):
    rows=d['rows'];meta=d['meta']
    output=[['Set','Metric','N','Mean','Median','SD','Min','Max','Slope per second']]
    for g in dict.fromkeys(r['set'] for r in rows):
        for j,(name,u,_) in enumerate(d['cols']):
            pairs=[(r['t'],r['v'][j]) for r in rows if r['set']==g and r['v'][j] is not None]
            x=np.array([v for t,v in pairs])
            slope=float(np.polyfit([t for t,v in pairs],x,1)[0]) if g=='Frame' and len(x)>1 and j!=25 else None
            stats=[float(x.mean()),float(np.median(x)),float(x.std()),float(x.min()),float(x.max())] if len(x) else [None]*5
            if j==25:stats=[None,None,None,*stats[3:]]
            output.append([g,name+' '+u,len(x),*stats,slope])
    d['sets']=output
    if meta['design']=='series':
        value=output[1][-1]
        if value is not None:d['notes'].insert(0,f'Coverage slope {value:.4g} percentage points per second. Linear fit over retained times.')
    if meta['design']=='groups':
        for r in output[1:]:
            if r[1]=='Coverage %':d['notes'].insert(0,f"Set {r[0]}: {r[2]} retained, mean coverage {r[3]} percent.")
    d['objects']=[d['objects'][0]]+[x for x in d['objects'][1:] if x[0] in {r['label'] for r in rows if r['v'][0]!=None}]

def interpret(d,c,opt,blocked):
    rows=d['rows'];meta=d['meta'];n=len(rows);names=[x[0] for x in d['cols']]
    idx=names.index('Gap coverage');ai=names.index('AggIndex')
    eligible=[r for r in rows if r['v'][idx] is not None and (r.get('background') or {}).get('qc')!='Withheld']
    scores=sum(r['v'][ai]!=None for r in rows)
    state=meta.get('analysisStart',{})
    signal=[r['v'][idx] for r in eligible]
    noRise=bool(rows[0].get('background',{}).get('noRise')) or ('automatic' in state and not state['automatic'])
    if len(signal)<5:status='Insufficient usable images'
    elif np.ptp(signal)<=.1:status='Stable gap coverage · no measurable rise'
    elif noRise:status='No automatic rise detected'
    elif scores>=3 and (state.get('automatic') or not state) and median(signal[-3:])-median(signal[:3])>.1:status='Rise detected in gap signal'
    else:status='Inconclusive'
    d['interpretation']=status
    d['notes'].insert(0,status+'. Image trend only. Stable coverage cannot establish absence of aggregation. Manual starts select a window only.')
    image=Image.open(io.BytesIO(base64.b64decode(rows[0]['pics'][0].split(',')[1])))
    key=[meta.get('view'),n,image.size,meta.get('fps'),c.get('profile','original'),float(c.get('crop',70)),bool(c.get('cleanup',True)),bool(c.get('compact')),meta['reportQC'],meta['sha256'][-1] if c.get('presetOK') else None]
    signature=hashlib.sha256(json.dumps(key,sort_keys=True).encode()).hexdigest()
    numbers=[r['v'][idx] if r.get('background',{}).get('qc')!='Withheld' else None for r in rows]
    if n<6 or any(v is None for v in numbers[:3]+numbers[-3:]):
        if opt.get('reference'):raise ValueError('Calibration needs three retained frames at each end and at least six observations.')
        return
    baseline=median(numbers[:3]);delta=median(numbers[-3:])-baseline
    ref=dict(format='Essentials211-gap-v1',match=signature,delta=delta,noise=float(np.std(signal)),source=hashlib.sha256(json.dumps(meta['sha256']).encode()).hexdigest(),practice=bool(d['demo']))
    d['reference']=ref
    pair=opt.get('reference')
    if not pair:return
    if not isinstance(pair,dict) or not pair.get('confirmed'):raise ValueError('Confirm matching acquisition settings and independent references.')
    seen={ref['source']}
    def read(q):
        if not isinstance(q,dict) or q.get('format')!=ref['format'] or q.get('match')!=signature or q.get('practice')!=ref['practice']:raise ValueError('Use controls from the same mode, dimensions, frame count, timing, crop, filters and practice status.')
        source=q.get('source')
        if not isinstance(source,str) or len(source)!=64 or source in seen:raise ValueError('Use independent sample and control files.')
        seen.add(source)
        return number(q.get('delta'),-100,100),number(q.get('noise'),0,100)
    neg,noise=read(pair.get('negative'));pos=None
    if pair.get('positive'):
        pos,_=read(pair['positive'])
        if pos-neg<=max(.1,2*noise):raise ValueError('Control separation is too small or reversed. Check controls and negative variability.')
    adjusted=delta-neg
    pct=100*adjusted/(pos-neg) if pos!=None else None
    reliability='Low · negative drift' if abs(neg)>max(.1,noise) else 'Limited · no positive control' if pos==None else 'Separated controls · unvalidated'
    meta['referenceResult']=dict(raw=delta,negative=neg,negativeSD=noise,positive=pos,adjusted=adjusted,relative=pct,confidence=reliability)
    d['calibration211']=pair
    d['notes'].insert(0,f'Gap coverage change {delta:.4g} pp minus negative {neg:.4g} pp = {adjusted:.4g} pp. '+(f'Relative to control span {pct:.4g}%. ' if pos!=None else '')+reliability+'. Medians of first and last three frames. These are exploratory recording-level changes, not calibrated AggIndex or biological percentages.')
