import socket
import threading
import sqlite3
import hashlib
import json
import ssl
import os
from datetime import datetime

# --- CONFIGURAÇÕES ---
HOST = "127.0.0.1"
PORT = 5555
DB_NAME = "mensagens.db"
SALT = "aps_chat_2024_secure_!"

class DatabaseManager:
    def __init__(self, db_name):
        self.db_name = db_name
        self._init_db()

    def _get_conn(self):
        return sqlite3.connect(self.db_name)

    def _init_db(self):
        with self._get_conn() as conn:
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
                    status TEXT DEFAULT 'enviada',
                    enviada_em TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (remetente_id) REFERENCES usuarios(id),
                    FOREIGN KEY (destinatario_id) REFERENCES usuarios(id)
                )
            ''')
            conn.commit()

    def cadastrar_usuario(self, username, senha_hash):
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", (username, senha_hash))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def login_usuario(self, username, senha_hash):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE username = ? AND senha = ?", (username, senha_hash))
            user = cursor.fetchone()
            if user:
                cursor.execute("UPDATE usuarios SET online = 1, ultimo_login = ? WHERE id = ?", 
                               (datetime.now().isoformat(), user[0]))
                conn.commit()
                return user[0]
            return None

    def logout_usuario(self, user_id):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE usuarios SET online = 0 WHERE id = ?", (user_id,))
            conn.commit()

    def buscar_usuario_por_nome(self, username):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE username = ?", (username,))
            res = cursor.fetchone()
            return res[0] if res else None

    def salvar_mensagem(self, rem_id, dest_id, msg):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO mensagens (remetente_id, destinatario_id, conteudo)
                VALUES (?, ?, ?)
            """, (rem_id, dest_id, msg))
            conn.commit()

    def recuperar_historico(self, user1_id, user2_id, limit=50):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u1.username, u2.username, m.conteudo, m.enviada_em 
                FROM mensagens m
                JOIN usuarios u1 ON m.remetente_id = u1.id
                JOIN usuarios u2 ON m.destinatario_id = u2.id
                WHERE (m.remetente_id = ? AND m.destinatario_id = ?)
                   OR (m.remetente_id = ? AND m.destinatario_id = ?)
                ORDER BY m.enviada_em ASC LIMIT ?
            """, (user1_id, user2_id, user2_id, user1_id, limit))
            return cursor.fetchall()

    def listar_usuarios(self, exceto_id):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT username, online FROM usuarios WHERE id != ?", (exceto_id,))
            return [{"nome": row[0], "online": bool(row[1])} for row in cursor.fetchall()]

db = DatabaseManager(DB_NAME)
clientes_online = {} # {username: (socket, user_id)}
lock_clientes = threading.Lock()

def hash_senha(senha):
    return hashlib.sha256((senha + SALT).encode()).hexdigest()

def protocol_send(sock, data):
    try:
        msg = json.dumps(data) + "\n"
        sock.sendall(msg.encode('utf-8'))
    except:
        pass

def protocol_recv(sock, buffer):
    try:
        while "\n" not in buffer:
            chunk = sock.recv(4096).decode('utf-8')
            if not chunk: return None, buffer
            buffer += chunk
        line, rest = buffer.split("\n", 1)
        return json.loads(line), rest
    except:
        return None, buffer

def handle_cliente(conn_sock, addr):
    buffer = ""
    current_user = None
    user_id = None

    try:
        while not current_user:
            req, buffer = protocol_recv(conn_sock, buffer)
            if not req: return

            tipo = req.get("tipo")
            user = req.get("usuario", "").strip()
            senha = req.get("senha", "").strip()
            s_hash = hash_senha(senha)

            if tipo == "CADASTRO":
                if db.cadastrar_usuario(user, s_hash):
                    user_id = db.login_usuario(user, s_hash)
                    current_user = user
                    protocol_send(conn_sock, {"status": "sucesso"})
                else:
                    protocol_send(conn_sock, {"status": "erro", "msg": "Usuário já existe."})
            elif tipo == "LOGIN":
                uid = db.login_usuario(user, s_hash)
                if uid:
                    user_id = uid
                    current_user = user
                    protocol_send(conn_sock, {"status": "sucesso"})
                else:
                    protocol_send(conn_sock, {"status": "erro", "msg": "Credenciais inválidas."})

        with lock_clientes:
            clientes_online[current_user] = (conn_sock, user_id)
        
        # Notificar todos sobre novo usuário online
        broadcast_status()

        while True:
            req, buffer = protocol_recv(conn_sock, buffer)
            if not req: break

            cmd = req.get("tipo")

            if cmd == "MSG":
                dest_nome = req.get("para")
                msg_txt = req.get("conteudo")
                dest_id = db.buscar_usuario_por_nome(dest_nome)
                
                if dest_id:
                    db.salvar_mensagem(user_id, dest_id, msg_txt)
                    with lock_clientes:
                        if dest_nome in clientes_online:
                            protocol_send(clientes_online[dest_nome][0], {
                                "tipo": "MSG", "de": current_user, "conteudo": msg_txt,
                                "ts": datetime.now().strftime("%H:%M")
                            })
                            protocol_send(conn_sock, {"tipo": "CONFIRM", "para": dest_nome})

            elif cmd == "HISTORICO":
                dest_nome = req.get("com")
                dest_id = db.buscar_usuario_por_nome(dest_nome)
                if dest_id:
                    hist = db.recuperar_historico(user_id, dest_id)
                    protocol_send(conn_sock, {"tipo": "HISTORICO", "com": dest_nome, "mensagens": hist})

            elif cmd == "LISTAR_USUARIOS":
                users = db.listar_usuarios(user_id)
                protocol_send(conn_sock, {"tipo": "LISTA_USUARIOS", "usuarios": users})

    finally:
        if current_user:
            with lock_clientes:
                clientes_online.pop(current_user, None)
            db.logout_usuario(user_id)
            broadcast_status()
        conn_sock.close()

def broadcast_status():
    """Avisa todos os clientes para atualizarem a lista de usuários."""
    with lock_clientes:
        for sock, _ in clientes_online.values():
            protocol_send(sock, {"tipo": "UPDATE_USERS"})

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(10)
    print(f"💎 Servidor Profissional em {HOST}:{PORT}")

    while True:
        sock, addr = server.accept()
        threading.Thread(target=handle_cliente, args=(sock, addr), daemon=True).start()

if __name__ == "__main__":
    main()
