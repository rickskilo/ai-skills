# AI Skills

Dez skills em português para análise de projetos, desenvolvimento orientado por especificações, revisão de textos, simulações tributárias e segmentação de CRM. Versão 1.2 • 23/12/2026.

Leia o SKILL.md adequado como contexto ou importe a pasta individual em um cliente compatível. As rotinas Markdown não exigem scripts ou credenciais; a calculadora e o segmentador exigem Python 3.10+ e a pasta completa.

- [google-drive-documentation](skills/google-drive-documentation/SKILL.md) — Organizar entregas, verificar versões e devolver links. A gravação requer uma conexão autorizada ao Drive.
- [test-engineer](skills/test-engineer/SKILL.md) — Planejar e executar testes de requisitos de software
- [code-reviewer](skills/code-reviewer/SKILL.md) — Revisar mudanças de código contra um escopo e seus testes
- [knowledge-curator](skills/knowledge-curator/SKILL.md) — Preparar registros de projetos para consulta compartilhada e RAG
- [freelance-analyzer](skills/freelance-analyzer/SKILL.md) — Avaliar pedidos do 99Freelas antes de propor preço e prazo
- [requirements-engineer](skills/requirements-engineer/SKILL.md) — Converter briefing de cliente em requisitos verificáveis
- [spec-writer](skills/spec-writer/SKILL.md) — Escrever especificação de implementação a partir de requisitos
- [humanizador-ptbr](skills/humanizador-ptbr/SKILL.md) — Revisar textos em português do Brasil para tirar vícios de IA. Adaptado de [blader/humanizer](https://github.com/blader/humanizer), de Siqi Chen, sob [licença MIT](skills/humanizador-ptbr/LICENSE)
- [simples-nacional-calculator](skills/simples-nacional-calculator/SKILL.md) — Calcular e simular DAS do Simples Nacional (2026–2027) com vários serviços, ISS retido, ICMS-ST, Fator R e CBS/IBS, e conferir CFOP, NCM e CSOSN em XML de notas. Python 3.10+, [instalação manual da pasta completa](skills/simples-nacional-calculator/README.md); não homologada para uso fiscal. [MIT](skills/simples-nacional-calculator/LICENSE).
- [segmentador-crm](skills/segmentador-crm/SKILL.md) — Classificar empresas por segmento de mercado e gerar a lista para qualquer CRM. Python 3.10+, instalação manual da pasta completa. Código [MIT](skills/segmentador-crm/LICENSE); dados: [Padrão de Segmentos 2.1, Paulo Milreu, CC BY 4.0, padroesbrasil.org](skills/segmentador-crm/dados/LICENCA-DADOS.md).

## Sincronizador para Windows e Linux

[Guia de instalação, prévia e reversão](GUIA.md) • [Baixar repositório](https://github.com/rickskilo/ai-skills/archive/refs/heads/main.zip)

Com Python 3.10 ou posterior, extraia a pasta e execute `python3 skills_sync.py` ou `py -3 skills_sync.py` para listar o catálogo local. O modo de prévia não altera as skills. A consulta ao GitHub é opcional. Revise o conteúdo antes de instalar.

## Licença

Este repositório usa a [licença MIT](LICENSE). A skill humanizador-ptbr é uma adaptação de [blader/humanizer](https://github.com/blader/humanizer), de Siqi Chen, e tem [arquivo de licença próprio](skills/humanizador-ptbr/LICENSE), com os dois créditos. Os dados da skill segmentador-crm são de Paulo Milreu, sob CC BY 4.0.
