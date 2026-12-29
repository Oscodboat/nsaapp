import streamlit as st, pandas as pd, os, hashlib, secrets, string, base64, io
from datetime import date, timedelta, datetime
st.set_page_config(page_title="Nsa App",page_icon="🔧",layout="wide")
ARTISANS="artisans.csv";JOBS="jobs.csv";PAYMENTS="payments.csv";WORKS="works.csv";AUDIT="audit.csv"
TRADES=["Plumber","Electrician","Carpenter","Mason","Painter","Mechanic","Welder","Tiler","AC Repair","Fridge Repair","Barber","Hairdresser","Tailor","Caterer","Cleaner","Other"]
def load(f,cols):
    if os.path.exists(f):
        df=pd.read_csv(f,dtype=str).fillna("")
        for c in cols:
            if c not in df.columns: df[c]=""
        return df[cols]
    return pd.DataFrame(columns=cols)
def save(df,f): df.to_csv(f,index=False)
def hp(p,phone): return hashlib.sha256((phone.strip()+"|"+p).encode()).hexdigest()
def strong(p): return len(p)>=8 and any(c.isalpha() for c in p) and any(c.isdigit() for c in p)
def audit(a,act,d):
    df=load(AUDIT,["datetime","artisan_name","action","details"]);df=pd.concat([df,pd.DataFrame([{"datetime":str(datetime.now()),"artisan_name":a,"action":act,"details":d}])],ignore_index=True);save(df,AUDIT)
artisans=load(ARTISANS,["artisan_name","trade","location","phone","password","recovery_code","experience","price_note","address","verified","expiry_date"])
jobs=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
payments=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"])
works=load(WORKS,["date","artisan_name","artisan_phone","trade","location","work_title","work_description","image_url","price_note","address"])
st.title("🔧 NSA APP");st.subheader("Artisans for Ghana");st.write("Find trusted artisan near you. Adwuma pa, nsa pa.");st.divider()
if "admin_logged" not in st.session_state: st.session_state.admin_logged=False
if "tries" not in st.session_state: st.session_state.tries=0
if st.query_params.get("admin")=="1":
    st.header("🔐 Nsa Admin Panel")
    if not st.session_state.admin_logged:
        ap=st.text_input("Enter Admin Password",type="password",key="admin_pass")
        if st.button("Login",key="admin_btn"):
            if ap=="nsa2026": st.session_state.admin_logged=True;st.rerun()
            else: st.error("Wrong password")
    else:
        st.success("Welcome Admin")
        if st.button("Logout",key="admin_out"): st.session_state.admin_logged=False;st.rerun()
        st.dataframe(artisans.drop(columns=["password","recovery_code"]),use_container_width=True)
        if not artisans.empty:
            sel=st.selectbox("Select Artisan",(artisans["artisan_name"]+" - "+artisans["phone"]).tolist(),key="admin_sel");ph=sel.split(" - ")[-1]
            c1,c2=st.columns(2)
            if c1.button("Verify Artisan ✅",key="admin_verify"):
                artisans.loc[artisans["phone"]==ph,"verified"]="Yes";save(artisans,ARTISANS);st.success("Verified")
            if c2.button("Activate 30 Days",key="admin_act"):
                ex=str(date.today()+timedelta(days=30));artisans.loc[artisans["phone"]==ph,"expiry_date"]=ex;save(artisans,ARTISANS);st.success(f"Activated until {ex}")
            npw=st.text_input("New Artisan Password",type="password",key="admin_new")
            if st.button("Reset Password",key="admin_reset"):
                if not strong(npw): st.error("Use 8+ letters and numbers, e.g. Nsa2026")
                else: artisans.loc[artisans["phone"]==ph,"password"]=hp(npw,ph);save(artisans,ARTISANS);st.success("Password reset")
        for label,df,fn in [("Artisans",artisans,"artisans.csv"),("Jobs",jobs,"jobs.csv"),("Payments",payments,"payments.csv"),("Works",works,"works.csv")]:
            if not df.empty: st.download_button(f"Download {label} Backup",df.to_csv(index=False).encode(),fn,"text/csv",key=f"bk_{label}")
    st.stop()
if "logged_phone" not in st.session_state: st.session_state.logged_phone=""
if st.session_state.logged_phone=="":
    tab1,tab_show,tab2,tab3=st.tabs(["Find Artisan","Showcase Work","Artisan Login","Register as Artisan"])
    with tab1:
        st.header("Find Artisan Near You")
        trade=st.selectbox("Trade",["All"]+TRADES,key="find_trade");loc=st.text_input("Location e.g. Accra, Kumasi, Osu, Madina",key="find_loc")
        fresh=load(ARTISANS,["artisan_name","trade","location","phone","password","recovery_code","experience","price_note","address","verified","expiry_date"])
        result=fresh.copy()
        if trade!="All": result=result[result["trade"]==trade]
        if loc!="": result=result[result["location"].str.lower().str.contains(loc.lower(),na=False)]
        if result.empty: st.warning("No artisan found. Try All trades or another location.")
        else:
            for i,r in result.iterrows():
                badge="✅ Verified" if r["verified"]=="Yes" else "⏳ Not yet verified"
                st.subheader(f"{r['artisan_name']} - {r['trade']} {badge}")
                st.write(f"📞 **Phone: {r['phone']}**")
                st.write(f"📍 **Address: {r['address'] if r['address']!='' else r['location']}**")
                st.write(f"Location: {r['location']} | Experience: {r['experience']} | Price: {r['price_note']}")
                ph=str(r["phone"]).strip();pi="233"+ph[1:] if ph.startswith("0") else ph
                st.markdown(f"[📞 Call {r['phone']}](tel:{ph})  |  [💬 WhatsApp Artisan](https://wa.me/{pi}?text=Hello%20{r['artisan_name'].replace(' ','%20')}%2C%20I%20need%20{str(r['trade']).replace(' ','%20')}%20work.%20I%20saw%20you%20on%20NSA%20App.)")
                st.divider()
            st.subheader("Book Job")
            labels=(result["artisan_name"]+" - "+result["trade"]+" - "+result["phone"]).tolist();sel=st.selectbox("Select Artisan",labels,key="book_sel");arow=result.iloc[labels.index(sel)]
            cust=st.text_input("Your Name",key="book_cust");cphone=st.text_input("Your Phone",key="book_phone");cloc=st.text_input("Job Location",key="book_loc");desc=st.text_input("Job Description e.g. Fix leaking pipe",key="book_desc")
            if st.button("Send Job Request",key="book_btn"):
                if cust=="" or cphone=="" or desc=="": st.error("Fill name, phone and job description")
                else:
                    allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
                    allj=pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":arow["artisan_name"],"artisan_phone":arow["phone"],"customer_name":cust,"customer_phone":cphone,"location":cloc,"job_description":desc,"amount":"","status":"New Request"}])],ignore_index=True);save(allj,JOBS);audit(arow["artisan_name"],"Job Request",cust+" "+desc);st.success(f"Job request sent to {arow['artisan_name']}. He will call you.")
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
    with tab2:
        st.header("Artisan Login");lp=st.text_input("Artisan Phone Number",key="login_phone");lw=st.text_input("Password",type="password",key="login_pass")
        if st.button("Login",key="login_btn"):
            if st.session_state.tries>=5: st.error("Too many wrong tries. Use Forgot Password or WhatsApp +233246963816")
            else:
                m=artisans[(artisans["phone"]==lp)&(artisans["password"]==hp(lw,lp))]
                if m.empty: st.session_state.tries+=1;st.error(f"Wrong phone or password. Tries {st.session_state.tries}/5")
                else: st.session_state.tries=0;st.session_state.logged_phone=lp;audit(m.iloc[0]["artisan_name"],"Login",lp);st.rerun()
        st.divider();st.subheader("Forgot Password?")
        fp=st.text_input("Artisan Phone Number",key="forgot_phone");rc=st.text_input("Recovery Code",key="forgot_code");npw=st.text_input("New Password (8+ letters and numbers)",type="password",key="forgot_new");cpw=st.text_input("Confirm New Password",type="password",key="forgot_confirm")
        if st.button("Reset My Password",key="forgot_btn"):
            m=artisans[(artisans["phone"]==fp)&(artisans["recovery_code"]==hp(rc.strip().upper(),fp))]
            if m.empty: st.error("Wrong phone or recovery code. WhatsApp admin +233246963816")
            elif not strong(npw): st.error("Too weak. Example Nsa2026")
            elif npw!=cpw: st.error("Passwords do not match")
            else: artisans.loc[artisans["phone"]==fp,"password"]=hp(npw,fp);save(artisans,ARTISANS);st.success("Password reset. Login above.")
    with tab3:
        st.header("Register as Artisan");an=st.text_input("Full Name",key="reg_name");tr=st.selectbox("Trade",TRADES,key="reg_trade");loc2=st.text_input("Location e.g. Madina, Accra",key="reg_loc");ph2=st.text_input("Phone Number",key="reg_phone")
        addr=st.text_input("Shop Address e.g. Madina Market, near Melcom, Accra",key="reg_address");exp=st.text_input("Experience e.g. 5 years",key="reg_exp");price=st.text_input("Price Note e.g. From GHc 100",key="reg_price")
        pw=st.text_input("Create Password (8+ letters and numbers, e.g. Nsa2026)",type="password",key="reg_pass");cp=st.text_input("Confirm Password",type="password",key="reg_confirm")
        if st.button("Register - Start 3 Days Free Trial",key="reg_btn"):
            if "" in [an,loc2,ph2,pw,addr]: st.error("Fill name, location, address, phone and password")
            elif not strong(pw): st.error("Too weak. Example Nsa2026")
            elif pw!=cp: st.error("Passwords do not match")
            elif ph2 in artisans["phone"].tolist(): st.error("Phone already registered")
            else:
                ex=str(date.today()+timedelta(days=3));rec="".join(secrets.choice(string.ascii_uppercase+string.digits) for _ in range(8))
                artisans=pd.concat([artisans,pd.DataFrame([{"artisan_name":an,"trade":tr,"location":loc2,"phone":ph2,"password":hp(pw,ph2),"recovery_code":hp(rec,ph2),"experience":exp,"price_note":price,"address":addr,"verified":"No","expiry_date":ex}])],ignore_index=True);save(artisans,ARTISANS);audit(an,"Register",ph2)
                st.success(f"Registered. Trial ends {ex}. Go to Artisan Login.");st.warning(f"Write Recovery Code now: {rec}");st.info("For Verified ✅ badge, WhatsApp admin +233246963816 with Ghana Card and work pictures.")
    st.sidebar.info("Artisan Trial: 3 Days\nAfter trial: GHc 30 / month\nPay MoMo: 024 696 3816\nWhatsApp: +233246963816");st.stop()
me=artisans[artisans["phone"]==st.session_state.logged_phone].iloc[0];my=me["artisan_name"]
st.sidebar.success(f"{my} - {me['trade']}");st.sidebar.write(f"📞 {st.session_state.logged_phone}");st.sidebar.write(f"📍 {me['address'] if 'address' in me and me['address']!='' else me['location']}");st.sidebar.write(f"Verified: {me['verified']}");st.sidebar.write(f"Expiry: {me['expiry_date']}")
if st.sidebar.button("Logout",key="out_btn"): st.session_state.logged_phone="";st.rerun()
try:
    if date.today()>pd.to_datetime(me["expiry_date"]).date(): st.error("Expired. Pay GHc 30 to MoMo 024 696 3816, WhatsApp +233246963816");st.stop()
except SystemExit: raise
except: pass
menu=st.sidebar.selectbox("Menu",["Home / Dashboard","My Job Requests","Record Job Done","Record Payment","Add My Work Showcase","My Payments","Download Reports","Change Password"],key="menu")
st.sidebar.info("Pay MoMo: 024 696 3816\nWhatsApp: +233246963816")
fresh_jobs=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"]);my_jobs=fresh_jobs[fresh_jobs["artisan_phone"]==st.session_state.logged_phone]
fresh_pay=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"]);my_pay=fresh_pay[fresh_pay["artisan_name"]==my]
if menu=="Home / Dashboard":
    st.header(f"Dashboard - {my}")
    total=pd.to_numeric(my_pay["amount"],errors="coerce").sum() if not my_pay.empty else 0
    c1,c2,c3=st.columns(3);c1.metric("Job Requests",len(my_jobs));c2.metric("Jobs Done",len(my_jobs[my_jobs["status"]=="Done"]));c3.metric("Total Earned GHc",f"{total:,.2f}")
    st.subheader("Recent Job Requests")
    if not my_jobs.empty: st.dataframe(my_jobs.tail(10),use_container_width=True)
    else: st.write("No job request yet.")
elif menu=="My Job Requests":
    st.header("My Job Requests")
    if my_jobs.empty: st.write("No job request yet. Customers will find you on Find Artisan page.")
    else:
        st.dataframe(my_jobs,use_container_width=True)
        labels=(my_jobs["customer_name"]+" - "+my_jobs["job_description"]+" - "+my_jobs["status"]).tolist();sel=st.selectbox("Select Job",labels,key="job_sel");idx=my_jobs.index[labels.index(sel)]
        status=st.selectbox("Change Status",["Accepted","In Progress","Done","Cancelled"],key="job_status");amt=st.number_input("Job Amount GHc",min_value=0.0,step=1.0,key="job_amt")
        if st.button("Update Job",key="job_btn"):
            allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
            allj.loc[idx,"status"]=status;allj.loc[idx,"amount"]=str(amt);save(allj,JOBS);audit(my,"Update Job",sel+" "+status);st.success("Job updated")
        st.subheader("Call / WhatsApp Customer")
        for i,r in my_jobs.iterrows():
            ph=str(r["customer_phone"]).strip();pi="233"+ph[1:] if ph.startswith("0") else ph
            st.markdown(f"[{r['customer_name']} - {r['customer_phone']} - WhatsApp](https://wa.me/{pi})")
elif menu=="Record Job Done":
    st.header("Record Job Done");cust=st.text_input("Customer Name",key="done_cust");cphone=st.text_input("Customer Phone",key="done_phone");loc3=st.text_input("Job Location",key="done_loc");desc=st.text_input("Job Done e.g. Fixed pipe",key="done_desc");amt=st.number_input("Amount Charged GHc",min_value=0.0,step=1.0,key="done_amt")
    if st.button("Save Job Done",key="done_btn"):
        if cust=="" or desc=="": st.error("Fill customer name and job done")
        else:
            allj=load(JOBS,["date","artisan_name","artisan_phone","customer_name","customer_phone","location","job_description","amount","status"])
            allj=pd.concat([allj,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"artisan_phone":st.session_state.logged_phone,"customer_name":cust,"customer_phone":cphone,"location":loc3,"job_description":desc,"amount":str(amt),"status":"Done"}])],ignore_index=True);save(allj,JOBS);audit(my,"Job Done",cust+" "+desc);st.success("Job done saved")
elif menu=="Record Payment":
    st.header("Record Payment");cust=st.text_input("Customer Name",key="pay_cust");amt=st.number_input("Amount Paid GHc",min_value=1.0,step=1.0,key="pay_amt")
    method=st.selectbox("Payment Method",["Cash","MoMo","Cheque","Bank"],key="pay_method");chq=st.text_input("Cheque Number",key="pay_cheque") if method=="Cheque" else "";txn=st.text_input("MoMo Transaction ID",key="pay_txn") if method=="MoMo" else ""
    if st.button("Save Payment",key="pay_btn"):
        if cust=="": st.error("Type customer name")
        elif method=="Cheque" and chq=="": st.error("Type cheque number")
        elif method=="MoMo" and txn=="": st.error("Type MoMo transaction ID")
        else:
            allp=load(PAYMENTS,["date","artisan_name","customer_name","amount","payment_method","cheque_number","transaction_id"])
            allp=pd.concat([allp,pd.DataFrame([{"date":str(date.today()),"artisan_name":my,"customer_name":cust,"amount":str(amt),"payment_method":method,"cheque_number":chq,"transaction_id":txn}])],ignore_index=True);save(allp,PAYMENTS);audit(my,"Payment",f"{cust} GHc {amt} {method} {chq} {txn}");st.success("Payment saved")
elif menu=="Add My Work Showcase":
    st.header("Add My Work Showcase")
    st.write("Show customers pictures of work you have done. Upload picture from your phone or computer gallery.")
    wtitle=st.text_input("Work Title e.g. Kitchen Cabinet Done at Madina",key="work_title")
    wdesc=st.text_input("Work Description e.g. Built kitchen cabinet in 3 days, quality wood",key="work_desc")
    uploaded=st.file_uploader("Upload Work Picture",type=["jpg","jpeg","png"],key="work_upload")
    wimg=""
    if uploaded is not None:
        try:
            from PIL import Image
            im=Image.open(uploaded).convert("RGB")
            w,h=im.size;side=min(w,h);im=im.crop(((w-side)//2,(h-side)//2,(w+side)//2,(h+side)//2));im=im.resize((800,800))
            buf=io.BytesIO();im.save(buf,format="JPEG",quality=70)
            wimg="data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode()
            st.image(wimg,width=450);st.success("Picture ready. Click Save My Work below.")
        except Exception as e:
            st.error("Picture not opening. Try another jpg or png picture.")
    wprice=st.text_input("Price Note e.g. GHc 2,500",key="work_price")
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
elif menu=="My Payments":
    st.header("My Payments")
    if my_pay.empty: st.write("No payment yet.")
    else: st.metric("Total Earned GHc",f"{pd.to_numeric(my_pay['amount'],errors='coerce').sum():,.2f}");st.dataframe(my_pay,use_container_width=True)
elif menu=="Download Reports":
    st.header("Download Reports")
    if not my_jobs.empty: st.download_button("Download My Jobs",my_jobs.to_csv(index=False).encode(),"nsa_jobs.csv","text/csv",key="dl_jobs")
    if not my_pay.empty: st.download_button("Download My Payments",my_pay.to_csv(index=False).encode(),"nsa_payments.csv","text/csv",key="dl_pay")
elif menu=="Change Password":
    st.header("Change My Password");old=st.text_input("Old Password",type="password",key="ch_old");new=st.text_input("New Password (8+ letters and numbers)",type="password",key="ch_new");con=st.text_input("Confirm New Password",type="password",key="ch_con")
    if st.button("Change Password",key="ch_btn"):
        ph=st.session_state.logged_phone
        if me["password"]!=hp(old,ph): st.error("Old password wrong")
        elif not strong(new): st.error("Too weak. Example Nsa2026")
        elif new!=con: st.error("Passwords do not match")
        else: artisans.loc[artisans["phone"]==ph,"password"]=hp(new,ph);save(artisans,ARTISANS);st.success("Password changed")
