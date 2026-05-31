import customtkinter as ctk
import socket
import threading
import json
import struct
import ssl
import time

# --- CONFIGURAÇÕES ---
HOST = "127.0.0.1"
PORT = 5555
CERT_FILE = "server.crt"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ClienteChat(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Chat APS")
        self.geometry("900x650")

        self.socket = None
        self.username = ""
        self.destinatario = None
        self.botoes_contatos = {}
        
        self.tela_login()

    def conectar(self):
        """Ponto 2: Conexão Segura com SSL/TLS."""
        try:
            if not self.socket:
                # Cria contexto SSL
                context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
                context.load_verify_locations(CERT_FILE)
                # Desativa verificação de nome de host pois usamos 'localhost' com cert auto-assinado
                context.check_hostname = False
                
                raw_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket = context.wrap_socket(raw_socket, server_hostname=HOST)
                self.socket.connect((HOST, PORT))
            return True
        except Exception as e:
            print(f"Erro ao conectar: {e}")
            self.socket = None
            return False

    def send_json(self, data):
        try:
            payload = json.dumps(data).encode('utf-8')
            header = struct.pack('>I', len(payload))
            self.socket.sendall(header + payload)
        except: 
            self.desconectar_limpo("Erro ao enviar dados.")

    def recv_json(self):
        """Ponto 1 & 3: Recepção com tratamento de erro e desconexão."""
        try:
            header = self.socket.recv(4)
            if not header: return None
            size = struct.unpack('>I', header)[0]
            
            payload = b""
            while len(payload) < size:
                chunk = self.socket.recv(size - len(payload))
                if not chunk: return None
                payload += chunk
            return json.loads(payload.decode('utf-8'))
        except: 
            return None

    def desconectar_limpo(self, msg="Conexão perdida com o servidor."):
        """Ponto 3: Fallback para a tela de login em caso de erro de rede."""
        if self.socket:
            try: self.socket.close()
            except: pass
        self.socket = None
        self.after(0, lambda: self.voltar_ao_login(msg))

    def voltar_ao_login(self, msg):
        self.tela_login()
        self.label_erro(msg)

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()

    # --- TELAS ---
    def tela_login(self):
        self.clear()
        frame = ctk.CTkFrame(self, width=350, height=400)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="Chat APS", font=("Arial", 26, "bold")).pack(pady=30)
        
        self.entry_user = ctk.CTkEntry(frame, placeholder_text="Usuário", width=250, height=40)
        self.entry_user.pack(pady=10)
        
        self.entry_pass = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=250, height=40)
        self.entry_pass.pack(pady=10)

        ctk.CTkButton(frame, text="Entrar", width=250, height=40, command=lambda: self.auth("LOGIN")).pack(pady=10)
        ctk.CTkButton(frame, text="Cadastrar", width=250, height=40, fg_color="transparent", border_width=1, command=lambda: self.auth("CADASTRO")).pack(pady=5)

    def auth(self, acao):
        user = self.entry_user.get().strip()
        senha = self.entry_pass.get().strip()
        if not user or not senha: return

        def task():
            if not self.conectar():
                self.after(0, lambda: self.label_erro("Servidor Offline ou Erro SSL"))
                return
            
            self.send_json({"acao": acao, "username": user, "password": senha})
            res = self.recv_json()
            if res and res.get("status") == "sucesso":
                self.username = user
                self.after(0, self.tela_chat)
            else:
                msg = res.get("msg", "Erro de autenticação") if res else "Erro de conexão"
                self.after(0, lambda: self.label_erro(msg))

        threading.Thread(target=task, daemon=True).start()

    def label_erro(self, msg):
        err = ctk.CTkLabel(self, text=msg, text_color="red")
        err.pack(pady=5)
        self.after(3000, err.destroy)

    def tela_chat(self):
        self.clear()
        self.grid_columnconfigure(0, weight=0) # Sidebar
        self.grid_columnconfigure(1, weight=1) # Chat area
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text=f"👤 {self.username}", font=("Arial", 16, "bold")).pack(pady=20)
        ctk.CTkLabel(self.sidebar, text="CONTATOS", font=("Arial", 11)).pack(pady=5)
        
        self.scroll_contatos = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        self.scroll_contatos.pack(fill="both", expand=True, padx=5, pady=5)

        # Chat Area
        self.frame_chat = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_chat.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.frame_chat.grid_columnconfigure(0, weight=1)
        self.frame_chat.grid_rowconfigure(1, weight=1)

        self.label_topo = ctk.CTkLabel(self.frame_chat, text="Selecione alguém para conversar", font=("Arial", 18, "bold"))
        self.label_topo.grid(row=0, column=0, pady=(0, 15), sticky="w")

        self.caixa_texto = ctk.CTkTextbox(self.frame_chat, corner_radius=10, border_width=1, font=("Arial", 14))
        self.caixa_texto.grid(row=1, column=0, sticky="nsew")
        self.caixa_texto.configure(state="disabled")

        self.frame_input = ctk.CTkFrame(self.frame_chat, fg_color="transparent")
        self.frame_input.grid(row=2, column=0, pady=(15, 0), sticky="ew")
        
        self.entry_msg = ctk.CTkEntry(self.frame_input, placeholder_text="Mensagem...", height=45, corner_radius=20)
        self.entry_msg.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_msg.bind("<Return>", lambda e: self.enviar_msg())

        ctk.CTkButton(self.frame_input, text="➤", width=60, height=45, corner_radius=20, command=self.enviar_msg).pack(side="left")

        threading.Thread(target=self.loop_recepcao, daemon=True).start()

    def enviar_msg(self):
        txt = self.entry_msg.get().strip()
        if not txt or not self.destinatario: return
        
        self.send_json({"acao": "ENVIAR_MSG", "para": self.destinatario, "texto": txt})
        self.exibir_msg(f"Você: {txt}", align="right")
        self.entry_msg.delete(0, "end")

    def exibir_msg(self, texto, align="left", lida=False):
        self.caixa_texto.configure(state="normal")
        status = " [✔]" if lida and align == "right" else ""
        if align == "right":
            padding = " " * max(0, 70 - len(texto + status))
            self.caixa_texto.insert("end", f"{padding}{texto}{status}\n")
        else:
            self.caixa_texto.insert("end", f"{texto}\n")
        self.caixa_texto.configure(state="disabled")
        self.caixa_texto.see("end")

    def selecionar_contato(self, nome):
        self.destinatario = nome
        self.label_topo.configure(text=f"Conversando com {nome}")
        self.caixa_texto.configure(state="normal")
        self.caixa_texto.delete("1.0", "end")
        self.caixa_texto.configure(state="disabled")
        
        self.send_json({"acao": "MARCAR_LIDA", "de": nome})
        self.send_json({"acao": "PEDIR_HISTORICO", "com": nome})
        
        for n, btn in self.botoes_contatos.items():
            btn.configure(fg_color="transparent" if n != nome else "#3b8ed0")

    def loop_recepcao(self):
        while True:
            res = self.recv_json()
            if not res: 
                self.desconectar_limpo()
                break
            
            acao = res.get("acao")
            if acao == "LISTA_USUARIOS":
                self.after(0, lambda: self.renderizar_contatos(res.get("dados", [])))
            elif acao == "NOVA_MSG":
                de = res.get("de")
                if de == self.destinatario:
                    self.send_json({"acao": "MARCAR_LIDA", "de": de})
                    self.after(0, lambda: self.exibir_msg(f"{de}: {res.get('texto')}", align="left"))
                else:
                    self.after(0, lambda: self.notificar_msg(de))
            elif acao == "HISTORICO":
                if res.get("com") == self.destinatario:
                    self.after(0, lambda: self.renderizar_historico(res.get("dados", [])))
            elif acao == "LIDA_CONFIRMADA":
                if res.get("por") == self.destinatario:
                    self.after(0, lambda: self.selecionar_contato(self.destinatario))

    def renderizar_contatos(self, lista):
        for widget in self.scroll_contatos.winfo_children():
            widget.destroy()
        
        self.botoes_contatos = {}
        for user in lista:
            nome = user["username"]
            status = "●" if user["online"] else "○"
            cor = "white" if user["online"] else "gray"
            
            btn = ctk.CTkButton(self.scroll_contatos, text=f"{status} {nome}", 
                                anchor="w", fg_color="transparent", 
                                text_color=cor,
                                command=lambda n=nome: self.selecionar_contato(n))
            btn.pack(fill="x", pady=2)
            self.botoes_contatos[nome] = btn
            if nome == self.destinatario:
                btn.configure(fg_color="#3b8ed0")

    def renderizar_historico(self, hist):
        self.caixa_texto.configure(state="normal")
        self.caixa_texto.delete("1.0", "end")
        for item in hist:
            de = item["de"]
            txt = item["msg"]
            lida = item.get("lida", False)
            align = "right" if de == self.username else "left"
            prefixo = "Você" if de == self.username else de
            self.exibir_msg(f"{prefixo}: {txt}", align=align, lida=lida)
        self.caixa_texto.configure(state="disabled")
        self.caixa_texto.see("end")

    def notificar_msg(self, nome):
        if nome in self.botoes_contatos:
            self.botoes_contatos[nome].configure(text_color="yellow")

if __name__ == "__main__":
    app = ClienteChat()
    app.mainloop()
