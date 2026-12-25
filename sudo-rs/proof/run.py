"""Rerun the proof: quick attempts first, then longer ones on what is left.
Usage: python3 proof/run.py [FILE [FIRST LAST PASSES]]   (from experiments/sudo-rs, with tools/ installed)"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
here = Path(__file__).resolve().parent.parent
file = sys.argv[1] if len(sys.argv) > 1 else 'proof/sudoers.mlw'
base = [here/'tools/bin/check', here/'tools/why3.conf', file]
start = time.time()
total = int(subprocess.check_output([*base, 'list'], cwd=here, text=True))

def attempt(goal, seconds, depth, wall, order):
    p = subprocess.Popen([*base, str(goal), str(seconds), str(depth), order], cwd=here, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try: out, err = p.communicate(timeout=wall)
    except subprocess.TimeoutExpired: p.kill(); p.communicate(); return goal, f'{goal:03d} FAILED (gave up after {wall}s)'
    if p.returncode or not out.strip(): raise RuntimeError(err or 'no output')
    return goal, out.strip()

# Progress is kept per file, so a stopped run can carry on. Delete it to start afresh.
saved = here/file.replace('.mlw', '.progress.json')
results = {int(k): v for k, v in json.loads(saved.read_text()).items()} if saved.exists() else {}
chosen = range(int(sys.argv[2]), int(sys.argv[3])+1) if len(sys.argv) > 2 else range(total)
passes = int(sys.argv[4]) if len(sys.argv) > 4 else 9
left = [g for g in chosen if ' PROVED ' not in results.get(g, '')]
def record(goal, line):
    if ' PROVED ' not in results.get(goal, ''): results[goal] = line
    saved.write_text(json.dumps(results, indent=0))

S, I = 'split_vc', 'inline_goal'
for seconds, depth, wall, order in ((1, 0, 30, S), (2, 2, 30, f'{S},{I}'), (10, 0, 60, S), (5, 4, 90, f'{I},{S}'),
                                    (5, 5, 150, f'{S},{I},split_all_full,introduce_premises'), (45, 1, 200, S))[:passes]:
    if not left: break
    with ThreadPoolExecutor(6) as pool:
        for goal, line in pool.map(lambda g: attempt(g, seconds, depth, wall, order), left): record(goal, line)
    left = [g for g in left if ' PROVED ' not in results[g]]
    print(f'# {seconds}s limit, depth {depth}, {order}: {len(left)} of {len(chosen)} left after {time.time()-start:.0f}s', left if len(left) < 25 else '', flush=True)
print(*[results[g] for g in sorted(results)], sep='\n')
print(f'{len(chosen)-len(left)} of {len(chosen)} goals proved')
sys.exit(bool(left))
