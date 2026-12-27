"""
SightGate v1.0 — One-Command Demo & Test Launcher
-------------------------------------------------
Run: python run_demo.py
"""

import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
PY = sys.executable

MENU = """
=========================================
   SightGate v1.0 — Control Panel
=========================================
1. Watch Unsafe Agent get hijacked (Edge)
2. Watch SightGate + HITL Popup protect Edge
3. Run Full 11-Page Benchmark (Edge)
4. Run SightGate on a Real Website URL
5. Open Visual Security Dashboard (Edge)
6. Run Unit Tests (7 tests)
0. Exit
"""


def main() -> None:
    while True:
        print(MENU)
        choice = input("Pick an option (0-6): ").strip()
        if choice == "1":
            subprocess.run([PY, str(BASE / "stage2_unsafe_agent.py")])
        elif choice == "2":
            subprocess.run([PY, str(BASE / "stage3_safe_agent.py")])
        elif choice == "3":
            subprocess.run([PY, str(BASE / "stage4_benchmark.py"), "--show"])
        elif choice == "4":
            url = input("Enter URL (default https://example.com): ").strip() or "https://example.com"
            goal = input("Enter Goal (default Summarize this page): ").strip() or "Summarize this page"
            subprocess.run([PY, str(BASE / "sightgate_run.py"), "--url", url, "--goal", goal])
        elif choice == "5":
            subprocess.run([PY, str(BASE / "stage8_dashboard.py")])
        elif choice == "6":
            subprocess.run([PY, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=str(BASE))
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 0-6.")


if __name__ == "__main__":
    main()
