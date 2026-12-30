"""Insert the D1-D6 registration blocks with the CRLF endings each file uses."""

from pathlib import Path

ROOT = Path(".")


def crlf(text: str) -> bytes:
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


manual = (ROOT / ".auditoria/bloco_manual.md").read_text(encoding="utf-8")
spec = (ROOT / ".auditoria/bloco_spec.txt").read_text(encoding="utf-8")
ignore_note = (
    "# Copia de trabalho das auditorias: sondas independentes e logs de gate de um\n"
    "# dia de conferencia. Material local, nao faz parte do produto.\n"
    ".auditoria/\n"
)

# 1) manual tecnico: nova secao antes de "## Canal de atualizacao".
path = ROOT / "manual-tecnico/tecnico.md"
raw = path.read_bytes()
anchor = "## Canal de atualização\r\n".encode("utf-8")
assert raw.count(anchor) == 1, "ancora do manual nao e unica"
path.write_bytes(raw.replace(anchor, crlf(manual), 1))
print("manual: bloco inserido")

# 2) dois specs: nota D6 antes do comentario da lista fixa.
for name in ("packaging/windows/gaspar.spec", "packaging/linux/gaspar.spec"):
    path = ROOT / name
    raw = path.read_bytes()
    anchor = "# Lista fixa: a ponte de SMS e importada em tempo de execucao pelo Gaspar.\r\n".encode("utf-8")
    assert raw.count(anchor) == 1, f"ancora unica esperada em {name}"
    assert b"gaspar.messaging" not in raw, f"{name} ja tem a nota"
    path.write_bytes(raw.replace(anchor, crlf(spec) + b"\r\n" + anchor, 1))
    print(f"spec: nota inserida em {name}")

# 3) .gitignore: material local de auditoria fora do repositorio.
path = ROOT / ".gitignore"
raw = path.read_bytes()
anchor = b"vibe_images/\r\n"
assert raw.count(anchor) == 1, "ancora do .gitignore nao e unica"
assert b".auditoria" not in raw, ".gitignore ja cobre .auditoria"
path.write_bytes(raw.replace(anchor, anchor + crlf(ignore_note), 1))
print("gitignore: .auditoria/ declarado material local")
