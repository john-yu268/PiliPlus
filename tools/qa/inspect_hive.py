
import struct
d = open(r'C:\Users\哲\AppData\Roaming\com.example\piliplus\hive\account.hive','rb').read()
pos = 0
out = []
while pos < len(d) - 1:
    t = d[pos]
    if t in (2, 3) and pos + 9 <= len(d):
        v = struct.unpack_from('<q', d, pos+1)[0]
        out.append(f'{pos}: type{t} int={v}')
        pos += 9
    elif t == 4 and pos + 5 <= len(d):
        ln = struct.unpack_from('<I', d, pos+1)[0]
        if 0 < ln < 2048 and pos+5+ln <= len(d):
            try:
                s = d[pos+5:pos+5+ln].decode('utf-8')
                out.append(f'{pos}: str len={len(s)} head={s[:6]!r} is_hex32={len(s)==32 and all(c in "0123456789abcdef" for c in s)}')
                pos += 5+ln
                continue
            except Exception:
                pass
    pos += 1
print('\n'.join(out))
