import customtkinter as ctk
import socket
import threading
import json
import struct
import ssl
import time
from datetime import datetime

# --- CONFIGURAÇÕES ---
HOST = "127.0.0.1"
PORT = 5555
CERT_FILE = "server.crt"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# --- COMPONENTES UI ---

class AvatarWidget(ctk.CTkFrame):
    """Gera um avatar circular minimalista com as iniciais do usuário."""
    def __init__(self, master, name, size=40, **kwargs):
        super().__init__(master, width=size, height=size, corner_radius=size//2, **kwargs)
        self.grid_propagate(False)
        
        # Gera iniciais (ex: Gefferson -> G)
        initials = (name[:2] if len(name) > 1 else name).upper()
        
        # Cor baseada no nome para variar
        colors = ["#1abc9c", "#3498db", "#9b59b6", "#e67e22", "#e74c3c", "#34495e"]
        color_idx = sum(ord(c) for c in name) % len(colors)
        self.configure(fg_color=colors[color_idx])
        
        self.label = ctk.CTkLabel(self, text=initials, font=("Arial", size//2.5, "bold"), text_color="white")
        self.label.place(relx=0.5, rely=0.5, anchor="center")

class ContactButton(ctk.CTkFrame):
    """Widget de contato na sidebar com efeito de hover e status."""
    def __init__(self, master, username, online, command, **kwargs):
        super().__init__(master, height=60, corner_radius=8, fg_color="transparent", cursor="hand2", **kwargs)
        self.username = username
        self.command = command
        self.online = online
        
        self.grid_columnconfigure(1, weight=1)
        
        # Avatar
        self.avatar = AvatarWidget(self, username, size=40)
        self.avatar.grid(row=0, column=0, padx=10, pady=10)
        
        # Nome e Status
        self.info_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.info_frame.grid(row=0, column=1, sticky="w")
        
        self.name_label = ctk.CTkLabel(self.info_frame, text=username, font=("Arial", 14, "bold"))
        self.name_label.pack(anchor="w")
        
        status_text = "Online" if online else "Offline"
        status_color = "#2ecc71" if online else "#95a5a6"
        self.status_label = ctk.CTkLabel(self.info_frame, text=status_text, font=("Arial", 11), text_color=status_color)
        self.status_label.pack(anchor="w")

        # Bind events for hover and click
        for widget in [self, self.avatar, self.name_label, self.status_label, self.info_frame]:
            widget.bind("<Enter>", self.on_enter)
            widget.bind("<Leave>", self.on_leave)
            widget.bind("<Button-1>", self.on_click)

    def on_enter(self, event):
        self.configure(fg_color=("gray85", "gray25"))

    def on_leave(self, event):
        if not hasattr(self, "selected") or not self.selected:
            self.configure(fg_color="transparent")

    def on_click(self, event):
        self.command(self.username)

    def set_selected(self, selected):
        self.selected = selected
        self.configure(fg_color="#3b8ed0" if selected else "transparent")

class MessageBubble(ctk.CTkFrame):
    """Bolha de mensagem com alinhamento, timestamp e status de leitura."""
    def __init__(self, master, text, sender, is_me, timestamp, lida, **kwargs):
        # Alinhamento baseado em quem enviou
        align = "e" if is_me else "w"
        bg_color = "#2c3e50" if is_me else "#34495e"
        
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.bubble = ctk.CTkFrame(self, fg_color=bg_color, corner_radius=12)
        self.bubble.pack(side="right" if is_me else "left", padx=10, pady=5)
        
        # Texto da mensagem
        self.msg_label = ctk.CTkLabel(self.bubble, text=text, font=("Arial", 13), wraplength=400, justify="left")
        self.msg_label.pack(padx=12, pady=(8, 4))
        
        # Footer (Time + Status)
        self.footer = ctk.CTkFrame(self.bubble, fg_color="transparent")
        self.footer.pack(fill="x", padx=12, pady=(0, 4))
        
        # Timestamp formatado
        try:
            # Se for ISO string do banco
            time_obj = datetime.fromisoformat(timestamp)
            time_str = time_obj.strftime("%H:%M")
        except:
            time_str = timestamp # Fallback se já vier formatado
            
        self.time_label = ctk.CTkLabel(self.footer, text=time_str, font=("Arial", 10), text_color="gray")
        self.time_label.pack(side="left")
        
        if is_me:
            status_symbol = "✔" if lida else " "
            self.status_label = ctk.CTkLabel(self.footer, text=status_symbol, font=("Arial", 10), text_color="#3498db" if lida else "gray")
            self.status_label.pack(side="right", padx=(5, 0))

class Sidebar(ctk.CTkFrame):
    """Componente lateral que gerencia a lista de contatos."""
    def __init__(self, master, my_username, on_contact_select, **kwargs):
        super().__init__(master, width=280, corner_radius=0, **kwargs)
        self.on_contact_select = on_contact_select
        
        # Header do Perfil
        self.profile_frame = ctk.CTkFrame(self, fg_color="transparent", height=80)
        self.profile_frame.pack(fill="x", padx=10, pady=20)
        
        self.my_avatar = AvatarWidget(self.profile_frame, my_username, size=50)
        self.my_avatar.pack(side="left", padx=(5, 10))
        
        self.my_name = ctk.CTkLabel(self.profile_frame, text=my_username, font=("Arial", 18, "bold"))
        self.my_name.pack(side="left")
        
        # Lista de Contatos
        self.scroll_contatos = ctk.CTkScrollableFrame(self, fg_color="transparent", label_text="CONTATOS")
        self.scroll_contatos.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.contact_widgets = {}

    def update_contacts(self, contacts_data, selected_contact):
        # Limpa antigos se necessário ou atualiza
        for widget in self.scroll_contatos.winfo_children():
            widget.destroy()
        
        self.contact_widgets = {}
        for user in contacts_data:
            name = user["username"]
            online = user["online"]
            
            btn = ContactButton(self.scroll_contatos, name, online, self.on_contact_select)
            btn.pack(fill="x", pady=2)
            self.contact_widgets[name] = btn
            
            if name == selected_contact:
                btn.set_selected(True)

    def highlight_contact(self, name):
        if name in self.contact_widgets:
            self.contact_widgets[name].status_label.configure(text="Nova Mensagem!", text_color="#f1c40f")

class ChatArea(ctk.CTkFrame):
    """Área principal de chat com histórico e input."""
    def __init__(self, master, on_send, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_send = on_send
        
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        
        # Header
        self.header = ctk.CTkFrame(self, height=60, corner_radius=10)
        self.header.grid(row=0, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.header_label = ctk.CTkLabel(self.header, text="Selecione um contato", font=("Arial", 16, "bold"))
        self.header_label.place(relx=0.05, rely=0.5, anchor="w")
        
        # Área de Mensagens (Vazia inicialmente)
        self.scroll_msgs = ctk.CTkScrollableFrame(self, fg_color="gray10", corner_radius=12)
        self.scroll_msgs.grid(row=1, column=0, sticky="nsew", padx=10)
        
        # Empty State
        self.empty_label = ctk.CTkLabel(self.scroll_msgs, text="💬\nSelecione um chat para começar", 
                                        font=("Arial", 20), text_color="gray30")
        self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Input Area
        self.input_frame = ctk.CTkFrame(self, height=80, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=15)
        
        self.entry_msg = ctk.CTkEntry(self.input_frame, placeholder_text="Escreva uma mensagem...", 
                                      height=50, corner_radius=25, font=("Arial", 14))
        self.entry_msg.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_msg.bind("<Return>", lambda e: self.send_wrapper())

        self.btn_send = ctk.CTkButton(self.input_frame, text="➤", width=60, height=50, 
                                      corner_radius=25, font=("Arial", 20), command=self.send_wrapper)
        self.btn_send.pack(side="left")

    def send_wrapper(self):
        text = self.entry_msg.get().strip()
        if text:
            self.on_send(text)
            self.entry_msg.delete(0, "end")

    def set_contact(self, name):
        self.header_label.configure(text=f"Conversando com {name}")
        self.empty_label.place_forget()
        for widget in self.scroll_msgs.winfo_children():
            widget.destroy()

    def add_message(self, text, is_me, timestamp, lida, sender_name=""):
        bubble = MessageBubble(self.scroll_msgs, text, sender_name, is_me, timestamp, lida)
        bubble.pack(fill="x")
        # Forçar scroll para o fim
        self.scroll_msgs._parent_canvas.yview_moveto(1.0)

# --- APP PRINCIPAL ---

class ClienteChat(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("APS Chat - Premium Edition")
        self.geometry("1000x750")
        self.minsize(800, 600)

        self.socket = None
        self.username = ""
        self.destinatario = None
        
        self.tela_login()

    def conectar(self):
        try:
            if not self.socket:
                context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
                context.load_verify_locations(CERT_FILE)
                context.check_hostname = False
                
                raw_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.socket = context.wrap_socket(raw_socket, server_hostname=HOST)
                self.socket.connect((HOST, PORT))
            return True
        except Exception as e:
            self.socket = None
            return False

    def send_json(self, data):
        try:
            payload = json.dumps(data).encode('utf-8')
            header = struct.pack('>I', len(payload))
            self.socket.sendall(header + payload)
        except: 
            self.desconectar_limpo()

    def recv_json(self):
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
        except: return None

    def desconectar_limpo(self, msg="Conexão perdida."):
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

    def tela_login(self):
        self.clear()
        frame = ctk.CTkFrame(self, width=400, height=450, corner_radius=20)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(frame, text="APS CHAT", font=("Arial", 32, "bold")).pack(pady=40)
        
        self.entry_user = ctk.CTkEntry(frame, placeholder_text="Usuário", width=300, height=45)
        self.entry_user.pack(pady=10)
        
        self.entry_pass = ctk.CTkEntry(frame, placeholder_text="Senha", show="*", width=300, height=45)
        self.entry_pass.pack(pady=10)

        ctk.CTkButton(frame, text="Entrar", width=300, height=45, font=("Arial", 16, "bold"), command=lambda: self.auth("LOGIN")).pack(pady=20)
        ctk.CTkButton(frame, text="Criar Conta", width=300, height=45, fg_color="transparent", border_width=1, command=lambda: self.auth("CADASTRO")).pack(pady=0)

    def auth(self, acao):
        user = self.entry_user.get().strip()
        senha = self.entry_pass.get().strip()
        if not user or not senha: return

        def task():
            if not self.conectar():
                self.after(0, lambda: self.label_erro("Servidor Offline"))
                return
            self.send_json({"acao": acao, "username": user, "password": senha})
            res = self.recv_json()
            if res and res.get("status") == "sucesso":
                self.username = user
                self.after(0, self.tela_chat)
            else:
                msg = res.get("msg", "Erro") if res else "Erro de rede"
                self.after(0, lambda: self.label_erro(msg))

        threading.Thread(target=task, daemon=True).start()

    def label_erro(self, msg):
        err = ctk.CTkLabel(self, text=msg, text_color="#e74c3c", font=("Arial", 12))
        err.pack(pady=10)
        self.after(3000, err.destroy)

    def tela_chat(self):
        self.clear()
        self.grid_columnconfigure(0, weight=0) 
        self.grid_columnconfigure(1, weight=1) 
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = Sidebar(self, self.username, self.selecionar_contato)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        # Chat Area
        self.chat_area = ChatArea(self, self.enviar_msg)
        self.chat_area.grid(row=0, column=1, sticky="nsew")

        threading.Thread(target=self.loop_recepcao, daemon=True).start()

    def selecionar_contato(self, nome):
        self.destinatario = nome
        self.chat_area.set_contact(nome)
        self.send_json({"acao": "MARCAR_LIDA", "de": nome})
        self.send_json({"acao": "PEDIR_HISTORICO", "com": nome})
        
        # Atualiza seleção na sidebar
        for n, btn in self.sidebar.contact_widgets.items():
            btn.set_selected(n == nome)

    def enviar_msg(self):
        # Chamado via callback da ChatArea
        pass # A lógica está no enviar_msg da ChatArea que chama self.on_send

    def enviar_msg(self, texto):
        if self.destinatario:
            self.send_json({"acao": "ENVIAR_MSG", "para": self.destinatario, "texto": texto})
            self.chat_area.add_message(texto, is_me=True, timestamp=datetime.now().isoformat(), lida=False)

    def loop_recepcao(self):
        while True:
            res = self.recv_json()
            if not res: 
                self.desconectar_limpo()
                break
            
            acao = res.get("acao")
            if acao == "LISTA_USUARIOS":
                self.after(0, lambda: self.sidebar.update_contacts(res.get("dados", []), self.destinatario))
            elif acao == "NOVA_MSG":
                de = res.get("de")
                if de == self.destinatario:
                    self.send_json({"acao": "MARCAR_LIDA", "de": de})
                    self.after(0, lambda: self.chat_area.add_message(res.get("texto"), False, datetime.now().isoformat(), True, de))
                else:
                    self.after(0, lambda: self.sidebar.highlight_contact(de))
            elif acao == "HISTORICO":
                if res.get("com") == self.destinatario:
                    dados = res.get("dados", [])
                    self.after(0, lambda: self.renderizar_historico(dados))
            elif acao == "LIDA_CONFIRMADA":
                if res.get("por") == self.destinatario:
                    # Recarrega histórico para mostrar os ✔
                    self.send_json({"acao": "PEDIR_HISTORICO", "com": self.destinatario})

    def renderizar_historico(self, hist):
        self.chat_area.set_contact(self.destinatario) # Limpa área
        for item in hist:
            de = item["de"]
            txt = item["msg"]
            ts = item["ts"]
            lida = item.get("lida", False)
            self.chat_area.add_message(txt, de == self.username, ts, lida, de)

if __name__ == "__main__":
    app = ClienteChat()
    app.mainloop()
