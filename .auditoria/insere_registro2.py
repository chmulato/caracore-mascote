"""Nota D6 nos dois specs (LF) e .auditoria/ no .gitignore (CRLF)."""

from pathlib import Path

ROOT = Path(".")
spec = (ROOT / ".auditoria/bloco_spec.txt").read_text(encoding="utf-8")

for name in ("packaging/windows/gaspar.spec", "packaging/linux/gaspar.spec"):
    path = ROOT / name
    raw = path.read_bytes()
    anchor = b"# Lista fixa: a ponte de SMS e importada em tempo de execucao pelo Gaspar.\n"
    assert raw.count(anchor) == 1, f"ancora unica esperada em {name}"
    assert b"gaspar.messaging" not in raw, f"{name} ja tem a nota"
    block = spec.encode("utf-8") + b"\n"
    path.write_bytes(raw.replace(anchor, block + anchor, 1))
    print(f"spec: nota D6 inserida em {name}")

path = ROOT / ".gitignore"
raw = path.read_bytes()
anchor = b"vibe_images/\r\n"
assert raw.count(anchor) == 1, "ancora do .gitignore nao e unica"
assert b".auditoria" not in raw, ".gitignore ja cobre .auditoria"
note = (
    "# Copia de trabalho das auditorias: sondas independentes e logs de gate de um\r\n"
    "# dia de conferencia. Material local, nao faz parte do produto.\r\n"
    ".auditoria/\r\n"
).encode("utf-8")
path.write_bytes(raw.replace(anchor, anchor + note, 1))
print("gitignore: .auditoria/ declarado material local")
