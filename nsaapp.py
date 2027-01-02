# NSA VERSION 2.6
import streamlit as st, pandas as pd, os, hashlib, secrets, string, base64, io, re, time
from datetime import date, timedelta, datetime
st.set_page_config(page_title="Nsa App",page_icon="🔧",layout="wide")
if "privacy" in st.query_params:
    st.title("NSA Privacy Policy");st.write("NSA helps customers find artisans in Ghana. We collect artisan name, trade, phone, address, pictures, price list and records entered to show artisan to customers and operate jobs, chat, quotation and deposits. Customer phone and job details are used to contact artisan. We do not sell personal data. Passwords are stored hashed. Contact DARFOS on WhatsApp +233246963816 to correct or delete data.");st.stop()
ARTISANS="artisans.csv";JOBS="jobs.csv";PAYMENTS="payments.csv";WORKS="works.csv";AUDIT="audit.csv";REVIEWS="reviews.csv";PRICES="prices.csv";CHATS="chats.csv";QUOTES="quotes.csv";FAVS="favorites.csv";DEPOSITS="deposits.csv";REFS="referrals.csv";COMPLAINTS="complaints.csv";FEEDBACK="feedback.csv";PROOF="payment_proofs.csv";BROADCAST="broadcast.csv";BOOKINGS="bookings.csv"
TOWNS=["Accra","Tema","Madina","Osu","Spintex","Kasoa","Kumasi","Takoradi","Tamale","Cape Coast","Ho","Koforidua","Sunyani","Bolgatanga","Wa","Techiman","Obuasi","Tarkwa","Ashaiman","Nungua","Dansoman","Achimota","Legon","Adenta","Other"]
TRADES=["Plumber","Electrician","Carpenter","Mason","Painter","Mechanic","Welder","Tiler","AC Repair","Fridge Repair","Barber","Hairdresser","Tailor","Caterer","Cleaner","Other"]
ART_COLS=["artisan_name","trade","location","town","phone","password","recovery_code","experience","price_note","address","profile_picture","availability","id_picture","verified","expiry_date"]
JOB_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","warranty_days","status"]
PAY_COLS=["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"]
WORK_COLS=["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","before_image","price_note","address"]
REV_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","stars","review"]
PRICE_COLS=["artisan_name","artisan_phone","service","price"]
CHAT_COLS=["datetime","artisan_name","artisan_phone","customer_name","customer_phone","sender","message"]
QUOTE_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","service","amount","warranty_days","status"]
DEP_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","amount","momo_txn","status"]
REF_COLS=["date","inviter_name","inviter_phone","invited_name","invited_phone","invite_type"]
COMP_COLS=["date","artisan_name","artisan_phone","customer_name","customer_phone","complaint","status"]
FAV_COLS=["customer_phone","artisan_name","artisan_phone","trade"]
SUPA=None
try:
    from supabase import create_client
    if "SUPABASE_URL" in st.secrets and "SUPABASE_KEY" in st.secrets: SUPA=create_client(st.secrets["SUPABASE_URL"],st.secrets["SUPABASE_KEY"])
except Exception: SUPA=None
def load(f,cols):
    if SUPA:
        try:
            r=SUPA.table("nsa_data").select("*").eq("name",f).execute().data
            if r and r[0].get("data"):
                df=pd.read_csv(io.StringIO(r[0]["data"]),dtype=str).fillna("")
                for c in cols:
                    if c not in df.columns: df[c]=""
                return df[cols]
            return pd.DataFrame(columns=cols)
        except Exception: pass
    if os.path.exists(f):
        df=pd.read_csv(f,dtype=str).fillna("")
        for c in cols:
            if c not in df.columns: df[c]=""
        return df[cols]
    return pd.DataFrame(columns=cols)
def clean(x):
    x=str(x).strip()[:1000].replace("<","").replace(">","")
    return "'"+x if x[:1] in ("=","+","-","@") else x
def save(df,f):
    df=df.copy()
    for c in df.columns: df[c]=df[c].apply(lambda x:x if str(x).startswith("data:image") else clean(x))
    if SUPA:
        try: SUPA.table("nsa_data").upsert({"name":f,"data":df.to_csv(index=False)}).execute();return
        except Exception as e: st.error(f"Supabase save failed: {e}");return
    df.to_csv(f,index=False)
def hp(p,phone): return hashlib.sha256((phone.strip()+"|"+p).encode()).hexdigest()
def strong(p): return len(p)>=8 and any(c.isupper() for c in p) and any(c.islower() for c in p) and any(c.isdigit() for c in p)
def norm_phone(ph):
    ph=re.sub(r"[\s-]","",str(ph).strip());return "0"+ph[3:] if ph.startswith("233") and len(ph)==12 else ph
def valid_phone(ph): return bool(re.fullmatch(r"0\d{9}|233\d{9}",norm_phone(ph)))
def audit(a,act,d):
    df=load(AUDIT,["datetime","artisan_name","action","details"]);df=pd.concat([df,pd.DataFrame([{"datetime":str(datetime.now()),"artisan_name":a,"action":act,"details":d}])],ignore_index=True);save(df,AUDIT)
def img_data(uploaded,size=500):
    if uploaded.size>5*1024*1024: raise ValueError("big")
    from PIL import Image
    im=Image.open(uploaded).convert("RGB");w,h=im.size;side=min(w,h);im=im.crop(((w-side)//2,(h-side)//2,(w+side)//2,(h+side)//2));im=im.resize((size,size))
    buf=io.BytesIO();im.save(buf,format="JPEG",quality=70);return "data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
def stars_text(avg):
    n=int(round(avg));return "⭐"*n+"☆"*(5-n)+f" {avg:.1f}/5"
def wa_link(phone,name,msg=""):
    ph=norm_phone(phone);pi="233"+ph[1:] if ph.startswith("0") else ph
    return f"[📞 Call {ph}](tel:{ph})  |  [💬 WhatsApp](https://wa.me/{pi}?text={msg})"
artisans=load(ARTISANS,ART_COLS);jobs=load(JOBS,JOB_COLS);payments=load(PAYMENTS,PAY_COLS);works=load(WORKS,WORK_COLS)
st.title("🔧 NSA APP Version 2.6");st.subheader("Artisans for Ghana");st.write("Find trusted artisan near you. Adwuma pa, nsa pa.");st.caption("Developed by Darkwah Boateng")
st.warning("Safety: Use Verified ✅ artisans. Do not pay full money before work. Never send MoMo PIN or password to anybody.");st.divider()
for k,v in [("admin_logged",False),("tries",0),("lock_until",0),("admin_tries",0),("logged_phone","")]:
    if k not in st.session_state: st.session_state[k]=v
if st.session_state.get("admin_logged"):
    st.header("🔐 Nsa Admin Panel")
    if not st.session_state.admin_logged:
        ap=st.text_input("Enter Admin Password",type="password",key="admin_pass")
        if st.button("Login",key="admin_btn"):
            admin_pw=st.secrets.get("ADMIN_PASSWORD","CHANGE_ME_IN_SECRETS_2026@")
            if st.session_state.admin_tries>=5: st.error("Admin locked.")
            elif ap==admin_pw: st.session_state.admin_logged=True;st.session_state.admin_tries=0;audit("ADMIN","Admin Login","");st.rerun()
            else: st.session_state.admin_tries+=1;audit("ADMIN","Failed Admin Login","");st.error("Wrong password")
    else:
        st.success("Welcome Admin");st.caption(f"Supabase connected: {SUPA is not None} | Developed by Darkwah Boateng")
        amenu=st.selectbox("☰ Admin Menu - Choose Option",["Admin Dashboard","All Artisans","Verified Artisans","All Jobs","All Payments","Complaints","Broadcast Message","Messages / Feedback","Payment Proofs","Statistics","Reports / Backup","Supabase Status"],key="admin_menu");st.header(amenu)
        c1,c2,c3,c4=st.columns(4);c1.metric("Artisans",len(artisans));c2.metric("Jobs",len(jobs));c3.metric("Payments",len(payments));c4.metric("Works",len(works))
        st.subheader("Broadcast Message");bmsg=st.text_area("Announcement",key="b_msg")
        if st.button("Send Broadcast",key="b_btn"):
            df=load(BROADCAST,["date","message"]);save(pd.concat([df,pd.DataFrame([{"date":str(date.today()),"message":bmsg}])],ignore_index=True),BROADCAST);st.success("Broadcast sent")
        st.subheader("Delete / Block Artisan")
        if not artisans.empty:
            dsel=st.selectbox("Select Artisan to Delete/Block",(artisans["artisan_name"]+" - "+artisans["phone"]).tolist(),key="admin_del_sel");dph=dsel.split(" - ")[-1]
            if st.button("Block Artisan",key="admin_block"):
                all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==dph,"availability"]="Blocked";save(all_a,ARTISANS);st.success("Artisan blocked")
            if st.button("Delete Artisan",key="admin_delete"):
                all_a=load(ARTISANS,ART_COLS);all_a=all_a[all_a["phone"]!=dph];save(all_a,ARTISANS);st.success("Artisan deleted")
        st.subheader("Messages / Feedback");fdf=load(FEEDBACK,["date","name","category","message"])
        if not fdf.empty: st.dataframe(fdf.tail(100),use_container_width=True)
        st.subheader("Payment Proofs");pdf_=load(PROOF,["date","name","amount","txn","phone"])
        if not pdf_.empty: st.dataframe(pdf_.tail(100),use_container_width=True)
        if st.button("Logout",key="admin_out"): st.session_state.admin_logged=False;st.rerun()
        st.dataframe(artisans.drop(columns=["password","recovery_code","profile_picture","id_picture"],errors="ignore"),use_container_width=True)
        if not artisans.empty:
            sel=st.selectbox("Select Artisan",(artisans["artisan_name"]+" - "+artisans["phone"]).tolist(),key="admin_sel");ph=sel.split(" - ")[-1]
            arow_admin=artisans[artisans["phone"]==ph].iloc[0]
            if str(arow_admin.get("id_picture","")).startswith("data:image"): st.write("Ghana Card / ID (Admin only):");st.image(arow_admin["id_picture"],width=350)
            else: st.warning("No ID picture uploaded")
            comp=load(COMPLAINTS,COMP_COLS)
            if not comp.empty: st.subheader("Complaints");st.dataframe(comp,use_container_width=True)
            c1,c2=st.columns(2)
            if c1.button("Verify Artisan ✅",key="admin_verify"):
                artisans.loc[artisans["phone"]==ph,"verified"]="Yes";save(artisans,ARTISANS);st.success("Verified")
            if c2.button("Activate 30 Days",key="admin_act"):
                ex=str(date.today()+timedelta(days=30));artisans.loc[artisans["phone"]==ph,"expiry_date"]=ex;save(artisans,ARTISANS);st.success(f"Activated until {ex}")
            npw=st.text_input("New Artisan Password",type="password",key="admin_new")
            if st.button("Reset Password",key="admin_reset"):
                if not strong(npw): st.error("Use 8+ big/small letter and number, e.g. Nsa2026A")
                else: artisans.loc[artisans["phone"]==ph,"password"]=hp(npw,ph);save(artisans,ARTISANS);st.success("Password reset")
        for label,df,fn in [("Artisans",artisans,"artisans.csv"),("Jobs",jobs,"jobs.csv"),("Payments",payments,"payments.csv"),("Works",works,"works.csv")]:
            if not df.empty: st.download_button(f"Download {label} Backup",df.to_csv(index=False).encode(),fn,"text/csv",key=f"bk_{label}")
    st.stop()
if st.session_state.logged_phone=="":
    tab_em,tab1,tab_show,tab_chat,tab_my,tab2,tab3,tab_admin=st.tabs(["🚨 Emergency","Find Artisan","Showcase Work","Chat Artisan","My Jobs & Quotes","Artisan Login","Register as Artisan","Admin Login"])
    with tab_em:
        st.header("🚨 Emergency Artisan - Urgent Job");st.error("Pipe burst, no light, door locked? Send urgent request.")
        etrade=st.selectbox("Trade Needed",TRADES,key="em_trade");etown=st.selectbox("Town / Area",TOWNS,key="em_town")
        ename=st.text_input("Your Name",key="em_name");ephone=norm_phone(st.text_input("Your Phone",key="em_phone"));eloc=st.text_input("Exact Location / Address",key="em_loc");edesc=st.text_input("Emergency e.g. Pipe burst, water flooding",key="em_desc")
        avail=load(ARTISANS,ART_COLS);avail=avail[(avail["trade"]==etrade)&((avail["town"]==etown)|(avail["location"].str.lower().str.contains(etown.lower(),na=False)))]
        st.subheader("Artisans To Call Now")
        if avail.empty: st.warning("No artisan for this trade/town yet.")
        else:
            for _,r in avail.iterrows(): st.write(f"**{r['artisan_name']}** - {r['availability'] or 'Available'} - 📞 {r['phone']} - 📍 {r['address']}")
        if st.button("🚨 SEND EMERGENCY REQUEST",key="em_btn",type="primary"):
            if ename=="" or edesc=="": st.error("Fill name and emergency")
            elif not valid_phone(ephone): st.error("Phone must be Ghana number e.g. 0246963816")
            elif avail.empty: st.error("No artisan to send to")
            else:
                allj=load(JOBS,JOB_COLS);rows=[{"date":str(date.today()),"artisan_name":r["artisan_name"],"artisan_phone":r["phone"],"customer_name":ename,"customer_phone":ephone,"location":eloc+" "+etown,"job_description":"🚨 EMERGENCY: "+edesc,"amount":"","warranty_days":"","status":"Emergency"} for _,r in avail.iterrows()]
                save(pd.concat([allj,pd.DataFrame(rows)],ignore_index=True),JOBS);st.success(f"Emergency sent to {len(rows)} artisan(s). Call them now too.")
    with tab1:
        st.header("Find Artisan Near You")
        st.subheader("🗺️ Map Search");map_place=st.text_input("Type Town / Address e.g. Madina Market Accra",key="map_place")
        st.link_button("🗺️ Open Map / Directions","https://www.google.com/maps/search/?api=1&query="+((map_place or "Accra").replace(" ","+")+"+Ghana"),key="map_top")
        trade=st.selectbox("Trade",["All"]+TRADES,key="find_trade");town=st.selectbox("Town / Area",["All Towns"]+TOWNS,key="find_town");loc=st.text_input("Search Area / Address",key="find_loc")
        result=load(ARTISANS,ART_COLS)
        if trade!="All": result=result[result["trade"]==trade]
        if town!="All Towns": result=result[(result["town"]==town)|(result["location"].str.lower().str.contains(town.lower(),na=False))|(result["address"].str.lower().str.contains(town.lower(),na=False))]
        if loc!="": result=result[(result["location"].str.lower().str.contains(loc.lower(),na=False))|(result["address"].str.lower().str.contains(loc.lower(),na=False))]
        if result.empty: st.warning("No artisan found.")
        else:
            for _,r in result.iterrows():
                st.subheader(f"{r['artisan_name']} - {r['trade']} {'✅ Verified' if r['verified']=='Yes' else '⏳ Not yet verified'}")
                if str(r["profile_picture"]).startswith("data:image"):
                    try: st.image(r["profile_picture"],width=180)
                    except: pass
                rr=load(REVIEWS,REV_COLS);rr=rr[rr["artisan_phone"]==r["phone"]]
                if rr.empty: st.write("⭐ No rating yet")
                else:
                    st.write(f"{stars_text(pd.to_numeric(rr['stars'],errors='coerce').mean())} ({len(rr)} reviews)")
                    for _,rv in rr.tail(3).iloc[::-1].iterrows(): st.write(f"{'⭐'*int(float(rv['stars']))} {rv['customer_name']}: {rv['review']}")
                pp=load(PRICES,PRICE_COLS);pp=pp[pp["artisan_phone"]==r["phone"]]
                if not pp.empty:
                    st.write("**Price List:**")
                    for _,pr in pp.iterrows(): st.write(f"- {pr['service']}: GH₵{pr['price']}")
                st.write(f"Status: **{r['availability'] or 'Available'}**");st.write(f"📞 **Phone: {r['phone']}**");st.write(f"📍 **Address: {r['address'] or r['location']}**")
                st.write(f"Town: {r['town']} | Location: {r['location']} | Experience: {r['experience']} | Price: {r['price_note']}")
                st.info(f"💬 To chat {r['artisan_name']}: click Chat Artisan tab, select {r['artisan_name']}, type name, phone, message, click START CHAT")
                st.markdown(f"[🗺️ Map / Directions](https://www.google.com/maps/search/?api=1&query={str(r['address'] or r['location']).replace(' ','+')})")
                st.markdown(wa_link(r["phone"],r["artisan_name"],f"Hello%20{r['artisan_name'].replace(' ','%20')}%2C%20I%20need%20{r['trade'].replace(' ','%20')}%20work%20from%20NSA%20App"));st.divider()
            labels=(result["artisan_name"]+" - "+result["trade"]+" - "+result["phone"]).tolist()
            st.subheader("Book Job");sel=st.selectbox("Select Artisan",labels,key="book_sel");arow=result.iloc[labels.index(sel)]
            cust=st.text_input("Your Name",key="book_cust");cphone=norm_phone(st.text_input("Your Phone",key="book_phone"));cloc=st.text_input("Job Location",key="book_loc");desc=st.text_input("Job Description",key="book_desc")
            if st.button("Send Job Request",key="book_btn"):
                if cust=="" or desc=="": st.error("Fill name and job description")
                elif not valid_phone(cphone): st.error("Phone must be Ghana number")
                else:
                    allj=load(JOBS,JOB_COLS);save(pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":arow["artisan_name"],"artisan_phone":arow["phone"],"customer_name":cust,"customer_phone":cphone,"location":cloc,"job_description":desc,"amount":"","warranty_days":"","status":"New Request"}])],ignore_index=True),JOBS);st.success("Job request sent")
            st.divider();st.subheader("⭐ Rate Artisan / Write Review")
            rsel=st.selectbox("Select Artisan to Rate",labels,key="rate_sel");rrow=result.iloc[labels.index(rsel)]
            rcust=st.text_input("Your Name",key="rate_cust");rphone=norm_phone(st.text_input("Your Phone",key="rate_phone"))
            stars=st.select_slider("Stars",options=[1,2,3,4,5],value=5,key="rate_stars");st.write("⭐"*stars);rev=st.text_input("Review",key="rate_review")
            if st.button("Send Rating",key="rate_btn"):
                allr=load(REVIEWS,REV_COLS)
                if rcust=="" or rev=="": st.error("Fill name and review")
                elif not valid_phone(rphone): st.error("Type correct Ghana phone")
                elif rphone==rrow["phone"]: st.error("Artisan cannot rate himself")
                elif not allr[(allr["artisan_phone"]==rrow["phone"])&(allr["customer_phone"]==rphone)].empty: st.error("This phone already rated this artisan")
                else: save(pd.concat([allr,pd.DataFrame([{"date":str(date.today()),"artisan_name":rrow["artisan_name"],"artisan_phone":rrow["phone"],"customer_name":rcust,"customer_phone":rphone,"stars":str(stars),"review":rev}])],ignore_index=True),REVIEWS);st.success("Rating saved")
            st.divider();st.subheader("❤️ Favorite Artisan")
            fsel=st.selectbox("Select Favorite Artisan",labels,key="fav_sel");frow=result.iloc[labels.index(fsel)];fphone=norm_phone(st.text_input("Your Phone to Save Favorite",key="fav_phone"))
            if st.button("❤️ Save Favorite",key="fav_btn"):
                allf=load(FAVS,FAV_COLS)
                if not valid_phone(fphone): st.error("Type correct Ghana phone")
                elif not allf[(allf["customer_phone"]==fphone)&(allf["artisan_phone"]==frow["phone"])].empty: st.warning("Already favorite")
                else: save(pd.concat([allf,pd.DataFrame([{"customer_phone":fphone,"artisan_name":frow["artisan_name"],"artisan_phone":frow["phone"],"trade":frow["trade"]}])],ignore_index=True),FAVS);st.success("Favorite saved")
            if valid_phone(fphone):
                mf=load(FAVS,FAV_COLS);mf=mf[mf["customer_phone"]==fphone]
                for _,fr in mf.iterrows(): st.write(f"❤️ {fr['artisan_name']} - {fr['trade']} - 📞 {fr['artisan_phone']}")
    with tab_show:
        st.header("Showcase Work - Before and After")
        s_trade=st.selectbox("Trade",["All"]+TRADES,key="show_trade");s_loc=st.text_input("Location",key="show_loc")
        rw=load(WORKS,WORK_COLS)
        if s_trade!="All": rw=rw[rw["trade"]==s_trade]
        if s_loc!="": rw=rw[rw["location"].str.lower().str.contains(s_loc.lower(),na=False)]
        if rw.empty: st.warning("No showcase yet.")
        else:
            for _,r in rw.iloc[::-1].iterrows():
                st.subheader(f"{r['work_title']} - {r['trade']}")
                if str(r["before_image"]).startswith("data:image"):
                    st.write("**Before:**");st.image(r["before_image"],width=350);st.write("**After:**")
                if str(r["image_url"]).startswith(("http","data:image")):
                    try: st.image(r["image_url"],width=450)
                    except: pass
                st.write(r["work_description"]);st.write(f"Artisan: **{r['artisan_name']}** | Price: {r['price_note']} | {r['date']}")
                st.write(f"📞 **Phone: {r['artisan_phone']}**");st.write(f"📍 **Address: {r['address'] or r['location']}**")
                st.markdown(wa_link(r["artisan_phone"],r["artisan_name"]));st.divider()
    with tab_chat:
        st.header("💬 Chat Artisan Inside App");st.success("HOW TO START CHAT: Step 1 Select artisan. Step 2 Type name and phone. Step 3 Type message. Step 4 Click START CHAT.")
        all_art=load(ARTISANS,ART_COLS)
        if all_art.empty: st.warning("No artisan yet.")
        else:
            clabels=(all_art["artisan_name"]+" - "+all_art["trade"]+" - "+all_art["phone"]).tolist()
            st.subheader("Step 1: Select Artisan");csel=st.selectbox("Select Artisan",clabels,key="chat_sel");crow=all_art.iloc[clabels.index(csel)]
            st.subheader("Step 2: Your Name and Phone");ccust=st.text_input("Your Name",key="chat_cust");ccphone=norm_phone(st.text_input("Your Phone Number",key="chat_phone"))
            if valid_phone(ccphone):
                hist=load(CHATS,CHAT_COLS);hist=hist[(hist["artisan_phone"]==crow["phone"])&(hist["customer_phone"]==ccphone)]
                st.subheader("Your Chat")
                if hist.empty: st.write("No message yet.")
                else:
                    for _,m in hist.iterrows(): st.write(f"**{m['sender']}:** {m['message']} ({m['datetime']})")
            st.subheader("Step 3: Type Message");cmsg=st.text_input("Type Message",key="chat_msg")
            if st.button("▶ START CHAT / SEND MESSAGE",key="chat_btn",type="primary"):
                allc=load(CHATS,CHAT_COLS)
                if ccust=="" or cmsg=="": st.error("Fill name and message")
                elif not valid_phone(ccphone): st.error("Phone must be Ghana number")
                elif "http" in cmsg.lower() or "www." in cmsg.lower(): st.error("Links not allowed in chat")
                elif len(allc[allc["customer_phone"]==ccphone])>=50: st.error("Chat limit reached")
                else: save(pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":crow["artisan_name"],"artisan_phone":crow["phone"],"customer_name":ccust,"customer_phone":ccphone,"sender":ccust,"message":cmsg}])],ignore_index=True),CHATS);st.success("Chat started. Return with same phone to see reply.");st.rerun()
    with tab_my:
        st.header("My Jobs & Quotations");myphone=norm_phone(st.text_input("Your Phone Number",key="my_phone"));hj=load(JOBS,JOB_COLS);hj=hj[hj["customer_phone"]==myphone] if valid_phone(myphone) else hj.iloc[0:0]
        if valid_phone(myphone):
            hj=load(JOBS,JOB_COLS);hj=hj[hj["customer_phone"]==myphone];st.subheader("My Job History")
            st.dataframe(hj,use_container_width=True) if not hj.empty else st.write("No job yet.")
            hq=load(QUOTES,QUOTE_COLS);hq=hq[hq["customer_phone"]==myphone];st.subheader("My Quotations")
            if hq.empty: st.write("No quotation yet.")
            else:
                for _,r in hq.iterrows(): st.write(f"{r['date']} - **{r['artisan_name']}**: {r['service']} - **GH₵{r['amount']}** - {r['status']}")
                qlabels=(hq["artisan_name"]+" - "+hq["service"]+" - GH₵"+hq["amount"]).tolist();qsel=st.selectbox("Select Quotation",qlabels,key="quote_sel");qidx=hq.index[qlabels.index(qsel)]
                if st.button("✅ Accept Quotation",key="quote_accept"):
                    allq=load(QUOTES,QUOTE_COLS);allq.loc[qidx,"status"]="Accepted";save(allq,QUOTES);st.success("Quotation accepted");st.rerun()
        st.divider();st.subheader("✅ Confirm Job Done")
        if not hj.empty:
            jlabels=(hj["artisan_name"]+" - "+hj["job_description"]+" - "+hj["status"]).tolist();jsel=st.selectbox("Select Job to Confirm",jlabels,key="confirm_sel");jidx=hj.index[jlabels.index(jsel)]
            if st.button("✅ I Confirm Job Is Done",key="confirm_btn"):
                allj=load(JOBS,JOB_COLS);allj.loc[jidx,"status"]="Customer Confirmed Done";save(allj,JOBS);st.success("Job confirmed done");st.rerun()
        st.divider();st.subheader("💰 Pay Deposit by MoMo - Record Here")
        st.write("Send MoMo to artisan phone first, then record Transaction ID. Never send MoMo PIN.")
        all_art2=load(ARTISANS,ART_COLS)
        if not all_art2.empty:
            dlabels=(all_art2["artisan_name"]+" - "+all_art2["phone"]).tolist();dsel=st.selectbox("Select Artisan for Deposit",dlabels,key="dep_sel");drow=all_art2.iloc[dlabels.index(dsel)]
            dname=st.text_input("Your Name",key="dep_name");damt=st.number_input("Deposit Amount GH₵",min_value=1.0,step=1.0,key="dep_amt");dtxn=st.text_input("MoMo Transaction ID",key="dep_txn")
            if st.button("Save Deposit Record",key="dep_btn"):
                if not valid_phone(myphone): st.error("Type your phone number at top first")
                elif dname=="" or dtxn=="": st.error("Fill name and Transaction ID")
                else:
                    alld=load(DEPOSITS,DEP_COLS);save(pd.concat([alld,pd.DataFrame([{"date":str(date.today()),"artisan_name":drow["artisan_name"],"artisan_phone":drow["phone"],"customer_name":dname,"customer_phone":myphone,"amount":str(damt),"momo_txn":dtxn,"status":"Waiting Artisan Confirm"}])],ignore_index=True),DEPOSITS);st.success("Deposit recorded")
            mydep=load(DEPOSITS,DEP_COLS);mydep=mydep[mydep["customer_phone"]==myphone]
            if not mydep.empty: st.dataframe(mydep,use_container_width=True)
            st.divider();st.subheader("⚠️ Complaint / Report Artisan")
            csel2=st.selectbox("Select Artisan to Report",dlabels,key="comp_sel");crow2=all_art2.iloc[dlabels.index(csel2)]
            comp_name=st.text_input("Your Name",key="comp_name");comp_text=st.text_input("Complaint",key="comp_text")
            if st.button("Send Complaint to Admin",key="comp_btn"):
                if not valid_phone(myphone): st.error("Type your phone number at top first")
                elif comp_name=="" or comp_text=="": st.error("Fill name and complaint")
                else:
                    allcomp=load(COMPLAINTS,COMP_COLS);save(pd.concat([allcomp,pd.DataFrame([{"date":str(date.today()),"artisan_name":crow2["artisan_name"],"artisan_phone":crow2["phone"],"customer_name":comp_name,"customer_phone":myphone,"complaint":comp_text,"status":"New"}])],ignore_index=True),COMPLAINTS);st.success("Complaint sent to admin")
        st.divider();st.subheader("👥 Referral - Invite Artisan / Customer")
        st.write("Share NSA link: https://nsa-ghana.streamlit.app")
        inv_name=st.text_input("Your Name",key="ref_inviter");invited_name=st.text_input("Person You Invite - Name",key="ref_name");invited_phone=norm_phone(st.text_input("Person Phone",key="ref_phone"));inv_type=st.selectbox("Invite As",["Artisan","Customer"],key="ref_type")
        if st.button("Save Referral",key="ref_btn"):
            if not valid_phone(myphone): st.error("Type your phone number at top first")
            elif inv_name=="" or invited_name=="": st.error("Fill names")
            elif not valid_phone(invited_phone): st.error("Phone must be Ghana number")
            else:
                allref=load(REFS,REF_COLS);save(pd.concat([allref,pd.DataFrame([{"date":str(date.today()),"inviter_name":inv_name,"inviter_phone":myphone,"invited_name":invited_name,"invited_phone":invited_phone,"invite_type":inv_type}])],ignore_index=True),REFS);st.success("Referral saved")
                st.markdown(f"[💬 WhatsApp Invite](https://wa.me/233{invited_phone[1:]}?text=Hello%20{invited_name.replace(' ','%20')}%2C%20join%20NSA%20App%3A%20https%3A%2F%2Fnsa-ghana.streamlit.app)")
    with tab2:
        st.header("Artisan Login");lp=norm_phone(st.text_input("Artisan Phone Number",key="login_phone"));lw=st.text_input("Password",type="password",key="login_pass")
        if st.button("Login",key="login_btn"):
            if time.time()<st.session_state.lock_until: st.error("Login locked 10 minutes.")
            else:
                m=artisans[(artisans["phone"]==lp)&(artisans["password"]==hp(lw,lp))]
                if m.empty:
                    st.session_state.tries+=1;audit(lp,"Failed Login","")
                    if st.session_state.tries>=5: st.session_state.lock_until=time.time()+600;st.session_state.tries=0
                    st.error("Wrong phone or password")
                else: st.session_state.tries=0;st.session_state.logged_phone=lp;st.session_state.login_time=time.time();audit(m.iloc[0]["artisan_name"],"Login",lp);st.rerun()
        st.divider();st.subheader("Forgot Password?")
        st.write("Submit reset request. Admin will reset your password. No recovery code needed.")
        fname=st.text_input("Your Full Name",key="forgot_name");fphone=norm_phone(st.text_input("Artisan Phone Number",key="forgot_phone"))
        if st.button("Submit Password Reset Request",key="forgot_btn"):
            if not fname or not valid_phone(fphone): st.error("Type your name and correct Ghana phone number")
            elif fphone not in artisans["phone"].tolist(): st.error("Phone not registered in NSA")
            else:
                df=load(FEEDBACK,["date","name","category","message"]);save(pd.concat([df,pd.DataFrame([{"date":str(date.today()),"name":fname,"category":"Password Reset Request","message":f"Please reset NSA password for {fname}, phone {fphone}"}])],ignore_index=True),FEEDBACK);st.success("Request sent to admin. WhatsApp +233246963816 to confirm faster.")
        st.markdown("[WhatsApp Admin for Password Reset](https://wa.me/233246963816?text=Hello%20Admin,%20please%20reset%20my%20NSA%20password)")
    with tab3:
        st.header("Register as Artisan");an=st.text_input("Full Name",key="reg_name");tr=st.selectbox("Trade",TRADES,key="reg_trade");town2=st.selectbox("Town / Area",TOWNS,key="reg_town");loc2=st.text_input("Location",key="reg_loc");ph2=norm_phone(st.text_input("Phone Number",key="reg_phone"))
        addr=st.text_input("Shop Address",key="reg_address");exp=st.text_input("Experience e.g. 5 years",key="reg_exp");price=st.text_input("Price Note e.g. From GH₵100",key="reg_price")
        prof_up=st.file_uploader("Upload Profile Picture",type=["jpg","jpeg","png"],key="reg_profile");prof_img=""
        if prof_up is not None:
            try: prof_img=img_data(prof_up);st.image(prof_img,width=180)
            except: st.error("Picture not opening / too big max 5MB")
        id_up=st.file_uploader("Upload Ghana Card / ID Picture (Admin only)",type=["jpg","jpeg","png"],key="reg_id");id_img=""
        if id_up is not None:
            try: id_img=img_data(id_up,800);st.image(id_img,width=250)
            except: st.error("ID picture not opening")
        pw=st.text_input("Create Password (8+ big/small/number e.g. Nsa2026A)",type="password",key="reg_pass");cp=st.text_input("Confirm Password",type="password",key="reg_confirm")
        if st.button("Register - Start 1 Month Free Trial",key="reg_btn"):
            if "" in [an,loc2,ph2,pw,addr]: st.error("Fill name, location, address, phone, password")
            elif not valid_phone(ph2): st.error("Phone must be Ghana number")
            elif not strong(pw): st.error("Use e.g. Nsa2026A")
            elif pw!=cp: st.error("Passwords do not match")
            elif ph2 in artisans["phone"].tolist(): st.error("Phone already registered")
            else:
                ex=str(date.today()+timedelta(days=30));save(pd.concat([artisans,pd.DataFrame([{"artisan_name":an,"trade":tr,"location":loc2,"town":town2,"phone":ph2,"password":hp(pw,ph2),"recovery_code":"","experience":exp,"price_note":price,"address":addr,"profile_picture":prof_img,"availability":"Available","id_picture":id_img,"verified":"No","expiry_date":ex}])],ignore_index=True),ARTISANS)
                st.success(f"Registered. Trial ends {ex}");st.info("Forgot password? WhatsApp admin +233246963816")
    with tab_admin:
        st.header("Admin Login");ap2=st.text_input("Admin Password",type="password",key="admin_tab_pass")
        if st.button("Login as Admin",key="admin_tab_btn"):
            admin_pw="CHANGE_ME_IN_SECRETS_2026@"
            try:
                if "ADMIN_PASSWORD" in st.secrets: admin_pw=str(st.secrets["ADMIN_PASSWORD"])
            except Exception: pass
            if ap2==admin_pw: st.session_state.admin_logged=True;st.rerun()
            else: st.error("Wrong admin password")
    st.sidebar.info("Artisan Trial: 1 Month\nAfter trial: GH₵50 / month\nPay MoMo: 024 696 3816\nWhatsApp: +233246963816");st.stop()
if time.time()-st.session_state.get("login_time",time.time())>1800:
    st.session_state.logged_phone="";st.warning("Session expired. Login again.");st.rerun()
me_rows=artisans[artisans["phone"]==st.session_state.logged_phone]
if me_rows.empty: st.session_state.logged_phone="";st.rerun()
me=me_rows.iloc[0];my=me["artisan_name"]
st.sidebar.success(f"{my} - {me['trade']}");st.sidebar.write(f"📞 {st.session_state.logged_phone}");st.sidebar.write(f"📍 {me['address'] or me['location']}");st.sidebar.write(f"Status: {me['availability'] or 'Available'}");st.sidebar.write(f"Verified: {me['verified']}");st.sidebar.write(f"Expiry: {me['expiry_date']}")
if st.sidebar.button("Logout",key="out_btn"): st.session_state.logged_phone="";st.rerun()
try:
    if date.today()>pd.to_datetime(me["expiry_date"]).date(): st.error("Expired. Pay GH₵50 to MoMo 024 696 3816, WhatsApp +233246963816");st.stop()
except SystemExit: raise
except: pass
bdf=load(BROADCAST,["date","message"])
if not bdf.empty: st.info("📢 Admin Announcement: "+str(bdf.iloc[-1]["message"]))
menu=st.selectbox("☰ Menu - Choose Option",["Home / Dashboard","My Job Requests","Record Job Done","Record Payment","Add My Work Showcase","My Profile Picture","My Price List","Send Quotation","Upload ID / Ghana Card","Customer Deposits","Chat Messages","My Payments / Monthly Earnings","My Profile Page","Top Rated Artisans","Favorite Artisans","Refer Artisan","Complaints","My Availability","Bookings","Update Job Status","My Reviews","Earnings Summary","Payment Proof / Renew","Send Message to Admin","Download Reports","Change Password"],key="menu")
st.sidebar.info("Pay MoMo: 024 696 3816\nWhatsApp: +233246963816")
my_jobs=load(JOBS,JOB_COLS);my_jobs=my_jobs[my_jobs["artisan_phone"]==st.session_state.logged_phone]
my_pay=load(PAYMENTS,PAY_COLS);my_pay=my_pay[my_pay["artisan_name"]==my]
if menu=="Home / Dashboard":
    st.header(f"Dashboard - {my}")
    emg=len(my_jobs[my_jobs["status"]=="Emergency"])
    if emg: st.error(f"🚨 {emg} EMERGENCY job(s)! Open My Job Requests now.")
    avail=st.selectbox("My Availability Today",["Available","Busy"],index=0 if (me["availability"] or "Available")=="Available" else 1,key="avail_sel")
    if st.button("Save Availability",key="avail_btn"):
        all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==st.session_state.logged_phone,"availability"]=avail;save(all_a,ARTISANS);st.success(f"You are now {avail}");st.rerun()
    total=pd.to_numeric(my_pay["amount"],errors="coerce").sum() if not my_pay.empty else 0
    c1,c2,c3=st.columns(3);c1.metric("Job Requests",len(my_jobs));c2.metric("Jobs Done",len(my_jobs[my_jobs["status"]=="Done"]));c3.metric("Total Earned GH₵",f"{total:,.2f}")
    if not my_jobs.empty: st.dataframe(my_jobs.tail(10),use_container_width=True)
elif menu=="My Job Requests":
    st.header("My Job Requests")
    if my_jobs.empty: st.write("No job request yet.")
    else:
        st.dataframe(my_jobs,use_container_width=True)
        labels=(my_jobs["customer_name"]+" - "+my_jobs["job_description"]+" - "+my_jobs["status"]).tolist();sel=st.selectbox("Select Job",labels,key="job_sel");idx=my_jobs.index[labels.index(sel)]
        status=st.selectbox("Change Status",["Accepted","In Progress","Done","Cancelled"],key="job_status");amt=st.number_input("Job Amount GH₵",min_value=0.0,step=1.0,key="job_amt")
        if st.button("Update Job",key="job_btn"):
            allj=load(JOBS,JOB_COLS);allj.loc[idx,"status"]=status;allj.loc[idx,"amount"]=str(amt);save(allj,JOBS);st.success("Job updated")
        for _,r in my_jobs.iterrows(): st.markdown(f"{r['customer_name']} - "+wa_link(r["customer_phone"],r["customer_name"]))
elif menu=="Record Job Done":
    st.header("Record Job Done");cust=st.text_input("Customer Name",key="done_cust");cphone=norm_phone(st.text_input("Customer Phone",key="done_phone"));loc3=st.text_input("Job Location",key="done_loc");desc=st.text_input("Job Done",key="done_desc");amt=st.number_input("Amount Charged GH₵",min_value=0.0,step=1.0,key="done_amt");warr=st.number_input("Warranty / Guarantee Days",min_value=0,step=1,key="done_warranty")
    if st.button("Save Job Done",key="done_btn"):
        if cust=="" or desc=="": st.error("Fill customer and job")
        else:
            allj=load(JOBS,JOB_COLS);save(pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":cust,"customer_phone":cphone,"location":loc3,"job_description":desc,"amount":str(amt),"warranty_days":str(warr),"status":"Done"}])],ignore_index=True),JOBS);st.success("Saved")
elif menu=="Record Payment":
    st.header("Record Payment");cust=st.text_input("Customer Name",key="pay_cust");amt=st.number_input("Amount Paid GH₵",min_value=1.0,step=1.0,key="pay_amt")
    method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="pay_method");chq=st.text_input("Cheque Number",key="pay_cheque") if method=="Cheque" else "";txn=st.text_input("MoMo Transaction ID",key="pay_txn") if method=="MoMo" else ""
    if st.button("Save Payment",key="pay_btn"):
        if cust=="": st.error("Type customer name")
        elif method=="Cheque" and chq=="": st.error("Type cheque number")
        elif method=="MoMo" and txn=="": st.error("Type MoMo transaction ID")
        else:
            allp=load(PAYMENTS,PAY_COLS);save(pd.concat([allp,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"customer_name":cust,"amount":str(amt),"payment_method":method,"cheque_number":chq,"transaction_id":txn}])],ignore_index=True),PAYMENTS);st.success("Payment saved")
elif menu=="Add My Work Showcase":
    st.header("Add My Work Showcase - Before and After")
    wtitle=st.text_input("Work Title",key="work_title");wdesc=st.text_input("Work Description",key="work_desc")
    before_up=st.file_uploader("Upload BEFORE Picture",type=["jpg","jpeg","png"],key="before_upload");before_img=""
    if before_up is not None:
        try: before_img=img_data(before_up,800);st.image(before_img,width=350)
        except: st.error("Before picture not opening")
    uploaded=st.file_uploader("Upload AFTER / Work Picture (max 5MB)",type=["jpg","jpeg","png"],key="work_upload");wimg=""
    if uploaded is not None:
        try: wimg=img_data(uploaded,800);st.image(wimg,width=450)
        except: st.error("Picture not opening")
    wprice=st.text_input("Price Note e.g. GH₵2,500",key="work_price")
    if st.button("Save My Work",key="work_btn"):
        if wtitle=="" or wdesc=="": st.error("Fill title and description")
        else:
            allw=load(WORKS,WORK_COLS);save(pd.concat([allw,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"trade":me["trade"],"location":me["location"],"work_title":wtitle,"work_description":wdesc,"image_url":wimg,"before_image":before_img,"price_note":wprice,"address":me["address"]}])],ignore_index=True),WORKS);st.success("Showcase saved")
elif menu=="My Profile Picture":
    st.header("My Profile Picture")
    if str(me["profile_picture"]).startswith("data:image"): st.image(me["profile_picture"],width=220)
    up=st.file_uploader("Upload Profile Picture",type=["jpg","jpeg","png"],key="profile_upload");new_img=""
    if up is not None:
        try: new_img=img_data(up);st.image(new_img,width=220)
        except: st.error("Picture not opening")
    if st.button("Save Profile Picture",key="profile_btn"):
        if new_img=="": st.error("Upload picture first")
        else:
            all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==st.session_state.logged_phone,"profile_picture"]=new_img;save(all_a,ARTISANS);st.success("Saved");st.rerun()
elif menu=="My Price List":
    st.header("My Price List");service=st.text_input("Service",key="price_service");pamt=st.number_input("Price GH₵",min_value=1.0,step=1.0,key="price_amt")
    if st.button("Add Price",key="price_btn"):
        if service=="": st.error("Type service")
        else:
            allp=load(PRICES,PRICE_COLS);save(pd.concat([allp,pd.DataFrame([{"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"service":service,"price":str(pamt)}])],ignore_index=True),PRICES);st.success("Price added");st.rerun()
    mine=load(PRICES,PRICE_COLS);mine=mine[mine["artisan_phone"]==st.session_state.logged_phone]
    for _,r in mine.iterrows(): st.write(f"- **{r['service']}**: GH₵{r['price']}")
elif menu=="Send Quotation":
    st.header("Send Quotation to Customer");qname=st.text_input("Customer Name",key="q_name");qphone=norm_phone(st.text_input("Customer Phone",key="q_phone"));qservice=st.text_input("Service / Work",key="q_service");qamt=st.number_input("Quotation Amount GH₵",min_value=1.0,step=1.0,key="q_amt");qwarr=st.number_input("Warranty / Guarantee Days",min_value=0,step=1,key="q_warranty")
    if st.button("Send Quotation",key="q_btn"):
        if qname=="" or qservice=="": st.error("Fill customer and service")
        elif not valid_phone(qphone): st.error("Phone must be Ghana number")
        else:
            allq=load(QUOTES,QUOTE_COLS);save(pd.concat([allq,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":qname,"customer_phone":qphone,"service":qservice,"amount":str(qamt),"warranty_days":str(qwarr),"status":"Sent"}])],ignore_index=True),QUOTES);st.success("Quotation sent. Customer accepts in My Jobs & Quotes tab.")
    mine=load(QUOTES,QUOTE_COLS);mine=mine[mine["artisan_phone"]==st.session_state.logged_phone]
    if not mine.empty: st.dataframe(mine,use_container_width=True)
elif menu=="Upload ID / Ghana Card":
    st.header("Upload ID / Ghana Card");st.write("Admin only sees this. For Verified ✅ badge.")
    if str(me.get("id_picture","")).startswith("data:image"): st.image(me["id_picture"],width=350);st.success("ID uploaded")
    up_id=st.file_uploader("Upload Ghana Card / ID Picture",type=["jpg","jpeg","png"],key="id_upload");new_id=""
    if up_id is not None:
        try: new_id=img_data(up_id,800);st.image(new_id,width=350)
        except: st.error("ID picture not opening")
    if st.button("Save ID Picture",key="id_btn"):
        if new_id=="": st.error("Upload ID first")
        else:
            all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==st.session_state.logged_phone,"id_picture"]=new_id;save(all_a,ARTISANS);st.success("ID saved. Admin will verify.");st.rerun()
elif menu=="Customer Deposits":
    st.header("Customer Deposits")
    deps=load(DEPOSITS,DEP_COLS);mine_d=deps[deps["artisan_phone"]==st.session_state.logged_phone]
    if mine_d.empty: st.write("No deposit yet.")
    else:
        st.dataframe(mine_d,use_container_width=True)
        dlabels=(mine_d["customer_name"]+" - GH₵"+mine_d["amount"]+" - "+mine_d["momo_txn"]).tolist();dsel=st.selectbox("Select Deposit",dlabels,key="adep_sel");didx=mine_d.index[dlabels.index(dsel)]
        if st.button("✅ Confirm Deposit Received",key="adep_btn"):
            alld=load(DEPOSITS,DEP_COLS);alld.loc[didx,"status"]="Confirmed Received";save(alld,DEPOSITS);st.success("Deposit confirmed");st.rerun()
elif menu=="Chat Messages":
    st.header("💬 Chat Messages From Customers");st.info("Select customer, read, reply. Or start chat below.")
    allc=load(CHATS,CHAT_COLS);mine=allc[allc["artisan_phone"]==st.session_state.logged_phone]
    st.subheader("Reply / Start Chat With Customer")
    mname=st.text_input("Customer Name",key="manual_chat_name");mphone=norm_phone(st.text_input("Customer Phone",key="manual_chat_phone"));mmsg=st.text_input("Type Reply / Message",key="manual_chat_msg")
    if st.button("▶ SEND REPLY TO CUSTOMER",key="manual_chat_btn",type="primary"):
        if mname=="" or mmsg=="": st.error("Fill name and message")
        elif not valid_phone(mphone): st.error("Phone must be Ghana number")
        else: save(pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":mname,"customer_phone":mphone,"sender":my,"message":mmsg}])],ignore_index=True),CHATS);st.success("Reply sent");st.rerun()
    st.divider()
    if mine.empty: st.write("No chat message yet from customers.")
    else:
        custs=mine[["customer_name","customer_phone"]].drop_duplicates();labels=(custs["customer_name"]+" - "+custs["customer_phone"]).tolist();sel=st.selectbox("Select Customer",labels,key="achat_sel");cphone=sel.split(" - ")[-1];cname=sel.rsplit(" - ",1)[0]
        for _,m in mine[mine["customer_phone"]==cphone].iterrows(): st.write(f"**{m['sender']}:** {m['message']} ({m['datetime']})")
        reply=st.text_input("Type Reply",key="achat_reply")
        if st.button("Send Reply",key="achat_btn"):
            if reply=="": st.error("Type reply")
            else: save(pd.concat([allc,pd.DataFrame([{"datetime":str(datetime.now())[:16],"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":cname,"customer_phone":cphone,"sender":my,"message":reply}])],ignore_index=True),CHATS);st.success("Reply sent");st.rerun()
elif menu=="My Payments / Monthly Earnings":
    st.header("My Payments / Monthly Earnings")
    if my_pay.empty: st.write("No payment yet.")
    else:
        df=my_pay.copy();df["amount_num"]=pd.to_numeric(df["amount"],errors="coerce");df["month"]=pd.to_datetime(df["date"],errors="coerce").dt.strftime("%Y-%m")
        st.metric("Total Earned GH₵",f"{df['amount_num'].sum():,.2f}")
        monthly=df.groupby("month")["amount_num"].sum().reset_index().rename(columns={"month":"Month","amount_num":"Earnings GH₵"})
        st.subheader("Monthly Earnings Report");st.dataframe(monthly,use_container_width=True);st.bar_chart(monthly.set_index("Month"))
        st.dataframe(my_pay,use_container_width=True)
elif menu=="My Profile Page":
    st.header("My Profile Page - Customer View")
    if str(me.get("profile_picture","")).startswith("data:image"): st.image(me["profile_picture"],width=220)
    st.subheader(f"{my} - {me['trade']}");st.write(f"Location: {me['town']} {me['location']}");st.write(f"Address: {me['address']}");st.write(f"Experience: {me['experience']}");st.write(f"Price: {me['price_note']}");st.write(f"Status: {me['availability']} | Verified: {me['verified']}")
    st.subheader("My Price List");df=load(PRICES,PRICE_COLS);st.dataframe(df[df["artisan_phone"]==st.session_state.logged_phone],use_container_width=True)
    st.subheader("My Reviews");df=load(REVIEWS,REV_COLS);st.dataframe(df[df["artisan_phone"]==st.session_state.logged_phone],use_container_width=True)
elif menu=="Top Rated Artisans":
    st.header("Top Rated Artisans");df=load(REVIEWS,REV_COLS)
    if df.empty: st.info("No review yet.")
    else:
        df["stars_num"]=pd.to_numeric(df["stars"],errors="coerce");st.dataframe(df.groupby(["artisan_name","artisan_phone"])["stars_num"].agg(["count","mean"]).sort_values("mean",ascending=False).reset_index(),use_container_width=True)
elif menu=="Favorite Artisans":
    st.header("Favorite Artisans");df=load(FAVS,FAV_COLS);st.dataframe(df,use_container_width=True)
elif menu=="Refer Artisan":
    st.header("Refer Artisan / Invite Friend");iname=st.text_input("Invited Name",key="ref_name");iphone=norm_phone(st.text_input("Invited Phone",key="ref_phone"));itype=st.selectbox("Invite Type",["Artisan","Customer"],key="ref_type")
    if st.button("Save Referral",key="ref_btn"):
        df=load(REFS,REF_COLS);save(pd.concat([df,pd.DataFrame([{"date":str(date.today()),"inviter_name":my,"inviter_phone":st.session_state.logged_phone,"invited_name":iname,"invited_phone":iphone,"invite_type":itype}])],ignore_index=True),REFS);st.success("Referral saved")
    st.markdown("[Invite on WhatsApp](https://wa.me/?text=Join%20NSA%20App%20-%20Artisans%20for%20Ghana%20https://nsa-ghana.streamlit.app)")
elif menu=="Complaints":
    st.header("Complaints About Me");df=load(COMPLAINTS,COMP_COLS);mine=df[df["artisan_phone"]==st.session_state.logged_phone] if not df.empty else df;st.dataframe(mine,use_container_width=True)
elif menu=="My Availability":
    st.header("My Availability");status=st.selectbox("Status",["Available","Busy","Closed Today"],key="avail_status")
    if st.button("Save Availability",key="avail_btn"):
        all_a=load(ARTISANS,ART_COLS);all_a.loc[all_a["phone"]==st.session_state.logged_phone,"availability"]=status;save(all_a,ARTISANS);st.success(f"Status: {status}");st.rerun()
elif menu=="Bookings":
    st.header("Bookings");df=load(BOOKINGS,["date","artisan_name","artisan_phone","customer_name","customer_phone","booking_date","booking_time","service","status"]);mine=df[df["artisan_phone"]==st.session_state.logged_phone] if not df.empty else df;st.dataframe(mine,use_container_width=True)
    if not mine.empty:
        labels=(mine["customer_name"]+" - "+mine["booking_date"]+" "+mine["booking_time"]).tolist();sel=st.selectbox("Select Booking",labels,key="book_sel");idx=mine.index[labels.index(sel)];new_status=st.selectbox("New Status",["Pending","Accepted","Done","Cancelled"],key="book_status")
        if st.button("Update Booking Status",key="book_btn"):
            allb=load(BOOKINGS,["date","artisan_name","artisan_phone","customer_name","customer_phone","booking_date","booking_time","service","status"]);allb.loc[idx,"status"]=new_status;save(allb,BOOKINGS);st.success("Booking updated");st.rerun()
elif menu=="Update Job Status":
    st.header("Update Job Status");st.dataframe(my_jobs,use_container_width=True)
    if not my_jobs.empty:
        labels=(my_jobs["date"]+" - "+my_jobs["customer_name"]+" - "+my_jobs["job_description"]).tolist();sel=st.selectbox("Select Job",labels,key="job_sel");idx=my_jobs.index[labels.index(sel)];new_status=st.selectbox("Status",["Pending","Accepted","In Progress","Done","Cancelled"],key="job_status")
        if st.button("Save Job Status",key="job_status_btn"):
            allj=load(JOBS,JOB_COLS);allj.loc[idx,"status"]=new_status;save(allj,JOBS);st.success("Job status updated");st.rerun()
elif menu=="My Reviews":
    st.header("My Reviews");df=load(REVIEWS,REV_COLS);mine=df[df["artisan_phone"]==st.session_state.logged_phone] if not df.empty else df
    if not mine.empty: st.metric("Average Stars",f"{pd.to_numeric(mine['stars'],errors='coerce').mean():.1f}/5")
    st.dataframe(mine,use_container_width=True)
elif menu=="Earnings Summary":
    st.header("Earnings Summary")
    total=pd.to_numeric(my_pay["amount"],errors="coerce").sum() if not my_pay.empty else 0;st.metric("Total Earned GHc",f"{total:,.2f}");st.metric("Total Jobs",len(my_jobs));st.dataframe(my_pay,use_container_width=True)
elif menu=="Payment Proof / Renew":
    st.header("Payment Proof / Renew NSA");st.write("Pay MoMo 024 696 3816, submit transaction ID.");txn=st.text_input("MoMo Transaction ID",key="proof_txn");amt=st.number_input("Amount Paid GHc",min_value=1.0,step=1.0,key="proof_amt")
    if st.button("Submit Payment Proof",key="proof_btn"):
        df=load(PROOF,["date","name","amount","txn","phone"]);save(pd.concat([df,pd.DataFrame([{"date":str(date.today()),"name":my,"amount":amt,"txn":txn,"phone":st.session_state.logged_phone}])],ignore_index=True),PROOF);st.success("Payment proof submitted.")
elif menu=="Send Message to Admin":
    st.header("Send Message to Admin");cat=st.selectbox("Category",["Suggestion","Problem","Payment / Renewal","Other"],key="msg_cat");msg=st.text_area("Message",key="msg_text")
    if st.button("Send Message",key="msg_btn"):
        df=load(FEEDBACK,["date","name","category","message"]);save(pd.concat([df,pd.DataFrame([{"date":str(date.today()),"name":my,"category":cat,"message":msg}])],ignore_index=True),FEEDBACK);st.success("Message sent to admin.")
elif menu=="Download Reports":
    st.header("Download Reports")
    if not my_jobs.empty: st.download_button("Download My Jobs",my_jobs.to_csv(index=False).encode(),"nsa_jobs.csv","text/csv",key="dl_jobs")
    if not my_pay.empty: st.download_button("Download My Payments",my_pay.to_csv(index=False).encode(),"nsa_payments.csv","text/csv",key="dl_pay")
elif menu=="Change Password":
    st.header("Change My Password");old=st.text_input("Old Password",type="password",key="ch_old");new=st.text_input("New Password",type="password",key="ch_new");con=st.text_input("Confirm New Password",type="password",key="ch_con")
    if st.button("Change Password",key="ch_btn"):
        ph=st.session_state.logged_phone
        if me["password"]!=hp(old,ph): st.error("Old password wrong")
        elif not strong(new): st.error("Use e.g. Nsa2026A")
        elif new!=con: st.error("Passwords do not match")
        else: artisans.loc[artisans["phone"]==ph,"password"]=hp(new,ph);save(artisans,ARTISANS);st.success("Password changed")
