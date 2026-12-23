import json,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*c):
    r=subprocess.run([sys.executable,str(ROOT/"scripts"/"cnae.py"),*c],capture_output=True,text=True); return r.returncode,json.loads(r.stdout)
class Cnae(unittest.TestCase):
    def test_livre(self):
        c,r=run("6204-0/00","6204000"); self.assertEqual(c,0); self.assertEqual(len(r["cnaes"]),1); self.assertEqual(r["resultado"],"sem_impedimento_por_cnae")
    def test_um_impeditivo_basta(self):
        c,r=run("6204-0/00","6810-2/02"); self.assertEqual(c,1); self.assertEqual(r["resultado"],"impeditivo")
    def test_ambiguo_e_inexistente(self):
        self.assertEqual(run("8299-7/99")[1]["cnaes"][0]["situacao"],"ambiguo")
        for x in ("0000000","62040","abc"): self.assertEqual(run(x)[1]["resultado"],"conferir")
    def test_tabela(self):
        d=json.loads((ROOT/"config"/"cnae-simples.json").read_text(encoding="utf-8")); a,b=set(d["impeditivos"]),set(d["ambiguos"])
        self.assertEqual((len(a),len(b),a&b),(101,22,set())); self.assertTrue(a|b<=set(d["subclasses"]))
if __name__=="__main__": unittest.main()
