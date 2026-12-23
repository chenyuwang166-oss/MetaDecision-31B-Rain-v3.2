"""Public service seals; runtime byte pins are independent of training records.

This candidate seal does not replace the historical FREEZE record or authorize release.
The original full checker and all historical records stay in the internal tree.
"""
import argparse, copy, hashlib, json, re
from pathlib import Path

PUBLIC_MODE=True
DOCUMENTS=('README.md','MODEL_CARD.md','DISCLOSURE.md')
RUNTIME_SHA256={'serve.sh': '13008367a9b37988de9c7acfa1d2340ca7dea502fd352887fc61783749d279c3', 'launch.py': '2ccce565c3b1f34412b511111df499b64c17b2dc369f6ac77e3e3ce093c29e7a', 'server.py': 'dbce4f70c2c684ac8ea5069a9dfa1d30aa33a8e1c33d274d91fd3c2a953c6951', 'core.py': 'fb4169ed1c6c9d69e406e9a33d69a71cc49aa48e0155d9544bb9f3bf41690a17', 'backends.py': 'e0613ebb8e05fd22673e0502a131dcc33a5af563998cf5a12143878131518f93', 'quota.py': '8b039bc30c13e6c5a63668f3064fbb311358f9295922a817ec26f09893936f8d', 'attention.py': '9c887f4e5f8ea2858f79a629e684ea71b07359d49d2a0bf31b5f993cb367e547', 'model_setup.py': '6c7cd992039327178b72247b8b0f44214a5a00e43abcc0f583130dfe91586dd7', 'item_deadline.py': '164c7da200fc8f84a1c5426336a96b40cfbdbdb785e7347c9d06de83e6e90312', 'post_calibration.py': 'b1de59c1ab19857e76925eb45e1e9b0496da549416b201bbea8889f71b6f0195', 'config.json': 'd628c765a9c03ddd839252927f81548913b72a14eebed4a34b4094caa2a87850', 'calibration.json': 'bba3d58cb6d18949285368c2561a3f66b83e26dc1273eb91c56abfe2d44bd0fb', 'MODEL_MANIFEST.json': '0ba4caba30cd454c8c54b34a818d40f89a996d34edb46d48a3ba5e492fa18146', 'FREEZE.json': 'ca3d163bab055381827226140568f3bef7eaac187cebd76878e0b63e9e442356'}
EXCLUDED=set(DOCUMENTS)|{'SERVICE_MANIFEST.sha256','MANIFEST.sha256','DOCUMENT_MANIFEST.sha256'}

def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def canonical_bytes(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def config_bytes(v):
    v=copy.deepcopy(v);v.get('package',{}).pop('finalized',None)
    return canonical_bytes(v)
def config_digest(path):return hashlib.sha256(config_bytes(read(path))).hexdigest()
def manifest_bytes(m):return ''.join(h+'  '+n+'\n' for n,h in sorted(m.items())).encode()
def parse_manifest(path):
    out={}
    for line in Path(path).read_text('utf-8').splitlines():
        h,n=line.split('  ',1)
        if not re.fullmatch('[0-9a-f]{64}',h) or Path(n).name!=n or n in out:raise ValueError('UNSAFE_MANIFEST')
        out[n]=h
    return out
def service_members(root):
    out={}
    for p in Path(root).iterdir():
        if p.is_symlink():raise ValueError('SERVICE_LINK:'+p.name)
        if p.is_dir():
            if p.name not in ('__pycache__','.git'):raise ValueError('SERVICE_DIRECTORY:'+p.name)
            continue
        if p.name not in EXCLUDED:out[p.name]=config_digest(p) if p.name=='config.json' else sha(p)
    return out
def verify_service(root):
    root=Path(root)
    for n,h in RUNTIME_SHA256.items():
        p=root/n
        if p.is_symlink() or not p.is_file() or sha(p)!=h:raise ValueError('PUBLIC_RUNTIME_DRIFT:'+n)
    expected=parse_manifest(root/'SERVICE_MANIFEST.sha256')
    if expected!=service_members(root):raise ValueError('SERVICE_MANIFEST_DRIFT')
    if not set(RUNTIME_SHA256)<=set(expected):raise ValueError('SERVICE_MANIFEST_INCOMPLETE')
    return expected
def service_digest(root):verify_service(root);return sha(Path(root)/'SERVICE_MANIFEST.sha256')
def document_members(root):return {n:sha(Path(root)/n) for n in DOCUMENTS}
def document_digest(root):return hashlib.sha256(manifest_bytes(document_members(root))).hexdigest()
def refresh_full_manifest(root):
    root=Path(root)
    (root/'MANIFEST.sha256').write_bytes(manifest_bytes({p.name:sha(p) for p in root.iterdir() if p.is_file() and p.name!='MANIFEST.sha256'}))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['verify']);ap.add_argument('--root',type=Path,required=True);ap.add_argument('--public',action='store_true');a=ap.parse_args()
    verify_service(a.root);print(json.dumps({'status':'PUBLIC_SERVICE_CHECK_PASS','release_allowed':False}))
if __name__=='__main__':main()
