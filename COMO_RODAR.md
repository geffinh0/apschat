# 💎 APS CHAT PREMIUM - Edição Arquitetura

Esta é a versão definitiva e componentizada do APS Chat: um sistema profissional, seguro e com experiência de usuário (UX) inspirada em produtos comerciais.

## 🌟 O que há de novo (Refatoração Pro)?

- **Arquitetura de Componentes:** Código modular com widgets independentes (`Sidebar`, `ChatArea`, `MessageBubble`).
- **UX de Alto Nível:**
    - **Avatares Dinâmicos:** Iniciais do usuário em círculos coloridos gerados automaticamente.
    - **Bolhas de Chat Reais:** Alinhamento dinâmico, timestamps (HH:MM) e checkmarks de leitura (`✔`).
    - **Hover & Selection:** Feedback visual imediato ao interagir com a lista de contatos.
    - **Empty State:** Interface limpa e informativa quando nenhum chat está selecionado.
- **Estado Desacoplado:** A interface reage ao estado do servidor sem travar a thread principal.
- **Segurança Máxima:** Comunicação 100% criptografada via **SSL/TLS** e senhas em **Bcrypt**.

## 🛠️ Como Iniciar

### 1. Requisitos
```bash
pip install customtkinter bcrypt cryptography
```

### 2. Rodar o Servidor
```bash
python servidor.py
```
*O servidor gerencia múltiplos clientes, histórico, SSL e status online.*

### 3. Rodar os Clientes
Abra dois ou mais terminais e execute:
```bash
python cliente.py
```

## 🎮 Funcionalidades Principais

1.  **Sidebar Inteligente:** Lista contatos online (●) e offline (○) com atualização em tempo real.
2.  **Confirmação de Leitura:** Veja o `✔` azul quando seu destinatário abrir a conversa.
3.  **Histórico Automático:** Ao selecionar um contato, as mensagens passadas são carregadas com o alinhamento correto.
4.  **Resiliência:** Se o servidor cair, o app volta para o login com um aviso claro, sem "congelar".

## 📁 Estrutura do Projeto
- `servidor.py`: Backend robusto com SQLite (WAL mode) e SSL.
- `cliente.py`: Frontend moderno componentizado.
- `server.crt / server.key`: Certificados para túnel TLS.

---
*Projeto finalizado com padrões de engenharia de software e foco total na estabilidade.*
