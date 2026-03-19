import streamlit as st
from PyPDF2 import PdfReader
# import docx
# import pptx
import openpyxl
import csv
import io
from groq import Groq

GROQ_API_KEY = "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" 

# ---------------------------------------------------------------------------
# reading files
# ---------------------------------------------------------------------------

def read_pdf(file):
    text = ""
    try:
        for page in PdfReader(file).pages:
            chunk = page.extract_text()
            if chunk:
                text += chunk + "\n"
    except Exception as e:
        st.warning(f"Couldn't read {file.name} — {e}")
    return text


# def read_docx(file):
#     text = ""
#     try:
#         doc = docx.Document(file)
#         for p in doc.paragraphs:
#             if p.text.strip():
#                 text += p.text + "\n"
#         for table in doc.tables:
#             for row in table.rows:
#                 line = " | ".join(c.text.strip() for c in row.cells)
#                 if line.strip():
#                     text += line + "\n"
#     except Exception as e:
#         st.warning(f"Couldn't read {file.name} — {e}")
#     return text


# def read_pptx(file):
#     text = ""
#     try:
#         prs = pptx.Presentation(file)
#         for i, slide in enumerate(prs.slides):
#             text += f"\n[Slide {i+1}]\n"
#             for shape in slide.shapes:
#                 if hasattr(shape, "text") and shape.text.strip():
#                     text += shape.text + "\n"
#     except Exception as e:
#         st.warning(f"Couldn't read {file.name} — {e}")
#     return text


def read_xlsx(file):
    text = ""
    try:
        wb = openpyxl.load_workbook(file, data_only=True)
        for sheet in wb.worksheets:
            text += f"\n[{sheet.title}]\n"
            for row in sheet.iter_rows(values_only=True):
                line = " | ".join(str(v) for v in row if v is not None)
                if line.strip():
                    text += line + "\n"
    except Exception as e:
        st.warning(f"Couldn't read {file.name} — {e}")
    return text


def read_csv(file):
    text = ""
    try:
        content = file.read().decode("utf-8", errors="ignore")
        for row in csv.reader(io.StringIO(content)):
            line = " | ".join(c.strip() for c in row if c.strip())
            if line:
                text += line + "\n"
    except Exception as e:
        st.warning(f"Couldn't read {file.name} — {e}")
    return text


def read_txt(file):
    try:
        return file.read().decode("utf-8", errors="ignore")
    except Exception as e:
        st.warning(f"Couldn't read {file.name} — {e}")
        return ""


def extract_text(files):
    combined = ""
    for file in files:
        name = file.name.lower()
        if name.endswith(".pdf"):
            combined += read_pdf(file)
        # elif name.endswith(".docx"):
        #     combined += read_docx(file)
        # elif name.endswith(".pptx"):
        #     combined += read_pptx(file)
        elif name.endswith(".xlsx") or name.endswith(".xls"):
            combined += read_xlsx(file)
        elif name.endswith(".csv"):
            combined += read_csv(file)
        elif name.endswith((".txt", ".md", ".tex")):
            combined += read_txt(file)
        else:
            st.sidebar.warning(f"Skipped {file.name} (unsupported format)")
        combined += "\n\n"
    return combined


# ---------------------------------------------------------------------------
# talking to groq
# ---------------------------------------------------------------------------

def ask(context, question, history):
    client = Groq(api_key=GROQ_API_KEY)

    messages = [
        {
            "role": "system",
            "content": (
                "You're a study assistant helping someone understand their documents. "
                "Answer clearly and naturally — like a knowledgeable friend, not a textbook. "
                "Stick to what's in the documents. If something isn't there, just say so. "
                "For research papers, focus on findings. For textbooks, be educational. "
                "Keep it conversational but accurate."
            )
        },
        {
            "role": "user",
            "content": f"Here are the documents I uploaded:\n\n{context}\n\n---"
        },
        {
            "role": "assistant",
            "content": "Got it, I've read through everything. What do you want to know?"
        }
    ]

    for turn in history[:-1]:
        messages.append({"role": "user", "content": turn["question"]})
        messages.append({"role": "assistant", "content": turn["answer"]})

    messages.append({"role": "user", "content": question})

    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        temperature=0.4,
        max_tokens=1024,
    )
    return resp.choices[0].message.content


# ---------------------------------------------------------------------------
# the actual app
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Study Assistant", layout="wide", page_icon="📖")

st.title("📖 The Silent Academic Assistant")
st.markdown(
    "<p style='font-size:18px; color:gray;'>Wonders of AI &mdash; Hackathon Prototype</p>",
    unsafe_allow_html=True
)
st.caption("Upload your notes, papers, or textbooks — then just ask questions.")

with st.sidebar:
    st.markdown("### your documents")
    st.caption("pdf · xlsx · csv · txt · md · tex")

    files = st.file_uploader(
        "drop files here",
        accept_multiple_files=True,
        type=["pdf", "xlsx", "xls", "csv", "txt", "md", "tex"],
        label_visibility="collapsed"
    )

    load_btn = st.button("load documents", use_container_width=True)

    if "text" in st.session_state:
        words = len(st.session_state.text.split())
        st.success(f"ready — ~{words:,} words loaded")

    st.markdown("---")
    if st.button("clear everything", use_container_width=True):
        st.session_state.clear()
        st.rerun()

# load documents
if load_btn:
    if not files:
        st.sidebar.warning("add some files first")
    else:
        with st.spinner("reading your files..."):
            text = extract_text(files)
        if text.strip():
            st.session_state.text = text
            st.session_state.history = []
            st.rerun()
        else:
            st.sidebar.error("couldn't pull any text from those files — are they scanned images?")

# show chat history
if "history" in st.session_state and st.session_state.history:
    for turn in st.session_state.history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            st.write(turn["answer"])

# question box
if "text" in st.session_state:
    question = st.chat_input("ask anything about your documents...")
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner(""):
                try:
                    context = " ".join(st.session_state.text.split()[:6000])
                    if "history" not in st.session_state:
                        st.session_state.history = []
                    st.session_state.history.append({"question": question, "answer": ""})
                    answer = ask(context, question, st.session_state.history)
                    st.session_state.history[-1]["answer"] = answer
                    st.write(answer)
                except Exception as e:
                    st.error(f"ran into an issue: {e}")
else:
    st.markdown("---")
    st.markdown("#### no documents loaded yet")
    st.write("upload something from the sidebar and hit **load documents** to get started.")