import wave
import numpy as np
sr = 48000
out = np.load('narration.npz', allow_pickle=False)['voice'].astype(float)
rng = np.random.default_rng(21)
for at, dur in [(0, 0.72), (2.45, 1.12), (5.87, 0.94), (11.15, 1.3), (14.1, 1.1), (16.45, 1.45), (21.2, 2.7), (28, 0.76), (35.15, 0.7), (45, 0.9), (62.5, 0.85), (68.5, 0.9), (74.55, 0.7), (78.45, 0.7), (84.1, 0.84)]:
    t = np.arange(int(sr * dur)) / sr
    env = np.sin(np.pi * t / dur) ** 2
    wind = np.convolve(rng.normal(size=len(t)), np.ones(65) / 8, mode='same')
    out[int(sr * at):int(sr * at) + len(t)] += env * (wind * 0.014 + 0.026 * np.sin(6.283 * (100 * t - 36 * t * t / dur)))
for at in [1.1, 1.5, 1.95, 2.34, 6.8, 7.52, 30.1, 32.95, 41.78, 52.6, 56.65, 60.5]:
    t = np.arange(10000) / sr
    out[int(sr * at):int(sr * at) + len(t)] += 0.045 * np.sin(6.283 * t * (900 + 450 * np.exp(-t * 145))) * np.exp(-t * 34)
with wave.open('final.wav', 'wb') as w:
    w.setparams((1, 2, sr, 0, 'NONE', ''))
    w.writeframes((np.tanh(out) * 30000).astype('<i2').tobytes())
