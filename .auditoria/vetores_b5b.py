import base64, json, sys
sys.path.insert(0, ".")
from gaspar.sms import crypto

curto = base64.b64encode(b"gaspar-ponte-curta").decode("ascii")
chave = crypto.key_from_base64(curto)
claro = json.dumps({"v":1,"tipo":"resposta","referencia":"hub-0003","de":"+5541988887777",
                    "texto":"Não vou conseguir retirar hoje — pode remarcar? Coração, atenção R$ 12,34 ✓",
                    "quando":1766000200.0,"dispositivo":"celular-loja"},
                   ensure_ascii=False, separators=(",",":"))
blob = crypto.encrypt(chave, claro.encode("utf-8"))
b64 = base64.b64encode(blob).decode("ascii")
print("claro_json:", json.dumps(claro, ensure_ascii=False))
print("bytes_utf8:", len(claro.encode("utf-8")), "blob:", len(blob))
print("blob_b64:", b64)
java = "".join("\u%04x" % ord(c) if ord(c) > 127 else c for c in claro)
print("java_ascii:", json.dumps(java, ensure_ascii=True))
