import json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EU="11222333000181"; OUTRO="99888777000166"
def item(n=1,cfop="5102",ncm="85176259",csosn="102",pis="49",v="100.00",cest="",icms=None,extra=""):
    ic=icms or f"<ICMSSN><orig>0</orig><CSOSN>{csosn}</CSOSN></ICMSSN>"
    return f'<det nItem="{n}"><prod><xProd>Item</xProd><NCM>{ncm}</NCM>{f"<CEST>{cest}</CEST>" if cest else ""}<CFOP>{cfop}</CFOP><vProd>{v}</vProd>{extra}<indTot>1</indTot></prod><imposto><ICMS>{ic}</ICMS><PIS><PISOutr><CST>{pis}</CST></PISOutr></PIS><COFINS><COFINSOutr><CST>{pis}</CST></COFINSOutr></COFINS></imposto></det>'
def nfe(itens,total,n=1,emit=EU,dest=OUTRO,mes="2026-10",tp="1",fin="1",amb="1",dst="1",stat="100",crt="1"):
    ch=str(n).zfill(44)
    return f'<nfeProc xmlns="http://www.portalfiscal.inf.br/nfe"><NFe><infNFe Id="NFe{ch}"><ide><mod>55</mod><nNF>{n}</nNF><dhEmi>{mes}-05T10:00:00-03:00</dhEmi><tpNF>{tp}</tpNF><idDest>{dst}</idDest><tpAmb>{amb}</tpAmb><finNFe>{fin}</finNFe></ide><emit><CNPJ>{emit}</CNPJ><enderEmit><UF>RJ</UF></enderEmit><CRT>{crt}</CRT></emit><dest><CNPJ>{dest}</CNPJ><enderDest><UF>RJ</UF></enderDest></dest>{"".join(itens)}<total><ICMSTot><vProd>{total}</vProd></ICMSTot></total></infNFe></NFe><protNFe><infProt><cStat>{stat}</cStat></infProt></protNFe></nfeProc>'
def nfse(v="1000.00",ret="1",cod="010701",n=1,comp="2026-10-10",sn="3",trib="1",desc=""):
    return f'<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse"><infNFSe Id="NFS{str(n).zfill(50)}"><nNFSe>{n}</nNFSe><cStat>100</cStat><emit><CNPJ>{EU}</CNPJ></emit><DPS><infDPS><tpAmb>1</tpAmb><dhEmi>2026-10-10T10:00:00-03:00</dhEmi><dCompet>{comp}</dCompet><prest><CNPJ>{EU}</CNPJ><regTrib><opSimpNac>{sn}</opSimpNac><regApTribSN>1</regApTribSN></regTrib></prest><serv><cServ><cTribNac>{cod}</cTribNac><xDescServ>Suporte</xDescServ></cServ></serv><valores><vServPrest><vServ>{v}</vServ></vServPrest>{desc}<trib><tribMun><tribISSQN>{trib}</tribISSQN><tpRetISSQN>{ret}</tpRetISSQN></tribMun></trib></valores></infDPS></DPS></infNFSe></NFSe>'
def ler(*xmls,extra=(),pa="2026-10"):
    with tempfile.TemporaryDirectory() as d:
        for i,x in enumerate(xmls): (Path(d)/f"{i}.xml").write_text(x,encoding="utf-8")
        r=subprocess.run([sys.executable,str(ROOT/"scripts"/"ler_notas.py"),d,"--cnpj","11.222.333/0001-81","--competencia",pa,*extra],capture_output=True,text=True)
    return r.returncode,json.loads(r.stdout)
def motivos(r,k): return " | ".join(x["motivo"] for x in r[k])

class Notas(unittest.TestCase):
    def test_revenda(self):
        c,r=ler(nfe([item(),item(2,"5405",csosn="500",cest="2106400",v="50.00"),item(3,pis="04",v="30.00")],"180.00"))
        self.assertEqual(c,0); a=r["argumentos_sugeridos"]
        self.assertEqual(a["produto"],"100.00"); self.assertEqual(a["revendas"],["30.00:monofasico","50.00:st"])
    def test_desconto_e_frete(self):
        self.assertEqual(ler(nfe([item(extra="<vFrete>5.00</vFrete><vDesc>10.00</vDesc>")],"100.00"))[1]["argumentos_sugeridos"]["produto"],"95.00")
    def test_contradicao_st(self):
        for x in (item(cfop="5405",csosn="102"),item(cfop="5102",csosn="500")):
            c,r=ler(nfe([x],"100.00")); self.assertEqual(c,1); self.assertIsNone(r["argumentos_sugeridos"]); self.assertIn("contradizem",motivos(r,"pendencias"))
    def test_substituto_nao_vira_st(self): self.assertIn("substituto",motivos(ler(nfe([item(cfop="5403",csosn="202")],"100.00"))[1],"pendencias"))
    def test_ncm_destino_total(self):
        r=ler(nfe([item(ncm="8517",cfop="6102")],"999.00"))[1]; m=motivos(r,"alertas")
        for t in ("NCM ausente","não combina","difere do total"): self.assertIn(t,m)
    def test_compra_com_st_venda_sem(self):
        compra=nfe([item(icms="<ICMS60><CST>60</CST></ICMS60>",pis="04",cfop="5405")],"100.00",n=9,emit=OUTRO,dest=EU,mes="2026-08",crt="3")
        m=motivos(ler(nfe([item()],"100.00"),compra)[1],"alertas"); self.assertIn("ICMS pago em dobro",m); self.assertIn("PIS/Cofins pago em dobro",m)
    def test_exclusoes(self):
        n=nfe([item()],"100.00")
        ev=f'<procEventoNFe xmlns="http://www.portalfiscal.inf.br/nfe"><evento><infEvento><chNFe>{"5".zfill(44)}</chNFe><tpEvento>110111</tpEvento></infEvento></evento><retEvento><infEvento><cStat>135</cStat></infEvento></retEvento></procEventoNFe>'
        c,r=ler(n,n,nfe([item()],"100.00",n=5),ev,nfe([item()],"100.00",n=6,amb="2"),nfe([item()],"100.00",n=7,mes="2026-09"),nfe([item()],"100.00",n=8,emit=OUTRO,dest="1"*14))
        self.assertEqual(c,0); self.assertEqual(r["argumentos_sugeridos"]["produto"],"100.00"); self.assertEqual(len(r["ignorados"]),5)
    def test_evento_nao_registrado(self):
        ev=f'<evento><infEvento><chNFe>{"1".zfill(44)}</chNFe><tpEvento>110111</tpEvento></infEvento></evento>'
        self.assertEqual(ler(nfe([item()],"100.00"),ev)[1]["argumentos_sugeridos"]["produto"],"100.00")
    def test_bloqueios_nfe(self):
        for kw in ({"stat":""},{"fin":"4"},{"crt":"3"},{"tp":"0"}):
            with self.subTest(kw=kw): self.assertEqual(ler(nfe([item()],"100.00",**kw))[0],1)
    def test_monofasico_2027(self): self.assertEqual(ler(nfe([item(pis="04")],"100.00",mes="2027-01"),pa="2027-01")[0],1)
    def test_nfse(self):
        self.assertIn("definir o anexo",motivos(ler(nfse())[1],"pendencias"))
        c,r=ler(nfse(),nfse(n=2,ret="2",v="500.00"),extra=["--anexo","010701=FATOR-R"])
        self.assertEqual(c,0); self.assertEqual(r["argumentos_sugeridos"]["servicos"],["1000.00:FATOR-R","500.00:FATOR-R:iss-retido"])
    def test_nfse_desconto(self):
        r=ler(nfse(desc="<vDescCondIncond><vDescIncond>100.00</vDescIncond></vDescCondIncond>"),extra=["--anexo","010701=III"])[1]
        self.assertEqual(r["argumentos_sugeridos"]["servicos"],["900.00:III"])
    def test_nfse_bloqueios(self):
        for kw in ({"sn":"1"},{"trib":"3"},{"ret":""},{"comp":"2026-09-30"}):
            with self.subTest(kw=kw): self.assertEqual(ler(nfse(**kw),extra=["--anexo","010701=III"])[0],1)
    def test_nfse_cancelada(self):
        ev=f'<evento><infEvento><pedRegEvento><infPedReg><chNFSe>{"1".zfill(50)}</chNFSe><e101101/></infPedReg></pedRegEvento></infEvento></evento>'
        self.assertEqual(len(ler(nfse(),ev)[1]["ignorados"]),1)
        self.assertEqual(ler(nfse(),ev.replace("e101101","e101103"),extra=["--anexo","010701=III"])[1]["argumentos_sugeridos"]["servicos"],["1000.00:III"])
    def test_arquivo_ruim(self):
        for x in ("<a>","<!DOCTYPE a [<!ENTITY x 'y'>]><a>&x;</a>","<CompNfse/>"):
            with self.subTest(x=x): self.assertEqual(ler(x)[0],1)
        self.assertEqual(ler()[0],1)
    def test_integra_com_motor(self):
        a=ler(nfe([item(v="5000.00")],"5000.00"),nfse(v="10000.00",ret="2"),extra=["--anexo","010701=III"])[1]["argumentos_sugeridos"]
        cmd=[sys.executable,str(ROOT/"scripts"/"calcular_das.py"),"--competencia","2026-10","--rbt12","300000","--rba","200000","--rba-anterior","300000","--regime-receita","competencia","--janela-confirmada","2025-10:2026-09","--escopo-normal-confirmado"]
        for k,v in a.items(): cmd+=["--"+k]+(v if isinstance(v,list) else [v])
        self.assertEqual(json.loads(subprocess.run(cmd,capture_output=True,text=True).stdout)["das_total"],"815.44")

# Recorte fictício no formato do arquivo oficial.
NCM={"Data_Ultima_Atualizacao_NCM":"Teste","Ato":"Teste","Nomenclaturas":[{"Codigo":c,"Descricao":d,"Data_Inicio":i,"Data_Fim":"31/12/9999"} for c,d,i in [
 ("85","Máquinas e aparelhos elétricos","01/04/2022"),("85.17","Aparelhos telefônicos; roteadores","01/04/2022"),("8517.6","- Outros aparelhos:","01/04/2022"),
 ("8517.62","-- Aparelhos para comutação e roteamento","01/04/2022"),("8517.62.5","Aparelhos para transmissão","01/04/2022"),("8517.62.59","<i>Outros</i>","01/04/2022"),
 ("85.44","Fios e cabos","01/04/2022"),("8544.42.00","-- Cabos munidos de peças de conexão","01/01/2027")]]}
class Ncm(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory(); self.p=Path(self.d.name)/"ncm.json"; self.p.write_text(json.dumps(NCM),encoding="utf-8")
    def tearDown(self): self.d.cleanup()
    def cli(self,*a):
        r=subprocess.run([sys.executable,str(ROOT/"scripts"/"ncm.py"),str(self.p),*a],capture_output=True,text=True); return r.returncode,json.loads(r.stdout)
    def test_hierarquia(self):
        r=self.cli("--codigo","8517.62.59","85176299")[1]["codigos"]
        self.assertEqual(r[0]["hierarquia"][-1],"Outros"); self.assertEqual(len(r[0]["hierarquia"]),6); self.assertEqual(r[1]["situacao"],"não consta na tabela usada")
    def test_busca(self):
        self.assertEqual(self.cli("--buscar","cabo de conexão")[1]["busca"]["candidatos"][0]["ncm"],"85444200")
        self.assertEqual(self.cli("--buscar","patch cord")[1]["busca"]["candidatos"][0]["ncm"],"85444200")
        r=self.cli("--buscar","cabo xyzzy","--posicao","85.17")[1]["busca"]; self.assertEqual(r["candidatos"],[]); self.assertIn("xyzzy",r["palavras_fora_da_tabela"])
    def test_leitor_com_tabela(self):
        c,r=ler(nfe([item(),item(2),item(3,ncm="85444200"),item(4,ncm="99999999")],"400.00"),extra=["--tabela-ncm",str(self.p)])
        ps=r["conferencia_ncm"]["produtos"]; self.assertEqual([p["situacao"] for p in ps],["vigente","fora da vigência na competência","não consta na tabela usada"])
        self.assertEqual({p["avaliacao"] for p in ps},{"pendente"}); self.assertEqual(c,0); self.assertEqual(len(r["alertas"]),2)
    def test_tabela_incluida(self):
        r=subprocess.run([sys.executable,str(ROOT/"scripts"/"ncm.py"),"--codigo","85176234","--buscar","nobreak"],capture_output=True,text=True); r=json.loads(r.stdout)
        self.assertIn("switches",r["codigos"][0]["hierarquia"][-1]); self.assertEqual(r["busca"]["candidatos"][0]["ncm"],"85044040")
        self.assertEqual(ler(nfe([item(ncm="85176234")],"100.00"))[1]["conferencia_ncm"]["produtos"][0]["situacao"],"vigente")
    def test_aviso_de_idade(self):
        sys.path.insert(0,str(ROOT/"scripts")); from ncm import Tabela; from datetime import date
        self.p.write_text(json.dumps({**NCM,"Data_Ultima_Atualizacao_NCM":"Vigente em 23/12/2026"}),encoding="utf-8"); t=Tabela(self.p)
        self.assertIsNone(t.aviso("2026-12",date(2027,1,5))); self.assertIn("anterior à competência",t.aviso("2027-01",date(2027,1,5))); self.assertIn("mais de 60 dias",t.aviso("2026-12",date(2027,3,1)))
    def test_tabela_invalida(self):
        for t in ("{}","[]","x",'{"Nomenclaturas":[]}'):
            with self.subTest(t=t): self.p.write_text(t); self.assertEqual(self.cli("--codigo","85176259")[0],2)

if __name__=="__main__": unittest.main()
