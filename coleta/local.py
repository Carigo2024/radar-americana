import re,unicodedata
def N(s): return ' '.join(unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower().split())
TIPOS=r'(?i:Rua|R\.|Avenida|Av\.?|Travessa|Alameda|Estrada|Rodovia|Viela|Praça|Largo)'
STOP=r'(?=,|\s+n[ºo°]|\s+n\.|\s+número|\s+numero|\s+em frente|\s+defronte|\s+próximo|\s+proximo|\s+altura|\s+esquina|\s+entre|\s+no\s|\s+na\s|\s+nas\s|\s+nos\s|\s+do bairro|\s+bairro|\s+[-–—]\s|\s+\d|\s*\(|\.\s|\.$|;|$| e na | e a | com )'
def rua(e):
    m=re.search(r'\b('+TIPOS+r')\s+((?:d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ0-9][^,;()\n]{1,60}?)'+STOP,e)
    if not m: return ''
    t=m.group(1).capitalize(); t={'R.':'Rua','Av.':'Avenida','Av':'Avenida'}.get(t,t)
    nome=m.group(2).strip(' .-–')
    if len(nome)<3: return ''
    return f'{t} {nome}'
BAI=r'(?:bairro|Bairro|BAIRRO)\s+([^,.;()\n]{3,45}?)(?=[,.;()]|\s+[-–]|\s+em\s|\s+próximo|\s+na\s|\s+no\s|$)'
PREF=r'\b((?:Jardim|Jd\.?|Vila|Parque|Pq\.?|Chácara|Residencial|Conjunto|Jardins|Núcleo|Recanto|Cidade|Loteamento|Sítio|Distrito)\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ][^,.;()\n]{2,40}?)(?=[,.;()]|\s+[-–]|\s+em\s|\s+próximo|$)'
FIM=r'(?:,|–|-|\bno\b|\bna\b)\s*(?:bairro\s+)?([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÀ-ú\' ]{2,35}?)\s*\.?\s*$'
def bairro(e):
    m=re.search(BAI,e) or re.search(PREF,e)
    b=m.group(1).strip() if m else ''
    if not b:
        m=re.search(FIM,e.strip())
        if m and not re.match(TIPOS,m.group(1)): b=m.group(1).strip()
    b=re.sub(r'^(?:o|a|do|da|no|na)\s+','',b,flags=re.I).strip(' .')
    b=re.sub(r'^Jd\.?\s','Jardim ',b); b=re.sub(r'^Pq\.?\s','Parque ',b)
    if b: b=' '.join(w if w.lower() in('da','de','do','das','dos','e') else (w[:1].upper()+w[1:]) for w in b.split())
    return b
CATS=[('asfalto',r'asfalt|tapa.?burac|buraco|recape|pavimenta|afundamento|cratera|nivelamento|paralelep'),
('agua',r'\bdae\b|vazamento|esgoto|boca de lobo|bueiro|galeria|agua|hidrometro|caixa de inspec|drenagem|alagament|enchente'),
('arvore',r'arvore|poda|galho|tronco|raiz|toco|extracao'),
('limpeza',r'capina|rocag|roçag|limpeza|entulho|lixo|mato|zeladoria|descarte|terreno|varricao|cata.?treco|ecoponto'),
('luz',r'ilumina|lampada|luminaria|poste|cpfl|fiação|fiacao|fios'),
('transito',r'lombada|redutor|sinaliza|faixa|semaforo|utransv|placa|transito|estacion|ciclov|pintura de solo|repintura'),
('calcada',r'calcada|passeio|guia|sarjeta|acessib|rampa'),
('praca',r'praca|playground|academia|parque|quadra|campo|area de lazer|sistema de recreio'),
('outro','.')]
def cat(e):
    n=N(e)
    for k,r in CATS:
        if re.search(r,n): return k
    return 'outro'
CATN={'asfalto':'Asfalto e buracos','agua':'Água, esgoto e vazamentos','arvore':'Árvores e poda','limpeza':'Limpeza e mato','luz':'Iluminação e fiação','transito':'Trânsito e sinalização','calcada':'Calçadas','praca':'Praças e lazer','outro':'Outros pedidos'}
