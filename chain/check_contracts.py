"""Check the narrow and alternative contracts, and run the hypothetical C variant.

Separates two changes between the weak proof and the full one: covering header
boundaries, and requiring the first five stages to succeed.
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from extract import build, root

antt = root.parent/'rattle/antt/target/release/antt'

def counter(text):
    return [re.search(rf'^{f} n = (.+)$', text, re.M)[1] for f in ('restart', 'compared')]

def observe(unit, *headers):
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp)/'fixture'
        subprocess.run(['clang','-O1','-std=c11','-Wall','-Werror','-x','c','-','-o',binary],
                       input=unit+(root/'test.c').read_text(), text=True, check=True)
        args = ['C'+','.join(['dummy']*n) for n in headers]
        return subprocess.check_output([binary,*args], text=True).strip()

def extracted(source, edit=None):
    """Extract from a temporary copy so the recorded proofs stay untouched."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for f in ('content_encoding.c', 'urldata.h'):
            shutil.copy(root/source/f, folder/f)
        if edit:
            c = (folder/'content_encoding.c').read_text()
            assert c.count(edit[0]) == 1
            (folder/'content_encoding.c').write_text(c.replace(*edit))
        unit = build(folder)
        return unit, counter((folder/'src/Lib.antt').read_text())

old, old_counter = extracted('first')
fixed, fixed_counter = extracted('first', ('++counter >= MAX_ENCODE_STACK', 'counter++ >= MAX_ENCODE_STACK'))
new, new_counter = extracted('after')

# Folder, counter from C, declarations expected to fail.
checks = [
    ('weak', old_counter, set()),
    ('contracts/line-exact', old_counter, {'lexact', 'legal'}),
    ('contracts/line-exact-hypothetical', fixed_counter, set()),
    ('contracts/request-cap', old_counter, {'bound'}),
    ('contracts/request-cap-patched', new_counter, set()),
]
for name, expected_counter, failures in checks:
    folder = root/name
    if counter((folder/'src/Lib.antt').read_text()) != expected_counter:
        raise RuntimeError(f'{name}: model does not match the C')
    result = subprocess.run([antt,'check','--no-cache','src'], cwd=folder, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = result.stdout
    (folder/'checker.log').write_text(log)
    found = set(re.findall(r'^src/Lib\.antt:\d+:\d+: \w+: in `(\w+)`', log, re.M))
    summary = next((l for l in log.splitlines() if 'with holes' in l), log[:300])
    if found != failures or (result.returncode != 0) != bool(failures) or '0 with holes' not in summary:
        raise RuntimeError(f'{name}: unexpected result\n{log[:1800]}')
    print(f'{name}: {"rejected in " + ", ".join(sorted(failures)) if failures else "admitted"}; {summary}')

for label, unit, want in (('7.84.0', old, ('4 refused', '4 refused', '6 ok')),
                          ('hypothetical', fixed, ('5 ok', '5 refused', '6 ok')),
                          ('patched', new, ('5 ok', '5 refused', '5 refused'))):
    got = (observe(unit, 5), observe(unit, 6), observe(unit, 2, 2, 2))
    print(f'C {label}: 5 -> {got[0]}; 6 -> {got[1]}; 2+2+2 -> {got[2]}')
    if got != want:
        raise RuntimeError(f'{label}: expected {want}')
