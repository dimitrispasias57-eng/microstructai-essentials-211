"""Descriptive geometry for a sequence with no detectable rise. Never sets onset."""
import math
import numpy as np

def recover(table, extra):
    if len(table)<5 or 'noStartSafetyTriggered' not in table:
        return extra
    if not table.noStartSafetyTriggered.fillna(False).all() or 'isAnaFinal' not in table or table.isAnaFinal.fillna(True).any():
        return extra
    if any(any(x is not None for x in values) for values,_,_ in extra):
        return extra
    run=[]
    for (_,r),entry in zip(table.iterrows(),extra,strict=True):
        q=r['background28']
        q['noRise']=True
        q['geometryReview']=False
        q['originalDiameter']=q['diam_reason']
        q['originalXi']=q['xi_reason']
        area=float(r['areaFrac'])
        diam=q.get('diam_raw')
        why=None
        if not q['enabled'] or q['qc']!='Pass':why='background check required'
        elif any(r.get(k,False) for k in ('hugeGapFlag','hardBadMaskFlag','sparseMaskMorphologyFiltered')):why='unreliable mask'
        elif not (.03<=area<=.97 and r['nObjects']>=20 and diam is not None and math.isfinite(diam) and diam>=2):why='insufficient geometry'
        if why:
            run.clear()
        else:
            run.append((area,q,entry))
            run=run[-5:]
        for field in ('diam_reason','xi_reason'):
            q[field]='No rise · '+(why or 'waiting for five consistent masks')
        if len(run)<5 or np.ptp([x[0] for x in run])>.04:
            continue
        for _,info,item in run:
            info['geometryReview']=True
            label='Review · stable masks, no detected rise'
            info['diam_reason']=label
            item[0][3]=info['diam_raw']
            xi=info.get('xi_raw')
            if xi is not None and math.isfinite(xi) and xi>0:
                item[0][2]=xi
                info['xi_reason']=label
            else:
                info['xi_reason']='No usable mask correlation crossing'
            # Aggregate scores and their QC status remain withheld.
            item[2]='No rise detected. Geometry only, review the masks.'
    return extra

def describe(d):
    rows=d['rows']
    if not rows or not rows[0].get('background',{}).get('noRise'):return
    n=sum(bool(r['background'].get('geometryReview')) for r in rows)
    msg=(f'No rise detected. {n} of {len(rows)} frames qualify for descriptive gap geometry. '
         'Review these masks. No onset or normalized gap scores were assigned. '
         'Five consecutive masks must pass background and size checks with a coverage range of at most 4 percentage points.')
    d['meta']['noRiseNote']=msg
    d['notes'].insert(0,msg)
