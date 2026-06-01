import socket
import threading
import sqlite3
import bcrypt
import json
import struct
import ssl
import os
from datetime import datetime

# --- CONFIGURAÇÕES DO SISTEMA ---
HOST = "127.0.0.1"
PORT = 5555
DB_FILE = "mensagens.db"
CERT_FILE = "server.crt"
KEY_FILE = "server.key"

class APSDatabase:
    """Interface de persistência de dados do sistema de chat."""
    def __init__(self, db_path):
        self.db_path = db_path
        self._setup_tables()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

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
                    lida_em TEXT,
                    confirmada_em TEXT,
                    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (remetente_id) REFERENCES usuarios(id),
                    FOREIGN KEY (destinatario_id) REFERENCES usuarios(id)
                )
            ''')
            conn.commit()

    def criar_usuario(self, username, senha_bcrypt):
        try:
            with self._connect() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO usuarios (username, senha) VALUES (?, ?)", (username, senha_bcrypt))
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def autenticar(self, username, password):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, senha FROM usuarios WHERE username = ?", (username,))
            res = cursor.fetchone()
            if res and bcrypt.checkpw(password.encode(), res[1]):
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

    def marcar_como_lida(self, de_nome, para_id):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM usuarios WHERE username = ?", (de_nome,))
            res = cursor.fetchone()
            if not res: return
            de_id = res[0]
            
            agora = datetime.now().isoformat()
            cursor.execute("""
                UPDATE mensagens 
                SET lida_em = ?, confirmada_em = ? 
                WHERE remetente_id = ? AND destinatario_id = ? AND lida_em IS NULL
            """, (agora, agora, de_id, para_id))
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
                SELECT u1.username, m.conteudo, m.timestamp, m.lida_em 
                FROM mensagens m
                JOIN usuarios u1 ON m.remetente_id = u1.id
                WHERE (m.remetente_id = ? AND m.destinatario_id = ?)
                   OR (m.remetente_id = ? AND m.destinatario_id = ?)
                ORDER BY m.timestamp ASC
            """, (u1_id, u2_id, u2_id, u1_id))
            return [{"de": r[0], "msg": r[1], "ts": r[2], "lida": bool(r[3])} for r in cursor.fetchall()]

    def get_todos_usuarios(self):
        """Busca status de todos para broadcast."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT username, online FROM usuarios")
            return [{"username": r[0], "online": bool(r[1])} for r in cursor.fetchall()]

# --- LÓGICA DO SERVIDOR ---

db = APSDatabase(DB_FILE)
conexoes_ativas = {} # {username: socket}
lock = threading.Lock()

def broadcast_lista_usuarios():
    """Ponto 1: Broadcast otimizado sem travar o lock global durante I/O."""
    # 1. Busca dados fora do loop e do lock de conexões
    todos_usuarios = db.get_todos_usuarios()
    
    # 2. Faz uma cópia rápida das conexões segurando o lock por tempo mínimo
    with lock:
        clientes_snapshot = list(conexoes_ativas.items())
    
    # 3. Itera sobre a cópia fazendo o I/O de rede sem segurar o lock
    for username, sock in clientes_snapshot:
        try:
            # Filtra para não enviar o próprio usuário na lista (opcional, mas limpo)
            lista_filtrada = [u for u in todos_usuarios if u['username'] != username]
            protocol_send(sock, {"acao": "LISTA_USUARIOS", "dados": lista_filtrada})
        except:
            pass

def protocol_send(sock, data):
    try:
        payload = json.dumps(data).encode('utf-8')
        header = struct.pack('>I', len(payload))
        sock.sendall(header + payload)
    except:
        pass

def protocol_recv(sock):
    """Ponto 3: Socket timeout para evitar threads zumbis."""
    try:
        # Define timeout para operações de leitura
        sock.settimeout(30.0) 
        header = sock.recv(4)
        if not header: return None
        size = struct.unpack('>I', header)[0]
        
        payload = b""
        while len(payload) < size:
            chunk = sock.recv(size - len(payload))
            if not chunk: return None
            payload += chunk
        return json.loads(payload.decode('utf-8'))
    except socket.timeout:
        print(f"[*] Timeout atingido em uma conexão.")
        return None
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
            senha_raw = req.get("password", "").strip()
            
            if not user or not senha_raw:
                protocol_send(sock, {"status": "erro", "msg": "Dados incompletos"})
                continue

            if acao == "CADASTRO":
                senha_hash = bcrypt.hashpw(senha_raw.encode(), bcrypt.gensalt())
                if db.criar_usuario(user, senha_hash):
                    user_id = db.autenticar(user, senha_raw)
                    username = user
                    protocol_send(sock, {"status": "sucesso"})
                else:
                    protocol_send(sock, {"status": "erro", "msg": "Usuário já existe"})
            elif acao == "LOGIN":
                uid = db.autenticar(user, senha_raw)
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
                        dest_sock = conexoes_ativas.get(para)
                    
                    if dest_sock:
                        protocol_send(dest_sock, {
                            "acao": "NOVA_MSG",
                            "de": username,
                            "texto": texto
                        })
            
            elif acao == "PEDIR_LISTA":
                # Ponto de sincronização manual para o cliente
                todos_usuarios = db.get_todos_usuarios()
                lista_filtrada = [u for u in todos_usuarios if u['username'] != username]
                protocol_send(sock, {"acao": "LISTA_USUARIOS", "dados": lista_filtrada})

            elif acao == "PEDIR_HISTORICO":
                com = req.get("com")
                com_id = db.get_user_id(com)
                if com_id:
                    hist = db.get_historico(user_id, com_id)
                    protocol_send(sock, {"acao": "HISTORICO", "com": com, "dados": hist})
            
            elif acao == "MARCAR_LIDA":
                remetente_nome = req.get("de")
                db.marcar_como_lida(remetente_nome, user_id)
                with lock:
                    rem_sock = conexoes_ativas.get(remetente_nome)
                
                if rem_sock:
                    protocol_send(rem_sock, {
                        "acao": "LIDA_CONFIRMADA",
                        "por": username
                    })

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
    # Ponto 2: Wrapper SSL/TLS
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)

    raw_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    raw_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    raw_server.bind((HOST, PORT))
    raw_server.listen(100)
    
    print(f"--- Servidor APS Seguro (TLS) em {HOST}:{PORT} ---")

    while True:
        try:
            client_sock, addr = raw_server.accept()
            # Envolve o socket com SSL
            secure_sock = context.wrap_socket(client_sock, server_side=True)
            threading.Thread(target=gerenciar_cliente, args=(secure_sock, addr), daemon=True).start()
        except ssl.SSLError as e:
            print(f"[!] Erro SSL na conexão: {e}")
        except Exception as e:
            print(f"[!] Erro ao aceitar conexão: {e}")

if __name__ == "__main__":
    iniciar_servidor()
