# 💎 APS Chat - Premium Edition

Bem-vindo ao **APS Chat**, uma aplicação de mensagens cliente-servidor de nível profissional, desenvolvida com foco em **segurança extrema**, **arquitetura escalável** e uma **experiência de usuário (UX) premium**.

---

## 🌟 Diferenciais Técnicos

Esta versão foi totalmente refatorada para superar as limitações comuns de aplicações simples em Python, implementando padrões utilizados em produtos comerciais.

### 1. 🛡️ Segurança de Nível Industrial
- **Criptografia SSL/TLS:** Toda a comunicação entre cliente e servidor é protegida por um túnel criptografado, impedindo interceptações (sniffing) de senhas e mensagens.
- **Bcrypt Hashing:** Senhas nunca são salvas em texto puro. Utilizamos o algoritmo `bcrypt` com salting dinâmico, o padrão ouro contra ataques de força bruta.
- **Prevenção de Impersonação:** Identidade do remetente validada por sessão segura no servidor.

### 2. 🏛️ Arquitetura de Componentes
O frontend foi reconstruído em classes independentes e modulares:
- **`Sidebar`:** Gerenciamento dinâmico de contatos com atualização em tempo real.
- **`ChatArea`:** Fluxo de mensagens inteligente com "Empty States".
- **`MessageBubble`:** Bolhas de chat com alinhamento dinâmico, timestamps e status de leitura.
- **`AvatarWidget`:** Geração automática de avatares baseada nas iniciais do usuário.

### 3. ⚙️ Estabilidade e Performance
- **Length-Prefixing Protocol:** Superação do problema de "Sticky Packets" do TCP através de prefixos de 4 bytes para cada payload JSON.
- **Concorrência Otimizada:** Banco de dados SQLite operando em **Modo WAL**, permitindo leituras e escritas simultâneas sem travamentos.
- **Timeouts Inteligentes:** Proteção contra threads zumbis e quedas silenciosas de conexão.

---

## 🚀 Como Iniciar (Factory New)

### 📋 Pré-requisitos
Certifique-se de ter o Python 3.8+ instalado e as bibliotecas necessárias:

```bash
pip install customtkinter bcrypt cryptography
```

### 🛠️ Execução

1.  **Inicie o Servidor:**
    ```bash
    python servidor.py
    ```
    *O servidor criará automaticamente o banco de dados e gerenciará o túnel SSL.*

2.  **Inicie os Clientes:**
    ```bash
    python cliente.py
    ```
    *Abra quantos terminais desejar para simular diferentes usuários.*

---

## 🎮 Experiência do Usuário (UX)

- **Lista de Contatos Real-time:** Status Online (●) e Offline (○) sincronizados instantaneamente.
- **Histórico Persistente:** Suas conversas são carregadas do banco de dados ao clicar em um contato.
- **Confirmação de Leitura:** Veja o símbolo `[✔]` azul quando seu destinatário visualizar a mensagem.
- **Feedback Visual:** Destaque em amarelo na sidebar para novas mensagens recebidas de outros chats.

---

## 📁 Estrutura de Arquivos

- `servidor.py`: Núcleo estável com gerenciamento de threads e SSL.
- `cliente.py`: UI moderna construída com arquitetura de componentes.
- `server.crt / server.key`: Certificados de segurança para o túnel TLS.
- `mensagens.db`: Banco de dados relacional (criado na primeira execução).

---
*Desenvolvido para ser liso liso do bino do fino, seguro e impressionante.*
