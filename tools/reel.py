# Aaj Ki News reel renderer: 1080x1920, 30fps, several layouts so every reel looks different.
# Story keys: out, tag, headline, body[list], source, seconds, style (int or name, optional),
#             image (local path, optional), image_credit (text, required if image), music (optional), silent
import json, sys, subprocess, math, os, random, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
W,H,FPS=1080,1920,30
B="/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
R="/usr/share/fonts/truetype/freefont/FreeSans.ttf"
_fc={}
def F(p,s):
    k=(p,s)
    if k not in _fc: _fc[k]=ImageFont.truetype(p,s,layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]
def wrap(text,font,maxw):
    words=text.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if font.getlength(t)<=maxw: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def hexc(h): h=h.lstrip("#"); return tuple(int(h[i:i+2],16) for i in (0,2,4))
def mix(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))

STYLES=["classic","light","split","ticker","card","bold"]
PALETTES={
 "classic":dict(bg1="#0c1228",bg2="#48163a",bar="#d62828",accent="#fcbf49",tag="#f77f00",text="#ffffff",sub="#e6e6e6",dark=True),
 "light":  dict(bg1="#fbf7ef",bg2="#efe6d4",bar="#0b3d91",accent="#e63946",tag="#0b3d91",text="#111827",sub="#374151",dark=False),
 "split":  dict(bg1="#101820",bg2="#101820",bar="#00a86b",accent="#ffd166",tag="#00a86b",text="#ffffff",sub="#dfe7ec",dark=True),
 "ticker": dict(bg1="#000000",bg2="#1a1a1a",bar="#ffd400",accent="#ffd400",tag="#e10600",text="#ffffff",sub="#d9d9d9",dark=True),
 "card":   dict(bg1="#1d3557",bg2="#457b9d",bar="#e63946",accent="#e63946",tag="#1d3557",text="#111111",sub="#333333",dark=False),
 "bold":   dict(bg1="#ff7a00",bg2="#0a7d3b",bar="#ffffff",accent="#ffffff",tag="#000000",text="#ffffff",sub="#ffffff",dark=True),
}
def gradient(c1,c2,diag=False):
    c1,c2=hexc(c1),hexc(c2)
    g=Image.new("RGB",(1,256))
    for y in range(256): g.putpixel((0,y),mix(c1,c2,y/255))
    g=g.resize((W,H))
    return g
def cover(img,w,h):
    return ImageOps.fit(img.convert("RGB"),(w,h),Image.LANCZOS,centering=(0.5,0.4))
def shadow_text(d,xy,txt,font,fill,anchor="la",sh=(0,0,0)):
    x,y=xy; d.text((x+3,y+3),txt,font=font,fill=sh,anchor=anchor); d.text((x,y),txt,font=font,fill=fill,anchor=anchor)

def render(story,out):
    st=story.get("style",0)
    style=st if isinstance(st,str) else STYLES[int(st)%len(STYLES)]
    P=PALETTES[style]
    # photos: optional list story["images"]=[{"path":..,"credit":..}], else single image/image_credit
    plist=[]
    for it in story.get("images") or []:
        if it.get("path") and os.path.exists(it["path"]): plist.append((Image.open(it["path"]),it.get("credit","")))
    if not plist and story.get("image") and os.path.exists(story["image"]):
        plist=[(Image.open(story["image"]),story.get("image_credit",""))]
    photo=plist[0][0] if plist else None
    total=story.get("seconds",15); N=total*FPS
    rnd=random.Random(hashlib.md5(story["headline"].encode()).hexdigest())

    def build_base(photo):
        # ---------- static background per style ----------
        if style=="split":
            base=Image.new("RGB",(W,H),hexc(P["bg1"]))
            top_h=860
            if photo: base.paste(cover(photo,W,top_h),(0,0))
            else:
                g=gradient("#0f4c5c","#00a86b").resize((W,top_h)); base.paste(g,(0,0))
                d=ImageDraw.Draw(base)
                for k in range(14):
                    r=rnd.randint(60,260); x=rnd.randint(-100,W); y=rnd.randint(-100,top_h)
                    d.ellipse([x-r,y-r,x+r,y+r],outline=(255,255,255),width=3)
            d=ImageDraw.Draw(base); d.rectangle([0,top_h,W,top_h+14],fill=P["bar"])
        elif style=="card":
            if photo: base=cover(photo,W,H).filter(ImageFilter.GaussianBlur(28)); base=Image.blend(base,Image.new("RGB",(W,H),(0,0,0)),0.35)
            else: base=gradient(P["bg1"],P["bg2"])
        elif style=="bold":
            base=gradient(P["bg1"],P["bg2"])
            if photo:
                ph=cover(photo,W,H).filter(ImageFilter.GaussianBlur(6)); base=Image.blend(ph,base,0.55)
        else:
            base=gradient(P["bg1"],P["bg2"])
            if photo and style in ("classic","ticker"):
                ph=cover(photo,W,H); base=Image.blend(ph,base,0.5)
            if style=="light":
                d=ImageDraw.Draw(base)
                for y in range(0,H,60): d.line([(0,y),(W,y)],fill=(230,222,205))
        base_d=ImageDraw.Draw(base)
        if photo and style=="card":
            pc=cover(photo,W-160,560); m=Image.new("L",pc.size,0); ImageDraw.Draw(m).rounded_rectangle([0,0,*pc.size],radius=36,fill=255)
            base.paste(pc,(80,300),m)

        return base
    bases=[build_base(ph) for ph,_ in plist] or [build_base(None)]
    credits=[c for _,c in plist]
    base=bases[0]
    hf=F(B,{"bold":104,"split":84,"card":74}.get(style,92))
    bf=F(R,{"card":48,"split":50}.get(style,54))
    tagf=F(B,40)
    margin=80 if style=="light" else 60
    maxw={"card":W-220}.get(style,W-2*margin-20)
    hl=wrap(story["headline"],hf,maxw)
    body=[wrap(p,bf,maxw) for p in story["body"]]

    music=story.get("music")
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        *(["-i",music] if music else ["-f","lavfi","-i","anullsrc=r=44100:cl=stereo"]),"-shortest","-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-crf","20","-c:a","aac","-movflags","+faststart",out],stdin=subprocess.PIPE)
    nb=len(body); body_start=1.8; per=(total-4.5-body_start)/max(nb,1)
    txt=hexc(P["text"]); sub=hexc(P["sub"])
    for i in range(N):
        t=i/FPS
        # slow Ken Burns zoom when a full-bleed photo is used
        nseg=len(bases); seg=total/nseg; k=min(int(t/seg),nseg-1); lt=t-k*seg
        def kb(b,lt):
            if photo:
                z=1+0.07*lt/seg; zw,zh=int(W*z),int(H*z)
                return b.resize((zw,zh)).crop(((zw-W)//2,(zh-H)//2,(zw-W)//2+W,(zh-H)//2+H))
            return b.copy()
        img=kb(bases[k],lt)
        if k>0 and lt<0.5: img=Image.blend(kb(bases[k-1],seg+lt),img,lt/0.5)
        cur_credit=credits[k] if credits else ""
        d=ImageDraw.Draw(img)

        # ---------- header ----------
        if style=="classic":
            d.rectangle([0,0,W,190],fill=P["bar"]); d.text((60,95),"आज की न्यूज़",font=F(B,78),fill="white",anchor="lm")
            pulse=0.5+0.5*math.sin(t*6); c=(255,int(200+55*pulse),int(200+55*pulse))
            d.rounded_rectangle([W-370,60,W-50,130],radius=12,fill=c); d.text((W-210,95),"ब्रेकिंग न्यूज़",font=F(B,40),fill=P["bar"],anchor="mm")
        elif style=="light":
            d.rectangle([0,0,24,H],fill=P["bar"]); d.text((margin,110),"आज की न्यूज़",font=F(B,70),fill=P["bar"],anchor="lm")
            d.line([(margin,175),(W-margin,175)],fill=P["accent"],width=6)
        elif style=="split":
            d.rounded_rectangle([40,40,520,130],radius=45,fill=(0,0,0)); d.text((80,85),"● आज की न्यूज़",font=F(B,50),fill=P["accent"],anchor="lm")
        elif style=="ticker":
            d.rectangle([0,0,W,150],fill=P["bar"]); d.text((W//2,75),"आज की न्यूज़ • LIVE अपडेट",font=F(B,60),fill="black",anchor="mm")
        elif style=="card":
            d.text((W//2,150),"आज की न्यूज़",font=F(B,80),fill="white",anchor="mm")
        elif style=="bold":
            d.text((W//2,140),"आज की न्यूज़",font=F(B,70),fill="white",anchor="mm"); d.rectangle([W//2-120,195,W//2+120,203],fill="white")

        # ---------- tag ----------
        a=ease(t/0.6); tw=tagf.getlength(story["tag"])+60
        if style in ("classic","ticker","light"):
            ty={"classic":260,"ticker":200,"light":230}[style]; x0=int(-400+(400+margin)*a)
            d.rounded_rectangle([x0,ty,x0+tw,ty+80],radius=10,fill=P["tag"]); d.text((x0+30,ty+40),story["tag"],font=tagf,fill="white",anchor="lm")
            y=ty+130
        elif style=="split":
            d.rounded_rectangle([60,820,60+tw,900],radius=10,fill=P["tag"]); d.text((90,860),story["tag"],font=tagf,fill="white",anchor="lm"); y=950
        elif style=="card":
            cy=900 if photo else 330
            d.rounded_rectangle([60,cy,W-60,H-260],radius=40,fill=(255,255,255))
            d.rounded_rectangle([110,cy+50,110+tw,cy+130],radius=40,fill=P["tag"]); d.text((140,cy+90),story["tag"],font=tagf,fill="white",anchor="lm")
            y=cy+170; margin=110
        else:  # bold
            d.rounded_rectangle([(W-tw)//2,260,(W+tw)//2,340],radius=40,fill=(0,0,0)); d.text((W//2,300),story["tag"],font=tagf,fill="white",anchor="mm"); y=420

        # ---------- headline ----------
        lh=int(hf.size*1.3)
        for k,line in enumerate(hl):
            a=ease((t+0.45-0.1*k)/0.35)
            if a<=0: continue
            if style=="bold":
                col=mix((255,255,255),txt,a); shadow_text(d,(W//2,y+int((1-a)*60)),line,hf,col,anchor="ma")
            elif style in ("light","card"):
                d.text((margin+int((1-a)*60),y),line,font=hf,fill=mix(hexc(P["bg1"]) if style=="light" else (255,255,255),txt,a))
            elif style=="ticker":
                n=int(len(line)*min(1,a*1.4)); shadow_text(d,(margin,y),line[:n],hf,txt)
            else:
                shadow_text(d,(int(margin+(1-a)*W),y),line,hf,txt)
            y+=lh
        a=ease((t-1.0)/0.5)
        if style=="bold": d.rectangle([W//2-int(150*a),y+20,W//2+int(150*a),y+30],fill=P["accent"])
        else: d.rectangle([margin,y+20,margin+int(260*a),y+32],fill=P["accent"])
        y+=80

        # ---------- body ----------
        bl=int(bf.size*1.42)
        if style=="bold":  # one fact at a time, big and centred
            j=min(nb-1,int(max(0,t-body_start)//per)) if t>=body_start else -1
            if j>=0:
                lt=(t-body_start)-j*per; a=ease(lt/0.4)*(1 if j==nb-1 or lt<per-0.3 else ease((per-lt)/0.3))
                yy=y+80
                d.text((W//2,yy-10),f"{j+1}/{nb}",font=F(B,44),fill=mix((255,255,255),(0,0,0),0.0),anchor="ma"); yy+=80
                for line in wrap(story["body"][j],F(R,58),W-120):
                    shadow_text(d,(W//2,yy+int((1-a)*40)),line,F(R,58),mix(hexc(P["bg2"]),(255,255,255),a),anchor="ma"); yy+=86
        else:
            for j,lines in enumerate(body):
                s=body_start+j*per; a=ease((t-s)/0.5)
                if a<=0: break
                if style in ("light","card"): col=mix((255,255,255) if style=="card" else hexc(P["bg1"]),sub,a)
                else: col=mix((12,12,12),sub,a)
                if style in ("light","split","ticker"):
                    d.ellipse([margin,y+bf.size//2-2,margin+18,y+bf.size//2+16],fill=P["accent"]); xoff=40
                else: xoff=0
                for line in lines:
                    d.text((margin+xoff,y+int((1-a)*40)),line,font=bf,fill=col); y+=bl
                y+=26

        # ---------- CTA ----------
        if t>total-3.2:
            a=ease((t-(total-3.2))/0.5); yy=H-500+int((1-a)*80)
            cta_bg={"light":P["bar"],"ticker":P["bar"],"bold":"#000000","card":P["accent"],"split":P["accent"]}.get(style,"#fcbf49")
            cta_fg="#ffffff" if style in ("light","bold","card") else "#111111"
            d.rounded_rectangle([60,yy,W-60,yy+180],radius=24 if style!="bold" else 90,fill=cta_bg)
            d.text((W//2,yy+62),"अपनी राय कमेंट में ज़रूर बताएं",font=F(B,52),fill=cta_fg,anchor="mm")
            d.text((W//2,yy+132),"लाइक, शेयर और फॉलो करें",font=F(R,42),fill=cta_fg,anchor="mm")

        # ---------- footer ----------
        if style=="ticker":
            d.rectangle([0,H-230,W,H-150],fill=P["tag"])
            msg="   •   ".join([story["headline"]]+story["body"])+"   •   "
            tf=F(B,40); L=tf.getlength(msg); off=(t*220)%L
            d.text((-off,H-190),msg+msg,font=tf,fill="white",anchor="lm")
        fb=(0,0,0) if P["dark"] or style=="card" else hexc(P["bar"])
        d.rectangle([0,H-150,W,H],fill=fb)
        d.text((60,H-95),"स्रोत: "+story["source"],font=F(R,36),fill=(200,200,200),anchor="lm")
        if photo and cur_credit:
            d.text((60,H-45),"फ़ोटो: "+cur_credit,font=F(R,28),fill=(170,170,170),anchor="lm")
        d.text((W-60,H-95),"#AajKiNews",font=F(B,42),fill=P["accent"] if P["dark"] or style=="card" else "#ffffff",anchor="rm")
        d.rectangle([0,H-150,int(W*t/total),H-142],fill=P["bar"] if style!="bold" else "#ff7a00")
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()

def make_cover(story,out):
    """Eye-catching 1080x1920 cover (thumbnail). Accurate to the story: headline + tag, no fake claims."""
    st=story.get("style",0); style=st if isinstance(st,str) else STYLES[int(st)%len(STYLES)]
    P=PALETTES[style]
    if not story.get("image") and story.get("images"):
        story=dict(story,image=story["images"][0]["path"],image_credit=story["images"][0].get("credit",""))
    if story.get("image") and os.path.exists(story["image"]):
        img=cover(Image.open(story["image"]),W,H)
        img=Image.blend(img,Image.new("RGB",(W,H),(0,0,0)),0.25)
    else: img=gradient(P["bg1"],P["bg2"])
    # dark fade at bottom for text
    fade=Image.new("L",(1,H)); [fade.putpixel((0,y),int(235*max(0,(y-H*0.35)/(H*0.65))**1.2)) for y in range(H)]
    img.paste(Image.new("RGB",(W,H),(0,0,0)),(0,0),fade.resize((W,H)))
    d=ImageDraw.Draw(img)
    d.rectangle([0,0,W,170],fill=P["bar"] if style!="bold" else "#ff7a00")
    d.text((W//2,85),"आज की न्यूज़",font=F(B,76),fill="black" if style=="ticker" else "white",anchor="mm")
    hf=F(B,112); lines=wrap(story["headline"],hf,W-120)
    while len(lines)>4: hf=F(B,hf.size-8); lines=wrap(story["headline"],hf,W-120)
    lh=int(hf.size*1.25); y=H-330-lh*len(lines)
    tf=F(B,48); tw=tf.getlength(story["tag"])+70
    d.rounded_rectangle([60,y-120,60+tw,y-30],radius=14,fill=P["accent"] if style not in ("bold","light") else "#e63946")
    d.text((95,y-75),story["tag"],font=tf,fill="#111" if style in ("classic","split","ticker") else "white",anchor="lm")
    for k,l in enumerate(lines):
        col=(255,230,90) if k==0 else (255,255,255)
        for dx,dy in ((4,4),(-2,-2),(2,-2),(-2,2)): d.text((60+dx,y+dy),l,font=hf,fill=(0,0,0))
        d.text((60,y),l,font=hf,fill=col); y+=lh
    d.rounded_rectangle([60,H-260,W-60,H-170],radius=45,fill=(214,40,40))
    d.text((W//2,H-215),"▶  पूरी ख़बर देखें",font=F(B,52),fill="white",anchor="mm")
    if story.get("image_credit"):
        d.text((60,H-110),"फ़ोटो: "+story["image_credit"],font=F(R,28),fill=(190,190,190),anchor="lm")
    img.save(out,"JPEG",quality=92)

if __name__=="__main__":
    stories=json.load(open(sys.argv[1]))
    here=os.path.dirname(os.path.abspath(__file__))
    for i,s in enumerate(stories):
        seed=int(hashlib.md5(s["headline"].encode()).hexdigest(),16)
        if "style" not in s: s["style"]=seed%len(STYLES)
        if not s.get("music") and not s.get("silent"):
            m=f"/tmp/reel_music_{i}.wav"
            subprocess.run([sys.executable,"-I",os.path.join(here,"music.py"),m,str(s.get("seconds",15)),str(seed%1000)],check=True)
            s["music"]=m
        render(s,s["out"]); cj=s["out"].rsplit(".",1)[0]+"-cover.jpg"; make_cover(s,cj); print("ok",s["style"],s["out"],cj)
