# Alterações e Backlog de Futuras Atualizações

## Concluído (v1.3.0 — Fase 2: Humanização & Anti-Detecção)
- [x] Dispersão de coordenadas (Jitter gaussiano configurável em `± px`).
- [x] Movimento suave do cursor em curva Bézier quadrática com variação de velocidade.
- [x] Duração aleatória de clique e tecla (*Hold Time* configurável em `ms`).
- [x] Variação aleatória nos atrasos (`± %`) aplicada em todos os modos, incluindo pontos e sequências.
- [x] Vínculo de perfil com aplicativo/janela alvo (pausa automática ao perder o foco no `Alt+Tab`).
- [x] Gatilho visual por cor de pixel (captura de pixel e cor na tela, tolerância RGB, modos coincidir/mudar).

## Concluído (v1.2.3 — Fase 1: Estabilidade)
- [x] Combinações de teclas (`ctrl+c`, etc.) corrigidas no modo Sequência de Teclado.
- [x] Corrigido mapeamento de `caps_lock` (`0x14`).
- [x] Suporte a coordenadas negativas (multi-monitor à esquerda/acima).
- [x] Log de eventos recolhível (oculto por padrão), sem spam por clique e limitado a 300 linhas.
- [x] Limite de segurança (`safety_limit_ms`) configurável na UI e aplicado em todos os modos.
- [x] Snapshot de geometria de monitor na UI thread (thread-safe).
- [x] Proteção em `ProfileManager.save_profile` para nomes sem diretório e 9 testes unitários passando.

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
