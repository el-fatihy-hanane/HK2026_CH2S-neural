"""Run in the API container, no credentials or payload on external sockets."""
import socket,json,urllib.request,errno
health=json.load(urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=6))
print(health)
assert health['status']=='healthy'
for family,ip in [(socket.AF_INET,'1.1.1.1'),(socket.AF_INET6,'2606:4700:4700::1111')]:
    try:
        with socket.socket(family,socket.SOCK_STREAM) as s:
            s.settimeout(2)
            code=s.connect_ex((ip,443))
    except OSError as exc:
        code=exc.errno
    print(family.name,errno.errorcode.get(code,code))
    assert code in (errno.ENETUNREACH,errno.EHOSTUNREACH,errno.EAFNOSUPPORT,errno.EADDRNOTAVAIL)
routes=open('/proc/net/route').readlines()[1:]
assert not any(line.split()[1]=='00000000' for line in routes)
print('No default IPv4 route. Internal health OK. External IPv4 and IPv6 unavailable.')
