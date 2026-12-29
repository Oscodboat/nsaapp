import streamlit as st, pandas as pd, os, hashlib, secrets, string, base64, io, re, time
from datetime import date, timedelta, datetime
st.set_page_config(page_title="Nsa App",page_icon="🔧",layout="wide")
ARTISANS="artisans.csv";JOBS="jobs.csv";PAYMENTS="payments.csv";WORKS="works.csv";AUDIT="audit.csv";REVIEWS="reviews.csv";PRICES="prices.csv";CHATS="chats.csv"
TOWNS=["Accra","Tema","Madina","Osu","Spintex","Kasoa","Kumasi","Takoradi","Tamale","Cape Coast","Ho","Koforidua","Sunyani","Bolgatanga","Wa","Techiman","Obuasi","Tarkwa","Ashaiman","Nungua","Dansoman","Achimota","Legon","Adenta","Other"]
TRADES=["Plumber","Electrician","Carpenter","Mason","Painter","Mechanic","Welder","Tiler","AC Repair","Fridge Repair","Barber","Hairdresser","Tailor","Caterer","Cleaner","Other"]
def load(f,cols):
    if os.path.exists(f):
        df=pd.read_csv(f,dtype=str).fillna("")
        for c in cols:
            if c not in df.columns: df[c]=""
        return df[cols]
    return pd.DataFrame(columns=cols)
def clean(x):
    x=str(x).strip()[:1000];x=x.replace("<","").replace(">","")
    if x[:1] in ("=","+","-","@"): x="'"+x
    return x
def save(df,f):
    df=df.copy()
    for c in df.columns: df[c]=df[c].apply(lambda x: x if str(x).startswith("data:image") else clean(x))
    df.to_csv(f,index=False)
def norm_phone(ph):
    ph=re.sub(r"[\s-]", "",str(ph).strip())
    return "0"+ph[3:] if ph.startswith("233") and len(ph)==12 else ph
def valid_phone(ph):
    ph=re.sub(r"[\s-]", "",str(ph).strip());return bool(re.fullmatch(r"0\d{9}|233\d{9}",ph))
def hp(p,phone): return hashlib.sha256((phone.strip()+"|"+p).encode()).hexdigest()
def strong(p): return len(p)>=8 and any(c.isupper() for c in p) and any(c.islower() for c in p) and any(c.isdigit() for c in p)
def audit(a,act,d):
    df=load(AUDIT,["datetime","artisan_name","action","details"]);df=pd.concat([df,pd.DataFrame([{"datetime":str(datetime.now()),"artisan_name":a,"action":act,"details":d}])],ignore_index=True);save(df,AUDIT)
def img_data(uploaded,size=500):
    if uploaded.size>5*1024*1024: raise ValueError("Picture too big, max 5MB")
    from PIL import Image
    im=Image.open(uploaded).convert("RGB");w,h=im.size;side=min(w,h);im=im.crop(((w-side)//2,(h-side)//2,(w+side)//2,(h+side)//2));im=im.resize((size,size))
    buf=io.BytesIO();im.save(buf,format="JPEG",quality=70);return "data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
def star_text(avg): 
    n=int(round(avg));return "⭐"*n+"☆"*(5-n)+f" {avg:.1f}/5"
ART_COLS=["artisan_name","trade","location","town","phone","password","recovery_code","experience","price_note","address","profile_picture","verified","expiry_date"]
REV_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","stars","review"]
PRICE_COLS=["artisan_name","artisan_phone","service","price"]
CHAT_COLS=["datetime","artisan_name","artisan_phone","customer_name","customer_phone","sender","message"]
artisans=load(ARTISANS,ART_COLS)
jobs=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
payments=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"])
reviews=load(REVIEWS,REV_COLS);prices=load(PRICES,PRICE_COLS);chats=load(CHATS,CHAT_COLS)
works=load(WORKS,["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","price_note","address"])
st.title("🔧 NSA APP");st.subheader("Artisans for Ghana");st.write("Find trusted artisan near you. Adwuma pa, nsa pa.");st.warning("Safety: Use Verified ✅ artisans. Do not pay full money before work. Never send MoMo PIN or password to anybody.");st.divider()
if "admin_logged" not in st.session_state: st.session_state.admin_logged=False
if "tries" not in st.session_state: st.session_state.tries=0
if "lock_until" not in st.session_state: st.session_state.lock_until=0
if "admin_tries" not in st.session_state: st.session_state.admin_tries=0
if st.query_params.get("admin")=="1":
    st.header("🔐 Nsa Admin Panel")
    if not st.session_state.admin_logged:
        ap=st.text_input("Enter Admin Password",type="password",key="admin_pass")
        if st.button("Login",key="admin_btn"):
            admin_pw=st.secrets.get("ADMIN_PASSWORD","nsa2026") if hasattr(st,"secrets") else "nsa2026"
            if st.session_state.admin_tries>=5: st.error("Admin locked. Wait and refresh later.")
            elif ap==admin_pw: st.session_state.admin_logged=True;st.session_state.admin_tries=0;audit("ADMIN","Admin Login","");st.rerun()
            else: st.session_state.admin_tries+=1;audit("ADMIN","Failed Admin Login",str(st.session_state.admin_tries));st.error("Wrong password")
    else:
        st.success("Welcome Admin");st.warning("Security: set ADMIN_PASSWORD in Streamlit Secrets. Do not share admin link/password.")
        if st.button("Logout",key="admin_out"): st.session_state.admin_logged=False;st.rerun()
        st.dataframe(artisans.drop(columns=["password","recovery_code","profile_picture"],errors="ignore"),use_container_width=True)
        if not artisans.empty:
            sel=st.selectbox("Select Artisan",(artisans["artisan_name"]+" - "+artisans["phone"]).tolist(),key="admin_sel");ph=sel.split(" - ")[-1]
            c1,c2=st.columns(2)
            if c1.button("Verify Artisan ✅",key="admin_verify"):
                artisans.loc[artisans["phone"]==ph,"verified"]="Yes";save(artisans,ARTISANS);st.success("Verified")
            if c2.button("Activate 30 Days",key="admin_act"):
                ex=str(date.today()+timedelta(days=30));artisans.loc[artisans["phone"]==ph,"expiry_date"]=ex;save(artisans,ARTISANS);st.success(f"Activated until {ex}")
            npw=st.text_input("New Artisan Password",type="password",key="admin_new")
            if st.button("Reset Password",key="admin_reset"):
                if not strong(npw): st.error("Use 8+ letters and numbers, e.g. Nsa2026A")
                else: artisans.loc[artisans["phone"]==ph,"password"]=hp(npw,ph);save(artisans,ARTISANS);st.success("Password reset")
        for label,df,fn in [("Artisans",artisans,"artisans.csv"),("Jobs",jobs,"jobs.csv"),("Payments",payments,"payments.csv"),("Works",works,"works.csv"),("Reviews",reviews,"reviews.csv"),("Prices",prices,"prices.csv"),("Chats",chats,"chats.csv")]:
            if not df.empty: st.download_button(f"Download {label} Backup",df.to_csv(index=False).encode(),fn,"text/csv",key=f"bk_{label}")
    st.stop()
if "logged_phone" not in st.session_state: st.session_state.logged_phone=""
if st.session_state.logged_phone=="":
    tab1,tab_show,tab_chat,tab2,tab3=st.tabs(["Find Artisan","Showcase Work","Chat Artisan","Artisan Login","Register as Artisan"])
    with tab1:
        st.header("Find Artisan Near You")
        trade=st.selectbox("Trade",["All"]+TRADES,key="find_trade");town=st.selectbox("Town / Area",["All Towns"]+TOWNS,key="find_town");loc=st.text_input("Search Area / Address e.g. Osu, near Melcom",key="find_loc")
        fresh=load(ARTISANS,ART_COLS)
        result=fresh.copy()
        if trade!="All": result=result[result["trade"]==trade]
        if town!="All Towns": result=result[(result["town"]==town)|(result["location"].str.lower().str.contains(town.lower(),na=False))|(result["address"].str.lower().str.contains(town.lower(),na=False))]
        if loc!="": result=result[(result["location"].str.lower().str.contains(loc.lower(),na=False))|(result["address"].str.lower().str.contains(loc.lower(),na=False))]
        if result.empty: st.warning("No artisan found. Try All trades or another location.")
        else:
            for i,r in result.iterrows():
                badge="✅ Verified" if r["verified"]=="Yes" else "⏳ Not yet verified"
                st.subheader(f"{r['artisan_name']} - {r['trade']} {badge}")
                if str(r.get("profile_picture","")).startswith("data:image"):
                    try: st.image(r["profile_picture"],width=180)
                    except: pass
                rr=load(REVIEWS,REV_COLS);rr=rr[rr["artisan_phone"]==r["phone"]]
                if rr.empty: st.write("⭐ No rating yet")
                else:
                    avg=pd.to_numeric(rr["stars"],errors="coerce").mean();st.write(f"{star_text(avg)} ({len(rr)} reviews)")
                    for _,rv in rr.tail(3).iloc[::-1].iterrows(): st.write(f"{'⭐'*int(float(rv['stars']))} {rv['customer_name']}: {rv['review']}")
                pp=load(PRICES,PRICE_COLS);pp=pp[pp["artisan_phone"]==r["phone"]]
                if not pp.empty:
                    st.write("**Price List:**")
                    for _,pr in pp.iterrows(): st.write(f"- {pr['service']}: GH₵ {pr['price']}")
                st.write(f"📞 **Phone: {r['phone']}**")
                st.write(f"📍 **Address: {r['address'] if r['address']!='' else r['location']}**")
                st.write(f"Town: {r.get('town','')} | Location: {r['location']} | Experience: {r['experience']} | Price: {r['price_note']}")
                ph=str(r["phone"]).strip();pi="233"+ph[1:] if ph.startswith("0") else ph
                st.info(f"💬 To chat {r['artisan_name']}: click Chat Artisan tab above, select {r['artisan_name']}, type your name, phone and message, click START CHAT")
                st.markdown(f"[📞 Call {r['phone']}](tel:{ph})  |  [💬 WhatsApp Artisan](https://wa.me/{pi}?text=Hello%20{r['artisan_name'].replace(' ','%20')}%2C%20I%20need%20{str(r['trade']).replace(' ','%20')}%20work.%20I%20saw%20you%20on%20NSA%20App.)")
                st.divider()
            st.subheader("Book Job")
            labels=(result["artisan_name"]+" - "+result["trade"]+" - "+result["phone"]).tolist();sel=st.selectbox("Select Artisan",labels,key="book_sel");arow=result.iloc[labels.index(sel)]
            cust=st.text_input("Your Name",key="book_cust");cphone=norm_phone(st.text_input("Your Phone",key="book_phone"));cloc=st.text_input("Job Location",key="book_loc");desc=st.text_input("Job Description e.g. Fix leaking pipe",key="book_desc")
            if st.button("Send Job Request",key="book_btn"):
                if cust=="" or desc=="": st.error("Fill name and job description")
                elif not valid_phone(cphone): st.error("Phone must be Ghana number e.g. 0246963816")
                else:
                    allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
                    allj=pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":arow["artisan_name"],"artisan_phone":arow["phone"],"customer_name":cust,"customer_phone":cphone,"location":cloc,"job_description":desc,"amount":"","status":"New Request"}])],ignore_index=True);save(allj,JOBS);audit(arow["artisan_name"],"Job Request",cust+" "+desc);st.success(f"Job request sent to {arow['artisan_name']}. He will call you.")
            st.divider();st.subheader("⭐ Rate Artisan / Write Review")
            rsel=st.selectbox("Select Artisan to Rate",labels,key="rate_sel");rrow=result.iloc[labels.index(rsel)]
            rcust=st.text_input("Your Name",key="rate_cust");rphone=norm_phone(st.text_input("Your Phone",key="rate_phone"))
            stars=st.select_slider("Stars",options=[1,2,3,4,5],value=5,key="rate_stars");st.write("⭐"*stars)
            rev=st.text_input("Review e.g. Good work, came on time",key="rate_review")
            if st.button("Send Rating",key="rate_btn"):
                if rcust=="" or rev=="": st.error("Fill your name and review")
                elif not valid_phone(rphone): st.error("Type correct Ghana phone number")
                elif rphone==rrow["phone"]: st.error("Artisan cannot rate himself")
                elif not load(REVIEWS,REV_COLS)[(load(REVIEWS,REV_COLS)["artisan_phone"]==rrow["phone"])&(load(REVIEWS,REV_COLS)["customer_phone"]==rphone)].empty: st.error("This phone already rated this artisan")
                else:
                    allr=load(REVIEWS,REV_COLS);allr=pd.concat([allr,pd.DataFrame([{"date":str(date.today()),"artisan_name":rrow["artisan_name"],"artisan_phone":rrow["phone"],"customer_name":rcust,"customer_phone":rphone,"stars":str(stars),"review":rev}])],ignore_index=True);save(allr,REVIEWS);st.success("Thank you. Rating saved.")
    with tab_show:
        st.header("Showcase Work - Artisans Work Pictures")
        st.write("See real work done by artisans before you call them.")
        s_trade=st.selectbox("Trade",["All"]+TRADES,key="show_trade");s_loc=st.text_input("Location e.g. Accra, Madina",key="show_loc")
        fresh_w=load(WORKS,["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","price_note","address"])
        result_w=fresh_w.copy()
        if s_trade!="All": result_w=result_w[result_w["trade"]==s_trade]
        if s_loc!="": result_w=result_w[result_w["location"].str.lower().str.contains(s_loc.lower(),na=False)]
        if result_w.empty: st.warning("No work showcase yet for this trade/location.")
        else:
            for i,r in result_w.iloc[::-1].iterrows():
                st.subheader(f"{r['work_title']} - {r['trade']}")
                if str(r["image_url"]).startswith("http") or str(r["image_url"]).startswith("data:image"):
                    try: st.image(r["image_url"],width=450)
                    except: st.write(r["image_url"])
                st.write(r["work_description"])
                st.write(f"Artisan: **{r['artisan_name']}** | Price: {r['price_note']} | Date: {r['date']}")
                st.write(f"📞 **Phone: {r['artisan_phone']}**")
                st.write(f"📍 **Address: {r['address'] if 'address' in r and r['address']!='' else r['location']}**")
                ph=str(r["artisan_phone"]).strip();pi="233"+ph[1:] if ph.startswith("0") else ph
                st.markdown(f"[📞 Call {r['artisan_phone']}](tel:{ph})  |  [💬 WhatsApp Artisan](https://wa.me/{pi}?text=Hello%20{r['artisan_name'].replace(' ','%20')}%2C%20I%20saw%20your%20work%20{r['work_title'].replace(' ','%20')}%20on%20NSA%20App.%20I%20need%20similar%20work.)")
                st.divider()
    with tab_chat:
        st.header("💬 Chat Artisan Inside App")
        st.success("HOW TO START CHAT: Step 1 Select artisan. Step 2 Type your name and phone. Step 3 Type message. Step 4 Click START CHAT button below.")
        all_art=load(ARTISANS,ART_COLS)
        if all_art.empty: st.warning("No artisan registered yet.")
        else:
            clabels=(all_art["artisan_name"]+" - "+all_art["trade"]+" - "+all_art["phone"]).tolist();st.subheader("Step 1: Select Artisan You Want to Chat");csel=st.selectbox("Select Artisan",clabels,key="chat_sel");crow=all_art.iloc[clabels.index(csel)]
            st.subheader("Step 2: Type Your Name and Phone");ccust=st.text_input("Your Name",key="chat_cust");ccphone=norm_phone(st.text_input("Your Phone Number",key="chat_phone"))
            if ccphone!="":
                hist=load(CHATS,CHAT_COLS);hist=hist[(hist["artisan_phone"]==crow["phone"])&(hist["customer_phone"]==ccphone)]
                st.subheader("Your Chat")
                if hist.empty: st.write("No message yet. Send first message below.")
                else:
                    for _,m in hist.iterrows(): st.write(f"**{m['sender']}:** {m['message']}  ({m['datetime']})")
            st.subheader("Step 3: Type Your Message");cmsg=st.text_input("Type Message e.g. Hello, how much to fix my pipe?",key="chat_msg")
            if st.button("▶ START CHAT / SEND MESSAGE",key="chat_btn",type="primary"):
                if ccust=="" or cmsg=="": st.error("Fill name and message")
                elif not valid_phone(ccphone): st.error("Phone must be Ghana number e.g. 0246963816")
                elif "http" in cmsg.lower() or "www." in cmsg.lower(): st.error("Links not allowed in chat for safety")
                elif len(load(CHATS,CHAT_COLS)[load(CHATS,CHAT_COLS)["customer_phone"]==ccphone])>=50: st.error("Chat limit reached. Call artisan.")
                else:
                    allc=load(CHATS,CHAT_COLS);allc=pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":crow["artisan_name"],"artisan_phone":crow["phone"],"customer_name":ccust,"customer_phone":ccphone,"sender":ccust,"message":cmsg}])],ignore_index=True);save(allc,CHATS);st.success("Chat started. Message sent to artisan. Come back to this Chat Artisan tab, select same artisan and type same phone number to see reply.");st.rerun()
    with tab2:
        st.header("Artisan Login");lp=norm_phone(st.text_input("Artisan Phone Number",key="login_phone"));lw=st.text_input("Password",type="password",key="login_pass")
        if st.button("Login",key="login_btn"):
            if time.time()<st.session_state.lock_until: st.error("Login locked 10 minutes after 5 wrong tries. Use Forgot Password or WhatsApp +233246963816")
            else:
                m=artisans[(artisans["phone"]==lp)&(artisans["password"]==hp(lw,lp))]
                if m.empty:
                    st.session_state.tries+=1;audit(lp,"Failed Login",str(st.session_state.tries))
                    if st.session_state.tries>=5: st.session_state.lock_until=time.time()+600;st.session_state.tries=0
                    st.error("Wrong phone or password")
                else: st.session_state.tries=0;st.session_state.logged_phone=lp;st.session_state.login_time=time.time();audit(m.iloc[0]["artisan_name"],"Login",lp);st.rerun()
        st.divider();st.subheader("Forgot Password?")
        fp=norm_phone(st.text_input("Artisan Phone Number",key="forgot_phone"));rc=st.text_input("Recovery Code",key="forgot_code");npw=st.text_input("New Password (8+ big letter, small letter, number)",type="password",key="forgot_new");cpw=st.text_input("Confirm New Password",type="password",key="forgot_confirm")
        if st.button("Reset My Password",key="forgot_btn"):
            m=artisans[(artisans["phone"]==fp)&(artisans["recovery_code"]==hp(rc.strip().upper(),fp))]
            if m.empty: st.error("Wrong phone or recovery code. WhatsApp admin +233246963816")
            elif not strong(npw): st.error("Too weak. Example Nsa2026A")
            elif npw!=cpw: st.error("Passwords do not match")
            else: artisans.loc[artisans["phone"]==fp,"password"]=hp(npw,fp);save(artisans,ARTISANS);st.success("Password reset. Login above.")
    with tab3:
        st.header("Register as Artisan");an=st.text_input("Full Name",key="reg_name");tr=st.selectbox("Trade",TRADES,key="reg_trade");town2=st.selectbox("Town / Area",TOWNS,key="reg_town");loc2=st.text_input("Location e.g. Madina, Accra",key="reg_loc");ph2=norm_phone(st.text_input("Phone Number",key="reg_phone"))
        addr=st.text_input("Shop Address e.g. Madina Market, near Melcom, Accra",key="reg_address");exp=st.text_input("Experience e.g. 5 years",key="reg_exp");price=st.text_input("Price Note e.g. From GH₵ 100",key="reg_price")
        prof_up=st.file_uploader("Upload Profile Picture",type=["jpg","jpeg","png"],key="reg_profile");prof_img="";
        if prof_up is not None:
            try: prof_img=img_data(prof_up,500);st.image(prof_img,width=180)
            except: st.error("Profile picture not opening")
        pw=st.text_input("Create Password (8+ letters and numbers, e.g. Nsa2026A)",type="password",key="reg_pass");cp=st.text_input("Confirm Password",type="password",key="reg_confirm")
        if st.button("Register - Start 3 Days Free Trial",key="reg_btn"):
            if "" in [an,loc2,ph2,pw,addr]: st.error("Fill name, location, address, phone and password")
            elif not strong(pw): st.error("Too weak. Example Nsa2026A")
            elif pw!=cp: st.error("Passwords do not match")
            elif not valid_phone(ph2): st.error("Phone must be Ghana number e.g. 0246963816")
            elif ph2 in artisans["phone"].tolist(): st.error("Phone already registered")
            else:
                ex=str(date.today()+timedelta(days=3));rec="".join(secrets.choice(string.ascii_uppercase+string.digits) for _ in range(8))
                artisans=pd.concat([artisans,pd.DataFrame([{"artisan_name":an,"trade":tr,"location":loc2,"town":town2,"phone":ph2,"password":hp(pw,ph2),"recovery_code":hp(rec,ph2),"experience":exp,"price_note":price,"address":addr,"profile_picture":prof_img,"verified":"No","expiry_date":ex}])],ignore_index=True);save(artisans,ARTISANS);audit(an,"Register",ph2)
                st.success(f"Registered. Trial ends {ex}. Go to Artisan Login.");st.warning(f"Write Recovery Code now: {rec}");st.info("For Verified ✅ badge, WhatsApp admin +233246963816 with Ghana Card and work pictures.")
    st.sidebar.info("Artisan Trial: 3 Days\nAfter trial: GH₵50 / month\nPay MoMo: 024 696 3816\nWhatsApp: +233246963816");st.stop()
if time.time()-st.session_state.get("login_time",time.time())>1800:
    st.session_state.logged_phone="";st.warning("Session expired after 30 minutes. Login again.");st.rerun()
me=artisans[artisans["phone"]==st.session_state.logged_phone].iloc[0];my=me["artisan_name"]
st.sidebar.success(f"{my} - {me['trade']}");st.sidebar.write(f"📞 {st.session_state.logged_phone}");st.sidebar.write(f"📍 {me['address'] if 'address' in me and me['address']!='' else me['location']}");st.sidebar.write(f"Verified: {me['verified']}");st.sidebar.write(f"Expiry: {me['expiry_date']}")
if st.sidebar.button("Logout",key="out_btn"): st.session_state.logged_phone="";st.rerun()
try:
    if date.today()>pd.to_datetime(me["expiry_date"]).date(): st.error("Expired. Pay GH₵50 to MoMo 024 696 3816, WhatsApp +233246963816");st.stop()
except SystemExit: raise
except: pass
menu=st.sidebar.selectbox("Menu",["Home / Dashboard","My Job Requests","Record Job Done","Record Payment","Add My Work Showcase","My Profile Picture","My Price List","Chat Messages","My Payments","Download Reports","Change Password"],key="menu")
st.sidebar.info("Pay MoMo: 024 696 3816\nWhatsApp: +233246963816")
fresh_jobs=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"]);my_jobs=fresh_jobs[fresh_jobs["artisan_phone"]==st.session_state.logged_phone]
fresh_pay=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"]);my_pay=fresh_pay[fresh_pay["artisan_name"]==my]
if menu=="Home / Dashboard":
    st.header(f"Dashboard - {my}")
    total=pd.to_numeric(my_pay["amount"],errors="coerce").sum() if not my_pay.empty else 0
    c1,c2,c3=st.columns(3);c1.metric("Job Requests",len(my_jobs));c2.metric("Jobs Done",len(my_jobs[my_jobs["status"]=="Done"]));c3.metric("Total Earned GH₵",f"{total:,.2f}")
    st.subheader("Recent Job Requests")
    if not my_jobs.empty: st.dataframe(my_jobs.tail(10),use_container_width=True)
    else: st.write("No job request yet.")
elif menu=="My Job Requests":
    st.header("My Job Requests")
    if my_jobs.empty: st.write("No job request yet. Customers will find you on Find Artisan page.")
    else:
        st.dataframe(my_jobs,use_container_width=True)
        labels=(my_jobs["customer_name"]+" - "+my_jobs["job_description"]+" - "+my_jobs["status"]).tolist();sel=st.selectbox("Select Job",labels,key="job_sel");idx=my_jobs.index[labels.index(sel)]
        status=st.selectbox("Change Status",["Accepted","In Progress","Done","Cancelled"],key="job_status");amt=st.number_input("Job Amount GH₵",min_value=0.0,step=1.0,key="job_amt")
        if st.button("Update Job",key="job_btn"):
            allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
            allj.loc[idx,"status"]=status;allj.loc[idx,"amount"]=str(amt);save(allj,JOBS);audit(my,"Update Job",sel+" "+status);st.success("Job updated")
        st.subheader("Call / WhatsApp Customer")
        for i,r in my_jobs.iterrows():
            ph=str(r["customer_phone"]).strip();pi="233"+ph[1:] if ph.startswith("0") else ph
            st.markdown(f"[{r['customer_name']} - {r['customer_phone']} - WhatsApp](https://wa.me/{pi})")
elif menu=="Record Job Done":
    st.header("Record Job Done");cust=st.text_input("Customer Name",key="done_cust");cphone=st.text_input("Customer Phone",key="done_phone");loc3=st.text_input("Job Location",key="done_loc");desc=st.text_input("Job Done e.g. Fixed pipe",key="done_desc");amt=st.number_input("Amount Charged GH₵",min_value=0.0,step=1.0,key="done_amt")
    if st.button("Save Job Done",key="done_btn"):
        if cust=="" or desc=="": st.error("Fill customer name and job done")
        else:
            allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
            allj=pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":cust,"customer_phone":cphone,"location":loc3,"job_description":desc,"amount":str(amt),"status":"Done"}])],ignore_index=True);save(allj,JOBS);audit(my,"Job Done",cust+" "+desc);st.success("Job done saved")
elif menu=="Record Payment":
    st.header("Record Payment");cust=st.text_input("Customer Name",key="pay_cust");amt=st.number_input("Amount Paid GH₵",min_value=1.0,step=1.0,key="pay_amt")
    method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="pay_method");chq=st.text_input("Cheque Number",key="pay_cheque") if method=="Cheque" else "";txn=st.text_input("MoMo Transaction ID",key="pay_txn") if method=="MoMo" else ""
    if st.button("Save Payment",key="pay_btn"):
        if cust=="": st.error("Type customer name")
        elif method=="Cheque" and chq=="": st.error("Type cheque number")
        elif method=="MoMo" and txn=="": st.error("Type MoMo transaction ID")
        else:
            allp=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"])
            allp=pd.concat([allp,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"customer_name":cust,"amount":str(amt),"payment_method":method,"cheque_number":chq,"transaction_id":txn}])],ignore_index=True);save(allp,PAYMENTS);audit(my,"Payment",f"{cust} GH₵ {amt} {method} {chq} {txn}");st.success("Payment saved")
elif menu=="Add My Work Showcase":
    st.header("Add My Work Showcase")
    st.write("Show customers pictures of work you have done. Upload picture from your phone or computer gallery.")
    wtitle=st.text_input("Work Title e.g. Kitchen Cabinet Done at Madina",key="work_title")
    wdesc=st.text_input("Work Description e.g. Built kitchen cabinet in 3 days, quality wood",key="work_desc")
    uploaded=st.file_uploader("Upload Work Picture (max 5MB)",type=["jpg","jpeg","png"],key="work_upload")
    wimg=""
    if uploaded is not None:
        try:
            if uploaded.size>5*1024*1024: raise ValueError("big")
            from PIL import Image
            im=Image.open(uploaded).convert("RGB")
            w,h=im.size;side=min(w,h);im=im.crop(((w-side)//2,(h-side)//2,(w+side)//2,(h+side)//2));im=im.resize((800,800))
            buf=io.BytesIO();im.save(buf,format="JPEG",quality=70)
            wimg="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
            st.image(wimg,width=450);st.success("Picture ready. Click Save My Work below.")
        except Exception as e:
            st.error("Picture not opening. Try another jpg or png picture.")
    wprice=st.text_input("Price Note e.g. GH₵ 2,500",key="work_price")
    if st.button("Save My Work",key="work_btn"):
        if wtitle=="" or wdesc=="": st.error("Fill work title and description")
        else:
            allw=load(WORKS,["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","price_note","address"])
            allw=pd.concat([allw,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"trade":me["trade"],"location":me["location"],"work_title":wtitle,"work_description":wdesc,"image_url":wimg,"price_note":wprice,"address":me["address"] if "address" in me else me["location"]}])],ignore_index=True);save(allw,WORKS);audit(my,"Add Showcase",wtitle);st.success("Work showcase saved. Customers can see it on Showcase Work page.")
    fresh_w=load(WORKS,["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","price_note","address"]);my_w=fresh_w[fresh_w["artisan_phone"]==st.session_state.logged_phone]
    st.subheader("My Showcase")
    if my_w.empty: st.write("No showcase yet.")
    else:
        for i,r in my_w.iloc[::-1].iterrows():
            st.write(f"**{r['work_title']}** - {r['date']}")
            if str(r["image_url"]).startswith("http") or str(r["image_url"]).startswith("data:image"):
                try: st.image(r["image_url"],width=450)
                except: pass
            st.write(r["work_description"]);st.divider()
elif menu=="My Profile Picture":
    st.header("My Profile Picture")
    if str(me.get("profile_picture","")).startswith("data:image"): st.image(me["profile_picture"],width=220)
    else: st.write("No profile picture yet.")
    up=st.file_uploader("Upload Profile Picture",type=["jpg","jpeg","png"],key="profile_upload");new_img=""
    if up is not None:
        try: new_img=img_data(up,500);st.image(new_img,width=220)
        except: st.error("Picture not opening")
    if st.button("Save Profile Picture",key="profile_btn"):
        if new_img=="": st.error("Upload picture first")
        else:
            all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==st.session_state.logged_phone,"profile_picture"]=new_img;save(all_a,ARTISANS);st.success("Profile picture saved. Customers see it on Find Artisan.");st.rerun()
elif menu=="My Price List":
    st.header("My Price List");st.write("Customers see this price list under your name.")
    service=st.text_input("Service e.g. Fix leaking pipe",key="price_service");pamt=st.number_input("Price GH₵",min_value=1.0,step=1.0,key="price_amt")
    if st.button("Add Price",key="price_btn"):
        if service=="": st.error("Type service")
        else:
            allp=load(PRICES,PRICE_COLS);allp=pd.concat([allp,pd.DataFrame([{"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"service":service,"price":str(pamt)}])],ignore_index=True);save(allp,PRICES);st.success("Price added");st.rerun()
    mine=load(PRICES,PRICE_COLS);mine=mine[mine["artisan_phone"]==st.session_state.logged_phone]
    if mine.empty: st.write("No price list yet.")
    else:
        for _,r in mine.iterrows(): st.write(f"- **{r['service']}**: GH₵ {r['price']}")
elif menu=="Chat Messages":
    st.header("💬 Chat Messages From Customers");st.info("Customer starts chat from Chat Artisan tab. Select customer below, read message, type reply, click Send Reply.")
    allc=load(CHATS,CHAT_COLS);mine=allc[allc["artisan_phone"]==st.session_state.logged_phone]
    st.subheader("Reply / Start Chat With Customer")
    st.write("If customer has not sent message, type customer name and phone here and send first message. Customer will see it in Chat Artisan tab when he types same phone number.")
    mname=st.text_input("Customer Name",key="manual_chat_name");mphone=norm_phone(st.text_input("Customer Phone",key="manual_chat_phone"));mmsg=st.text_input("Type Reply / Message",key="manual_chat_msg")
    if st.button("▶ SEND REPLY TO CUSTOMER",key="manual_chat_btn",type="primary"):
        if mname=="" or mmsg=="": st.error("Fill customer name and message")
        elif not valid_phone(mphone): st.error("Phone must be Ghana number e.g. 0246963816")
        else:
            allc=pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":mname,"customer_phone":mphone,"sender":my,"message":mmsg}])],ignore_index=True);save(allc,CHATS);st.success("Reply sent. Customer sees it in Chat Artisan tab with same phone number.");st.rerun()
    st.divider()
    if mine.empty: st.write("No chat message yet from customers.")
    else:
        custs=mine[["customer_name","customer_phone"]].drop_duplicates()
        labels=(custs["customer_name"]+" - "+custs["customer_phone"]).tolist();sel=st.selectbox("Select Customer",labels,key="achat_sel");cphone=sel.split(" - ")[-1];cname=sel.rsplit(" - ",1)[0]
        hist=mine[mine["customer_phone"]==cphone]
        for _,m in hist.iterrows(): st.write(f"**{m['sender']}:** {m['message']} ({m['datetime']})")
        reply=st.text_input("Type Reply",key="achat_reply")
        if st.button("Send Reply",key="achat_btn"):
            if reply=="": st.error("Type reply")
            else:
                allc=pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":cname,"customer_phone":cphone,"sender":my,"message":reply}])],ignore_index=True);save(allc,CHATS);st.success("Reply sent");st.rerun()
elif menu=="My Payments":
    st.header("My Payments")
    if my_pay.empty: st.write("No payment yet.")
    else: st.metric("Total Earned GH₵",f"{pd.to_numeric(my_pay['amount'],errors='coerce').sum():,.2f}");st.dataframe(my_pay,use_container_width=True)
elif menu=="Download Reports":
    st.header("Download Reports")
    if not my_jobs.empty: st.download_button("Download My Jobs",my_jobs.to_csv(index=False).encode(),"nsa_jobs.csv","text/csv",key="dl_jobs")
    if not my_pay.empty: st.download_button("Download My Payments",my_pay.to_csv(index=False).encode(),"nsa_payments.csv","text/csv",key="dl_pay")
elif menu=="Change Password":
    st.header("Change My Password");old=st.text_input("Old Password",type="password",key="ch_old");new=st.text_input("New Password (8+ big letter, small letter, number)",type="password",key="ch_new");con=st.text_input("Confirm New Password",type="password",key="ch_con")
    if st.button("Change Password",key="ch_btn"):
        ph=st.session_state.logged_phone
        if me["password"]!=hp(old,ph): st.error("Old password wrong")
        elif not strong(new): st.error("Too weak. Example Nsa2026A")
        elif new!=con: st.error("Passwords do not match")
        else: artisans.loc[artisans["phone"]==ph,"password"]=hp(new,ph);save(artisans,ARTISANS);st.success("Password changed")
