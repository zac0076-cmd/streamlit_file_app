import streamlit as st
import PyPDF2
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# =====================
# 頁面設定與隱藏 UI
# =====================
st.set_page_config(
    page_title="多功能檔案與手冊搜尋工具",
    page_icon="📄",
    layout="wide"
)

hide_streamlit_style = """
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
</style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

st.title("📄 多功能檔案顯示 + 操作手冊智能搜尋工具")

# =====================
# 上傳檔案
# =====================
uploaded_file = st.file_uploader("選擇檔案", type=["txt", "log", "ini", "cfg", "pdf"])

if uploaded_file is None:
    st.info("請上傳 txt / log / ini / cfg / pdf 檔案")
    st.stop()

# =====================
# 選擇模式
# =====================
mode = st.selectbox(
    "選擇功能模式",
    ["顯示文字檔內容", "搜尋文字檔關鍵字", "文字檔轉大寫", "PDF 操作手冊智能搜尋"]
)


# ==================================
# 文字檔處理邏輯（txt / log / ini）
# ==================================
def read_text_file(file):
    try:
        return file.read().decode("utf-8", errors="ignore")
    except:
        return file.read().decode("big5", errors="ignore")


if uploaded_file.type != "application/pdf":
    # 文字檔模式
    content = read_text_file(uploaded_file)

    if mode == "顯示文字檔內容":
        st.subheader("📄 檔案內容")
        st.text_area("Content", content, height=400)

    elif mode == "搜尋文字檔關鍵字":
        st.subheader("🔎 搜尋關鍵字")
        keyword = st.text_input("輸入關鍵字")
        if keyword:
            lines = content.splitlines()
            matches = [line for line in lines if keyword in line]
            st.write(f"找到 {len(matches)} 行")
            st.text_area("Search Result", "\n".join(matches), height=300)

    elif mode == "文字檔轉大寫":
        st.subheader("🔠 全部轉大寫")
        st.text_area("Processed", content.upper(), height=400)

    st.stop()

# =====================
# PDF 手冊搜尋功能
# =====================

def load_pdf_sections(file_bytes):
    """
    拆 PDF → 逐頁逐行讀取 → 以「結尾是 ？ 或 ? 的行」當作一個段落的開頭，
    把接下來的說明文字併在一起，直到下一個問句行為止。
    """
    reader = PyPDF2.PdfReader(file_bytes)

    # 先把所有行平鋪展開，保留 page 資訊
    all_lines = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = page.extract_text()
        if not text:
            continue
        for raw in text.split("\n"):
            line = raw.strip()
            if len(line) < 2:
                continue
            all_lines.append({"page": page_num, "text": line})

    sections = []
    current_section = None

    for item in all_lines:
        page = item["page"]
        text = item["text"]

        # 判斷是否為「問句行」（結尾為 ？ 或 ?）
        is_question_line = text.endswith("？") or text.endswith("?")

        if is_question_line:
            # 如果之前有累積中的段落，先收起來
            if current_section is not None:
                sections.append(current_section)

            # 開一個新的段落，從這個問句開始
            current_section = {
                "page": page,      # 以問句所在頁為主
                "text": text       # 先放標題這行
            }
        else:
            # 普通說明文字：接在目前段落後面
            if current_section is not None:
                current_section["text"] += "\n" + text
            else:
                # 沒有任何問句就有文字（前言之類），可以選擇：
                # 1) 忽略 (現在做法)
                # 2) 或另外存成一個段落
                pass

    # 迴圈結束後，記得把最後一個段落收起來
    if current_section is not None:
        sections.append(current_section)

    # 用整個段落文字做 TF-IDF
    corpus = [s["text"] for s in sections]
    vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 3))
    matrix = vectorizer.fit_transform(corpus)

    return sections, vectorizer, matrix


def search_manual(query, sections, vectorizer, matrix, top_k=5):
    q_vec = vectorizer.transform([query])
    sims = cosine_similarity(q_vec, matrix)[0]

    idx_sorted = sims.argsort()[::-1]

    results = []
    for i in idx_sorted[:top_k]:
        if sims[i] <= 0:
            continue
        results.append((sections[i], float(sims[i])))
    return results


# =====================
# PDF 模式主流程
# =====================
if mode == "PDF 操作手冊智能搜尋":
    st.subheader("📘 操作手冊智能搜尋")

    with st.spinner("正在處理 PDF 並建立索引..."):
        sections, vectorizer, matrix = load_pdf_sections(uploaded_file)

    query = st.text_input("輸入你的問題，例如：解除手機的配對")

    if query:
        results = search_manual(query, sections, vectorizer, matrix, top_k=5)

        st.markdown("---")
        st.subheader("搜尋結果")

        if not results:
            st.write("❗ 沒找到相關內容，換個說法或關鍵字試試看")
        else:
            for sec, score in results:
                st.markdown(
                    f"📄 **第 {sec['page']} 頁**（相似度：{score:.3f}）\n\n"
                    f"{sec['text']}"
                )
                st.markdown("---")
