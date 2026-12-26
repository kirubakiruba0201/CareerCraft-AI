import streamlit as st

from authentication.auth import login_user, register_user


def render_auth_page():
    page = st.session_state.get("page", "login")

    if page == "register":
        left, right = st.columns([1, 1], gap="large")
        with left:
            st.markdown(
                '<div class="auth-brand-panel"><div class="brand-mark">CC</div>'
                '<h1>CareerCraft AI</h1><p>Create focused resumes and polished cover letters for every opportunity.</p>'
                '<div class="auth-proof"><strong>One professional workspace</strong><span>Build, save and export your career documents.</span></div></div>',
                unsafe_allow_html=True,
            )
        with right:
            st.markdown('<div class="auth-card-content"><span class="auth-eyebrow">Create account</span><h2>Start building your career documents</h2><p>Registration takes less than a minute.</p></div>', unsafe_allow_html=True)
            with st.form("registration_form", clear_on_submit=False):
                full_name = st.text_input("Full name", placeholder="Example: Maya Kumar")
                email = st.text_input("Email address", placeholder="maya@example.com")
                password = st.text_input("Password", type="password", placeholder="At least 8 characters")
                confirm_password = st.text_input("Confirm password", type="password")
                submitted = st.form_submit_button("Create account", type="primary", width="stretch")

            if submitted:
                success, message = register_user(full_name, email, password, confirm_password)
                if success:
                    st.success(message)
                    st.session_state["page"] = "login"
                    st.rerun()
                else:
                    st.error(message)

            if st.button("Already have an account? Login", width="stretch"):
                st.session_state["page"] = "login"
                st.rerun()

    elif page == "login":
        left, right = st.columns([1, 1], gap="large")
        with left:
            st.markdown(
                '<div class="auth-brand-panel"><div class="brand-mark">CC</div>'
                '<h1>CareerCraft AI</h1><p>Create focused resumes and polished cover letters for every opportunity.</p>'
                '<div class="auth-proof"><strong>One professional workspace</strong><span>Build, save and export your career documents.</span></div></div>',
                unsafe_allow_html=True,
            )
        with right:
            st.markdown('<div class="auth-card-content"><span class="auth-eyebrow">Welcome back</span><h2>Sign in to your workspace</h2><p>Continue to your resumes and cover letters.</p></div>', unsafe_allow_html=True)
            with st.form("login_form", clear_on_submit=False):
                email = st.text_input("Email address", placeholder="maya@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", type="primary", width="stretch")

            if submitted:
                success, message = login_user(email, password)
                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

            if st.button("New to CareerCraft? Create an account", width="stretch"):
                st.session_state["page"] = "register"
                st.rerun()
