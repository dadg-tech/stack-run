"""Run the diagnostic corpus with a common visible-byte ceiling."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
corpus = json.loads((root / 'tests/fixtures/diagnostics.json').read_text())
budget = corpus['budget']['max_inline']
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, HOME=tmp, TMPDIR=tmp, STACK_RUN_MAX_INLINE=str(budget),
               STACK_RUN_HEAD_BYTES=str(budget//2), STACK_RUN_TAIL_BYTES=str(budget//2))
    for item in corpus['cases']:
        data = ('a'*item['prefix'] + item.get('split','') + '\n' + '\n'.join(item['messages']) +
                '\n' + 'b'*item['suffix'] + '\n').encode()
        source = Path(tmp)/'fixture'
        source.write_bytes(data)
        cmd = [sys.executable,'-c','import sys;sys.stdout.buffer.write(open(sys.argv[1],"rb").read());sys.exit(int(sys.argv[2]))',
               str(source),str(item['exit'])]
        outputs = {'full':data, 'previous':data[:budget//2]+data[-budget//2:]}
        for name, prefix in [('candidate',[str(root/'bin/stack-run')]), ('rtk',['rtk','err'])]:
            try:
                result = subprocess.run(prefix+cmd,env=env,cwd=tmp,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            except FileNotFoundError:
                outputs[name] = None
                continue
            out = result.stdout
            if name == 'candidate':
                assert result.returncode == item['exit']
                out = re.sub(rb'\n\[stack-run: \d+ bytes omitted; full log: .+?\]\n',b'',out)
            outputs[name] = out if len(out)<=budget else out[:budget//2]+out[-budget//2:]
        for name,out in outputs.items():
            clean = lambda b: re.sub(rb'\x1b\[[0-9;]*m',b'',b)
            found = [clean(line.encode()) in clean(out) for line in item['messages']] if out is not None else []
            print(json.dumps(dict(experiment=item['name'],mode=name,bytes=len(out) if out is not None else None,
                                  retained=found,rereads=None,fixCost=None,taskSuccess=None)))
