"""Trava de segurança: só deixa publicar se a coleta nova parecer completa.

Compara a coleta nova com o resumo da última coleta boa (dados/resumo.json).
Números de uma legislatura só crescem: propostas, atas e votações não podem cair.
Se algo vier estranho, sai com erro e o site continua com a última versão boa.

Uso: python coleta/validar.py <pasta_de_trabalho> <resumo_anterior.json> <resumo_novo.json>
"""
import json, os, sys

T, ANT, NOVO = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(os.path.join(T, 'site_dados/dados.json')))
loc = json.load(open(os.path.join(T, 'site_dados/locais.json')))
V, M = d['v'], d['meta']

r = dict(
    vereadores=len(V),
    propostas=sum(sum(v['prop'][a].values()) for v in V for a in v['prop']),
    atas_legiveis=M['atas_legiveis'],
    votacoes=M['votacoes'],
    pedidos_com_endereco=len(loc['l']),
    ultima_ata=M['ate'],
)
erros = []
if not 15 <= r['vereadores'] <= 25:
    erros.append(f"número de vereadores estranho: {r['vereadores']}")
for v in V:
    if v['sess'] == 0:
        erros.append(f"{v['nome']} sem nenhuma sessão nas atas")
    if not v['prop'] or sum(sum(x.values()) for x in v['prop'].values()) == 0:
        erros.append(f"{v['nome']} sem nenhuma proposta")
if os.path.exists(ANT):
    a = json.load(open(ANT))
    # atas e votações de uma legislatura só aumentam: qualquer queda é sinal de coleta incompleta
    for k in ('atas_legiveis', 'votacoes'):
        if r[k] < a.get(k, 0):
            erros.append(f"{k} caiu de {a[k]} para {r[k]}")
    # propostas podem ser retiradas, então aceitamos uma variação pequena
    for k in ('propostas', 'pedidos_com_endereco'):
        if r[k] < a.get(k, 0) * 0.97:
            erros.append(f"{k} caiu de {a[k]} para {r[k]}")
    if r['ultima_ata'] < a.get('ultima_ata', ''):
        erros.append(f"última ata voltou de {a['ultima_ata']} para {r['ultima_ata']}")
    print('Anterior:', a)
print('Novo:    ', r)
if erros:
    print('COLETA REJEITADA. O site continua com a última versão boa.')
    for e in erros:
        print(' -', e)
    sys.exit(1)
json.dump(r, open(NOVO, 'w'), ensure_ascii=False, indent=1)
print('Coleta aprovada.')
