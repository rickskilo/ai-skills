#!/usr/bin/env python3
"""Classifica empresas por segmento de mercado com o Padrão de Segmentos 2.1 (Paulo Milreu, CC BY 4.0, padroesbrasil.org).
Sem internet. Python 3.10+, biblioteca padrão."""
import argparse
import csv
import io
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

DADOS=Path(__file__).resolve().parents[1]/"dados"/"padrao-de-segmentos-2.1.json"
COMUNS={"de","da","do","das","dos","para","com","sem","por","em","ou","e","a","o","as","os","que","um","uma","no","na","nos","nas","empresa","empresas","ltda","me","epp","eireli","sa","servico","outro","principal"}
NOVAS=["segmento_codigo","segmento","macro_setor","segmento_status","segmento_candidatos","segmento_aviso"]

def palavras(s):
    s="".join(c for c in unicodedata.normalize("NFD",s.lower()) if not unicodedata.combining(c)); out=[]
    for p in re.findall(r"[a-z0-9]+",s):
        for fim,novo in (("coes","cao"),("ais","al"),("eis","el"),("res","r"),("s","")):
            if p.endswith(fim) and len(p)-len(fim)>=3: p=p[:-len(fim)]+novo; break
        if p not in COMUNS and len(p)>1 and p not in out: out.append(p)
    return out

class Padrao:
    def __init__(self,caminho=DADOS):
        d=json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
        self.citacao=d["citacao"]; self.seg={s["codigo"]:s for s in d["segmentos"] if s["status"]=="ativo"}
        self.macro={m["codigo"]:m["nome"] for m in d["macro_setores"]}
        self.sub={x["subclasse"]:x for x in d["subclasses"]}; self.div=d["macro_setor_por_divisao"]
        self.idx={}
        for c,s in self.seg.items():
            w={}
            for peso,t in ((3,s["nome"]),(3," ".join(s["sinonimos"])),(2," ".join(s["inclui"])),(1,s["definicao"])):
                for p in palavras(t): w[p]=max(peso,w.get(p,0))
            self.idx[c]=w
        self.freq=Counter(p for w in self.idx.values() for p in w)

    def resumo(self,c,detalhe=False):
        s=self.seg[c]; r={"codigo":c,"nome":s["nome"],"macro_setor":self.macro[s["macro_setor"]]}
        if detalhe: r.update(definicao=s["definicao"],inclui=s["inclui"],nao_inclui=[{"caso":n["caso"],"vai_para":self.seg[n["vai_para"]]["nome"] if n["vai_para"] in self.seg else n["vai_para"]} for n in s["nao_inclui"]])
        return r

    def buscar(self,texto,entre=None,limite=5):
        """Ordena segmentos pela semelhança de palavras. É pista para revisão, não decisão."""
        t=[p for p in palavras(texto) if self.freq[p]]; n=len(self.idx); pontos=[]
        for c in entre or self.idx:
            v=sum(math.log(1+n/self.freq[p])*self.idx[c][p] for p in t if p in self.idx[c])
            if v: pontos.append((-v,c))
        pontos.sort()
        # Fora da lista fechada de candidatos, descarta o que pontua muito abaixo do primeiro.
        return [c for v,c in pontos[:limite] if entre or v<=pontos[0][0]*0.5]

    def classificar(self,cnae,descricao=""):
        c=re.sub(r"[.\-/\s]","",str(cnae or "")); aviso=[]
        if re.fullmatch(r"\d{6}",c) and c not in self.sub and "0"+c in self.sub:
            c="0"+c; aviso.append("CNAE com 6 dígitos: recolocado o zero inicial, comum de se perder no Excel")
        base={"cnae":c or None,"segmento":None,"candidatos":[]}
        if not re.fullmatch(r"\d{7}",c):
            cand=self.buscar(descricao) if descricao else []
            return {**base,"status":"revisar" if cand else "sem_sugestao","candidatos":cand,"aviso":"; ".join(aviso+["CNAE ausente ou inválido"+(": sugestões só pela descrição" if cand else "")])}
        x=self.sub.get(c)
        if x is None:
            m=self.div.get(c[:2])
            return {**base,"status":"sem_sugestao","macro_setor":self.macro.get(m),"aviso":"; ".join(aviso+["CNAE fora da tabela 2.3"+(": só o macro-setor foi sugerido" if m else "")])}
        base["cnae_descricao"]=x["descricao"]
        if x["nota"]: aviso.append(x["nota"])
        ativos=[s for s in x["segmentos"] if s in self.seg]
        if x["tipo"]=="unica" and len(ativos)==1:
            pista=self.buscar(descricao,limite=3) if descricao else []
            if pista and ativos[0] not in pista: aviso.append("a descrição lembra outro segmento ("+", ".join(self.seg[p]["nome"] for p in pista[:2])+"): conferir")
            return {**base,"status":"definido","segmento":ativos[0],"candidatos":ativos,"aviso":"; ".join(aviso)}
        if x["tipo"]=="possivel":
            pela_desc=self.buscar(descricao,ativos,len(ativos)) if descricao else []
            return {**base,"status":"revisar","candidatos":pela_desc+[s for s in ativos if s not in pela_desc],"aviso":"; ".join(aviso+(["candidatos reordenados pela descrição"] if pela_desc else []))}
        cand=self.buscar(descricao) if descricao else []
        return {**base,"status":"revisar" if cand else "sem_sugestao","candidatos":cand,"aviso":"; ".join(aviso+["CNAE genérica"+(": sugestões só pela descrição" if cand else ": perguntar o que a empresa vende e para quem")])}

def ler_csv(p):
    b=p.read_bytes()
    try: t=b.decode("utf-8-sig")
    except UnicodeDecodeError: t=b.decode("cp1252")
    cab=t.splitlines()[0] if t.strip() else ""
    sep=max(";,\t",key=cab.count)
    r=csv.DictReader(io.StringIO(t,newline=""),delimiter=sep); linhas=list(r)
    if not r.fieldnames: raise ValueError("arquivo vazio")
    if any(None in l for l in linhas): raise ValueError("há linhas com mais colunas que o cabeçalho: conferir separador e aspas")
    return r.fieldnames,linhas,sep

def gravar(p,campos,linhas,sep=";"):
    with p.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,campos,delimiter=sep); w.writeheader(); w.writerows(linhas)

def planilha(P,a):
    campos,linhas,sep=ler_csv(a.entrada)
    for c in filter(None,(a.coluna_cnae,a.coluna_descricao)):
        if c not in campos: raise ValueError(f"coluna '{c}' não existe. Colunas: {', '.join(campos)}")
    if set(NOVAS)&set(campos): raise ValueError("o arquivo já tem colunas de segmento: remover ou renomear")
    cont=Counter()
    for l in linhas:
        r=P.classificar(l[a.coluna_cnae],(l[a.coluna_descricao] or "") if a.coluna_descricao else ""); s=r["segmento"]; cont[r["status"]]+=1
        l.update(zip(NOVAS,[s or "",P.seg[s]["nome"] if s else "",P.macro[P.seg[s]["macro_setor"]] if s else r.get("macro_setor") or "",r["status"]," | ".join(P.seg[c]["nome"] for c in r["candidatos"]) if not s else "",r["aviso"]]))
    gravar(a.saida,campos+NOVAS,linhas,sep)
    return {"empresas":len(linhas),**cont,"arquivo":str(a.saida)}

def lista(P,a):
    itens=[{"codigo":c,"segmento":s["nome"],"macro_setor":P.macro[s["macro_setor"]],"definicao":s["definicao"],"fonte":P.citacao} for c,s in P.seg.items()]
    if a.formato=="planilha": gravar(a.saida,list(itens[0]),itens)
    elif a.formato=="odoo": gravar(a.saida,["id","name","full_name"],[{"id":"padrao_segmentos."+i["codigo"],"name":i["segmento"],"full_name":f"{i['macro_setor']} / {i['segmento']}"} for i in itens],",")
    else:
        t="\n".join(i["segmento"] for i in itens)+"\n" if a.formato=="opcoes" else json.dumps({"fonte":P.citacao,"segmentos":[{k:v for k,v in i.items() if k!="fonte"} for i in itens]},ensure_ascii=False,indent=1)+"\n"
        with a.saida.open("x",encoding="utf-8") as f: f.write(t)
    return {"segmentos":len(itens),"formato":a.formato,"arquivo":str(a.saida)}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest="cmd",required=True)
    q=sp.add_parser("empresa",help="Classifica uma empresa."); q.add_argument("--cnae",default="",help="CNAE principal, 7 dígitos."); q.add_argument("--descricao",default="",help="O que ela vende e para quem.")
    q=sp.add_parser("buscar",help="Procura segmentos por palavras."); q.add_argument("texto")
    q=sp.add_parser("planilha",help="Classifica um CSV e grava outro."); q.add_argument("entrada",type=Path); q.add_argument("saida",type=Path); q.add_argument("--coluna-cnae",required=True); q.add_argument("--coluna-descricao")
    q=sp.add_parser("lista",help="Gera os 214 segmentos para cadastrar no CRM."); q.add_argument("saida",type=Path); q.add_argument("--formato",choices=["planilha","opcoes","json","odoo"],default="planilha",help="planilha: CSV completo; opcoes: um nome por linha, para campo de lista; json: integrações; odoo: modelo Setores.")
    a=p.parse_args(argv); P=Padrao()
    try:
        if a.cmd=="empresa":
            if not (a.cnae or a.descricao): p.error("Informe --cnae, --descricao ou ambos.")
            r=P.classificar(a.cnae,a.descricao); r["candidatos"]=[P.resumo(c,True) for c in r["candidatos"][:5]]
        elif a.cmd=="buscar": r={"candidatos":[P.resumo(c,True) for c in P.buscar(a.texto)]}
        else: r=(planilha if a.cmd=="planilha" else lista)(P,a)
    except (OSError,ValueError,csv.Error) as e:
        print(json.dumps({"erro":"o arquivo de saída já existe" if isinstance(e,FileExistsError) else str(e)},ensure_ascii=False)); return 2
    print(json.dumps({**r,"fonte":P.citacao},ensure_ascii=False,indent=2)); return 0

if __name__=="__main__":
    sys.exit(main())
