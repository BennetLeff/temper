import re,html,sys
for f in sys.argv[1:]:
    s=open(f,errors="replace").read(); s=re.sub(r"<(script|style).*?</\1>","",s,flags=re.S); s=re.sub(r"</(td|th)>"," | ",s); s=re.sub(r"<(/p|/tr|br|/div|/li|/h\d)[^>]*>","\n",s); s=html.unescape(re.sub(r"<[^>]+>","",s)); s=re.sub(r"[ \t]+"," ",s); s=re.sub(r"\n\s*\n+","\n",s); open(re.sub(r"\.html?$","",f)+".txt","w").write(s)
