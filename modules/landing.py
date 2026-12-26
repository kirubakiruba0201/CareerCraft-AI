import streamlit as st


def render_landing():
    st.markdown(
        """
        <section class="hero">
            <div class="hero-copy">
                <div class="eyebrow">AI-powered career documents</div>
                <h1>Build a resume that opens the right doors.</h1>
                <p>Create professional, tailored resumes and cover letters that
                present your real experience clearly and confidently.</p>
            </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("Get Started", type="primary", width="stretch"):
            st.session_state["page"] = "register"
            st.rerun()
    with col2:
        if st.button("Login", width="stretch"):
            st.session_state["page"] = "login"
            st.rerun()

    st.markdown('<div class="section-heading"><h2>Everything you need to apply with confidence</h2></div>', unsafe_allow_html=True)

    feature_columns = st.columns(3)
    features = [
        ("01", "AI-assisted writing", "Turn your real qualifications into clear, professional resume content."),
        ("02", "Job-focused results", "Tailor applications to the role, industry, and job description."),
        ("03", "Flexible exports", "Preview, edit, and export resume and cover letter documents."),
    ]
    for column, (number, title, description) in zip(feature_columns, features):
        with column:
            st.markdown(
                f'<article class="feature-card"><span>{number}</span><h3>{title}</h3><p>{description}</p></article>',
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-heading"><h2>How it works</h2></div>', unsafe_allow_html=True)
    step_columns = st.columns(3)
    steps = [
        ("1", "Add your information", "Enter education, skills, projects, experience, and career goals."),
        ("2", "Generate and refine", "Use AI to improve wording while keeping control of every detail."),
        ("3", "Download and apply", "Choose a professional format and export a ready-to-use document."),
    ]
    for column, (number, title, description) in zip(step_columns, steps):
        with column:
            st.markdown(
                f'<article class="step-card"><div class="step-number">{number}</div><h3>{title}</h3><p>{description}</p></article>',
                unsafe_allow_html=True,
            )
