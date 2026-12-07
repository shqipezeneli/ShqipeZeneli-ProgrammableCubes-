"""Append this cell after attaching the verified bundle as a Kaggle dataset."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import json
import sys
import hashlib
import numpy as np

# Find only the named manifest at bounded depths; do not recursively scan all files.
kandidate = [Path.cwd(), Path.cwd().parent, Path.cwd() / 'vazhdimi_tri_instancave']
inputi = Path('/kaggle/input')
if inputi.is_dir():
    for modeli in [
        'ESA_FINAL_MANIFEST.json', '*/ESA_FINAL_MANIFEST.json',
        '*/*/ESA_FINAL_MANIFEST.json', '*/*/*/ESA_FINAL_MANIFEST.json',
        '*/*/*/*/ESA_FINAL_MANIFEST.json', '*/*/*/*/*/ESA_FINAL_MANIFEST.json'
    ]:
        kandidate.extend(p.parent for p in inputi.glob(modeli))
paketat = []
for p in kandidate:
    f = p / 'ESA_FINAL_MANIFEST.json'
    if f.is_file() and p.resolve() not in paketat:
        if json.loads(f.read_text(encoding='utf-8')).get('format') == 'ESA_SpOC3_verified_bundle_v1':
            paketat.append(p.resolve())
if len(paketat) != 1:
    raise RuntimeError(f'Pritej një paketë finale; u gjetën {len(paketat)}.')
paketa = paketat[0]
sys.path.insert(0, str(paketa / 'code'))
from final_tools import verify_all

# Every candidate is replayed with the official simulator before any import.
raportet, gjendjet = verify_all(paketa)

projekti = Path('/kaggle/working/ESA_Projekti_Im')
rrenja_importit = Path(globals().get('folderi_kerkimit', projekti))
if not rrenja_importit.is_dir():
    raise RuntimeError('Rikthe fillimisht folderin e projektit në Working.')

shenja = uuid4().hex
importuar = {}
for raporti in raportet:
    instanca = raporti['instanca']
    k = np.load(paketa / 'champions' / instanca / 'final' / 'best.npy', allow_pickle=False)
    raporti = dict(raporti)
    raporti.update(
        metoda='continuous_import_i_verifikuar',
        koha_utc=datetime.now(timezone.utc).isoformat(),
        verifikuar_me_simulatorin_zyrtar=True,
        burimi_paketes=str(paketa)
    )
    folderi = rrenja_importit / 'experiments' / instanca / ('continuous_import_' + shenja)
    folderi.mkdir(parents=True, exist_ok=False)
    file_best = folderi / 'chromosome.npy'
    with file_best.open('xb') as f:
        np.save(f, k, allow_pickle=False)
    if hashlib.sha256(file_best.read_bytes()).hexdigest() != raporti['chromosome_sha256']:
        raise RuntimeError('Kopja nuk përputhet: ' + instanca)
    np.save(folderi / 'final_positions.npy', gjendjet[instanca]['positions'], allow_pickle=False)
    (folderi / 'result.json').write_text(
        json.dumps(raporti, ensure_ascii=False, indent=2), encoding='utf-8'
    )
    importuar[instanca] = dict(kromozomi=k, raporti=raporti, skedari=file_best)

    # Update in-memory contexts only if this candidate improves them.
    for emri_kontekstit in ['kontekstet', 'kontekstet_kerkimit', 'kontekstet_nates']:
        kontekst = globals().get(emri_kontekstit, {})
        if instanca in kontekst:
            c = kontekst[instanca]
            if raporti['fitness_zyrtar'] < float(c['fitness']) - 1e-12:
                c.update(best=k.copy(), fitness=raporti['fitness_zyrtar'],
                         kube_sakte=raporti['kube_sakte'], burimi_best=file_best)

    prapashtesa = {'ISS':'iss', 'JWST':'jwst', 'Enterprise':'enterprise'}[instanca]
    variabli_fitness = 'fitness_best_' + prapashtesa
    meparshem = globals().get(variabli_fitness)
    if meparshem is None or raporti['fitness_zyrtar'] < float(meparshem) - 1e-12:
        globals()['best_' + prapashtesa] = k.copy()
        globals()[variabli_fitness] = raporti['fitness_zyrtar']
        globals()['burimi_best_' + prapashtesa] = file_best

print('\nImporti përfundoi në foldera të rinj; skedarët ekzistues nuk u mbishkruan.')
for instanca, info in importuar.items():
    r=info['raporti']
    print(instanca, r['kube_sakte'], '/', r['kube_gjithsej'],
          '| fitness', r['fitness_zyrtar'], '| komanda', r['komanda'])
