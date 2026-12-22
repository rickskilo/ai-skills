---
name: code-reviewer
description: Revisar mudanças de código contra um escopo e seus testes. Use quando o usuário pedir esse trabalho.
---
# Revisão de alterações

Biblioteca ai-skills · elaboração Codex · 22/12/2026 · v1.0

1. Identifique revisão base, diff e critérios de aceite. Leia os consumidores das funções alteradas. Registre limitações se faltar acesso.

2. Verifique regressões, isolamento de clientes, validação, registros sensíveis, concorrência e tratamento de falhas. Reproduza só com dados fictícios em ambiente isolado.

3. Ordene achados por impacto com arquivo, linha, evidência, correção mínima e teste de regressão. Separe hipótese e falha reproduzida. Se nenhum achado, informe cobertura e risco residual. Não aprove PR.

Identifique projeto, data, autor e versão em entregáveis. Não misture dados de clientes.
