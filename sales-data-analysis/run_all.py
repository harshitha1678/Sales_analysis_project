"""
Run the complete Sales Data Analysis pipeline end-to-end.
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    ROOT / "scripts" / "generate_data.py",
    ROOT / "scripts" / "sales_analysis.py",
    ROOT / "scripts" / "build_excel_dashboard.py",
    ROOT / "scripts" / "build_notebook.py",
]


def main() -> None:
    for script in SCRIPTS:
        print(f"\n>>> Running {script.name} ...")
        res = subprocess.run([sys.executable, str(script)], check=False)
        if res.returncode != 0:
            raise SystemExit(f"Failed running {script.name} (exit code {res.returncode})")
    print("\nAll pipeline stages completed successfully!")


if __name__ == "__main__":
    main()
