"""Regenerate proof inputs from pinned C, run the C fixtures, and check with AnTT."""
import hashlib, json
import subprocess
import tempfile
from pathlib import Path
from extract import build, root

def cases():
    # Exercise both insertion orders, each depth, and split and unsplit lists.
    for n in range(8):
        yield [('C',n)]
        yield [('T',n)]
        yield [('C',1)]*n
        for i in range(n+1):
            yield [('T',i),('C',n-i)]
            yield [('C',i),('T',n-i)]
    yield [('C',2),('C',2),('C',2)]

def observations(unit, rows):
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp)/'fixture'
        subprocess.run(['clang','-O1','-std=c11','-Wall','-Werror','-x','c','-','-o',binary],
                       input=unit+(root/'test.c').read_text(),text=True,check=True)
        for i,headers in enumerate(cases()):
            args=[kind+','.join(['dummy']*n) for kind,n in headers]
            count,result = subprocess.check_output([binary,*args],text=True).split()
            size=sum(n for _,n in headers)
            policy=[min(size,5),'ok' if size<=5 else 'refused']
            rows.append(dict(headers=headers,observed=[int(count),result],policy=policy))
            trace='end' 
            for j,(_,n) in reversed(list(enumerate(headers))):
                trace='stage ('*n+trace+')'*n
                if j:
                    trace='boundary ('+trace+')'
            expected='added ('*int(count)+result+')'*int(count)
            yield f'fixture{i} : run 0 ({trace}) ≡ {expected}\nunfolding run\nfixture{i} = refl\n'

def verify(name):
    folder = root/name
    unit = build(folder)
    rows=[]
    facts = list(observations(unit,rows))
    src=folder/'src/Lib.antt'
    src.write_text(src.read_text()+'\n'+'\n'.join(facts))
    result=subprocess.run([root.parent/'rattle/antt/target/release/antt','check','--no-cache','src'],
        cwd=folder,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log=result.stdout
    (folder/'checker.log').write_text(log)
    print(name, len(facts), 'fixtures;', next((l for l in log.splitlines() if 'with holes' in l),log[:300]))
    if name=='after':
        valid=result.returncode==0 and '0 rejected, 0 with holes' in log
    else:
        valid=(result.returncode==1 and '5 rejected, 0 with holes' in log and
               all(f'TypeMismatch: in `{lemma}`' in log for lemma in ('atCap','exact','legal','capFromStart'))
               and 'fixture' not in log)
    if not valid:
        raise RuntimeError(log[:1800])

    mismatches=[i for i,row in enumerate(rows) if row['observed']!=row['policy']]
    if name=='after':
        assert not mismatches
    else:
        assert rows[-1]['observed']==[6,'ok']
        assert next(r for r in rows if r['headers']==[('C',5)])['observed']==[4,'refused']
    return dict(proof='accepted' if name=='after' else 'rejected',
                disagreements=mismatches, fixtures=rows)

if not __debug__:
    raise RuntimeError('Checks require assertions')
for line in (root/'SHA256SUMS').read_text().splitlines():
    digest,path=line.split()
    if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
results={name:verify(name) for name in ('first','before','after')}
(root/'results.json').write_text(json.dumps(results,indent=2)+'\n')
for name,data in results.items():
    print(name,len(data['disagreements']),'policy disagreements')
