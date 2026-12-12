# Original synthesized news-style background track (no samples, copyright-free)
import numpy as np, wave, sys
sr=44100
dur=float(sys.argv[2]) if len(sys.argv)>2 else 16
variant=int(sys.argv[3]) if len(sys.argv)>3 else 0
bpm=[96,104,112,118,124,100,108][variant%7]; beat=60/bpm
shift=[0,2,-3,5,-2,3,-5][(variant//7)%7]
bright=[0.3,0.6,0.15,0.45][(variant//3)%4]
n=int(sr*dur); t=np.arange(n)/sr; out=np.zeros(n)
def env(length,a=0.005,r=0.2):
    x=np.arange(length)/sr; e=np.minimum(1,x/a)*np.exp(-x/r); return e
def add(sig,start):
    s=int(start*sr); e=min(n,s+len(sig))
    if s<n: out[s:e]+=sig[:e-s]
progs=[[(57,60,64),(53,57,60),(48,52,55),(55,59,62)],   # Am F C G
       [(50,53,57),(58,62,65),(53,57,60),(48,52,55)],   # Dm Bb F C
       [(52,55,59),(48,52,55),(55,59,62),(50,54,57)],   # Em C G D
       [(48,52,55),(55,59,62),(57,60,64),(53,57,60)],   # C G Am F
       [(57,60,64),(55,59,62),(53,57,60),(52,56,59)],   # Am G F E
       [(50,53,57),(53,57,60),(55,58,62),(57,61,64)]]   # Dm F Gm A
prog=[tuple(m+shift for m in c) for c in progs[variant%6]]
f=lambda m:440*2**((m-69)/12)
bar=4*beat
for b in range(int(dur/bar)+1):
    ch=prog[b%4]; st=b*bar
    L=int(bar*sr); x=np.arange(L)/sr
    pad=sum(np.sin(2*np.pi*f(m)*x)+bright*np.sin(2*np.pi*2*f(m)*x) for m in ch)
    pad*=np.minimum(1,x/0.3)*np.minimum(1,(bar-x)/0.3)*0.05
    add(pad,st)
    for k in range(8):  # eighth-note bass pulse
        L2=int(beat/2*sr); x2=np.arange(L2)/sr
        bs=np.sign(np.sin(2*np.pi*f(ch[0]-24)*x2))*0.5+np.sin(2*np.pi*f(ch[0]-24)*x2)
        add(bs*env(L2,0.003,0.08)*0.09,st+k*beat/2)
    for k in range(4):  # kick on beats
        L3=int(0.3*sr); x3=np.arange(L3)/sr
        fr=50+90*np.exp(-x3*30); kick=np.sin(2*np.pi*np.cumsum(fr)/sr)*env(L3,0.001,0.12)
        add(kick*0.5,st+k*beat)
    for k in range(8):  # hi-hat
        L4=int(0.05*sr); hh=np.random.default_rng(b*8+k).standard_normal(L4)*env(L4,0.0005,0.015)
        add(hh*(0.06 if k%2 else 0.03),st+k*beat/2)
    for k in (1,3):  # tick/ "news ticker" blip
        L5=int(0.06*sr); x5=np.arange(L5)/sr
        add(np.sin(2*np.pi*f(ch[2]+12)*x5)*env(L5,0.001,0.03)*0.08,st+k*beat)
fade=np.ones(n); fl=int(1.5*sr); fade[-fl:]=np.linspace(1,0,fl); fade[:int(0.3*sr)]=np.linspace(0,1,int(0.3*sr))
out*=fade; out/=np.max(np.abs(out))*1.25
pcm=(np.stack([out,out],1)*32767).astype(np.int16)
w=wave.open(sys.argv[1],"wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes()); w.close()
