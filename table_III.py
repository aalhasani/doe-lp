"""table III: runs e5.py (results/e5.json) unless the results exist; --rerun forces it.
The LaTeX table is produced by build_paper.py from the same JSON file."""
import json
from _run import ensure
ensure("e5.py", "results/e5.json")
print(json.dumps(json.load(open("results/e5.json")), indent=1)[:4000])
