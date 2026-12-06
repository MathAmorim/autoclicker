# Projeto: AutoClicker Simples, Leve e Seguro

Você é um engenheiro de software experiente responsável por projetar e implementar um autoclicker desktop simples, leve, seguro e altamente configurável.

## Objetivo

Criar uma aplicação de automação de entrada (mouse e teclado) focada em simplicidade, baixo consumo de recursos e estabilidade.

O programa deve funcionar continuamente sem travamentos, vazamentos de memória ou uso excessivo de CPU.

## Requisitos Gerais

* Código limpo e bem documentado.
* Arquitetura modular.
* Fácil manutenção e expansão.
* Baixo consumo de memória.
* Baixo uso de CPU quando ocioso.
* Interface intuitiva.
* Compatível com Windows.
* Não exigir privilégios administrativos para funções comuns.
* Não coletar, armazenar ou transmitir dados do usuário.
* Operação totalmente local.

## Funcionalidades de Mouse

Implementar suporte para:

### Botões

* Clique esquerdo
* Clique direito
* Clique do meio
* Botões laterais (quando disponíveis)

### Tipos de ação

* Clique simples
* Duplo clique
* Clique contínuo
* Pressionar e segurar
* Soltar botão

### Localização

Permitir:

* Clique na posição atual do cursor
* Coordenadas definidas manualmente
* Captura de posição através de seleção na tela

## Funcionalidades de Teclado

Permitir simulação de:

### Teclas individuais

Exemplos:

* A-Z
* 0-9
* Enter
* Tab
* Espaço
* Shift
* Ctrl
* Alt

### Combinações

Exemplos:

* Ctrl+C
* Ctrl+V
* Ctrl+Z
* Alt+Tab
* Ctrl+Shift+Esc

### Sequências

Exemplo:

1. Ctrl+C
2. Esperar 500 ms
3. Ctrl+V

## Configuração de Tempo

Permitir configurar:

### Intervalos

* Milissegundos
* Segundos
* Minutos

### Modos

* Intervalo fixo
* Intervalo aleatório dentro de faixa configurável

Exemplo:

* Mínimo: 900 ms
* Máximo: 1100 ms

## Sistema de Múltiplos Pontos

Permitir criar listas de posições.

Exemplo:

Ponto 1:

* X: 100
* Y: 200

Ponto 2:

* X: 500
* Y: 300

### Modos de execução

#### Sequencial

Executar:

1. Clique no ponto 1
2. Clique no ponto 2
3. Repetir

#### Ciclo Personalizado

Executar uma sequência definida pelo usuário.

#### Execução Paralela

Quando tecnicamente possível, permitir múltiplas tarefas independentes operando simultaneamente sem bloquear a interface.

## Sistema de Perfis

Permitir:

* Criar perfil
* Salvar perfil
* Carregar perfil
* Duplicar perfil
* Exportar perfil
* Importar perfil

Formato sugerido:

* JSON

## Controles

Implementar:

### Iniciar

Inicia a automação.

### Pausar

Suspende sem perder configurações.

### Retomar

Continua a execução.

### Parar

Finaliza completamente a tarefa.

## Atalhos Globais

Permitir configuração de:

* Iniciar
* Pausar
* Retomar
* Parar

Exemplo:

* F6 = Iniciar
* F7 = Pausar
* F8 = Parar

## Segurança e Estabilidade

Implementar:

### Threading Seguro

A automação deve rodar em threads separadas da interface gráfica.

### Responsividade

A interface nunca deve congelar durante a execução.

### Encerramento Seguro

Ao fechar o programa:

* Todas as threads devem ser finalizadas corretamente.
* Todos os recursos devem ser liberados.

### Validação

Validar:

* Coordenadas
* Tempos
* Sequências
* Arquivos de perfil

### Proteção contra loops defeituosos

Implementar:

* Limite mínimo configurável de intervalo
* Botão de emergência
* Hotkey global de parada imediata

## Interface

A interface deve conter:

### Painel de Mouse

Configurações de clique.

### Painel de Teclado

Configurações de teclas.

### Painel de Sequências

Lista de ações programadas.

### Painel de Pontos

Gerenciamento de múltiplas posições.

### Painel de Execução

Status atual:

* Executando
* Pausado
* Parado

### Log

Exibir:

* Horário
* Evento executado
* Erros
* Avisos

## Qualidade do Código

Antes de finalizar:

1. Revisar arquitetura.
2. Eliminar duplicações.
3. Verificar possíveis condições de corrida.
4. Garantir encerramento correto das threads.
5. Adicionar comentários técnicos relevantes.
6. Criar documentação de uso.
7. Gerar instruções de compilação e execução.

## Entregáveis

Fornecer:

* Código-fonte completo.
* Estrutura de diretórios.
* Arquivo README.
* Arquivos de configuração de exemplo.
* Instruções de compilação.
* Instruções de execução.
* Explicação da arquitetura adotada.

Priorize simplicidade, estabilidade, baixo consumo de recursos e experiência do usuário acima da quantidade de funcionalidades.
