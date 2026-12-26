import numpy as np
d=np.load('anole.npz');v,n,f,w=d['v'],d['n'],d['f'],d['w']
# order vertices by first use for a compact file
u,i=np.unique(f.ravel(),return_index=True);o=u[np.argsort(i)];r=np.empty(len(v),'i4');r[o]=np.arange(len(o));v,n,w=v[o],n[o],w[o];f=r[f]
q=np.round(v/2.2*32767).astype('<i2');nn=np.round(n*127).astype('i1');ww=np.round(w*255).astype('u1')
with open('anole.bin','wb') as h:
    h.write(np.array([len(v),len(f)],'<u4').tobytes());h.write(q.tobytes());h.write(np.c_[nn,ww.view('i1')].tobytes());h.write(f.astype('<u2').tobytes())
import os;print(len(v),len(f),os.path.getsize('anole.bin'))
