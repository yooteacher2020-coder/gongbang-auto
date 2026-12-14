# 쿠팡 파트너스 API 도우미. 키는 샌드박스 키 파일에서만 읽습니다(값을 이 파일에 적지 마세요).
import hmac,hashlib,time,json,sys,urllib.request
A=open('/home/user/.keys/cp_access').read().strip();S=open('/home/user/.keys/cp_secret').read().strip()
H='https://api-gateway.coupang.com'
def call(method,path,query='',body=None):
    dt=time.strftime('%y%m%dT%H%M%SZ',time.gmtime())
    sig=hmac.new(S.encode(),(dt+method+path+query).encode(),hashlib.sha256).hexdigest()
    auth=f"CEA algorithm=HmacSHA256, access-key={A}, signed-date={dt}, signature={sig}"
    url=H+path+('?'+query if query else '')
    req=urllib.request.Request(url,method=method,data=json.dumps(body).encode() if body else None,headers={'Authorization':auth,'Content-Type':'application/json;charset=UTF-8'})
    return json.load(urllib.request.urlopen(req,timeout=30))
def deeplink(url):
    return call('POST','/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink',body={'coupangUrls':[url]})
def search(kw,limit=10):
    import urllib.parse
    return call('GET','/v2/providers/affiliate_open_api/apis/openapi/v1/products/search','keyword='+urllib.parse.quote(kw)+f'&limit={limit}')
