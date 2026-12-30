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
 ("ask",   "F", "What if you *shrank* to the size of an **ant?**", 1.12, 1.4, .8, 2),
 ("ready", "N", "Bro, the *shrinking* machine is **ready!**", 1.08, 1.5, 1.4, 0),
 ("press", "A", "*Press* the **button!**", 1.02, 1.55, 1.6, 0),
 ("small", "F", "Boom! You're now *three hundred and forty* times **smaller!**", 1.22, 1.45, .8, 0),
 ("tiny",  "A", "Bro! We're **tiny!**", .98, 1.55, .8, 0),
 ("cup",   "N", "Bro, is that my **noodle** *cup?*", 1.04, 1.5, 1, 2),
 ("strong","F", "First, the *good* news. You'd be super **strong!** You could lift **three** *hundred* times your own weight!", 1.24, 1.45, .7, 0),
 ("pea",   "A", "I'm *lifting* a **pea!**", .98, 1.55, .6, 0),
 ("why",   "F", "When you *shrink*, your weight drops *way* **faster** than your strength!", 1.22, 1.4, .4, 0),
 ("fall",  "F", "You could even *fall* off a **skyscraper**, and land at *jogging* speed!", 1.22, 1.45, .8, 0),
 ("fine",  "N", "I'm **fine!**", 1.0, 1.5, 1.5, 0),
 ("bad",   "F", "The *bad* news? **Water!** One drop *sticks* to you like **glue!**", 1.2, 1.45, .4, 0),
 ("stuck", "A", "Bro! It won't let **go!**", 1.0, 1.6, 1.8, 0),
 ("wet",   "F", "If you get *soaked*, the water on you weighs **twice** as much as *you!*", 1.23, 1.4, .4, 0),
 ("walk",  "F", "But stay *dry*, and you can **walk** on it!", 1.2, 1.45, .8, 0),
 ("soup",  "N", "I'm *walking* on **soup!**", 1.04, 1.5, 1.8, 0),
 ("cold",  "F", "You'd also lose body heat so **fast**, you'd have to eat **nonstop** to stay *alive!*", 1.23, 1.45, .5, 0),
 ("shrew", "F", "Some tiny *shrews* eat their own **weight** in food, every *day!*", 1.22, 1.45, .5, 0),
 ("best",  "N", "*Best* day **ever!**", 1.02, 1.55, 1.6, 0),
 ("voice", "F", "And *don't* call for help. Your voice would be so **high**, no *human* could **hear** you!", 1.22, 1.45, .6, 0),
 ("help",  "A", "Hey! We're down **here!**", .98, 1.6, 2, 0),
 ("hungry","F", "And that's a *problem*, when somebody gets **hungry!**", 1.2, 1.45, .3, 0),
 ("mine",  "N", "Those are **my** *noodles!*", 1.04, 1.55, 1.8, 0),
 ("run",   "A", "Bro, **run!**", 1.0, 1.6, 2.2, 0),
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
