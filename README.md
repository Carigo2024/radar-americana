# Radar Americana

Site cívico independente que mostra, só com dados oficiais da Câmara Municipal de Americana-SP, o que cada vereador fez na legislatura atual: presença nas sessões, propostas apresentadas e votos nominais. Também tem uma busca por rua e bairro que mostra os pedidos de melhoria feitos para cada lugar.

Um projeto de Emerson Carigo. Contato e correções: contato.radaramericana@gmail.com

## Como funciona

Todo dia de madrugada, o robô (GitHub Actions, arquivo `.github/workflows/atualizar.yml`):

1. coleta os dados no site oficial da Câmara (`coleta/coletar.py`), devagar e se identificando;
2. confere se a coleta está completa (`coleta/validar.py`). Se algum número cair ou vier estranho, ele para e o site continua com a última versão boa;
3. monta o site (`coleta/montar.py`) e publica no GitHub Pages.

Para rodar na hora: aba **Actions** → **Atualizar o Radar** → **Run workflow**.

## Fontes

- Vereadores, propostas e sessões: www.camara-americana.sp.gov.br
- Exportação de propostas e arquivos das atas: americana.siscam.com.br

## Arquivos

- `coleta/` scripts de coleta e leitura das atas
- `site/template.html` modelo da página
- `dados/atas_txt/` texto das atas já lidas (para não baixar de novo)
- `dados/resumo.json` números da última coleta aprovada, usados pela trava de segurança
