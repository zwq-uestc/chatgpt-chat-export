"""Embed static visual assets without parser normalization; audit evidence separately."""
import base64, hashlib, html, re
from pathlib import Path
from xml.etree import ElementTree as ET

SVG_NS='http://www.w3.org/2000/svg'
ALLOWED={'svg','g','defs','path','rect','circle','ellipse','line','polyline','polygon','text','tspan','title','desc','clipPath','mask','marker','linearGradient','radialGradient','stop','pattern','use','symbol','image','filter','feGaussianBlur','feOffset','feMerge','feMergeNode','feColorMatrix','feBlend','feComposite','feFlood','feDropShadow','style'}

def sha(data): return hashlib.sha256(data).hexdigest()
def audit_svg(data):
    # Static SVG only; reject unsafe or unsupported assets rather than silently delete elements.
    if re.search(br'<!\s*(?:DOCTYPE|ENTITY)|<\?(?!xml\s)',data,re.I): raise ValueError('SVG contains external declaration or processing instruction')
    root=ET.fromstring(data)
    if root.tag!='{'+SVG_NS+'}svg' or not root.get('viewBox'): raise ValueError('SVG requires namespace and case-sensitive viewBox')
    ids=[];refs=[];counts={}
    for e in root.iter():
        name=e.tag.rsplit('}',1)[-1]
        if name not in ALLOWED: raise ValueError('unsupported/active SVG element: '+name)
        counts[name]=counts.get(name,0)+1
        if e.get('id'): ids.append(e.get('id'))
        vals=list(e.attrib.items())+([('style',e.text or '')] if name=='style' else [])
        for k,v in vals:
            k=k.rsplit('}',1)[-1]
            if k.lower().startswith('on') or re.search(r'@import|javascript:|expression\s*\(',v,re.I): raise ValueError('active SVG content')
            if k in ('href','src'):
                if v.startswith('#'): refs.append(v[1:])
                elif not re.match(r'^data:image/(?:png|jpeg|gif|webp);base64,',v,re.I): raise ValueError('external or unsupported SVG resource: '+v[:80])
            for m in re.findall(r'url\(\s*[\"\']?([^\)\"\']+)',v,re.I):
                if m.strip().startswith('#'): refs.append(m.strip()[1:])
                else: raise ValueError('nonlocal SVG URL: '+m[:80])
    if len(ids)!=len(set(ids)): raise ValueError('duplicate SVG ID')
    if set(refs)-set(ids): raise ValueError('unresolved SVG references: '+str(set(refs)-set(ids)))
    return {'elements':counts,'ids':ids,'refs':refs,'viewBox':root.get('viewBox')}

def static_visual(w,base):
    p=base/w['source'];data=p.read_bytes();kind=w['kind'];mime={'svg':'image/svg+xml','png':'image/png','jpeg':'image/jpeg','webp':'image/webp','gif':'image/gif'}[kind]
    info=audit_svg(data) if kind=='svg' else {}
    if kind!='svg':
        from PIL import Image
        import io
        with Image.open(io.BytesIO(data)) as im:
            if im.format.lower()!=kind: raise ValueError('image format mismatch')
            info={'width':im.width,'height':im.height};im.verify()
    # No HTML serializer ever touches SVG geometry or case-sensitive attributes.
    id=html.escape(w['id'],quote=True); caption=html.escape(w.get('caption',''));alt=html.escape(w.get('alt',w['id']),quote=True)
    uri='data:'+mime+';base64,'+base64.b64encode(data).decode()
    mode=w.get('fidelity','unverified');meta={'id':w['id'],'kind':kind,'fidelity':mode,'source':w['source'],'sha256':sha(data),'source_bytes':len(data),'structure':info,'reference':w.get('reference',''),'review':w.get('review','pending')}
    body=f'<figure class="visual-preserved" data-visual-id="{id}" data-visual-fidelity="{html.escape(mode,quote=True)}"><img data-visual-asset="{id}" src="{uri}" alt="{alt}"><figcaption>{caption}</figcaption></figure>'
    return body,meta
