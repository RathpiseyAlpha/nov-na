import sys,json
from pathlib import Path
d=Path(__file__).resolve().parents[1]/'design/reference/itc-ground/main'
sys.path.insert(0,str(d/'vendor'))
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

class Pen(BasePen):
    def _moveTo(self,p):
        paths.append([])
        self._lineTo(p)
    def _lineTo(self,p):
        paths[-1].append((p[0]+x,p[1]+y))
    def _qCurveToOne(self,c,b):
        a=self._getCurrentPoint()
        for i in range(1,7):
            t=i/6
            self._lineTo(tuple((1-t)**2*r+2*t*(1-t)*s+t*t*u for r,s,u in zip(a,c,b)))

out={}
for key,text,font in [('kh','វិទ្យាស្ថានបច្ចេកវិទ្យាកម្ពុជា','KhmerOSmuol'),('fr','INSTITUT DE TECHNOLOGIE','arialbd'),('country','DU CAMBODGE','arialbd'),('full','INSTITUT DE TECHNOLOGIE DU CAMBODGE','timesbd')]:
    f=Path('C:/Windows/Fonts')/(font+'.ttf')
    font=hb.Font(hb.Face(f.read_bytes()))
    tt=TTFont(f)
    glyphs=tt.getGlyphSet()
    buf=hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font,buf)
    left=0
    paths=[]
    for i,p in zip(buf.glyph_infos,buf.glyph_positions):
        assert i.codepoint
        x,y=left+p.x_offset,p.y_offset
        glyphs[tt.getGlyphName(i.codepoint)].draw(Pen(glyphs))
        left+=p.x_advance
    out[key]=paths
(d/'type.json').write_text(json.dumps(out))
