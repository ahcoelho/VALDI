import tkinter as tk
from tkinter import filedialog, messagebox
import json
import os
import datetime
from utils import Utils

# =========================================================================================

def criar_projeto_janela(parent=None, callback=None):
    def selecionar_csv():
        caminho = filedialog.askopenfilename(
            title="Selecionar arquivo CSV de relacionamentos",
            initialdir=Utils.get_projects_dir(),
            filetypes=[("Arquivos CSV", "*.csv")]
        )
        if caminho:
            entry_csv.delete(0, tk.END)
            entry_csv.insert(0, caminho)

    def salvar_projeto():
        # Coleta os dados
        arquivo_csv = entry_csv.get().strip()
        data = entry_data.get().strip()
        nome = entry_nome.get().strip()
        matricula = entry_matricula.get().strip()
        instituicao = entry_instituicao.get().strip()
        email = entry_email.get().strip()
        cpf = entry_cpf.get().strip()

        try:
            multiplicador = float(entry_multiplicador.get().replace(",", "."))
            percentual = float(entry_percentual.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Erro", "Multiplicador e percentual devem ser números.")
            return

        if not os.path.isfile(arquivo_csv):
            messagebox.showerror("Erro", "Caminho do arquivo CSV inválido.")
            return

        try:
            datetime.datetime.strptime(data, "%d/%m/%Y")
        except ValueError:
            messagebox.showerror("Erro", "Data inválida. Use o formato dd/mm/aaaa.")
            return

        if not nome or not instituicao:
            messagebox.showerror("Erro", "Nome e instituição de origem devem ser preenchidos.")
            return

        # Pergunta onde salvar o .vld
        caminho = filedialog.asksaveasfilename(
            title="Salvar arquivo de projeto",
            initialdir=Utils.get_projects_dir(),
            defaultextension=".vld",
            filetypes=[("Projeto de Validação", "*.vld")]
        )
        if not caminho:
            return

        # Monta os dados
        projeto = {
            "arquivo_csv": arquivo_csv,
            "data_analise": data,
            "multiplicador_ch": multiplicador,
            "percentual_minimo": percentual,
            "aluno_nome": nome,
            "aluno_matricula": matricula,
            "aluno_instituicao": instituicao,
            "aluno_email": email,
            "aluno_cpf": cpf,
            "prereq_ok": False
        }

        # Salva
        try:
            with open(caminho, 'w', encoding='utf-8') as f:
                json.dump(projeto, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Projeto salvo", f"Arquivo salvo com sucesso:\n{caminho}")
            janela.destroy()
            if callback:
                callback(projeto, caminho)
        except Exception as e:
            messagebox.showerror("Erro ao salvar projeto", str(e))

    # Janela
    janela = tk.Toplevel(parent)
    janela.title("Criar novo projeto")
    janela.grab_set()
    janela.geometry("800x400")
    janela.resizable(False, False)

    frame = tk.Frame(janela, padx=10, pady=10)
    frame.pack(fill=tk.BOTH, expand=True)

    # CSV
    tk.Label(frame, text="Arquivo de relações (CSV):").grid(row=0, column=0, sticky="w")
    entry_csv = tk.Entry(frame, width=50)
    entry_csv.grid(row=0, column=1, sticky="we")
    btn_csv = tk.Button(frame, text="Selecionar", command=selecionar_csv)
    btn_csv.grid(row=0, column=2, padx=(5, 0))

    # Data
    tk.Label(frame, text="Data do procedimento (dd/mm/aaaa):").grid(row=1, column=0, sticky="w", pady=(10, 0))
    entry_data = tk.Entry(frame)
    entry_data.insert(0, datetime.date.today().strftime("%d/%m/%Y"))
    entry_data.grid(row=1, column=1, columnspan=2, sticky="we", pady=(10, 0))

    # Dados do aluno
    tk.Label(frame, text="Nome do aluno:").grid(row=2, column=0, sticky="w", pady=(10, 0))
    entry_nome = tk.Entry(frame)
    entry_nome.grid(row=2, column=1, columnspan=2, sticky="we", pady=(10, 0))

    tk.Label(frame, text="Matrícula:").grid(row=3, column=0, sticky="w")
    entry_matricula = tk.Entry(frame)
    entry_matricula.grid(row=3, column=1, columnspan=2, sticky="we")

    tk.Label(frame, text="Instituição de origem:").grid(row=4, column=0, sticky="w")
    entry_instituicao = tk.Entry(frame)
    entry_instituicao.grid(row=4, column=1, columnspan=2, sticky="we")

    tk.Label(frame, text="E-mail:").grid(row=5, column=0, sticky="w")
    entry_email = tk.Entry(frame)
    entry_email.grid(row=5, column=1, columnspan=2, sticky="we")

    tk.Label(frame, text="CPF:").grid(row=6, column=0, sticky="w")
    entry_cpf = tk.Entry(frame)
    entry_cpf.grid(row=6, column=1, columnspan=2, sticky="we")

    # Multiplicador
    tk.Label(frame, text="Multiplicador CH:").grid(row=7, column=0, sticky="w", pady=(10, 0))
    entry_multiplicador = tk.Entry(frame)
    entry_multiplicador.insert(0, "1.0")
    entry_multiplicador.grid(row=7, column=1, columnspan=2, sticky="we", pady=(10, 0))

    # Percentual
    tk.Label(frame, text="Percentual mínimo (%):").grid(row=8, column=0, sticky="w", pady=(10, 0))
    entry_percentual = tk.Entry(frame)
    entry_percentual.insert(0, "100")
    entry_percentual.grid(row=8, column=1, columnspan=2, sticky="we", pady=(10, 0))

    # Botão salvar
    btn_salvar = tk.Button(frame, text="Salvar projeto", command=salvar_projeto)
    btn_salvar.grid(row=9, column=1, columnspan=2, pady=20)

    frame.columnconfigure(1, weight=1)


def carregar_projeto():
    try:
        caminho = filedialog.askopenfilename(
            title="Abrir projeto de validação",
            initialdir=Utils.get_projects_dir(),
            filetypes=[("Projeto de Validação", "*.vld")]
        )
        if not caminho:
            return None
        with open(caminho, 'r', encoding='utf-8') as f:
            return json.load(f), caminho
    except Exception as e:
        messagebox.showerror("Erro ao carregar projeto", str(e))
        return None
