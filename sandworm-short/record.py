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
 ("ask",   "F", "Could a *giant* sandworm from *Dune* be **real?**", 1.14, 1.4, .8, 2),
 ("walk",  "N", "Bro, walk **weird!** It can *feel* us!", 1.1, 1.5, 1.5, 0),
 ("weird", "A", "Bro! I **am** weird!", 1.05, 1.55, 1.5, 0),
 ("legit", "F", "Okay, *that* part is **real!** Sand scorpions hunt by *feeling* *vibrations* in the sand.", 1.24, 1.4, .5, 0),
 ("fish",  "F", "And the sandfish lizard **swims** through sand, *wiggling* like a snake!", 1.22, 1.45, .8, 0),
 ("size",  "F", "But Dune's worms grow over **four** hundred meters long! That's *thirteen* **blue** *whales* in a row!", 1.24, 1.45, .8, 0),
 ("big",   "F", "And here's the *problem:* make a worm *ten* times longer, and it gets a **thousand** times *heavier!*", 1.22, 1.4, .3, 0),
 ("mass",  "F", "At Dune size, that's around half a **million** tons! Like *five* **aircraft** carriers!", 1.2, 1.45, .8, 0),
 ("lungs", "F", "Worms have *no* lungs! They breathe through their **skin**, so a giant would **suffocate!**", 1.2, 1.4, .2, -1),
 ("heat",  "F", "And *all* that muscle makes heat it *can't* get rid of, so it would **overheat!**", 1.22, 1.4, .5, 0),
 ("cook",  "A", "Bro! Are you **cooking** on him?", 1.08, 1.6, 2, 3),
 ("perf",  "N", "**Perfect** noodles!", .98, 1.4, .3, -1),
 ("water", "F", "And in Dune, *water* **kills** the worms! Real worms are the *opposite:* if they dry out, *they* **suffocate!**", 1.22, 1.4, .3, 0),
 ("old",   "F", "But *monster* worms **did** exist! Four hundred *million* years ago, this one grew over a *meter* long, with *record* breaking **jaws!**", 1.24, 1.45, .6, 0),
 ("bob",   "F", "And *today*, the Bobbit worm **hides** in the sand, and *snatches* **fish!**", 1.2, 1.45, .3, 0),
 ("keep",  "A", "Can we **keep** him?", 1.0, 1.6, 2, 3),
 ("stop",  "N", "Bro! **Stop** *stomping!*", 1.05, 1.5, 2, -1),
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
