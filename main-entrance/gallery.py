"""Offline comparison. Render the six matched pairs before running."""
from pathlib import Path
from base64 import b64decode
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app/tools'))
import cdp
d=root/'design/reference/itc-ground/main'
views=[
 ('street','Main street','The raised Khmer and French name faces the boulevard. The board is 7.42 m wide and its top is 5.76 m above grade.'),
 ('steps','Steps and ramp','The interior stair rises behind the columns. The short exterior ramp models a 15 cm change in level. Its width and position are estimates.'),
 ('parking','The forecourt','The two paths frame the planted median. The parking rows follow NovNa’s mapped bays.'),
 ('hall','Building A','The plaque spans three 4.5 m structural bays. The crest comes from ITC.'),
 ('garden','Garden walk','The palms and broad shade trees have different crown widths and heights. Each figure stands 1.70 m tall.'),
 ('bays','Parking aisle','Each marked bay measures 2.6 × 5 m. The cars illustrate occupancy.')]
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ITC · Main entrance</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f2eb;color:#173632;font:17px/1.44 'Segoe UI',sans-serif}
main{margin:auto;max-width:1560px;padding:28px 3.2%}header,.row,.labels,nav{display:flex;justify-content:space-between;gap:14px;align-items:center}
b{letter-spacing:.15em;color:#147361;font-size:13px}h1,h2{margin:0;font-weight:630;letter-spacing:-.04em}h1{font-size:38px}h2{font-size:25px}
section{border-top:1px solid #b4c8bd;margin:22px 0 0;padding-top:13px}
figure{margin:0;min-width:0;flex:1}img{width:100%;display:block}
figcaption{font-weight:650;margin:5px 0 8px;font-size:16px}
aside{font-variant-numeric:tabular-nums;text-align:right}p{margin:7px 0;color:#435c57}
a{color:#15584d;text-underline-offset:4px}nav{justify-content:flex-start;flex-wrap:wrap;margin-top:18px}
nav a,button{background:#fff;border:1px solid #a3b8b2;font:inherit;padding:7px 13px;color:#145246;cursor:pointer;border-radius:6px;text-decoration:none}
button{background:#154d46;color:white}.swipe{display:none;position:relative;overflow:hidden;margin:8px 0;--cut:50%}
.swipe img+img{position:absolute;inset:0;clip-path:inset(0 0 0 var(--cut))}
.swipe:after{content:"";position:absolute;top:0;bottom:0;left:var(--cut);border-left:3px solid white;pointer-events:none}
input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:ew-resize;margin:0}
.compare .swipe{display:block}.compare .row{display:none}.compare .labels:after{content:"Drag to compare";font-size:14px}
.refs img{aspect-ratio:1.72;object-fit:cover}.refs{margin-top:18px}footer{padding:30px 0}body.print nav,body.print footer,body.print .refs,body.print .extra{display:none}
@media(max-width:750px){header,.row{display:block}aside{text-align:left}h1{font-size:30px}aside,p{font-size:15px}.labels{flex-wrap:wrap}figure{margin-top:12px}}
</style><main><header><div><b>NOVNA &nbsp; / &nbsp; INSTITUTE OF TECHNOLOGY OF CAMBODIA</b><h1>The main entrance</h1></div>
<aside>Blender study &nbsp; · &nbsp; 1.70 m figures<br>Matched cameras and daylight</aside></header>
<nav><button onclick="document.body.classList.toggle('compare');this.textContent=document.body.classList.contains('compare')?'Side by side':'Drag to compare'">Drag to compare</button>"""
for key,title,_ in views:
    html+=f'<a href="#{key}">{title}</a>'
html+='</nav><div class="row refs">'
for f,title in [('g1','Street · CHAIN'),('g5','Garden · WACA'),('g13','Building A · CHAIN')]:
    html+=f'<figure><a href="{f}.jpg"><img src="{f}.jpg"></a><figcaption>{title}</figcaption></figure>'
html+='</div>'
for i,(key,title,description) in enumerate(views):
    html+=f'<section id="{key}" class="{"extra" if i>2 else ""}"><div class="labels"><h2>{title}</h2></div><div class="row">'
    for tag,caption in [('before','Before · NovNa'),('after','After · Blender')]:
        html+=f'<figure><figcaption>{caption}</figcaption><a href="{tag}-{key}.png"><img src="{tag}-{key}.png"></a></figure>'
    html+=f"""</div><div class="swipe"><img src="before-{key}.png"><img src="after-{key}.png"><input aria-label="Reveal original {title}" type="range" value="50" oninput="this.parentNode.style.setProperty('--cut',this.value+'%')"></div><p>{description}</p></section>"""
html+='''<footer>Dimensions are photo-based estimates. The original app geometry was rendered in Blender for both camera and lighting consistency. The study focuses on the forecourt. Distant buildings are simplified.
<a href="https://www.chain-cambodia.eu/partners/institute-technology-cambodia">CHAIN</a> ·
<a href="https://www.waca.or.jp/en/growthhacking/top-3-universities-for-fresh-graduate-high-school-students-in-cambodia/">WACA</a> ·
<a href="https://itc.edu.kh/">ITC</a></footer></main></html>'''
page=d/'index.html'
page.write_text(html,encoding='utf8')
p=cdp.Page(page.as_uri(),1540,1950)
try:
    assert p.js("await Promise.all([...document.images].map(i=>i.decode()));return document.images.length===27")
    assert p.js("document.querySelector('button').click();return document.querySelector('.swipe').clientWidth>1000")
    h=p.js("document.body.className='print';return document.querySelector('#parking').getBoundingClientRect().bottom+22")
    data=p.call('Page.captureScreenshot',format='png',clip=dict(x=0,y=0,width=1540,height=h,scale=1),captureBeyondViewport=True)
    (d/'comparison.png').write_bytes(b64decode(data['data']))
finally:p.close()
