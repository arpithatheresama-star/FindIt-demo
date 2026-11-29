import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
from database import init_db, get_lost, get_found, get_counts
from matching import all_matches

BASE=Path(__file__).resolve().parent
st.set_page_config(page_title="FindIt | CHRIST University",page_icon="🔎",layout="wide")
import base64

def image_as_data_uri(path):
    if not path.exists():
        return "none"
    suffix=path.suffix.lower()
    mime="image/png" if suffix==".png" else "image/jpeg"
    encoded=base64.b64encode(path.read_bytes()).decode("ascii")
    return f"url(data:{mime};base64,{encoded})"

css=BASE/"assets"/"style.css"
if css.exists():
    style=css.read_text(encoding="utf-8")
    page_bg=image_as_data_uri(BASE/"assets"/"campus_bg.jpg")
    hero_bg=image_as_data_uri(BASE/"assets"/"home_hero.jpg")
    presets={"Navy & Gold":("#0b2340","#164b78","#d6a348","#f7f5f0"),"Royal Blue":("#102a56","#2457a6","#e0b45e","#f5f7fb"),"Ivory & Gold":("#172d4a","#285887","#c18c35","#fbf8f0")}
    theme=st.session_state.get("findit_theme","Navy & Gold")
    navy,blue,gold,ivory=presets.get(theme,presets["Navy & Gold"])
    overlay=st.session_state.get("findit_overlay",38)/100
    hero_overlay=st.session_state.get("findit_hero_overlay",62)/100
    style=f":root{{--page-bg:{page_bg};--hero-bg:{hero_bg};--navy:{navy};--blue:{blue};--gold:{gold};--ivory:{ivory};--page-overlay:{overlay};--hero-overlay:{hero_overlay};}}\n"+style
    st.markdown(f"<style>{style}</style>",unsafe_allow_html=True)
px.defaults.template = "plotly_white"
init_db()

logo=BASE/"assets"/"christ_logo.jpg"
if logo.exists():
    st.sidebar.image(str(logo),use_container_width=True)
st.sidebar.markdown("<div class='findit-brand'><span>FINDIT</span><small>CHRIST UNIVERSITY · CAMPUS COMMUNITY</small></div>",unsafe_allow_html=True)
page=st.sidebar.radio("MAIN MENU",["Home Dashboard","Report Lost Item","Report Found Item","Smart Matches","Campus Locations","My Reports","Style & Appearance","Admin Panel"])
st.sidebar.markdown("---")
st.sidebar.caption("Students · Faculty · Staff · Campus personnel")

def metrics():
    c=get_counts()
    cols=st.columns(4)
    for col,(label,val) in zip(cols,[("Lost Reports",c["lost"]),("Found Reports",c["found"]),("Items Returned",c["returned"]),("Pending Requests",c["pending"])]):
        col.metric(label,val)

def save_upload(upload,kind):
    folder=BASE/"uploads"/kind
    folder.mkdir(parents=True,exist_ok=True)
    name=f"{kind[:-6]}_{pd.Timestamp.now().strftime('%Y%m%d%H%M%S%f')}_{Path(upload.name).name}"
    path=folder/name
    path.write_bytes(upload.getbuffer())
    return str(path)

if page=="Home Dashboard":
    st.markdown("""<div class="findit-hero"><div class="eyebrow">CHRIST UNIVERSITY · CAMPUS COMMUNITY</div><h1>Lost something? Let's FindIt.</h1><p>A smarter way to report, locate and recover belongings across our campus.</p></div>""",unsafe_allow_html=True)
    st.title("Campus Lost & Found Overview")
    st.write("A shared platform for students, teaching faculty, non-teaching staff and other campus personnel.")
    metrics()
    lost,found=get_lost(),get_found()
    a,b=st.columns(2)
    with a:
        st.subheader("Lost reports by category")
        if lost:
            df=pd.DataFrame(lost).groupby("category").size().reset_index(name="Reports")
            fig=px.bar(df,x="category",y="Reports",color_discrete_sequence=["#d6a348"],template="plotly_white")
            fig.update_layout(paper_bgcolor="rgba(255,255,255,0)",plot_bgcolor="rgba(255,255,255,.92)",font=dict(color="#243247",family="Lato"),margin=dict(l=10,r=10,t=25,b=10))
            st.plotly_chart(fig,use_container_width=True)
        else: st.info("No lost-item reports yet.")
    with b:
        st.subheader("Lost vs found")
        fig=px.pie(pd.DataFrame({"Type":["Lost","Found"],"Count":[len(lost),len(found)]}),names="Type",values="Count",hole=.55,color_discrete_sequence=["#0b2340","#d6a348"],template="plotly_white")
        fig.update_layout(paper_bgcolor="rgba(255,255,255,0)",plot_bgcolor="rgba(255,255,255,.92)",font=dict(color="#243247",family="Lato"),margin=dict(l=10,r=10,t=25,b=10))
        st.plotly_chart(fig,use_container_width=True)
    st.subheader("Recent activity")
    rows=[{"Type":"Lost","Item":r["item_name"],"Location":r["last_seen_location"],"Date":r["lost_date"]} for r in lost[:5]]
    rows += [{"Type":"Found","Item":r["item_name"] or r["category"],"Location":r["found_location"],"Date":r["found_date"]} for r in found[:5]]
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.caption("New reports will appear here.")

elif page=="Report Lost Item":
    st.title("Report a Lost Item")
    st.write("Enter your details and tell us where you last remember seeing the item.")
    with st.form("lost",clear_on_submit=True):
        st.subheader("Your information")
        a,b=st.columns(2)
        name=a.text_input("Full name *")
        role=b.selectbox("Campus role",["Student","Teaching Faculty","Non-Teaching Staff","Security / Housekeeping","Other Campus Personnel"])
        uid=a.text_input("Registration number / Employee ID *")
        dept=b.text_input("Department / Workplace *")
        position=st.text_input("Class, year, semester or designation *")
        st.divider()
        st.subheader("Lost item details")
        a,b=st.columns(2)
        item=a.text_input("Item name *")
        category=a.selectbox("Category",["ID Card","Electronics","Wallet / Purse","Keys","Bag","Books / Notes","Bottle","Clothing","Jewellery","Other"])
        date=a.date_input("Date lost")
        time=a.time_input("Approximate time lost")
        location=b.selectbox("Last seen location",["Central Library","Classroom / Block","Cafeteria","Laboratory","Auditorium","Sports Complex","Parking Area","Chapel","Administrative Office","Hostel","Other / Not sure"])
        desc=b.text_area("Description and identifying features")
        photo=b.file_uploader("Old photograph (optional)",type=["png","jpg","jpeg"])
        submit=st.form_submit_button("Submit Lost Item Report")
    if submit:
        if not all([name.strip(),uid.strip(),dept.strip(),position.strip(),item.strip()]):
            st.error("Complete all required fields.")
        else:
            from database import insert_lost
            path=save_upload(photo,"lost_items") if photo else ""
            rid=insert_lost(dict(owner_name=name.strip(),user_type=role,university_id=uid.strip(),department=dept.strip(),role_class=position.strip(),item_name=item.strip(),category=category,description=desc,last_seen_location=location,lost_date=str(date),lost_time=str(time),old_photo=path))
            st.success(f"Report submitted! Your reference is L-{rid:04d}.")
            st.info("If a possible match appears, submit a request to the FindIt administrator from Smart Matches.")

elif page=="Report Found Item":
    st.title("Report a Found Item")
    st.write("A simple photo and location report helps its owner identify the item.")
    with st.form("found",clear_on_submit=True):
        st.subheader("Finder details — visible to administrators only")
        a,b=st.columns(2)
        name=a.text_input("Your name *")
        role=b.selectbox("Campus role",["Student","Teaching Faculty","Non-Teaching Staff","Security / Housekeeping","Other Campus Personnel"])
        uid=a.text_input("Registration number / Employee ID (optional)")
        dept=b.text_input("Department / Workplace (optional)")
        st.divider()
        st.subheader("Found item details")
        a,b=st.columns(2)
        category=a.selectbox("Item category",["ID Card","Electronics","Wallet / Purse","Keys","Bag","Books / Notes","Bottle","Clothing","Jewellery","Other"])
        date=a.date_input("Date found")
        time=a.time_input("Approximate time found")
        location=b.selectbox("Where did you find it?",["Central Library","Classroom / Block","Cafeteria","Laboratory","Auditorium","Sports Complex","Parking Area","Chapel","Administrative Office","Hostel","Other"])
        item=b.text_input("Item name (if known)")
        desc=b.text_area("Additional remarks (optional)")
        photo=st.file_uploader("Found-item photograph *",type=["png","jpg","jpeg"])
        if photo: st.image(photo,width=200)
        submit=st.form_submit_button("Submit Found Item Report")
    if submit:
        if not name.strip() or not photo:
            st.error("Enter your name and upload a photograph.")
        else:
            from database import insert_found
            path=save_upload(photo,"found_items")
            rid=insert_found(dict(finder_name=name.strip(),finder_type=role,finder_id=uid.strip(),finder_department=dept.strip(),item_name=item.strip(),category=category,description=desc,found_location=location,found_date=str(date),found_time=str(time),found_photo=path))
            st.success(f"Found report submitted! Your reference is F-{rid:04d}. Thank you for helping!")

elif page=="Smart Matches":
    st.title("Intelligent Smart Matches")
    st.write("Candidate scores combine item category, text description, location and optional photo similarity. Scores are suggestions, not proof of ownership.")
    matches=all_matches(get_lost(),get_found())
    if not matches: st.info("No candidate matches yet. Submit lost and found reports first.")
    for m in matches:
        l,f=m["lost"],m["found"]
        with st.container(border=True):
            st.subheader(f"{l['item_name']}  ↔  {f['item_name'] or f['category']}")
            st.metric("Indicative match score",f"{m['score']}%")
            a,b=st.columns(2)
            with a:
                st.markdown("**Owner's old photograph**")
                if l["old_photo"] and Path(l["old_photo"]).exists(): st.image(l["old_photo"],width=210)
                st.caption(f"Last seen: {l['last_seen_location']} · {l['lost_date']}")
            with b:
                st.markdown("**Found photograph**")
                if Path(f["found_photo"]).exists(): st.image(f["found_photo"],width=210)
                st.caption(f"Found: {f['found_location']} · {f['found_date']}")
            st.caption(f"Category {m['category']}% · Description {m['description']}% · Location {m['location']}% · Image {m['image'] if m['image'] is not None else 'not available'}")
            with st.expander("I think this is my item – contact the administrator"):
                message=st.text_area("Message to administrator",key=f"msg{l['id']}_{f['id']}",placeholder="Describe a unique feature that helps verify ownership.")
                if st.button("Send admin contact request",key=f"req{l['id']}_{f['id']}"):
                    from database import request_contact
                    rid=request_contact(l["id"],f["id"],message)
                    if rid: st.success(f"Request R-{rid:04d} sent to the administrator.")
                    else: st.warning("An active request already exists.")

elif page=="Campus Locations":
    st.title("Campus Location Insights")
    st.write("Location labels are selected from the report form; this is not live GPS tracking.")
    rows=[]
    for r in get_lost(): rows.append({"Type":"Lost","Location":r["last_seen_location"],"Item":r["item_name"]})
    for r in get_found(): rows.append({"Type":"Found","Location":r["found_location"],"Item":r["item_name"] or r["category"]})
    if rows:
        df=pd.DataFrame(rows)
        chart=df.groupby(["Location","Type"]).size().reset_index(name="Reports")
        fig=px.bar(chart,x="Location",y="Reports",color="Type",barmode="group",color_discrete_map={"Lost":"#164b78","Found":"#d6a348"},template="plotly_white")
        fig.update_layout(paper_bgcolor="rgba(255,255,255,0)",plot_bgcolor="rgba(255,255,255,.92)",font=dict(color="#243247",family="Lato"),margin=dict(l=10,r=10,t=25,b=10))
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(df,use_container_width=True,hide_index=True)
    else: st.info("Campus location analytics will appear after reports are submitted.")

elif page=="My Reports":
    st.title("My Reports")
    st.warning("Prototype lookup only. This page is not secure authentication; do not enter real personal data in a public deployment.")
    uid=st.text_input("Registration number / Employee ID")
    if st.button("Find my reports"):
        lost=[r for r in get_lost() if r["university_id"].lower()==uid.strip().lower()]
        found=[r for r in get_found() if (r["finder_id"] or "").lower()==uid.strip().lower()]
        st.subheader("Lost-item reports")
        st.dataframe(pd.DataFrame([{"Reference":f"L-{r['id']:04d}","Item":r["item_name"],"Location":r["last_seen_location"],"Status":r["status"]} for r in lost]),use_container_width=True,hide_index=True)
        st.subheader("Found-item reports")
        st.dataframe(pd.DataFrame([{"Reference":f"F-{r['id']:04d}","Item":r["item_name"] or r["category"],"Location":r["found_location"],"Status":r["status"]} for r in found]),use_container_width=True,hide_index=True)

elif page=="Style & Appearance":
    st.title("Style & Appearance")
    st.write("Shape the FindIt experience while keeping its CHRIST-inspired visual identity.")
    st.subheader("Choose a colorway")
    st.radio("Application palette",["Navy & Gold","Royal Blue","Ivory & Gold"],horizontal=True,key="findit_theme")
    a,b=st.columns(2)
    with a:
        st.slider("Campus background shade",min_value=18,max_value=76,value=st.session_state.get("findit_overlay",38),key="findit_overlay",help="Adjust the ivory wash while keeping the campus photo visible behind content.")
    with b:
        st.slider("Homepage photo overlay",min_value=35,max_value=82,value=st.session_state.get("findit_hero_overlay",62),key="findit_hero_overlay",help="Higher values add more contrast behind the homepage title.")
    st.subheader("Your current design")
    st.markdown('<div class="findit-hero"><div class="eyebrow">CHRIST UNIVERSITY · CAMPUS COMMUNITY</div><h1>Lost something? Let’s FindIt.</h1><p>A smarter way to report, locate and recover belongings across our campus.</p></div>',unsafe_allow_html=True)
    st.info("Your choices apply across the dashboard, forms, tables and navigation for this session. Use the assets folder to replace the campus photographs.")

elif page=="Admin Panel":
    st.title("Administrator Panel")
    st.warning("Prototype admin login. Change the password and add proper authentication before deployment.")
    if "admin_ok" not in st.session_state: st.session_state.admin_ok=False
    if not st.session_state.admin_ok:
        with st.form("adminlogin"):
            password=st.text_input("Admin password",type="password")
            login=st.form_submit_button("Sign in")
        if login:
            if password==st.secrets.get("admin_password","FindItAdmin2026!"):
                st.session_state.admin_ok=True
                st.rerun()
            else: st.error("Incorrect password.")
    else:
        if st.button("Log out"): st.session_state.admin_ok=False; st.rerun()
        from database import get_requests,update_request,update_status
        st.subheader("Owner contact requests")
        requests=get_requests()
        if not requests: st.info("No requests received yet.")
        for r in requests:
            with st.container(border=True):
                st.markdown(f"**Request R-{r['id']:04d} · {r['status']}**")
                a,b=st.columns(2)
                with a:
                    st.markdown("**Owner**")
                    st.write(f"Name: {r['owner_name']}")
                    st.write(f"University ID: {r['university_id']}")
                    st.write(f"Lost item: {r['lost_item']}")
                    st.write(f"Last seen: {r['last_seen_location']}")
                with b:
                    st.markdown("**Finder**")
                    st.write(f"Name: {r['finder_name']}")
                    st.write(f"Role: {r['finder_type']}")
                    st.write(f"Finder ID: {r['finder_id'] or 'Not provided'}")
                    st.write(f"Found at: {r['found_location']}")
                    if r["found_photo"] and Path(r["found_photo"]).exists(): st.image(r["found_photo"],width=180)
                st.write(f"Owner's message: {r['owner_message'] or 'No message'}")
                choices=["Pending","Under Review","Contact Coordinated","Verified","Rejected","Returned"]
                status=st.selectbox("Request status",choices,index=choices.index(r["status"]),key=f"status{r['id']}")
                notes=st.text_input("Admin notes",value=r["admin_notes"] or "",key=f"notes{r['id']}")
                if st.button("Save update",key=f"save{r['id']}"):
                    update_request(r["id"],status,notes)
                    if status=="Returned":
                        update_status("Lost",r["lost_id"],"Returned")
                        update_status("Found",r["found_id"],"Returned")
                    st.success("Request updated.")
                    st.rerun()
        st.divider()
        st.subheader("All reports (admin only)")
        a,b=st.columns(2)
        with a:
            st.markdown("**Lost reports**")
            st.dataframe(pd.DataFrame([{"ID":r["id"],"Owner":r["owner_name"],"University ID":r["university_id"],"Item":r["item_name"],"Location":r["last_seen_location"],"Status":r["status"]} for r in get_lost()]),use_container_width=True,hide_index=True)
        with b:
            st.markdown("**Found reports**")
            st.dataframe(pd.DataFrame([{"ID":r["id"],"Finder":r["finder_name"],"Role":r["finder_type"],"Item":r["item_name"],"Location":r["found_location"],"Status":r["status"]} for r in get_found()]),use_container_width=True,hide_index=True)
