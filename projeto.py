
import customtkinter as ctk
import sqlite3
from tkinter import messagebox

# ============================================================================
# 1. MODEL & PERSISTÊNCIA (Database Wrapper)
# ============================================================================
class TaskRepository:
    def __init__(self, db_name="todo_app.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_table()

    def create_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                priority TEXT,
                is_done INTEGER DEFAULT 0
            )
        ''')
        self.conn.commit()

    def add_task(self, title, description, priority):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)",
                       (title, description, priority))
        self.conn.commit()

    def get_tasks(self):
        cursor = self.conn.cursor()
        # Ordena: Pendentes primeiro, depois por prioridade (Gambiarra alfabética: Alta < Baixa < Média, mas serve para o exemplo)
        cursor.execute("SELECT * FROM tasks ORDER BY is_done ASC, id DESC")
        return cursor.fetchall()

    def toggle_done(self, task_id, current_status):
        new_status = 0 if current_status else 1
        cursor = self.conn.cursor()
        cursor.execute("UPDATE tasks SET is_done = ? WHERE id = ?", (new_status, task_id))
        self.conn.commit()

    def delete_task(self, task_id):
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        self.conn.commit()

    def close(self):
        self.conn.close()

# ============================================================================
# 2. VIEW & CONTROLLER (Interface Gráfica)
# ============================================================================

class ToDoApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configurações da Janela
        self.title("Gerenciador de Tarefas")
        self.geometry("500x700")
        ctk.set_appearance_mode("System")  # Dark/Light mode automático
        ctk.set_default_color_theme("blue")

        # Inicializa o Banco de Dados
        self.db = TaskRepository()

        # Layout Principal
        self._setup_ui()
        self.refresh_task_list()

    def _setup_ui(self):
        # --- Cabeçalho ---
        self.header_frame = ctk.CTkFrame(self, height=60, corner_radius=0)
        self.header_frame.pack(fill="x", side="top")
       
        self.lbl_title = ctk.CTkLabel(self.header_frame, text="Minhas Tarefas",
                                      font=("Roboto Medium", 24))
        self.lbl_title.pack(pady=15)

        # --- Área de Listagem (Scroll) ---
        self.scroll_frame = ctk.CTkScrollableFrame(self, width=480, height=500)
        self.scroll_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # --- Área de Cadastro Rápido (Footer) ---
        self.footer_frame = ctk.CTkFrame(self, height=150)
        self.footer_frame.pack(fill="x", side="bottom", padx=10, pady=10)

        # Inputs
        self.entry_title = ctk.CTkEntry(self.footer_frame, placeholder_text="Título da Tarefa")
        self.entry_title.grid(row=0, column=0, padx=10, pady=10, sticky="ew", columnspan=2)

        self.entry_desc = ctk.CTkEntry(self.footer_frame, placeholder_text="Descrição curta")
        self.entry_desc.grid(row=1, column=0, padx=10, pady=5, sticky="ew")

        # Dropdown de Prioridade
        self.priority_var = ctk.StringVar(value="Média")
        self.combo_priority = ctk.CTkComboBox(self.footer_frame,
                                              values=["Alta", "Média", "Baixa"],
                                              variable=self.priority_var,
                                              width=120)
        self.combo_priority.grid(row=1, column=1, padx=10, pady=5)

        # Botão Adicionar
        self.btn_add = ctk.CTkButton(self.footer_frame, text="Adicionar Tarefa +",
                                     command=self.add_task_action,
                                     fg_color="#2CC985", hover_color="#229A65") # Verde Material
        self.btn_add.grid(row=2, column=0, columnspan=2, pady=15, padx=10, sticky="ew")

        # Configuração de Grid do Footer
        self.footer_frame.grid_columnconfigure(0, weight=1)

    # --- Lógica de UI (Renderização dos Cards) ---
    def refresh_task_list(self):
        # Limpa a lista atual
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()

        tasks = self.db.get_tasks()

        if not tasks:
            lbl_empty = ctk.CTkLabel(self.scroll_frame, text="Nenhuma tarefa pendente! \nAdicione uma abaixo.", text_color="gray")
            lbl_empty.pack(pady=50)
            return

        for task in tasks:
            self.create_task_card(task)

    def create_task_card(self, task):
        # task = (id, title, desc, priority, is_done)
        t_id, t_title, t_desc, t_prio, t_done = task
       
        # Cores baseadas na prioridade
        prio_colors = {
            "Alta": "#E53935",   # Vermelho
            "Média": "#FB8C00",  # Laranja
            "Baixa": "#43A047"   # Verde
        }
        border_color = prio_colors.get(t_prio, "gray")
       
        # Estilo se estiver concluída
        card_fg = "#2b2b2b" if not t_done else "#1a1a1a"
        text_color = "white" if not t_done else "gray"
        title_font = ("Roboto Medium", 16) if not t_done else ("Roboto Medium", 16, "overstrike")

        # Container do Card
        card = ctk.CTkFrame(self.scroll_frame, fg_color=card_fg,
                            border_width=2, border_color=border_color, corner_radius=10)
        card.pack(fill="x", pady=5, padx=5)

        # Checkbox (Concluir)
        check_var = ctk.IntVar(value=t_done)
        chk = ctk.CTkCheckBox(card, text="", variable=check_var, width=20,
                              command=lambda id=t_id, s=t_done: self.toggle_task_action(id, s))
        chk.pack(side="left", padx=10)

        # Informações (Título e Descrição)
        info_frame = ctk.CTkFrame(card, fg_color="transparent")
        info_frame.pack(side="left", fill="both", expand=True, pady=5)
       
        lbl_t = ctk.CTkLabel(info_frame, text=t_title, font=title_font, text_color=text_color, anchor="w")
        lbl_t.pack(fill="x")
       
        if t_desc:
            lbl_d = ctk.CTkLabel(info_frame, text=t_desc, font=("Arial", 12), text_color="gray", anchor="w")
            lbl_d.pack(fill="x")

        # Badge de Prioridade
        lbl_prio = ctk.CTkLabel(card, text=t_prio, text_color=border_color, font=("Arial", 10, "bold"))
        lbl_prio.pack(side="right", padx=10)

        # Botão Deletar
        btn_del = ctk.CTkButton(card, text="X", width=30, height=30,
                                fg_color="transparent", hover_color="#C62828", text_color="#E53935",
                                command=lambda id=t_id: self.delete_task_action(id))
        btn_del.pack(side="right", padx=5)

    # --- Ações do Controller ---
    def add_task_action(self):
        title = self.entry_title.get()
        desc = self.entry_desc.get()
        prio = self.priority_var.get()

        if not title:
            messagebox.showwarning("Atenção", "O título da tarefa é obrigatório!")
            return

        self.db.add_task(title, desc, prio)
       
        # Limpar campos
        self.entry_title.delete(0, "end")
        self.entry_desc.delete(0, "end")
        self.refresh_task_list()

    def toggle_task_action(self, task_id, current_status):
        self.db.toggle_done(task_id, current_status)
        self.refresh_task_list()

    def delete_task_action(self, task_id):
        confirm = messagebox.askyesno("Confirmar", "Deseja realmente excluir esta tarefa?")
        if confirm:
            self.db.delete_task(task_id)
            self.refresh_task_list()

if __name__ == "__main__":
    app = ToDoApp()
    app.mainloop()
