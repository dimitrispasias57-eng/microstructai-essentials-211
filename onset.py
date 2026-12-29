"""Choose an analysis window for Automatic EMBIO. Positions are 1-based."""
import math
import numpy as np

def request(config,n):
    frame=config.get('startFrame')
    mode=config.get('startMode','manual' if frame is not None else 'auto')
    if mode not in ('auto','suggested','manual'):
        raise ValueError('Choose automatic, suggested or manual start.')
    if mode=='manual':
        if type(frame) is not int or frame<1 or frame>n-4:
            raise ValueError('Select a whole frame number with at least five frames remaining, including that frame.')
    elif frame is not None:
        raise ValueError('Clear the manual frame for automatic or suggested start.')
    return mode,frame

def valid(r):
    return (r['background28']['qc']=='Pass' and r['background28']['enabled']
        and not any(r.get(k,False) for k in ('hugeGapFlag','hardBadMaskFlag','sparseMaskMorphologyFiltered'))
        and .03<=r['areaFrac']<=.97 and r['nObjects']>=20 and r['gapMeanDiam_px']>=2)

def suggest(table,rows):
    """Find a review candidate only after the original detector abstains.
    Require a joint rise, a stable gap window, limited illumination drift and
    five subsequent frames of supporting evidence. Never assign event time.
    """
    if len(rows)<13:return None
    good=np.asarray([valid(r) for _,r in table.iterrows()])
    signal=np.asarray([[r['v'][j] for j in (0,1,11)] for r in rows],float)
    for i in range(3,min(len(rows)-9,math.ceil(.40*len(rows)))):
        x=signal[max(0,i-5):i+10]
        if not good[i:i+10].all() or not np.isfinite(x).all():continue
        area,texture,light=x.T
        if np.ptp(light)>max(3.,.05*np.median(light)):continue
        if np.ptp(area[-10:-5])>4:continue
        if np.ptp(area[-10:])<1e-6 and np.ptp(texture[-10:])<1e-6:continue
        if np.min([np.median(area[-10:-5]),np.median(area[-5:])])<np.median(area[:-10])+4:continue
        if np.min([np.median(texture[-10:-5]),np.median(texture[-5:])])<max(np.median(texture[:-10])+1,1.3*np.median(texture[:-10])):continue
        if ((np.diff(area[:-9])>.25)&(np.diff(texture[:-9])>.05)).sum()<2:continue
        return i+1
    return None

def choose(auto,rows,config,fps):
    mode,frame=request(config,len(rows))
    positions=np.flatnonzero(auto['isAnaFinal'].fillna(False))
    standard=int(positions[0])+1 if len(positions) else None
    candidate=None
    if standard is None and auto['noStartSafetyTriggered'].fillna(False).all():
        candidate=suggest(auto,rows)
    if mode=='suggested' and candidate is None:
        raise ValueError('No supported alternative start was found. Review the recording or choose automatic.')
    start={'auto':standard,'manual':frame,'suggested':candidate}[mode]
    if mode!='auto':
        if rows[start-1]['background']['qc']=='Withheld':
            raise ValueError('That frame failed background QC. Inspect the mask and choose another frame.')
        portion=[r for r in rows[start-1:] if r['background']['qc']!='Withheld']
        if len(portion)<5:raise ValueError('The selected interval needs at least five frames passing background screening or flagged for review.')
        if np.ptp([r['v'][0] for r in portion])<1e-6 and np.ptp([r['v'][1] for r in portion])<1e-6:
            raise ValueError('The selected interval is flat. A start frame cannot establish aggregation in an unchanged field.')
    return dict(mode=mode,frame=start,seconds=(start-1)/fps if start else None,automatic=standard,suggestion=candidate)

def describe(info,n):
    f=info['frame']
    if info['mode']=='auto':
        msg=(f"Automatic analysis starts at frame {f} ({info['seconds']:.4g} s)." if f else 'The standard detector found no start.')
        if info['suggestion']:
            msg+=f" Frame {info['suggestion']} is a possible analysis start based on rising gap coverage and contrast. It has not been applied."
    else:
        source='Manual' if info['mode']=='manual' else 'Suggested'
        original='frame '+str(info['automatic']) if info['automatic'] else 'none'
        msg=f"{source} analysis start at frame {f} ({info['seconds']:.4g} s). Original automatic start was {original}. {n} AggIndex values available for review. Scores depend on the chosen window."
    return msg+' The start selects an analysis window. Biological onset remains unverified.'
