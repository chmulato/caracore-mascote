import base64, hashlib, json, os, sys
sys.path.insert(0, ".")
from gaspar.sms import crypto

def vetor(nome, segredo_b64, claro):
    chave = crypto.key_from_base64(segredo_b64)
    blob = crypto.encrypt(chave, claro.encode("utf-8"))
    bruto = base64.b64decode(segredo_b64)
    return {
        "nome": nome,
        "segredo_b64": segredo_b64,
        "segredo_bruto_bytes": len(bruto),
        "chave_hex": chave.hex(),
        "claro": claro,
        "blob_b64": base64.b64encode(blob).decode("ascii"),
        "blob_bytes": len(blob),
    }

curto = base64.b64encode(b"gaspar-ponte-curta").decode("ascii")
exato = base64.b64encode(os.urandom(32)).decode("ascii")
longa = base64.b64encode(os.urandom(48)).decode("ascii")

pedido = json.dumps({"v":1,"tipo":"pedido","referencia":"pdv-0001","origem":"PDV","id_externo":"NF-77",
                     "para":"+5541999998888","texto":"Ola, sua nota fiscal 77 esta pronta.","quando":1766000000.0},
                    ensure_ascii=False, separators=(",",":"))
comprovante = json.dumps({"v":1,"tipo":"comprovante","referencia":"pdv-0001","para":"+5541999998888",
                          "estado":"entregue","quando":1766000060.0,"dispositivo":"celular-loja"},
                         ensure_ascii=False, separators=(",",":"))
acentos = json.dumps({"v":1,"tipo":"resposta","referencia":"hub-0002","de":"+5541988887777",
                      "texto":"Nao vou conseguir retirar hoje, pode remarcar? Coracao e nota R$ 12,34",
                      "quando":1766000100.0,"dispositivo":"celular-loja"}, ensure_ascii=False, separators=(",",":"))

vet = [vetor("curta_sha256", curto, pedido), vetor("exata_32", exato, comprovante),
       vetor("longa_corte_32", longa, acentos)]

# corpo com quebras de linha de 76 colunas, como um e-mail real quebra
v0 = vet[0]["blob_b64"]
quebrado = "\r\n".join(v0[i:i+76] for i in range(0, len(v0), 76))
chave = crypto.key_from_base64(curto)
abre_quebrado = json.loads(crypto.decrypt(chave, base64.b64decode("".join(quebrado.split()))).decode("utf-8"))
print("corpo quebrado abre:", abre_quebrado["referencia"], "|", abre_quebrado["texto"][:20])

# chave errada nunca abre
try:
    crypto.decrypt(crypto.key_from_base64(exato), base64.b64decode(v0))
    print("ERRO: chave errada abriu")
except Exception as exc:
    print("chave errada recusa:", type(exc).__name__)

print(json.dumps(vet, ensure_ascii=False, indent=1))
open(".auditoria/vetores_b5.json","w",encoding="utf-8").write(json.dumps(vet, ensure_ascii=False, indent=1))
