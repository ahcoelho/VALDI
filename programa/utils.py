import subprocess
import unidecode
import keyring
from getpass import getpass
from openai import OpenAI
from platformdirs import user_downloads_path, user_cache_path
from pathlib import Path
from tkinter import filedialog
import tkinter as tk


# =========================================================================================
SERVICE_VALDI = "ecv_valdi"

PROJECTS_DIR = "__projects_dir__"
DB_HOST_KEY = "__host__"
DB_NAME_KEY = "__dbname__"
DB_USER_KEY = "__user__"
DB_PASS_KEY = "__password__"
KEY_API = "__api_key__"
# =========================================================================================


def _get_or_ask(service: str, key: str, prompt: str) -> str:
    val = keyring.get_password(service, key)

    if not val:
        val = getpass(f"{prompt}: ").strip()
        if not val:
            raise RuntimeError(f"Valor vazio para {key}.")
        keyring.set_password(service, key, val)

    return val


class Utils:

    # ==========================================================
    # DIRETÓRIO DE PROJETOS
    # ==========================================================

    @staticmethod
    def get_projects_dir() -> Path:
        return _get_or_ask(SERVICE_VALDI, PROJECTS_DIR, "Diretório de projetos")

    # ==========================================================
    # BANCO
    # ==========================================================

    @staticmethod
    def get_db_host() -> str:
        return _get_or_ask(SERVICE_VALDI, DB_HOST_KEY, "Host/IP do PostgreSQL")

    @staticmethod
    def get_db_name() -> str:
        return _get_or_ask(SERVICE_VALDI, DB_NAME_KEY, "Nome do banco (dbname)")

    @staticmethod
    def get_db_user() -> str:
        return _get_or_ask(SERVICE_VALDI, DB_USER_KEY, "Usuário do banco")

    @staticmethod
    def get_db_password() -> str:
        return _get_or_ask(SERVICE_VALDI, DB_PASS_KEY, "Senha do usuário do banco")

    # ==========================================================
    # OPENAI
    # ==========================================================

    @staticmethod
    def get_openai_key() -> str:
        return _get_or_ask(SERVICE_VALDI, KEY_API, "Chave da API do ChatGPT")

    # ==========================================================
    # UTILITÁRIOS
    # ==========================================================

    @staticmethod
    def detox(string: str) -> str:
        s = string.replace(" ", "_")
        while "__" in s:
            s = s.replace("__", "_")
        return unidecode.unidecode(s)

    @staticmethod
    def pasta_downloads_valdi() -> Path:
        pasta = user_downloads_path() / "VALDI"
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    @staticmethod
    def pasta_cache() -> Path:
        pasta = user_cache_path("VALDI", "UFSC")
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta

    @staticmethod
    def run(cmd: str) -> int:
        print("--------------------------------------")
        print(f"comando: {cmd}")
        return subprocess.call(cmd, shell=True)

    # ==========================================================
    # IA
    # ==========================================================

    @staticmethod
    def compara_ementas_com_IA(dados_ecv, dados_origem):

        prompt = f"""
        Você é um avaliador acadêmico responsável por analisar pedidos de validação de disciplinas no curso de Engenharia Civil da UFSC.
        
        Disciplina da ECV/UFSC:
        {dados_ecv}
        
        Disciplina cursada na instituição de origem:
        {dados_origem}
        
        Analise com base em se o conteúdo da disciplina na ECV é pelo menos 75 por cento atendido pelo conteúdo da disciplina cursada.
        
        Escreva somente uma conclusão final, em um único parágrafo,
        de forma concisa, técnica e justificada, indicando se a disciplina
        pode ou não pode ser validada.
        """

        client = OpenAI(api_key=Utils.get_openai_key())

        response = client.responses.create(
            model="gpt-5.2",
            input=prompt
        )

        return response.output_text