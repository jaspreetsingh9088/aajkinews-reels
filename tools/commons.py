# Find a freely licensed photo on Wikimedia Commons and download it with its credit line.
# Usage: python3 -I commons.py "search words" /tmp/photo.jpg   -> prints JSON {"image":..., "image_credit":..., "page":...}
# Only CC0 / Public domain / CC BY / CC BY-SA files are accepted (no NC/ND, no "fair use").
import sys, json, re, html, urllib.request, urllib.parse
UA={"User-Agent":"NewsReelMaker/1.0 (python-urllib; low-volume, 1 request per reel)"}
import time
def fetch(url,timeout=60):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(url,headers=UA),timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code!=429 or k==3: raise
            time.sleep(10*(k+1))
API="https://commons.wikimedia.org/w/api.php"
OK=re.compile(r"^(cc0|public domain|pd|cc by(-sa)? \d(\.\d)?( [a-z]+)?|cc by(-sa)?)$",re.I)
def get(params):
    q=urllib.parse.urlencode({**params,"format":"json"})
    return json.loads(fetch(API+"?"+q,30))
def clean(s): return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>","",s or ""))).strip()
def find(query,out):
    r=get({"action":"query","generator":"search","gsrsearch":query+" filetype:bitmap","gsrnamespace":6,"gsrlimit":20,
           "prop":"imageinfo","iiprop":"url|extmetadata|size|mime"})
    pages=sorted(r.get("query",{}).get("pages",{}).values(),key=lambda p:p.get("index",99))
    for p in pages:
        ii=(p.get("imageinfo") or [{}])[0]; m=ii.get("extmetadata",{})
        lic=clean(m.get("LicenseShortName",{}).get("value",""))
        if not OK.match(lic) or ii.get("mime") not in ("image/jpeg","image/png"): continue
        if ii.get("width",0)<800 or ii.get("size",0)>15_000_000: continue
        artist=clean(m.get("Artist",{}).get("value","")) or "Unknown"
        artist=re.sub(r"(?i)^(this (picture|photo|image) (has been|was) taken by|photo by|by)\s*","",artist)
        artist=re.split(r"[.,;(]| contact| email",artist,flags=re.I)[0].strip()[:40] or "Wikimedia Commons contributor"
        u=ii["url"].split("?")[0]; fn=u.rsplit("/",1)[1]
        tu=u.replace("/wikipedia/commons/","/wikipedia/commons/thumb/")+"/{W}px-"+fn+(".jpg" if fn.lower().endswith(".png") is False and not fn.lower().endswith((".jpg",".jpeg")) else "")
        data=None
        for Wd in (1920,960,500):
            try: data=fetch(tu.replace("{W}",str(Wd)),120); break
            except urllib.error.HTTPError as e:
                if e.code!=400: raise
        if not data: continue
        import io
        from PIL import Image
import utils.transport
import utils.session
        im=Image.open(io.BytesIO(data)).convert("RGB"); im.thumbnail((1600,1600)); im.save(out,"JPEG",quality=90)
        return {"image":out,"image_credit":f"{artist} / Wikimedia Commons ({lic})","page":ii.get("descriptionurl"),"title":p["title"]}
    return None
if __name__=="__main__":
    res=find(sys.argv[1],sys.argv[2]); print(json.dumps(res,ensure_ascii=False))
