import socket
import threading
import sqlite3
import hashlib
import json
import os
from datetime import datetime

# --- CONFIGURAÇÕES DO SISTEMA ---
HOST = "127.0.0.1"
PORT = 5555
DB_FILE = "mensagens.db"
SALT_KEY = "aps_2024_secure_key"

class APSDatabase:
    """Interface de persistência de dados do sistema de chat."""
    def __init__(self, db_path):
        self.db_path = db_path
        self._setup_tables()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _setup_tables(self):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    senha TEXT NOT NULL,
                    online INTEGER DEFAULT 0,
                    criado_em TEXT DEFAULT CURRENT_TIMESTAMP,
                    ultimo_login TEXT
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS mensagens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    remetente_id INTEGER NOT NULL,
                    destinatario_id INTEGER NOT NULL,
                    conteudo TEXT NOT NULL,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (remetente_id) REFERENCES usuarios(id),
                    FOREIGN KEY (destinatario_id) REFERENCES usuarios(id)
                )
            ''')
            conn.commit()

    def criar_usuario(self, username, senha_hash):
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", (username, senha_hash))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def autenticar(self, username, senha_hash):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE username = ? AND senha = ?", (username, senha_hash))
            res = cursor.fetchone()
            if res:
                uid = res[0]
                cursor.execute("UPDATE usuarios SET online = 1, ultimo_login = ? WHERE id = ?", 
                               (datetime.now().isoformat(), uid))
                conn.commit()
                return uid
            return None

    def deslogar(self, user_id):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE usuarios SET online = 0 WHERE id = ?", (user_id,))
            conn.commit()

    def salvar_msg(self, de_id, para_id, texto):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO mensagens (remetente_id, destinatario_id, conteudo) VALUES (?, ?, ?)", 
                           (de_id, para_id, texto))
            conn.commit()

    def get_user_id(self, username):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
            res = cursor.fetchone()
            return res[0] if res else None

    def get_historico(self, u1_id, u2_id):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u1.username, m.conteudo, m.timestamp 
                FROM mensagens m
                JOIN usuarios u1 ON m.remetente_id = u1.id
                WHERE (m.remetente_id = ? AND m.destinatario_id = ?)
                   OR (m.remetente_id = ? AND m.destinatario_id = ?)
                ORDER BY m.timestamp ASC
            """, (u1_id, u2_id, u2_id, u1_id))
            return [{"de": r[0], "msg": r[1], "ts": r[2]} for r in cursor.fetchall()]

    def get_todos_usuarios(self, meu_id):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT username, online FROM usuarios WHERE id != ?", (meu_id,))
            return [{"username": r[0], "online": bool(r[1])} for r in cursor.fetchall()]

# --- LÓGICA DO SERVIDOR ---

db = APSDatabase(DB_FILE)
conexoes_ativas = {} # {username: socket}
lock = threading.Lock()

def broadcast_lista_usuarios():
    """Envia a lista atualizada de usuários para todos os clientes conectados."""
    with lock:
        for username, sock in conexoes_ativas.items():
            try:
                # Pegar ID do destinatário para listar os outros
                uid = db.get_user_id(username)
                lista = db.get_todos_usuarios(uid)
                protocol_send(sock, {"acao": "LISTA_USUARIOS", "dados": lista})
            except:
                pass

def protocol_send(sock, data):
    try:
        msg = json.dumps(data) + "\n"
        sock.sendall(msg.encode('utf-8'))
    except:
        pass

def protocol_recv(sock):
    buffer = b""
    try:
        while True:
            chunk = sock.recv(1024)
            if not chunk: return None
            buffer += chunk
            if b"\n" in buffer:
                line, _ = buffer.split(b"\n", 1)
                return json.loads(line.decode('utf-8'))
    except:
        return None

def gerenciar_cliente(sock, addr):
    user_id = None
    username = None
    
    try:
        # Loop de Autenticação
        while not user_id:
            req = protocol_recv(sock)
            if not req: return

            acao = req.get("acao")
            user = req.get("username", "").strip()
            senha = req.get("password", "").strip()
            
            if not user or not senha:
                protocol_send(sock, {"status": "erro", "msg": "Dados incompletos"})
                continue

            s_hash = hashlib.sha256((senha + SALT_KEY).encode()).hexdigest()

            if acao == "CADASTRO":
                if db.criar_usuario(user, s_hash):
                    user_id = db.autenticar(user, s_hash)
                    username = user
                    protocol_send(sock, {"status": "sucesso"})
                else:
                    protocol_send(sock, {"status": "erro", "msg": "Usuário já existe"})
            elif acao == "LOGIN":
                uid = db.autenticar(user, s_hash)
                if uid:
                    user_id = uid
                    username = user
                    protocol_send(sock, {"status": "sucesso"})
                else:
                    protocol_send(sock, {"status": "erro", "msg": "Credenciais incorretas"})

        with lock:
            conexoes_ativas[username] = sock
        
        print(f"[+] {username} entrou.")
        broadcast_lista_usuarios()

        # Loop de Mensagens
        while True:
            req = protocol_recv(sock)
            if not req: break

            acao = req.get("acao")
            
            if acao == "ENVIAR_MSG":
                para = req.get("para")
                texto = req.get("texto")
                para_id = db.get_user_id(para)
                
                if para_id:
                    db.salvar_msg(user_id, para_id, texto)
                    with lock:
                        if para in conexoes_ativas:
                            protocol_send(conexoes_ativas[para], {
                                "acao": "NOVA_MSG",
                                "de": username,
                                "texto": texto
                            })
            
            elif acao == "PEDIR_HISTORICO":
                com = req.get("com")
                com_id = db.get_user_id(com)
                if com_id:
                    hist = db.get_historico(user_id, com_id)
                    protocol_send(sock, {"acao": "HISTORICO", "com": com, "dados": hist})

    except Exception as e:
        print(f"[!] Erro com {username}: {e}")
    finally:
        if user_id:
            db.deslogar(user_id)
            with lock:
                conexoes_ativas.pop(username, None)
            print(f"[-] {username} saiu.")
            broadcast_lista_usuarios()
        sock.close()

def iniciar_servidor():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(100)
    print(f"--- Servidor APS Ativo em {HOST}:{PORT} ---")

    while True:
        sock, addr = server.accept()
        threading.Thread(target=gerenciar_cliente, args=(sock, addr), daemon=True).start()

if __name__ == "__main__":
    iniciar_servidor()
