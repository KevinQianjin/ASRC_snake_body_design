from pathlib import Path
import os,numpy as np,json,collections,sys
Z=Path(os.environ["Z"])
def summary(globs=None):
    paths=sorted((Z/'cases').glob('*.npz')) if globs is None else globs
    universe=json.loads((Z/'centers.json').read_text())
    views=collections.Counter()
    for p in paths:
        try:
            m=[k for k in np.load(p)['keys'] if k]
            views.update(m)
        except Exception:pass
    print('sources',len(paths),'unique',len(views),collections.Counter(k[:2] for k in views))
    for k in ['A1','A2','A3']:
        print(k,'missing',','.join(str(int(x[-3:])) for x in universe if x.startswith(k) and not views[x]))
if __name__=='__main__':summary()
