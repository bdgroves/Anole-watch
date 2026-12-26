/* One anole, six coats. Body units: snout to vent = 1. Colors from Lazell's 1964 field descriptions, checked against photos on iNaturalist. */
(function(){
var C=function(h){var c=new THREE.Color(h);return new THREE.Vector3(Math.pow(c.r,2.2),Math.pow(c.g,2.2),Math.pow(c.b,2.2));};
// body, back, tail, head, belly, limbs, eye ring, throat fan, fan scales, mark; p: marbling on head, dots, wavy lines, yellow side blotches; crest height, mm snout to vent
window.COATS={
 marmoratus:{b:'#5fae1e',k:'#4c9a1c',t:'#2f9fb4',h:'#6d8fa6',v:'#a9d04a',l:'#8fb92c',e:'#ec7a1c',d:'#f6bd5c',s:'#f2e3a0',m:'#c8571c',p:[1,0,0,0],crest:.25,mm:77},
 kahouannensis:{b:'#9fca1c',k:'#8fbd18',t:'#7cb52c',h:'#9cc43e',v:'#f2dc62',l:'#a9cc2a',e:'#e9ecbe',d:'#f39a22',s:'#f8e04a',m:'#7fb0b4',p:[0,0,0,.12],crest:.2,mm:76},
 terraealtae:{b:'#8c8f5a',k:'#7a784a',t:'#93905c',h:'#94907a',v:'#b9cfae',l:'#908a62',e:'#e08a1c',d:'#f7b61e',s:'#fbd95c',m:'#e6b52c',p:[0,.15,.2,1],crest:.3,mm:80},
 ferreus:{b:'#7f7a5c',k:'#6a6650',t:'#7d8a58',h:'#7f8e97',v:'#c9c58a',l:'#7c785c',e:'#d9c53c',d:'#f3cf3a',s:'#8fa0a8',m:'#d8c03a',p:[0,.8,.15,.75],crest:1,mm:119},
 chrysops:{b:'#849874',k:'#748868',t:'#7f937c',h:'#82927e',v:'#f2d02c',l:'#828b6c',e:'#e08a1e',d:'#f4cb2e',s:'#f7e9a2',m:'#e3c832',p:[0,.45,.8,.7],crest:.25,mm:73},
 desiradei:{b:'#9fae84',k:'#8d9c74',t:'#93a184',h:'#97a37e',v:'#f0d848',l:'#9aa67c',e:'#b8381a',d:'#f3cf35',s:'#f3ead0',m:'#6b5a48',p:[0,.1,1,.35],crest:.3,mm:80}
};
var KEY={b:'cB',k:'cK',t:'cT',h:'cH',v:'cV',l:'cL',e:'cE',d:'cD',s:'cS',m:'cM'};
window.coatUniforms=function(id){var c=COATS[id],u={uP:{value:new THREE.Vector4(c.p[0],c.p[1],c.p[2],c.p[3])},uCrest:{value:c.crest},uFan:{value:0},uBob:{value:0},uTail:{value:0}};Object.keys(KEY).forEach(function(k){u[KEY[k]]={value:C(c[k])};});return u;};
window.loadAnole=function(buf){var h=new Uint32Array(buf,0,2),n=h[0],m=h[1],o=8,g=new THREE.BufferGeometry();
 g.setAttribute('position',new THREE.BufferAttribute(new Int16Array(buf,o,n*3),3,true));o+=n*6;g.setAttribute('aN',new THREE.BufferAttribute(new Int8Array(buf,o,n*4),4,true));o+=n*4;g.setIndex(new THREE.BufferAttribute(new Uint16Array(buf,o,m*3),1));return g;};
var MOVE='uniform float uBob,uTail,uFan;vec3 move(vec3 p,float w){p.y+=uBob*w*(.35+.65*smoothstep(.0,.7,p.x));float a=smoothstep(-.1,-1.9,p.x);p.z+=sin(p.x*3.2+uTail)*a*.10;return p;}';
window.SKIN_V=MOVE+'attribute vec4 aN;uniform float uCrest;varying vec3 vO,vN,vW;varying float vB;void main(){vec3 p=position*2.2;float w=aN.w*127./255.;w=aN.w<0.?(aN.w*127.+256.)/255.:w;vO=p;vec3 q=move(p,w);vN=normalize(mat3(modelMatrix)*aN.xyz);vec4 W=modelMatrix*vec4(q,1.);vW=W.xyz;vB=w;gl_Position=projectionMatrix*viewMatrix*W;}';
// value noise in the lizard's own space
window.SKIN_F=['float hh(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.x+p.y)*p.z);}',
'float vn(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(hh(i),hh(i+vec3(1,0,0)),f.x),mix(hh(i+vec3(0,1,0)),hh(i+vec3(1,1,0)),f.x),f.y),mix(mix(hh(i+vec3(0,0,1)),hh(i+vec3(1,0,1)),f.x),mix(hh(i+vec3(0,1,1)),hh(i+vec3(1,1,1)),f.x),f.y),f.z);}',
'vec2 sc3(vec3 p){vec3 i=floor(p),f=fract(p);float m=9.,id=0.;for(int z=-1;z<2;z++)for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec3 g=vec3(float(x),float(y),float(z));float a=hh(i+g);vec3 o=vec3(a,hh(i+g+7.),hh(i+g+13.))*.55+.22;float d=length(g+o-f);if(d<m){m=d;id=a;}}return vec2(m,id);}',
'uniform vec3 cB,cK,cT,cH,cV,cL,cE,cM;uniform vec4 uP;',
'vec3 coat(vec3 o,vec3 n,float w,out float gl){float side=abs(o.z);float back=smoothstep(.2,.9,n.y),belly=smoothstep(-.15,-.75,n.y);float spine=o.x>0.?mix(.122,.30,clamp(o.x/.80,0.,1.)):mix(.122,.02,clamp(-o.x/1.5,0.,1.));',
'float limb=smoothstep(.078,.115,side)*smoothstep(-.20,-.14,o.x)*(1.-smoothstep(.255,.285,o.y));float head=smoothstep(.70,.80,o.x)*(1.-limb);float tail=smoothstep(.10,-.45,o.x)*(1.-limb);',
'vec3 c=mix(cB,cK,back*.6);c=mix(c,cT,tail);float nz=vn(o*9.);',
'float bl=smoothstep(.50,.72,vn(o*vec3(7.,11.,9.)+3.))*smoothstep(.75,.1,abs(n.y))*smoothstep(-.1,.15,o.x)*(1.-head);c=mix(c,cM*1.05,bl*uP.w*.8*(1.-limb));',
'float v1=abs(vn(o*26.+vn(o*13.)*2.4)*2.-1.);float ver=(1.-smoothstep(.05,.26,v1))*smoothstep(-.55,.1,n.y)*smoothstep(-.35,.1,o.x);c=mix(c,mix(cK*.45,cM,uP.w>.9?.2:.0),ver*uP.z*.62);',
'vec2 dt=sc3(o*21.);float dots=(1.-smoothstep(.16,.30,dt.x))*step(.42,dt.y)*smoothstep(-.2,.35,n.y)*(1.-head*.6)*(1.-limb*.5);c=mix(c,c*.22,dots*uP.y*.85);',
'c=mix(c,cL,limb*.85);c=mix(c,c*(.72+.5*vn(o*vec3(40.,40.,22.))),limb*.8);',
'vec3 hc=cH;float mb=abs(vn(o*vec3(24.,30.,30.)+vn(o*15.)*2.)*2.-1.);hc=mix(hc,cM,(1.-smoothstep(.10,.38,mb))*uP.x*.9);c=mix(c,hc,head*(uP.x>.5?1.:.8));',
'c=mix(c,cV,belly*(1.-limb*.6)*(1.-tail*.5));c=mix(c,mix(cV,cH,.45),belly*head*.6);',
'float er=length((o-vec3(.872,.3345,.0600*sign(o.z)))*vec3(1.,1.18,.5));c=mix(c,cE*(.8+.4*vn(o*90.)),(1.-smoothstep(.027,.036,er))*step(.70,o.x));c*=mix(1.,.35,(1.-smoothstep(.0,.0022,abs(o.y-(.2935+(o.x-.85)*.05))))*step(.80,o.x)*step(o.x,1.03)*smoothstep(.02,.04,side+.02*step(.98,o.x)));',
'c*=.82+.36*nz;gl=.35;return c;}'].join('\n');
window.FAN_V=MOVE+'varying vec3 vO,vW,vN;varying vec2 vU;void main(){vU=uv;float t=uv.x,r=uv.y;vec3 a=mix(vec3(.905,.268,0.),vec3(.565,.150,0.),t);a.y-=sin(t*3.1416)*.010;float e=pow(sin(clamp(t*1.02,0.,1.)*3.1416),.62);vec3 d=normalize(vec3(.30-.55*(t-.45),-1.,0.));vec3 p=a+d*r*e*.215*uFan;p.z=(1.-r)*.004*sign(position.z);vO=p;vec3 q=move(p,1.);vN=normalize(mat3(modelMatrix)*vec3(0.,0.,1.));vec4 W=modelMatrix*vec4(q,1.);vW=W.xyz;gl_Position=projectionMatrix*viewMatrix*W;}';
window.CREST_V=MOVE+'uniform float uCrest;varying vec3 vO,vW,vN;varying vec2 vU;float ty(float x){return x>-.16?mix(.092,.122,(x+.16)/.18)+mix(.041,.052,(x+.16)/.18):x>-.40?mix(.066,.092,(x+.40)/.24)+mix(.030,.041,(x+.40)/.24):x>-.72?mix(.045,.066,(x+.72)/.32)+mix(.0215,.030,(x+.72)/.32):mix(.030,.045,(x+1.08)/.36)+mix(.015,.0215,(x+1.08)/.36);}float tz(float x){return x>-.16?.004:x>-.40?mix(.030,.004,(x+.40)/.24):x>-.72?mix(.095,.030,(x+.72)/.32):mix(.150,.095,(x+1.08)/.36);}void main(){vU=uv;float x=mix(-.02,-1.05,uv.x);float h=pow(sin(clamp(uv.x*1.0+.02,0.,1.)*3.1416),.7)*.085*uCrest;h*=.86+.14*abs(sin(uv.x*3.1416*17.));vec3 p=vec3(x-uv.y*h*.45,ty(x)-.012+uv.y*(h+.012),tz(x));vO=p;vec3 q=move(p,0.);vN=normalize(mat3(modelMatrix)*vec3(0.,.2,1.));vec4 W=modelMatrix*vec4(q,1.);vW=W.xyz;gl_Position=projectionMatrix*viewMatrix*W;}';
window.EYE_V=MOVE+'varying vec3 vO,vN,vW;uniform vec3 uE;void main(){vec3 p=uE+position*.0172;vO=position;vec3 q=move(p,1.);vN=normalize(mat3(modelMatrix)*normalize(position));vec4 W=modelMatrix*vec4(q,1.);vW=W.xyz;gl_Position=projectionMatrix*viewMatrix*W;}';
})();
