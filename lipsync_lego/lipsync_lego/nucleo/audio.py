# AUDIO para lipsync: lectura a mono 16 kHz (numpy float32 en -1..1) y energia por ventanas.
# Dentro de Blender usa el modulo `aud` (lee lo mismo que el VSE); fuera, `wave` para WAV PCM o ffmpeg para lo demas.
import hashlib, os, subprocess, wave
import numpy as np

RATE = 16000                 # lo que espera el modelo de Vosk
PASO = 0.01                  # s por ventana de energia

def leer(ruta, rate=RATE):
    """(muestras float32 mono en -1..1, rate)."""
    ruta = os.path.abspath(os.path.expanduser(ruta))
    if not os.path.exists(ruta): raise FileNotFoundError(ruta)
    try:
        import aud
        d = aud.Sound(ruta).rechannel(1).resample(float(rate), 2).data()
        return np.ascontiguousarray(d[:, 0], dtype=np.float32), rate
    except ImportError:
        pass
    try:
        with wave.open(ruta, "rb") as w:
            if w.getsampwidth() == 2 and w.getframerate() == rate:
                a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
                ch = w.getnchannels()
                return (a.reshape(-1, ch).mean(axis=1) if ch > 1 else a), rate
    except (wave.Error, EOFError):
        pass
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", ruta, "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
                       capture_output=True)
    if r.returncode != 0: raise RuntimeError(f"no pude leer {ruta}: {r.stderr.decode(errors='replace')[:300]}")
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0, rate

def a_pcm16(m):
    return (np.clip(m, -1.0, 1.0) * 32767).astype("<i2").tobytes()

def huella(ruta):
    h = hashlib.sha1()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def energia(m, rate, paso=PASO):
    """RMS por ventana de 'paso' s (array) y su referencia (percentil 95 de las ventanas con voz)."""
    v = max(1, int(rate * paso)); n = len(m) // v
    if n == 0: return np.zeros(1, np.float32), 1.0
    r = np.sqrt(np.mean(m[:n * v].reshape(n, v) ** 2, axis=1))
    voz = r[r > 10 ** (-50 / 20)]
    ref = float(np.percentile(voz, 95)) if len(voz) else 1.0
    return r.astype(np.float32), max(ref, 1e-6)

def db(x): return 20 * np.log10(np.maximum(x, 1e-9))

def tramos_voz(rms, paso=PASO, umbral_db=-38, min_silencio=0.25, min_voz=0.06):
    """Tramos con voz [(t0, t1)] (umbral relativo al pico de la pista)."""
    if not len(rms): return []
    pico = float(rms.max()) or 1.0
    activo = db(rms / pico) > umbral_db
    tramos = []; ini = None; ult = None
    for k, a in enumerate(activo):
        t = k * paso
        if a:
            if ini is None: ini = t
            ult = t + paso
        elif ini is not None and t - ult >= min_silencio:
            if ult - ini >= min_voz: tramos.append((round(ini, 3), round(ult, 3)))
            ini = None
    if ini is not None and ult - ini >= min_voz: tramos.append((round(ini, 3), round(ult, 3)))
    return tramos
