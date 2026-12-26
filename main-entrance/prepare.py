from pathlib import Path
import sys,base64,json,subprocess
root=Path(__file__).resolve().parents[1]
d=root/'design/reference/itc-ground/main'
d.mkdir(exist_ok=True,parents=True)
sys.path[:0]=[str(d/'vendor'),str(root/'app/tools'),str(root.parent/'campus-guide-agi/buildings')]
import a,cdp
s,g,_=a.build()
(d/'hall.json').write_text(json.dumps([s.faces,g],default=float))
port=cdp.free_port()
server=subprocess.Popen([sys.executable,str(root/'app/tools/serve.py'),str(port)])
page=None
try:
    page=cdp.Page(f'http://127.0.0.1:{port}/')
    print(page.js("""
    const {createModel}=await import('./engine/model.js');
    const campus=await (await fetch('places/itc/campus.json')).json()
    const m=createModel(document.createElement('canvas'),campus,{reduced:true});
    const t=document.body.appendChild(document.createElement('canvas'));
    m.still(t,()=>m.look(),({root})=>{window.r=root})
    const list=[...r.ground.children,...r.trees.children,...r.things.children.slice(0,1)]
    window.exported=list.map(o=>{
        const g=o.geometry, instances=[]
        if(o.isInstancedMesh)for(let i=0;i<o.count;i++){
          const a=Array.from(o.instanceMatrix.array.slice(i*16,i*16+16))
          if(Math.abs(a[12])<76 && a[14]>6 && a[14]<85)
            instances.push([a,Array.from(o.instanceColor.array.slice(i*3,i*3+3))])
        }
        return {p:Array.from(g.attributes.position.array),c:Array.from(g.attributes.color?.array||[]),uv:Array.from(g.attributes.uv?.array||[]),ix:Array.from(g.index?.array||[]),instances}
    })
    window.hall=m.list.find(b=>b.id==='A').parts.flatMap(({solid,glass})=>[solid,glass].map(({p,c})=>({p,c})))
    return exported.map(a=>[a.p.length,a.instances.length])
    """))
    for name,expr in [('old','[exported,hall]'),('tex','r.ground.children[0].material.map.image.toDataURL("image/png")')]:
        if name=='tex':
            (d/'base.png').write_bytes(base64.b64decode(page.js('return '+expr).split(',')[1]))
        else:(d/'old.json').write_text(page.js('return JSON.stringify('+expr+')'))
finally:
    if page:page.close()
    server.terminate()
    server.wait()
