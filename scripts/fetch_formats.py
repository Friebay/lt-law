import urllib.request, os
BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
targets = {
 'CK': ('TAR.8A39C83848CB', 'ZRDEikqrRG'), 'BK': ('TAR.2B866DFF7D43', 'xrGMfyvVJL'),
 'BPK': ('TAR.EC588C321777', 'vBDWPBCSIb'), 'CPK': ('TAR.2E7C18F61454', 'UlcWkLCzCC'),
 'ABTI': ('TAR.67B5099C5848', 'ICVAgbiLFb'),
 'DK': ('f6d686707e7011e6b969d7ae07280e89', 'BXFztiXOjw'),
 'ANK': ('4ebe66c0262311e5bf92d6af3f6a2e8b', 'NvdnNTbHjP'),
 'KEL': ('TAR.65AD818F5F9C', 'ynvUfAsTXz'), 'VVT': ('TAR.DEBA0718FB0F', 'SdNDJssmJy'),
}
outdir = os.path.join(BASE, 'formats')
os.makedirs(outdir, exist_ok=True)
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=300).read()
for name, (did, ed) in targets.items():
    for fmt, ext in [('MSO2010_DOCX', 'docx')]:
        dst = os.path.join(outdir, f'{name}.{ext}')
        if os.path.exists(dst) and os.path.getsize(dst) > 5000:
            print(name, ext, 'cached', os.path.getsize(dst)); continue
        try:
            data = get(f'https://e-tar.lt/rs/actualedition/{did}/{ed}/format/{fmt}/')
            open(dst, 'wb').write(data)
            print(name, ext, 'OK', len(data), data[:4])
        except Exception as e:
            print(name, fmt, 'FAIL', e)
for name in ['BK', 'BPK']:
    did, ed = targets[name]
    dst = os.path.join(outdir, f'{name}.pdf')
    if os.path.exists(dst) and os.path.getsize(dst) > 5000:
        print(name, 'pdf cached', os.path.getsize(dst)); continue
    try:
        data = get(f'https://e-tar.lt/rs/actualedition/{did}/{ed}/format/ISO_PDF/')
        open(dst, 'wb').write(data)
        print(name, 'pdf OK', len(data), data[:5])
    except Exception as e:
        print(name, 'pdf FAIL', e)
