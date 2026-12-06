# AutoClicker Pro: Especificação Técnica e Manual de Arquitetura (v1.2.3)

Documentação técnica oficial para o desenvolvimento, manutenção e implantação da plataforma **AutoClicker Pro**. Projetado sob princípios de alta eficiência, isolamento de threads e baixa sobrecarga no ambiente corporativo Windows.

---

## 🏛️ 1. Arquitetura do Sistema e Design de Fluxo

O sistema adota uma arquitetura em camadas desacopladas orientadas a eventos (Signals/Slots do Qt6), isolando a interface gráfica (UI Thread) da execução física dos inputs de hardware (Worker Threads).

```mermaid
graph TD
    subgraph UI_Layer ["Camada de Apresentação (PyQt6)"]
        MW["MainWindow (main_window.py)"]
        MP["MousePanel (mouse_panel.py)"]
        KP["KeyPanel (key_panel.py)"]
        PP["PointsPanel (points_panel.py)"]
        LP["LogPanel (log_panel.py)"]
    end

    subgraph Core_Engine ["Motor de Automação (Core)"]
        EX["AutoClickerExecutor (executor.py - QThread)"]
        PM["ProfileManager (profile_manager.py)"]
        HKL["GlobalHotkeyListener (hotkey_listener.py - QThread)"]
    end

    subgraph OS_Integration ["Integração OS (Windows API)"]
        WIS["WindowsInputSimulator"]
        U32["user32.dll (SendInput / RegisterHotKey)"]
    end

    %% Relacionamentos de Contenção e Chamada
    MW --> MP
    MW --> KP
    MW --> PP
    MW --> LP
    
    MW --> EX
    MW --> PM
    MW --> HKL
    
    EX --> WIS
    HKL --> U32
    WIS --> U32
    
    %% Comunicação Assíncrona
    HKL -.->|Interrupção via Signals| MW
    EX -.->|Eventos de Log/Status| LP
```

### 🧵 1.1 Modelo de Threading e Sincronismo
Para garantir que a UI Thread permaneça responsiva (0% de travamento ou lag de interface) sob frequências de clique de até 1ms, o motor adota o seguinte modelo:
* **UI Thread:** Gerencia o loop de desenho do PyQt6 e interações do usuário.
* **Executor Thread (`QThread`):** Roda um loop assíncrono em segundo plano controlado por eventos. O controle de velocidade/atraso e o estado de pausa são gerenciados usando primitivas de sincronização thread-safe (`QWaitCondition` e `QMutex`).
* **Hotkey Listener Thread (`QThread`):** Registra atalhos de teclado de baixo nível diretamente com o Windows Explorer através da API `RegisterHotKey`. Captura pressionamentos globais de forma imediata (F6/F7/F8) e emite sinais correspondentes para gerenciar a execução da automação.

---

## 🛠️ 2. Especificação de Componentes e Estrutura de Diretórios

```
autoclicker/
├── src/
│   ├── main.py                     # Entry point do aplicativo e inicialização do loop Qt6
│   ├── core/
│   │   ├── executor.py             # Gerenciador do loop de cliques e thread de execução
│   │   ├── hotkey_listener.py      # Hook global do teclado via APIs user32.dll
│   │   ├── input_simulator.py      # Estruturas C ctypes e abstração do SendInput
│   │   └── profile_manager.py      # Serialização e carga de dados de configuração (JSON)
│   └── gui/
│       ├── main_window.py          # Frame principal e gerenciador de estado dos panels
│       ├── styles.py               # Folha de estilo de alta fidelidade visual (Catppuccin Dark)
│       └── widgets/
│           ├── mouse_panel.py      # Sub-painel para automação simples de Mouse
│           ├── key_panel.py        # Sub-painel para automação de teclas e sequências
│           ├── points_panel.py      # Painel otimizado em QScrollArea para múltiplos pontos
│           └── overlay.py          # Overlay gráfico para captura física de coordenadas
├── test_autoclicker.py             # Conjunto de testes de integração e testes unitários
├── manifest.xml                    # Manifesto manifest para Windows PerMonitorV2 DPI Awareness
├── AutoClickerPro.spec             # Instruções de empacotamento com PyInstaller
└── setup_installer.iss             # Script de compilação Inno Setup para setup.exe corporativo
```

### 🔌 2.1 Interface de Integração com APIs Windows
A simulação física de hardware utiliza a API nativa `SendInput` do Windows (`user32.dll`). Isso evita o bloqueio de segurança que ocorre em muitos ambientes corporativos e jogos que barram bibliotecas comuns baseadas em hooks puramente sintéticos do sistema. 

O arquivo `src/core/input_simulator.py` declara as estruturas C `INPUT`, `MOUSEINPUT` e `KEYBDINPUT` usando o módulo Python `ctypes`, gerando impulsos de clique a nível de driver de hardware real.

---

## 📐 3. Padrões de Projeto Aplicados (Design Patterns)

1. **Observer Pattern (Qt Signals and Slots):** Desacopla as camadas do sistema. Por exemplo, quando o executor executa um clique, ele gera um sinal `log_message` que é ouvido pelo `LogPanel`, sem que o executor precise conhecer a implementação do painel de logs.
2. **Strategy Pattern:** As classes `MousePanel`, `KeyPanel` e `PointsPanel` implementam uma interface comum implicitamente (`get_config` / `set_config`), permitindo que a `MainWindow` salve e restaure dados sem precisar saber como cada controle renderiza seus dados.
3. **Singleton-like Service Registry:** O listener global de hotkeys (`GlobalHotkeyListener`) atua como um serviço centralizado que intermedeia o controle da thread do executor de forma a prevenir concorrência indesejada.

---

## 🖥️ 4. Suporte Multi-Monitor e DPI Awareness (Windows)

Uma falha comum em utilitários de automação em ambientes profissionais é a virtualização de coordenadas causada por telas de diferentes DPIs (resoluções e escalas). 
* **PerMonitorV2 DPI Awareness:** O aplicativo incorpora um manifesto Windows (`manifest.xml`) informando ao sistema operacional que o processo gerencia sua própria escala nativamente. Isso desativa a virtualização de tela e permite capturar a geometria exata em pixels de monitores secundários.
* **Restrição de Monitor:** O executor lê a tela alvo selecionada no dropdown **Monitor de Execução** e restringe (`clamp`) todas as ações físicas de clique para dentro da área geométrica real de pixels daquela tela, prevenindo desvios do mouse para fora do monitor especificado pelo operador.

---

## 🏃 5. Guia do Desenvolvedor: Instalação e Execução Local

### Passo 1: Preparação do Ambiente Virtual
Clone o repositório e inicialize o ambiente virtual isolado:
```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Passo 2: Instalação de Dependências
```powershell
pip install -r requirements.txt
```

### Passo 3: Executar a Suite de Testes de Integração
```powershell
python -m unittest test_autoclicker.py
```

### Passo 4: Executar a Aplicação em Modo de Desenvolvimento
```powershell
python src/main.py
```

---

## 📦 6. Pipeline de Compilação e Entrega (Release)

### 6.1 Compilação do Executável Standalone (PyInstaller)
O projeto utiliza um especificação personalizada (`AutoClickerPro.spec`) que garante a injeção do manifesto DPI e a anexação de recursos de ícone estático. Para buildar o `.exe` de produção:
```powershell
.venv\Scripts\pyinstaller --noconfirm AutoClickerPro.spec
```
O executável compilado sem dependências de ambiente será gerado em: `dist/AutoClickerPro.exe`.

### 6.2 Criação do Instalador Profissional (Inno Setup)
O script [setup_installer.iss](file:///c:/Users/Doctor/Documents/projects/autoclicker/setup_installer.iss) está pronto para compilar o executável no assistente setup do Windows:
1. Abra o compilador do **Inno Setup**.
2. Carregue o script [setup_installer.iss](file:///c:/Users/Doctor/Documents/projects/autoclicker/setup_installer.iss).
3. Pressione `F9` para compilar.
O arquivo `dist/AutoClickerPro_Setup.exe` conterá a lógica completa de instalação, criação de atalhos em área de trabalho e gerenciador de upgrades e atualizações centralizado via AppId único.
