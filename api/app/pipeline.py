from pydantic_core import to_json
from .timing import mark, timed, reset_clock, begin, finish
"""Pure validation, minimisation and authenticated encryption."""
import base64
import os
import re
import time
from collections import deque
from datetime import datetime, timezone
from hashlib import sha256

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import hashes
from . import hklib as hk

UUID = re.compile(r'[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}', re.I | re.ASCII)
DATE = re.compile(r'\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(?:\.\d+)?(?:[Zz]|[+-](?:[01]\d|2[0-3]):[0-5]\d)', re.ASCII)
B64 = re.compile('[a-zA-Z0-9+/]+={0,2}')
FIELDS = dict(source_node=(1,64), src_ip=(2,45), dst_ip=(2,45), subject_id=(1,128),
              actor=(1,128), action=(1,512), free_text=(0,4096))
PERSONAL = ('subject_id','actor','src_ip','dst_ip')
PATTERNS = {k:re.compile(v,re.I) for k,v in {
    'password':r'pass[\s_-]{0,8}(?:word|wd|phrase)|pwd|https?://[^/\s:@]{1,128}:[^/\s@]{1,256}@',
    'key':r'api[\s_-]{0,8}key|private[\s_-]{0,8}key|client[\s_-]{0,8}secret|sk_(?:live|test)_',
    'cookie':r'cookie|session(?:id|_id)?|jsessionid',
    'token':r'bearer|token|jwt|eyJ[\w-]{2,2048}\.[\w-]{1,1024}\.'
}.items()}


class Window:
    """One uvicorn process. Only called synchronously on its event loop."""
    def __init__(self):
        self.queue = deque()
        self.count = 0

    def add(self, n, now=None):
        now = time.monotonic() if now is None else now
        while self.queue and self.queue[0][0] <= now-1:
            self.count -= self.queue.popleft()[1]
        if n:
            self.queue.append((now,n))
            self.count += n
        return 8 if self.count > 20000 else 6


def timestamp(s):
    if not DATE.fullmatch(s):
        raise ValueError
    return datetime.fromisoformat(s.upper()).astimezone(timezone.utc)


def structure(b):
    try:
        if len(b)!=10 or not UUID.fullmatch(b['batch_id']):
            return False
        timestamp(b['created_at'])
        for name, low, high in [('source_module',1,64),('pow_challenge',8,128),
                                ('public_key',80,1024),('signature',80,256)]:
            v = b[name]
            if type(v)!=str or not low<=len(v)<=high or '\x00' in v:
                return False
        if not B64.fullmatch(b['public_key']) or not B64.fullmatch(b['signature']):
            return False
        if not re.fullmatch('[0-9a-f]{64}', b['payload_hash']):
            return False
        if type(b['pow_nonce'])!=int or b['pow_nonce']<0 or type(b['pow_difficulty'])!=int or b['pow_difficulty'] not in (6,8):
            return False
        if type(b['logs'])!=list or not 1<=len(b['logs'])<=500:
            return False
        for e in b['logs']:
            if len(e)!=12 or not UUID.fullmatch(e['log_id']):
                return False
            timestamp(e['timestamp'])
            if e['source_type'] not in ('http','ssh','db') or e['event_type'] not in ('normal','ddos','brute_force','sqli','secret_leak'):
                return False
            if type(e['status'])!=int or not 0<=e['status']<=599:
                return False
            for k,(lo,hi) in FIELDS.items():
                if type(e[k])!=str or not lo<=len(e[k])<=hi:
                    return False
        return True
    except (KeyError,TypeError,ValueError,OverflowError):
        return False


EVENT_ORDER = tuple(sorted((*FIELDS, 'timestamp','log_id','event_type','source_type','status')))
PERSON_ORDER = tuple(sorted(PERSONAL))


def canonical_event(e):
    """Only after structure: all 12 values are strings except integer status."""
    return to_json({k:e[k] for k in EVENT_ORDER})


def validate(b, bits, fingerprint, now=None, leaves=None):
    mark('dispatch')
    if not structure(b) or markers(b['source_module']) or any(x in b['source_module'] for x in ('\n','\r','://')):
        return 'structure'
    mark('schema')
    ok = hk.pow_ok(b['pow_challenge'], b['payload_hash'], b['pow_nonce'], bits)
    mark('pow')
    if not ok:
        return 'pow'
    # Reuse exactly the canonical event bytes authenticated by the signature.
    encoded = [canonical_event(e) for e in b['logs']]
    data = b'[' + b','.join(encoded) + b']'
    mark('canonical')
    if hk.sha256_hex(data)!=b['payload_hash']:
        return 'hash'
    mark('hash')
    try:
        if hk.key_fingerprint(b['public_key'])!=fingerprint:
            return 'key'
        key = hk.load_public_key(b['public_key'])
    except Exception:
        return 'key'
    mark('fingerprint')
    try:
        key.verify(base64.b64decode(b['signature'],validate=True),data,ec.ECDSA(hashes.SHA256()))
    except Exception:
        return 'signature'
    mark('signature')
    if abs(((now or datetime.now(timezone.utc))-timestamp(b['created_at'])).total_seconds())>=120:
        return 'clock'
    mark('fresh')
    if leaves is not None:
        leaves.extend(sha256(item).digest() for item in encoded)
        mark('leaf_hashes')


@timed('aes')
def seal(key, data, aad):
    nonce = os.urandom(12)
    return nonce + AESGCM(key).encrypt(nonce,data,aad.encode())


def unseal(key, blob, aad):
    return AESGCM(key).decrypt(blob[:12],blob[12:],aad.encode())


def master(settings):
    return sha256(settings.master_key.encode()).digest()


def markers(text):
    lower = text.casefold()
    if not any(prefix in lower for prefix in PREFIXES):
        return []
    return [k for k,p in PATTERNS.items() if p.search(text)]


PREFIXES = ('pass','pwd','http','api','private','client','sk_','cookie','session','bearer','token','jwt','eyj')


class BatchCache:
    """Only pseudonyms and marker categories. Discarded when accept returns."""
    def __init__(self,secret):
        self.secret = secret
        self.ids = {}
        self.families = {}

    def pseudo(self,value):
        if value not in self.ids:
            self.ids[value] = self._hmac(value)
        return self.ids[value]

    @timed('hmac')
    def _hmac(self,value):
        return hk.pseudonym(self.secret,value)

    def scan(self,value):
        if len(value)>256:
            return self._scan(value)
        if value not in self.families:
            self.families[value] = self._scan(value)
        return self.families[value]

    @timed('mask')
    def _scan(self,value):
        return markers(value)


def clean(e, subject, key, batch, hmac_key, cache=None):
    cache = cache or BatchCache(hmac_key)
    safe = {k:e[k] for k in ('log_id','timestamp','source_type','event_type','status')}
    matches = {k:cache.scan(e[k]) for k in FIELDS}
    kinds = sorted({kind for items in matches.values() for kind in items})
    safe['content'] = ' '.join('[SECRET:'+k+']' for k in kinds) or '[MASKED]'
    safe['action'] = e['action'].split(' ',1)[0] if e['action'].split(' ',1)[0] in (
        'GET','POST','DELETE','PUT','PATCH','SELECT','UPDATE','INSERT','LOGIN','SSH','read_profile','update_record','list_items','login_failed','debug_output') else '[MASKED]'
    safe['source_node'] = cache.pseudo(e['source_node'])
    safe['subject_pseudo'] = subject
    for k in PERSONAL[1:]:
        safe[k+'_pseudo'] = cache.pseudo(e[k])
    if key:
        personal = {k:e[k] for k in PERSON_ORDER if not matches[k]}
        safe['sealed'] = seal(key,to_json(personal),batch+':'+e['log_id']).hex()
    return safe,kinds



