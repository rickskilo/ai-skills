# Histórico de versões
## 2.5.0 — 23/12/2026 — Claude
- Verificação de CNAE impeditivo e ambíguo (scripts/cnae.py), com os Anexos VI e VII da Resolução CGSN 140/2018.
## 2.4.0 — 23/12/2026 — Claude
- Tabela NCM oficial de 23/12/2026 incluída, com aviso quando estiver antiga ou anterior à competência.
## 2.3.0 — 23/12/2026 — Claude
- Conferência do NCM contra a tabela oficial (--tabela-ncm), busca por descrição (scripts/ncm.py) e roteiro para o assistente comparar código e produto. Leitura e busca conferidas com a tabela oficial de 23/12/2026 (Res. Gecex 948/2026); notas fictícias.
## 2.2.0 — 23/12/2026 — Claude
- Leitor de XML (scripts/ler_notas.py): NF-e, NFC-e e NFS-e nacional, com conferência de CFOP, NCM, CSOSN, ST, monofásico e ISS retido.
- Instruções para arquivos arrastados no chat. Testado somente com XML fictício.
## 2.1.0 — 23/12/2026 — Claude
- Vários serviços com enquadramentos diferentes na mesma execução (--servicos), com ISS retido por item.
- Revenda com ICMS-ST e, em 2026, PIS/Cofins monofásicos (--revendas).
- Partilha de ISS, ICMS e PIS/Cofins nas tabelas; ISS retido não usa o teto de 5% na quinta faixa.
- Comparador com o PGDAS-D (scripts/comparar_pgdas.py), que exige três competências distintas.
- Compatível com os argumentos da 2.0.0. Não homologado.
## 2.0.0 — 23/12/2026 — ChatGPT
- Adaptada uma implementação inicial gerada com DeepSeek. A edição pública contém somente código e documentação genéricos. Revisão independente das tabelas e regras dos quatro anexos.
- Decimal, códigos de retorno, JSON bloqueado com total nulo, validação de entradas e competência; janela defasada em 2027.
- Fator R com regra de folha zero e ausência bloqueada; anexo de serviço explícito; bloqueios de escopo, sublimite e cessão.
- Configuração anual e partilha 2027 por faixa, com limite ISS; CBS/IBS regulares separados do DAS, bases/créditos explícitos.
- Fechamento do caixa em dezembro/2026 e documentação dos prazos excepcionais.
- Testes de CLI, limites e tabelas; pacote portátil, relatório, instruções de revisão e homologação.
- Breaking change: parâmetros antigos não aceitos automaticamente. Não homologado.
## Original — DeepSeek — versão 1.x (denominação retrospectiva)
Cálculo determinístico float, quatro tabelas únicas, aproximação de repartição híbrida, alertas simples. O material inicial privado não integra esta edição.
