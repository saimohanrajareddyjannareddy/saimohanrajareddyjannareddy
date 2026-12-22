"""Downloads CC0 assets from Poly Haven into assets/ and logs them. Plain Python, no Blender needed."""
import json, os, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WANT = [('hdri', 'kloofendal_48d_partly_cloudy_puresky', 'hdri', '4k'), ('asphalt', 'asphalt_track', 'textures/asphalt', '2k')]


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'blender-asset-fetch/1.0'}), timeout=120).read()


log = []
for kind, slug, sub, res in WANT:
    d = os.path.join(ROOT, 'assets', sub); os.makedirs(d, exist_ok=True); f = json.loads(get(f'https://api.polyhaven.com/files/{slug}'))
    urls = [f['hdri'][res]['hdr']['url']] if kind == 'hdri' else [f[k][res]['jpg']['url'] for k in ('Diffuse', 'Rough', 'nor_gl')]
    for u in urls:
        p = os.path.join(d, os.path.basename(u))
        if not os.path.exists(p): open(p, 'wb').write(get(u))
        print(p, os.path.getsize(p)//1024, 'KB')
    log.append(f'{slug} ({kind}, {res}) | Poly Haven | https://polyhaven.com/a/{slug} | CC0 1.0')
open(os.path.join(ROOT, 'assets_credits.txt'), 'w').write('Asset | Source | Link | Licence\n'+'\n'.join(log)+'\nAll buildings, vehicles, trees, people, signals and street furniture | modelled for this project by the scripts in scripts/ | - | own work\n')
