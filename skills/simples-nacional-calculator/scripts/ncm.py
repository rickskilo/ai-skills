#!/usr/bin/env python3
"""Consulta a tabela NCM oficial (JSON do Portal Único Siscomex) já baixada. Sem internet.
Mostra o que a tabela diz; não decide a classificação."""
import argparse
import html
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

COMUNS={"de","da","do","das","dos","para","com","sem","por","em","ou","e","a","o","as","os","un","und","pc","cx","kit"}

def limpar(s): return re.sub(r"\s+"," ",re.sub(r"<[^>]*>","",html.unescape(s))).strip(" -:")

def palavras(s):
    s=unicodedata.normalize("NFD",s.lower())
    s="".join(c for c in s if not unicodedata.combining(c))
    out=[]
    for p in re.findall(r"[a-z0-9]+",s):
        if p in COMUNS or len(p)<3: continue
        # Radical simples: aproxima singular e plural sem depender de biblioteca.
        for fim,novo in (("oes","ao"),("ais","al"),("eis","el"),("res","r"),("s","")):
            if p.endswith(fim) and len(p)-len(fim)>=3: p=p[:-len(fim)]+novo; break
        if p not in out: out.append(p)
    return out

def data(s):
    d,m,a=map(int,s.split("/")); return date(a,m,d)

class Tabela:
    def __init__(self,caminho):
        try:
            bruto=json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
            self.vigencia=str(bruto.get("Data_Ultima_Atualizacao_NCM","não informada")); self.ato=str(bruto.get("Ato","não informado"))
            self.reg={re.sub(r"\D","",n["Codigo"]):(limpar(n["Descricao"]),data(n["Data_Inicio"]),data(n["Data_Fim"])) for n in bruto["Nomenclaturas"]}
        except (OSError,KeyError,TypeError,AttributeError,ValueError) as e:
            raise ValueError(f"tabela NCM inválida ({type(e).__name__}): use o JSON original do Portal Único Siscomex") from None
        if not any(len(c)==8 for c in self.reg): raise ValueError("tabela NCM inválida: nenhum código de 8 dígitos")

    def caminho(self,cod): return [self.reg[cod[:n]][0] for n in (2,4,5,6,7,8) if len(cod)>=n and cod[:n] in self.reg]

    def consultar(self,cod,mes=None):
        cod=re.sub(r"\D","",cod)
        if len(cod)!=8: return {"ncm":cod,"situacao":"incompleto"}
        r=self.reg.get(cod)
        if r is None: return {"ncm":cod,"situacao":"não consta na tabela usada"}
        sit="vigente"
        if mes:
            a,m=map(int,mes.split("-")); ini=date(a,m,1); fim=date(a+m//12,m%12+1,1)
            if r[1]>=fim or r[2]<ini: sit="fora da vigência na competência"
        return {"ncm":cod,"situacao":sit,"hierarquia":self.caminho(cod)}

    def buscar(self,texto,limite=15):
        termos=palavras(texto); achados=[]
        for c in self.reg:
            if len(c)!=8: continue
            cam=self.caminho(c); folha=set(palavras(" ".join(cam[2:]))); tudo=set(palavras(" ".join(cam)))
            n=sum(t in tudo for t in termos)
            if n: achados.append((-n,-sum(t in folha for t in termos),c,cam))
        return [{"ncm":c,"termos_encontrados":-n,"hierarquia":cam} for n,_,c,cam in sorted(achados,key=lambda x:x[:3])[:limite]]

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tabela",type=Path); p.add_argument("--codigo",nargs="+",default=[]); p.add_argument("--buscar",help="Palavras da descrição.")
    p.add_argument("--limite",type=int,default=15)
    a=p.parse_args(argv)
    if not a.codigo and not a.buscar: p.error("Informe --codigo ou --buscar.")
    try: t=Tabela(a.tabela)
    except ValueError as e: print(json.dumps({"erro":str(e)},ensure_ascii=False)); return 2
    print(json.dumps({"tabela":t.vigencia,"ato":t.ato,"codigos":[t.consultar(c) for c in a.codigo],"busca":t.buscar(a.buscar,a.limite) if a.buscar else []},ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
