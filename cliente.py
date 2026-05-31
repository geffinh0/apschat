import customtkinter as ctk
import socket
import threading
import json
import time

HOST = "127.0.0.1"
PORT = 5555

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ChatCliente(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("APS Chat Premium")
        self.geometry("900x700")

        self.socket = None
        self.buffer = ""
        self.usuario = ""
        self.destinatario_atual = None
        self.botoes_contatos = {}
        
        self.tela_login()

    def conectar(self):
        try:
            if not self.socket:
                self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket.connect((HOST, PORT))
            return True
        except Exception as e:
            self.socket = None
            return False

    def send_json(self, data):
        try:
            msg = json.dumps(data) + "\n"
            self.socket.sendall(msg.encode('utf-8'))
        except: pass

    def recv_json(self):
        try:
            while "\n" not in self.buffer:
                chunk = self.socket.recv(4096).decode('utf-8')
                if not chunk: return None
                self.buffer += chunk
            line, self.buffer = self.buffer.split("\n", 1)
            return json.loads(line)
        except: return None

    def clear(self):
        for widget in self.winfo_children():
            widget.destroy()

    def tela_login(self):
        self.clear()
        frame = ctk.CTkFrame(self, width=400, height=350)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="APS CHAT PREMIUM", font=("Roboto", 28, "bold")).pack(pady=30)
        self.entry_user = ctk.CTkEntry(frame, placeholder_text="Usuário", width=300, height=45)
        self.entry_user.pack(pady=10)
        self.entry_pass = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=300, height=45)
        self.entry_pass.pack(pady=10)

        self.btn_login = ctk.CTkButton(frame, text="ENTRAR", width=300, height=45, font=("Roboto", 16, "bold"), command=lambda: self.auth("LOGIN"))
        self.btn_login.pack(pady=10)
        self.btn_cad = ctk.CTkButton(frame, text="CRIAR CONTA", fg_color="transparent", border_width=1, width=300, height=45, command=lambda: self.auth("CADASTRO"))
        self.btn_cad.pack(pady=10)

    def auth(self, tipo):
        user = self.entry_user.get().strip()
        senha = self.entry_pass.get().strip()
        if not user or not senha: return

        def task():
            if not self.conectar():
                self.after(0, lambda: self.login_erro("Servidor offline"))
                return
            
            self.send_json({"tipo": tipo, "usuario": user, "senha": senha})
            res = self.recv_json()
            if res and res.get("status") == "sucesso":
                self.usuario = user
                self.after(0, self.tela_chat)
            else:
                self.after(0, lambda: self.login_erro(res.get("msg", "Erro de acesso")))

        threading.Thread(target=task, daemon=True).start()

    def login_erro(self, msg):
        err = ctk.CTkLabel(self, text=msg, text_color="#FF6B6B")
        err.pack(pady=5)
        self.after(3000, err.destroy)

    def tela_chat(self):
        self.clear()
        self.grid_columnconfigure(0, weight=0) # Sidebar
        self.grid_columnconfigure(1, weight=1) # Chat
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text=f"👤 {self.usuario}", font=("Roboto", 18, "bold")).pack(pady=20)
        ctk.CTkLabel(self.sidebar, text="CONTATOS", font=("Roboto", 12)).pack(pady=5)
        
        self.contatos_frame = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        self.contatos_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # --- CHAT AREA ---
        self.chat_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.chat_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.chat_frame.grid_columnconfigure(0, weight=1)
        self.chat_frame.grid_rowconfigure(1, weight=1)

        self.header_label = ctk.CTkLabel(self.chat_frame, text="Selecione um contato para conversar", font=("Roboto", 20, "bold"))
        self.header_label.grid(row=0, column=0, pady=10, sticky="w")

        self.chat_box = ctk.CTkTextbox(self.chat_frame, corner_radius=15, border_width=1, font=("Roboto", 14))
        self.chat_box.grid(row=1, column=0, sticky="nsew")
        self.chat_box.configure(state="disabled")

        self.input_frame = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, pady=(10, 0), sticky="ew")
        
        self.entry_msg = ctk.CTkEntry(self.input_frame, placeholder_text="Escreva uma mensagem...", height=50, corner_radius=25)
        self.entry_msg.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_msg.bind("<Return>", lambda e: self.enviar_msg())

        self.btn_send = ctk.CTkButton(self.input_frame, text="➤", width=60, height=50, corner_radius=25, command=self.enviar_msg)
        self.btn_send.pack(side="left")

        # Iniciar threads
        self.atualizar_contatos()
        threading.Thread(target=self.loop_recepcao, daemon=True).start()

    def selecionar_contato(self, nome):
        self.destinatario_atual = nome
        self.header_label.configure(text=f"Conversando com {nome}")
        self.chat_box.configure(state="normal")
        self.chat_box.delete("1.0", "end")
        self.chat_box.configure(state="disabled")
        self.send_json({"tipo": "HISTORICO", "com": nome})
        
        # Estilizar botão selecionado
        for n, btn in self.botoes_contatos.items():
            btn.configure(fg_color=("gray75", "gray25") if n != nome else "#3b8ed0")

    def enviar_msg(self):
        txt = self.entry_msg.get().strip()
        if not txt or not self.destinatario_atual: return
        
        self.send_json({"tipo": "MSG", "para": self.destinatario_atual, "conteudo": txt})
        self.exibir_mensagem(f"Você: {txt}", align="right")
        self.entry_msg.delete(0, "end")

    def loop_recepcao(self):
        while True:
            res = self.recv_json()
            if not res: break
            
            tipo = res.get("tipo")
            if tipo == "MSG":
                if res.get("de") == self.destinatario_atual:
                    self.exibir_mensagem(f"{res.get('de')}: {res.get('conteudo')}", align="left")
                else:
                    self.notificar_contato(res.get("de"))
            elif tipo == "HISTORICO":
                if res.get("com") == self.destinatario_atual:
                    msgs = res.get("mensagens", [])
                    self.chat_box.configure(state="normal")
                    self.chat_box.delete("1.0", "end")
                    for de, para, texto, ts in msgs:
                        align = "right" if de == self.usuario else "left"
                        self.exibir_mensagem(f"{de}: {texto}", align=align, scroll=False)
                    self.chat_box.configure(state="disabled")
                    self.chat_box.see("end")
            elif tipo == "UPDATE_USERS":
                self.after(0, self.atualizar_contatos)

    def atualizar_contatos(self):
        def task():
            self.send_json({"tipo": "LISTAR_USUARIOS"})
            res = self.recv_json()
            if res and res.get("tipo") == "LISTA_USUARIOS":
                self.after(0, lambda: self.renderizar_contatos(res.get("usuarios", [])))
        threading.Thread(target=task, daemon=True).start()

    def renderizar_contatos(self, usuarios):
        for widget in self.contatos_frame.winfo_children():
            widget.destroy()
        
        self.botoes_contatos = {}
        for user in usuarios:
            nome = user["nome"]
            status = "●" if user["online"] else "○"
            color = "#55efc4" if user["online"] else "gray"
            
            btn = ctk.CTkButton(self.contatos_frame, text=f"{status} {nome}", 
                                anchor="w", fg_color="transparent", 
                                text_color=("black", "white"),
                                command=lambda n=nome: self.selecionar_contato(n))
            btn.pack(fill="x", pady=2)
            self.botoes_contatos[nome] = btn
            if nome == self.destinatario_atual:
                btn.configure(fg_color="#3b8ed0")

    def notificar_contato(self, nome):
        if nome in self.botoes_contatos:
            self.botoes_contatos[nome].configure(text_color="#f1c40f")

    def exibir_mensagem(self, texto, align="left", scroll=True):
        self.chat_box.configure(state="normal")
        espaco = " " * (60 - len(texto)) if align == "right" else ""
        if align == "right":
            self.chat_box.insert("end", f"{espaco}{texto}\n", "right")
        else:
            self.chat_box.insert("end", f"{texto}\n", "left")
        
        self.chat_box.configure(state="disabled")
        if scroll: self.chat_box.see("end")

if __name__ == "__main__":
    app = ChatCliente()
    app.mainloop()
