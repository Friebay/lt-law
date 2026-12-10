import urllib.request, re, os, html
BASE = os.environ.get('LT_LAW_DATA', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
targets = {
 'CK': 'TAR.8A39C83848CB', 'BK': 'TAR.2B866DFF7D43', 'BPK': 'TAR.EC588C321777',
 'CPK': 'TAR.2E7C18F61454', 'ABTI': 'TAR.67B5099C5848',
 'DK': 'f6d686707e7011e6b969d7ae07280e89', 'ANK': '4ebe66c0262311e5bf92d6af3f6a2e8b',
 'KEL': 'TAR.65AD818F5F9C', 'VVT': 'TAR.DEBA0718FB0F',
}
outdir = os.path.join(BASE, 'current')
os.makedirs(outdir, exist_ok=True)
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=180).read()
for name, did in targets.items():
    dst = os.path.join(outdir, name + '.html')
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        print(name, 'cached', os.path.getsize(dst)); continue
    try:
        page = get(f'https://www.e-tar.lt/portal/lt/legalAct/{did}/asr').decode('utf-8', 'replace')
        eds = sorted(set(re.findall(rf'actualedition/{re.escape(did)}/([A-Za-z0-9_-]+)/', page)))
        print(name, 'edition ids:', eds)
        if not eds:
            # try generic pattern
            eds = sorted(set(re.findall(r'actualedition/[^/]+/([A-Za-z0-9_-]+)/', page)))
            print('  generic:', eds[:5])
        if not eds: continue
        data = get(f'https://e-tar.lt/rs/actualedition/{did}/{eds[0]}')
        open(dst, 'wb').write(data)
        text = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', data.decode('utf-8', 'replace'))))
        print('  OK bytes', len(data), '|', text[:220])
    except Exception as e:
        print(name, 'FAIL', e)
