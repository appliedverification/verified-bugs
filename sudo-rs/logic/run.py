"""Compile sudo-rs's real alias functions into a small harness and test them. Needs rustc only."""
import hashlib, subprocess, tempfile
from pathlib import Path

here = Path(__file__).parent
source = (here/'source/mod.rs').read_text()
assert hashlib.sha256(source.encode()).hexdigest() == '4229311b8d9a94be69639a57297274a6dde2a2dafca21c03f38a7b372de54be8'

def take(start):
    lines = source.splitlines()
    i = [n for n, l in enumerate(lines) if l.startswith(start)]
    assert len(i) == 1, start
    j = next(n for n in range(i[0], len(lines)) if lines[n] == '}' or (n == i[0] and lines[n].endswith(';')))
    return '\n'.join(lines[i[0]:j+1])

parts = [take(s) for s in ('struct VecOrd<T>', 'impl<T> VecOrd<T>', 'type FoundAliases', 'fn find_item', 'trait WithInfo',
                           "impl<'a, T> WithInfo for &'a Spec<T>", 'fn get_aliases', 'fn sanitize_alias_table')]
code = '\n\n'.join(parts)

def run(code):
    with tempfile.TemporaryDirectory() as tmp:
        rs, exe = Path(tmp)/'h.rs', Path(tmp)/'h'
        rs.write_text((here/'harness.rs').read_text().replace('//EXTRACTED', code))
        subprocess.run(['rustc', '-O', '--edition=2021', '-o', exe, rs], check=True)
        return subprocess.check_output([exe], text=True)

real = run(code)
print(real.strip())
assert ' 0 disagree with full expansion' in real
# The harness must notice a deliberate bug: ignore exclusions inside an alias.
old = '(!judgement).then(info)'
assert code.count(old) == 1
broken = run(code.replace(old, '{ let _ = info; None }'))
print('with a deliberate bug:', broken.strip())
assert ' 0 disagree with full expansion' not in broken
