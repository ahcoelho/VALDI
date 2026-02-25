# VALDI – Sistema de Validação de Disciplinas

Sistema desenvolvido para auxiliar a Coordenação do Curso de Engenharia Civil da UFSC no processo de validação de disciplinas.

## Funcionalidades

- Geração de relatórios em DOCX
- Geração automática de e-mails para professores (macOS)
- Integração com banco PostgreSQL
- Armazenamento seguro de credenciais via keyring

## Sobre o desenvolvimento do projeto

O VALDI foi desenvolvido por um engenheiro civil, no contexto das atividades administrativas da Coordenação do Curso de Engenharia Civil da UFSC, com o objetivo de atender demandas reais e imediatas do processo de validação de disciplinas.

O sistema não foi concebido originalmente a partir de um projeto formal de engenharia de software. Sua evolução ocorreu de maneira incremental e pragmática, com funcionalidades sendo implementadas à medida que as necessidades específicas surgiam no cotidiano da Coordenação.

Essa abordagem permitiu que o sistema rapidamente se tornasse funcional e útil na prática, mas não seguiu metodologias estruturadas de modelagem de requisitos, arquitetura de software, documentação técnica formal, testes automatizados ou padrões avançados de projeto.

O autor é engenheiro civil, com experiência prática em programação, porém sem formação acadêmica específica em Ciência da Computação ou Engenharia de Software. Nesse sentido, considera-se extremamente enriquecedor que profissionais com formação na área de desenvolvimento de software possam:

- Analisar a arquitetura atual do sistema;
- Compreender suas funcionalidades e fluxos de uso;
- Propor melhorias estruturais;
- Eventualmente reprojetar o sistema do zero com base em princípios formais de Engenharia de Software.

O VALDI pode ser entendido como um protótipo funcional maduro do ponto de vista operacional, que poderia servir como base conceitual para um projeto mais estruturado, robusto e escalável.

Contribuições são muito bem-vindas.

## Requisitos

- Python 3.10+
- python-docx
- keyring
- psycopg2

## Execução

```bash
python main.py