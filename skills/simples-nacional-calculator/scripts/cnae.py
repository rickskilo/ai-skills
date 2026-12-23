#!/usr/bin/env python3
"""Verifica se os CNAEs da empresa impedem ou condicionam a opção pelo Simples Nacional. Sem internet.
Usa os Anexos VI e VII da Resolução CGSN 140/2018. Não define anexo de tributação nem garante o direito à opção."""
import argparse
import json
import re
from pathlib import Path

ARQUIVO=Path(__file__).resolve().parents[1]/"config"/"cnae-simples.json"
TEXTO={
    "impeditivo":"Consta no Anexo VI: ter este código no CNPJ impede a opção pelo Simples, mesmo como atividade secundária.",
    "ambiguo":"Consta no Anexo VII: só pode optar quem declarar que exerce apenas a parte permitida deste código.",
    "nao_listado":"Não consta nos Anexos VI e VII: o código, sozinho, não impede a opção.",
    "inexistente":"Código não encontrado na tabela CNAE do IBGE usada aqui: conferir a digitação no cartão CNPJ."}

def formatar(c): return f"{c[:4]}-{c[4]}/{c[5:]}"

def verificar(codigos,dados=None):
    d=dados or json.loads(ARQUIVO.read_text(encoding="utf-8"))
    itens=[]; vistos=set()
    for bruto in codigos:
        c=re.sub(r"[.\-/\s]","",bruto)
        if c in vistos: continue
        vistos.add(c)
        valido=re.fullmatch(r"\d{7}",c) is not None
        sit="inexistente" if not valido or c not in d["subclasses"] else "impeditivo" if c in d["impeditivos"] else "ambiguo" if c in d["ambiguos"] else "nao_listado"
        itens.append({"cnae":formatar(c) if valido else bruto,"descricao":d["subclasses"].get(c),"situacao":sit,"explicacao":TEXTO[sit]})
    s={i["situacao"] for i in itens}
    res="impeditivo" if "impeditivo" in s else "conferir" if s&{"ambiguo","inexistente"} else "sem_impedimento_por_cnae"
    return {"resultado":res,"cnaes":itens,"fonte":d["fonte"],"conferido_em":d["conferido_em"],"avisos":[
        "Informar todos os CNAEs do cartão CNPJ, principal e secundários: basta um impeditivo.",
        "Atividade proibida exercida na prática também impede, mesmo sem constar no CNPJ.",
        "Há outros impedimentos que não dependem do CNAE, como sócio pessoa jurídica, débitos sem parcelamento, limite de receita e cessão de mão de obra.",
        "O CNAE não define o anexo de tributação: isso depende da atividade de cada receita."]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cnaes",nargs="+",help="Códigos com 7 dígitos, com ou sem pontuação.")
    r=verificar(p.parse_args(argv).cnaes)
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["resultado"]=="sem_impedimento_por_cnae" else 1

if __name__=="__main__":
    raise SystemExit(main())
