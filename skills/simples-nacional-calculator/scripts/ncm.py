#!/usr/bin/env python3
"""Consulta a tabela NCM oficial incluída na skill ou outra mais nova em JSON. Sem internet.
Mostra o que a tabela diz; não decide a classificação."""
import argparse
import html
import json
import math
import re
import unicodedata
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

PADRAO=Path(__file__).resolve().parents[1]/"config"/"ncm-vigente.json"
URL="https://portalunico.siscomex.gov.br/classif/api/publico/nomenclatura/download/json"
VALIDADE=60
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

def sem_acento(s): return "".join(c for c in unicodedata.normalize("NFD",s.lower()) if not unicodedata.combining(c))

def expandir(texto):
    """Troca nome comercial pelas palavras da nomenclatura. Mantém o resto do texto."""
    mapa=json.loads((Path(__file__).resolve().parents[1]/"config"/"termos-comerciais.json").read_text(encoding="utf-8"))["termos"]
    alvo=sem_acento(texto); usados=[]; extra=[]
    for nome in sorted(mapa,key=len,reverse=True):
        padrao=r"(?<![a-z0-9])"+re.escape(sem_acento(nome))+r"(?![a-z0-9])"
        if re.search(padrao,alvo): alvo=re.sub(padrao," ",alvo); usados.append(nome); extra.append(mapa[nome])
    return palavras(" ".join(extra+[alvo])),usados

def data(s):
    d,m,a=map(int,s.split("/")); return date(a,m,d)

class Tabela:
    def __init__(self,caminho=PADRAO):
        self._indice=None
        try:
            bruto=json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
            self.vigencia=str(bruto.get("Data_Ultima_Atualizacao_NCM","não informada")); self.ato=str(bruto.get("Ato","não informado"))
            self.reg={re.sub(r"\D","",n["Codigo"]):(limpar(n["Descricao"]),data(n["Data_Inicio"]),data(n["Data_Fim"])) for n in bruto["Nomenclaturas"]}
        except (OSError,KeyError,TypeError,AttributeError,ValueError) as e:
            raise ValueError(f"tabela NCM inválida ({type(e).__name__}): use o JSON original do Portal Único Siscomex") from None
        if not any(len(c)==8 for c in self.reg): raise ValueError("tabela NCM inválida: nenhum código de 8 dígitos")

    def aviso(self,mes=None,hoje=None):
        """Avisa quando a tabela pode não refletir a competência ou está antiga."""
        m=re.search(r"(\d{2}/\d{2}/\d{4})",self.vigencia)
        if not m: return "Tabela NCM sem data: baixar a atual em "+URL
        base=data(m[1])
        if (hoje or date.today())-base>timedelta(days=VALIDADE): return f"Tabela NCM de {m[1]}, com mais de {VALIDADE} dias: baixar a atual em {URL} e usar --tabela-ncm"
        if mes and tuple(map(int,mes.split("-")))>(base.year,base.month): return f"Tabela NCM de {m[1]}, anterior à competência {mes}: confirmar se houve mudança em {URL}"
        return None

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

    def buscar(self,texto,limite=15,posicao=""):
        """Pontua mais as palavras raras na tabela e as que aparecem perto do código, não no capítulo."""
        if self._indice is None:
            self._indice={}
            for c in self.reg:
                if len(c)!=8: continue
                niveis=[(3,self.reg[c][0])]+[(2,self.reg[c[:n]][0]) for n in (7,6,5) if c[:n] in self.reg]+([(1,self.reg[c[:4]][0])] if c[:4] in self.reg else [])
                pesos={}
                for peso,d in niveis:
                    for p in palavras(d): pesos[p]=max(peso,pesos.get(p,0))
                self._indice[c]=pesos
            self._freq=Counter(p for w in self._indice.values() for p in w)
        termos,usados=expandir(texto); total=len(self._indice); achados=[]
        idf={t:math.log(total/self._freq[t]) for t in termos if self._freq[t]}
        for c,pesos in self._indice.items():
            if not c.startswith(posicao): continue
            hits=[t for t in idf if t in pesos]
            if hits: achados.append((-sum(idf[t]*(1+pesos[t]/3) for t in hits),c,hits))
        return {"nomes_comerciais_traduzidos":usados,"palavras_fora_da_tabela":[t for t in termos if t not in idf],
            "candidatos":[{"ncm":c,"palavras":h,"hierarquia":self.caminho(c)[1:]} for _,c,h in sorted(achados)[:limite]]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("tabela",type=Path,nargs="?",default=PADRAO,help="JSON oficial mais novo. Padrão: tabela incluída na skill."); p.add_argument("--codigo",nargs="+",default=[]); p.add_argument("--buscar",help="Palavras da descrição.")
    p.add_argument("--limite",type=int,default=15); p.add_argument("--posicao",default="",help="Restringe a busca a um capítulo ou posição, ex.: 85 ou 8517.")
    a=p.parse_args(argv)
    if not a.codigo and not a.buscar: p.error("Informe --codigo ou --buscar.")
    try: t=Tabela(a.tabela)
    except ValueError as e: print(json.dumps({"erro":str(e)},ensure_ascii=False)); return 2
    print(json.dumps({"tabela":t.vigencia,"ato":t.ato,"aviso":t.aviso(),"codigos":[t.consultar(c) for c in a.codigo],"busca":t.buscar(a.buscar,a.limite,re.sub(r"\D","",a.posicao)) if a.buscar else None},ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
