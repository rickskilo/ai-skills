# Calculadora DAS do Simples Nacional 2.5.0

**23/12/2026 · autoria da revisão: ChatGPT · desenvolvimento original: DeepSeek**
**Estado: candidato à revisão independente; não homologado para fins fiscais.** Esta versão pública é limitada a comércio de revenda, comissão de intermediação e serviços dos Anexos III, IV e V, com ISS retido, ICMS-ST e, em 2026, monofásico.

## Instalação e portabilidade
Descompacte preservando a pasta simples-nacional-calculator. Python 3.10+ instalado, sem pacotes adicionais. Claude Code: copie-a para ~/.claude/skills/ (somente depois da revisão). Codex e outros agentes com suporte a Agent Skills: importe a pasta conforme a documentação da versão instalada; agentes sem suporte podem ler SKILL.md e executar o script localmente. Não foi instalada nem testada em cada produto. No Windows substitua python3 por py -3 ou python. Não há conexão com Receita, bancos, OAuth ou APIs.

## Executar
Na raiz da pasta:
```bash
python3 -m unittest discover -s tests -v
python3 scripts/calcular_das.py --help
```
O exemplo no SKILL.md é fictício. A lista de opções mudou deliberadamente: não é compatível com a CLI 1.x. Todos os valores monetários devem usar ponto decimal, sem milhares e até duas casas. Não passe dados reais em um terminal compartilhado. A competência e a janela são obrigatórias; RBA e três bases são obrigatórias para evitar omissões silenciosas.

| Campo | Conteúdo |
|---|---|
| competencia | mês do PA (2026 ou 2027) |
| rbt12 | receita bruta ao longo da janela legal, não apenas de uma categoria |
| folha12 | folha conforme definição fiscal, na mesma janela, necessária para Fator R |
| rba / rba-anterior | acumulado auferido de janeiro até PA e total do ano anterior |
| comissao / servico / produto | bases ordinárias tributáveis do PA, segundo regime de receita |
| servico-anexo | III, IV ou FATOR-R; exige decisão externa |
| servicos | itens VALOR:ANEXO[:iss-retido], um por enquadramento; somam-se a comissao e servico |
| revendas | itens VALOR:st, VALOR:monofasico ou VALOR:st:monofasico; não repetir em produto |
| regime-receita | caixa ou competencia em 2026; só competencia em 2027 |
| janela-confirmada | início:fim da janela RBT12/FS12 |
| escopo-normal-confirmado | declaração explícita das condições do SKILL.md |
| transicao-caixa-confirmada | dezembro/2026: confirmação de inclusão de recebíveis não tributados |
| hibrido | simulação de opção regular em 2027 |
| base-cbs/base-ibs/credito-cbs/credito-ibs | quatro valores expressos, validados ou hipóteses assumidas; todos opcionais em conjunto |

### Exemplo 2027 puro
```bash
python3 scripts/calcular_das.py --competencia 2027-01 --rbt12 300000 --rba 30000 --rba-anterior 300000 --comissao 10000 --servico 15000 --produto 5000 --folha12 90000 --servico-anexo III --regime-receita competencia --janela-confirmada 2025-12:2026-11 --escopo-normal-confirmado
```
Acrescentar --hibrido para DAS residual estimado usando a repartição legal, ou --hibrido --base-cbs 30000 --base-ibs 30000 --credito-cbs 0 --credito-ibs 0 para uma simulação fictícia regular sem créditos. As bases não são derivadas automaticamente da receita do Simples; os créditos devem ser verificados pela contabilidade. As alíquotas padrão regulares de 2027 são 10,4% CBS e 0,1% IBS, não equivalem à carga efetiva de todas as operações.

## Verificar CNAE impeditivo ou ambíguo
```bash
python3 scripts/cnae.py 6204-0/00 9511-8/00 4751-2/01
```
Informe todos os CNAEs do CNPJ. O script consulta os 101 códigos impeditivos (Anexo VI) e os 22 ambíguos (Anexo VII) da Resolução CGSN 140/2018. Não define o anexo de tributação nem verifica outros impedimentos.

## Ler notas fiscais em XML
```bash
python3 scripts/ler_notas.py pasta-com-xml --cnpj 11222333000181 --competencia 2026-10 --anexo 010701=FATOR-R
```
Lê NF-e, NFC-e e NFS-e do padrão nacional, sem internet. Soma as receitas por tratamento e aponta contradição entre CFOP e CSOSN, NCM incompleto, CFOP que não combina com o destino, falta de CEST na ST, ISS retido, notas canceladas, repetidas ou fora do mês. Com as notas de compra, avisa quando um NCM entrou com ST ou monofásico e saiu tributado. Havendo pendência, não sugere os argumentos do motor.

### Conferir se o NCM combina com o produto
A tabela oficial de 23/12/2026 (Resolução Gecex 948/2026) já vem na pasta. O leitor informa se o código existe, se vale na competência e o que ele descreve, do capítulo ao item. O assistente compara com o produto e responde combina, duvidoso ou não combina. Para procurar alternativas:
```bash
python3 scripts/ncm.py --buscar "aparelhos para roteamento"
```
A tabela muda ao longo do ano e só traz códigos vigentes na data em que foi baixada. O script avisa quando ela tem mais de 60 dias ou é anterior à competência. Para atualizar, baixe o JSON em https://portalunico.siscomex.gov.br/classif/api/publico/nomenclatura/download/json e use `--tabela-ncm ARQUIVO`. O script não faz a comparação sozinho: ela é uma opinião do assistente, sujeita a erro, e não substitui a classificação por profissional ou consulta à Receita.

### Limites do leitor
Não decide se o NCM é o correto, não consulta regra de ST estadual nem a situação da nota na SEFAZ, e não lê PDF nem NFS-e de layout municipal. Os testes usam XML fictício; falta validar com notas reais de emissores diferentes.

## Comparar com o PGDAS-D
Copie examples/modelo-comparacao.json para casos-reais.json, preencha os argumentos e o total oficial (sem multa e juros) de pelo menos três competências distintas e execute:
```bash
python3 scripts/comparar_pgdas.py casos-reais.json
```
A tolerância padrão é de R$ 0,05 por competência. O resultado pode ser conferem, divergem ou insuficiente. O .gitignore desta pasta ignora arquivos casos-reais*; não publique dados fiscais.

## Limites deliberados
Motor de escopo reduzido: empresas maduras; comércio/serviço no mercado interno; RBT12, RBA de ambos os anos até 3,6 mi. A sexta faixa consta na configuração para auditoria e testes da fórmula, mas não é habilitada pela CLI. Isso evita sugerir DAS sem conhecer o momento de efeitos do excesso e o recolhimento separado de IBS/ICMS/ISS. Não calcula Anexo II, exportações, benefícios, contratos públicos, cessão de mão de obra, retenções além do ISS, valor do ISS retido, monofásico em 2027, compensações, ajustes de NF, juros/multas, mínimo de arrecadação/transportes de saldo, CPP externa, tributos fora do DAS, créditos reais, split payment ou escrituração. Não efetua apuração por documentos nem verifica se os dados são verdadeiros. A opção de escopo é uma atestação do usuário, jamais homologação.

A partilha CBS/IBS de 2027 é calculada para o DAS ordinário inclusive teto ISS nos anexos III/IV; os demais tributos não são detalhados. Valores em centavos arredondados por linha (ROUND_HALF_UP), total soma as linhas; conferir diferenças de centavos com a metodologia oficial. O cálculo não reproduz todo o PGDAS-D/PGDAS-RTC. Não extrapole as tabelas para exercícios posteriores.

## Arquivos
- SKILL.md: instruções universais de operação.
- references/homologacao.md: checklist de validação profissional.
- config/: dados por exercício.
- scripts/: motor Python, leitor de notas e comparador com o PGDAS-D.
- tests/: testes unitários e CLI.
- references/: fontes e regras.
- examples/: saídas fictícias reais do motor.

Licença MIT (ver LICENSE); não inserir dados reais de clientes ou empresas no repositório. Exemplos integralmente fictícios.
