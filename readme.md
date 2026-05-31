================================================================================
💬 PROJETO DE CHAT CLIENTE-SERVIDOR COM CONFIRMAÇÃO DE LEITURA – DOCUMENTAÇÃO
================================================================================

📌 OBJETIVO
-----------
Desenvolver uma aplicação de chat ponto-a-ponto com interface gráfica moderna
e banco de dados robusto, utilizando sockets TCP e SQLite, com suporte a múltiplos
usuários, confirmação de leitura, e histórico completo das mensagens.

--------------------------------------------------------------------------------
📁 ESTRUTURA DO PROJETO
-----------------------
cliente.py       → Cliente GUI principal
UserBob.py       → Segundo cliente (simula outro usuário)
servidor.py      → Servidor TCP que gerencia múltiplos clientes
mensagens.db     → Banco SQLite criado automaticamente (não precisa manualmente)

--------------------------------------------------------------------------------
🛠 REQUISITOS
-------------
- Python 3.8 ou superior
- customtkinter (instalar com: pip install customtkinter)
- sqlite3 (já incluso no Python)

--------------------------------------------------------------------------------
🚀 COMO USAR
------------
1. Abra um terminal e execute o servidor:
   >> python servidor.py

2. Em dois terminais separados, execute os clientes:
   >> python cliente.py
   >> python UserBob.py

3. No cliente, selecione LOGIN ou CADASTRO, insira um nome de usuário e senha.
   Após logar, envie mensagens entre os usuários.

--------------------------------------------------------------------------------
🔐 FUNCIONALIDADES
------------------
✓ Login e cadastro com senha protegida por SHA-256
✓ Interface gráfica moderna com CustomTkinter
✓ Envio e recebimento de mensagens entre múltiplos clientes
✓ Confirmação de leitura com timestamps e notificação "[✔]"
✓ Armazenamento completo no banco: usuários, mensagens, status, IPs, datas
✓ Registro de status da mensagem: enviada, recebida, lida

--------------------------------------------------------------------------------
📦 ESTRUTURA DO BANCO DE DADOS
------------------------------

TABELA: usuarios
- id              INTEGER PRIMARY KEY AUTOINCREMENT
- username        TEXT (único)
- senha           TEXT (hash SHA-256)
- online          INTEGER (0 ou 1)
- criado_em       TEXT (timestamp automático)
- ultimo_login    TEXT (atualizado no login)

TABELA: mensagens
- id              INTEGER PRIMARY KEY AUTOINCREMENT
- remetente_id    INTEGER (FK para usuarios.id)
- destinatario_id INTEGER (FK para usuarios.id)
- mensagem        TEXT
- status          TEXT ('enviada', 'lida')
- enviada_em      TEXT (timestamp automático)
- lida_em         TEXT (preenchido na leitura)
- confirmada_em   TEXT (preenchido com confirmação de leitura)
- ip_remetente    TEXT
- ip_destinatario TEXT

--------------------------------------------------------------------------------
📩 FORMATO DAS MENSAGENS NA INTERFACE
-------------------------------------
- Enviadas:       [Você ➤ destinatário]: mensagem
- Recebidas:      [remetente ➤ Você]: mensagem
- Confirmação:    [✔] remetente leu sua mensagem.

--------------------------------------------------------------------------------
💡 SUGESTÕES FUTURAS
---------------------
- Criação de salas ou grupos
- Histórico local no cliente
- Envio de arquivos ou emojis
- Notificações e barra de status online
- Exportação de logs de conversas

--------------------------------------------------------------------------------
👨‍💻 DESENVOLVIMENTO
---------------------
Projeto desenvolvido com foco educacional, para demonstrar o uso de sockets TCP,
threads, banco de dados relacional e interface gráfica com Python.

Ideal para estudos em redes, GUIs e comunicação entre processos.

================================================================================
