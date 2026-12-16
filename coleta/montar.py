"""Monta o site estático em _site/ a partir do modelo e dos dados coletados.

Uso: python coleta/montar.py <pasta_de_trabalho> <pasta_saida>
"""
import os, shutil, sys

T, OUT = sys.argv[1], sys.argv[2]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(OUT, 'p'), exist_ok=True)
modelo = open(os.path.join(RAIZ, 'site/template.html'), encoding='utf-8').read()
ler = lambda n: open(os.path.join(T, 'site_dados', n), encoding='utf-8').read().replace('</', '<\\/')
pagina = modelo.replace('__DADOS__', ler('dados.json')).replace('__TOP__', ler('top.json'))
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(pagina)
shutil.copy(os.path.join(T, 'site_dados/locais.json'), OUT)
for f in os.listdir(os.path.join(T, 'site_dados/p')):
    shutil.copy(os.path.join(T, 'site_dados/p', f), os.path.join(OUT, 'p'))
if os.path.exists(os.path.join(RAIZ, 'CNAME')):
    shutil.copy(os.path.join(RAIZ, 'CNAME'), OUT)
open(os.path.join(OUT, '.nojekyll'), 'w').close()
print('Site montado em', OUT)
