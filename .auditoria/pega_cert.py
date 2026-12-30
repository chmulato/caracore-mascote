import re, subprocess, sys
dados = open(sys.argv[1], "rb").read()
marc = b"\x30\x82"
padrao = re.compile(rb"\x30\x82(..)\x30\x82(..)\xa0\x03\x02\x01\x02\x02", re.S)
for m in padrao.finditer(dados):
    corpo = int.from_bytes(m.group(1), "big")
    ini = m.start()
    der = dados[ini:ini + 4 + corpo]
    r = subprocess.run(["openssl", "x509", "-inform", "DER", "-noout", "-dates", "-subject"],
                       input=der, capture_output=True)
    if r.returncode == 0:
        print("offset", ini, "|", r.stdout.decode().strip().replace("\n", " | "))
        open(".auditoria/apk17/signer.der", "wb").write(der)
        break
else:
    print("nenhum X.509 encontrado no bloco de assinatura")
