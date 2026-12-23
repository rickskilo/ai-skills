---
name: simples-nacional-calculator
description: Calcular e simular DAS do Simples Nacional de empresas com receitas ordinárias no mercado interno para 2026 e 2027, segregando comissão, serviços e revenda, Fator R e CBS/IBS; usar para conferência tributária e planejamento, nunca para apuração oficial sem homologação.
---

# Calculadora DAS do Simples Nacional — v2.0.0

## Restrições indispensáveis
- Ler [references/legislacao.md](references/legislacao.md), [references/homologacao.md](references/homologacao.md) e [README.md](README.md).
- Nunca inventar parâmetros, enquadramentos, opção fiscal, créditos ou resultados. Executar o script com Python 3.10+; não calcular manualmente nem interpretar falha como DAS zero.
- Tratar legislação oficial como fonte normativa, e o script como implementação aritmética. Conferir vigência antes de usar. Se estiver desatualizado, interromper e solicitar revisão.
- Nunca emitir, transmitir ou pagar DAS, declarar tributos, alterar opções ou acessar dados fiscais sem autorização específica. Não solicitar senhas, certificados ou chaves.
- Mesmo com testes aprovados, informar **não homologado pela contadora**. Não apresentar estimativa como obrigação a pagar.

## Coleta e triagem
1. Perguntar competência AAAA-MM e regime de receita; confirmar opção pelo Simples e, em 2027, se a opção regular CBS/IBS está efetivamente vigente ou se a intenção é simular.
2. Solicitar RBT12 e, para atividades sujeitas ao Fator R, FS12, ambos da empresa inteira e da janela correta. Em 2026 são os 12 meses anteriores ao PA; em 2027 são os 12 meses anteriores ao mês imediatamente anterior ao PA. Exemplo jan/2027: dez/2025 a nov/2026.
3. Solicitar RBA do ano anterior e do ano corrente inclusive PA, por competência, e base tributável mensal de cada receita (informar zero explicitamente quando não houver). RBT12 e RBA não são a mesma grandeza.
4. Confirmar com a contadora a natureza da comissão por conta alheia, que a receita de produto é revenda, e o anexo dos serviços; não inferir a partir da palavra “técnico”. Serviços de instalação/manutenção em geral podem estar no III; obra pode estar no IV; consultoria/engenharia intelectual pode depender do Fator R. Não confundir atuação nas dependências do cliente com cessão de mão de obra. Se houver serviços de enquadramentos simultâneos diferentes, bloquear: o motor aceita apenas um enquadramento de serviço por execução, e não admite dividir apurações sem reconciliar bases.
5. Confirmar: empresa estabelecida há pelo menos 14 meses completos; mercado interno; RBT12 positivo; RBA anterior, RBA corrente e RBT12 até R$ 3,6 milhões; não há exportação, operações com órgãos públicos, receitas omitidas, retenções, substituição tributária, monofásico, imunidades, isenções, reduções, devoluções, cancelamentos, outras segregações, impedimentos, cessão/locação ou outros regimes especiais. Confirmar também que as três categorias cobrem todas as receitas tributáveis do PA. Caso qualquer condição seja desconhecida ou não atendida, não usar o cálculo como apuração. Consultar a contadora.
6. Para dezembro/2026 no caixa, incluir saldos ainda não recebidos das operações até 31/12 na categoria correta e confirmar que não serão tributados novamente em 2027. Em 2027, usar competência; as bases do Simples não incluem IBS/CBS recolhidos pelo regime regular. Não assumir que receita bruta seja idêntica à base de IBS/CBS.
7. Só então usar --escopo-normal-confirmado e --janela-confirmada. São declarações de dados, não aprovação fiscal. Nunca ativar automaticamente para contornar bloqueios.

## Executar
Exemplo fictício, 2026:
```bash
python3 scripts/calcular_das.py --competencia 2026-01 --rbt12 300000 --rba 30000 --rba-anterior 300000 --comissao 10000 --servico 15000 --produto 5000 --folha12 90000 --servico-anexo III --regime-receita competencia --janela-confirmada 2025-01:2025-12 --escopo-normal-confirmado
```
No Windows, usar python ou py -3 no lugar de python3, sem depender do Bash. Executar a partir da pasta da skill ou fornecer caminho absoluto ao script.

Para 2027 usar competência, janela revisada e, se necessário, --hibrido. Bases CBS/IBS e créditos respectivos precisam ser explicitamente fornecidos para a estimativa regular: --base-cbs, --base-ibs, --credito-cbs, --credito-ibs. Sem eles o resultado combinado permanece nulo. Não presumir crédito zero. Ler README para os limites.

## Interpretar
- status bloqueado / saída 2: apresentar motivo e pedir correção/contador. Não inventar total.
- calculo_condicionado: informar bases, janela, fator, anexo, faixa, alíquota nominal e efetiva, DAS por receita e total; explicitar as premissas e ressalvas.
- estimativa_hibrida: separar DAS residual e estimativas CBS/IBS fora do DAS. Saldo credor simulado não é crédito homologado. Não declarar vantagem econômica a partir da alíquota isolada.
- Mostrar os avisos e a versão do motor. Registrar o PA e os parâmetros fornecidos. Valores JSON são strings decimais para evitar perda de precisão.
- Não enviar documentos da empresa a terceiros sem autorização; compartilhar com outras IAs apenas materiais anonimizados quando necessário.
