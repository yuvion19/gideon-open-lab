"""Build an offline wheel from an explicit SDK subset of the validated source kit."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

if __package__:
    from .release import gather, ROOT
else:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from tools.release import gather, ROOT

MODULES=('sdk','extension_registry','skill_router','chat_export','install_pack','install_skill',
         'project_plan','context_optimizer','paired_benchmark','mcp_local','mcp_schemas','retrieval',
         'model_router','workflow_runner','python_diagnostics','gltf_audit','local_inference',
         'local_resources','run_receipt','local_memory','memory_transfer','agent_team','team_resources','benchmark_suite',
         'measure_runs','model_hub','project_doctor','asset_3d','install_selected','receipt_audit','token_plan')
CATALOG=('skills.json','packs.json','router-rules.json','extension-schema.json')
EXPORTS=('API_VERSION','version','list_skills','list_packs','get_skill','suggest_skills','make_prompt',
         'plan_tasks','optimize_context','compare_answers','doctor','validate_extension','verify_extension','retrieve_context',
         'route_model','run_workflow','plan_local','inspect_local','generate_local',
         'observe_local_resources','evaluate_resource_budget','summarize_run_receipt')


def stage(root, destination):
    data=gather(root)
    package=destination/'src/gideon_open_lab'
    def put(path, raw):
        path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    for name in ('LICENSE','NOTICE','VERSION'):
        put(destination/name,data[name]);put(package/name,data[name])
    put(destination/'pyproject.toml',data['sdk/pyproject.toml'])
    for name in MODULES:
        path='tools/'+name+'.py';put(package/path,data[path])
    for name in CATALOG:
        path='catalog/'+name;put(package/path,data[path])
    for path,raw in data.items():
        if path.startswith('skills/') and path.endswith(('/SKILL.md','/SKILL.ru.md')):put(package/path,raw)
    put(package/'tools/__init__.py',b'"""Internal SDK implementations."""\n')
    put(package/'__init__.py',('"""Public GIDEON SDK API (preview)."""\nfrom .tools.sdk import '+', '.join(EXPORTS)+'\n__all__ = '+repr(list(EXPORTS))+'\n').encode())
    return package


def build(root,dest):
    dest=Path(dest).absolute()
    if dest.exists() or dest.is_symlink() or dest.resolve().is_relative_to(root.resolve()):raise ValueError('choose a new output directory outside the source kit')
    with tempfile.TemporaryDirectory(prefix='openlab-sdk-') as tmp:
        staging=Path(tmp)/'source'; package=stage(root,staging); wheelhouse=Path(tmp)/'wheels';wheelhouse.mkdir()
        env=dict(os.environ,PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1',SOURCE_DATE_EPOCH='1577836800')
        # Never download build dependencies. A supported setuptools backend must already be installed.
        subprocess.run([sys.executable,'-m','pip','wheel','--no-index','--no-deps','--no-build-isolation','--wheel-dir',str(wheelhouse),str(staging)],check=True,env=env,timeout=180)
        wheels=list(wheelhouse.glob('*.whl'))
        if len(wheels)!=1:raise ValueError('expected exactly one wheel')
        # Reject omitted or extra package content; allow only generated distribution metadata.
        expected={'gideon_open_lab/'+p.relative_to(package).as_posix():p.read_bytes() for p in package.rglob('*') if p.is_file()}
        with zipfile.ZipFile(wheels[0]) as z:
            actual={n for n in z.namelist() if n.startswith('gideon_open_lab/')}
            if actual!=set(expected) or any(z.read(n)!=raw for n,raw in expected.items()) or z.testzip() is not None:raise ValueError('wheel package content mismatch')
        dest.mkdir(parents=False,exist_ok=False)
        target=dest/wheels[0].name
        with target.open('xb') as f, wheels[0].open('rb') as src:shutil.copyfileobj(src,f)
        return target


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);a=p.parse_args()
    try:print('Verified wheel:',build(ROOT,a.output))
    except (OSError,ValueError,subprocess.SubprocessError) as exc:p.exit(2,f'Error: {exc}\n')
    return 0
if __name__=='__main__':raise SystemExit(main())
