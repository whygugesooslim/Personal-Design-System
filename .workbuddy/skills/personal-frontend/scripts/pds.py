"""Use the CLI in this same copy, without machine paths or external links."""
from pathlib import Path
import runpy
import sys
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parents[4]
script = root/'.agents/skills/personal-frontend/scripts/pds.py'
if not script.is_file() or script.resolve() != script:
    sys.exit('当前目录缺少独立的 .agents 本地入口。')
runpy.run_path(str(script), run_name='__main__')
