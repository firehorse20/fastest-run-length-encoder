import os

CH = 8192
M7 = int.from_bytes(b'\x7f' * CH, 'big')
M80 = int.from_bytes(b'\x80' * CH, 'big')
ONES = b'1' * CH
CNT = [str(i).encode() for i in range(1000)]
_cache = {CH: (M7, M80)}


def plain(data):
    out = []
    ap = out.append
    prev = data[0]
    cnt = 1
    for c in data[1:]:
        if c == prev:
            cnt += 1
        else:
            ap(prev)
            if cnt < 10:
                ap(48 + cnt)
            elif cnt < 1000:
                out.extend(CNT[cnt])
            else:
                out.extend(str(cnt).encode())
            prev = c
            cnt = 1
    ap(prev)
    if cnt < 10:
        ap(48 + cnt)
    elif cnt < 1000:
        out.extend(CNT[cnt])
    else:
        out.extend(str(cnt).encode())
    return bytes(out)


def hybrid(data):
    out = bytearray()
    ap = out.append
    ex = out.extend
    n = len(data)
    run_char = 0
    cnt = 0
    for s in range(0, n, CH):
        chunk = data[s:s + CH]
        m = len(chunk)
        if m == CH:
            m7 = M7
            m80 = M80
        else:
            pair = _cache.get(m)
            if pair is None:
                pair = (int.from_bytes(b'\x7f' * m, 'big'),
                        int.from_bytes(b'\x80' * m, 'big'))
                _cache[m] = pair
            m7, m80 = pair
        x = int.from_bytes(chunk, 'big')
        sh = x >> 8
        if s:
            sh |= run_char << (8 * (m - 1))
        d = x ^ sh
        nz = (((d & m7) + m7) | d) & m80
        if nz == 0:
            cnt += m
            continue
        if nz == m80:
            if cnt:
                ap(run_char)
                if cnt < 10:
                    ap(48 + cnt)
                elif cnt < 1000:
                    ex(CNT[cnt])
                else:
                    ex(str(cnt).encode())
            if m > 1:
                seg = bytearray(2 * (m - 1))
                seg[0::2] = chunk[:-1]
                seg[1::2] = ONES[:m - 1]
                ex(seg)
            run_char = chunk[m - 1]
            cnt = 1
            continue
        if nz.bit_count() * 20 >= 17 * m:
            nzb = nz.to_bytes(m, 'big')
            open_start = 0
            pos = 0
            for segb in nzb.split(b'\x00'):
                k = len(segb)
                if k:
                    L = cnt + (pos - open_start)
                    if L:
                        ap(run_char)
                        if L < 10:
                            ap(48 + L)
                        elif L < 1000:
                            ex(CNT[L])
                        else:
                            ex(str(L).encode())
                    if k > 3:
                        seg = bytearray(2 * (k - 1))
                        seg[0::2] = chunk[pos:pos + k - 1]
                        seg[1::2] = ONES[:k - 1]
                        ex(seg)
                    elif k > 1:
                        for j in range(pos, pos + k - 1):
                            ap(chunk[j])
                            ap(49)
                    run_char = chunk[pos + k - 1]
                    open_start = pos + k - 1
                    cnt = 0
                pos += k + 1
            cnt = m - open_start
            continue
        if s == 0:
            prev = chunk[0]
            cnt = 1
            it = chunk[1:]
        else:
            prev = run_char
            it = chunk
        for c in it:
            if c == prev:
                cnt += 1
            else:
                ap(prev)
                if cnt < 10:
                    ap(48 + cnt)
                elif cnt < 1000:
                    ex(CNT[cnt])
                else:
                    ex(str(cnt).encode())
                prev = c
                cnt = 1
        run_char = prev
    if cnt:
        ap(run_char)
        if cnt < 10:
            ap(48 + cnt)
        elif cnt < 1000:
            ex(CNT[cnt])
        else:
            ex(str(cnt).encode())
    return bytes(out)


def encode(data):
    n = len(data)
    if n > CH:
        use_hybrid = False
        for s in (0, n // 4, n // 2, (3 * n) // 4, n - CH):
            w = data[s:s + CH]
            x = int.from_bytes(w, 'big')
            d = x ^ (x >> 8)
            bc = ((((d & M7) + M7) | d) & M80).bit_count()
            if bc == 0 or bc == CH or bc * 20 >= 17 * CH or bc * 25 <= 3 * CH:
                use_hybrid = True
                break
        if not use_hybrid:
            return plain(data)
    return hybrid(data)


def main():
    indir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    name = os.listdir(indir)[0]
    with open(os.path.join(indir, name), 'rb') as f:
        data = f.read()
    if data[-1:] == b'\n':
        data = data[:-1]
        if data[-1:] == b'\r':
            data = data[:-1]
    elif data[-1:] == b'\r':
        data = data[:-1]
    cid = name[:-3] if name.endswith('.in') else name
    result = encode(data) if data else b''
    with open(os.path.join(outdir, cid + '.out'), 'wb') as f:
        f.write(result)


main()
