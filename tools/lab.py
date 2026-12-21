"""One entry point for the bundled local utilities; no arbitrary commands."""
import argparse
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
COMMANDS={'check':'check.py','install-skill':'install_skill.py','install-pack':'install_pack.py','route':'skill_router.py','chat-export':'chat_export.py','site':'build_site.py','release':'release.py','release-page':'release_page.py','plan':'project_plan.py','workflow':'workflow_runner.py','context':'context_optimizer.py','memory':'local_memory.py','benchmark':'paired_benchmark.py','diagnose':'python_diagnostics.py','gltf':'gltf_audit.py','mcp':'mcp_local.py','csv':'csv_audit.py','links':'link_audit.py','budget':'context_budget.py','router-eval':'evaluate_router.py','sdk':'sdk.py','extension':'extension_registry.py','build-sdk':'build_sdk.py','retrieve':'retrieval.py','model-route':'model_router.py','local-infer':'local_inference.py','resources':'local_resources.py','receipt':'run_receipt.py','receipt-audit':'receipt_audit.py'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=sorted(COMMANDS));p.add_argument('args',nargs=argparse.REMAINDER);a=p.parse_args()
    return subprocess.call([sys.executable,str(ROOT/COMMANDS[a.command]),*a.args])
if __name__=='__main__':raise SystemExit(main())
