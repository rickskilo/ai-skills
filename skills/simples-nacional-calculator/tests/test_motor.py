import json
import subprocess
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from calcular_das import faixa, janela, linha, fator_r, Bloqueio, tabela
CLI=ROOT/"scripts"/"calcular_das.py"

def run(year=2026, **kw):
    args={"competencia":f"{year}-01","rbt12":"300000","rba":"30000","rba-anterior":"300000","comissao":"10000","servico":"15000","produto":"5000","folha12":"90000","servico-anexo":"III","regime-receita":"competencia","janela-confirmada":"2025-01:2025-12" if year==2026 else "2025-12:2026-11","escopo-normal-confirmado":True}
    args.update({k.replace("_","-"):v for k,v in kw.items()})
    cmd=[sys.executable,str(CLI)]
    for k,v in args.items():
        if v is None or v is False: continue
        cmd.append("--"+k)
        if v is not True: cmd.append(str(v))
    r=subprocess.run(cmd,capture_output=True,text=True,check=False)
    return r.returncode,json.loads(r.stdout)

class Motor(unittest.TestCase):
    def test_base(self):
        code,r=run()
        self.assertEqual(code,0);self.assertEqual(r["das_total"],"2286.00")
        self.assertEqual(r["receitas"]["produto"]["das"],"266.00")
        self.assertEqual(r["fator_r_pct"],"30.000000")
    def test_baixo(self):
        self.assertEqual(run(folha12="60000")[1]["das_total"],"3128.00")
    def test_limite_fator_r(self):
        for folha,anexo in [("83970","V"),("84000","III"),("84030","III")]:
            with self.subTest(folha=folha): self.assertEqual(run(folha12=folha)[1]["receitas"]["comissao"]["anexo"],anexo)
    def test_zero_folha(self): self.assertEqual(fator_r(D(0),D(300000)),D(".01"))
    def test_folha_ausente(self): self.assertEqual(run(folha12=None)[0],2)
    def test_puro_2027(self):
        code,r=run(2027);self.assertEqual(code,0);self.assertEqual(r["das_total"],"2286.00")
        self.assertEqual(r["receitas"]["comissao"]["cbs_dentro_das"],"136.63")
    def test_hibrido(self):
        code,r=run(2027,hibrido=True,base_cbs="30000",base_ibs="30000",credito_cbs="0",credito_ibs="0")
        self.assertEqual(code,0);self.assertEqual(r["das_total"],"1899.35")
        self.assertEqual(r["estimativa_regime_regular"]["das_mais_cbs_ibs_estimados"],"5049.35")
    def test_creditos(self):
        _,r=run(2027,hibrido=True,base_cbs="30000",base_ibs="30000",credito_cbs="4000",credito_ibs="50")
        e=r["estimativa_regime_regular"]; self.assertEqual(e["cbs_a_pagar_estimada"],"0.00");self.assertEqual(e["saldo_credor_cbs_estimado"],"880.00")
        self.assertEqual(e["ibs_a_pagar_estimado"],"0.00")
    def test_hibrido_sem_bases(self):
        self.assertIsNone(run(2027,hibrido=True)[1]["estimativa_regime_regular"])
    def test_hibrido_incompleto(self): self.assertEqual(run(2027,hibrido=True,base_cbs="1")[0],2)
    def test_hibrido_2026(self): self.assertEqual(run(hibrido=True)[0],2)
    def test_cessao(self): self.assertEqual(run(cessao_mao_obra=True)[0],2)
    def test_construcao(self):
        _,r=run(servico_anexo="IV");self.assertEqual(r["receitas"]["servico"]["das"],"945.00");self.assertTrue(any("CPP" in a for a in r["avisos"]))
    def test_anexo_servico_ausente(self): self.assertEqual(run(servico_anexo=None)[0],2)
    def test_servico_fator_r(self): self.assertEqual(run(servico_anexo="FATOR-R",folha12="60000")[1]["receitas"]["servico"]["anexo"],"V")
    def test_valores_invalidos(self):
        for v in ["0","-1","NaN","Infinity","1.001","1e5","4800001"]:
            with self.subTest(v=v):
                code,r=run(rbt12=v);self.assertEqual(code,2);self.assertIsNone(r["das_total"])
    def test_receita_invalida(self): self.assertEqual(run(comissao="-1")[0],2)
    def test_rba_sublimite(self): self.assertEqual(run(rba_anterior="3600000.01")[0],2)
    def test_rbt_sublimite(self): self.assertEqual(run(rbt12="3600000.01")[0],2)
    def test_rba_incoerente(self): self.assertEqual(run(rba="29999.99")[0],2)
    def test_sem_confirmacao(self): self.assertEqual(run(escopo_normal_confirmado=False)[0],2)
    def test_janela(self):
        self.assertEqual(janela("2026-01"),("2025-01","2025-12"))
        self.assertEqual(janela("2027-01"),("2025-12","2026-11"))
        self.assertEqual(janela("2027-07"),("2026-06","2027-05"))
        self.assertEqual(run(2027,janela_confirmada="2026-01:2026-12")[0],2)
    def test_caixa_2027(self): self.assertEqual(run(2027,regime_receita="caixa")[0],2)
    def test_transicao_caixa(self):
        params=dict(competencia="2026-12",regime_receita="caixa",janela_confirmada="2025-12:2026-11")
        self.assertEqual(run(**params)[0],2)
        self.assertEqual(run(**params,transicao_caixa_confirmada=True)[0],0)
    def test_sem_receita(self):
        self.assertEqual(run(comissao="0",servico="0",produto="0",folha12=None)[1]["das_total"],"0.00")
    def test_todas_faixas(self):
        lim=[180000,360000,720000,1800000,3600000,4800000]
        expected={"I":([4,7.3,9.5,10.7,14.3,19],[0,5940,13860,22500,87300,378000]),"III":([6,11.2,13.5,16,21,33],[0,9360,17640,35640,125640,648000]),"IV":([4.5,9,10.2,14,22,33],[0,8100,12420,39780,183780,828000]),"V":([15.5,18,19.5,20.5,23,30.5],[0,4500,9900,17100,62100,540000])}
        for y in [2026,2027]:
            for a,(rates,deds) in expected.items():
                for i,l in enumerate(lim):
                    with self.subTest(ano=y,anexo=a,faixa=i+1):
                        f,r,e=faixa(y,a,D(l)); self.assertEqual(f,i+1)
                        n=D(str(rates[i]))-(D(".1") if y==2027 and i==5 else D(0))
                        self.assertEqual(D(r["nominal_pct"]),n);self.assertEqual(D(r["deducao"]),D(deds[i]))
                        self.assertEqual(e,n/100-D(deds[i])/D(l) if l in [180000,360000,720000] else (D(l)*n/100-D(deds[i]))/D(l))
                        if i<5: self.assertEqual(faixa(y,a,D(l)+D(".01"))[0],i+2)
    def test_teto_iss(self):
        l,_=linha(2027,"III",D("3600000"),D("10000"),True)
        self.assertEqual(l["cbs_excluida_das"],"290.23")
    def test_partilha_III_alteracao_227(self):
        self.assertEqual(tabela(2027)["III"][2]["cbs_partilha_pct"],"16.41")

if __name__=="__main__": unittest.main()
