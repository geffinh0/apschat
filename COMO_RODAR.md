# 💎 APS CHAT PREMIUM - Manual do Usuário

Esta é a versão definitiva do APS Chat: um sistema profissional, seguro e com experiência de usuário (UX) de alto nível.

## 🌟 O que há de novo?

- **Sidebar de Contatos:** Esqueça digitar o nome do destinatário. Agora você tem uma lista de contatos em tempo real.
- **Histórico Persistente:** Suas conversas não somem ao fechar o app. O histórico é carregado automaticamente ao selecionar um contato.
- **Interface Estilo Bolhas:** Suas mensagens aparecem à direita e as recebidas à esquerda, facilitando a leitura.
- **Protocolo de Alta Performance:** Comunicação JSON otimizada com buffers de 4096 bytes.
- **Notificações Inteligentes:** Usuários que te enviam mensagens ficam destacados em amarelo na lista.

## 🛠️ Como Iniciar

### 1. Requisitos
```bash
pip install customtkinter
```

### 2. Rodar o Servidor
```bash
python servidor.py
```
*O servidor gerencia múltiplos clientes, histórico e status online.*

### 3. Rodar os Clientes
Abra dois ou mais terminais e execute:
```bash
python cliente.py
```

## 🎮 Como Usar

1.  **Login/Cadastro:** Crie uma conta ou entre com uma existente.
2.  **Selecionar Contato:** Clique em um nome na barra lateral (sidebar).
3.  **Conversar:** O histórico carregará instantaneamente. Digite sua mensagem e aperte `Enter` ou clique no botão `➤`.
4.  **Status Online:** O círculo preenchido (●) indica usuários online agora.

## 📁 Estrutura Técnica

- `servidor.py`: Gerenciador de banco de dados SQLite, threads e protocolo JSON.
- `cliente.py`: UI avançada com CustomTkinter, sistema de estados e threads de recepção.
- `mensagens.db`: Banco de dados relacional (gerado automaticamente).

---
*Projeto finalizado para ser liso, robusto e profissional.*
