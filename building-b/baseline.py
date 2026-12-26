"""Extract the unselected daylight Building B from the local NovNa model."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'app/tools'))
import cdp

out = root/'design/reference/itc-ground/B'
out.mkdir(parents=True, exist_ok=True)
port = cdp.free_port()
server = subprocess.Popen([sys.executable, str(root/'app/tools/serve.py'), str(port)])
page = None
try:
    page = cdp.Page(f'http://127.0.0.1:{port}/')
    data = page.js("""
        const {createModel} = await import('./engine/model.js');
        const campus = await (await fetch('places/itc/campus.json')).json();
        const model = createModel(document.createElement('canvas'), campus, {small:true, reduced:true});
        const b = model.list.find(b => b.id === 'B');
        return JSON.stringify(b.parts.map(({solid,glass}) => [solid,glass].map(({p,c})=>({p,c}))));
    """)
    assert len(data)>10000
    (out/'baseline.json').write_text(data)
    print(len(data), 'bytes')
finally:
    if page:
        page.close()
    server.terminate()
    server.wait()
