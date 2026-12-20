import json,csv,collections,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from classifica import grupo
B='https://www.camara-americana.sp.gov.br'
V=json.load(open('vereadores.json')); A=json.load(open('atas.json'))
did=dict(l.split() for l in open('atas_ids.txt').read().strip().split('\n'))
S=json.load(open('sessoes_alvo.json'))
# propostas congeladas: a exportação da Câmara não entregou o arquivo (ver coletar.py)
FRZ=json.load(open('congeladas/dados.json',encoding='utf-8')) if os.path.exists('congeladas/dados.json') else None
BASE={str(x['id']):x for x in FRZ['v']} if FRZ else {}
leg=[a for a in A if a['legivel']]
leg.sort(key=lambda a:a['data'])
def aparece(a,i): return i in a['presentes'] or any(str(i) in v['votos'] for v in a['votacoes'])
out=[]
for v in V:
    i=v['id']
    def listado(a): return any(str(i) in x['votos'] for x in a['votacoes'])
    def votou(a): return any(x['votos'].get(str(i)) in('sim','não','abstenção') for x in a['votacoes'])
    per=[a for a in leg if i in a['presentes'] or listado(a) or i in a['ausentes_mencionados']]
    semreg=len(leg)-len(per)
    pres=[a for a in per if i in a['presentes']]
    depois=[a for a in per if i not in a['presentes'] and votou(a)]
    aus=[dict(s=a['titulo'],d=a['data'],u=f"{B}/Sessoes/Documento/{did[a['sid']]}",aviso=i in a['ausentes_mencionados']) for a in per if i not in a['presentes'] and not votou(a)]
    dep=[dict(s=a['titulo'],d=a['data'],u=f"{B}/Sessoes/Documento/{did[a['sid']]}") for a in depois]
    vc=collections.Counter(); naos=[]
    for a in per:
        for x in a['votacoes']:
            r=x['votos'].get(str(i))
            if r: vc[r]+=1
            if r=='não': naos.append(dict(d=a['data'],s=a['titulo'],it=x['item'],e=x['ementa'],r=x['resultado'].split('(Parte')[0].strip(),u=f"{B}/Sessoes/Documento/{did[a['sid']]}"))
    os.makedirs(sys.argv[2],exist_ok=True)
    if FRZ:
        b=BASE.get(str(i),{})
        grp_d=b.get('grp',{ano:{g:0 for g in ('pedido','cobranca','homenagem','lei','outro')} for ano in('2025','2026')})
        prop_d=b.get('prop',{'2025':{},'2026':{}}); ult=b.get('ult',[])
        orig=f"congeladas/p/{i}.json"
        open(f"{sys.argv[2]}/{i}.json",'w').write(open(orig,encoding='utf-8').read() if os.path.exists(orig) else '[]')
        out.append(dict(id=i,nome=v['nome'],partido=v['sigla'],tel=v['tel'],email=v['email'],mandatos=v['mandatos'],
            perfil=f"{B}/Vereadores/Details?id={i}",busca=f"{B}/Proposituras?Autor={v['autor']}",
            grp=grp_d,prop=prop_d,ult=ult,sess=len(per),pres=len(pres),aus=aus,dep=dep,semreg=semreg,
            votos=dict(vc),naos=naos))
        continue
    rows=list(csv.DictReader(open(f"props/{i}.csv",encoding='utf-8-sig'),delimiter=';'))
    rows=[r for r in rows if r['Ano'] in('2025','2026')]
    tp=collections.Counter((r['Ano'],r['Documento']) for r in rows)
    for r in rows: r['g']=grupo(r['Documento'],r['Ementa'])
    gp=collections.Counter((r['Ano'],r['g']) for r in rows)
    os.makedirs(sys.argv[2],exist_ok=True)
    rs=sorted(rows,key=lambda r:(r['Data'][6:],r['Data'][3:5],r['Data'][:2],int(r['Numero'] or 0)),reverse=True)
    json.dump([[r['g'],r['Documento'],r['Numero'],r['Data'],' '.join(r['Ementa'].split()),1 if ',' in r['Autoria'] else 0,r['Ano']] for r in rs],open(f"{sys.argv[2]}/{i}.json",'w'),ensure_ascii=False,separators=(',',':'))
    rows.sort(key=lambda r:(r['Data'][6:],r['Data'][3:5],r['Data'][:2],int(r['Numero'] or 0)),reverse=True)
    ult=[dict(t=r['Documento'],n=r['Numero'],a=r['Ano'],d=r['Data'],e=r['Ementa'][:240],aut=r['Autoria']) for r in rows[:8]]
    out.append(dict(id=i,nome=v['nome'],partido=v['sigla'],tel=v['tel'],email=v['email'],mandatos=v['mandatos'],
        perfil=f"{B}/Vereadores/Details?id={i}",busca=f"{B}/Proposituras?Autor={v['autor']}",
        grp={ano:{g:gp[(ano,g)] for g in ('pedido','cobranca','homenagem','lei','outro')} for ano in('2025','2026')},
        prop={ano:{t:tp[(ano,t)] for t in sorted({k[1] for k in tp}) if tp[(ano,t)]} for ano in('2025','2026')},
        ult=ult,sess=len(per),pres=len(pres),aus=aus,dep=dep,semreg=semreg,
        votos=dict(vc),naos=naos))
import datetime
meta=dict(gerado=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3))).strftime('%Y-%m-%d'),sess_total=len(S),atas=len(A),atas_legiveis=len(leg),ilegiveis=[dict(s=a['titulo'],u=f"{B}/Sessoes/Documento/{did[a['sid']]}") for a in A if not a['legivel']],
          de=leg[0]['data'],ate=leg[-1]['data'],votacoes=sum(len(a['votacoes']) for a in leg))
meta['prop_ate']=FRZ['meta'].get('prop_ate',FRZ['meta']['gerado']) if FRZ else meta['gerado']
json.dump(dict(meta=meta,v=out),open(sys.argv[1],'w'),ensure_ascii=False,separators=(',',':'))
for o in out: print(o['nome'],o['sess'],o['pres'],len(o['dep']),len(o['aus']),o['semreg'],o['votos'],len(o['naos']))
print(meta)
