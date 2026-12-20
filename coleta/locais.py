import sys,os,csv,glob,json,collections,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from local import rua,bairro,cat,N,CATN
if os.path.exists('congeladas/locais.json'):
    # propostas congeladas (ver coletar.py): os pedidos por rua ficam como estavam
    import shutil
    shutil.copy('congeladas/locais.json',sys.argv[1]); shutil.copy('congeladas/top.json',sys.argv[2])
    print('pedidos por rua congelados'); sys.exit(0)
rows={}
for f in glob.glob('props/*.csv'):
    for r in csv.DictReader(open(f,encoding='utf-8-sig'),delimiter=';'):
        if r['Ano'] in('2025','2026') and r['Documento']=='Indicação': rows[(r['Numero'],r['Ano'])]=r
R=sorted(rows.values(),key=lambda r:(r['Data'][6:],r['Data'][3:5],r['Data'][:2]))
AUT=[];ai={}
def aid(a):
    if a not in ai: ai[a]=len(AUT);AUT.append(a)
    return ai[a]
def nome(a): return a.title().replace(' Da ',' da ').replace(' De ',' de ').replace(' Do ',' do ')
L=[];grp=collections.defaultdict(list)
for r in R:
    e=' '.join(r['Ementa'].split()); ru=rua(e); ba=bairro(e); c=cat(e)
    if not ru and not ba: continue
    k=len(L)
    L.append([ru,ba,c,r['Data'],aid(nome(r['Autoria'])),e,r['Numero'],r['Ano']])
    if ru: grp[(N(ru),c)].append(k)
REP=[]
for (kr,c),ks in grp.items():
    datas={L[k][3] for k in ks}
    if len(ks)>=3 and len(datas)>=3:
        bs=collections.Counter(L[k][1] for k in ks if L[k][1])
        REP.append(dict(r=collections.Counter(L[k][0] for k in ks).most_common(1)[0][0],c=c,b=[b for b,_ in bs.most_common(3)],k=ks))
REP.sort(key=lambda x:-len(x['k']))
TOP=[dict(r=x['r'],c=x['c'],b=x['b'][:2],n=len(x['k']),d=len({L[k][3] for k in x['k']}),de=L[x['k'][0]][3],ate=L[x['k'][-1]][3],v=len({L[k][4] for k in x['k']})) for x in REP[:15]]
json.dump(TOP,open(sys.argv[2],'w'),ensure_ascii=False)
json.dump(dict(aut=AUT,cat=CATN,l=L,rep=REP),open(sys.argv[1],'w'),ensure_ascii=False,separators=(',',':'))
print(len(R),len(L),len(REP),collections.Counter(len(x['k']) for x in REP).most_common(8))
for x in REP[:12]: print(len(x['k']),x['r'],x['c'],x['b'],[L[k][3] for k in x['k']][:6])
