"""table VI: runs e3.py (results/e3.json) unless the results exist; --rerun forces it.
The LaTeX table is produced by build_paper.py from the same JSON file."""
import json
from _run import ensure
ensure("e3.py", "results/e3.json")
print(json.dumps(json.load(open("results/e3.json")), indent=1)[:4000])
