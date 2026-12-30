"""Confere a trilha: volume por cena, equilíbrio espectral, batidas (librosa) contra a grade e espectrograma."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from partitura import *
import cv2, librosa, soundfile as sf
x, sr = sf.read(RAIZ / "trilha/master.wav", dtype="float32"); m = x.mean(1); y = librosa.resample(m, orig_sr=sr, target_sr=22050)
E = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2; f = librosa.fft_frequencies(sr=22050); dbf = lambda v: 10 * np.log10(v + 1e-12)
print(f"{'cena':12s}   rms  pico  grave medio agudo | est")
for c in TL["cenas"]:
    a, b = INI[c["id"]] * C, (INI[c["id"]] + c["compassos"]) * C; s = x[int(a * sr):int(b * sr)]; e = E[:, int(a * 22050 / 512):int(b * 22050 / 512)].mean(1); t = e.sum()
    print(f"{c['id']:12s} {dbf((s**2).mean()):6.1f} {20*np.log10(np.abs(s).max()):5.1f}  {dbf(e[f<150].sum()/t):5.1f} {dbf(e[(f>=150)&(f<2000)].sum()/t):5.1f} {dbf(e[f>=2000].sum()/t):5.1f} | {np.corrcoef(s.T)[0,1]:.2f}")
bpm, bt = librosa.beat.beat_track(y=y, sr=22050, start_bpm=100, tightness=200); bt = librosa.frames_to_time(bt, sr=22050); d = (bt + B / 2) % B - B / 2
on = librosa.onset.onset_strength(y=y, sr=22050); tt = librosa.times_like(on, sr=22050); fase = [on[np.abs((tt + k * B / 8 + B / 2) % B - B / 2) < .025].mean() for k in range(8)]
print("bpm", np.round(bpm, 1), "desvio mediano da grade (ms):", round(float(np.median(np.abs(d))) * 1000), "| força de ataque por fração da batida:", np.round(fase, 2))
im = librosa.power_to_db(librosa.feature.melspectrogram(S=E, sr=22050, n_mels=256, fmax=11000), ref=np.max, top_db=70)[::-1]; im = cv2.applyColorMap(((im + 70) / 70 * 255).astype("u1"), cv2.COLORMAP_INFERNO)
hs = []
for k in range(3):
    n = im.shape[1] // 3; p = cv2.resize(im[:, k * n:(k + 1) * n], (1900, 300), interpolation=cv2.INTER_AREA)
    for c in TL["cenas"]:
        X = int((INI[c["id"]] * C / DUR * 3 - k) * 1900)
        if 0 <= X < 1900: cv2.line(p, (X, 0), (X, 300), (90, 200, 90), 1); cv2.putText(p, c["id"], (X + 3, 14), 0, .42, (255, 255, 255), 1)
    hs.append(p)
cv2.imwrite(str(RAIZ / "saida/espectro.png"), np.vstack(hs))
