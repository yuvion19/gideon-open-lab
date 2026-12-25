"""One entry point for the bundled local utilities; no arbitrary commands."""
import argparse
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
COMMANDS = {
    'benchmark': 'paired_benchmark.py',
    'budget': 'context_budget.py',
    'build-sdk': 'build_sdk.py',
    'chat-export': 'chat_export.py',
    'check': 'check.py',
    'context': 'context_optimizer.py',
    'creative': 'creative_studio.py',
    'csv': 'csv_audit.py',
    'diagnose': 'python_diagnostics.py',
    'doctor': 'project_doctor.py',
    'extension': 'extension_registry.py',
    'glb': 'asset_3d.py',
    'gltf': 'gltf_audit.py',
    'hub': 'model_hub.py',
    'install': 'install_selected.py',
    'install-pack': 'install_pack.py',
    'install-skill': 'install_skill.py',
    'links': 'link_audit.py',
    'local-infer': 'local_inference.py',
    'mcp': 'mcp_local.py',
    'mcp-inventory': 'mcp_inventory.py',
    'measure': 'measure_runs.py',
    'memory': 'local_memory.py',
    'memory-transfer': 'memory_transfer.py',
    'model-route': 'model_router.py',
    'plan': 'project_plan.py',
    'prompt-route': 'prompt_router.py',
    'receipt': 'run_receipt.py',
    'recipe': 'workflow_recipe.py',
    'receipt-audit': 'receipt_audit.py',
    'release': 'release.py',
    'release-page': 'release_page.py',
    'resources': 'local_resources.py',
    'retrieve': 'retrieval.py',
    'route': 'skill_router.py',
    'router-eval': 'evaluate_router.py',
    'sdk': 'sdk.py',
    'site': 'build_site.py',
    'suite': 'benchmark_suite.py',
    'team': 'agent_team.py',
    'token-plan': 'token_plan.py',
    'workflow': 'workflow_runner.py',
}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=sorted(COMMANDS));p.add_argument('args',nargs=argparse.REMAINDER);a=p.parse_args()
    return subprocess.call([sys.executable,str(ROOT/COMMANDS[a.command]),*a.args])
if __name__=='__main__':raise SystemExit(main())
