import os,subprocess,sys,tempfile,time
P=os.path.dirname(os.path.abspath(__file__))+'/'
B='https://web-platform.test:9144/loop'
import urllib.parse as u
open(P+'log','w').close()
# A redirect to a blocked port fails after the first request, so the tab shows an error page for a server that answered.
subprocess.run(['timeout','8',sys.argv[1],'--headless','--ignore-certificate-errors','--pref','network_http_proxy_uri=','--pref','network_https_proxy_uri=','--config-dir',tempfile.mkdtemp(),'https://web-platform.test:9144/loop?status=302&loc=https%3A%2F%2Fweb-platform.test%3A9144%2Fbad%3Fstatus%3D302%26loc%3Dhttps%3A%2F%2Fweb-platform.test%3A6000%2F'],env={**__import__('os').environ,'HOST_FILE':P+'hosts'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
print(open(P+'log').read()[-400:])
