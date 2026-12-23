"""Sincronizador de instruções Markdown • Codex • 22/12/2026 • 1.0"""
import argparse, json, os, re, shutil, tempfile, urllib.request
from pathlib import Path

TARGETS={'codex':'.agents','antigravity':'.agents','claude':'.claude','copilot':'.github','qwen':'.qwen','aider':'ai-context','hermes':'.hermes'}
MANUAL_ONLY={'simples-nacional-calculator','segmentador-crm'}
ROOT=Path(__file__).resolve().parent
API='https://api.github.com/repos/rickskilo/ai-skills'
def fetch(url):
    with urllib.request.urlopen(url,timeout=18) as r:
        data=r.read(250001)
    if len(data)>250000: raise ValueError('Arquivo grande demais')
    return data.decode('utf8')

def sources(remote, names):
    if remote:
        rev=json.loads(fetch(API+'/commits/main'))['sha']
        if not re.fullmatch('[a-f0-9]{40}',rev): raise ValueError('Commit inválido')
        files=json.loads(fetch(API+'/git/trees/'+rev+'?recursive=1'))
        if files.get('truncated'): raise ValueError('Árvore incompleta')
        paths=[i['path'] for i in files['tree'] if i['mode']=='100644']
    else:
        rev='local'
        paths=[p.relative_to(ROOT).as_posix() for p in (ROOT/'skills').glob('*/SKILL.md')]
    manual=set(names)&MANUAL_ONLY
    if manual: raise ValueError('Instalação manual da pasta completa obrigatória: '+', '.join(sorted(manual)))
    out={}
    for path in paths:
        m=re.fullmatch('skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL.md',path)
        if not m or m[1] in MANUAL_ONLY or (names and m[1] not in names): continue
        body=fetch('https://raw.githubusercontent.com/rickskilo/ai-skills/'+rev+'/'+path) if remote else (ROOT/path).read_text(encoding='utf8')
        body=body.replace('\r\n','\n')
        meta=body.split('---\n',2)
        if len(meta)!=3 or meta[0] or 'name: '+m[1] not in meta[1].splitlines() or not re.search('(?m)^description: .+',meta[1]):
            raise ValueError('Cabeçalho inválido '+path)
        out[m[1]]=body
    if not out or set(names)-out.keys(): raise ValueError('Seleção ausente no catálogo')
    return rev,out

def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data.encode())
    os.replace(f.name,p)

def sync(folder,name,body,apply,undo):
    p=folder/name/'SKILL.md'
    info=folder.parent/'.ai-skills-history'/(name+'.json')
    for node in (p,info):
        if node.resolve()!=node.absolute(): raise ValueError('Caminho redirecionado '+str(node))
    history=json.loads(info.read_text(encoding='utf8')) if info.exists() else []
    current=p.read_bytes().decode() if p.exists() else None
    if current!=(history[-1] if history else None): return 'preservado (alteração local ou externo)'
    if undo:
        if not history: return 'sem histórico'
        history.pop()
        body=history[-1] if history else None
        status='reverter' if body else 'remover instalação inicial'
    else:
        if current==body: return 'atualizado'
        status='instalar' if current is None else 'atualizar'
        history.append(body)
    if apply:
        if body is None: p.unlink()
        else: write(p,body)
        write(info,json.dumps(history,ensure_ascii=False))
    return status

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--target',choices=TARGETS,nargs='+',default=[])
    cli.add_argument('--project',type=Path,default=Path.cwd())
    cli.add_argument('--skill',nargs='+',default=[])
    cli.add_argument('--apply',action='store_true')
    cli.add_argument('--report',type=Path)
    group=cli.add_mutually_exclusive_group()
    group.add_argument('--github',action='store_true')
    group.add_argument('--undo',action='store_true')
    a=cli.parse_args()
    if a.undo:
        if not a.skill or not all(re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',n) for n in a.skill): cli.error('Informe --skill para reverter')
        rev,items='histórico',dict.fromkeys(a.skill)
    else: rev,items=sources(a.github,a.skill)
    if a.apply and not a.target: cli.error('Escolha --target')
    lines=['Execução' if a.apply else 'Prévia',rev,'Catálogo Markdown: '+', '.join(sorted(items)), 'Instalação manual (pasta completa): '+', '.join(sorted(MANUAL_ONLY))]
    for cmd in ['codex','claude','agy','code','qwen','aider','hermes','cursor','gemini']:
        lines.append(cmd+' • '+str(shutil.which(cmd) or 'ausente do PATH'))
    folders={(Path.home() if t=='hermes' else a.project).resolve()/TARGETS[t]/'skills' for t in a.target}
    for folder in sorted(folders):
        for name,body in sorted(items.items()):
            lines.append(str(folder/name)+' • '+sync(folder,name,body,a.apply,a.undo))
    result='\n'.join(lines)
    print(result)
    if a.report:
        with a.report.open('x',encoding='utf8') as report: report.write(result)

if __name__=='__main__':
    main()
