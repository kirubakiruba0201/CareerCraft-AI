import streamlit as st

from database.operations import get_profile, update_profile


def render_profile_page():
    user_id = st.session_state["user_id"]
    profile = get_profile(user_id)

    st.markdown('<div class="app-page-heading"><span>Account</span><h1>My Profile</h1><p>Manage the contact information used in your career documents.</p></div>', unsafe_allow_html=True)

    left, right = st.columns([0.7, 1.3], gap="large")
    with left:
        st.markdown(
            f'<div class="profile-summary"><div class="profile-avatar">{st.session_state.get("user_name", "U")[:1].upper()}</div>'
            f'<h2>{st.session_state.get("user_name", "")}</h2><p>{st.session_state.get("user_email", "")}</p></div>',
            unsafe_allow_html=True,
        )

    with right:
        with st.container(border=True):
            st.subheader("Contact information")
            phone = st.text_input("Phone", value=(profile["phone"] or "") if profile else "")
            location = st.text_input("Location", value=(profile["location"] or "") if profile else "")
            linkedin = st.text_input("LinkedIn", value=(profile["linkedin_url"] or "") if profile else "")
            portfolio = st.text_input("Portfolio", value=(profile["portfolio_url"] or "") if profile else "")
            if st.button("Save profile", type="primary", width="stretch"):
                updated = update_profile(
                    user_id,
                    phone=phone.strip() or None,
                    location=location.strip() or None,
                    linkedin_url=linkedin.strip() or None,
                    portfolio_url=portfolio.strip() or None,
                )
                if updated:
                    st.success("Profile updated.")
                else:
                    st.error("The profile could not be updated.")
