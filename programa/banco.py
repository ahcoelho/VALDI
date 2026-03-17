import psycopg2
from datetime import datetime
from utils import Utils

# ========================================================
# Banco
# ========================================================

class BancoValidacoes:

    def __init__(self):
        self.conn = psycopg2.connect(
            host=Utils.get_db_host(),
            dbname=Utils.get_db_name(),
            user=Utils.get_db_user(),
            password=Utils.get_db_password()
        )
        self.cursor = self.conn.cursor()

    def escape_like(self, s):
        return s.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')

    def pega_dados_disciplina(self, codigo_ecv):
        codigos = [c.strip() for c in codigo_ecv.split(",") if c.strip()]
        titulos = []
        ementas = []
        tipos = []
        chs = []
        total_ch = 0
        equivalencias = []
        pre_requisitos = []

        for codigo in codigos:
            self.cursor.execute(
                "SELECT disciplina, ementa, tipo, ch, equivalencias, pre_requisitos FROM curriculo_20201 WHERE codigo=%s;",
                (codigo,)
            )
            resultado = self.cursor.fetchone()
            if resultado:
                titulo, ementa, tipo, ch, eq, pre = resultado
                titulos.append(titulo)
                ementas.append(ementa or "")
                tipos.append(tipo or "")
                chs.append(str(ch) or "nenhuma")
                total_ch += ch or 0
                equivalencias.append(eq or "nenhuma")
                pre_requisitos.append(pre or "nenhum")

        if not titulos:
            return None

        codigos_str = '; '.join(codigos)
        titulos_str = '; '.join(titulos)
        ementas_str = '\n---\n'.join(ementas)
        tipos_str = '; '.join(tipos)
        chs_str = '; '.join(chs)
        equivalencias_str = '; '.join(equivalencias)
        pre_requisitos_str = '; '.join(pre_requisitos)

        return codigos_str, titulos_str, ementas_str, tipos_str, chs_str, total_ch, equivalencias_str, pre_requisitos_str

    def salvar_validacao(self, aluno, matricula, data_analise, conta, codigo_ecv, instituicao_origem, codigo_origem, nome_origem,
                         ementa_origem, ch_origem, percentual_ch, decisao, nota, professor_avaliador, observacoes, comparacao_ia):
        self.cursor.execute('''
                            INSERT INTO validacoes (aluno, matricula, data_analise, conta, codigo_ecv, instituicao_origem, codigo_origem, nome_origem,
                                                    ementa_origem, ch_origem, percentual_ch, decisao, nota, professor_avaliador, observacoes, comparacao_ia)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT(aluno, matricula, data_analise, conta, codigo_ecv, instituicao_origem, codigo_origem)
            DO
                            UPDATE SET
                                nome_origem = EXCLUDED.nome_origem,
                                ementa_origem = EXCLUDED.ementa_origem,
                                ch_origem = EXCLUDED.ch_origem,
                                percentual_ch = EXCLUDED.percentual_ch,
                                decisao = EXCLUDED.decisao,
                                nota = EXCLUDED.nota,
                                professor_avaliador = EXCLUDED.professor_avaliador,
                                observacoes = EXCLUDED.observacoes,
                                comparacao_ia = EXCLUDED.comparacao_ia;
                            ''', (
                                aluno, matricula, self.string_to_date(data_analise), conta, codigo_ecv, instituicao_origem, codigo_origem, nome_origem,
                                ementa_origem, ch_origem, percentual_ch, decisao, nota, professor_avaliador, observacoes, comparacao_ia
                            ))
        self.conn.commit()

    def carregar_validacao(self, matricula, data_analise, codigo_ecv, codigo_origem):
        codigo_origem_esc = self.escape_like(codigo_origem)
        self.cursor.execute('''
                            SELECT nome_origem,
                                   ementa_origem,
                                   ch_origem,
                                   decisao,
                                   nota,
                                   professor_avaliador,
                                   observacoes,
                                   comparacao_ia
                            FROM validacoes
                            WHERE matricula = %s
                              AND data_analise = %s
                              AND codigo_ecv = %s
                              AND codigo_origem ILIKE %s ESCAPE '\\'
                            ''', (matricula, self.string_to_date(data_analise), codigo_ecv, codigo_origem_esc))
        return self.cursor.fetchone()

    def pega_historico(self, codigo_ecv, codigo_origem):
        codigo_origem_esc = self.escape_like(codigo_origem)
        self.cursor.execute("""
                            SELECT DISTINCT COALESCE(codigo_origem, '') || ' para ' ||
                                            COALESCE(codigo_ecv, '') || ': ' ||
                                            COALESCE(decisao, '') || ' (' ||
                                            COALESCE(professor_avaliador, '') || ')' AS val
                            FROM validacoes
                            WHERE codigo_ecv = %s
                              AND LOWER(codigo_origem) ILIKE LOWER(%s) ESCAPE '\\'
                              AND COALESCE (decisao
                                , '') <> ''
                            ORDER BY val
                            """, (codigo_ecv, codigo_origem_esc))
        result = self.cursor.fetchall()
        return "\n".join(item[0] for item in result) if result else None

    def pegar_validacoes_pedido(self, matricula, data_analise):
        self.cursor.execute("""
                            SELECT codigo_ecv,
                                   codigo_origem,
                                   nome_origem,
                                   ementa_origem,
                                   ch_origem,
                                   percentual_ch,
                                   decisao,
                                   nota,
                                   professor_avaliador,
                                   observacoes
                            FROM validacoes
                            WHERE matricula = %s
                              AND data_analise = %s
                            ORDER BY conta
                            """, (matricula, self.string_to_date(data_analise)))
        return self.cursor.fetchall()

    def pega_lista_professores(self, matricula, data_analise):
        self.cursor.execute("""
                            SELECT DISTINCT professor_avaliador
                            FROM validacoes
                            WHERE matricula = %s
                              AND data_analise = %s
                              AND professor_avaliador IS NOT NULL
                            ORDER BY professor_avaliador
                            """, (matricula, self.string_to_date(data_analise)))
        return self.cursor.fetchall()

    def exportar_validacoes_professor(self, matricula, data_analise, professor):
        self.cursor.execute("""
                            SELECT codigo_ecv, codigo_origem, nome_origem, ementa_origem, ch_origem, percentual_ch, nota
                            FROM validacoes
                            WHERE matricula = %s
                              AND data_analise = %s
                              AND professor_avaliador = %s
                            ORDER BY conta
                            """, (matricula, self.string_to_date(data_analise), professor))
        return self.cursor.fetchall()

    def pega_disponibilidade_ch(self, matricula, codigos_origem_str, codigo_ecv):
        codigos_origem = [c.strip() for c in codigos_origem_str.split(",") if c.strip()]
        resultados = []

        for codigo_origem in codigos_origem:
            codigo_origem_esc = f"%{self.escape_like(codigo_origem)}%"

            self.cursor.execute("""
                                SELECT codigo_ecv, decisao
                                FROM validacoes
                                WHERE matricula = %s
                                  AND codigo_origem ILIKE %s ESCAPE '\\'
                                """, (matricula, codigo_origem_esc))

            registros = self.cursor.fetchall()
            msg = f"{codigo_origem}: nunca usada"

            for codigo_ecv_banco, decisao in registros:
                if decisao and 'indeferido' not in decisao.lower():
                    if codigo_ecv_banco.strip().lower() == codigo_ecv.strip().lower():
                        msg = f"{codigo_origem}: validando aqui mesmo"
                    else:
                        msg = f"{codigo_origem}: já usada em {codigo_ecv_banco}"
                    break

            resultados.append(msg)

        return "\n".join(resultados)

    def pega_validadas(self, matricula, col_ordem):
        query = f"""
            SELECT v.codigo_ecv, v.nota, c.ch 
            FROM validacoes v
            LEFT JOIN curriculo_20201 c ON v.codigo_ecv = c.codigo
            WHERE v.matricula = %s AND v.decisao = 'Deferido' 
            ORDER BY v.{col_ordem}
        """
        self.cursor.execute(query, (matricula,))
        return self.cursor.fetchall()

    def pega_validadas_no_processo(self, matricula, data_analise):
        query = f"""
            SELECT DISTINCT
                v.codigo_ecv,

                CASE 
                    WHEN btrim(v.nota) = 'V' THEN 'V'
                ELSE (
                    ROUND(
                        (
                            SELECT
                                SUM(CAST(n.val AS NUMERIC) * CAST(c.val AS NUMERIC))
                                / NULLIF(SUM(CAST(c.val AS NUMERIC)), 0)
                            FROM
                                unnest(string_to_array(v.nota, ','))      WITH ORDINALITY AS n(val, ord),
                                unnest(string_to_array(v.ch_origem, ',')) WITH ORDINALITY AS c(val, ord)
                            WHERE n.ord = c.ord
                        ) * 2
                    ) / 2)::TEXT
                END AS nota_media_ponderada,

                c.ch AS ch_ecv,
                v.decisao                

            FROM validacoes v
            LEFT JOIN curriculo_20201 c ON v.codigo_ecv = c.codigo
            WHERE v.matricula = %s
              AND v.data_analise = %s
              AND v.decisao IN ('Deferido', 'Deferido com espera de cumprimento de pré-requisito')
            ORDER BY v.decisao, v.codigo_ecv
        """

        self.cursor.execute(query, (matricula, self.string_to_date(data_analise)))
        return self.cursor.fetchall()

    def tem_espera_prereq(self, matricula, data_analise):
        self.cursor.execute("""
                            SELECT EXISTS (SELECT 1
                                           FROM validacoes
                                           WHERE matricula = %s
                                             AND data_analise = %s
                                             AND decisao = 'Deferido com espera de cumprimento de pré-requisito')
                            """, (matricula, self.string_to_date(data_analise)))

        return self.cursor.fetchone()[0]



    def pega_solicitacoes_anteriores(self, matricula, data_analise):
        query = """
                SELECT DISTINCT data_analise
                FROM validacoes
                WHERE matricula = %s \
                  AND data_analise < %s
                ORDER BY data_analise \
                """
        self.cursor.execute(query, (matricula, self.string_to_date(data_analise)))
        result = self.cursor.fetchall()
        return ", ".join([self.date_to_string(item[0]) for item in result]) if result else None

    def pega_nome_ementa_ch_existente(self, codigo_cursada):
        query = """
                SELECT nome_origem, ementa_origem, ch_origem
                FROM validacoes
                WHERE codigo_origem = %s LIMIT 1
                """
        self.cursor.execute(query, (codigo_cursada,))
        return self.cursor.fetchone()

    def pega_dados_mesmo_codigo(self, codigo_cursada):
        query = """
                SELECT disciplina, ementa, ch
                FROM curriculo_20201
                WHERE codigo = %s LIMIT 1
                """
        self.cursor.execute(query, (codigo_cursada,))
        return self.cursor.fetchone()

    def string_to_date(self, data_string):
        return datetime.strptime(data_string, "%d/%m/%Y").date()

    def date_to_string(self, data_banco):
        return data_banco.strftime("%d/%m/%Y")