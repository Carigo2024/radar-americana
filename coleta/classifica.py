import re,unicodedata
def _n(s): return unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
HOM_MOC=r'aplaus|congratula|pesar|falecimento|louvor|reconhecimento|homenage|parabeniz|felicita|enalte|cumpriment|honra|agradec'
COB_MOC=r'apel|repudi|protest|indign|cobr|solicit|reivindic|alerta'
def grupo(tipo,ementa):
    e=_n(ementa); t=_n(tipo)
    if t=='indicacao': return 'pedido'
    if t=='requerimento': return 'cobranca'
    if t=='mocao':
        if re.match(r'\W*(mocao de )?apoio',e): return 'outro'
        if re.search(COB_MOC,e[:160]): return 'cobranca'
        if re.search(HOM_MOC,e[:160]): return 'homenagem'
        return 'outro'
    if t=='projeto de decreto legislativo':
        if re.search(r'conce\w+ .{0,30}(titulo|medalha|honraria|premio|diploma|comenda)|cidadao|cidada',e): return 'homenagem'
        return 'lei'
    if t=='projeto de lei':
        if re.search(r'^\W*(denomina|da denominacao|denominad|altera a denominacao)',e) or re.search(r'denomina (praca|rua|avenida|via|viela|logradouro|alameda|travessa|predio|proprio|unidade|escola|centro|ginasio|campo|parque|estrada|rotatoria|ponte|largo)',e): return 'homenagem'
        if re.search(r'calendario (oficial|de eventos)|institui (o|a) .{0,6}(dia|semana|mes|festa|festival)\b|institui o .?dia|institui a .?semana|institui o .?mes|data comemorativa',e): return 'homenagem'
        return 'lei'
    return 'lei'
NOMES={'pedido':'Pedidos de melhoria','cobranca':'Perguntas e cobranças','homenagem':'Homenagens','lei':'Propostas de lei','outro':'Outros'}
