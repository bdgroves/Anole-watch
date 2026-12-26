"""Sculpt one anole from soft shapes (snout to vent = 1), x forward, y up, z left. Writes verts, normals, faces, bob weights."""
import numpy as np
from skimage import measure
V=.0044; X=(-2.02,1.08); Y=(-.03,.50); Z=(-.42,.42)
nx,ny,nz=[int((b-a)/V)+1 for a,b in(X,Y,Z)]
F=np.full((nx,ny,nz),1.,'f4'); W=np.ones((nx,ny,nz),'f4')
gx,gy,gz=np.linspace(X[0],X[0]+V*(nx-1),nx,dtype='f4'),np.linspace(Y[0],Y[0]+V*(ny-1),ny,dtype='f4'),np.linspace(Z[0],Z[0]+V*(nz-1),nz,dtype='f4')
def box(lo,hi):
    s=[]
    for g,a,b in zip((gx,gy,gz),lo,hi):
        i=max(0,np.searchsorted(g,a)); j=min(len(g),np.searchsorted(g,b)+1)
        if j-i<2: return None
        s.append(slice(i,j))
    return tuple(s)
def grid(s): return np.meshgrid(gx[s[0]],gy[s[1]],gz[s[2]],indexing='ij',sparse=True)
def put(s,d,k,w=None):
    f=F[s]; h=np.clip(.5+.5*(f-d)/k,0,1); F[s]=f+(d-f)*h-k*h*(1-h)
    if w is not None: W[s]=W[s]+(w-W[s])*h
def cap(a,b,ra,rb,k,wa=None,wb=None,sq=(1,1,1)):      # tapered capsule, optionally squashed
    a,b=np.array(a,'f4'),np.array(b,'f4');R=max(ra,rb)*max(1,1/min(sq))+k*1.6
    s=box(np.minimum(a,b)-R,np.maximum(a,b)+R)
    if s is None:return
    x,y,z=grid(s);d=b-a;L=(d*d).sum()+1e-9;t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1]+(z-a[2])*d[2])/L,0,1)
    q=np.sqrt(((x-a[0]-t*d[0])/sq[0])**2+((y-a[1]-t*d[1])/sq[1])**2+((z-a[2]-t*d[2])/sq[2])**2)
    put(s,(q-(ra+(rb-ra)*t))*min(sq),k,None if wa is None else wa+(wb-wa)*t)
def ell(c,r,k,rot=0,w=None):                            # ellipsoid, pitched about z
    c,r=np.array(c,'f4'),np.array(r,'f4');R=r.max()+k*1.6;s=box(c-R,c+R);x,y,z=grid(s);x,y,z=x-c[0],y-c[1],z-c[2]
    C,S=np.cos(rot),np.sin(rot);x,y=x*C+y*S,-x*S+y*C;q=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2);g=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)+1e-9
    put(s,q*(q-1)/g,k,w)
def cut(c,r,k,rot=0):
    c,r=np.array(c,'f4'),np.array(r,'f4');R=r.max()+k*1.6;s=box(c-R,c+R);x,y,z=grid(s);x,y,z=x-c[0],y-c[1],z-c[2]
    C,S=np.cos(rot),np.sin(rot);x,y=x*C+y*S,-x*S+y*C;q=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2);g=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)+1e-9
    d=-q*(q-1)/g;f=F[s];h=np.clip(.5-.5*(f-d)/k,0,1);F[s]=f+(d-f)*h+k*h*(1-h)
def spline(P,n):
    P=np.array(P,float);t=np.arange(len(P));from scipy.interpolate import CubicSpline
    return CubicSpline(t,P)(np.linspace(0,len(P)-1,n))
# trunk: x y z half-depth half-width
T=spline([(.80,.305,0,.047,.044),(.725,.272,0,.045,.040),(.63,.236,0,.066,.056),(.49,.203,0,.083,.067),(.33,.174,0,.085,.070),(.17,.148,0,.066,.056),(.03,.124,0,.053,.047)],46)
for a,b in zip(T[:-1],T[1:]): cap(a[:3],b[:3],a[3],b[3],.012,1,1,(1,1,float(a[4]/a[3])))
# tail: long, tapering, curling a little to one side
Q=spline([(.03,.124,0,.052),(-.16,.092,.004,.041),(-.40,.066,.030,.030),(-.72,.045,.095,.0215),(-1.08,.030,.150,.0150),(-1.44,.020,.120,.0095),(-1.76,.013,.010,.0060),(-1.96,.010,-.110,.0036)],90)
for i,(a,b) in enumerate(zip(Q[:-1],Q[1:])): cap(a[:3],b[:3],a[3],b[3],.006 if i>12 else .012,max(0,1-i/14),max(0,1-(i+1)/14),(1,1,.86))
# head
ell((.838,.326,0),(.096,.052,.0615),.020,.02,1); ell((.925,.314,0),(.092,.031,.040),.022,-.06,1); ell((.985,.306,0),(.040,.0215,.027),.012,-.10,1)
ell((.860,.292,0),(.115,.028,.046),.014,-.04,1)                                    # jaw
for s in(1,-1):
    ell((.868,.3505,.034*s),(.046,.0145,.020),.012,.06,1)                           # brow
    cap((.905,.347,.026*s),(.980,.324,.012*s),.007,.005,.010,1,1)                   # canthus, the ridge to the nose
    ell((.800,.300,.046*s),(.040,.034,.020),.018,.15,1)                             # cheek
    ell((.872,.3345,.0475*s),(.0300,.0245,.0150),.007,.05,1); cut((.873,.3345,.0660*s),(.0150,.0118,.0150),.004)                               # eye socket
    cut((.757,.311,.0545*s),(.0085,.0135,.012),.005)                                 # ear
    cut((1.006,.3135,.0165*s),(.0045,.0035,.0045),.002)                               # nostril
    x0=[(.800,.2915),(.850,.2935),(.905,.2965),(.955,.2985),(1.030,.2985)]
    for (a,b),(c,d) in zip(x0[:-1],x0[1:]):                                          # mouth line
        for t in np.linspace(0,1,7): cut((a+(c-a)*t,b+(d-b)*t,.060*s if a<.9 else (.060-(a+(c-a)*t-.9)*.28)*s),(.0085,.0022,.020),.0022)
# legs: joints then toes. weight 1 rides with the body, 0 stays on the ground
def toes(w,ang,L,r,flip,up=.0):
    for a,l in zip(ang,L):
        d=np.array([np.cos(a),0,np.sin(a)*flip]);m=np.array(w)+d*l*.5+np.array([0,.014,0]);e=np.array(w)+d*l+np.array([0,-.004,0]);cap(w,m,r,r*.86,.006,0,0);cap(m,e,r*.86,r*.62,.004,0,0)
        p=np.array(w)+d*l*.80+np.array([0,.0015,0]);cap(p-d*l*.10,p+d*l*.12,r*1.55,r*1.15,.003,0,0,(1,.55,1));cap(e,e+d*.012+np.array([0,.002,0]),r*.45,r*.2,.002,0,0)
for s in(1,-1):
    j=.0 if s==1 else .05                                                            # left and right not in step
    sh,el_,wr=(.640,.222,.050*s),(.560+j,.206,.170*s),(.690+j,.030,.235*s)
    ell((.640,.215,.045*s),(.055,.045,.030),.020,0,1); cap(sh,el_,.034,.024,.018,1,.62); cap(el_,wr,.0245,.0130,.010,.62,.05); toes((wr[0],.016,wr[2]),np.radians([-28,8,38,66,112]),[.070,.095,.105,.090,.055],.0085,s)
    hp,kn,an=(.030,.120,.040*s),(.215-j,.170,.210*s),(.010-j,.036,.262*s)
    ell((.045,.122,.040*s),(.065,.046,.034),.022,0,1); cap(hp,kn,.047,.032,.022,1,.55); cap(kn,an,.0325,.0155,.012,.55,.05); f=(.075-j,.016,.292*s); cap(an,f,.0155,.0115,.008,.05,0); toes(f,np.radians([-22,6,24,40,104]),[.085,.125,.150,.125,.060],.0088,s)
vol=F
v,f,n,_=measure.marching_cubes(vol,0,spacing=(V,V,V)); v=v+np.array([X[0],Y[0],Z[0]]); print('raw',v.shape,f.shape)
# keep the biggest piece
import trimesh, fast_simplification
m=trimesh.Trimesh(v,f,process=True); c=m.split(only_watertight=False); m=max(c,key=lambda q:len(q.faces)); print('pieces',len(c),len(m.faces))
trimesh.smoothing.filter_taubin(m,.5,.52,6)
vv,ff=fast_simplification.simplify(m.vertices.astype('f4'),m.faces,target_count=26000,agg=3); m=trimesh.Trimesh(vv,ff,process=True); m.fix_normals(); print('light',len(m.vertices),len(m.faces),m.bounds)
from scipy.ndimage import map_coordinates
w=map_coordinates(W,[(m.vertices[:,k]-o)/V for k,o in enumerate((X[0],Y[0],Z[0]))],order=1,mode='nearest')
np.savez('anole.npz',v=m.vertices.astype('f4'),n=m.vertex_normals.astype('f4'),f=m.faces.astype('i4'),w=np.clip(w,0,1).astype('f4'))
