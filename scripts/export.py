"""Saves the trained model in the small form the browser uses: python scripts/export.py <spotter.pt> <base model folder> <data folder> <out folder>"""
import sys, json, torch, os; sys.argv = [sys.argv[0], sys.argv[3], sys.argv[2], sys.argv[4], '1', sys.argv[1]]
sys.path.insert(0, os.path.dirname(__file__)); from train import Spotter; from onnxruntime.quantization import quantize_dynamic, QuantType
D, M, O, _, W = sys.argv[1:]; L = json.load(open(f'{D}/labels.json')); m = Spotter(len(L)); m.load_state_dict(torch.load(W)); m.eval(); m.bert.config._attn_implementation = 'eager'
class Out(torch.nn.Module):
    def __init__(s): super().__init__(); s.m = m
    def forward(s, input_ids, attention_mask, token_type_ids): return torch.sigmoid(s.m(input_ids, attention_mask, token_type_ids))
x = torch.randint(1000, 5000, (2, 20)); a = torch.ones(2, 20, dtype=torch.long); t = a.clone(); t[:, :6] = 0; names = ['input_ids', 'attention_mask', 'token_type_ids']
torch.onnx.export(Out(), (x, a, t), f'{O}/full.onnx', input_names=names, output_names=['scores'], dynamic_axes={**{n: {0: 'b', 1: 'n'} for n in names}, 'scores': {0: 'b'}}, opset_version=17, dynamo=False)
quantize_dynamic(f'{O}/full.onnx', f'{O}/model.onnx', weight_type=QuantType.QInt8, per_channel=False, reduce_range=False)
v = json.load(open(f'{M}/tokenizer.json'))['model']['vocab']; open(f'{O}/vocab.txt', 'w').write('\n'.join(sorted(v, key=v.get)))
import onnxruntime as ort, numpy as np; f = {'input_ids': x.numpy(), 'attention_mask': a.numpy(), 'token_type_ids': t.numpy()}; r = [ort.InferenceSession(f'{O}/{n}.onnx').run(None, f)[0] for n in ('full', 'model')]; print('MB', round(os.path.getsize(f'{O}/model.onnx') / 1e6, 1), 'difference full', float(np.abs(r[0] - Out()(x, a, t).detach().numpy()).max()), 'small', float(np.abs(r[0] - r[1]).max()))
