import json
import sys
import tkinter as tk
from tkinter import messagebox

import pandas as pd
from banco import BancoValidacoes
from projeto import criar_projeto_janela, carregar_projeto
from relatorio import Relatorio
from professor import Professor
from tabulate import tabulate
from utils import Utils

class GUI:
    def __init__(self, root, config, caminho_projeto):
        self.root = root
        self.config = config
        self.caminho_projeto = caminho_projeto

        root.title("Validação de Disciplinas")

        self.data_analise = config["data_analise"]
        self.multiplicador_ch = config["multiplicador_ch"]
        self.percentual_ch = None
        self.percentual_minimo = config["percentual_minimo"]

        # === FRAME PRINCIPAL ===
        main_frame = tk.Frame(root, padx=10, pady=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # === FRAME DO MEIO (DUAS COLUNAS) ===
        middle_frame = tk.Frame(main_frame)
        middle_frame.pack(fill=tk.BOTH, expand=True)

        # === FRAME DA ESQUERDA ===
        left_frame = tk.Frame(middle_frame, padx=5, pady=5)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # === DADOS DO ALUNO ===
        aluno_frame = tk.LabelFrame(left_frame, text="Dados do Aluno", padx=5, pady=5)
        aluno_frame.pack(fill=tk.X, pady=(0, 10))  # Espaço inferior entre seções

        self.txt_dados_aluno = tk.Text(aluno_frame, font=("Menlo", 13), height=7, wrap=tk.WORD)
        self.txt_dados_aluno.pack(fill=tk.BOTH, expand=True)

        self.prereq_ok_var = tk.BooleanVar(value=self.config.get("prereq_ok", False))
        self.chk_prereq_ok = tk.Checkbutton(left_frame, text="Checagem de pré-requisitos OK", anchor="w", variable=self.prereq_ok_var, command=self.on_prereq_toggle)
        self.chk_prereq_ok.pack(fill=tk.X, padx=5, pady=5)

        # === DISCIPLINA ECV ===
        ecv_frame = tk.LabelFrame(left_frame, text="Disciplina ECV", padx=5, pady=5)
        ecv_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_disciplina = tk.Text(ecv_frame, font=("Menlo", 13), height=12, wrap=tk.WORD)
        self.txt_disciplina.pack(fill=tk.BOTH, expand=True)

        # === DISCIPLINA CURSADA ===
        origem_frame = tk.LabelFrame(left_frame, text="Disciplina cursada", padx=10, pady=10)
        origem_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        codigo_nome_frame = tk.Frame(origem_frame)
        codigo_nome_frame.pack(fill=tk.X, pady=5)

        self.lbl_codigo_origem = tk.Label(codigo_nome_frame, text="Código(s):")
        self.lbl_codigo_origem.grid(row=0, column=0, sticky='w', pady=2)
        self.entry_codigo_origem = tk.Entry(codigo_nome_frame)
        self.entry_codigo_origem.grid(row=1, column=0, sticky='ew', pady=2)

        self.lbl_nome_origem = tk.Label(codigo_nome_frame, text="Nome(s):")
        self.lbl_nome_origem.grid(row=0, column=1, sticky='w', pady=2)
        self.entry_nome_origem = tk.Entry(codigo_nome_frame)
        self.entry_nome_origem.grid(row=1, column=1, sticky='ew', pady=2)

        codigo_nome_frame.columnconfigure(0, weight=1)
        codigo_nome_frame.columnconfigure(1, weight=3)

        self.lbl_ementa_origem = tk.Label(origem_frame, text="Ementa(s):")
        self.lbl_ementa_origem.pack(anchor='w')
        self.txt_ementa_cursada = tk.Text(origem_frame, font=("Menlo", 13), height=10, wrap=tk.WORD)
        self.txt_ementa_cursada.pack(fill=tk.BOTH, expand=True)

        # Subframe para organizar em duas colunas
        ch_nota_frame = tk.Frame(origem_frame)
        ch_nota_frame.pack(fill=tk.X, pady=5)

        # Primeira coluna
        self.lbl_ch_origem = tk.Label(ch_nota_frame, text=f"Carga horária (× {self.multiplicador_ch}):")
        self.lbl_ch_origem.grid(row=0, column=0, sticky='w', pady=2)

        self.entry_ch_origem = tk.Entry(ch_nota_frame)
        self.entry_ch_origem.grid(row=1, column=0, sticky='ew', pady=2)
        self.entry_ch_origem.bind("<KeyRelease>", self.validar_carga_horaria)

        # Segunda coluna
        self.lbl_nota = tk.Label(ch_nota_frame, text="Nota:")
        self.lbl_nota.grid(row=0, column=1, sticky='w', pady=2)

        self.entry_nota = tk.Entry(ch_nota_frame)
        self.entry_nota.grid(row=1, column=1, sticky='ew', pady=2)
        self.entry_nota.bind("<KeyRelease>", self.validar_carga_horaria)

        # Expandir colunas igualmente
        ch_nota_frame.columnconfigure(0, weight=1)
        ch_nota_frame.columnconfigure(1, weight=1)

        # === FRAME DA DIREITA ===
        right_frame = tk.Frame(middle_frame, padx=5, pady=5)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        avaliacao_frame = tk.LabelFrame(right_frame, text="Avaliação")
        avaliacao_frame.pack(fill=tk.BOTH, expand=True)

        indicadores_frame = tk.LabelFrame(avaliacao_frame, text="Indicadores")
        indicadores_frame.pack(fill=tk.BOTH, expand=False, padx=5, pady=5)

        self.lbl_resultado_validacao_ch = tk.Label(indicadores_frame, text="")
        self.lbl_resultado_validacao_ch.pack(anchor='w', padx=5)

        self.lbl_disponibilidade_ch = tk.Label(indicadores_frame, text="Utilização da disciplina pelo aluno:")
        self.lbl_disponibilidade_ch.pack(anchor='w', padx=5)
        self.txt_disponibilidade_ch = tk.Text(indicadores_frame, font=("Menlo", 13), height=4, wrap=tk.WORD)
        self.txt_disponibilidade_ch.pack(fill=tk.BOTH, expand=False, padx=5)

        self.lbl_historico = tk.Label(indicadores_frame, text="Histórico de validações da disciplina:")
        self.lbl_historico.pack(anchor='w', padx=5)
        self.txt_historico = tk.Text(indicadores_frame, font=("Menlo", 13), height=3, wrap=tk.WORD)
        self.txt_historico.pack(fill=tk.BOTH, expand=False, padx=5)

        frame_analise_IA = tk.Frame(indicadores_frame)
        frame_analise_IA.pack(anchor='w')
        self.btn_analise_IA = tk.Button(frame_analise_IA, text="Comparar ementas com ChatGPT", command=self.compara_ementas_com_IA)
        self.btn_analise_IA.pack(anchor='w', padx=5)
        self.txt_resultado_IA = tk.Text(frame_analise_IA, font=("Menlo", 13), height=5, wrap=tk.WORD)
        self.txt_resultado_IA.pack(fill=tk.BOTH, expand=False, padx=5)

        # Campo: Professor Avaliador
        self.lbl_professor = tk.Label(avaliacao_frame, text="Professor avaliador:")
        self.lbl_professor.pack(anchor='w', padx=5)
        self.entry_professor = tk.Entry(avaliacao_frame)
        self.entry_professor.pack(fill=tk.X, expand=False, padx=5)

        # Campo: Observações
        self.lbl_obs = tk.Label(avaliacao_frame, text="Observações:")
        self.lbl_obs.pack(anchor='w', padx=5)
        self.txt_obs = tk.Text(avaliacao_frame, font=("Menlo", 13), height=5, wrap=tk.WORD)
        self.txt_obs.pack(fill=tk.BOTH, expand=False, padx=5)

        self.lbl_decisao = tk.Label(avaliacao_frame, text="Decisão:")
        self.lbl_decisao.pack(anchor='w', padx=5)
        self.var_decisao = tk.StringVar()
        opcoes = [
            "Deferido",
            "Deferido com espera de cumprimento de pré-requisito",
            "Deferido com pendência (ver observações)",
            "Indeferido por carga horária insuficiente",
            "Indeferido por conteúdo incompatível",
            "Indeferido por outros motivos (ver observações)"
        ]
        for texto in opcoes:
            tk.Radiobutton(avaliacao_frame, text=texto, variable=self.var_decisao, value=texto).pack(anchor='w', padx=5)

        # Campo: Já validadas
        validadas_frame = tk.LabelFrame(avaliacao_frame, text="Disciplinas já validadas nesta matrícula:")
        validadas_frame.pack(side=tk.BOTTOM, anchor='w', padx=5, pady=5)
        self.txt_validadas = tk.Text(validadas_frame, font=("Menlo", 13), height=4, wrap=tk.WORD)
        self.txt_validadas.pack(fill=tk.BOTH, expand=False, padx=5)

        # === BOTÕES DE NAVEGAÇÃO E RELATÓRIO ===
        button_frame = tk.Frame(right_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))

        # Botão de relatório à esquerda
        self.btn_relatorio = tk.Button(button_frame, text="Gerar relatório", command=self.gerar_relatorio)
        self.btn_relatorio.pack(side=tk.LEFT, padx=5)

        # Checkbox "Incluir e-mails" ao lado
        self.btn_gerar_emails = tk.Button(button_frame, text="Gerar e-mails", command=self.gerar_emails)
        self.btn_gerar_emails.pack(side=tk.LEFT, padx=5)

        # Contador centralizado
        self.lbl_contador = tk.Label(button_frame, text="")
        self.lbl_contador.pack(side=tk.LEFT, expand=True)

        # Navegação à direita
        nav_frame = tk.Frame(button_frame)
        nav_frame.pack(side=tk.RIGHT)

        #img_anterior = Image.open("../figuras/anterior.png")
        #img_anterior = img_anterior.resize((24, 24), Image.Resampling.LANCZOS)
        #self.icon_anterior = ImageTk.PhotoImage(img_anterior)
        #self.btn_anterior = tk.Button(nav_frame, image=self.icon_anterior, text="Anterior", compound="left", command=self.anterior)
        self.btn_anterior = tk.Button(nav_frame, text="Anterior", command=self.anterior)
        self.btn_anterior.pack(side=tk.LEFT, padx=5)

        #img_proxima = Image.open("../figuras/proxima.png")
        #img_proxima = img_proxima.resize((24, 24), Image.Resampling.LANCZOS)
        #self.icon_proxima = ImageTk.PhotoImage(img_proxima)
        #self.btn_proxima = tk.Button(nav_frame, image=self.icon_proxima, text="Próxima", compound="right", command=self.proxima)
        self.btn_proxima = tk.Button(nav_frame, text="Próxima", command=self.proxima)
        self.btn_proxima.pack(side=tk.LEFT, padx=5)

        # === INICIALIZAÇÃO ===
        self.df = pd.read_csv(self.config["arquivo_csv"], sep=";")
        print(tabulate(self.df, headers='keys', tablefmt='grid'))

        duplicados = self.df[self.df.duplicated(subset=[self.df.columns[1]], keep=False)]
        if not duplicados.empty:
            print(duplicados)
            messagebox.showwarning(
                "Duplicatas encontradas",
                f"Foram encontradas duplicações na coluna '{self.df.columns[1]}'.\n\n"
                f"Por favor, corrija e faça as fusões no arquivo de relações antes de continuar."
            )
            sys.exit()

        self.total_disciplinas = self.df.shape[0]
        self.instituicao_origem = self.config["aluno_instituicao"]

        self.banco = BancoValidacoes()

        self.conta = 0
        self.carrega_dados_aluno()
        self.mostra_disciplina()

    def carrega_dados_aluno(self):
        texto = f"Nome: {self.config["aluno_nome"]}\n"
        texto += f"CPF: {self.config["aluno_cpf"]}\n"
        texto += f"Instituição de origem: {self.instituicao_origem}\n"
        texto += f"Matrícula na UFSC: {self.config["aluno_matricula"]}\n"
        texto += f"E-mail: {self.config["aluno_email"]}\n"
        texto+= f"Data da análise: {self.data_analise}\n"
        solicitacoes_anteriores = self.banco.pega_solicitacoes_anteriores(self.config["aluno_matricula"], self.data_analise)
        sol_ant_str = "nenhuma" if solicitacoes_anteriores is None else solicitacoes_anteriores
        texto += f"Solicitações anteriores: {sol_ant_str}"
        self.txt_dados_aluno.delete(1.0, tk.END)
        self.txt_dados_aluno.insert(tk.END, texto)

    def mostra_disciplina(self):
        #print(self.conta)
        if not (0 <= self.conta < self.total_disciplinas):
            print("ERRO no conta")
            sys.exit()

        codigo_ecv = self.df.iloc[self.conta]["ecv"].strip()
        codigo_origem = str(self.df.iloc[self.conta]["cursada"]).strip()

        #print("codigo_ecv = %s" % codigo_ecv)
        #print("codigo_origem = %s" % codigo_origem)

        self.entry_codigo_origem.delete(0, tk.END)
        self.entry_codigo_origem.insert(0, codigo_origem)

        self.txt_disciplina.delete(1.0, tk.END)
        self.entry_nome_origem.delete(0, tk.END)
        self.txt_ementa_cursada.delete("1.0", tk.END)
        self.entry_ch_origem.delete(0, tk.END)
        self.var_decisao.set("")
        self.entry_nota.delete(0, tk.END)
        self.txt_disponibilidade_ch.delete("1.0", tk.END)
        self.txt_historico.delete("1.0", tk.END)
        self.txt_resultado_IA.delete("1.0", tk.END)
        self.entry_professor.delete(0, tk.END)
        self.txt_obs.delete("1.0", tk.END)

        self.txt_validadas.delete("1.0", tk.END)
        validadas = self.banco.pega_validadas(self.config["aluno_matricula"], "codigo_ecv")
        self.txt_validadas.insert("1.0", ", ".join([item[0] for item in validadas]))

        dados_disciplina = self.banco.pega_dados_disciplina(codigo_ecv)
        if not dados_disciplina:
            self.txt_disciplina.insert(tk.END, f"Disciplina {codigo_ecv} não existe no currículo ECV/UFSC.")
            self.txt_obs.insert(tk.END, f"Disciplina {codigo_ecv} não existe no currículo ECV/UFSC.")
            self.var_decisao.set("Indeferido por outros motivos (ver observações)")
            self.lbl_contador.config(text=f"Disciplina {self.conta+1} de {self.total_disciplinas}")
            return

        codigos, titulos, ementas, tipos, chs, total_ch, equivalencias, pre_requisitos = dados_disciplina
        self.carga_horaria_ecv = total_ch
        self.ementa_ecv = ementas

        texto_ecv = "%s - %s\n\nEmenta: %s\n\nTipo: %s\nCarga horária (ha): %s\nEquivalências: %s\nPré-requisitos: %s" % (codigos, titulos, ementas, tipos, chs, equivalencias, pre_requisitos)
        self.txt_disciplina.insert(tk.END, texto_ecv)

        nome_origem = ementa_origem = ch_origem = decisao = nota = professor_avaliador = observacoes = comparacao_ia = None
        dados = self.banco.carregar_validacao(self.config["aluno_matricula"], self.data_analise, codigo_ecv, codigo_origem)
        if dados:
            nome_origem, ementa_origem, ch_origem, decisao, nota, professor_avaliador, observacoes, comparacao_ia = dados

        nome_db = ementa_db = ch_db = None
        dados_existentes = self.banco.pega_nome_ementa_ch_existente(codigo_origem)
        if dados_existentes:
            nome_db, ementa_db, ch_db = dados_existentes

        dados_mesmo_codigo = self.banco.pega_dados_mesmo_codigo(codigo_origem)
        if dados_mesmo_codigo:
            nome_db, ementa_db, ch_db = dados_mesmo_codigo
            observacoes = "Mesmo código." if observacoes is None else observacoes
            decisao = "Deferido" if self.var_decisao.get() == '' else self.var_decisao.get()

        self.entry_nome_origem.insert(0, nome_origem or nome_db or "")
        self.txt_ementa_cursada.insert("1.0", ementa_origem or ementa_db or "")
        self.entry_ch_origem.insert(0, str(ch_origem or ch_db or ""))

        self.var_decisao.set(decisao)

        if nota is not None:
            self.entry_nota.insert(0, str(nota))

        if professor_avaliador:
            self.entry_professor.insert(0, professor_avaliador)

        if observacoes:
            self.txt_obs.insert("1.0", observacoes)

        if comparacao_ia:
            self.txt_resultado_IA.insert("1.0", comparacao_ia)

        disponibilidade_ch = self.banco.pega_disponibilidade_ch(self.config["aluno_matricula"], codigo_origem, codigo_ecv)
        self.txt_disponibilidade_ch.insert("1.0", disponibilidade_ch)
        self.percentual_ch = None

        historico = self.banco.pega_historico(codigo_ecv, codigo_origem)
        if historico:
            self.txt_historico.insert("1.0", historico.replace(" para ", " → "))
        else:
            self.txt_historico.insert("1.0", "Sem registro no banco.")


        self.lbl_contador.config(text=f"Disciplina {self.conta+1} de {self.total_disciplinas}")

        self.root.after_idle(self.validar_carga_horaria)


    def validar_carga_horaria(self, event=None):
        try:
            ch_origem = sum(float(x) for x in self.entry_ch_origem.get().split(","))
            self.lbl_ch_origem.config(text=f"Carga horária (× {self.multiplicador_ch}) = {ch_origem}")

            ch_ecv = float(self.carga_horaria_ecv)

            self.percentual_ch = (ch_origem * self.multiplicador_ch / ch_ecv) * 100
            texto_resultado = f"{self.percentual_ch:.1f}% da carga exigida."

            if self.percentual_ch >= self.percentual_minimo:
                self.lbl_resultado_validacao_ch.config(text=texto_resultado + " OK ✅", fg="green")
            else:
                self.lbl_resultado_validacao_ch.config(text=texto_resultado + " Insuficiente ❌", fg="red")

            nota = sum(float(c) * float(n) for c, n in zip(self.entry_ch_origem.get().split(","), self.entry_nota.get().split(","))) / ch_origem
            self.lbl_nota.config(text=f"Nota = {nota:.1f}")

        except ValueError:
            self.lbl_resultado_validacao_ch.config(text="Valor inválido.", fg="orange")
            self.lbl_ch_origem.config(text=f"Carga horária (× {self.multiplicador_ch}) = ??")

            self.lbl_nota.config(text=f"Nota = ??")


    def salvar_validacao_atual(self):
        codigo_ecv = self.df.iloc[self.conta]["ecv"].strip()
        codigo_origem = str(self.df.iloc[self.conta]["cursada"]).strip()

        ementa_origem = self.txt_ementa_cursada.get("1.0", tk.END).strip()
        ementa_origem = ementa_origem or None

        nome_origem = self.entry_nome_origem.get().strip()
        nome_origem = nome_origem or None

        ch_origem = self.entry_ch_origem.get()

        decisao = self.var_decisao.get()

        nota = self.entry_nota.get()

        professor_avaliador = self.entry_professor.get().strip()
        professor_avaliador = professor_avaliador or None
        observacoes = self.txt_obs.get("1.0", tk.END).strip()
        observacoes = observacoes or None
        comparacao_ia = self.txt_resultado_IA.get("1.0", tk.END).strip()
        comparacao_ia = comparacao_ia or None

        self.banco.salvar_validacao(self.config["aluno_nome"], self.config["aluno_matricula"], self.data_analise, self.conta, codigo_ecv, self.instituicao_origem, codigo_origem, nome_origem, ementa_origem, ch_origem, self.percentual_ch, decisao, nota, professor_avaliador, observacoes, comparacao_ia)


    def proxima(self):
        self.salvar_validacao_atual()
        if self.conta < self.total_disciplinas - 1:
            self.conta += 1
        self.mostra_disciplina()
        self.lbl_resultado_validacao_ch.config(text="", fg="blue")

    def anterior(self):
        self.salvar_validacao_atual()
        if self.conta > 0:
            self.conta -= 1
        self.mostra_disciplina()
        self.lbl_resultado_validacao_ch.config(text="", fg="blue")

    def gerar_relatorio(self):
        if not self.prereq_ok_var.get():
            messagebox.showwarning(title="Pré-requisitos não verificados", message="A checagem de pré-requisitos ainda não foi feita.\n\n" "Finalize essa etapa antes de gerar o relatório.")
            return
        self.salvar_validacao_atual()
        Relatorio(self.config["aluno_nome"], self.config["aluno_cpf"], self.instituicao_origem, self.multiplicador_ch, self.config["aluno_matricula"], self.config["aluno_email"], self.data_analise)


    def gerar_emails(self):

        mails_automaticos = True
        if sys.platform != "darwin":
            messagebox.showinfo(
                "Envio de e-mails",
                "Envio automático de e-mail está disponível apenas no macOS.\n"
                f"Envie depois manualmente os arquivos gerados aos professores."
            )
            mails_automaticos = False

        print("")
        professores = [item[0] for item in self.banco.pega_lista_professores(self.config["aluno_matricula"], self.data_analise)]
        print(professores)
        for professor in professores:
            Professor(professor, self.config["aluno_nome"], self.config["aluno_matricula"], self.data_analise, self.instituicao_origem, self.multiplicador_ch, mails_automaticos)


    def compara_ementas_com_IA(self):
        codigo_ecv = self.df.iloc[self.conta]["ecv"].strip()
        dados_disciplina = self.banco.pega_dados_disciplina(codigo_ecv)
        codigos, titulos, ementas, tipos, chs, total_ch, equivalencias, pre_requisitos = dados_disciplina
        dados_ecv = "%s - %s" % (codigos, ementas)
        dados_origem = "%s - %s" % (self.entry_nome_origem.get().strip(), self.txt_ementa_cursada.get("1.0", tk.END).strip())
        Utils.compara_ementas_com_IA(dados_ecv, dados_origem)
        self.txt_resultado_IA.delete("1.0", tk.END)
        self.txt_resultado_IA.insert(tk.END, Utils.compara_ementas_com_IA(dados_ecv, dados_origem))

    def on_prereq_toggle(self):
        self.config["prereq_ok"] = self.prereq_ok_var.get()
        with open(self.caminho_projeto, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":

    def iniciar_gui_com_projeto(config, caminho):
        # fecha janela inicial
        janela_inicial.destroy()

        # carrega a GUI principal com o projeto
        root = tk.Tk()
        gui = GUI(root, config, caminho)  # você terá que adaptar a GUI para aceitar `config`
        try:
            root.call('wm', 'attributes', '.', '-topmost', '1')
            root.call('wm', 'attributes', '.', '-topmost', '0')
        except:
            pass
        root.mainloop()


    # janela inicial
    janela_inicial = tk.Tk()
    janela_inicial.title("Projeto de Validação")

    frame = tk.Frame(janela_inicial, padx=20, pady=20)
    frame.pack()

    tk.Label(frame, text="Escolha uma opção para iniciar:").pack(pady=10)


    def acao_criar():
        def ao_salvar_projeto(config, caminho):
            if config:
                iniciar_gui_com_projeto(config, caminho)
        criar_projeto_janela(janela_inicial, callback=ao_salvar_projeto)


    def acao_abrir():
        resultado = carregar_projeto()
        if resultado:
            config, caminho = resultado
            iniciar_gui_com_projeto(config, caminho)


    tk.Button(frame, text="Criar novo projeto", command=acao_criar, width=25).pack(pady=5)
    tk.Button(frame, text="Abrir projeto existente", command=acao_abrir, width=25).pack(pady=5)

    janela_inicial.lift()  # Traz a janela para frente da pilha do gerenciador de janelas
    janela_inicial.attributes('-topmost', True)  # Torna a janela sempre no topo
    janela_inicial.after(100, lambda: janela_inicial.focus_force())  # força o foco
    janela_inicial.after(100, lambda: janela_inicial.attributes('-topmost', False))  # Remove o 'always on top' após 500ms

    janela_inicial.mainloop()


