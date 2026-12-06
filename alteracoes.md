# Alterações e Backlog de Futuras Atualizações

## Concluído (v1.6.1 — Logs de Ativação de Macros)
- [x] Registro no Log de Eventos ao ativar/desativar a escuta de macros, ao acionar cada macro pela hotkey e aviso caso o aplicativo alvo não esteja em foco.

## Concluído (v1.6.0 — Captura de Teclas nas Macros e Ordem das Abas)
- [x] Invertida a posição das abas **Macros** e **Humanização** (`Mouse`, `Teclado`, `Múltiplos Pontos`, `Macros`, `Humanização`).
- [x] Adicionada captura direta ao pressionar a tecla/combinação (ou botão extra do mouse) para definir a **Hotkey** e as **Teclas da Macro**.

## Concluído (v1.5.0 — Fase 4: Macros por Hotkey com Anti-Detecção)
- [x] Sistema completo de **Macros de Teclado por Hotkey** (aba **Macros**) salvo dentro dos perfis JSON.
- [x] Atraso individual configurável por tecla com unidade (**`ms`**, **`s`**, **`min`**) e suporte a combinações (`ctrl+e`, etc.).
- [x] **Anti-Detecção na lista de teclas:** variação aleatória (`±%`) nos atrasos entre teclas e *hold time* aleatório por tecla.
- [x] Disparo global em modo **Uma vez por acionamento** ou **Repetir enquanto segurar** (incluindo botões extras do mouse `mouse_x1`/`mouse_x2`).

## Concluído (v1.4.2 — Hotfix Abertura Maximizada e Scrollbar)
- [x] Aplicativo inicia maximizado (`showMaximized()`) e restaura maximizado ao voltar do Mini-HUD/Bandeja.
- [x] Largura da barra lateral ajustada para `240px` com margem direita de `14px` para a scrollbar nunca sobrepor os botões.

## Concluído (v1.4.1 — Hotfix Layout)
- [x] Barra lateral envolvida em `QScrollArea` com alturas fixas de botão, eliminando sobreposição no tamanho padrão da janela.

## Concluído (v1.4.0 — Fase 3: UX, Controles e Produtividade)
- [x] Atalhos globais configuráveis (Iniciar/Pausar/Parar) + modo **Segurar para Clicar (Hold-to-Click)** com teclas ou botões extras do mouse.
- [x] Gerenciador de perfis nomeados em `profiles/` (criar, salvar, duplicar, renomear, excluir, troca rápida + importar/exportar JSON).
- [x] **System Tray** (bandeja do Windows) + **Mini-HUD Flutuante** arrastável *Always-on-Top*.
- [x] **Overlay Visual dos Pontos** (*click-through*) exibindo marcadores numerados, caminho e raio de jitter sobre a tela.
- [x] **Estatísticas em Tempo Real** (Ações, Ciclos, Tempo decorrido e CPS) na janela principal e no Mini-HUD.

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
