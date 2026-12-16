import sys, wave, numpy as np
from piper_tts import PiperVoice
from piper_tts.config import SynthesisConfig

CONS = set("pbtdkgfv")
VOW = set("aeiouɐɛɔɪʊ")

def reforca_r(ph, modo="cluster"):
    out = []
    for i, p in enumerate(ph):
        prox = ph[i + 1] if i + 1 < len(ph) else " "
        if p == "ɾ" and modo in ("cluster", "todos") and prox not in VOW and prox not in ("ˈ", "ˌ", "ː", "ɪ", "ʊ"):
            out.append("x")
            continue
        out.append(p)
        if p == "ɾ" and i > 0:
            ant = ph[i - 1]
            if ant in CONS or (modo == "todos" and ant in VOW | {"ˈ", "ˌ"}):
                out.append("ː")
    return out

def fala(modelo, texto, saida, modo="cluster", length=1.16):
    v = PiperVoice.load(modelo)
    cfg = SynthesisConfig(length_scale=length, noise_scale=0.35, noise_w_scale=0.45)
    sr = v.config.sample_rate
    partes = []
    pausa = np.zeros(int(sr * 0.32), dtype=np.float32)
    for sent in v.phonemize(texto):
        ph = reforca_r(sent, modo) if modo != "base" else sent
        partes += [v.phoneme_ids_to_audio(v.phonemes_to_ids(ph), cfg), pausa]
    a = (np.clip(np.concatenate(partes), -1, 1) * 32767).astype(np.int16)
    with wave.open(saida, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())


KOKORO = "/home/claude/kokoro/"
VOZ_KOKORO = "pm_alex"
VEL_KOKORO = 0.95
_KK = None

def usa_kokoro():
    import os
    return os.path.exists(KOKORO + "kokoro-v1.0.onnx") and os.path.exists(KOKORO + "voices-v1.0.bin")

def fala_kokoro(texto, saida, voz=VOZ_KOKORO, speed=VEL_KOKORO):
    global _KK
    import soundfile as sf
    from kokoro_onnx import Kokoro
    if _KK is None:
        _KK = Kokoro(KOKORO + "kokoro-v1.0.onnx", KOKORO + "voices-v1.0.bin")
    s, sr = _KK.create(texto, voice=voz, speed=speed, lang="pt-br")
    sf.write(saida, s, sr)

_REC = None
ASR = "/home/claude/asr/sherpa-onnx-whisper-base/"

def _rec():
    global _REC
    if _REC is None:
        import sherpa_onnx
        _REC = sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=ASR + "base-encoder.int8.onnx", decoder=ASR + "base-decoder.int8.onnx",
            tokens=ASR + "base-tokens.txt", language="pt", task="transcribe")
    return _REC

def transcreve(wav_path):
    import subprocess, os
    tmp = wav_path + ".16k.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-ar", "16000", "-ac", "1", tmp], check=True)
    with wave.open(tmp) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    s = _rec().create_stream(); s.accept_waveform(16000, a); _rec().decode_stream(s)
    os.remove(tmp)
    return s.result.text.strip()

def _norm(t):
    import re, unicodedata
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z ]", " ", t).split()

def melhor_fala(modelo, texto, saida, tentativas=4):
    import os, shutil, difflib
    if usa_kokoro():
        fala_kokoro(texto, saida)
        if not os.path.exists(ASR + "base-tokens.txt"):
            return (None, "")
        ouvido = transcreve(saida)
        return (difflib.SequenceMatcher(None, " ".join(_norm(texto)), " ".join(_norm(ouvido))).ratio(), ouvido)
    if not os.path.exists(ASR + "base-tokens.txt"):
        fala(modelo, texto, saida); return (None, "")
    alvo = _norm(texto)
    melhor = (-1.0, "", None)
    for k in range(tentativas):
        tmp = f"{saida}.take{k}.wav"
        fala(modelo, texto, tmp)
        ouvido = transcreve(tmp)
        nota = difflib.SequenceMatcher(None, " ".join(alvo), " ".join(_norm(ouvido))).ratio()
        if nota > melhor[0]:
            if melhor[2]: os.remove(melhor[2])
            melhor = (nota, ouvido, tmp)
        else:
            os.remove(tmp)
        if nota > 0.93: break
    shutil.move(melhor[2], saida)
    return (melhor[0], melhor[1])

if __name__ == "__main__":
    fala(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "cluster")
