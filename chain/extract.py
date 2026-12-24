from pathlib import Path
import json, subprocess, re
root = Path(__file__).resolve().parent

def build(folder):
    c = (folder/'content_encoding.c').read_text()
    body = c[c.index("CURLcode Curl_build_unencoding_stack("):].split("\n}",1)[0]+'\n}\n'
    field = re.findall(r'unsigned char writer_stack_depth;', (folder/'urldata.h').read_text())
    limit, = re.findall(r'^#define MAX_ENCODE_STACK \d+$', c, re.M)
    unit = (root/'harness.h').read_text().replace('DEPTH_FIELD',''.join(field))+'\n'+limit+'\n'+body
    if "int maybechunked" in body:
        unit = unit.replace(limit, "#define new_unencoding_writer(a,b,c) new_unencoding_writer(a,b,c,0)\n"+limit)
    cmd = ['clang','-std=c11','-x','c','-']
    raw = subprocess.check_output(cmd+['-fsyntax-only','-Xclang','-ast-dump=json'],input=unit,text=True)
    fn, = [n for n in json.loads(raw)['inner'] if n.get('name')=='Curl_build_unencoding_stack']
    def walk(n):
        yield n
        for child in n.get('inner',[]): yield from walk(child)
    def strip(n):
        while n['kind']=='ImplicitCastExpr': n, = n['inner']
        return n
    guard, = [n for n in walk(fn) if n.get('kind')=='IfStmt' and n['inner'][0].get('opcode')=='>='
              and any(x.get('opcode')=='++' for x in walk(n['inner'][0]))]
    inc, num = map(strip,guard['inner'][0]['inner'])
    assert inc['opcode']=='++' and num['kind']=='IntegerLiteral'
    ret = guard['inner'][1]['inner'][-1]
    assert ret['kind']=='ReturnStmt' and strip(ret['inner'][0])['referencedDecl']['name']=='CURLE_BAD_CONTENT_ENCODING'
    arg, = inc['inner']
    if arg['kind']=='MemberExpr':
        assert arg['name']=='writer_stack_depth' and field and arg['type']['qualType']=='unsigned char'
        assert strip(arg['inner'][0])['referencedDecl']['name']=='k'
        assert 'struct SingleRequest *k = &data->req;' in body
        reset='n'
    else:
        local, = [x for x in fn['inner'][-1]['inner'] if x['kind']=='DeclStmt' and x['inner'][0]['id']==arg['referencedDecl']['id']]
        reset=local['inner'][0]['inner'][0]['value']
    proof = (root/'proof.txt').read_text().replace('@RESET@',reset).replace('@COMPARE@','n' if inc['isPostfix'] else 'suc n').replace('@LIMIT@',num['value'])
    (folder/'src').mkdir(exist_ok=True)
    (folder/'src/Lib.antt').write_text(proof)
    (folder/'antt-project.json').write_text(json.dumps({'name':'chain','mounts':{'std':'../../rattle/antt/lib','native':'../../rattle/antt/lib/native'},'native-extensions':['nat']}))
    return unit

if __name__=='__main__':
    for name in ['before','after']:
        build(root/name)
