"""Samples the simulator's drive cycle for the browser preview, so both show the same data."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'realdash'))
from simulator import state, LOOP
keys = list(state(0))
rows = [[round(state(i / 20)[k], 2) for k in keys] for i in range(int(LOOP * 20))]
out = Path(sys.argv[1])
out.write_text('window.CYCLE=' + json.dumps(dict(hz=20, keys=keys, rows=rows), separators=(',', ':')) + '\n')
print(len(rows), 'frames')
