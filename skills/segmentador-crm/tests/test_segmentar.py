import csv,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"scripts"))
from segmentar import Padrao
P=Padrao()
def cli(*a):
    r=subprocess.run([sys.executable,str(ROOT/"scripts"/"segmentar.py"),*map(str,a)],capture_output=True,text=True); return r.returncode,json.loads(r.stdout)
class Segmentos(unittest.TestCase):
    def test_dados(self):
        self.assertEqual((len(P.seg),len(P.macro),len(P.sub)),(214,18,1332))
        for x in P.sub.values(): self.assertTrue(set(x["segmentos"])<=set(P.seg)); self.assertIn(x["tipo"],("unica","possivel","generica")); self.assertTrue(x["tipo"]!="unica" or len(x["segmentos"])==1)
    def test_unica(self): self.assertEqual(P.classificar("0111-3/01")["segmento"],"producao_agricola")
    def test_zero_perdido(self):
        r=P.classificar("111301"); self.assertEqual(r["status"],"definido"); self.assertIn("zero",r["aviso"])
    def test_possivel_nunca_define(self):
        r=P.classificar("9313-1/00","estúdio de pilates"); self.assertEqual(r["status"],"revisar"); self.assertIsNone(r["segmento"]); self.assertIn("pilates",r["candidatos"][0])
    def test_todas_respeitam_o_tipo(self):
        for c,x in P.sub.items(): self.assertEqual(P.classificar(c)["status"],{"unica":"definido","possivel":"revisar","generica":"sem_sugestao"}[x["tipo"]])
    def test_invalido(self):
        self.assertEqual(P.classificar("")["status"],"sem_sugestao"); self.assertEqual(P.classificar("abc","dentista")["candidatos"][0],"odontologia")
        self.assertEqual(P.classificar("0199999")["macro_setor"],"Agronegócio e florestal")
    def test_planilha(self):
        with tempfile.TemporaryDirectory() as d:
            e,s=Path(d)/"e.csv",Path(d)/"s.csv"; e.write_bytes("Nome;CNAE;Obs\nJoão;0111301;\nZé;9313100;academia de musculação\n".encode("cp1252"))
            c,r=cli("planilha",e,s,"--coluna-cnae","CNAE","--coluna-descricao","Obs"); self.assertEqual((c,r["empresas"],r["definido"],r["revisar"]),(0,2,1,1))
            l=list(csv.DictReader(s.read_text(encoding="utf-8-sig").splitlines(),delimiter=";")); self.assertEqual(l[0]["Nome"],"João"); self.assertEqual(l[1]["segmento"],""); self.assertTrue(l[1]["segmento_candidatos"])
            self.assertEqual(cli("planilha",e,s,"--coluna-cnae","CNAE")[0],2); self.assertEqual(cli("planilha",e,Path(d)/"x.csv","--coluna-cnae","X")[0],2)
    def test_listas(self):
        cit="Padrão de Segmentos 2.1, Paulo Milreu, CC BY 4.0, padroesbrasil.org"; self.assertEqual(P.citacao,cit)
        with tempfile.TemporaryDirectory() as d:
            def gera(f):
                s=Path(d)/f; c,r=cli("lista",s,"--formato",f); self.assertEqual((c,r["segmentos"],r["fonte"]),(0,214,cit)); return s.read_text(encoding="utf-8-sig")
            l=list(csv.DictReader(gera("planilha").splitlines(),delimiter=";")); self.assertEqual((len(l),l[0]["fonte"]),(214,cit))
            o=gera("opcoes").splitlines(); self.assertEqual((len(o),len(set(o))),(214,214))
            j=json.loads(gera("json")); self.assertEqual((len(j["segmentos"]),j["fonte"]),(214,cit))
            l=list(csv.DictReader(gera("odoo").splitlines())); self.assertEqual((len({x["id"] for x in l}),set(l[0])),(214,{"id","name","full_name"}))
if __name__=="__main__": unittest.main()
