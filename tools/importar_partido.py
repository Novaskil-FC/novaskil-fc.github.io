"""Añade a la web un partido copiado con el marcador de EA FC Stats.

Uso:  python tools/importar_partido.py partido.txt [--guardar]
      (partido.txt contiene el texto que empieza por NOVASKIL-PARTIDO; puede haber varios, uno por línea)
Sin --guardar solo muestra lo que cambiaría.

Reglas (las mismas que se siguen a mano):
- id del partido: 'm' + letra de la liga (V/A/G/E) + AAAAMMDD + HHMM.
- Si ya hay un partido pendiente ese día contra ese rival, se rellena ese.
- Nota 0 (desconectado) o exactamente 3 (fallo de la fuente) -> sin nota.
- Cuentas secundarias -> nombre principal (ALIAS).
- Posición de cada jugador: la que más ha usado en sus últimos partidos dentro de la misma línea
  (portero/defensa/medio/delantero); si no, la de la plantilla.
- MVP: jugador de Novaskil con mom=1.
- También añade la entrada de detalles.json (estadísticas y alineación rival).
No toca clasificaciones, noticias ni trayectorias: eso se sigue actualizando aparte.
"""
import json, re, sys, collections, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, 'index.html')
DET = os.path.join(ROOT, 'detalles.json')
COMP = {267: ('VPCL ONE', 'V'), 261: ('AFJ 5B', 'A'), 292: ('VPG 5A', 'G'), 272: ('ECL 3A', 'E')}
ALIAS = {'Ivito': 'LPE_Ivito', 'Xx_PsIcOpAtX_': 'Xx_PsIcOpAtX_xX', 'Xnatxolp': 'Xnatxo-_-FRAQxX',
         'Marius29': 'marius_p_lz', 'Magik27': 'floorovk879'}
LINE = {'POR': 'g', 'DFC': 'd', 'CAR': 'd', 'CAI': 'd', 'CAD': 'd', 'MCD': 'm', 'MC': 'm', 'MCO': 'm', 'DC': 'f'}
ORDER = ['POR', 'DFC', 'CAI', 'CAR', 'CAD', 'MCD', 'MC', 'MCO', 'DC']
DEFAULT = {'g': 'POR', 'd': 'DFC', 'm': 'MC', 'f': 'DC'}
nk = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())


def rating(r):
    return None if r in (None, 0, 3) else r


def load():
    t = open(IDX, encoding='utf-8').read()
    m = re.search(r'(<script id="state" type="application/json">)(.*?)(</script>)', t, re.S)
    return t, m, json.loads(m.group(2))


def pos_for(s, name, line):
    seen = collections.Counter()
    played = sorted([x for x in s['matches'] if x.get('lu') and isinstance(x.get('gf'), int)], key=lambda x: (x['date'], x.get('time') or ''))
    for m in played[-8:]:
        for p in m['lu']:
            if p['n'] == name and LINE.get(p.get('p')) == line:
                seen[p['p']] += 1
    if seen:
        return seen.most_common(1)[0][0]
    sq = next((q for q in s['squad'] if q['n'] == name), None)
    if sq and LINE.get(sq.get('pos')) == line:
        return sq['pos']
    return DEFAULT.get(line, 'MC')


def apply(s, det, D, log):
    if D['cid'] not in COMP:
        log.append('  ! Liga %s (%s) no está en la web: no se añade.' % (D['comp'], D['cid']))
        return
    comp, L = COMP[D['cid']]
    mid = 'm' + L + D['date'].replace('-', '') + D['time'].replace(':', '')
    rival = D['rival']
    # usar el nombre del rival que ya tiene la web
    for m in s['matches']:
        if nk(m['rival']) == nk(rival):
            rival = m['rival']
            break
    old = next((m for m in s['matches'] if m['id'] == mid), None) or \
        next((m for m in s['matches'] if m['comp'] == comp and m['date'] == D['date'] and nk(m['rival']) == nk(rival) and not isinstance(m.get('gf'), int)), None)
    known = {p['n']: p.get('p') for p in (old or {}).get('lu') or []}  # posiciones ya puestas se respetan
    lu = []
    for n, line, g, a, r, mom, mins in D['nv']:
        n = ALIAS.get(n, n)
        lu.append({'n': n, 'g': g, 'a': a, 'r': rating(r), 'p': known.get(n) or pos_for(s, n, line)})
    lu.sort(key=lambda x: ORDER.index(x['p']) if x['p'] in ORDER else 99)
    mvp = next((ALIAS.get(x[0], x[0]) for x in D['nv'] if x[5]), None)
    new = {'id': mid, 'date': D['date'], 'time': D['time'], 'comp': comp, 'rival': rival, 'home': D['home'],
           'gf': D['gf'], 'ga': D['ga'], 'lu': lu, 'mvp': mvp, 's': 1}
    if not lu:
        del new['lu']
    if not mvp:
        del new['mvp']
    if D.get('eid', 0) < 0:  # id negativo en EA FC Stats = partido ganado o perdido por incomparecencia
        new['wo'] = True
    res = '%s %s %s %s %d-%d %s' % (comp, D['date'], D['time'], 'vs' if D['home'] else 'en casa de', D['gf'], D['ga'], rival)
    if old:
        keep = {k: old[k] for k in old if k not in new}
        norm = lambda l: sorted(json.dumps(p, sort_keys=True) for p in l or [])
        if all(old.get(k) == new[k] for k in new if k != 'lu') and norm(old.get('lu')) == norm(new.get('lu')):
            log.append('  = Ya estaba igual en la web: ' + res)
        else:
            if isinstance(old.get('gf'), int):
                diffs = [k for k in new if old.get(k) != new[k]]
                log.append('  ~ Actualizado (' + ', '.join(diffs) + '): ' + res)
            else:
                log.append('  + Resultado añadido al partido pendiente: ' + res)
            old.clear(); old.update(new); old.update(keep)
    else:
        s['matches'].append(new)
        s['_added'] = True
        log.append('  + Partido nuevo: ' + res)
    for p in lu:
        if not any(q['n'] == p['n'] for q in s['squad']):
            log.append('  ! %s no está en la plantilla de la web (¿fichaje o cuenta secundaria?)' % p['n'])
    if lu: log.append('    MVP: %s · jugadores: %s' % (mvp or '-', ', '.join('%s %s%s%s' % (p['p'], p['n'], (' %sg' % p['g']) if p['g'] else '', (' %sa' % p['a']) if p['a'] else '') for p in lu)))
    if not D['nv'] and not D['rv']:
        return
    det[mid] = {'n': D['sn'], 'r': D['sr'], 'rv': [[x[0], x[1], x[2], x[3], rating(x[4]), x[5]] for x in D['rv']]}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    save = '--guardar' in sys.argv
    raw = open(args[0], encoding='utf-8').read() if args else sys.stdin.read()
    items = [json.loads(x) for x in re.findall(r'NOVASKIL-PARTIDO\s+(\{.*?\})(?=\s*NOVASKIL-PARTIDO|\s*$)', raw.strip(), re.S)]
    if not items:
        sys.exit('No hay ningún texto NOVASKIL-PARTIDO.')
    t, m, s = load()
    det = json.load(open(DET, encoding='utf-8'))
    log = []
    for D in items:
        apply(s, det, D, log)
    if s.pop('_added', None):
        s['matches'].sort(key=lambda x: (x['date'], x.get('time') or ''))
    print('\n'.join(log))
    if save:
        js = json.dumps(s, ensure_ascii=False).replace('</', '<\\/')
        open(IDX, 'w', encoding='utf-8', newline='\n').write(t[:m.start(2)] + js + t[m.end(2):])
        json.dump(det, open(DET, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('Guardado en index.html y detalles.json.')
    else:
        print('(Solo vista previa: añade --guardar para escribirlo.)')


if __name__ == '__main__':
    main()
