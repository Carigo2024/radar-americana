"""Robô de coleta do Radar Americana.

Baixa do site oficial da Câmara de Americana (e do sistema Siscam que ele usa):
vereadores em exercício, propostas exportadas por autor, sessões e atas.
Depois monta os arquivos de dados do site.

Uso: python coleta/coletar.py <pasta_de_trabalho> <pasta_cache_atas>
Coleta devagar (1 pedido por segundo) e se identifica no User-Agent.
"""
import os, re, sys, json, time, html, shutil, subprocess, urllib.request, urllib.error
import csv, io, datetime, urllib.parse

B = 'https://www.camara-americana.sp.gov.br'
UA = 'RadarAmericana/1.0 (projeto civico independente; contato.radaramericana@gmail.com; coleta lenta)'
ANO_INICIAL = 2025  # inicio da legislatura atual
AQUI = os.path.dirname(os.path.abspath(__file__))
T = os.path.abspath(sys.argv[1])
CACHE = os.path.abspath(sys.argv[2])


def get(url, binario=False, tentativas=4):
    for k in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=90) as r:
                dados = r.read()
            time.sleep(1)
            return dados if binario else dados.decode('utf-8', 'replace')
        except Exception as e:
            print(f'  erro ({k+1}/{tentativas}) {url}: {e}', flush=True)
            time.sleep(5 * (k + 1))
    raise RuntimeError(f'falhou: {url}')


def salvar(caminho, conteudo):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, 'wb' if isinstance(conteudo, bytes) else 'w', encoding=None if isinstance(conteudo, bytes) else 'utf-8') as f:
        f.write(conteudo)


def rodar(script, *args):
    subprocess.run([sys.executable, '-I', os.path.join(AQUI, script), *args], cwd=T, check=True)


LIMITE_EXPORTACAO = 400  # desde 18/12/2026 a exportação do Siscam corta em 400 linhas
SITE = 'https://radaramericana.com.br'  # site publicado, fonte das propostas congeladas
RESPOSTAS = {'csv': 0, 'pagina': 0}  # o que a exportação devolveu nesta coleta


def exportar_periodo(url_base, inicio, fim, linhas, cabecalho, vistos, total_pai=None):
    """Baixa a exportação de um período; se vier no limite, divide o período.

    A exportação oficial passou a devolver no máximo 400 linhas por pedido,
    sem avisar. Filtrando por DataInicial/DataFinal em pedaços menores que o
    limite, a soma dos pedaços volta a ser a lista completa.

    Trabalha com as linhas como listas (csv.reader), e não como dicionários:
    assim uma linha com colunas a mais ou a menos não derruba a coleta.
    """
    partes = urllib.parse.urlsplit(url_base)
    q = dict(urllib.parse.parse_qsl(partes.query, keep_blank_values=True))
    q['DataInicial'] = inicio.strftime('%d/%m/%Y')
    q['DataFinal'] = fim.strftime('%d/%m/%Y')
    url = urllib.parse.urlunsplit(partes._replace(query=urllib.parse.urlencode(q)))
    bruto = get(url, binario=True).decode('utf-8-sig', 'replace')
    if bruto.lstrip()[:1] == '<':
        RESPOSTAS['pagina'] += 1
        # Período sem propostas: o Siscam devolve uma página em vez de um CSV.
        # Se for outra coisa (erro do site), a trava do validar.py segura a queda.
        texto = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style).*?</\1>', ' ', bruto))).split())
        print(f'      {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}: página em vez de CSV, tratado como período vazio ({texto[:120]})', flush=True)
        return
    RESPOSTAS['csv'] += 1
    registros = [r for r in csv.reader(io.StringIO(bruto), delimiter=';') if any(c.strip() for c in r)]
    if not registros:
        return
    cab, novas = registros[0], registros[1:]
    print(f'      {inicio:%d/%m/%Y} a {fim:%d/%m/%Y}: {len(novas)} linhas', flush=True)
    if len(novas) >= LIMITE_EXPORTACAO and fim > inicio:
        if total_pai is not None and len(novas) >= total_pai:
            raise RuntimeError('a exportação parece ignorar o filtro de datas (o pedaço menor veio do mesmo tamanho)')
        meio = inicio + datetime.timedelta(days=(fim - inicio).days // 2)
        exportar_periodo(url_base, inicio, meio, linhas, cabecalho, vistos, len(novas))
        exportar_periodo(url_base, meio + datetime.timedelta(days=1), fim, linhas, cabecalho, vistos, len(novas))
        return
    if len(novas) >= LIMITE_EXPORTACAO:
        print(f'   aviso: {inicio:%d/%m/%Y} sozinho chegou ao limite de {LIMITE_EXPORTACAO} linhas; pode faltar proposta', flush=True)
    if cabecalho[0] is None:
        cabecalho[0] = cab
    for r in novas:
        chave = tuple(r)
        if chave not in vistos:
            vistos.add(chave)
            linhas.append(r)


def exportar_autor(url_base):
    """Exportação completa de um autor, em trimestres desde ANO_INICIAL."""
    linhas, cabecalho, vistos = [], [None], set()
    hoje = datetime.date.today()
    for ano in range(ANO_INICIAL, hoje.year + 1):
        for mes in (1, 4, 7, 10):
            inicio = datetime.date(ano, mes, 1)
            fim = datetime.date(ano, mes + 3, 1) - datetime.timedelta(days=1) if mes < 10 else datetime.date(ano, 12, 31)
            if inicio > hoje:
                break
            exportar_periodo(url_base, inicio, min(fim, hoje), linhas, cabecalho, vistos)
    if cabecalho[0] is None:
        print('      nenhuma proposta em nenhum período', flush=True)
        return '\ufeff'.encode('utf-8'), 0
    saida = io.StringIO()
    escritor = csv.writer(saida, delimiter=';', lineterminator='\r\n')
    escritor.writerow(cabecalho[0])
    escritor.writerows(linhas)
    return ('\ufeff' + saida.getvalue()).encode('utf-8'), len(linhas)


def congelar_propostas(V):
    """Reaproveita as propostas que já estão no site publicado.

    Desde 18/12/2026 a Câmara exige verificação humana para baixar o CSV de
    propostas, e o robô não passa por ela (nem deve). Nesse caso as propostas
    ficam como estavam na última publicação, e presença e votos seguem
    atualizando pelas atas. O site mostra até quando as propostas valem.
    """
    pag = get(SITE + '/')
    d = re.search(r'<script type="application/json" id="dados">(.*?)</script>', pag, re.S)
    t = re.search(r'<script type="application/json" id="top">(.*?)</script>', pag, re.S)
    if not d or not t:
        raise RuntimeError('não achei os dados no site publicado para congelar as propostas')
    os.makedirs('congeladas/p', exist_ok=True)
    salvar('congeladas/dados.json', d.group(1).replace('<\\/', '</'))
    salvar('congeladas/top.json', t.group(1).replace('<\\/', '</'))
    salvar('congeladas/locais.json', get(SITE + '/locais.json', binario=True))
    for v in V:
        try:
            salvar(f"congeladas/p/{v['id']}.json", get(f"{SITE}/p/{v['id']}.json", binario=True, tentativas=2))
        except RuntimeError:
            print(f"   {v['nome']}: sem lista de propostas no site publicado", flush=True)
    base = json.load(open('congeladas/dados.json', encoding='utf-8'))['meta']
    print(f"   propostas congeladas como estavam em {base.get('prop_ate', base['gerado'])}", flush=True)


def main():
    os.makedirs(T, exist_ok=True)
    os.chdir(T)

    print('1. Vereadores em exercício', flush=True)
    s = get(B + '/Vereadores')
    ids = sorted(set(re.findall(r'Vereadores/Details\?id=(\d+)', s)), key=int)
    for i in ids:
        salvar(f'perfis/{i}.html', get(f'{B}/Vereadores/Details?id={i}'))
    rodar('perfis.py', 'perfis', 'vereadores.json')
    V = json.load(open('vereadores.json'))

    print('2. Propostas (exportação oficial por autor)', flush=True)
    for v in V:
        pag = get(f"{B}/Proposituras?Autor={v['autor']}")
        m = re.search(r'https://americana\.siscam\.com\.br/Documentos/Exportar\?[^"]+', pag)
        if not m:
            raise RuntimeError(f"sem link de exportação para {v['nome']}")
        conteudo, total = exportar_autor(html.unescape(m.group(0)))
        salvar(f"props/{v['id']}.csv", conteudo)
        print(f"   {v['nome']}: {total} propostas exportadas", flush=True)
    if RESPOSTAS['csv'] == 0 and RESPOSTAS['pagina'] > 0:
        print('   A exportação não entregou nenhum arquivo (a Câmara pede verificação humana).', flush=True)
        shutil.rmtree('props', ignore_errors=True)
        congelar_propostas(V)

    print('3. Lista de sessões', flush=True)
    S = {}
    for p in range(1, 60):
        s = get(f'{B}/Sessoes?Pagina={p}')
        novos = 0
        for m in re.finditer(r'href="/Sessoes/Detalhes/(\d+)"[^>]*>(.*?)</a>', s, re.S):
            t = html.unescape(' '.join(re.sub(r'<[^>]+>', ' ', m.group(2)).split()))
            if t and m.group(1) not in S:
                S[m.group(1)] = t; novos += 1
        anos = [int(a) for a in re.findall(r'Sess[ãa]o \w+ de (\d{4})', html.unescape(s))]
        if not novos or (anos and max(anos) < ANO_INICIAL):
            break
    alvo = {k: v for k, v in S.items()
            if re.search(r'(Ordinária|Extraordinária) de (\d{4})', v) and int(re.search(r'de (\d{4})', v).group(1)) >= ANO_INICIAL}
    json.dump(alvo, open('sessoes_alvo.json', 'w'), ensure_ascii=False)
    print(f'   {len(alvo)} sessões desde {ANO_INICIAL}', flush=True)

    print('4. Detalhes das sessões e atas', flush=True)
    ids_arq = os.path.join(CACHE, '_ids.json')
    IDS = json.load(open(ids_arq)) if os.path.exists(ids_arq) else {}
    res = {}
    for sid, tit in alvo.items():
        for tentativa in range(4):
            s = get(f'{B}/Sessoes/Detalhes/{sid}')
            docs = [(m.group(1), html.unescape(' '.join(re.sub(r'<[^>]+>', ' ', m.group(2)).split())))
                    for m in re.finditer(r'href="/Sessoes/Documento/(\d+)"[^>]*>(.*?)</a>', s, re.S)]
            if docs:
                break
            # a página às vezes volta sem a lista de documentos; tenta de novo
            print(f'   sessão {sid} veio sem documentos, tentativa {tentativa+1}', flush=True)
            time.sleep(15)
        salvar(f'sessdet/{sid}.html', s)
        if not any(r == 'Ata' for _, r in docs) and sid in IDS:
            docs.append((IDS[sid], 'Ata'))  # ata já lida antes; a página falhou hoje
        res[sid] = dict(titulo=tit, docs=docs)
    json.dump(res, open('sessoes_det.json', 'w'), ensure_ascii=False)
    linhas = []
    os.makedirs('atas', exist_ok=True); os.makedirs(CACHE, exist_ok=True)
    for sid, r in res.items():
        for did, rot in r['docs']:
            if rot != 'Ata':
                continue
            linhas.append(f'{sid} {did}')
            cache = os.path.join(CACHE, f'{sid}.txt')
            if os.path.exists(cache):
                shutil.copy(cache, f'atas/{sid}.txt'); continue
            pag = get(f'{B}/Sessoes/Documento/{did}')
            m = re.search(r'https://americana\.siscam\.com\.br/arquivo\?Id=\d+', pag)
            if not m:
                continue
            bruto = get(m.group(0), binario=True)
            if bruto[:4] == b'%PDF':
                salvar(f'atas/{sid}.pdf', bruto)
                subprocess.run(['pdftotext', '-layout', f'atas/{sid}.pdf', f'atas/{sid}.txt'], check=False)
            elif bruto[:2] == b'PK':
                salvar(f'atas/{sid}.docx', bruto)
                subprocess.run(['pandoc', f'atas/{sid}.docx', '-t', 'plain', '--wrap=none', '-o', f'atas/{sid}.txt'], check=False)
            if os.path.exists(f'atas/{sid}.txt'):
                shutil.copy(f'atas/{sid}.txt', cache)
                print(f'   ata nova: {tit if (tit:=r["titulo"]) else sid}', flush=True)
    open('atas_ids.txt', 'w').write('\n'.join(linhas) + '\n')
    IDS.update(dict(l.split() for l in linhas))
    json.dump(IDS, open(ids_arq, 'w'), indent=0)

    print('5. Leitura das atas e montagem dos dados', flush=True)
    rodar('atas.py', 'atas', 'vereadores.json', 'sessoes_alvo.json', 'atas.json')
    os.makedirs('site_dados/p', exist_ok=True)
    rodar('dados.py', 'site_dados/dados.json', 'site_dados/p')
    rodar('locais.py', 'site_dados/locais.json', 'site_dados/top.json')
    print('Coleta concluída.', flush=True)


if __name__ == '__main__':
    main()
