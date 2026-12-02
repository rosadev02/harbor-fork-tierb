#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_tierB.py - worker SELF-CONTAINED do fork harbor para o modelo Tier B do 10 ETH.

ORIGEM
------
Fork de Rocket-Harbor-420/harbor-puzzle-compute (MIT): workers de CPU opt-in via
GitHub Actions, gratis em repo publico. O harbor original roda SO a hipotese
"RO1 + 5 coin words em 6 caminhos nao-default". Este fork troca o worker para
rodar o NOSSO modelo Tier B (o unico lead documentado ainda nao executado):

    ancoras   : dutch@1, fog@5, parrot@12   (declaradas pelo autor como POSICAO)
    video fixo: lake sing song goat          (+ fog + parrot = as 6 do video)
    post      : dutch + fiber + fork + 1 das 8 plantadas + 2 das 70 de PROSA
    caminho   : m/44'/60'/0'/0/0 (MetaMask), checksum BIP-39 valido, 12 distintas

    => C(8,1) x C(70,2) = 8 x 2415 = 19.320 conjuntos x 9! arranjos
       ~438 milhoes de derivacoes apos o pre-filtro de checksum (15/16 descartado)

DERIVACAO CERTIFICADA
--------------------
`derive`/`checksum_ok` sao copia literal do master.py deste projeto, certificada
contra o vetor canonico BIP-39 (abandon*11+about -> 0x9858...). O --mode selftest
RE-VERIFICA isso no runner antes de qualquer busca (regra de ouro do projeto).

SEGURANCA (herdada do harbor)
-----------------------------
O worker NUNCA imprime nem sobe o mnemonico em claro. Se achar, criptografa a frase
com a chave publica RSA do operador (config/operator-hit-public.pem, OAEP-SHA256) e
grava SO `encrypted_hit.bin`. A chave privada fica apenas na maquina do operador,
fora deste repo. Um hit ainda exige conferencia de saldo e revisao humana.

USO
---
  python run_tierB.py --mode selftest
  python run_tierB.py --mode search --shard 0 --shards 40 --workers 2 \
                      --pubkey ../config/operator-hit-public.pem --results ../results
"""
import argparse, hashlib, hmac, itertools, json, os, struct, sys, time
from math import comb
from multiprocessing import Pool, cpu_count

import coincurve
from Crypto.Hash import keccak
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_OAEP

HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = open(os.path.join(HERE, 'bip39.txt'), encoding='utf-8').read().split()
IDX = {w: i for i, w in enumerate(WORDS)}
WORDSET = set(WORDS)
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
TARGET = "0x9c2f44efad0c1e852a09df9939e6daf061140caf"

# ---------------------------------------------------------- derivacao certificada
def checksum_ok(ws):
    b = 0
    for w in ws:
        b = (b << 11) | IDX[w]
    return (hashlib.sha256((b >> 4).to_bytes(16, 'big')).digest()[0] >> 4) == (b & 0xF)

def _node_m44_60_0_0(ws):
    """no pai m/44'/60'/0'/0 — PBKDF2 (caro) feito UMA vez; reusado por todos os indices de conta."""
    seed = hashlib.pbkdf2_hmac('sha512', (' '.join(ws)).encode(), b'mnemonic', 2048)
    I = hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()
    k, c = I[:32], I[32:]
    for i in (0x8000002C, 0x8000003C, 0x80000000, 0):     # 44' 60' 0' 0  (sem o indice final)
        d = (b'\x00' + k + struct.pack('>I', i)) if i >= 0x80000000 else \
            (coincurve.PrivateKey(k).public_key.format(True) + struct.pack('>I', i))
        I = hmac.new(c, d, hashlib.sha512).digest()
        k = ((int.from_bytes(I[:32], 'big') + int.from_bytes(k, 'big')) % N).to_bytes(32, 'big')
        c = I[32:]
    return k, c

def _addr_at(k, c, idx):
    """endereco MetaMask em m/44'/60'/0'/0/idx (child nao-endurecido, barato)."""
    d = coincurve.PrivateKey(k).public_key.format(True) + struct.pack('>I', idx)
    I = hmac.new(c, d, hashlib.sha512).digest()
    k2 = ((int.from_bytes(I[:32], 'big') + int.from_bytes(k, 'big')) % N).to_bytes(32, 'big')
    pub = coincurve.PrivateKey(k2).public_key.format(False)[1:]
    h = keccak.new(digest_bits=256); h.update(pub)
    return '0x' + h.digest()[-20:].hex()

def derive(ws):
    """indice 0 — comportamento certificado inalterado."""
    k, c = _node_m44_60_0_0(ws)
    return _addr_at(k, c, 0)

def derive_indices(ws, n):
    """enderecos dos indices de conta 0..n-1 reusando o no pai (PBKDF2 uma vez so)."""
    k, c = _node_m44_60_0_0(ws)
    return [_addr_at(k, c, i) for i in range(n)]

# ------------------------------------------------------------------- modelo Tier B
ANCORAS = {0: 'dutch', 4: 'fog', 11: 'parrot'}          # 0-indexado
LIVRES = [1, 2, 3, 5, 6, 7, 8, 9, 10]                   # 9 posicoes livres
VIDEO = ['lake', 'sing', 'song', 'goat']
OBRIG = ['fiber', 'fork']
PA = ['round', 'cattle', 'forest', 'wood', 'rib', 'roast', 'dinner', 'fresh']
W0 = """chase spike crazy profit gain capital coin spend head hard trade stay wait high
mind idea true total initial current soon behind left man month year good great best
time day please know come act bring ten one""".split()
W1 = "market season top update sponsor possible".split()
W2 = """address all easy expect have hidden make more now phrase post rather seed that
then they this title very video what when where will word you""".split()
PROSA = W0 + W1 + W2                                     # 70 palavras

def conjuntos():
    """Tier B, ordem deterministica (peso da prosa primeiro) -> indices estaveis entre shards."""
    for xy in itertools.combinations(PROSA, 2):
        for p in PA:
            yield VIDEO + OBRIG + [p] + list(xy)

def frases(nove):
    base = [None] * 12
    for p, w in ANCORAS.items():
        base[p] = w
    for pm in itertools.permutations(nove):
        f = base[:]
        for p, w in zip(LIVRES, pm):
            f[p] = w
        yield f

INDICES = 1   # nº de indices de conta a testar (0..INDICES-1); 1 = so a conta 0 (Tier B classico)

def worker(nove):
    for f in frases(nove):
        if checksum_ok(f):
            if INDICES <= 1:
                if derive(f) == TARGET:
                    return f
            elif TARGET in derive_indices(f, INDICES):
                return f
    return None

# ------------------------------------------------------------------------ selftest
def selftest():
    kat = ['abandon'] * 11 + ['about']
    assert checksum_ok(kat), "pre-filtro de checksum falhou"
    assert derive(kat) == '0x9858effd232b4033e47d90003d41ec34ecaeda94', "derivacao ERRADA"
    # multi-indice: o no pai reusado tem que dar o MESMO endereco no indice 0
    assert derive_indices(kat, 3)[0] == '0x9858effd232b4033e47d90003d41ec34ecaeda94', "derive_indices[0] ERRADO"
    assert len(derive_indices(kat, 6)) == 6
    assert not checksum_ok(['abandon'] * 12), "pre-filtro aceitou frase invalida"
    todas = VIDEO + OBRIG + PA + PROSA + list(ANCORAS.values())
    fora = [w for w in todas if w not in WORDSET]
    assert not fora, f"fora da BIP-39: {fora}"
    assert len(set(todas)) == len(todas), "palavra duplicada entre as listas"
    assert len(PROSA) == 70, len(PROSA)
    n = comb(70, 2) * comb(8, 1)
    assert n == 19320, n
    f = next(frases(VIDEO + OBRIG + [PA[0]] + PROSA[:2]))
    assert len(f) == 12 and None not in f and len(set(f)) == 12
    assert f[0] == 'dutch' and f[4] == 'fog' and f[11] == 'parrot'
    print("SELFTEST OK: 0x9858effd232b4033e47d90003d41ec34ecaeda94")
    print(f"  derivacao certificada contra o vetor canonico BIP-39 + controle negativo")
    print(f"  Tier B: {n:,} conjuntos x 9! = {n*362880:,} arranjos (~{n*362880//16:,} derivacoes)")
    print(f"  ancoras dutch@1 fog@5 parrot@12 ; video fixo {' '.join(VIDEO)} ; +fiber +fork")
    if INDICES > 1:
        print(f"  MODO MULTI-INDICE: testando contas 0..{INDICES-1} por seed (no pai reusado)")

# -------------------------------------------------------------------------- search
def shard_slice(shards, shard):
    units = list(conjuntos())
    assert len(units) == 19320, len(units)
    a = shard * len(units) // shards
    b = (shard + 1) * len(units) // shards
    return units, a, b

def encrypt_hit(phrase_words, pubkey_path, out_path):
    from Crypto.Hash import SHA256
    pub = RSA.import_key(open(pubkey_path, 'rb').read())
    cipher = PKCS1_OAEP.new(pub, hashAlgo=SHA256)
    blob = cipher.encrypt((' '.join(phrase_words)).encode('utf-8'))
    with open(out_path, 'wb') as fh:
        fh.write(blob)

def search(shards, shard, workers, pubkey_path, results_dir):
    units, a, b = shard_slice(shards, shard)
    mine = units[a:b]
    outdir = os.path.join(results_dir, f"shard-{shard:02d}")
    os.makedirs(outdir, exist_ok=True)
    cov = open(os.path.join(outdir, 'coverage.tsv'), 'w', encoding='utf-8')
    print(f"shard {shard}/{shards}: unidades [{a},{b}) = {len(mine)} conjuntos; workers={workers}",
          flush=True)
    t0 = time.time()
    found = None
    with Pool(workers) as p:
        for u, r in zip(mine, p.imap(worker, mine, chunksize=1)):
            cov.write('\t'.join(u) + '\tdone\n'); cov.flush()
            if r:
                found = r
                break
    cov.close()
    summary = {
        "shard": shard, "shards": shards, "unit_lo": a, "unit_hi": b,
        "units_done": len(mine), "seconds": round(time.time() - t0, 1),
        "found": found is not None, "plaintext_logged_or_uploaded": False,
    }
    if found is not None:
        if not pubkey_path or not os.path.exists(pubkey_path):
            # fail-safe: nunca vaza em claro; aborta pedindo a chave publica
            summary["error"] = "HIT sem chave publica para criptografar - defina --pubkey"
            print("*** HIT, mas sem chave publica! NAO vou imprimir a frase. ***", flush=True)
        else:
            encrypt_hit(found, pubkey_path, os.path.join(outdir, 'encrypted_hit.bin'))
            print("*** HIT encontrado — frase criptografada em encrypted_hit.bin ***", flush=True)
    with open(os.path.join(outdir, 'summary.json'), 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, indent=2)
    print(f"shard {shard} fim: {summary['units_done']} conjuntos, "
          f"{summary['seconds']}s, found={summary['found']}", flush=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['selftest', 'search'], default='selftest')
    ap.add_argument('--shard', type=int, default=0)
    ap.add_argument('--shards', type=int, default=40)
    ap.add_argument('--workers', type=int, choices=[1, 2, 4], default=4)
    ap.add_argument('--pubkey', default=os.path.join(HERE, '..', 'config', 'operator-hit-public.pem'))
    ap.add_argument('--results', default=os.path.join(HERE, '..', 'results'))
    ap.add_argument('--indices', type=int, default=1, help="nº de contas 0..n-1 por seed (1=Tier B classico)")
    args = ap.parse_args()
    global INDICES
    INDICES = max(1, args.indices)
    if args.mode == 'selftest':
        selftest()
    else:
        selftest()  # regra de ouro: sempre revalida antes de buscar
        assert 0 <= args.shard < args.shards, "shard fora do intervalo"
        search(args.shards, args.shard, args.workers, args.pubkey, args.results)

if __name__ == '__main__':
    main()
