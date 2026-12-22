"""Audio originale (sintetizzato da zero, nessun campione esterno) per il meme "Stop Loss Pro" (22 s).
Tappeto morbido da presentazione, colpi sugli eventi della timeline del video, errore + silenzio sullo stop, salita sul rally.
    python3 audio_stop_loss_pro.py uscita.wav
"""
import sys, wave
import numpy as np
SR = 44100; DUR = 22.0; N = int(SR * DUR); t = np.arange(N) / SR
mix = np.zeros((N, 2))

def add(sig, start, pan=0.0, gain=1.0):
    i = int(start * SR); j = min(N, i + len(sig)); s = sig[: j - i] * gain
    mix[i:j, 0] += s * (1 - max(0, pan)); mix[i:j, 1] += s * (1 + min(0, pan))

def env(n, a=.01, r=.3):
    e = np.ones(n); na = int(a * SR); nr = int(r * SR)
    if na: e[:na] = np.linspace(0, 1, na)
    if nr: e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def tone(f, d, a=.01, r=.3, harm=(1, .3, .1)):
    n = int(d * SR); tt = np.arange(n) / SR
    s = sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm))
    return s * env(n, a, r)

# tappeto: accordo caldo (La minore 9) con leggero tremolo, sparisce sullo stop e torna più luminoso dopo
pad = np.zeros(N)
for f in (110, 164.81, 220, 261.63, 329.63, 493.88):
    pad += np.sin(2 * np.pi * f * t + np.sin(2 * np.pi * .13 * t) * .6) * (0.5 if f < 200 else 0.25)
pad *= 0.55 + 0.45 * np.sin(2 * np.pi * .25 * t) ** 2
lvl = np.interp(t, [0, 1.5, 11.05, 11.1, 11.75, 12.3, 19.0, 21.0, 22], [0, .9, .9, 0, 0, 1.0, 1.0, .8, 0])
mix += np.column_stack([pad * lvl, np.roll(pad, 300) * lvl]) * .05

def boom(d=1.4):  # colpo grave
    n = int(d * SR); tt = np.arange(n) / SR; f = 70 * np.exp(-tt * 3) + 38
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3.2)
def shimmer(d=1.6):
    return sum(tone(f, d, .005, d * .9, (1, .2)) for f in (1318.5, 1760, 2637)) / 3
def click():
    n = int(.05 * SR); return np.random.default_rng(1).normal(0, 1, n) * np.exp(-np.arange(n) / SR * 120)
def error():  # due note dissonanti, tipo avviso di sistema
    n = int(.47 * SR); out = np.zeros(n)
    a1 = tone(466.16, .16, .003, .06, (1, .5, .3, .2)); out[:len(a1)] += a1
    a2 = tone(415.3, .3, .003, .2, (1, .5, .3, .2)); i = int(.17 * SR); out[i:i + len(a2)] += a2[: n - i]
    return out
def riser(d=1.9):
    n = int(d * SR); tt = np.arange(n) / SR; f = 180 * (2 ** (tt / d * 2.5))
    noise = np.random.default_rng(2).normal(0, 1, n); noise = np.convolve(noise, np.ones(30) / 30, "same")
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * .6 + noise * .5) * (tt / d) ** 2
def ding():
    return tone(1567.98, 1.8, .002, 1.6, (1, .4, .15)) + tone(2093, 1.8, .002, 1.6, (.5,)) * .6

add(boom(), .9, gain=.9); add(shimmer(), 1.8, gain=.35)
add(tone(55, 3.5, .8, 1.5, (1, .4)), 4.1, gain=.25)                    # ronzio della linea rossa
for k in range(10): add(click(), 8.3 + k * .27, pan=(k % 2 - .5) * .6, gain=.12)   # il prezzo che scende
add(boom(.9), 11.1, gain=1.0); add(error(), 11.12, gain=.45)          # stop preso
add(riser(), 12.2, gain=.35); add(ding(), 13.6, gain=.4)               # rally e target
for k in range(4): add(click(), 15.5 + k * .45, gain=.35); add(tone(880, .25, .003, .2, (1, .2)), 15.5 + k * .45, gain=.08)
add(boom(1.8), 19.2, gain=.8); add(shimmer(2.2), 19.25, gain=.3); add(tone(1318.5, .6, .003, .5), 20.4, gain=.12)

mix /= np.max(np.abs(mix)) / 0.89
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype("<i2").tobytes())
