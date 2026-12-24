"""Teaches a small language model to spot 37 kinds of clause.

python scripts/train.py <data folder from prepare.mjs> <all-MiniLM-L6-v2 folder: model.onnx, tokenizer.json> <out> [epochs]
Every fifth-ish contract of the training part is kept aside for tuning. The 102 test contracts are never opened here."""
import json, sys, time, random, hashlib, re, numpy as np, torch, onnx
from onnx import numpy_helper
from tokenizers import Tokenizer
from transformers import BertConfig, BertModel
D, M, O = sys.argv[1:4]; EPOCHS = int(sys.argv[4]) if len(sys.argv) > 4 else 4; torch.manual_seed(7); random.seed(7); np.random.seed(7)
CTX, MAXL, BS = 48, 176, 32

def tok(): t = Tokenizer.from_file(f'{M}/tokenizer.json'); t.no_truncation(); t.no_padding(); return t
def encode(t, us):
    a = t.encode_batch([u['before'] for u in us], add_special_tokens=False); b = t.encode_batch([u['text'] for u in us], add_special_tokens=False); r = []
    for x, y in zip(a, b): i = x.ids[-CTX:]; j = y.ids[:MAXL - 3 - len(i)]; r.append(([101] + i + [102] + j + [102], len(i) + 2))
    return r
def batch(rows):
    n = max(len(r[0]) for r in rows); ids = torch.zeros(len(rows), n, dtype=torch.long); typ = ids.clone(); mask = ids.clone()
    for k, (i, s) in enumerate(rows): ids[k, :len(i)] = torch.tensor(i); mask[k, :len(i)] = 1; typ[k, s:len(i)] = 1
    return ids, mask, typ
def base():
    m = BertModel(BertConfig(vocab_size=30522, hidden_size=384, num_hidden_layers=6, num_attention_heads=12, intermediate_size=1536, max_position_embeddings=512), add_pooling_layer=False); g = onnx.load(f'{M}/model.onnx').graph
    w = {i.name: numpy_helper.to_array(i) for i in g.initializer}; sd = {k: torch.tensor(np.array(v)) for k, v in w.items() if k in m.state_dict()}
    for n in g.node:
        if n.op_type == 'MatMul':
            for i in n.input:
                if i in w: k = n.name.strip('/').rsplit('/', 1)[0].replace('/', '.'); k = re.sub(r'^bert\.', '', k) + '.weight'; assert k in m.state_dict(), (n.name, k); sd[k] = torch.tensor(w[i].T.copy())
    miss = [k for k in m.state_dict() if k not in sd and 'position_ids' not in k]; assert not miss, miss; m.load_state_dict(sd, strict=False); return m
class Spotter(torch.nn.Module):
    def __init__(s, k): super().__init__(); s.bert = base(); s.drop = torch.nn.Dropout(.1); s.head = torch.nn.Linear(768, k)
    def forward(s, input_ids, attention_mask, token_type_ids):
        h = s.bert(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids).last_hidden_state; m = (token_type_ids * attention_mask).unsqueeze(-1).to(h.dtype)
        mean = (h * m).sum(1) / m.sum(1).clamp(min=1); top = (h + (m - 1) * 1e4).amax(1); return s.head(s.drop(torch.cat([mean, top], 1)))
def predict(model, enc, bs=64):
    order = sorted(range(len(enc)), key=lambda i: len(enc[i][0])); out = np.zeros((len(enc), model.head.out_features), 'f4'); model.eval()
    with torch.inference_mode():
        for i in range(0, len(order), bs): ix = order[i:i + bs]; out[ix] = torch.sigmoid(model(*batch([enc[j] for j in ix]))).float().numpy()
    return out
def group(c): return hashlib.md5(re.sub(r'[^a-z]', '', c['title'].lower())[:9].encode()).digest()[0]   # contracts from one company stay on the same side
if __name__ == '__main__':
    labels = json.load(open(f'{D}/labels.json')); L = {k: i for i, k in enumerate(labels)}; C = json.load(open(f'{D}/train.json')); dev = [c for c in C if group(c) < 38]; fit = [c for c in C if group(c) >= 38]; print(len(fit), 'to learn from,', len(dev), 'for tuning', flush=True)
    t = tok(); U = [u for c in fit for u in c['units']]; E = encode(t, U); Y = np.zeros((len(U), len(L)), 'f4')
    for i, u in enumerate(U):
        for k in u['y']: Y[i, L[k]] = 1
    V = [u for c in dev for u in c['units']]; VE = encode(t, V); VY = np.zeros((len(V), len(L)), 'f4')
    for i, u in enumerate(V):
        for k in u['y']: VY[i, L[k]] = 1
    pos = [i for i in range(len(U)) if Y[i].any()]; neg = [i for i in range(len(U)) if not Y[i].any() and len(U[i]['text']) > 30]; rare = 1 / np.sqrt(np.maximum(Y.sum(0), 20)); hard = None
    m = Spotter(len(L)); torch.nn.init.zeros_(m.head.bias); opt = torch.optim.AdamW([{'params': m.bert.parameters(), 'lr': 6e-5}, {'params': m.head.parameters(), 'lr': 1e-3}], weight_decay=.01); per = len(pos) * 4; steps = EPOCHS * per // BS; sch = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min((s + 1) / 300, max(.02, 1 - s / steps))); W = torch.tensor(np.clip(np.sqrt(400 / np.maximum(Y.sum(0), 1)), 1, 4), dtype=torch.float32); print('positives', len(pos), 'steps', steps, flush=True)
    from sklearn.metrics import average_precision_score as ap; t0 = time.time(); s = 0; amp = lambda: torch.autocast('cpu', dtype=torch.bfloat16)
    for e in range(EPOCHS):
        k = len(pos) * 3; pick = random.sample(neg, k) if hard is None else random.sample(neg, k // 2) + random.sample(hard, min(len(hard), k // 2)); ix = pos + pick; random.shuffle(ix)
        ix = [j for i in range(0, len(ix), BS * 40) for j in sorted(ix[i:i + BS * 40], key=lambda q: len(E[q][0]))]; bs = [ix[i:i + BS] for i in range(0, len(ix), BS)]; random.shuffle(bs); m.train(); run = 0
        for n, b in enumerate(bs):
            with amp(): z = m(*batch([E[j] for j in b]))
            y = torch.tensor(Y[b]); loss = (torch.nn.functional.binary_cross_entropy_with_logits(z.float(), y, reduction='none') * (1 + y * (W - 1))).sum(1).mean(); loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1); opt.step(); opt.zero_grad(set_to_none=True); sch.step(); s += 1; run += loss.item()
            if n % 100 == 99: print(e, n + 1, len(bs), round(run / 100, 4), round(time.time() - t0), flush=True); run = 0
        with amp(): P = predict(m, VE)
        a = [ap(VY[:, i], P[:, i]) for i in range(len(L)) if VY[:, i].sum() >= 3]; print('epoch', e, 'average precision on tuning contracts', round(float(np.mean(a)), 4), round(time.time() - t0), flush=True); torch.save(m.state_dict(), f'{O}/spotter.pt'); np.save(f'{O}/dev.npy', P)
        if e < EPOCHS - 1:   # next round: spend half the negatives on sentences it gets wrong
            samp = random.sample(neg, min(len(neg), 40000))
            with amp(): q = predict(m, [E[i] for i in samp])
            worst = np.argsort(-q.max(1))[:k]; hard = [samp[i] for i in worst]
