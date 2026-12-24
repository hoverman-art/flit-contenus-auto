"""Relit les pages citées par les scénarios de la réserve et vérifie que chaque extrait s'y trouve encore, mot pour mot (réseau, à la main).
Usage : python3 reserve/verifier_sources.py [id]"""
import glob, html, json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
ICI = os.path.dirname(os.path.abspath(__file__))
PAGES = {}


def lire(url):
    if 'wikipedia.org/wiki/' in url:
        langue, titre = url.split('//')[1].split('.')[0], urllib.parse.unquote(url.split('/wiki/')[1])
        api = f'https://{langue}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(
            {'action': 'query', 'prop': 'extracts', 'explaintext': 1, 'redirects': 1, 'titles': titre, 'format': 'json', 'formatversion': 2})
        r = urllib.request.Request(api, headers={'User-Agent': 'FlitContenus/1.0 (https://flitnco.com)'})
        return json.loads(urllib.request.urlopen(r, timeout=40).read())['query']['pages'][0].get('extract', '')
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/130 Safari/537.36', 'Accept-Language': 'fr'})
    t = re.sub(r'(?is)<(script|style|noscript|svg).*?</\1>', ' ', urllib.request.urlopen(r, timeout=40).read().decode('utf-8', 'replace'))
    return html.unescape(re.sub(r'<[^>]+>', ' ', t))


def plat(t):
    return re.sub(r'[^a-z0-9]+', '', unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower())


def main():
    manque = 0
    for f in sorted(glob.glob(os.path.join(ICI, '*.json'))):
        s = json.load(open(f))
        if len(sys.argv) > 1 and s['id'] != sys.argv[1]:
            continue
        for p in s['phrases']:
            for x in p['sources']:
                u = x['url']
                if u not in PAGES:
                    try:
                        PAGES[u] = plat(lire(u))
                    except Exception as e:
                        PAGES[u] = None
                        print('PAGE ILLISIBLE', u, e)
                    time.sleep(.5)
                for bout in x['extrait'].split(' […] '):
                    if PAGES[u] is not None and plat(bout) not in PAGES[u]:
                        manque += 1
                        print('ABSENT', s['id'], '|', bout, '|', u)
    print(len(PAGES), 'pages lues,', sum(v is None for v in PAGES.values()), 'illisibles,', manque, 'extraits absents')
    sys.exit(1 if manque else 0)


if __name__ == '__main__':
    main()
