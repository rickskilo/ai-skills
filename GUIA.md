# Sincronizador de skills • 1.0
Codex · 22/12/2026 · Python 3.10+ no Windows ou Linux. Sem dependências externas.

Extraia todo o ZIP. Abra o terminal na pasta com skills_sync.py. No Windows, use py -3 no lugar de python3. Primeiro consulte o catálogo. Substitua o caminho pelo diretório do seu projeto.

```sh
python3 skills_sync.py
python3 skills_sync.py --project "./meu-projeto" --target codex claude --skill spec-writer --report previa.txt
python3 skills_sync.py --project "./meu-projeto" --target codex claude --skill spec-writer --apply
```

Sem --skill, seleciona todas as skills exclusivamente Markdown. As skills simples-nacional-calculator e segmentador-crm são instaladas à mão. A simples-nacional-calculator exige scripts, tabelas e referências: baixe e copie a pasta completa manualmente (veja [README](skills/simples-nacional-calculator/README.md)); o sincronizador não instala essa skill. O modo local lê o pacote. Para verificar atualizações da main pública, acrescente --github. A consulta usa a API pública e baixa apenas SKILL.md em um único commit por execução. Confira o commit e o conteúdo no GitHub antes de aplicar. Para atualizar, repita a seleção com --github --apply. A main pode mudar entre as consultas. Para fixar uma versão, baixe seu ZIP e use o modo local.

## Destinos
- codex e antigravity compartilham .agents/skills no projeto.
- claude usa .claude/skills, copilot usa .github/skills e qwen usa .qwen/skills. Evite duplicar se um cliente já lê .agents/skills.
- hermes usa ~/.hermes/skills no perfil padrão do usuário, fora do projeto.
- aider grava em ai-context/skills. No Aider use /read ai-context/skills/spec-writer/SKILL.md para ler o exemplo.
- A detecção de executáveis no PATH é indicativa. Não comprova plugin, login ou carregamento. Cursor e Gemini são apenas detectados. Reinicie o cliente e confirme a descoberta pelo nome.

## Desfazer
```sh
python3 skills_sync.py --project "./meu-projeto" --target codex claude --skill spec-writer --undo --apply
```

Restaura uma revisão ou remove o SKILL.md da instalação inicial. Arquivos externos e alterações locais são preservados. O histórico fica em .ai-skills-history ao lado da pasta skills. Mantenha-o local e fora do Git. Não execute duas sincronizações simultâneas. A gravação é por arquivo. Se houver interrupção, confira cada destino. O relatório opcional exige nome novo e pode conter caminhos pessoais. Não compartilhe sem revisar. O programa não instala aplicativos, não executa o Markdown e não configura acesso a serviços.
