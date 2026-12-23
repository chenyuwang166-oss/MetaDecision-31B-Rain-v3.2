"""Offline public-tree checks. Historical fit/provenance checks are internal only.

This file is the public mode. --public is optional for compatibility with README.
Candidate checks do not authorize release; the historical FREEZE is kept unchanged
because launch.py requires its presence. It is not a seal of this reduced tree.
"""
import argparse, ast, copy, hashlib, json, re
from pathlib import Path
import service_manifest as sm

ROOT=Path(__file__).resolve().parent
PUBLIC_MODE=True
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
_C=read('config.json');_CAL=read('calibration.json')
MODEL_KEY=_C['model']['model_key']
INPUT_BUDGET=6653
SLOW_READOUT_MARGIN=32
# Only values already consumed by the runtime; no fit history or training recipe.
SERVICE_POLICY={'mode':_C['routing']['mode'],'quota':_C['routing']['quota'],
    'noul_p_cal':_CAL['models'][MODEL_KEY]['fast']['noul_calibration']['p_cal'],
    'draft':{k:_C['generation'][k] for k in ('max_new_tokens','reasoning_words')},
    'slow_max_prompt_tokens':_C['routing']['slow_max_prompt_tokens'],
    'slow_excluded_types':_C['routing'].get('slow_excluded_types',[])}
def policy_problems(p):
    bad=[]
    v=p.get('noul_p_cal')
    if type(v) is not float or not 0.81<=v<=0.95:bad.append('yes/no constant outside [0.81, 0.95]')
    if p.get('mode')!=_C['routing']['mode'] or p.get('quota')!=_C['routing']['quota']:bad.append('serving mode or quota')
    if p.get('slow_max_prompt_tokens',0)+p.get('draft',{}).get('max_new_tokens',0)+SLOW_READOUT_MARGIN>_C['model']['vllm_options']['max_model_len']:bad.append('drafting budget outside the vLLM context')
    return bad
def identity_sha256(m):
    v={'format':m['format'],'files':m['files']}
    a=m.get('adapter')
    if a is not None:v['adapter']={k:a[k] for k in ('format','subdir','files')}
    return hashlib.sha256(sm.canonical_bytes(v)).hexdigest()
def check_manifest(root=ROOT):
    root=Path(root);expected=sm.parse_manifest(root/'MANIFEST.sha256')
    actual={p.name:sha(p) for p in root.iterdir() if p.is_file() and p.name!='MANIFEST.sha256'}
    if actual!=expected:raise ValueError('MANIFEST_DRIFT')
    return expected
def checks(candidate=False,require_document_freeze=True):
    check_manifest();sm.verify_service(ROOT)
    if sm.parse_manifest(ROOT/'DOCUMENT_MANIFEST.sha256')!=sm.document_members(ROOT):raise ValueError('DOCUMENT_MANIFEST_DRIFT')
    for p in ROOT.glob('*.py'):ast.parse(p.read_text(encoding='utf-8'))
    import core, launch
    c,m,cal=read('config.json'),read('MODEL_MANIFEST.json'),read('calibration.json')
    core.validate_config(c)
    if identity_sha256(m)!=m['identity_sha256'] or c['pipeline']['model_identity_sha256']!=m['identity_sha256']:raise ValueError('MODEL_IDENTITY_MISMATCH')
    if launch.MODEL_KEY!=MODEL_KEY or launch.SERVED_MODE!=c['routing']['mode'] or c['model']['adapter']!=launch.ADAPTER_REF:raise ValueError('LAUNCH_CONTRACT_MISMATCH')
    if core.validate_threshold(c) or core.validate_threshold(launch.materialize_adapter(c,Path('/materialized/adapter'))):raise ValueError('THRESHOLD_IDENTITY_MISMATCH')
    if set(cal['models'])!={MODEL_KEY}:raise ValueError('FOREIGN_CALIBRATION')
    for route in ('fast','slow','fallback'):core.validate_calibration(cal,MODEL_KEY,route)
    launch.check_preparation(allow_nonformal=True)
    if not candidate:
        launch.check_preparation()  # preserves refusal of a missing real revision
        raise ValueError('PUBLIC_RELEASE_NOT_BOUND: reduced tree requires its own release approval')
    return {'status':'PUBLIC_CANDIDATE_CHECK_PASS','model_execution':False,'network':False,
        'release_allowed':False,'historical_freeze_valid_for_public_tree':False,
        'historical_fit_checks':'internal/service/pkg_check.py'}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--public',action='store_true')
    g=ap.add_mutually_exclusive_group();g.add_argument('--document-check',action='store_true');g.add_argument('--candidate-document-check',action='store_true')
    a=ap.parse_args();print(json.dumps(checks(candidate=a.candidate_document_check,require_document_freeze=not a.candidate_document_check),sort_keys=True))
if __name__=='__main__':main()
