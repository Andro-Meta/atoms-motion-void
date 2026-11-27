import re
E_ = [
("AMV12","02:19","were he free."),
("AMV18","18:39","unguent"),
("amv_25","16:54","dunce"),
("amv_3","28:37","talkative"),
("amv_33","18:19","stalls,"),
("amv_34","03:06",None),
("amv_34","45:30","theater"),
("amv_37","37:06","pillow"),
("amv_40","03:05","mattress"),
("amv_40","03:20","blown to bits,"),
("amv_46","11:07","Aimer"),
("amv_47","27:20","clacket"),
("amv_49","27:18","Regiment of fourteen or so old-timers."),
("amv_49","44:57","Sherwin"),
("amv_49","48:58","bills"),
("amv_onefellswoopchapters1through4","26:58","slipped into your luggage"),
("amv_onefellswoopchapters1through4","56:33","assaults"),
("amv_thebellwetherdispatch2","13:54","built a rocket"),
("amv_thebellwetherdispatch2","19:44","furl"),
("amv_thebellwetherdispatch4","19:30","tarp,"),
("amv_whisperpraymakeroomlive","00:24","genuine."),
]
for n,t,r in E_:
    p=f"fixed/{n}.txt"; s=open(p,encoding="utf-8",newline="").read()
    out=[];done=False
    for ln in s.split("\n"):
        if ln.startswith(f"[{t}]") and "[unclear]" in ln:
            if r is None: new=ln.replace("[unclear] flower","ever-in-flower")
            else: new=ln.replace("[unclear]",r,1)
            print(f"{n} {t}: {ln.rstrip()} -> {new.rstrip()}"); ln=new; done=True
        out.append(ln)
    assert done,(n,t)
    open(p,"w",encoding="utf-8",newline="").write("\n".join(out))
# whisper 00:00 two
p="fixed/amv_whisperpraymakeroomlive.txt"; s=open(p,encoding="utf-8",newline="").read()
a="I'm [unclear], [unclear], for men"; assert a in s
s=s.replace(a,"I'm Klondike Pete, I tend the bar, for men"); print("whisper 00:00 filled")
open(p,"w",encoding="utf-8",newline="").write(s)
