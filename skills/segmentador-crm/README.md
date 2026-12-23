# Segmentador para CRM 1.1.0

> **Padrão de Segmentos 2.1, Paulo Milreu, CC BY 4.0, padroesbrasil.org**

Classifica empresas por mercado, com uma lista fixa no lugar do texto livre. Python 3.10+, sem pacotes adicionais nem internet.

- **Uma empresa:** CNAE e descrição, com candidatos e critérios.
- **Planilha CSV:** acrescenta segmento, macro-setor, status, candidatos e avisos.
- **Qualquer CRM:** gera os 214 segmentos em planilha, lista de opções, JSON ou formato do Odoo.

Das 1.332 subclasses, 1.027 levam a um segmento único, 273 pedem revisão e 32 são genéricas demais. Por isso parte da base sempre exige uma pessoa. Os comandos estão em [SKILL.md](SKILL.md).

```bash
python3 -m unittest discover -s tests
```

## Usar no seu CRM
1. Gere a lista: `python3 scripts/segmentar.py lista segmentos.csv` (ou `--formato opcoes`, `json` ou `odoo`).
2. Crie no CRM um campo de seleção única chamado Segmento com essas opções.
3. Exporte os clientes em CSV, com a CNAE principal, e classifique: `python3 scripts/segmentar.py planilha clientes.csv classificados.csv --coluna-cnae CNAE`.
4. Revise as linhas com status "revisar" e importe de volta. Teste antes com poucos registros.

## Limites
A forma de importar varia em cada CRM; confira a documentação do seu. O arquivo para o Odoo segue os campos de `res.partner.industry`, mas ainda não foi importado em uma base real. A busca por descrição compara palavras e serve de pista, não de decisão. A skill não consulta CNPJ.

## Créditos e licença
Dados: Padrão de Segmentos 2.1, Paulo Milreu, CC BY 4.0, [padroesbrasil.org](https://padroesbrasil.org), sem alterações. Ver [LICENCA-DADOS.md](dados/LICENCA-DADOS.md). Código e instruções: [MIT](LICENSE). Skill independente, sem vínculo com o autor do padrão.
