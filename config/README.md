# Chave do operador (criptografia de hit)

Se um shard achar a frase, ele **nunca** a imprime nem sobe em claro: criptografa
com a chave **pública** RSA aqui (`operator-hit-public.pem`, OAEP-SHA256) e grava só
`encrypted_hit.bin`. A chave **privada** fica apenas na sua máquina, **fora deste repo**.

## Já tem um par gerado

- `operator-hit-public.pem` (neste repo) — pode commitar, é pública.
- A privada foi gerada em `OPERATOR_PRIVATE_KEY_DO_NOT_COMMIT.pem` na raiz do projeto
  `puzzle/` (NÃO está neste fork; o `.gitignore` também barra `*PRIVATE*.pem` por segurança).
  **Guarde-a. Sem ela não dá pra ler um hit.**

## Para gerar o seu próprio par (recomendado antes de publicar)

```bash
openssl genrsa -out operator-private.pem 3072
openssl rsa -in operator-private.pem -pubout -out operator-hit-public.pem
# mova operator-private.pem para um lugar seguro FORA do repo; commite só a pública
```

## Para decriptar um hit

```bash
python3 - <<'PY'
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_OAEP
from Crypto.Hash import SHA256
priv = RSA.import_key(open('CAMINHO/para/operator-private.pem','rb').read())
blob = open('encrypted_hit.bin','rb').read()
print(PKCS1_OAEP.new(priv, hashAlgo=SHA256).decrypt(blob).decode())
PY
```

Um hit ainda exige conferência de saldo ao vivo e revisão humana antes de qualquer
transação. **Nunca** publique a chave privada nem a frase decriptada.
