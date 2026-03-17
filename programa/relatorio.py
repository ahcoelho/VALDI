import codecs
import glob
import os
from pathlib import Path

from utils import Utils
from banco import BancoValidacoes

import locale
try:
    locale.setlocale(locale.LC_ALL, "pt_BR.UTF-8")
except locale.Error:
    pass


class Relatorio:

    def __init__(self, aluno, cpf, instituicao_origem, multiplicador_ch, matricula_ufsc, e_mail, data_analise):

        banco = BancoValidacoes()

        # Saída: tudo em Downloads/VALDI
        out_dir = Utils.pasta_downloads_valdi()
        out_dir.mkdir(parents=True, exist_ok=True)

        # Caminhos FIXOS do repositório (assets)
        preambulo_path, figuras_dir = self._resolve_assets_paths()

        base = f"relatorio_{Utils.detox(aluno)}"
        tex_path = out_dir / f"{base}.tex"

        # LaTeX: use \detokenize para paths absolutos (lida melhor com caracteres especiais)
        preambulo_tex = self._latex_detokenize_path(preambulo_path)
        figuras_tex_dir = self._latex_detokenize_dir(figuras_dir)

        with codecs.open(str(tex_path), "w", "utf-8") as out_tex:
            out_tex.write("\\documentclass[10pt]{article}\n")
            out_tex.write(f"\\input{{{preambulo_tex}}}\n")
            out_tex.write(f"\\graphicspath{{{{{figuras_tex_dir}}}}}\n")
            out_tex.write("\\begin{document}\n")
            out_tex.write("\\pagestyle{fancy}\n")
            out_tex.write("\\begin{center}\n")
            out_tex.write("\\begin{large}\n")
            out_tex.write("{\\Large\\textbf{Relatório de validação de disciplinas}}\n")
            out_tex.write("\\end{large}\n")
            out_tex.write("\\end{center}\n\n")
            out_tex.write("\\textbf{Aluno(a):} %s\\\\\n" % aluno)
            out_tex.write(
                "\\textbf{CPF:} %s \\hspace{1cm} \\textbf{Matrícula:} %s \\hspace{1cm} \\textbf{E-mail:} %s\\\\\n"
                % (cpf, matricula_ufsc, e_mail.replace("_", "\\_"))
            )
            out_tex.write("\\textbf{Instituição de origem:} %s\\\\\n" % instituicao_origem)

            multiplicador_ch_str = "" if multiplicador_ch is None else locale.format_string("%0.2f", multiplicador_ch)
            out_tex.write("\\textbf{Fator de carga horária:} %s\\\\\n" % multiplicador_ch_str)
            out_tex.write("\\textbf{Data da análise:} %s\\\\\n" % data_analise)

            solicitacoes_anteriores = banco.pega_solicitacoes_anteriores(matricula_ufsc, data_analise)
            sol_ant_str = "nenhuma" if solicitacoes_anteriores is None else solicitacoes_anteriores
            out_tex.write("\\textbf{Solicitações anteriores:} %s\n\n" % sol_ant_str)

            if banco.tem_espera_prereq(matricula_ufsc, data_analise):
                out_tex.write("\\vspace{0.5cm}\n")
                out_tex.write("{\\color{red}{\\textbf{Disciplinas deferidas com espera de cumprimento de pré-requisito.} Ao cumprir o pré-requisito, a validação não ocorre automaticamente no CAGR. Deve ser apresentado este formulário assinado junto com o histórico escolar na Coordenação do Curso para a validação.}}\n")
                out_tex.write("\n")

            dados_validacoes = banco.pegar_validacoes_pedido(matricula_ufsc, data_analise)

            out_tex.write("\\vspace{0.5cm}\n")
            out_tex.write("{\\Large\\textbf{Tabela resumo do resultado}}\n\n")
            out_tex.write("\\begin{longtable}{|l|l|}\n")
            out_tex.write("\\hline\n")
            out_tex.write("\\textbf{Código ECV} & \\textbf{Resultado}\\\\\n")
            out_tex.write("\\hline\\hline\n")
            out_tex.write("\\endfirsthead\n")
            out_tex.write("\\hline\n")
            out_tex.write("\\textbf{Código ECV} & \\textbf{Resultado}\\\\\n")
            out_tex.write("\\hline\\hline\n")
            out_tex.write("\\multicolumn{2}{|l|}{{... continuação}} \\\\ \\hline \\hline \\endhead\n")
            out_tex.write("\\hline \\hline \\multicolumn{2}{|r|}{{Continua na próxima página...}} \\\\ \\hline \\endfoot\n")
            out_tex.write("\\endlastfoot\n")

            for item in dados_validacoes:
                figura = self.pega_figura(item[6])
                out_tex.write(
                    "%s & \\raisebox{-0.2\\height}{\\includegraphics[height=0.5cm]{%s}} %s\\\\\\hline\n"
                    % (item[0], figura, item[6])
                )
            out_tex.write("\\end{longtable}\n")

            out_tex.write("{\\Large\\textbf{Detalhamento}}\n")

            for linha in dados_validacoes:

                codigos_ecv, cod_origem, nome_origem, ementa_origem, ch_origem, perc_ch, decisao, nota, avaliador, obs = linha

                nome_origem_str = nome_origem if nome_origem is not None else "????"
                soma_ch_origem = sum(float(x) for x in ch_origem.split(",")) if ch_origem not in (None, "") else None
                ch_origem_str = "" if ch_origem is None else ch_origem.replace(" ", "").replace(",", " + ") if ch_origem != "" else "????"

                if soma_ch_origem is None or multiplicador_ch is None:
                    ch_convertida_str = "????"
                else:
                    ch_convertida_str = locale.format_string("%0.2f", (soma_ch_origem * float(multiplicador_ch)))

                perc_ch_str = "" if perc_ch is None else locale.format_string("%0.2f", perc_ch)

                if nota not in (None, "", "V") and soma_ch_origem is not None and ch_origem not in (None, ""):
                    nota_str = (r"$\frac{" + " + ".join(
                        f"({c.strip()} \\times {n.strip()})" for c, n in zip(ch_origem.split(","), nota.split(","))
                    ) + r"}{%0.1f}$" % soma_ch_origem)
                    nota_num = sum(float(c) * float(n) for c, n in zip(ch_origem.split(","), nota.split(","))) / soma_ch_origem
                else:
                    nota_str = ""
                    nota_num = None

                ementa_origem_str = ementa_origem if ementa_origem is not None else "????"
                avaliador_str = f"{avaliador} (segue anexo documento com o parecer)" if avaliador is not None else "Coordenação ECV"
                obs_str = obs.replace("%", "\\%") if obs is not None else "nenhuma"
                figura = self.pega_figura(decisao)

                titulos = ementas = tipos = chs = equivalencias = pre_requisitos = "????"
                try:
                    _, titulos, ementas, tipos, chs, _, equivalencias, pre_requisitos = banco.pega_dados_disciplina(codigos_ecv)
                except Exception:
                    pass

                out_tex.write("\\vspace{0.5cm}\n")
                out_tex.write("\\hrule\n")
                out_tex.write("\\vspace{0.5cm}\n")
                out_tex.write("{\\large\\textbf{%s - %s}}\\\\\n" % (codigos_ecv, titulos))
                out_tex.write("\\begin{small}\n")
                out_tex.write("\\textbf{Ementa:} %s\\\\\n" % ementas)
                out_tex.write("Tipo: %s\\\\\n" % tipos)
                out_tex.write("\\textbf{Carga horária:} %s ha\\\\\n" % chs)
                out_tex.write("\\textbf{Equivalências:} %s\\\\\n" % equivalencias)
                out_tex.write("\\textbf{Pré-requisitos:} %s\\\\\n" % pre_requisitos)
                out_tex.write("\\end{small}\n\n")
                out_tex.write("\\textbf{Solicitação de validar com (disciplina cursada):} %s - %s\\\\\n" % (cod_origem.replace("_", "\\_"), nome_origem_str))
                out_tex.write("\\begin{small}\n")
                out_tex.write("\\textbf{Ementa cursada:} %s\\\\\n" % ementa_origem_str)
                out_tex.write("\\textbf{Carga horária cursada:} (%s) $\\times$ %s = %s ha (%s \\%%)\\\\\n" % (ch_origem_str, multiplicador_ch_str, ch_convertida_str, perc_ch_str))

                if nota == "V":
                    out_tex.write("\\textbf{Nota:} V\\\\\n")
                else:
                    if nota_num is None:
                        out_tex.write("\\textbf{Nota:} ????\\\\\n")
                    else:
                        out_tex.write("\\textbf{Nota:} %s = %0.1f\\\\\n" % (nota_str, nota_num))

                out_tex.write("\\end{small}\n\n")
                out_tex.write("\\textbf{Resultado:} \\raisebox{-0.2\\height}{\\includegraphics[height=0.5cm]{%s}} %s\\\\\n" % (figura, decisao))
                out_tex.write("\\textbf{Observações:} %s\\\\\n" % obs_str)
                out_tex.write("\\textbf{Professor(a) avaliador(a):} %s\\\\\n" % avaliador_str)

            out_tex.write("\\vspace{0.5cm}\n")
            out_tex.write("\\hrule\n")
            out_tex.write("\\vspace{0.5cm}\n")

            deferidas = banco.pega_validadas_no_processo(matricula_ufsc, data_analise)
            out_tex.write("{\\Large\\textbf{Resumo das disciplinas deferidas (para digitação no CAGR)}}\n\n")

            out_tex.write("\\begin{longtable}{|c|l|r|r|}\n")
            out_tex.write("\\hline\n")
            out_tex.write("\\textbf{Situação} & \\textbf{Código ECV} & \\textbf{Nota} & \\textbf{CH (ha)}\\\\\n")
            out_tex.write("\\hline\\hline\n")
            out_tex.write("\\endfirsthead\n")
            out_tex.write("\\hline\n")
            out_tex.write("\\textbf{Situação} & \\textbf{Código ECV} & \\textbf{Nota} & \\textbf{CH (ha)}\\\\\n")
            out_tex.write("\\hline\\hline\n")
            out_tex.write("\\multicolumn{4}{|l|}{{... continuação}} \\\\ \\hline \\hline \\endhead\n")
            out_tex.write("\\hline \\hline \\multicolumn{4}{|r|}{{Continua na próxima página...}} \\\\ \\hline \\endfoot\n")
            out_tex.write("\\endlastfoot\n")

            for item in deferidas:
                figura = self.pega_figura(item[3])
                if item[1] != "V":
                    out_tex.write(locale.format_string(
                        "\\raisebox{-0.2\\height}{\\includegraphics[height=0.5cm]{%s}} & %s & %0.1f & %0.1f\\\\\\hline\n",
                        (figura, item[0], float(item[1]), item[2])
                    ))
                else:
                    out_tex.write(locale.format_string(
                        "\\raisebox{-0.2\\height}{\\includegraphics[height=0.5cm]{%s}} & %s & %s & %0.1f\\\\\\hline\n",
                        (figura, item[0], item[1], item[2])
                    ))
            out_tex.write("\\end{longtable}\n")

            out_tex.write("\n\\vspace{2.5cm}\n")
            out_tex.write("\\begin{center}\n")
            out_tex.write("\\line(1,0){230}\\\\\n")
            out_tex.write("Coordenação do Curso de Engenharia Civil\n")
            out_tex.write("\\end{center}\n")

            out_tex.write("\\end{document}\n")

        # Compila no diretório de saída, mas com assets referenciados por caminho absoluto
        self._pdflatex_3x(out_dir, tex_path.name)

        # Limpa temporários (mantém PDF)
        self.clean_files(out_dir / base)

    # -------------------------
    # Assets fixos (repo)
    # -------------------------
    def _resolve_assets_paths(self) -> tuple[Path, Path]:
        """
        Resolve caminhos de preambulo.tex e pasta figuras RELATIVOS ao arquivo atual.
        Ajuste aqui se sua estrutura de diretórios for diferente.
        Esperado:
          repo_root/
            tex/preambulo.tex
            figuras/*.png
            programa/relatorio.py   (ou equivalente)
        """
        aqui = Path(__file__).resolve().parent
        repo_root = aqui.parent  # se relatorio.py está em programa/, repo_root é parent

        preambulo = repo_root / "tex" / "preambulo.tex"
        figuras = repo_root / "figuras"

        if not preambulo.exists():
            raise FileNotFoundError(f"Não encontrei: {preambulo}")

        if not figuras.exists():
            raise FileNotFoundError(f"Não encontrei pasta de figuras: {figuras}")

        return preambulo, figuras

    def _latex_detokenize_path(self, path: Path) -> str:
        # usar posix para LaTeX e encapsular com \detokenize{...}
        return "\\detokenize{%s}" % path.as_posix()

    def _latex_detokenize_dir(self, path: Path) -> str:
        # garantir barra final (graphicspath exige diretório)
        p = path.as_posix()
        if not p.endswith("/"):
            p += "/"
        return "\\detokenize{%s}" % p

    # -------------------------
    # LaTeX compile / cleanup
    # -------------------------
    def _pdflatex_3x(self, out_dir: Path, tex_filename: str):
        for _ in range(3):
            Utils.run(f'cd "{out_dir}" && pdflatex -interaction=nonstopmode -halt-on-error "{tex_filename}"')

    def clean_files(self, base_path: Path):
        temp_extensions = ["aux", "idx", "log", "nlo", "tex", "out"]
        for extension in temp_extensions:
            files = glob.glob(f"{str(base_path)}.{extension}")
            for f in files:
                try:
                    os.remove(f)
                except OSError:
                    pass

    def pega_figura(self, decisao):
        if "indeferido" not in decisao.lower():
            figura = "deferido.png"
        if "indeferido" in decisao.lower():
            figura = "indeferido.png"
        if "indeferido" not in decisao.lower() and "requisito" in decisao.lower():
            figura = "deferido_com_pendencias.png"
        if "pendência" in decisao.lower():
            figura = "deferido_com_pendencias.png"
        return figura