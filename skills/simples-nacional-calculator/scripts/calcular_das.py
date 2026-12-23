#!/usr/bin/env python3
"""Motor de apoio, não homologado. Python 3.10+, biblioteca padrão."""
import argparse
import json
import re
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

VERSION = "2.0.0"
ROOT = Path(__file__).resolve().parents[1]
CENT = D("0.01")
ZERO = D("0")
LIMIT = D("3600000")

class Bloqueio(ValueError):
    pass

def money(n):
    return str(n.quantize(CENT, rounding=ROUND_HALF_UP))

def pct(n):
    return str((n*100).quantize(D("0.000001"), rounding=ROUND_HALF_UP))

def valor(s):
    if not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,2})?", s):
        raise argparse.ArgumentTypeError("Use número não negativo com ponto decimal e até 2 casas.")
    return D(s)

def periodo(s):
    if not re.fullmatch(r"202[67]-(0[1-9]|1[0-2])", s):
        raise argparse.ArgumentTypeError("Competência AAAA-MM em 2026 ou 2027.")
    return s

def janela(pa):
    y,m=map(int,pa.split("-"))
    end=y*12+m-1-(2 if y==2027 else 1)
    def fmt(k):
        yy,mm=divmod(k,12)
        return f"{yy:04d}-{mm+1:02d}"
    return fmt(end-11),fmt(end)

def tabela(ano):
    return json.loads((ROOT/"config"/f"tabelas-{ano}.json").read_text(encoding="utf-8"))["anexos"]

def faixa(ano, anexo, rbt):
    if not rbt.is_finite() or rbt<=0:
        raise Bloqueio("RBT12 deve ser positivo para este motor.")
    for i,r in enumerate(tabela(ano)[anexo],1):
        if rbt<=D(r["limite"]):
            a=(rbt*D(r["nominal_pct"])/100-D(r["deducao"]))/rbt
            return i,r,a
    raise Bloqueio("RBT12 fora das tabelas.")

def fator_r(fs,rbt):
    if fs is None:
        raise Bloqueio("Folha12 obrigatória para receitas sujeitas ao Fator R.")
    if fs==0 and rbt>0:
        return D("0.01")
    return fs/rbt

def linha(ano, anexo, rbt, base, hibrido):
    i,r,a=faixa(ano,anexo,rbt)
    bruto=base*a
    cbs=ibs=ZERO
    if ano==2027:
        cbs=a*D(r["cbs_partilha_pct"])/100
        ibs=a*D(r["ibs_partilha_pct"])/100
        # Tabelas especiais da quinta faixa, quando ISS ultrapassa teto.
        if i==5 and anexo in ("III","IV"):
            iss=D("0.335") if anexo=="III" else D("0.4")
            if a*iss>D("0.05"):
                cbs=(a-D("0.05"))*D("0.2320" if anexo=="III" else "0.3627")
                ibs=(a-D("0.05"))*D("0.0026" if anexo=="III" else "0.0040")
    das=bruto-(base*(cbs+ibs) if hibrido else ZERO)
    return {"anexo":anexo,"faixa":i,"base":money(base),"nominal_pct":r["nominal_pct"],
            "deducao":r["deducao"],"aliquota_efetiva_tabela_pct":pct(a),
            "aliquota_efetiva_das_pct":pct(das/base),"das":money(das),
            "cbs_dentro_das": money(base*cbs) if ano==2027 and not hibrido else None,
            "ibs_dentro_das": money(base*ibs) if ano==2027 and not hibrido else None,
            "cbs_excluida_das":money(base*cbs) if hibrido else None,
            "ibs_excluido_das":money(base*ibs) if hibrido else None},das

class Parser(argparse.ArgumentParser):
    def error(self,message):
        raise Bloqueio(message)

def parser():
    p=Parser(description=__doc__)
    p.add_argument("--competencia",required=True,type=periodo)
    for name in ("rbt12","rba","rba-anterior","comissao","servico","produto"):
        p.add_argument("--"+name,required=True,type=valor)
    p.add_argument("--folha12",type=valor)
    p.add_argument("--servico-anexo",choices=["III","IV","FATOR-R"])
    p.add_argument("--regime-receita",required=True,choices=["caixa","competencia"])
    p.add_argument("--janela-confirmada",required=True,help="AAAA-MM:AAAA-MM")
    p.add_argument("--escopo-normal-confirmado",action="store_true")
    p.add_argument("--cessao-mao-obra",action="store_true")
    p.add_argument("--hibrido",action="store_true")
    p.add_argument("--transicao-caixa-confirmada",action="store_true")
    for name in ("base-cbs","base-ibs","credito-cbs","credito-ibs"):
        p.add_argument("--"+name,type=valor)
    return p

def calcular(x):
    ano=int(x.competencia[:4]); inicio,fim=janela(x.competencia)
    if not x.escopo_normal_confirmado:
        raise Bloqueio("Confirme escopo normal, enquadramento, opção, atividade e inexistência de exceções (ver SKILL.md).")
    if x.janela_confirmada!=f"{inicio}:{fim}":
        raise Bloqueio(f"Janela RBT12 e FS12 exigida: {inicio}:{fim}.")
    if x.rbt12<=0:
        raise Bloqueio("RBT12 zero: início/inatividade exige regra específica.")
    if max(x.rbt12,x.rba,x.rba_anterior)>LIMIT:
        raise Bloqueio("Acima do escopo de R$ 3,6 milhões: conferir sublimite, RBA, excesso e seus efeitos; não significa exclusão automática.")
    if x.regime_receita=="competencia" and x.rba < x.comissao+x.servico+x.produto:
        raise Bloqueio("RBA do ano incluindo PA menor que receita mensal informada.")
    if x.cessao_mao_obra:
        raise Bloqueio("Possível cessão/locação: contador deve verificar permissões e enquadramento.")
    if ano==2027 and x.regime_receita!="competencia":
        raise Bloqueio("Regime de caixa não aceito em 2027.")
    if x.competencia=="2026-12" and x.regime_receita=="caixa" and not x.transicao_caixa_confirmada:
        raise Bloqueio("Incluir saldos de operações até 31/12 ainda não recebidos; confirmar fechamento e segregação.")
    if x.hibrido and ano!=2027:
        raise Bloqueio("Híbrido não disponível no exercício 2026.")
    externos=(x.base_cbs,x.base_ibs,x.credito_cbs,x.credito_ibs)
    if not x.hibrido and any(v is not None for v in externos):
        raise Bloqueio("Bases/créditos externos são exclusivos da simulação híbrida.")
    if x.hibrido and any(v is None for v in externos) and any(v is not None for v in externos):
        raise Bloqueio("Forneça as duas bases e os dois créditos ou nenhum dos quatro.")
    if x.servico>0 and x.servico_anexo is None:
        raise Bloqueio("Informe o enquadramento de serviço confirmado: III, IV ou FATOR-R.")
    usar_fator=x.comissao>0 or (x.servico>0 and x.servico_anexo=="FATOR-R")
    fr=fator_r(x.folha12,x.rbt12) if usar_fator else None
    af="III" if fr is not None and fr>=D(".28") else "V"
    avisos=["Não homologado; conferir com contadora e PGDAS-D/PGDAS-RTC.",
            "Somente operações ordinárias no mercado interno; valores não incluem outros tributos ou encargos."]
    if ano==2027:
        avisos.append("Competência: verificar emissão, operações sem NF/no prazo e evitar duplicidade de receitas já tributadas em dezembro/2026.")
    linhas={}; total=ZERO
    for nome,base,anexo in [("comissao",x.comissao,af),("servico",x.servico,af if x.servico_anexo=="FATOR-R" else x.servico_anexo),("produto",x.produto,"I")]:
        if base==0: continue
        l,d=linha(ano,anexo,x.rbt12,base,x.hibrido); linhas[nome]=l
        total+=D(l["das"])
        if anexo=="IV":
            avisos.append("CPP e demais encargos previdenciários aplicáveis fora do DAS; não calculados.")
    res={"versao":VERSION,"competencia":x.competencia,"status":"estimativa_hibrida" if x.hibrido else "calculo_condicionado",
         "homologado":False,"janela_rbt12_fs12":[inicio,fim],
         "regime_receita":x.regime_receita,"rbt12":money(x.rbt12),"rba":money(x.rba),"rba_anterior":money(x.rba_anterior),"folha12":money(x.folha12) if x.folha12 is not None else None,
         "fator_r_pct":pct(fr) if fr is not None else None,"receitas":linhas,
         "das_total":money(total),"estimativa_regime_regular":None,"avisos":avisos}
    if x.hibrido:
        avisos.append("DAS residual calculado com partilha legal; regime regular é simulação, não apuração. Não inclui CPP/ICMS/ISS externos nem ajustes de competências.")
        if all(v is not None for v in externos):
            cb=x.base_cbs*D(".104")-x.credito_cbs
            ib=x.base_ibs*D(".001")-x.credito_ibs
            cbp=D(money(max(cb,ZERO))); ibp=D(money(max(ib,ZERO)))
            res["estimativa_regime_regular"]={"base_cbs":money(x.base_cbs),"base_ibs":money(x.base_ibs),
                "credito_cbs_informado":money(x.credito_cbs),"credito_ibs_informado":money(x.credito_ibs),
                "cbs_aliquota_padrao_pct":"10.4","ibs_aliquota_padrao_pct":"0.1",
                "cbs_a_pagar_estimada":money(cbp),"ibs_a_pagar_estimado":money(ibp),
                "saldo_credor_cbs_estimado":money(max(-cb,ZERO)),"saldo_credor_ibs_estimado":money(max(-ib,ZERO)),
                "das_mais_cbs_ibs_estimados":money(total+cbp+ibp)}
        else:
            avisos.append("Sem bases e créditos regulares: total combinado indisponível.")
    return res

def main(argv=None):
    try:
        with localcontext() as ctx:
            ctx.prec=40
            result=calcular(parser().parse_args(argv))
        code=0
    except (Bloqueio, OSError, KeyError, json.JSONDecodeError, ArithmeticError) as e:
        result={"versao":VERSION,"status":"bloqueado","homologado":False,"das_total":None,"erro":str(e)}
        code=2
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return code

if __name__=="__main__":
    raise SystemExit(main())
