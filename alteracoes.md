# Alterações e Backlog de Futuras Atualizações

## Concluído (v1.2.2)
- [x] Interface de múltiplos cliques (`PointsPanel`): corrigido problema de pontos ocultos com barra de rolagem.

---

## Backlog — Futuras Atualizações (Motor de Automação & Macros)

Recursos mapeados para evolução futura do motor de automação (após conclusão das Fases 1–4):

1. **Fluxo Unificado (Sequência Mista)**
   - Permitir combinar diferentes ações em uma única lista de passos: clique em `(x, y)`, espera fixa/aleatória, tecla/combinação, digitação de texto, scroll do mouse e arrastar (*drag & drop*).
2. **Gravador de Macros (*Macro Recorder*)**
   - Gravar ações reais de mouse e teclado em tempo real e gerar automaticamente uma lista de passos editável com os intervalos capturados.
3. **Condições de Parada (Limites)**
   - Parar a automação automaticamente após `N` cliques/ciclos, após `X` tempo decorrido (timer), ou em um horário agendado.
4. **Múltiplas Tarefas Paralelas**
   - Suporte a executar duas ou mais rotinas independentes simultaneamente (ex: clicar no ponto A a cada 2s enquanto pressiona uma tecla a cada 5s).
