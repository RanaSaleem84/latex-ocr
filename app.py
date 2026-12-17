import streamlit as st
from PIL import Image
from openai import OpenAI
import base64
import io
import fitz  # PyMuPDF

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="EquationAI | LaTeX OCR",
    page_icon="∑",
    layout="wide",
    initial_sidebar_state="expanded"
)


def html(markup: str):
    """Render HTML safely: strip indentation and blank lines so
    Markdown doesn't mistake the HTML for a code block."""
    cleaned = "\n".join(
        line.strip() for line in markup.splitlines() if line.strip()
    )
    st.markdown(cleaned, unsafe_allow_html=True)


# --------------------------------------------------
# 2. PROFESSIONAL DESIGN (CSS)
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: #F8FAFC; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1450px; }

.hero {
    background: linear-gradient(120deg, #111827, #312E81);
    padding: 35px; border-radius: 18px; color: white; margin-bottom: 25px;
}
.hero h1 { color: white !important; font-size: 36px; font-weight: 800; margin-bottom: 8px; }
.hero p { color: #E2E8F0 !important; font-size: 15px; margin-bottom: 0; }

.section-title { font-size: 20px; font-weight: 700; color: #172033; margin: 10px 0 15px 0; }

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 14px; border-color: #E2E8F0; background: #FFFFFF;
}

div.stButton > button {
    background: #6D5AE6; color: white; border: none;
    border-radius: 9px; font-weight: 600; min-height: 45px;
}
div.stButton > button:hover { background: #5843CE; color: white; border: none; }

div[data-testid="stDownloadButton"] button {
    background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1;
    border-radius: 9px; min-height: 42px;
}

/* Keep math output dark and clearly visible */
div[data-testid="stLatex"] { color: #111827 !important; background: #FFFFFF !important; }
.katex, .katex * { color: #111827 !important; }

footer { visibility: hidden; }
#MainMenu { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# 3. OPENAI CONFIGURATION
# --------------------------------------------------

try:
    api_key = st.secrets["OPENAI_API_KEY"]
    model_name = st.secrets.get("OPENAI_MODEL", "gpt-6.3-astra")
    client = OpenAI(api_key=api_key)
except Exception:
    st.error(
        "OpenAI API configuration is missing. "
        "Please configure your API key in Streamlit secrets."
    )
    st.stop()

# --------------------------------------------------
# 4. HEADER
# --------------------------------------------------

html("""
<div class="hero">
    <div style="font-size:14px; color:#C4B5FD; font-weight:700; letter-spacing:2px;">∑ &nbsp; EQUATIONAI</div>
    <h1>Turn equations into LaTeX.</h1>
    <p>Transform mathematical images and PDF documents into clean, editable LaTeX code using AI.</p>
</div>
""")

# --------------------------------------------------
# 5. SIDEBAR UPLOAD
# --------------------------------------------------

uploaded_file = None
prepared_image_bytes = None
selected_page = None

with st.sidebar:

    st.markdown("## ∑ EquationAI")
    st.caption("Mathematical OCR Workspace")

    st.divider()

    st.markdown("### Upload your document")

    uploaded_file = st.file_uploader(
        "Choose an image or PDF",
        type=["png", "jpg", "jpeg", "pdf"],
        help="Upload an equation image or a PDF document."
    )

    if uploaded_file is not None:

        file_bytes = uploaded_file.getvalue()
        is_pdf = uploaded_file.name.lower().endswith(".pdf")
        max_size = 20 * 1024 * 1024 if is_pdf else 5 * 1024 * 1024

        if len(file_bytes) > max_size:
            st.error(
                "File is too large. Maximum size: "
                + ("20 MB for PDF." if is_pdf else "5 MB for images.")
            )

        elif is_pdf:
            try:
                pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")

                if pdf_doc.page_count == 0:
                    raise ValueError("This PDF has no pages.")

                st.success(f"PDF uploaded: {pdf_doc.page_count} pages")

                selected_page = st.selectbox(
                    "Select PDF page",
                    options=list(range(1, pdf_doc.page_count + 1)),
                    index=0
                )

                # Render selected PDF page into an image
                page = pdf_doc.load_page(selected_page - 1)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                prepared_image_bytes = pix.tobytes("png")

                st.image(
                    prepared_image_bytes,
                    caption=f"PDF Page {selected_page}",
                    use_container_width=True
                )

                pdf_doc.close()

            except Exception as e:
                st.error(f"Unable to read PDF: {e}")

        else:
            try:
                image = Image.open(io.BytesIO(file_bytes))

                # Convert to RGB PNG for consistent API input
                image = image.convert("RGB")
                image_buffer = io.BytesIO()
                image.save(image_buffer, format="PNG")
                prepared_image_bytes = image_buffer.getvalue()

                st.image(
                    prepared_image_bytes,
                    caption="Uploaded equation image",
                    use_container_width=True
                )
                st.success("Image uploaded successfully")

            except Exception as e:
                st.error(f"Unable to read image: {e}")

    st.divider()

    st.markdown("### Supported formats")
    st.markdown("- PNG\n- JPG / JPEG\n- PDF documents")
    st.caption("Image limit: 5 MB")
    st.caption("PDF limit: 20 MB")

    st.divider()

    if st.button("Clear workspace", use_container_width=True):
        st.session_state.pop("ocr_result", None)
        st.session_state.pop("source_name", None)
        st.rerun()
    # Clear the old result when the file or PDF page changes
    source_key = (
        (uploaded_file.name, uploaded_file.size, selected_page)
        if uploaded_file else None
    )

    if st.session_state.get("source_key") != source_key:
        st.session_state.pop("ocr_result", None)
        st.session_state["source_key"] = source_key

# --------------------------------------------------
# 6. MAIN WORKSPACE
# --------------------------------------------------

left_col, right_col = st.columns([1, 1], gap="large")

# --------------------------------------------------
# 7. SOURCE IMAGE
# --------------------------------------------------

with left_col:

    html('<div class="section-title">01 &nbsp; Source Document</div>')

    with st.container(border=True):

        if prepared_image_bytes:
            st.image(prepared_image_bytes, use_container_width=True)

            if selected_page:
                st.caption(f"Selected PDF page: {selected_page}")
            else:
                st.caption("Uploaded image")

        else:
            html("""
            <div style="text-align:center; padding:65px 15px; background:#F8FAFC; border-radius:12px;">
                <div style="font-size:45px;">📄</div>
                <h4 style="color:#334155;">No document selected</h4>
                <p style="color:#64748B;">Upload an image or PDF using the sidebar.</p>
            </div>
            """)

    extract_clicked = st.button(
        "✦  Extract LaTeX",
        type="primary",
        use_container_width=True,
        disabled=prepared_image_bytes is None
    )

# --------------------------------------------------
# 8. OPENAI OCR PROCESSING
# --------------------------------------------------

if extract_clicked and prepared_image_bytes:

    with st.spinner("AI is analyzing your document..."):

        try:
            encoded_image = base64.b64encode(prepared_image_bytes).decode("utf-8")

            prompt = """
You are an expert mathematical OCR system.

Extract all mathematical equations visible in this image.

Follow these instructions:

- Return only valid LaTeX source code.
- Do not include explanations or additional text.
- Do not add dollar signs around the LaTeX.
- Do not simplify the equations.
- Do not add documentclass or packages.
- Preserve all mathematical symbols and structures.
- If multiple equations are present, extract all of them.
- Separate multiple equations using appropriate LaTeX
  line breaks or aligned environments.
"""

            response = client.responses.create(
                model=model_name,
                input=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "input_text", "text": prompt},
                            {
                                "type": "input_image",
                                "image_url": "data:image/png;base64," + encoded_image,
                                "detail": "high"
                            }
                        ]
                    }
                ]
            )

            latex_result = response.output_text.strip()

            if not latex_result:
                st.error("No LaTeX was returned. Try another document.")

            else:
                # Strip markdown code fences if the model added them
                if latex_result.startswith("```"):
                    latex_result = (
                        latex_result
                        .split("\n", 1)[-1]
                        .rsplit("```", 1)[0]
                        .strip()
                    )

                st.session_state["ocr_result"] = latex_result
                st.session_state["source_name"] = uploaded_file.name
                st.success("Equation successfully extracted!")

        except Exception as e:
            st.error(f"Processing failed: {e}")

# --------------------------------------------------
# 9. LATEX OUTPUT
# --------------------------------------------------

with right_col:

    html('<div class="section-title">02 &nbsp; LaTeX Output</div>')

    with st.container(border=True):

        if "ocr_result" in st.session_state:

            latex_code = st.session_state["ocr_result"]

            st.caption("EXTRACTED LATEX CODE")
            st.code(latex_code, language="latex")

            st.download_button(
                "↓  Download LaTeX",
                data=latex_code,
                file_name="equation.tex",
                mime="text/plain",
                use_container_width=True
            )

        else:
            html("""
            <div style="text-align:center; padding:65px 15px; background:#F8FAFC; border-radius:12px;">
                <div style="font-size:45px;">⌨️</div>
                <h4 style="color:#334155;">Your LaTeX will appear here</h4>
                <p style="color:#64748B;">Upload a document and click Extract LaTeX.</p>
            </div>
            """)

# --------------------------------------------------
# 10. MATHEMATICAL PREVIEW
# --------------------------------------------------

if "ocr_result" in st.session_state:

    html('<div class="section-title">03 &nbsp; Mathematical Preview</div>')

    with st.container(border=True):

        latex_code = st.session_state["ocr_result"]

        cleaned_latex = (
            latex_code
            .replace("$$", "")
            .replace(r"\[", "")
            .replace(r"\]", "")
            .replace(r"\(", "")
            .replace(r"\)", "")
            .strip()
        )

        # Multiple lines separated by \\ need an environment to render
        if r"\begin{" not in cleaned_latex and r"\\" in cleaned_latex:
            cleaned_latex = (
                r"\begin{aligned}" + "\n" + cleaned_latex + "\n" + r"\end{aligned}"
            )

        html("""
        <div style="color:#111827; font-weight:600; font-size:13px; margin-bottom:15px;">
            RENDERED EQUATION
        </div>
        """)

        try:
            st.latex(cleaned_latex)
        except Exception:
            st.warning(
                "Unable to render the equation. "
                "Please check the extracted LaTeX code."
            )

# --------------------------------------------------
# 11. FOOTER
# --------------------------------------------------

st.markdown("---")

footer1, footer2 = st.columns(2)

with footer1:
    st.caption("© 2026 EquationAI | AI-powered Mathematical OCR")

with footer2:
    html(
        "<div style='text-align:right; color:#64748B; font-size:12px;'>"
        "Built with Python, Streamlit & OpenAI</div>"
    )