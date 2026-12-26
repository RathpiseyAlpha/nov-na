"""Build an offline comparison from the six renders and a local lane photo directory."""
from pathlib import Path
import base64
import sys

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0,str(root/'app/tools'))
import cdp

dest = root/'design/reference/itc-ground/B'
photos = Path(sys.argv[1]).resolve()
html = (here/'comparison.html').read_text(encoding='utf8')
for key in ('lane','man'):
    photo=photos/('I_'+key+'.png')
    if not photo.is_file():
        raise FileNotFoundError(photo)
    html=html.replace('{'+key+'}',photo.as_uri())
garden = dest/'courtyard'
if (dest/'ams.jpg').exists() and (garden/'before-garden.png').exists():
    (garden/'index.html').write_bytes((here/'courtyard.html').read_bytes())
    html = html.replace('<section id="lane">','<p><a href="courtyard/index.html">View the courtyard front</a></p><section id="lane">')
page=dest/'index.html'
page.write_text(html,encoding='utf8')
browser=cdp.Page(page.as_uri(),1480,2050)
try:
    print(browser.js("return [...document.images].map(i=>i.naturalWidth)"))
    assert browser.js("return document.images.length===8 && [...document.images].every(i=>i.naturalWidth)")
    for name,expr in [('comparison','document.querySelector(".note")'),('full','document.querySelector("#overview")')]:
        height=browser.js("return "+expr+".getBoundingClientRect().bottom+12")
        shot=browser.call('Page.captureScreenshot',format='png',clip=dict(x=0,y=0,width=1480,height=height,scale=1),captureBeyondViewport=True)
        (dest/(name+'.png')).write_bytes(base64.b64decode(shot['data']))
finally:
    browser.close()
