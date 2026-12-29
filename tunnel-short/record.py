"""The voices: Kokoro-82M (Apache-2.0, runs locally), the same three as in the first episodes, with emotion added inside the model:
wider or higher pitch, stressed words (longer, higher, louder), and a rise or fall at the end. No effect is put on the finished audio.
usage: record.py <folder with config.json, kokoro-v1_0.pth, voices/*.pt> <kokoro-v1.0.onnx> <voices-v1.0.bin> <outdir> [line ids]      (needs torch, kokoro, kokoro-onnx, soundfile)"""
import sys, re, types, importlib.util, importlib.machinery, numpy as np, torch, soundfile as sf
sp = importlib.util.find_spec("kokoro"); pk = types.ModuleType("kokoro"); pk.__path__ = list(sp.submodule_search_locations); sys.modules["kokoro"] = pk      # only the model, not the text pipeline
from kokoro.model import KModel
from kokoro_onnx import Kokoro
K, onnx, bins, out = sys.argv[1:5]; only = sys.argv[5].split(",") if len(sys.argv) > 5 else None
torch.set_num_threads(4); m = KModel(K+"/config.json", K+"/kokoro-v1_0.pth").eval(); tk = Kokoro(onnx, bins).tokenizer
V = {"F": "af_heart", "A": "am_puck", "N": "am_michael"}; ref = {k: torch.load(f"{K}/voices/{v}.pt", weights_only=True) for k, v in V.items()}; LIM = {"F": (120, 430), "A": (75, 330), "N": (65, 300)}
# id, who, text (*stressed*, **strongly stressed**), speed, pitch range, pitch shift, end rise (semitones)
L = [
 ("ask",   "F", "What if you *fell* through the **Earth?**", 1.12, 1.4, .8, 2),
 ("dug",   "A", "Bro! *Look* at this **giant** hole!", .97, 1.55, .5, 0),
 ("how",   "N", "Bro, how **deep?**", 1.05, 1.5, 1, 2),
 ("kola",  "F", "The *deepest* hole ever dug is only **twelve** kilometers. Earth's *center* is **five** hundred times deeper!", 1.24, 1.4, .4, 0),
 ("fall",  "F", "So let's *cheat!* Jump in, and you're **weightless** the *whole* way!", 1.2, 1.45, .8, 0),
 ("nood",  "N", "My **noodles** are *floating!*", 1.05, 1.5, 2, 0),
 ("speed", "F", "You'd fall *faster* and *faster*, up to **ten** times the speed of a rifle *bullet!*", 1.24, 1.45, .8, 0),
 ("wall",  "F", "But the Earth *spins*, so you'd **smash** into the wall!", 1.22, 1.45, .3, 0),
 ("pole",  "F", "That's *why* we dug from **pole** to *pole!*", 1.2, 1.4, .6, 0),
 ("air",   "F", "And you'd need **no** air, or you'd get *stuck* in the *middle!*", 1.22, 1.4, .3, 0),
 ("hot",   "F", "It's *hot*, too! Earth's core is as hot as the surface of the **Sun!**", 1.22, 1.45, .6, 0),
 ("press", "F", "And the *pressure* is over **three** *million* times higher than up here!", 1.24, 1.45, .6, 0),
 ("boil",  "A", "Bro! The noodles are **cooking!**", .96, 1.55, .5, 0),
 ("zero",  "F", "At the *exact* center, gravity pulls you **every** way at once, so it cancels *out!*", 1.22, 1.4, .3, 0),
 ("stopq", "N", "So do we **stop?**", 1.0, 1.5, 1, 3),
 ("nope",  "F", "**Nope!** You're going *way* too **fast!**", 1.14, 1.5, 1, 0),
 ("up",    "F", "You fly *past*, slow down, and **pop** out the other side, after just *thirty* *eight* **minutes!**", 1.22, 1.45, .6, 0),
 ("made",  "A", "Bro! We **made** it!", 1.04, 1.6, 2.4, 0),
 ("grab",  "F", "Now *grab* the edge, or you'll fall *all* the way back... **forever!**", 1.18, 1.45, .4, -1),
 ("hands", "N", "I'm *holding* **noodles!**", 1.04, 1.55, 2.2, 0),
]
@torch.no_grad()
def say(who, text, speed, rng, shift, rise):
    lv = [2 if w.startswith("**") else 1 if w.startswith("*") else 0 for w in text.split()]; ph = tk.phonemize(text.replace("*", ""), "en-us"); ps = ph.split(" ")
    if len(ps) != len(lv):      # some small words are joined ("of the"): match by phonemizing the words one by one
        one = [tk.phonemize(re.sub(r"[^\w']", "", w), "en-us") for w in text.replace("*", "").split()]; nl = []; i = 0
        for p in ps:
            q = re.sub(r"\W|[ˈˌː]", "", p); acc = ""; k = 0; s0 = i
            while i < len(one) and (not acc or len(acc)+len(re.sub(r"[ˈˌː]", "", one[i]))*.6 <= len(q)): acc += re.sub(r"[ˈˌː]", "", one[i]); k = max(k, lv[i]); i += 1
            nl.append(k)
        print("  joined:", [(p, k) for p, k in zip(ps, nl) if k]); lv = nl
    ids, em = [0], [0]
    for p, k in zip(ps, lv):
        for ch in p+" ":
            if m.vocab.get(ch) is not None: ids.append(m.vocab[ch]); em.append(k if ch.isalpha() or ch in "ˈˌː" else 0)
    if ids[-1] == m.vocab.get(" "): ids.pop(); em.pop()
    ids.append(0); em.append(0); r = ref[who][len(ids)-3]; x = torch.LongTensor([ids]); n = torch.LongTensor([len(ids)]); mask = torch.zeros(1, len(ids), dtype=torch.bool); em = torch.tensor(em, dtype=torch.float)
    d_en = m.bert_encoder(m.bert(x, attention_mask=(~mask).int())).transpose(-1, -2); s = r[:, 128:]; d = m.predictor.text_encoder(d_en, s, n, mask); y, _ = m.predictor.lstm(d)
    du = torch.sigmoid(m.predictor.duration_proj(y)).sum(-1).squeeze()/speed*(1+.13*em); du = torch.round(du).clamp(min=1).long(); ix = torch.repeat_interleave(torch.arange(len(ids)), du); al = torch.zeros(1, len(ids), len(ix)); al[0, ix, torch.arange(len(ix))] = 1
    f0, en = m.predictor.F0Ntrain(d.transpose(-1, -2) @ al, s); f = f0.squeeze().numpy().copy(); T = len(f); e = np.repeat(em.numpy()[ix.numpy()], 2)[:T]; h = np.hanning(15); e = np.convolve(np.pad(e, 7, mode="edge"), h/h.sum(), "valid")
    vo = f > 50; md = np.exp(np.median(np.log(f[vo]))); last = np.flatnonzero(vo)[-1]; end = np.clip((np.arange(T)-(last-28))/28, 0, 1)
    f[vo] = np.clip(md*(f[vo]/md)**rng*2**((shift+1.5*e[vo]+rise*end[vo])/12), *LIM[who]); en = en*torch.tensor(1+.05*e, dtype=en.dtype)
    return m.decoder(m.text_encoder(x, n, mask) @ al, torch.tensor(f, dtype=f0.dtype).unsqueeze(0), en, r[:, :128]).squeeze().numpy(), f[vo]
if __name__ == "__main__":
    for id, who, text, *p in L:
        if only and id not in only: continue
        a, f = say(who, text, *p); sf.write(f"{out}/{id}.wav", a, 24000); q = np.percentile(f, [5, 50, 95]).astype(int); print(id, who, round(len(a)/24000, 2), "s, pitch", *q, flush=True)
