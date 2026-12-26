"""Run after baseline.py and Blender study.py. Use ITC booklet photos locally."""
import base64
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'app/tools'))
import cdp

d = root/'design/reference/itc-ground/J'
page = d/'index.html'
page.write_text("""<!doctype html><meta charset=utf-8>
<title>Building J · NovNa</title>
<style>
*{box-sizing:border-box}
body{max-width:1500px;margin:auto;padding:32px;background:#f6f5f1;color:#132e39;font:18px/1.42 'Segoe UI',sans-serif}
header,section{display:flex;gap:18px;align-items:center}
header{justify-content:space-between;margin-bottom:18px}
h1{font-size:38px;letter-spacing:-1px;line-height:1.2;margin:0}
b{color:#006d73;letter-spacing:2px;font-size:14px}
article{flex:1;min-width:0}
h2{font-size:21px;margin:8px 0}
span{float:right;font-weight:400;color:#486168}
img{width:100%;display:block}
figure{margin:0;position:relative;aspect-ratio:2.08;overflow:hidden}
figure img{position:absolute}
#east{width:249%;left:-120%;top:-60%}
#west{width:495%;left:-104%;top:-262%}
p{margin:12px 0 5px}
a{color:inherit}
footer{border-top:1px solid #acc0bd;margin-top:18px;padding-top:12px}
@media(max-width:850px){section,header{display:block}span{float:none;display:block}}
</style>
<header><div><b>NOVNA &nbsp; / &nbsp; ITC PHNOM PENH</b><h1>Building J &nbsp;·&nbsp; Laboratory</h1></div>
<div>Estimated eaves <strong>30.5 m</strong> &nbsp; / &nbsp; Window spacing <strong>3.8 m</strong><br>
Matched Blender cameras and lighting &nbsp; / &nbsp; 1.70 m figure</div></header>
<section>
<article><h2>ITC photograph <span>East view · page 17</span></h2><figure><img id=east src="p17-370.jpeg"></figure></article>
<article><h2>ITC photograph <span>West view · page 6</span></h2><figure><img id=west src="p6-68.jpeg"></figure></article>
</section>
<section>
<article><h2>Before &nbsp; / &nbsp; NovNa <span>30.55 m crest</span></h2><a href="before-front.png"><img src="before-front.png"></a></article>
<article><h2>After &nbsp; / &nbsp; Blender study <span>≈33 m crest</span></h2><a href="after-front.png"><img src="after-front.png"></a></article>
</section>
<section>
<article><h2>Before <span>Eye height 1.63 m</span></h2><a href="before-scale.png"><img src="before-scale.png"></a></article>
<article><h2>After <span>Eye height 1.63 m</span></h2><a href="after-scale.png"><img src="after-scale.png"></a></article>
</section>
<section>
<article><h2>West end before</h2><a href="before-west.png"><img src="before-west.png"></a></article>
<article><h2>West end after</h2><a href="after-west.png"><img src="after-west.png"></a></article>
</section>
<footer><strong>Scale check</strong> &nbsp; The calibrated west view gives 30.5–30.7 m at the eaves and 3.7–3.8 m between window rows.
Two supplied lane photos guide the entrances. Sign text and gate dimensions are unverified.
<a href="https://itc.edu.kh/wp-content/uploads/2024/07/Short_ITC_booklet_ver-5.pdf#page=17">ITC booklet</a></footer>
""", encoding='utf8')
browser = cdp.Page(page.as_uri(),1480,1850)
try:
    assert browser.js("await Promise.all([...document.images].map(i=>i.decode()));return document.images.length===8")
    height = browser.js('return document.querySelector("footer").getBoundingClientRect().bottom+24')
    shot = browser.call('Page.captureScreenshot',format='png',clip=dict(x=0,y=0,width=1480,height=height,scale=1),captureBeyondViewport=True)
    (d/'comparison.png').write_bytes(base64.b64decode(shot['data']))
finally:
    browser.close()
