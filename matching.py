from pathlib import Path
from PIL import Image
import imagehash
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def text_score(a,b):
    a,b=(a or "").lower().strip(),(b or "").lower().strip()
    if not a or not b: return 0.0
    try:
        m=TfidfVectorizer(ngram_range=(1,2)).fit_transform([a,b])
        return float(cosine_similarity(m[0:1],m[1:2])[0][0])
    except ValueError: return 0.0

def image_score(a,b):
    if not a or not b or not Path(a).exists() or not Path(b).exists(): return None
    try:
        h1=imagehash.phash(Image.open(a).convert("RGB"))
        h2=imagehash.phash(Image.open(b).convert("RGB"))
        return max(0.0,1.0-(h1-h2)/64)
    except Exception: return None

def compare(lost,found):
    cat=float(lost["category"].lower()==found["category"].lower())
    txt=text_score(lost["item_name"]+" "+(lost.get("description") or ""),
                   (found.get("item_name") or "")+" "+(found.get("description") or ""))
    loc=text_score(lost["last_seen_location"],found["found_location"])
    img=image_score(lost.get("old_photo"),found.get("found_photo"))
    score=(.30*cat+.25*txt+.20*loc+.25*img) if img is not None else (.40*cat+.35*txt+.25*loc)
    return {"score":round(score*100,1),"category":round(cat*100),
            "description":round(txt*100,1),"location":round(loc*100,1),
            "image":None if img is None else round(img*100,1)}

def all_matches(lost_rows,found_rows):
    out=[]
    for l in lost_rows:
        if l["status"]=="Returned": continue
        for f in found_rows:
            if f["status"]=="Returned": continue
            s=compare(l,f)
            if s["score"]>=20: out.append({"lost":l,"found":f,**s})
    return sorted(out,key=lambda x:x["score"],reverse=True)
