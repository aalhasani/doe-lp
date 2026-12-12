"""table VII VIII: runs e4.py (results/e4.json) unless the results exist; --rerun forces it.
The LaTeX table is produced by build_paper.py from the same JSON file."""
import json
from _run import ensure
ensure("e4.py", "results/e4.json")
print(json.dumps(json.load(open("results/e4.json")), indent=1)[:4000])
