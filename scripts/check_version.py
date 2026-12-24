"""Check that all version numbers match and print the changelog entry."""
import re
import sys
from pathlib import Path

root = Path(__file__).parents[1]
blueprint = (root / "blueprints/automation/motion_light_plus.yaml").read_text(encoding="utf-8")
readme = (root / "README.md").read_text(encoding="utf-8")
changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")

versions = {
    "blueprint header": re.search(r"^# Version: (\S+)", blueprint, re.M)[1],
    "blueprint name": re.search(r"name: Motion Light Plus \((\S+)\)", blueprint)[1],
    "blueprint description": re.search(r"🏷️ Version: (\S+)", blueprint)[1],
    "README": re.search(r"\*\*Version:\*\* `(\S+)`", readme)[1],
    "CHANGELOG": re.search(r"^## \[(\S+)\]", changelog, re.M)[1],
}
if len(sys.argv) > 1:
    versions["tag"] = sys.argv[1].removeprefix("v")
if len(set(versions.values())) != 1:
    sys.exit(f"Version mismatch: {versions}")
print(re.search(r"^## \[.*?\n(.*?)(?=^## \[|\Z)", changelog, re.M | re.S)[1].strip())
