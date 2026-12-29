"""General-purpose structure metrics. No inference of sample identity."""
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from skimage.measure import regionprops, label
from skimage.morphology import skeletonize
from skimage.feature import graycomatrix, graycoprops
from aggregate import gray
import engine, analysis

spec="""Coverage|%|Selected area divided by field area.
Region count||Eight-connected foreground objects, including edge fragments.
Mean area|px²|Average area per connected object.
Mean diameter|px|Average diameter of circles with the same areas.
Area CV|%|Population standard deviation divided by mean object area.
Density|per MP|Number per million field pixels.
Unselected fraction|%|100 minus coverage. Apparent porosity only when background is void.
Circularity||Mean 4 pi area divided by squared Crofton perimeter. Pixel estimates may exceed one.
Aspect ratio||Mean major to minor axis ratio of nondegenerate objects.
Eccentricity||Mean ellipse eccentricity from 0 (round) towards 1.
Solidity||Average fraction of each convex hull occupied.
Nearest neighbour|px|Average distance to the nearest other centroid.
Clustering ratio||Observed distance divided by Poisson expectation. Below 1 suggests closer spacing. No edge correction.
Correlation length|px|First horizontal mask autocorrelation crossing at 1/e. Blank if absent.
Tile heterogeneity|%|Standard deviation of foreground fraction across 4 by 4 tiles, in percentage points.
Entropy|bits|Shannon entropy of original grayscale intensities.
Contrast||Local gray-level difference from a 16-level co-occurrence matrix.
Homogeneity||Neighbour similarity on the same matrix.
Energy||Concentration of intensity pairs. All texture pairs use one pixel horizontally and vertically.
Box dimension||Exploratory slope of log occupied boundary boxes against log inverse size, 2 to 32 px.
Lacunarity||One plus squared variation of 8 by 8 box mass, including empty boxes.
Skeleton length|px|Sum of horizontal, vertical and diagonal skeleton link lengths.
Branch clusters||Connected clusters of skeleton pixels with three or more neighbours.
Endpoints||Skeleton pixels with exactly one neighbour.
Connectivity||Fraction of selected pixels in the largest connected object.
Preferred direction|deg|Long axis, clockwise from horizontal modulo 180 degrees. Blank for weak alignment.
Alignment||Axial resultant weighted by object area times eccentricity, from 0 to 1.
Median area|px²|Middle object area.
Total area|px²|Number of selected pixels."""
cols=[s.split('|') for s in spec.splitlines()]
def metrics(img,m):
    g=gray(img);lab=label(m,connectivity=2)
    if lab.max()>2500:raise ValueError('More than 2500 regions in one image. Remove specks or crop the field.')
    props=regionprops(lab);n=len(props)
    if not n:return [None]*len(cols),[]
    a=np.array([p.area for p in props]);xy=np.array([p.centroid for p in props])
    nn=cKDTree(xy).query(xy,k=2)[0][:,1].mean() if n>1 else None
    circ=[];aspect=[];sol=[];ecc=[];objects=[];vec=0j;wt=0.
    for j,p in enumerate(props):
        per=p.perimeter_crofton
        if per:circ.append(4*np.pi*p.area/per**2)
        if p.axis_minor_length>1e-6:aspect.append(p.axis_major_length/p.axis_minor_length)
        ecc.append(p.eccentricity);sol.append(p.solidity)
        w=p.area*p.eccentricity
        vec+=w*np.exp(2j*(np.pi/2-p.orientation));wt+=w
        objects.append([j+1,float(p.area),float(p.centroid[1]),float(p.centroid[0]),float(p.eccentricity)])
    align=abs(vec)/wt if wt>1e-6 else None
    # Zero padding prevents cyclic wrap between the two field edges.
    x=m.astype(float)-m.mean();w=m.shape[1]
    c=np.fft.irfft(np.abs(np.fft.rfft(x,2*w,axis=1))**2,axis=1).sum(0)[:w]
    q=np.flatnonzero(c<=c[0]/np.e) if c[0]>0 else []
    xi=int(q[0]) if len(q) else None
    t=[r.mean() for part in np.array_split(m,4) for r in np.array_split(part,4,axis=1)]
    freq=np.bincount(g.ravel())/g.size;freq=freq[freq>0]
    gl=graycomatrix(g//16,[1],[0,np.pi/2],levels=16,symmetric=True,normed=True)
    texture=[graycoprops(gl,k).mean() for k in ('contrast','homogeneity','energy')]
    def boxes(a,b):return np.add.reduceat(np.add.reduceat(a,np.arange(0,len(a),b),axis=0),np.arange(0,a.shape[1],b),axis=1)
    edge=m^nd.binary_erosion(m)
    sizes=[s for s in [2,4,8,16,32] if s<=min(m.shape)//2]
    dim=np.polyfit(-np.log(sizes),np.log([np.count_nonzero(boxes(edge,s)) for s in sizes]),1)[0] if len(sizes)>=3 else None
    mass=boxes(m,8);sk=skeletonize(m);k=np.ones((3,3),int)
    neighbours=nd.convolve(sk.astype(int),k,mode='constant')-sk
    length=(sk[:,:-1]&sk[:,1:]).sum()+(sk[:-1]&sk[1:]).sum()+np.sqrt(2)*((sk[:-1,:-1]&sk[1:,1:]).sum()+(sk[1:,:-1]&sk[:-1,1:]).sum())
    vals=[m.mean()*100,n,a.mean(),2*np.sqrt(a/np.pi).mean(),100*a.std()/a.mean(),1e6*n/m.size,100*(1-m.mean()),np.mean(circ) if circ else None,np.mean(aspect) if aspect else None,np.mean(ecc),np.mean(sol),nn,2*nn*np.sqrt(n/m.size) if nn is not None else None,xi,np.std(t)*100,-sum(freq*np.log2(freq)),*texture,dim,1+(mass.std()/mass.mean())**2,length,nd.label(sk&(neighbours>=3),k)[1],(sk&(neighbours==1)).sum(),a.max()/a.sum(),np.degrees(np.angle(vec))/2%180 if align and align>.05 else None,align,np.median(a),a.sum()]
    return [float(v) if v is not None and np.isfinite(v) else None for v in vals],objects

def measure(d,frames,masks,c,skip):
    mode=c['design'];n=len(frames);cut=c.get('groupA',n)
    if mode=='groups' and (type(cut)!=int or not 0<cut<n):raise ValueError('Select at least one field per group.')
    if mode=='series' and n<2:raise ValueError('Select at least two frames for a time series.')
    d.update(title='Image Structure Pro',cols=[v[:] for v in cols],objects=[['Field','Object','Area px²','Centre X','Centre Y','Eccentricity']])
    d['meta'].update(view='pro',design=mode,matrix_indices=[0,1,2,7,11,15,21,26])
    d['notes']=['Fields must share a scale, crop and acquisition method. Objects at the border are counted. Inspect fragmented edges. Texture uses the original image, shape uses the reviewed mask.','Density, clustering, box dimension, apparent porosity and skeleton measurements are descriptive image proxies. Inspect topology before interpreting them.']
    if mode=='groups':d['notes'].append('A and B are separate input sets. Group summaries are descriptive, without significance testing. Correlations pool retained fields.')
    for i,((img,_,warn),m) in enumerate(zip(frames,masks)):
        g=('A' if i<cut else 'B') if mode=='groups' else 'Frame' if mode=='series' else 'Field'
        name=g+' '+str(i+1-(cut if g=='B' else 0))
        v,obj=([None]*len(cols),[]) if i in skip else metrics(img,m)
        d['objects'].extend([[name,*r] for r in obj])
        if m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any():warn+=' Edge fragments included.'
        if m.mean()>.90:warn+=' Check foreground polarity.'
        if np.ptp(gray(img))<2:warn+=' Very low contrast.'
        r=analysis.row(v,engine.view(img,m),'Withheld' if i in skip else 'Review' if warn else 'Pass','Excluded at mask review.' if i in skip else warn.strip() or 'Reviewed mask.',i/d['meta']['fps'] if mode=='series' else None,name)
        r['set']=g;d['rows'].append(r)
    if c.get('scale'):
        s=analysis.number(c['scale'],1e-6,1e4);d['meta']['um_per_pixel']=s
        for i,(l,u,_) in enumerate(cols):
            if u not in ('px','px²'):continue
            d['cols'].append([l,u.replace('px','µm'),'Using the supplied isotropic pixel scale.'])
            for r in d['rows']:r['v'].append(None if r['v'][i] is None else r['v'][i]*s**(2 if u=='px²' else 1))
