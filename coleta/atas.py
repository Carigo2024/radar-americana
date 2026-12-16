import re,glob,json,unicodedata,sys,collections
D=sys.argv[1]
V=json.load(open(sys.argv[2]))
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    s=re.sub(r'\b(vereadora?|senhora?|pastor|pr|profa|prof|professora|dr|dra)\b\.?',' ',s)
    return ' '.join(re.sub(r'[^a-z ]',' ',s).split())
ALIAS={norm(v['nome']):v['id'] for v in V}
ALIAS['paulo eduardo']=91  # nome civil de Juninho Dias (Paulo Eduardo Dias Junior), usado em algumas atas
def who(name):
    n=norm(name)
    if n in ALIAS: return ALIAS[n]
    for k,i in ALIAS.items():
        if n and (n==k or (len(n)>5 and (n in k or k in n))): return i
    return None
def clean(raw):
    t=raw
    t=re.sub(r'DOCUMENTO ASSINADO POR.*?(?=\n)','',t)
    t=re.sub(r'Para autentica.*?\n','',t)
    t=re.sub(r'Av\. Mons\. Bruno Nardini.*?\n','',t)
    t=re.sub(r'www\.camara-americana\.sp\.gov\.br\s*\n?\s*\d*\s*\n','',t)
    t=re.sub(r'C[âa]mara Municipal de Americana\s*\n\s*Estado de S[ãa]o Paulo','',t)
    t=' '.join(t.split())
    t=re.sub(r'DOCUMENTO ASSINADO POR \S+:\d+ em [\d/]+ [\d:]+','',t)
    t=re.sub(r'(?:Para autentica\S+ desse documento acesse )?http://consulta\.siscam\S+ - e informe o c\S+ do documento - [A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}','',t)
    return ' '.join(t.split())
MESES={m:i+1 for i,m in enumerate('janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split())}
NUM={'primeiro':1,'um':1,'dois':2,'três':3,'quatro':4,'cinco':5,'seis':6,'sete':7,'oito':8,'nove':9,'dez':10,'onze':11,'doze':12,'treze':13,'quatorze':14,'catorze':14,'quinze':15,'dezesseis':16,'dezessete':17,'dezoito':18,'dezenove':19,'vinte':20,'trinta':30}
def data(t):
    m=re.search(r'(?:Ao|Aos) ([\w\s-]+?) dias? do m[êe]s de (\w+) de dois mil e vinte e (\w+)',t,re.I)
    if not m: return ''
    p=m.group(1).lower().replace('-',' ').replace('dia','').split()
    d=0
    for w in p:
        if w in NUM: d+=NUM[w]
        elif w in('primeiro'):d+=1
    # ordinals
    ORD={'décimo':10,'vigésimo':20,'trigésimo':30,'primeiro':1,'segundo':2,'terceiro':3,'quarto':4,'quinto':5,'sexto':6,'sétimo':7,'oitavo':8,'nono':9}
    if d==0: d=sum(ORD.get(w,0) for w in p)
    y=2020+NUM.get(m.group(3).lower(),0)
    mo=MESES.get(m.group(2).lower(),0)
    return f'{y}-{mo:02d}-{d:02d}' if d and mo else ''
S=json.load(open(sys.argv[3]))
out=[];unk=collections.Counter()
for f in sorted(glob.glob(D+'/*.txt')):
    sid=f.split('/')[-1][:-4]
    t=clean(open(f,encoding='utf-8',errors='ignore').read())
    import html as _h
    _s=_h.unescape(open(D.replace('atas','sessdet')+f'/{sid}.html',encoding='utf-8').read())
    _m=re.search(r'Data\s*(?:<[^>]+>\s*)*(\d{2})/(\d{2})/(\d{4})',_s)
    _d=f'{_m.group(3)}-{_m.group(2)}-{_m.group(1)}' if _m else data(t)
    rec=dict(sid=sid,titulo=S[sid],data=_d,data_ata=data(t),legivel=True,presentes=[],ausentes_mencionados=[],votacoes=[])
    m=re.search(r'presentes? (?:os|as) (?:senhores )?vereador\w* (.{0,1200}?),? (?:realizou|realiza|reuniu|teve in)',t)
    if not m:
        rec['legivel']=False; out.append(rec); continue
    names=re.split(r',\s*|\s+e\s+',m.group(1))
    for n in names:
        i=who(n)
        if i: rec['presentes'].append(i)
        elif n.strip(): unk[n.strip()]+=1
    for m2 in re.finditer(r'contagem dos votos:?\s*(.*?)\.\s*([^.]*?(?:aprovad|rejeitad|mantid|derrubad)[^.]*\.)',t):
        votos={}
        for vm in re.finditer(r'vereadora?\s+(.+?)\s+(sim|não|nao|ausente|absten\w+|presidente|se absteve|contr[aá]rio|favor[aá]vel)\b',m2.group(1)):
            i=who(vm.group(1))
            if i: votos[i]=vm.group(2)
            else: unk['V:'+vm.group(1)]+=1
        prev=t[max(0,m2.start()-900):m2.start()]
        it=re.findall(r'((?:Projeto de (?:Lei Complementar|Lei|Decreto Legislativo|Resolução|Emenda à Lei Orgânica)|Veto|Requerimento|Moção|Emenda)[^,;:]{0,15}?n[ºo°]\.?\s*[\d./]+)',prev)
        em=re.findall(r'[“"]([^”"]{10,400})[”"]',prev)
        rec['votacoes'].append(dict(item=it[-1] if it else '',ementa=em[-1] if em else '',resultado=m2.group(2).strip(),votos=votos))
    for am in re.finditer(r'vereadora?\s+(?:senhora?\s+)?([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\w\.ªº ÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç]{2,40}?) (?:não estará presente|ausente|está de licença|encontra-se de licença)',t):
        i=who(am.group(1))
        if i and i not in rec['ausentes_mencionados']: rec['ausentes_mencionados'].append(i)
    out.append(rec)
json.dump(out,open(sys.argv[4],'w'),ensure_ascii=False,indent=0)
print('atas',len(out),'ilegiveis',[o['sid'] for o in out if not o['legivel']])
print('sem data',[o['sid'] for o in out if not o['data']])
print('votacoes',sum(len(o['votacoes']) for o in out))
print(collections.Counter(v for o in out for x in o['votacoes'] for v in x['votos'].values()))
print('desconhecidos',unk.most_common(25))
print(collections.Counter(len(o['presentes']) for o in out))
