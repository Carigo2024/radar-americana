import re,html,json,glob,sys
out=[]
for f in sorted(glob.glob(sys.argv[1]+'/*.html'),key=lambda x:int(x.split('/')[-1][:-5])):
    s=open(f,encoding='utf-8').read()
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',s,flags=re.S)
    t=html.unescape(re.sub(r'<[^>]+>','\n',t)); L=[l.strip() for l in t.split('\n') if l.strip()]
    k=L.index('Detalhes do Vereador')
    g=lambda lab: L[L.index(lab)+1] if lab in L else ''
    em=''
    if 'Email' in L:
        j=L.index('Email'); em=L[j+1]+(L[j+2] if L[j+1].endswith('@') else '')
    autor=re.findall(r'Proposituras\?Autor=([^"&]+)',s)
    leg=[x for x in L if x.endswith('ª Legislatura')]
    out.append(dict(id=int(f.split('/')[-1][:-5]),nome=L[k+1],sigla=L[k+2],civil=L[k+3],partido=g('Partido'),tel=g('Telefone'),email=em,autor=autor[0] if autor else '',mandatos=len(leg)))
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
for o in out: print(o['id'],o['nome'],o['sigla'],o['tel'],o['email'],o['autor'],o['mandatos'])
