"""Deterministic archive of allowlisted extension files plus MIT license."""
from pathlib import Path
import hashlib, json, zipfile
root=Path(__file__).resolve().parents[1]
version=json.loads((root/'extension/manifest.json').read_text())['version']
files=['layout.css','manifest.json','popup.css','popup.html','popup.js','settings.js','throttle.js']
assert sorted(p.name for p in (root/'extension').iterdir())==sorted(files)
out=root/'dist'; out.mkdir(exist_ok=True)
archive=out/f'butter-lite-{version}.zip'
with zipfile.ZipFile(archive,'w') as z:
    for name in sorted(files+['LICENSE']):
        path=root/'LICENSE' if name=='LICENSE' else root/'extension'/name
        info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED; info.external_attr=0o100644<<16
        z.writestr(info,path.read_bytes())
(out/'SHA256SUMS.txt').write_text(f'{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n')
