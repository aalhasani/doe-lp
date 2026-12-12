"""table II: runs e1.py (results/e1.json) unless the results exist; --rerun forces it.
The LaTeX table is produced by build_paper.py from the same JSON file."""
import json
from _run import ensure
ensure("e1.py", "results/e1.json")
print(json.dumps(json.load(open("results/e1.json")), indent=1)[:4000])
