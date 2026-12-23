#!/usr/bin/env python3
"""Compara o motor com valores oficiais do PGDAS-D/PGDAS-RTC. Não homologa: só mostra diferenças."""
import argparse
import json
import sys
from decimal import Decimal as D, localcontext
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calcular_das import Bloqueio, VERSION, calcular, money, parser, valor

MINIMO=3

def argv(args):
    out=[]
    for k,v in args.items():
        if v is None or v is False: continue
        out.append("--"+k)
        if isinstance(v,list): out.extend(str(i) for i in v)
        elif v is not True: out.append(str(v))
    return out

def comparar(caso,tolerancia):
    r={"nome":caso["nome"],"competencia":caso["argumentos"].get("competencia"),"motor":None,"pgdas":None,"diferenca":None}
    if caso.get("pgdas_total") is None:
        return {**r,"situacao":"sem valor oficial"}
    oficial=valor(str(caso["pgdas_total"])); r["pgdas"]=money(oficial)
    try:
        r["motor"]=calcular(parser().parse_args(argv(caso["argumentos"])))["das_total"]
    except Bloqueio as e:
        return {**r,"situacao":"bloqueado","motivo":str(e)}
    dif=D(r["motor"])-oficial
    return {**r,"diferenca":money(dif),"situacao":"confere" if abs(dif)<=tolerancia else "diverge"}

def main(args=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arquivo",type=Path)
    p.add_argument("--tolerancia",type=valor,default=D("0.05"),help="Diferença aceita por competência, em reais (padrão 0.05).")
    a=p.parse_args(args)
    with localcontext() as ctx:
        ctx.prec=40
        try:
            casos=[comparar(c,a.tolerancia) for c in json.loads(a.arquivo.read_text(encoding="utf-8"))["casos"]]
        except (OSError,KeyError,TypeError,AttributeError,ValueError,argparse.ArgumentTypeError) as e:
            print(json.dumps({"versao":VERSION,"resultado":"arquivo inválido","erro":f"{type(e).__name__}: {e}"},ensure_ascii=False,indent=2))
            return 2
    ok=[c for c in casos if c["situacao"]=="confere"]
    meses=len({c["competencia"] for c in ok})
    if any(c["situacao"] in ("diverge","bloqueado") for c in casos): res,code="divergem",1
    elif meses<MINIMO: res,code="insuficiente",1
    else: res,code="conferem",0
    print(json.dumps({"versao":VERSION,"homologado":False,"resultado":res,"competencias_distintas":meses,
        "observacao":f"São necessárias ao menos {MINIMO} competências reais e distintas. Conferir não substitui a aprovação da contadora.","casos":casos},ensure_ascii=False,indent=2))
    return code

if __name__=="__main__":
    raise SystemExit(main())
