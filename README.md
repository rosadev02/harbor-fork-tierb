# harbor-fork — Tier B do 10 ETH Challenge em GitHub Actions

Fork de [`Rocket-Harbor-420/harbor-puzzle-compute`](https://github.com/Rocket-Harbor-420/harbor-puzzle-compute)
(MIT): workers de CPU **opt-in e gratuitos** via GitHub Actions, em repo público.

O harbor original roda só uma hipótese fixa (RO1 + 5 coin words em 6 caminhos não-default).
**Este fork troca o worker** para rodar o **modelo Tier B** — o único lead documentado do
10 ETH Challenge ainda não executado por força bruta completa.

## O modelo Tier B

| campo | valor |
|---|---|
| âncoras | `dutch`@1, `fog`@5, `parrot`@12 (posição declarada pelo autor) |
| vídeo fixo | `lake sing song goat` (+ fog + parrot = as 6 do vídeo) |
| post | `dutch` + `fiber` + `fork` + **1 das 8 plantadas** + **2 das 70 de prosa** |
| caminho | `m/44'/60'/0'/0/0` (MetaMask), checksum BIP-39 válido, 12 distintas |
| espaço | C(8,1)·C(70,2) = **19.320 conjuntos** × 9! = ~**438 milhões de derivações** |
| cloud | **60 shards** × 4 cores, 20 concorrentes → **~10 h grátis** (vs ~65 h na CPU local) |

Hipótese: as âncoras + fiber/fork estão certas, o lado-vídeo é exatamente essas 6, e a(s)
palavra(s) que faltam estão **escritas na prosa do post** (não só nas frases plantadas).

## Por que isto existe

Na minha CPU o Tier B leva **~65 h**. Distribuído em **60 shards (20 concorrentes × 4 cores)**
nos runners gratuitos, roda em **~10 h de wall-time, de graça** (o gargalo é o limite de 20 jobs
concorrentes do tier free; GitHub Pro dá 40 → ~5 h). Não precisa de GPU paga nem da máquina local
ligada, e roda em paralelo ao que já ataca aqui.

## Como publicar e rodar (você, no seu GitHub)

```bash
cd harbor_fork
git init && git add . && git commit -m "Tier B worker (fork do harbor-puzzle-compute)"
gh repo create harbor-fork-tierb --public --source=. --push
```

Depois, no GitHub:
1. Aba **Actions** → **Tier B puzzle workers** → **Run workflow**.
2. Rode **`selftest`** primeiro (valida a derivação contra o vetor canônico BIP-39).
3. Rode **`search`** — dispara `preflight` (confere o escrow) + **60 shards** (20 por vez, ~10 h total).
4. Abra **`summarize`** ao fim: diz quantos conjuntos varreu e se houve HIT.

## Segurança (herdada do harbor)

- O worker **nunca** imprime nem sobe o mnemônico em claro.
- Se achar, criptografa a frase com a chave **pública** RSA (`config/operator-hit-public.pem`,
  OAEP-SHA256) e grava só `encrypted_hit.bin`. Veja `config/README.md` para decriptar.
- `permissions: contents: read`. Não precisa de carteira, RPC, exchange nem credencial.
- A chave **privada** fica só na sua máquina (`.gitignore` barra `*PRIVATE*.pem`).

## Regra de ouro

Todo `search` roda o `selftest` antes (revalida a derivação no runner). Se o vetor
canônico não bater, aborta — nenhum resultado sai sem a derivação certificada.

## Verificado localmente

- `python worker/run_tierB.py --mode selftest` → `SELFTEST OK: 0x9858…` + 19.320 conjuntos.
- `search` de 1 unidade → gera `coverage.tsv` + `summary.json` sem erro.

Crédito: base MIT de `Rocket-Harbor-420/harbor-puzzle-compute`.
