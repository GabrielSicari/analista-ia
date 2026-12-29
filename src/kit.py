"""Prepara e roda tudo dentro desta pasta. Chamado por RODAR.bat (prova 3) e PERGUNTAR.bat (perguntas ao vivo).

Nao pede administrador, nao mexe no registro e nao instala nada fora da pasta. Para desinstalar, apague a pasta.
"""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FERR, MODELOS = RAIZ / "ferramentas", RAIZ / "modelos"
WIN = sys.platform == "win32"
VERSAO = "b13804"
LLAMA = {
    True: (f"llama-{VERSAO}-bin-win-vulkan-x64.zip", "03356849527a30e1e41a72faf9eddd83b355f219e86d26bdf09b8ffa0991a097"),
    False: (f"llama-{VERSAO}-bin-ubuntu-x64.tar.gz", "4ff10e9a136303164434f99497e955d251a85177f978f10a3078d03a8a90a0aa"),
}[WIN]
CHAT = ("Qwen3-4B-Q4_K_M.gguf", "https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf", "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5")
EMBED = ("bge-m3-q8_0.gguf", "https://huggingface.co/ggml-org/bge-m3-Q8_0-GGUF/resolve/main/bge-m3-q8_0.gguf", "aa473d51f451a22f0fcf39ba3330c14bed38a385712b1113440f69df4047a173")
NOME_IA = "Qwen3-4B-Q4_K_M-pc"
FINAL = RAIZ / f"prova/prova3_{NOME_IA}.json"
abertos: list[subprocess.Popen] = []


class Parar(Exception):
    """Erro com mensagem pronta para quem esta usando."""


def confere(arq: Path, sha: str) -> bool:
    if not arq.is_file():
        return False
    h = hashlib.sha256()
    with open(arq, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest() == sha


def baixar(url: str, arq: Path, sha: str) -> None:
    pronto = arq.with_name(arq.name + ".ok")
    if arq.is_file() and pronto.is_file():
        return
    if confere(arq, sha):
        pronto.write_text("conferido")
        return
    arq.parent.mkdir(parents=True, exist_ok=True)
    parte = arq.with_name(arq.name + ".parte")
    for tentativa in range(1, 6):
        ja = parte.stat().st_size if parte.is_file() else 0
        try:
            pedido = urllib.request.Request(url, headers={"User-Agent": "analista-ia-kit", **({"Range": f"bytes={ja}-"} if ja else {})})
            with urllib.request.urlopen(pedido, timeout=60) as r:
                if r.status != 206:
                    ja = 0
                total, feito, visto = ja + int(r.headers.get("Content-Length") or 0), ja, 0.0
                with open(parte, "ab" if ja else "wb") as f:
                    while b := r.read(1 << 20):
                        f.write(b)
                        feito += len(b)
                        if time.time() - visto > 1:
                            visto = time.time()
                            print(f"\r  {arq.name}: {feito / 1e6:,.0f} de {total / 1e6:,.0f} MB   ", end="", flush=True)
            print()
            if total and feito < total:
                raise OSError("a conexao caiu no meio")
            break
        except OSError as e:
            if getattr(e, "code", None) == 416:  # ja estava completo
                break
            print(f"\n  Falhou ({e}). Tentativa {tentativa} de 5.")
            time.sleep(3 * tentativa)
    else:
        raise Parar(f"Nao consegui baixar {arq.name}. Veja a internet e abra de novo: o que ja baixou fica guardado.")
    if not confere(parte, sha):
        parte.unlink()
        raise Parar(f"O arquivo {arq.name} veio diferente do esperado e foi apagado. Abra de novo para baixar outra vez.")
    parte.replace(arq)
    pronto.write_text("conferido")


def servidor_exe() -> Path:
    nome = "llama-server.exe" if WIN else "llama-server"
    pasta = FERR / f"llama-{VERSAO}"
    if not (pasta / "extraido.ok").is_file():
        pacote = FERR / LLAMA[0]
        baixar(f"https://github.com/ggml-org/llama.cpp/releases/download/{VERSAO}/{LLAMA[0]}", pacote, LLAMA[1])
        if WIN:
            with zipfile.ZipFile(pacote) as z:
                z.extractall(pasta)
        else:
            with tarfile.open(pacote) as z:
                z.extractall(pasta, filter="data")
        (pasta / "extraido.ok").write_text("ok")
    achado = next(pasta.rglob(nome), None)
    if not achado:
        raise Parar(f"Nao achei {nome} em {pasta}. O antivirus pode ter bloqueado. Apague a pasta ferramentas e tente de novo.")
    return achado


def escolher_placa(lista: str) -> tuple[str, str] | None:
    """O Ryzen 5 7600 tem um video integrado fraco. Escolhe a placa dedicada: 'RX' primeiro, depois a que nao for a integrada."""
    placas = re.findall(r"^\s*(Vulkan\d+):\s*(.+?)\s*(?:\(\d+ MiB.*)?$", lista, re.M)
    integrada = lambda n: bool(re.fullmatch(r"AMD Radeon(\(TM\))? Graphics.*|.*(UHD|Iris).*|.*llvmpipe.*", n, re.I))
    for teste in (lambda n: re.search(r"\bRX\b|RTX|GTX|\bArc\b", n), lambda n: not integrada(n)):
        for cod, nome in placas:
            if teste(nome):
                return cod, nome
    return None


def porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def subir(exe: Path, rotulo: str, args: list[str]) -> str:
    porta, log = porta_livre(), RAIZ / f"log_{rotulo}.txt"
    saida = open(log, "w", encoding="utf-8")
    p = subprocess.Popen([str(exe), "--host", "127.0.0.1", "--port", str(porta), "-np", "1", *args], stdout=saida, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=exe.parent)
    abertos.append(p)
    direto = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(300):
        if p.poll() is not None:
            fim = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-12:])
            dica = "\nFalta o Visual C++ da Microsoft (vc_redist.x64), que muitos jogos ja instalam." if WIN and p.returncode & 0xFFFFFFFF == 0xC0000135 else ""
            raise Parar(f"O servidor ({rotulo}) fechou sozinho, codigo {p.returncode & 0xFFFFFFFF:#x}.{dica}\n{fim}\nLog completo: {log}")
        try:
            if direto.open(f"http://127.0.0.1:{porta}/health", timeout=2).status == 200:
                return f"http://127.0.0.1:{porta}/v1"
        except OSError:
            pass
        time.sleep(1)
    raise Parar(f"O servidor ({rotulo}) nao respondeu em 5 minutos. Veja {log}")


def fechar() -> None:
    for p in abertos:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()


def preparar() -> dict:
    MODELOS.mkdir(exist_ok=True)
    FERR.mkdir(exist_ok=True)
    falta = sum(g for (n, *_), g in ((CHAT, 2.6e9), (EMBED, 0.7e9)) if not (MODELOS / n).is_file())
    if shutil.disk_usage(RAIZ).free < falta + 5e8:
        raise Parar(f"Falta espaco no disco: sao precisos uns {falta / 1e9 + 0.5:.0f} GB livres.")
    print("[2/4] Baixando o llama.cpp e os modelos (so na primeira vez, uns 3,2 GB)")
    exe = servidor_exe()
    for nome, url, sha in (CHAT, EMBED):
        baixar(url, MODELOS / nome, sha)
    print("[3/4] Ligando a IA")
    lista = subprocess.run([str(exe), "--list-devices"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=exe.parent)
    placa = escolher_placa(lista.stdout + lista.stderr)
    if placa:
        print(f"  Placa de video: {placa[1]}")
        onde = ["--device", placa[0], "-ngl", "all"]
    else:
        print("  AVISO: nenhuma placa com Vulkan foi encontrada. Vai rodar no processador, bem mais devagar. Atualizar o driver da AMD costuma resolver.")
        onde = ["--device", "none"]
    nome_placa = placa[1] if placa else "processador"
    # Sem 'pensar em voz alta' e com o mesmo contexto da prova feita na nuvem.
    url = subir(exe, "ia", ["-m", str(MODELOS / CHAT[0]), "-c", "8192", *onde, "--reasoning-budget", "0"])
    amb = {**os.environ, "PYTHONUTF8": "1", "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1", "ANALISTA_URL": url, "ANALISTA_NOME": NOME_IA,
           "ANALISTA_MAQUINA": f"PC, {nome_placa}, {os.cpu_count()} threads, llama.cpp {VERSAO}"}
    for k in ("ANALISTA_CHAVE", "ANALISTA_MODELO", "ANALISTA_EMBED", "ANALISTA_BUSCA", "ANALISTA_EMBED_URL"):
        amb.pop(k, None)
    try:
        amb["ANALISTA_EMBED_URL"] = subir(exe, "busca", ["-m", str(MODELOS / EMBED[0]), "--embedding", "-c", "512", "-b", "512", "-ub", "512", "--device", "none"])
    except Parar as e:
        print(f"  AVISO: a busca por significado nao ligou. Vai so por palavras, e a nota pode mudar.\n{e}")
        amb["ANALISTA_BUSCA"] = "bm25"
    return amb


def ja_feita() -> None:
    """A prova vale uma vez. Uma rodada que parou no meio e guardada com outro nome, sem apagar nada."""
    if not FINAL.is_file():
        return
    if len(json.loads(FINAL.read_text(encoding="utf-8"))) >= 40:
        raise Parar(f"A prova 3 ja foi rodada aqui, e ela vale uma vez so:\n{FINAL}")
    guardar = FINAL.with_name(f"{FINAL.stem}_incompleta_{int(time.time())}.json")
    FINAL.replace(guardar)
    print(f"  Havia uma rodada que parou no meio. Guardei em {guardar.name}.")


def prova(amb: dict) -> None:
    final = FINAL
    print("[4/4] Rodando a prova 3: 40 perguntas. Pode usar o PC, mas nao feche esta janela.\n")
    inicio, log = time.time(), RAIZ / "prova/log_prova3_pc.txt"
    with open(log, "w", encoding="utf-8") as f:
        f.write(f"Maquina: {amb['ANALISTA_MAQUINA']}\n")
        p = subprocess.Popen([sys.executable, "-u", str(RAIZ / "prova/avaliar.py"), "prova3"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=amb, cwd=RAIZ)
        abertos.append(p)
        for linha in p.stdout:
            print(linha, end="", flush=True)
            f.write(linha)
        p.wait()
        f.write(f"Tempo total: {(time.time() - inicio) / 60:.1f} min\n")
    if p.returncode:
        raise Parar(f"A prova parou antes do fim. Veja {log}")
    print(f"\nPronto em {(time.time() - inicio) / 60:.1f} minutos. Envie estes dois arquivos:\n  {final}\n  {log}")


def conversar(amb: dict) -> None:
    os.environ.update(amb)
    import agente
    import consulta as C
    import modelo as M
    con, ia = C.conectar(), M.do_ambiente()
    print("[4/4] Pronto. Escreva a pergunta e aperte Enter. Para sair, aperte Enter sem escrever nada.")
    while True:
        try:
            pergunta = input("\nPergunta: ").strip()
        except EOFError:
            return
        if not pergunta:
            return
        t = time.time()
        try:
            r = agente.perguntar(pergunta, ia, con)
        except OSError as e:
            print(f"A IA nao respondeu ({e}). Tente de novo.")
            continue
        print("\n" + r.texto)
        for i, x in enumerate(r.trechos, 1):
            if f"[D{i}]" in r.texto:
                print(f"  [D{i}] {x['titulo']}, página {x['pagina']}: {x['url']}")
        for q in r.consultas[-1:]:
            print(f"  Fonte: {q['metrica']}, {q['periodo']}")
        print(f"  ({time.time() - t:.1f} s)")


if __name__ == "__main__":
    codigo = 0
    try:
        modo = sys.argv[1] if len(sys.argv) > 1 else "prova"
        if modo == "prova":
            ja_feita()
        (prova if modo == "prova" else conversar)(preparar())
    except Parar as e:
        print(f"\nPAROU: {e}")
        codigo = 1
    except KeyboardInterrupt:
        print("\nInterrompido.")
        codigo = 1
    finally:
        fechar()
    sys.exit(codigo)
