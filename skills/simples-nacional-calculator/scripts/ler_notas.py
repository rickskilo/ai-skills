#!/usr/bin/env python3
"""Lê XML de NF-e, NFC-e e NFS-e nacional, confere CFOP, NCM, CSOSN e retenções e sugere argumentos do motor.
Não homologado. Trabalha só com arquivos locais, sem internet. Python 3.10+, biblioteca padrão."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal as D, InvalidOperation, localcontext
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from ncm import PADRAO, Tabela

VERSION="2.4.0"
MAX=5_000_000
ZERO=D(0)
REVENDA={"5102","6102","5104","6104","5115","6115","6108"}
REVENDA_ST={"5405","6404"}
MOTIVOS={
    **dict.fromkeys(("5403","6403"),"venda como substituto tributário: há ICMS próprio e ST a recolher; não é ST já recolhida"),
    **dict.fromkeys(("5101","6101","5103","6103","5401","6401","5402","6402","6107"),"venda de produção própria (Anexo II), fora do motor"),
    **dict.fromkeys(("5933","6933"),"serviço em NF-e: definir o anexo e usar --servicos"),
    **dict.fromkeys(("5922","6922","5117","6117","5119","6119","5120","6120"),"entrega futura ou venda à ordem: conferir o mês da receita para não duplicar"),
    **dict.fromkeys(("5202","6202","5411","6411"),"devolução de compra: não é receita"),
}
ENTRADA_ST={"10","30","60","70","201","202","203","500"}

class Invalido(ValueError):
    pass

def so_nome(tag): return tag.rsplit("}",1)[-1]

def achar(no,*caminho):
    for nome in caminho:
        no=next((f for f in no if so_nome(f.tag)==nome),None) if no is not None else None
    return no

def buscar(no,nome): return next((e for e in no.iter() if so_nome(e.tag)==nome),None)

def txt(no,*caminho):
    e=achar(no,*caminho) if no is not None else None
    return (e.text or "").strip() if e is not None else ""

def num(no,*caminho):
    t=txt(no,*caminho)
    if not t: return ZERO
    if not re.fullmatch(r"[0-9]{1,15}(\.[0-9]{1,10})?",t): raise Invalido(f"valor inválido em {caminho[-1]}")
    return D(t)

def dinheiro(v): return str(v.quantize(D("0.01")))

def abrir(p):
    if p.stat().st_size>MAX: raise Invalido("arquivo acima de 5 MB")
    dados=p.read_bytes()
    # DTD e entidades não existem em documento fiscal; recusar evita ataque por expansão.
    if b"\x00" in dados or re.search(rb"<!\s*(DOCTYPE|ENTITY)",dados,re.I): raise Invalido("codificação, DTD ou entidade não permitida")
    try: return ET.fromstring(dados)
    except (ET.ParseError,LookupError,ValueError) as e: raise Invalido(f"XML malformado: {e}") from None

def documento(no):
    return txt(no,"CNPJ") or txt(no,"CPF") if no is not None else ""

def filho_imposto(imposto,nome):
    g=achar(imposto,nome) if imposto is not None else None
    return next(iter(g),None) if g is not None else None

class Leitor:
    def __init__(self,cnpj,competencia,anexos,tabela=None):
        self.tabela=tabela
        self.cnpj,self.pa,self.anexos=cnpj,competencia,anexos
        self.itens=[]; self.entradas=[]; self.pend=[]; self.alertas=[]; self.ignorados=[]; self.vistas=set(); self.notas=0
        self.st_ncm=set(); self.mono_ncm=set()

    def pendencia(self,nota,msg,**k): self.pend.append({"nota":nota,"motivo":msg,**k})
    def alerta(self,nota,msg,**k): self.alertas.append({"nota":nota,"motivo":msg,**k})

    def nfe(self,raiz,inf,arq):
        ide=achar(inf,"ide"); nota=f"{'NFC-e' if txt(ide,'mod')=='65' else 'NF-e'} {txt(ide,'nNF')}"
        emit,dest=achar(inf,"emit"),achar(inf,"dest")
        chave=re.sub(r"\D","",inf.get("Id",""))
        propria=documento(emit)==self.cnpj
        if not propria and documento(dest)!=self.cnpj: return self.ignorados.append({"arquivo":arq,"motivo":"nota de outro CNPJ"})
        if chave and chave in self.vistas: return self.ignorados.append({"arquivo":arq,"motivo":"nota repetida"})
        if chave in self.canceladas: return self.ignorados.append({"arquivo":arq,"motivo":"nota cancelada"})
        if txt(ide,"tpAmb")=="2": return self.ignorados.append({"arquivo":arq,"motivo":"emitida em homologação (teste)"})
        prot=buscar(raiz,"infProt"); st=txt(prot,"cStat")
        mes=txt(ide,"dhEmi")[:7]
        saida=txt(ide,"tpNF")=="1"; fin=txt(ide,"finNFe")
        self.vistas.add(chave)
        if not propria or not saida:
            if not propria and fin=="4" and mes==self.pa: self.pendencia(nota,"devolução feita por cliente ou de compra: o motor não trata devoluções")
            if propria and not saida and mes==self.pa: self.pendencia(nota,"nota de entrada própria (possível devolução de venda): o motor não trata devoluções")
            if not propria and saida: self.entrada(nota,inf)
            return
        if mes!=self.pa: return self.ignorados.append({"arquivo":arq,"motivo":f"emissão em {mes or 'mês não informado'}, fora da competência"})
        if st not in ("100","150"): return self.pendencia(nota,"sem protocolo de autorização no XML: conferir a situação na SEFAZ")
        self.notas+=1
        if fin!="1": return self.pendencia(nota,{"2":"nota complementar","3":"nota de ajuste","4":"devolução"}.get(fin,"finalidade não tratada")+": conferir manualmente")
        crt=txt(emit,"CRT")
        if crt!="1": self.pendencia(nota,f"CRT {crt or 'ausente'} no emitente: o motor só trata optante do Simples dentro do sublimite (CRT 1)")
        uf_e,uf_d=txt(emit,"enderEmit","UF"),txt(dest,"enderDest","UF") if dest is not None else ""
        soma=ZERO
        for det in (d for d in inf if so_nome(d.tag)=="det"):
            soma+=self.item(nota,det,uf_e,uf_d,txt(ide,"idDest"))
        total=num(achar(inf,"total"),"ICMSTot","vProd") if achar(inf,"total") is not None else ZERO
        if abs(soma-total)>D("0.01"): self.alerta(nota,f"soma dos itens {dinheiro(soma)} difere do total de produtos {dinheiro(total)}")

    def item(self,nota,det,uf_e,uf_d,id_dest):
        prod,imp=achar(det,"prod"),achar(det,"imposto"); n=det.get("nItem","?")
        cfop,ncm,cest=txt(prod,"CFOP"),txt(prod,"NCM"),txt(prod,"CEST")
        conta=txt(prod,"indTot")!="0"; vprod=num(prod,"vProd")
        valor=vprod-num(prod,"vDesc")+num(prod,"vFrete")+num(prod,"vSeg")+num(prod,"vOutro")
        icms=filho_imposto(imp,"ICMS"); csosn,cst=txt(icms,"CSOSN"),txt(icms,"CST")
        pis,cof=txt(filho_imposto(imp,"PIS"),"CST"),txt(filho_imposto(imp,"COFINS"),"CST")
        ref={"item":n,"cfop":cfop,"ncm":ncm}
        if not re.fullmatch(r"\d{8}",ncm) or ncm=="00000000": self.alerta(nota,"NCM ausente ou incompleto (precisa de 8 dígitos)",**ref)
        if cst and not csosn: self.alerta(nota,"usa CST de ICMS; optante do Simples (CRT 1) normalmente usa CSOSN",**ref)
        esperado={"1":"5","2":"6","3":"7"}.get(id_dest)
        if esperado and cfop[:1]!=esperado: self.alerta(nota,f"CFOP não combina com o destino da operação (idDest {id_dest})",**ref)
        if id_dest=="2" and uf_e and uf_e==uf_d: self.alerta(nota,"operação interestadual com cliente da mesma UF",**ref)
        if pis!=cof: self.alerta(nota,f"CST de PIS ({pis or '-'}) e Cofins ({cof or '-'}) diferentes",**ref)
        e_st=cfop in REVENDA_ST; mono=pis=="04" and cof=="04"
        if e_st and not cest: self.alerta(nota,"venda com ST sem CEST",**ref)
        reg={"nota":nota,**ref,"descricao":txt(prod,"xProd")[:120],"csosn":csosn or None,"valor":dinheiro(valor),"destino":None}
        if not conta: reg["destino"]="não compõe o total da nota"
        elif valor<0: self.pendencia(nota,"valor do item negativo",**ref)
        elif cfop not in REVENDA|REVENDA_ST: self.pendencia(nota,MOTIVOS.get(cfop,"CFOP não classificado como revenda: conferir se é receita"),**ref,valor=dinheiro(valor))
        elif e_st!=(csosn=="500"): self.pendencia(nota,f"CFOP {cfop} e CSOSN {csosn or 'ausente'} se contradizem sobre ST já recolhida",**ref,valor=dinheiro(valor))
        elif not e_st and csosn not in ("101","102"): self.pendencia(nota,f"CSOSN {csosn or 'ausente'} exige conferência (isenção, imunidade, ST própria ou outros)",**ref,valor=dinheiro(valor))
        elif mono and self.pa.startswith("2027"): self.pendencia(nota,"monofásico em 2027 não é suportado",**ref,valor=dinheiro(valor))
        else:
            reg["destino"]="produto" if not (e_st or mono) else ":".join(["revenda"]+["st"]*e_st+["monofasico"]*mono)
            if mono: self.alerta(nota,"marcado como monofásico na nota (CST 04): confirmar o NCM na lista oficial da Receita",**ref)
            reg["_v"]=valor
        self.itens.append(reg)
        return vprod if conta else ZERO

    def entrada(self,nota,inf):
        qtd=0
        for det in (d for d in inf if so_nome(d.tag)=="det"):
            qtd+=1; imp=achar(det,"imposto"); ncm=txt(det,"prod","NCM")
            ic=filho_imposto(imp,"ICMS")
            if (txt(ic,"CSOSN") or txt(ic,"CST")) in ENTRADA_ST: self.st_ncm.add(ncm)
            if txt(filho_imposto(imp,"PIS"),"CST") in ("02","04"): self.mono_ncm.add(ncm)
        self.entradas.append({"nota":nota,"itens":qtd})

    def nfse(self,raiz,inf,arq):
        dps=buscar(inf,"infDPS")
        if dps is None: raise Invalido("NFS-e sem os dados da DPS")
        nota=f"NFS-e {txt(inf,'nNFSe')}"; chave=re.sub(r"\D","",inf.get("Id",""))
        prest=documento(achar(dps,"prest")) or documento(achar(inf,"emit"))
        if prest!=self.cnpj: return self.ignorados.append({"arquivo":arq,"motivo":"serviço prestado por outro CNPJ"})
        if chave and chave in self.vistas: return self.ignorados.append({"arquivo":arq,"motivo":"nota repetida"})
        if chave in self.canceladas: return self.ignorados.append({"arquivo":arq,"motivo":"nota cancelada"})
        if txt(dps,"tpAmb")=="2": return self.ignorados.append({"arquivo":arq,"motivo":"emitida em homologação (teste)"})
        self.vistas.add(chave)
        mes=txt(dps,"dCompet")[:7]; emissao=txt(dps,"dhEmi")[:7]
        if mes!=self.pa:
            if emissao==self.pa: return self.pendencia(nota,f"emitida em {emissao}, mas com competência {mes}: definir o mês da receita")
            return self.ignorados.append({"arquivo":arq,"motivo":f"competência {mes or 'não informada'}, fora do período"})
        self.notas+=1
        serv,val=achar(dps,"serv","cServ"),achar(dps,"valores"); cod=txt(serv,"cTribNac"); mun=achar(val,"trib","tribMun")
        valor=num(val,"vServPrest","vServ")-num(val,"vDescCondIncond","vDescIncond")
        reg={"nota":nota,"codigo_servico":cod,"descricao":txt(serv,"xDescServ")[:60],"valor":dinheiro(valor),"destino":None}
        ref={"codigo_servico":cod,"valor":dinheiro(valor)}
        ret=txt(mun,"tpRetISSQN"); trib=txt(mun,"tribISSQN"); reg_trib=achar(dps,"prest","regTrib")
        if emissao!=mes: self.alerta(nota,f"competência {mes} e emissão {emissao} em meses diferentes",**ref)
        if txt(reg_trib,"opSimpNac")!="3": self.pendencia(nota,"nota não indica optante do Simples ME/EPP (opSimpNac 3)",**ref)
        elif txt(reg_trib,"regApTribSN") not in ("","1"): self.pendencia(nota,"nota indica tributos apurados fora do Simples (regApTribSN)",**ref)
        elif trib!="1": self.pendencia(nota,f"ISS não tributável na nota (tribISSQN {trib or 'ausente'}): imunidade, exportação ou não incidência",**ref)
        elif ret not in ("1","2","3"): self.pendencia(nota,"retenção de ISS não informada",**ref)
        elif valor<0: self.pendencia(nota,"valor do serviço negativo",**ref)
        elif cod not in self.anexos: self.pendencia(nota,f"definir o anexo do serviço {cod} com a contadora e informar --anexo {cod}=III, IV ou FATOR-R",**ref)
        else:
            reg["destino"]=f"servico:{self.anexos[cod]}"+(":iss-retido" if ret!="1" else ""); reg["_v"]=valor
        self.itens.append(reg)

    def ler(self,arquivos):
        docs=[]; self.canceladas=set()
        for p in arquivos:
            try: raiz=abrir(p)
            except (Invalido,OSError) as e: self.pendencia(p.name,f"não lido: {e}"); continue
            docs.append((p.name,raiz))
            for ev in (e for e in raiz.iter() if so_nome(e.tag)=="infEvento"):
                # NF-e: o evento só vale se registrado (cStat 135, 136 ou 155 no retorno).
                registrado=any(txt(r,"cStat") in ("135","136","155") for r in raiz.iter() if so_nome(r.tag)=="infEvento")
                if txt(ev,"tpEvento") in ("110111","110112") and registrado: self.canceladas.add(txt(ev,"chNFe"))
            ped=buscar(raiz,"infPedReg")
            if so_nome(raiz.tag)=="evento" and ped is not None and (achar(ped,"e101101") is not None or achar(ped,"e105102") is not None):
                self.canceladas.add(txt(ped,"chNFSe"))
        for nome,raiz in docs:
            try:
                infs=[e for e in raiz.iter() if so_nome(e.tag) in ("infNFe","infNFSe")]
                if infs:
                    for i in infs: (self.nfe if so_nome(i.tag)=="infNFe" else self.nfse)(raiz if len(infs)==1 else i,i,nome)
                elif buscar(raiz,"infEvento") is None: self.pendencia(nome,"formato não reconhecido: NFS-e de layout municipal ou outro documento")
            except Invalido as e: self.pendencia(nome,f"não lido: {e}")
        for i in self.itens:
            if i["destino"]=="produto":
                r={k:i[k] for k in ("item","cfop","ncm")}
                if i["ncm"] in self.st_ncm: self.alerta(i["nota"],"este NCM entrou com ST em nota de compra, mas saiu tributado: possível ICMS pago em dobro",**r)
                if i["ncm"] in self.mono_ncm: self.alerta(i["nota"],"este NCM entrou como monofásico em nota de compra, mas saiu tributado: possível PIS/Cofins pago em dobro",**r)

    def conferir_ncm(self):
        if self.tabela is None: return None
        grupos={}
        for i in self.itens:
            if not i.get("ncm"): continue
            g=grupos.setdefault((i["ncm"],i["descricao"]),{"produto":i["descricao"],**self.tabela.consultar(i["ncm"],self.pa),"avaliacao":"pendente","notas":[]})
            if i["nota"] not in g["notas"]: g["notas"].append(i["nota"])
        for g in grupos.values():
            if g["situacao"] in ("não consta na tabela usada","fora da vigência na competência"):
                self.alerta(", ".join(g["notas"]),f"NCM {g['ncm']} ({g['produto']}): {g['situacao']}",ncm=g["ncm"])
        return {"tabela":self.tabela.vigencia,"ato":self.tabela.ato,"aviso":self.tabela.aviso(self.pa),"produtos":list(grupos.values())}

    def resultado(self):
        ncm=self.conferir_ncm()
        somas=defaultdict(lambda:ZERO)
        for i in self.itens:
            if "_v" in i: somas[i["destino"]]+=i.pop("_v")
        args={"produto":dinheiro(somas.pop("produto",ZERO)),"comissao":"0.00","servico":"0.00"}
        rev=[f"{dinheiro(v)}:{k.split(':',1)[1]}" for k,v in sorted(somas.items()) if k.startswith("revenda")]
        srv=[f"{dinheiro(v)}:{k.split(':',1)[1]}" for k,v in sorted(somas.items()) if k.startswith("servico")]
        if rev: args["revendas"]=rev
        if srv: args["servicos"]=srv
        return {"versao":VERSION,"homologado":False,"competencia":self.pa,"status":"com_pendencias" if self.pend else "conferir","notas_de_venda":self.notas,
            "argumentos_sugeridos":None if self.pend else args,"parcial_sem_pendencias":args if self.pend else None,
            "pendencias":self.pend,"alertas":self.alertas,"conferencia_ncm":ncm,"itens":self.itens,"compras":self.entradas,"ignorados":self.ignorados,
            "avisos":["Só considera os arquivos enviados: conferir se todas as notas do mês estão aqui.",
                      "Confere formato e coerência. Não decide se o NCM é o correto e não consulta regra de ST do estado nem autenticidade ou situação atual da nota.",
                      "Receitas sem nota e regime de caixa precisam de conferência à parte."]}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arquivos",nargs="+",type=Path,help="Arquivos XML ou pastas.")
    p.add_argument("--cnpj",required=True,help="CNPJ da empresa, só números ou com pontuação.")
    p.add_argument("--competencia",required=True,help="AAAA-MM")
    p.add_argument("--anexo",action="append",default=[],metavar="CODIGO=ANEXO",help="Anexo confirmado de um código de serviço nacional.")
    p.add_argument("--tabela-ncm",type=Path,default=PADRAO,help="JSON oficial da NCM mais novo que o incluído na skill.")
    a=p.parse_args(argv)
    try: tabela=Tabela(a.tabela_ncm)
    except ValueError as e: p.error(str(e))
    cnpj=re.sub(r"[.\-/\s]","",a.cnpj).upper()
    if not re.fullmatch(r"[A-Z0-9]{12}\d{2}",cnpj): p.error("CNPJ inválido.")
    if not re.fullmatch(r"202[67]-(0[1-9]|1[0-2])",a.competencia): p.error("Competência AAAA-MM em 2026 ou 2027.")
    anexos={}
    for s in a.anexo:
        m=re.fullmatch(r"(\d{6})=(III|IV|FATOR-R)",s)
        if not m: p.error("Use --anexo CODIGO=III, IV ou FATOR-R, com código de 6 dígitos.")
        anexos[m[1]]=m[2]
    arqs=[]
    for c in a.arquivos: arqs+=sorted(f for f in c.rglob("*") if f.suffix.lower()==".xml") if c.is_dir() else [c]
    with localcontext() as ctx:
        ctx.prec=40
        leitor=Leitor(cnpj,a.competencia,anexos,tabela); leitor.ler(arqs)
        if not arqs: leitor.pendencia("-","nenhum XML encontrado")
        r=leitor.resultado()
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 1 if r["pendencias"] else 0

if __name__=="__main__":
    raise SystemExit(main())
