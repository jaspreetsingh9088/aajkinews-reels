import json, sys, subprocess, math
from PIL import Image, ImageDraw, ImageFont
W,H,FPS=1080,1920,30
B="/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
R="/usr/share/fonts/truetype/freefont/FreeSans.ttf"
def F(p,s): return ImageFont.truetype(p,s,layout_engine=ImageFont.Layout.RAQM)
def wrap(text,font,maxw):
    words=text.split(); lines=[]; cur=""
    for w in words:
        t=(cur+" "+w).strip()
        if font.getlength(t)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def bg_base(tag_color):
    img=Image.new("RGB",(W,H)); d=ImageDraw.Draw(img)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=(int(12+60*t),int(18+4*(1-t)),int(40+20*(1-t))))
    return img
def render(story,out):
    base=bg_base(None)
    hf=F(B,92); bf=F(R,54); tagf=F(B,40)
    hl=wrap(story["headline"],hf,W-140)
    body=[]
    for para in story["body"]:
        body.append(wrap(para,bf,W-140))
    total=story.get("seconds",14); N=total*FPS
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        *(["-i",story["music"]] if story.get("music") else ["-f","lavfi","-i","anullsrc=r=44100:cl=stereo"]),"-shortest","-c:v","libx264","-pix_fmt","yuv420p","-preset","medium","-crf","20","-c:a","aac","-movflags","+faststart",out],stdin=subprocess.PIPE)
    nb=len(body); body_start=1.6; per=(total-4.5-body_start)/max(nb,1)
    for i in range(N):
        t=i/FPS
        img=base.copy(); d=ImageDraw.Draw(img)
        # top brand bar
        d.rectangle([0,0,W,190],fill="#d62828")
        d.text((60,95),"आज की न्यूज़",font=F(B,78),fill="white",anchor="lm")
        pulse=0.5+0.5*math.sin(t*6)
        c=(255,int(200+55*pulse),int(200+55*pulse))
        d.rounded_rectangle([W-370,60,W-50,130],radius=12,fill=c)
        d.text((W-210,95),"ब्रेकिंग न्यूज़",font=F(B,40),fill="#d62828",anchor="mm")
        # tag
        a=ease(t/0.6)
        x0=int(-400+(460)*a)
        tw=tagf.getlength(story["tag"])+60
        d.rounded_rectangle([x0,260,x0+tw,340],radius=10,fill="#f77f00")
        d.text((x0+30,300),story["tag"],font=tagf,fill="white",anchor="lm")
        # headline slide in
        y=400
        for k,line in enumerate(hl):
            a=ease((t-0.3-0.15*k)/0.6)
            if a>0:
                xo=int(60+(1-a)*W)
                d.text((xo,y),line,font=hf,fill="white")
            y+=122
        a=ease((t-1.0)/0.5)
        d.rectangle([60,y+20,60+int(260*a),y+32],fill="#fcbf49")
        y+=90
        # body
        for j,lines in enumerate(body):
            st=body_start+j*per
            a=ease((t-st)/0.5)
            if a<=0: break
            col=(int(230*a+12*(1-a)),)*3
            for line in lines:
                d.text((60,y+int((1-a)*40)),line,font=bf,fill=col); y+=78
            y+=30
        # CTA end
        if t>total-3.2:
            a=ease((t-(total-3.2))/0.5)
            yy=H-520+int((1-a)*80)
            d.rounded_rectangle([60,yy,W-60,yy+190],radius=24,fill="#fcbf49")
            d.text((W//2,yy+65),"अपनी राय कमेंट में ज़रूर बताएं",font=F(B,54),fill="#111",anchor="mm")
            d.text((W//2,yy+140),"लाइक, शेयर और फॉलो करें",font=F(R,44),fill="#111",anchor="mm")
        # bottom source + progress
        d.rectangle([0,H-170,W,H],fill="#000")
        d.text((60,H-100),"स्रोत: "+story["source"],font=F(R,38),fill="#bbbbbb",anchor="lm")
        d.text((W-60,H-100),"#AajKiNews",font=F(B,44),fill="#fcbf49",anchor="rm")
        d.rectangle([0,H-170,int(W*t/total),H-160],fill="#d62828")
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
if __name__=="__main__":
    stories=json.load(open(sys.argv[1]))
    import os
    here=os.path.dirname(os.path.abspath(__file__))
    for i,s in enumerate(stories):
        if not s.get("music") and not s.get("silent"):
            m=f"/tmp/reel_music_{i}.wav"
            subprocess.run([sys.executable,"-I",os.path.join(here,"music.py"),m,str(s.get("seconds",14)),str(i)],check=True)
            s["music"]=m
        render(s,s["out"]); print("ok",s["out"])
