"""Soruları ElevenLabs ile seslendirir, ses/ klasörüne mp3 olarak yazar.

  python araclar/ses_uret.py --say         yalnızca harf sayısını gösterir, anahtar istemez
  python araclar/ses_uret.py               eksik kayıtları üretir
  python araclar/ses_uret.py --ses <kimlik>  başka bir sesle üretir
  python araclar/ses_uret.py --yenile mor1   bir kaydı yeniden üretir

API anahtarı ekranda görünmeden sorulur ve hiçbir yere kaydedilmez.
"""
import argparse, getpass, json, pathlib, re, sys, urllib.error, urllib.request

API = "https://api.elevenlabs.io/v1/text-to-speech/"
KOK = pathlib.Path(__file__).resolve().parent.parent
RAKAM = {"I": "bir", "II": "iki", "III": "üç", "IV": "dört"}


def sorular(html):
    blok = html[html.index("const SORULAR={"):html.index("const ZORLUK={")]
    for m in re.finditer(r"^  (\w+):\[\n(.*?)^  \],", blok, re.S | re.M):
        for i, satir in enumerate(m[2].strip().splitlines()):
            yield f"{m[1]}{i}", json.loads(satir.strip().rstrip(","))


def okunus(q):
    coklu = "\n" in q["soru"]
    f = lambda m: re.sub(r"\b(IV|III|II|I)\b", lambda x: RAKAM[x[1]], m) if coklu else m
    siklar = [f"{'ABCDEF'[i]} şıkkı: {f(s)}." for i, s in enumerate(q.get("secenekler", []))]
    return "\n".join([f(q["soru"]), *siklar])


def uret(metin, ses, anahtar):
    istek = urllib.request.Request(
        f"{API}{ses}?output_format=mp3_44100_128",
        json.dumps({"text": metin, "model_id": "eleven_multilingual_v2"}).encode(),
        {"xi-api-key": anahtar, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(istek, timeout=120) as y:
        return y.read()


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--say", action="store_true")
    a.add_argument("--ses", default="JBFqnCBsd6RMkjVDRZzb")
    a.add_argument("--yenile", nargs="*", default=[])
    a = a.parse_args()
    sayfa, klasor = KOK / "index.html", KOK / "ses"
    html = sayfa.read_text(encoding="utf8")
    hepsi = {k: okunus(q) for k, q in sorular(html)}
    is_ = {k: m for k, m in hepsi.items() if k in a.yenile or not (klasor / f"{k}.mp3").exists()}
    print(f"{len(is_)} kayıt üretilecek, toplam {sum(map(len, is_.values()))} harf")
    if a.say:
        return
    if is_:
        anahtar = getpass.getpass("ElevenLabs API anahtarı (yazarken görünmez): ").strip()
        klasor.mkdir(exist_ok=True)
        for k, m in is_.items():
            try:
                (klasor / f"{k}.mp3").write_bytes(uret(m, a.ses, anahtar))
                print("tamam", k)
            except urllib.error.HTTPError as e:
                print(f"{k} üretilemedi ({e.code}): {e.read().decode('utf8', 'replace')[:300]}")
                break
            except OSError as e:
                print(f"{k} üretilemedi: {e}")
                break
    var = [k for k in hepsi if (klasor / f"{k}.mp3").exists()]
    html = sayfa.read_text(encoding="utf8")  # beklerken sayfa değişmiş olabilir
    html, n = re.subn(r"const SES_KAYIT=\[.*?\];", lambda _: f"const SES_KAYIT={json.dumps(var)};", html)
    if n != 1:
        sys.exit("index.html içinde SES_KAYIT satırı bulunamadı")
    sayfa.write_text(html, encoding="utf8", newline="\n")
    print(f"{len(var)}/{len(hepsi)} soru kayıttan okunacak")


if __name__ == "__main__":
    main()
