import streamlit as st

st.set_page_config(
    page_title="檔案內容顯示工具",
    page_icon="📄",
    layout="wide"
)

# 隱藏 Streamlit 預設訊息
hide_streamlit_style = """
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header {visibility: hidden;}
</style>
"""
st.markdown(hide_streamlit_style, unsafe_allow_html=True)

st.title("📄 網頁版檔案內容顯示工具")

# 上傳檔案
uploaded_file = st.file_uploader("選擇檔案", type=["txt", "log", "ini", "cfg"])

if uploaded_file is not None:
    try:
        content = uploaded_file.read().decode("utf-8", errors="ignore")
    except Exception:
        content = uploaded_file.read().decode("big5", errors="ignore")

    st.subheader("檔案內容")
    st.text_area("Content", content, height=400)

    # 搜尋功能
    search_word = st.text_input("搜尋關鍵字")
    if search_word:
        lines = content.splitlines()
        matches = [line for line in lines if search_word in line]
        st.subheader(f"搜尋結果 ({len(matches)} 行)")
        st.text_area("Search Result", "\n".join(matches), height=200)

    # 資料處理示範
    if st.button("轉成大寫"):
        st.subheader("處理後內容（全部大寫）")
        st.text_area("Processed Content", content.upper(), height=400)
