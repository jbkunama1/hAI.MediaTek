#!/usr/bin/env python3
import calendar, gzip, hashlib, hmac, io, json, os, re, secrets, sqlite3, sys, threading, time
import urllib.error, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlencode, urlparse, parse_qs

BASE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.realpath(os.path.join(BASE, 'static'))
SEED = os.path.join(BASE, 'seed', 'media.json')
DATA = os.environ.get('DATA_DIR', '/data')
DB_PATH = os.path.join(DATA, 'mediatek.db')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD', '')
COOKIE_SECURE = os.environ.get('COOKIE_SECURE', 'auto')
TRUST_PROXY = os.environ.get('TRUST_PROXY', '0') == '1'
PORT = int(os.environ.get('PORT', '8080'))
TMDB_KEY = os.environ.get('TMDB_API_KEY', '').strip()
TMDB_LANG = os.environ.get('TMDB_LANGUAGE', 'de-DE')
REGION = os.environ.get('TMDB_REGION', 'DE')
EPG_URL = os.environ.get('EPG_URL', '').strip()
EPG_UA = os.environ.get('EPG_USER_AGENT', 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36').strip()
EPG_HOURS = max(1, int(os.environ.get('EPG_REFRESH_H', '6')))
EPG_MAX = int(os.environ.get('EPG_MAX_MB', '60')) * 1024 * 1024
EPG_MAX_ITEMS = 150000
MAX_BODY = 2 * 1024 * 1024
MAX_ITEMS = 2000
SESSION_TTL = 8 * 3600
ADMIN_ENABLED = len(ADMIN_PASSWORD) >= 4
PW_DIGEST = hashlib.sha256(ADMIN_PASSWORD.encode()).digest()
UA = {'User-Agent': 'hAI.MediaTek/1.0', 'Accept': 'application/json'}

ID_RE = re.compile(r'^[a-z0-9][a-z0-9_-]{0,47}$')
URL_RE = re.compile(r'^https://[A-Za-z0-9._~:/?#@!$&()*+,;=%-]{1,290}$')
EPG_URL_RE = re.compile(r'^https?://[^\s]{4,}$')
POSTER_RE = re.compile(r'^/[A-Za-z0-9_.-]{1,80}[.](jpg|jpeg|png|webp)$')
STATUSES = ('want', 'watching', 'seen')

DEFAULT_THEMES = [
  ('ocean', 'Ocean', '#07131f', '#19c2c9', '#2563eb', '#0ea5a4', '#e8f4f8', '#8fb0c4', '#19c2c9', '#04222a', 0.07),
  ('neon', 'Neon', '#0a0614', '#ff2bd6', '#00e5ff', '#7c3aed', '#f5eaff', '#b7a3d6', '#00e5ff', '#02222a', 0.06),
  ('aurora', 'Aurora', '#06130f', '#34d399', '#38bdf8', '#a78bfa', '#e9fff6', '#8fbfae', '#34d399', '#032016', 0.07),
  ('sunset', 'Sunset', '#170a10', '#fb7185', '#f59e0b', '#c026d3', '#fff0ea', '#d5a99a', '#fb923c', '#2a0f02', 0.07),
  ('light', 'Light', '#eef3f8', '#67e8f9', '#a5b4fc', '#f9a8d4', '#0f2233', '#52677a', '#0e7490', '#ffffff', 0.55),
]
COLOR_KEYS = ['base', 'b1', 'b2', 'b3', 'fg', 'mut', 'ac', 'ink']
DEFAULT_SETTINGS = {
  'siteTitle': 'hAI.MediaTek', 'kicker': 'Mediathek',
  'lead': 'Alles, was du noch schauen willst, an einem Ort - mit Postern, Infos, Anbieter-Suche und EPG.',
  'defaultTheme': 'ocean', 'radius': 18, 'animations': True, 'themeSwitcher': True,
  'epgEnabled': True, 'epgUrl': '',
}
PRIVATE_SETTINGS = ('epgUrl',)

WLOCK = threading.Lock()
RLOCK = threading.Lock()
ELOCK = threading.Lock()
EPG_WAKE = threading.Event()
SESSIONS = {}
FAILS = {}
RL = {}
CACHE = {}
EPG = {'items': [], 'channels': {}, 'loaded': 0, 'error': ''}


class VErr(Exception):
  pass


class UpErr(Exception):
  def __init__(self, code, msg):
    Exception.__init__(self, msg)
    self.code = code


def db():
  c = sqlite3.connect(DB_PATH, timeout=10)
  c.row_factory = sqlite3.Row
  return c


def v_str(v, name, mx, req=False):
  if v is None:
    v = ''
  if not isinstance(v, str):
    raise VErr(name + ': Text erwartet')
  v = v.strip()
  if len(v) > mx:
    raise VErr(name + ': max. ' + str(mx) + ' Zeichen')
  if req and not v:
    raise VErr(name + ': Pflichtfeld')
  if any(ord(ch) < 32 for ch in v):
    raise VErr(name + ': Steuerzeichen nicht erlaubt')
  return v


def v_id(v, name='id'):
  if not isinstance(v, str) or not ID_RE.match(v):
    raise VErr(name + ': nur a-z, 0-9, _ und - (max. 48 Zeichen)')
  return v


def v_item(d):
  if not isinstance(d, dict):
    raise VErr('Titel: Objekt erwartet')
  typ = d.get('type')
  if typ not in ('movie', 'tv'):
    raise VErr('type: movie oder tv')
  tid = d.get('tmdbId')
  if tid is not None and (not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0):
    raise VErr('tmdbId: positive Zahl')
  poster = v_str(d.get('poster'), 'poster', 300)
  if poster and not (POSTER_RE.match(poster) or URL_RE.match(poster)):
    raise VErr('poster: TMDB-Pfad oder https-Link')
  year = v_str(d.get('year'), 'year', 4)
  if year and not re.match(r'^[0-9]{4}$', year):
    raise VErr('year: 4 Ziffern')
  genres = d.get('genres') or []
  if not isinstance(genres, list) or len(genres) > 8:
    raise VErr('genres: max. 8 Eintraege')
  try:
    rating = round(float(d.get('rating') or 0), 1)
  except (TypeError, ValueError):
    raise VErr('rating: Zahl erwartet')
  if not 0 <= rating <= 10:
    raise VErr('rating: 0 bis 10')
  status = d.get('status') or 'want'
  if status not in STATUSES:
    raise VErr('status: want, watching oder seen')
  out = {'type': typ, 'tmdbId': tid, 'title': v_str(d.get('title'), 'title', 120, True), 'year': year,
         'overview': v_str(d.get('overview'), 'overview', 600), 'poster': poster,
         'genres': [v_str(g, 'genre', 30, True) for g in genres], 'rating': rating, 'status': status,
         'note': v_str(d.get('note'), 'note', 200)}
  if isinstance(d.get('added'), str) and re.match(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$', d['added']):
    out['added'] = d['added']
  return out


def v_settings(d, theme_ids, base):
  if not isinstance(d, dict):
    raise VErr('Einstellungen: Objekt erwartet')
  s = dict(base)
  if 'siteTitle' in d:
    s['siteTitle'] = v_str(d['siteTitle'], 'siteTitle', 60, True)
  if 'kicker' in d:
    s['kicker'] = v_str(d['kicker'], 'kicker', 40)
  if 'lead' in d:
    s['lead'] = v_str(d['lead'], 'lead', 300)
  if 'radius' in d:
    try:
      r = int(d['radius'])
    except (TypeError, ValueError):
      raise VErr('radius: Zahl erwartet')
    if not 4 <= r <= 32:
      raise VErr('radius: 4 bis 32')
    s['radius'] = r
  for k in ('animations', 'themeSwitcher', 'epgEnabled'):
    if k in d:
      if not isinstance(d[k], bool):
        raise VErr(k + ': true/false erwartet')
      s[k] = d[k]
  if 'epgUrl' in d:
    u = v_str(d['epgUrl'], 'epgUrl', 500)
    if u and not EPG_URL_RE.match(u):
      raise VErr('epgUrl: Link mit http:// oder https:// erwartet')
    s['epgUrl'] = u
  if 'defaultTheme' in d:
    s['defaultTheme'] = d['defaultTheme']
  if s['defaultTheme'] not in theme_ids:
    s['defaultTheme'] = 'ocean' if 'ocean' in theme_ids else sorted(theme_ids)[0]
  return s


def upsert(c, table, rid, data):
  pos = c.execute('SELECT COALESCE(MAX(pos),-1)+1 FROM ' + table).fetchone()[0]
  c.execute('INSERT INTO ' + table + '(id,data,pos) VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data',
            (rid, json.dumps(data, ensure_ascii=False), pos))


def list_rows(c, table, desc=False):
  out = []
  order = 'pos DESC,id' if desc else 'pos,id'
  for r in c.execute('SELECT id,data FROM ' + table + ' ORDER BY ' + order):
    d = json.loads(r['data'])
    d['id'] = r['id']
    out.append(d)
  return out


def get_settings(c, public=False):
  s = dict(DEFAULT_SETTINGS)
  for r in c.execute('SELECT key,value FROM settings'):
    if r['key'] in s:
      try:
        s[r['key']] = json.loads(r['value'])
      except ValueError:
        pass
  if public:
    for k in PRIVATE_SETTINGS:
      s.pop(k, None)
  return s


def save_settings(c, s):
  for k, v in s.items():
    c.execute('INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (k, json.dumps(v)))


def init_db():
  os.makedirs(DATA, exist_ok=True)
  c = db()
  c.executescript(
    'CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);'
    'CREATE TABLE IF NOT EXISTS themes(id TEXT PRIMARY KEY, data TEXT NOT NULL, pos INTEGER NOT NULL DEFAULT 0);'
    'CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, data TEXT NOT NULL, pos INTEGER NOT NULL DEFAULT 0);')
  if not c.execute('SELECT 1 FROM themes').fetchone():
    for i, t in enumerate(DEFAULT_THEMES):
      d = {'label': t[1], 'glassAlpha': t[10]}
      d.update(dict(zip(COLOR_KEYS, t[2:10])))
      c.execute('INSERT OR IGNORE INTO themes VALUES(?,?,?)', (t[0], json.dumps(d), i))
  if not c.execute('SELECT 1 FROM items').fetchone() and os.path.isfile(SEED):
    try:
      seed = json.load(open(SEED, encoding='utf-8')).get('items', [])
      today = datetime.now().strftime('%Y-%m-%d')
      for g in seed[:MAX_ITEMS]:
        it = v_item(g)
        it['added'] = today
        upsert(c, 'items', v_id(g.get('id')), it)
    except (VErr, ValueError, OSError) as e:
      print('Seed uebersprungen:', e, file=sys.stderr)
  c.commit()
  c.close()


def do_import(c, p):
  if not isinstance(p, dict) or p.get('mode') not in ('merge', 'replace') or not isinstance(p.get('data'), dict):
    raise VErr('mode (merge oder replace) und data erwartet')
  ins = p['data'].get('items')
  if not isinstance(ins, list) or len(ins) > MAX_ITEMS:
    raise VErr('items: Liste mit max. ' + str(MAX_ITEMS) + ' Eintraegen')
  new = {}
  for i in ins:
    new[v_id(i.get('id') if isinstance(i, dict) else None, 'item.id')] = v_item(i)
  if p['mode'] == 'replace':
    c.execute('DELETE FROM items')
  for k, v in new.items():
    upsert(c, 'items', k, v)
  n = c.execute('SELECT COUNT(*) FROM items').fetchone()[0]
  if n > MAX_ITEMS:
    raise VErr('Zu viele Titel nach dem Import')
  return {'items': n}


# ---------- TMDB ----------
def tmdb_get(path, params=None, ttl=3600):
  if not TMDB_KEY:
    raise UpErr(503, 'TMDB ist nicht konfiguriert (TMDB_API_KEY fehlt)')
  ck = path + '?' + urlencode(sorted((params or {}).items()))
  now = time.time()
  hit = CACHE.get(ck)
  if hit and hit[0] > now:
    return hit[1]
  p = dict(params or {})
  p['language'] = TMDB_LANG
  headers = dict(UA)
  if TMDB_KEY.startswith('eyJ'):
    headers['Authorization'] = 'Bearer ' + TMDB_KEY
  else:
    p['api_key'] = TMDB_KEY
  req = urllib.request.Request('https://api.themoviedb.org/3' + path + '?' + urlencode(p), headers=headers)
  try:
    with urllib.request.urlopen(req, timeout=10) as r:
      data = json.loads(r.read(2 * 1024 * 1024).decode('utf-8'))
  except urllib.error.HTTPError as e:
    raise UpErr(502, 'TMDB-Fehler ' + str(e.code))
  except Exception:
    raise UpErr(502, 'TMDB nicht erreichbar')
  if len(CACHE) > 500:
    CACHE.clear()
  CACHE[ck] = (now + ttl, data)
  return data


def norm_result(r, typ=None):
  t = typ or r.get('media_type')
  if t not in ('movie', 'tv') or not isinstance(r.get('id'), int):
    return None
  date = r.get('release_date') or r.get('first_air_date') or ''
  return {'type': t, 'tmdbId': r['id'], 'title': r.get('title') or r.get('name') or '', 'year': date[:4],
          'overview': (r.get('overview') or '')[:600], 'poster': r.get('poster_path') or '',
          'rating': round(r.get('vote_average') or 0, 1), 'genres': [], 'status': ''}


def item_from_tmdb(typ, tid, status):
  d = tmdb_get('/' + typ + '/' + str(tid))
  date = d.get('release_date') or d.get('first_air_date') or ''
  return v_item({'type': typ, 'tmdbId': tid, 'title': d.get('title') or d.get('name') or '', 'year': date[:4],
                 'overview': (d.get('overview') or '')[:600], 'poster': d.get('poster_path') or '',
                 'genres': [g.get('name', '')[:30] for g in (d.get('genres') or [])][:8],
                 'rating': round(d.get('vote_average') or 0, 1), 'status': status})


def providers_for(typ, tid):
  d = tmdb_get('/' + typ + '/' + str(tid) + '/watch/providers', None, 21600)
  r = (d.get('results') or {}).get(REGION) or {}
  names = lambda k: [p.get('provider_name', '') for p in (r.get(k) or [])]
  link = r.get('link', '') if URL_RE.match(r.get('link', '') or '') else ''
  return {'region': REGION, 'link': link, 'flatrate': names('flatrate'), 'ads': names('ads') + names('free'),
          'rent': names('rent'), 'buy': names('buy')}


# ---------- EPG ----------
def xt(s):
  m = re.match(r'^([0-9]{14})[ ]*([+-][0-9]{4})?', s or '')
  if not m:
    return 0
  t = calendar.timegm(time.strptime(m.group(1), '%Y%m%d%H%M%S'))
  off = m.group(2)
  if off:
    t -= (1 if off[0] == '+' else -1) * (int(off[1:3]) * 3600 + int(off[3:5]) * 60)
  return t


def epg_cfg():
  c = db()
  try:
    s = get_settings(c)
  finally:
    c.close()
  url = (s.get('epgUrl') or '').strip() or EPG_URL
  return (bool(s.get('epgEnabled', True)) and bool(url)), url


def epg_status():
  with ELOCK:
    n = len(EPG['items'])
  return {'loaded': EPG['loaded'], 'error': EPG['error'], 'count': n, 'envUrl': bool(EPG_URL)}


def epg_fetch(url):
  req = urllib.request.Request(url, headers={'User-Agent': EPG_UA, 'Accept': 'application/xml,text/xml,application/gzip,*/*;q=0.8',
                                             'Accept-Encoding': 'identity'})
  with urllib.request.urlopen(req, timeout=90) as r:
    raw = r.read(EPG_MAX + 1)
  if len(raw) > EPG_MAX:
    raise ValueError('EPG-Datei zu gross')
  if raw[:2] == bytes([0x1f, 0x8b]):
    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(EPG_MAX * 4 + 1)
    if len(raw) > EPG_MAX * 4:
      raise ValueError('EPG entpackt zu gross')
  now = time.time()
  chans, items = {}, []
  for ev, e in ET.iterparse(io.BytesIO(raw), events=('end',)):
    if e.tag == 'channel':
      n = e.find('display-name')
      chans[e.get('id', '')] = ((n.text or '').strip() if n is not None else '') or e.get('id', '')
      e.clear()
    elif e.tag == 'programme':
      s, en = xt(e.get('start')), xt(e.get('stop'))
      if en > now and s < now + 7 * 86400 and len(items) < EPG_MAX_ITEMS:
        t, d = e.find('title'), e.find('desc')
        title = ((t.text if t is not None else '') or '').strip()[:120]
        if title:
          items.append((e.get('channel', ''), s, en, title, ((d.text if d is not None else '') or '').strip()[:300], title.lower()))
      e.clear()
  items.sort(key=lambda x: x[1])
  with ELOCK:
    EPG['items'], EPG['channels'], EPG['loaded'] = items, chans, int(now)


def epg_loop():
  time.sleep(20)
  while True:
    EPG_WAKE.clear()
    try:
      on, url = epg_cfg()
    except Exception:
      on, url = False, ''
    if not on:
      with ELOCK:
        EPG['items'], EPG['channels'], EPG['loaded'] = [], {}, 0
      EPG['error'] = ''
      EPG_WAKE.wait(600)
      continue
    wait = EPG_HOURS * 3600
    try:
      epg_fetch(url)
      EPG['error'] = ''
    except urllib.error.HTTPError as e:
      EPG['error'] = 'HTTP ' + str(e.code)
      wait = 3600 if e.code in (403, 429) else 600
      sys.stderr.write('EPG-Fehler HTTP %s (neuer Versuch in %d Min)\n' % (e.code, wait // 60))
    except Exception as e:
      EPG['error'] = type(e).__name__
      wait = 600
      sys.stderr.write('EPG-Fehler (neuer Versuch in 10 Min): %r\n' % (e,))
    EPG_WAKE.wait(wait)


def epg_search(q):
  q = q.lower()
  now = time.time()
  out = []
  with ELOCK:
    items, chans = EPG['items'], EPG['channels']
  for c, s, e, t, d, tl in items:
    if e > now and q in tl:
      out.append({'channel': chans.get(c, c), 'start': int(s), 'stop': int(e), 'title': t, 'desc': d})
      if len(out) >= 80:
        break
  return out


MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg',
        '.webp': 'image/webp', '.ico': 'image/x-icon'}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' https://image.tmdb.org https: data:; font-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")


class H(BaseHTTPRequestHandler):
  server_version = 'MediaTekPortal'
  sys_version = ''
  protocol_version = 'HTTP/1.1'
  timeout = 20

  def log_message(self, fmt, *args):
    sys.stderr.write('%s %s\n' % (self.client_ip(), fmt % args))

  def client_ip(self):
    if TRUST_PROXY:
      xff = self.headers.get('X-Forwarded-For', '')
      if xff:
        return xff.split(',')[-1].strip()[:64]
    return self.client_address[0]

  def secure_cookie(self):
    if COOKIE_SECURE == '1':
      return True
    return COOKIE_SECURE == 'auto' and TRUST_PROXY and self.headers.get('X-Forwarded-Proto', '') == 'https'

  def out(self, code, body=b'', ctype='application/json', headers=None):
    self.send_response(code)
    self.send_header('Content-Type', ctype)
    self.send_header('Content-Length', str(len(body)))
    self.send_header('Content-Security-Policy', CSP)
    self.send_header('X-Content-Type-Options', 'nosniff')
    self.send_header('X-Frame-Options', 'DENY')
    self.send_header('Referrer-Policy', 'no-referrer')
    self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
    for k, v in (headers or {}).items():
      self.send_header(k, v)
    self.end_headers()
    if self.command != 'HEAD':
      self.wfile.write(body)

  def js(self, code, obj, headers=None):
    h = {'Cache-Control': 'no-store'}
    h.update(headers or {})
    self.out(code, json.dumps(obj, ensure_ascii=False).encode(), 'application/json; charset=utf-8', h)

  def err(self, code, msg, headers=None):
    self.js(code, {'error': msg}, headers)

  def body(self):
    try:
      n = int(self.headers.get('Content-Length', '0'))
    except ValueError:
      raise VErr('Content-Length ungueltig')
    if n < 0 or n > MAX_BODY:
      raise VErr('Anfrage zu gross')
    return self.rfile.read(n) if n else b''

  def json_body(self):
    if self.headers.get('Content-Type', '').split(';')[0].strip() != 'application/json':
      raise VErr('Content-Type application/json erwartet')
    try:
      return json.loads(self.body().decode('utf-8') or '{}')
    except ValueError:
      raise VErr('Ungueltiges JSON')

  def session(self):
    m = re.search(r'(?:^|;[ ]*)mt_session=([A-Za-z0-9_-]{20,80})', self.headers.get('Cookie', ''))
    if not m:
      return None
    now = time.time()
    for k in [k for k, v in SESSIONS.items() if v['exp'] < now]:
      SESSIONS.pop(k, None)
    s = SESSIONS.get(m.group(1))
    if s:
      s['token'] = m.group(1)
    return s

  def origin_ok(self):
    o = self.headers.get('Origin')
    return not o or urlparse(o).netloc == self.headers.get('Host', '')

  def rate_limit(self):
    ip, now = self.client_ip(), time.time()
    with RLOCK:
      l = [t for t in RL.get(ip, []) if t > now - 60]
      if len(l) >= 40:
        RL[ip] = l
        raise UpErr(429, 'Zu viele Anfragen, bitte kurz warten')
      l.append(now)
      RL[ip] = l
      if len(RL) > 2000:
        RL.clear()

  def dispatch(self, method):
    path = urlparse(self.path).path
    try:
      if path.startswith('/api/'):
        return self.api(method, path)
      if method not in ('GET', 'HEAD'):
        return self.err(405, 'Methode nicht erlaubt')
      if path == '/healthz':
        return self.out(200, b'ok', 'text/plain')
      return self.static(path)
    except VErr as e:
      self.err(400, str(e))
    except UpErr as e:
      self.err(e.code, str(e))
    except Exception as e:
      sys.stderr.write('Fehler: %r\n' % (e,))
      self.err(500, 'Interner Fehler')

  def do_GET(self): self.dispatch('GET')
  def do_HEAD(self): self.dispatch('HEAD')
  def do_POST(self): self.dispatch('POST')
  def do_PUT(self): self.dispatch('PUT')
  def do_DELETE(self): self.dispatch('DELETE')

  def static(self, path):
    f = 'index.html' if path in ('/', '/index.html') else 'admin.html' if path in ('/admin', '/admin/') else unquote(path).lstrip('/')
    full = os.path.realpath(os.path.join(STATIC, f))
    if not full.startswith(STATIC + os.sep) or not os.path.isfile(full):
      return self.err(404, 'Nicht gefunden')
    ext = os.path.splitext(full)[1].lower()
    with open(full, 'rb') as fh:
      data = fh.read()
    self.out(200, data, MIME.get(ext, 'application/octet-stream'), {'Cache-Control': 'no-cache'})

  def lookup(self, path):
    self.rate_limit()
    qs = dict((k, v[0]) for k, v in parse_qs(urlparse(self.path).query).items())
    if path == '/api/tmdb/search':
      q, typ = qs.get('q', '').strip()[:100], qs.get('type', '')
      if len(q) < 2:
        return self.js(200, {'results': []})
      ep = {'movie': '/search/movie', 'tv': '/search/tv'}.get(typ, '/search/multi')
      d = tmdb_get(ep, {'query': q, 'include_adult': 'false', 'page': '1'})
      t = typ if typ in ('movie', 'tv') else None
      res = [x for x in (norm_result(r, t) for r in d.get('results', [])) if x][:24]
      return self.js(200, {'results': res})
    if path == '/api/tmdb/providers':
      typ = qs.get('type', '')
      if typ not in ('movie', 'tv'):
        raise VErr('type: movie oder tv')
      try:
        tid = int(qs.get('id', ''))
      except ValueError:
        raise VErr('id: Zahl erwartet')
      if tid <= 0:
        raise VErr('id: Zahl erwartet')
      return self.js(200, providers_for(typ, tid))
    if path == '/api/tmdb/where':
      typ = qs.get('type', '')
      if typ not in ('movie', 'tv'):
        raise VErr('type: movie oder tv')
      if qs.get('id'):
        try:
          tid = int(qs['id'])
        except ValueError:
          raise VErr('id: Zahl erwartet')
        if tid <= 0:
          raise VErr('id: Zahl erwartet')
      else:
        t = qs.get('title', '').strip()[:120]
        if len(t) < 2:
          raise VErr('title fehlt')
        params = {'query': t, 'include_adult': 'false', 'page': '1'}
        y = qs.get('year', '')
        if re.match(r'^[0-9]{4}$', y):
          params['year' if typ == 'movie' else 'first_air_date_year'] = y
        res = tmdb_get('/search/' + typ, params).get('results', [])
        if not res and len(params) > 3:
          params.pop('year', None)
          params.pop('first_air_date_year', None)
          res = tmdb_get('/search/' + typ, params).get('results', [])
        if not res or not isinstance(res[0].get('id'), int):
          return self.js(200, {'found': False})
        tid = res[0]['id']
      d = tmdb_get('/' + typ + '/' + str(tid))
      info = norm_result(d, typ)
      if not info:
        return self.js(200, {'found': False})
      info['genres'] = [g.get('name', '')[:30] for g in (d.get('genres') or [])][:8]
      info.update(providers_for(typ, tid))
      cinema = ''
      if typ == 'movie':
        rd = tmdb_get('/movie/' + str(tid) + '/release_dates', None, 21600)
        dates = []
        for blk in rd.get('results', []):
          if blk.get('iso_3166_1') == REGION:
            for x in blk.get('release_dates', []):
              if x.get('type') in (2, 3) and re.match(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}', x.get('release_date') or ''):
                dates.append(x['release_date'][:10])
        cinema = min(dates) if dates else ''
      info['cinema'] = cinema
      info['found'] = True
      return self.js(200, info)
    q = qs.get('q', '').strip()[:100]
    if not epg_cfg()[0]:
      raise UpErr(503, 'EPG ist ausgeschaltet oder nicht konfiguriert')
    if len(q) < 2:
      return self.js(200, {'results': []})
    return self.js(200, {'results': epg_search(q)})

  def api(self, method, path):
    if method == 'GET' and path == '/api/public':
      c = db()
      data = {'settings': get_settings(c, True), 'themes': list_rows(c, 'themes'), 'items': list_rows(c, 'items', True),
              'config': {'tmdb': bool(TMDB_KEY), 'epg': epg_cfg()[0], 'epgLoaded': EPG['loaded'], 'region': REGION}}
      c.close()
      return self.js(200, data)
    if method == 'GET' and path in ('/api/tmdb/search', '/api/tmdb/providers', '/api/tmdb/where', '/api/epg/search'):
      return self.lookup(path)
    if not path.startswith('/api/admin/'):
      return self.err(404, 'Nicht gefunden')
    if not ADMIN_ENABLED:
      return self.err(503, 'Admin deaktiviert: ADMIN_PASSWORD (min. 4 Zeichen) setzen')
    sub = path[len('/api/admin/'):]
    if method != 'GET' and not self.origin_ok():
      return self.err(403, 'Origin nicht erlaubt')
    if sub == 'login' and method == 'POST':
      return self.login()
    s = self.session()
    if not s:
      return self.err(401, 'Nicht angemeldet')
    if method != 'GET' and not hmac.compare_digest(self.headers.get('X-CSRF-Token', ''), s['csrf']):
      return self.err(403, 'CSRF-Token ungueltig')
    if sub == 'logout' and method == 'POST':
      SESSIONS.pop(s['token'], None)
      return self.js(200, {'ok': True}, {'Set-Cookie': 'mt_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict'})
    if sub == 'state' and method == 'GET':
      c = db()
      data = {'settings': get_settings(c), 'themes': list_rows(c, 'themes'), 'items': list_rows(c, 'items', True), 'csrf': s['csrf'],
              'epg': epg_status()}
      c.close()
      return self.js(200, data)
    if sub == 'export/db' and method == 'GET':
      c = db()
      blob = c.serialize()
      c.close()
      name = datetime.now().strftime('mediatek-%Y%m%d-%H%M%S.db')
      return self.out(200, bytes(blob), 'application/vnd.sqlite3',
                      {'Content-Disposition': 'attachment; filename="' + name + '"', 'Cache-Control': 'no-store'})
    if sub == 'export/json' and method == 'GET':
      c = db()
      st = get_settings(c, True)
      data = {'schema': 1, 'exported': datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'settings': st, 'items': list_rows(c, 'items', True)}
      c.close()
      name = datetime.now().strftime('mediatek-%Y%m%d-%H%M%S.json')
      return self.js(200, data, {'Content-Disposition': 'attachment; filename="' + name + '"'})
    return self.api_write(method, sub)

  def api_write(self, method, sub):
    c = db()
    try:
      with WLOCK:
        return self.api_write_locked(c, method, sub)
    except sqlite3.Error as e:
      c.rollback()
      sys.stderr.write('DB-Fehler: %r\n' % (e,))
      return self.err(500, 'Datenbankfehler')
    except (VErr, UpErr):
      c.rollback()
      raise
    finally:
      c.close()

  def api_write_locked(self, c, method, sub):
    parts = sub.split('/')
    if sub == 'settings' and method == 'PUT':
      tids = set(t['id'] for t in list_rows(c, 'themes'))
      b = self.json_body()
      s = v_settings(b, tids, get_settings(c))
      save_settings(c, s)
      c.commit()
      if isinstance(b, dict) and ('epgEnabled' in b or 'epgUrl' in b):
        EPG_WAKE.set()
      return self.js(200, {'settings': s})
    if sub == 'epg/refresh' and method == 'POST':
      EPG_WAKE.set()
      return self.js(200, {'ok': True})
    if sub == 'items' and method == 'POST':
      b = self.json_body()
      if not isinstance(b, dict):
        raise VErr('Objekt erwartet')
      if c.execute('SELECT COUNT(*) FROM items').fetchone()[0] >= MAX_ITEMS:
        raise VErr('Max. ' + str(MAX_ITEMS) + ' Titel')
      if b.get('tmdbId') is not None:
        typ, tid = b.get('type'), b.get('tmdbId')
        if typ not in ('movie', 'tv') or not isinstance(tid, int) or isinstance(tid, bool) or tid <= 0:
          raise VErr('type oder tmdbId ungueltig')
        rid = typ + '-' + str(tid)
        if c.execute('SELECT 1 FROM items WHERE id=?', (rid,)).fetchone():
          raise VErr('Schon in der Sammlung')
        st = b.get('status') or 'want'
        if st not in STATUSES:
          raise VErr('status ungueltig')
        item = item_from_tmdb(typ, tid, st)
      else:
        rid = 'manual-' + secrets.token_hex(4)
        item = v_item(b)
      item['added'] = datetime.now().strftime('%Y-%m-%d')
      upsert(c, 'items', rid, item)
      c.commit()
      item['id'] = rid
      return self.js(200, {'item': item})
    if parts[0] == 'items' and len(parts) == 2:
      rid = v_id(unquote(parts[1]), 'id')
      row = c.execute('SELECT data FROM items WHERE id=?', (rid,)).fetchone()
      if not row:
        return self.err(404, 'Nicht gefunden')
      if method == 'PUT':
        cur, b = json.loads(row['data']), self.json_body()
        if not isinstance(b, dict):
          raise VErr('Objekt erwartet')
        for k in ('status', 'note', 'title', 'type', 'year', 'overview', 'poster', 'tmdbId', 'genres', 'rating'):
          if k in b:
            cur[k] = b[k]
        cur = v_item(cur)
        c.execute('UPDATE items SET data=? WHERE id=?', (json.dumps(cur, ensure_ascii=False), rid))
        c.commit()
        return self.js(200, {'ok': True})
      if method == 'DELETE':
        c.execute('DELETE FROM items WHERE id=?', (rid,))
        c.commit()
        return self.js(200, {'ok': True})
    if sub == 'import' and method == 'POST':
      res = do_import(c, self.json_body())
      c.commit()
      return self.js(200, res)
    return self.err(404, 'Nicht gefunden')

  def login(self):
    ip = self.client_ip()
    now = time.time()
    f = FAILS.get(ip)
    if f and f['until'] > now:
      return self.err(429, 'Zu viele Versuche, bitte spaeter erneut', {'Retry-After': str(int(f['until'] - now))})
    b = self.json_body()
    pw = str(b.get('password', '')) if isinstance(b, dict) else ''
    if hmac.compare_digest(hashlib.sha256(pw.encode()).digest(), PW_DIGEST):
      FAILS.pop(ip, None)
      if len(SESSIONS) > 20:
        SESSIONS.pop(min(SESSIONS, key=lambda k: SESSIONS[k]['exp']), None)
      tok, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
      SESSIONS[tok] = {'exp': now + SESSION_TTL, 'csrf': csrf}
      ck = 'mt_session=' + tok + '; Path=/; Max-Age=' + str(SESSION_TTL) + '; HttpOnly; SameSite=Strict' + ('; Secure' if self.secure_cookie() else '')
      return self.js(200, {'csrf': csrf}, {'Set-Cookie': ck})
    f = FAILS.setdefault(ip, {'n': 0, 'until': 0})
    f['n'] += 1
    if f['n'] >= 5:
      f['until'], f['n'] = now + 300, 0
    time.sleep(0.5)
    return self.err(401, 'Passwort falsch')


def main():
  init_db()
  if not ADMIN_ENABLED:
    print('Hinweis: Admin deaktiviert (ADMIN_PASSWORD fehlt oder < 4 Zeichen)', file=sys.stderr)
  if not TMDB_KEY:
    print('Hinweis: TMDB_API_KEY fehlt - Suche und Anbieter deaktiviert', file=sys.stderr)
  threading.Thread(target=epg_loop, daemon=True).start()
  srv = ThreadingHTTPServer(('0.0.0.0', PORT), H)
  srv.daemon_threads = True
  srv.serve_forever()


if __name__ == '__main__':
  main()
