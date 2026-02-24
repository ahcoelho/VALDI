from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.shared import Pt

from utils import Utils
from banco import BancoValidacoes

import locale
try:
    locale.setlocale(locale.LC_ALL, "pt_BR.UTF-8")
except locale.Error:
    pass

import codecs
import json
import keyring
from getpass import getpass
from pathlib import Path

# ===========================================

# Cofre: dicionário de e-mails (conteúdo JSON)
SERVICE_EMAILS = "ecv_valdi_prof_emails"
KEY_EMAILS_JSON = "__emails_json__"


def _get_emails_dict_from_keyring() -> dict:
    """
    Busca o JSON de e-mails no cofre. Se não existir, pergunta 1x um caminho
    para o arquivo mail_professores_ecv.json, lê e salva o CONTEÚDO no cofre.
    """
    raw = keyring.get_password(SERVICE_EMAILS, KEY_EMAILS_JSON)
    if raw:
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("JSON no cofre não é um dict.")
            return data
        except Exception:
            # Se o conteúdo estiver corrompido, força reconfigurar
            keyring.delete_password(SERVICE_EMAILS, KEY_EMAILS_JSON)

    # Primeira vez: pedir caminho e salvar conteúdo
    caminho = getpass(
        "Caminho do arquivo mail_professores_ecv.json (será lido e salvo no cofre; depois não precisa mais): "
    ).strip()

    if not caminho:
        raise RuntimeError("Caminho vazio para mail_professores_ecv.json.")

    path = Path(caminho).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict):
        raise ValueError("O JSON de e-mails precisa ser um objeto/dict (nome->email).")

    keyring.set_password(SERVICE_EMAILS, KEY_EMAILS_JSON, json.dumps(data, ensure_ascii=False))
    return data


class Professor:

    def __init__(self, professor, aluno, matricula, data_analise, instituicao_origem, multiplicador_ch, mails_automaticos):

        banco = BancoValidacoes()
        document = Document()

        section = document.sections[0]
        header = section.header
        paragraph = header.paragraphs[0]
        paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
        self.add_page_number(paragraph)

        document.add_paragraph(
            "MINISTÉRIO DA EDUCAÇÃO\nUNIVERSIDADE FEDERAL DE SANTA CATARINA\nCENTRO TECNOLÓGICO\nCOORDENADORIA DO CURSO DE GRADUAÇÃO EM ENGENHARIA CIVIL",
            style="Normal"
        ).alignment = 1

        paragraph = document.add_paragraph()
        paragraph.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        run = paragraph.add_run("Solicitação para validação de disciplina(s)")
        run.bold = True
        run.font.size = Pt(16)

        document.add_heading("Professor(a) avaliador(a): %s" % professor, level=1)

        p = document.add_paragraph()
        p.add_run(locale.format_string(
            "Aluno(a) requerente: %s\nInstituição de origem: %s\nFator de carga horária: %0.1f\nData da análise: %s",
            (aluno, instituicao_origem, multiplicador_ch, data_analise)
        )).bold = True

        dados = banco.exportar_validacoes_professor(matricula, data_analise, professor)
        disciplinas = [item[0] for item in dados]
        cods_origem = [item[1] for item in dados]
        nomes_origem = [item[2] for item in dados]
        ementas_origem = [item[3] for item in dados]
        chs_origem = [item[4] for item in dados]
        percent_ch_origem = [item[5] for item in dados]
        notas = [item[6] for item in dados]

        for i, disciplina in enumerate(disciplinas):
            p = document.add_paragraph()
            self.add_horizontal_line(p)

            codigos, titulos, ementas, tipos, chs, total_ch, equivalencias, pre_requisitos = banco.pega_dados_disciplina(disciplina)
            document.add_heading("Disciplina ECV/UFSC: %s - %s" % (codigos, titulos), level=1)
            document.add_paragraph("Ementa: %s" % ementas)
            document.add_paragraph(
                "Tipo: %s\nCarga horária (ha): %s\nPré-requisitos: %s\nEquivalências: %s"
                % (tipos, chs, pre_requisitos, equivalencias)
            )

            p = document.add_paragraph()
            p.add_run("Disciplina cursada: %s - %s" % (cods_origem[i], nomes_origem[i])).bold = True
            document.add_paragraph("Ementa: %s" % ementas_origem[i])

            soma_ch_origem = sum(float(x) for x in chs_origem[i].split(","))
            str_ch_origem = chs_origem[i].replace(" ", "").replace(",", " + ")

            if notas[i] is None or notas[i] == "":
                notas_str = ""
                nota = 0.0
            else:
                notas_str = (
                    "[" + " + ".join(
                        f"({c.strip()} × {n.strip()})"
                        for c, n in zip(chs_origem[i].split(","), notas[i].split(","))
                    ) + "] / %0.1f" % soma_ch_origem
                )
                nota = sum(
                    float(c) * float(n)
                    for c, n in zip(chs_origem[i].split(","), notas[i].split(","))
                ) / soma_ch_origem

            document.add_paragraph(locale.format_string(
                "Carga horária = (%s) × %0.1f = %0.1f ha (%0.1f %%)\n",
                (str_ch_origem, multiplicador_ch, (soma_ch_origem * multiplicador_ch), percent_ch_origem[i])
            ))
            document.add_paragraph(locale.format_string("Nota: %s = %0.1f", (notas_str, nota)))

            document.add_heading("Resultado", level=2)
            document.add_paragraph(
                "[    ] Deferido\n"
                "[    ] Deferido com espera de cumprimento de pré-requisito\n"
                "[    ] Deferido com pendência (ver observações)\n"
                "[    ] Indeferido por carga horária insuficiente\n"
                "[    ] Indeferido por conteúdo incompatível\n"
                "[    ] Indeferido por outros motivos (ver observações)"
            )

            document.add_heading("Observações", level=2)
            document.add_paragraph("\n\n\n\n\n")

        p = document.add_paragraph()
        self.add_horizontal_line(p)

        p = document.add_paragraph()
        p.add_run("\n\n\n\n\n____________________________________")
        p.alignment = 1
        document.add_paragraph("Assinatura", style="Normal").alignment = 1

        # ======== Salva o DOCX em Downloads/VALDI
        docx_path = Utils.pasta_downloads_valdi() / f"dados_validacoes_{Utils.detox(professor)}.docx"
        document.save(docx_path)

        if mails_automaticos:

            # ======== E-mails via cofre
            e_mails_dict = _get_emails_dict_from_keyring()

            if professor not in e_mails_dict:
                print("PROBLEMA: E-MAIL DO PROFESSOR NÃO ENCONTRADO: %s" % professor)
            else:
                subject = "Validação de disciplina(s) - %s" % aluno
                body = "Prezado(a) professor(a) %s,\n\n" % professor
                body += (
                    "a Coordenação do Curso de Engenharia Civil vem por meio desta mensagem solicitar o seu auxílio "
                    "para analisar um pedido de validação de disciplina, através da análise, do preenchimento, da assinatura "
                    "e do retorno do arquivo DOCX anexo.\n"
                )
                body += "Agradecemos desde já pela atenção e pelo auxílio.\n\n"
                body += "Cordialmente,\n\n"
                body += "Coordenação ECV\n\n"

                # Escreve o script no CACHE e executa ESSE MESMO arquivo (sem path relativo)
                caminho_script = Utils.pasta_cache() / "mail.applescript"

                with codecs.open(str(caminho_script), "w", encoding="utf-8") as mail_script:
                    mail_script.write('tell application "Mail"\n')
                    mail_script.write('set theFrom to "coord.ecv@contato.ufsc.br"\n')

                    mail_script.write('set theTos to {"%s"}\n' % e_mails_dict[professor])
                    mail_script.write('set theSubject to "%s"\n' % subject.replace('"', '\\"'))
                    mail_script.write('set theContent to "%s"\n' % body.replace('"', '\\"'))
                    mail_script.write('set theDelay to 2\n')
                    mail_script.write(
                        'set theMessage to make new outgoing message with properties {sender:theFrom, subject:theSubject, content:theContent, visible:true}\n'
                    )
                    mail_script.write('tell theMessage\n')
                    mail_script.write('repeat with theTo in theTos\n')
                    mail_script.write('make new recipient at end of to recipients with properties {address:theTo}\n')
                    mail_script.write('end repeat\n')

                    # Anexo: usar o caminho REAL do docx gerado
                    mail_script.write(
                        'make new attachment with properties {file name:"%s"} at after the last paragraph\n'
                        % str(docx_path)
                    )

                    mail_script.write('end tell\n')
                    mail_script.write('delay theDelay\n')
                    mail_script.write('end tell\n')

                # Executa o script que foi criado
                Utils.run(f'osascript "{caminho_script}"')


    def add_horizontal_line(self, paragraph):
        p = paragraph._p
        pPr = p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "12")
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), "auto")
        pBdr.append(bottom)
        pPr.append(pBdr)

    def add_page_number(self, paragraph):
        run = paragraph.add_run()
        fldChar1 = OxmlElement("w:fldChar")
        fldChar1.set(qn("w:fldCharType"), "begin")
        instrText = OxmlElement("w:instrText")
        instrText.set(qn("xml:space"), "preserve")
        instrText.text = " PAGE "
        fldChar2 = OxmlElement("w:fldChar")
        fldChar2.set(qn("w:fldCharType"), "separate")
        fldChar3 = OxmlElement("w:fldChar")
        fldChar3.set(qn("w:fldCharType"), "end")
        run._r.append(fldChar1)
        run._r.append(instrText)
        run._r.append(fldChar2)
        run._r.append(fldChar3)