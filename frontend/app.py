"""
AI效率工具箱 — Streamlit 前端
默认使用阿里云千问 (qwen-max)
"""
import streamlit as st
import requests
import json
import pandas as pd
from typing import Optional

# ==================== Config ====================
API_BASE = "http://localhost:8000"

st.set_page_config(page_title="🤖 AI效率工具箱", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

if "token" not in st.session_state:
    st.session_state.token = None
    st.session_state.username = None
    st.session_state.is_admin = False


def api(method: str, path: str, **kwargs) -> Optional[requests.Response]:
    headers = kwargs.pop("headers", {})
    if st.session_state.token:
        headers["Authorization"] = f"Bearer {st.session_state.token}"
    try:
        return requests.request(method, f"{API_BASE}{path}", headers=headers, timeout=120, **kwargs)
    except requests.ConnectionError:
        st.error("❌ 无法连接后端服务，请确认 backend 已启动")
        return None


def login(username: str, password: str):
    resp = requests.post(f"{API_BASE}/api/auth/login", data={"username": username, "password": password})
    if resp.status_code == 200:
        data = resp.json()
        st.session_state.token = data["access_token"]
        st.session_state.username = data["username"]
        st.session_state.is_admin = data["is_admin"]
        st.rerun()
    else:
        st.error(f"登录失败: {resp.json().get('detail', '未知错误')}")


def register(username: str, password: str, display_name: str = ""):
    resp = requests.post(f"{API_BASE}/api/auth/register", json={"username": username, "password": password, "display_name": display_name})
    if resp.status_code == 200:
        data = resp.json()
        st.session_state.token = data["access_token"]
        st.session_state.username = data["username"]
        st.session_state.is_admin = data["is_admin"]
        st.rerun()
    else:
        st.error(f"注册失败: {resp.json().get('detail', '未知错误')}")


def logout():
    st.session_state.token = None
    st.session_state.username = None
    st.session_state.is_admin = False
    st.rerun()


def show_usage(resp_json: dict):
    usage = resp_json.get("usage", {})
    if usage:
        col1, col2, col3 = st.columns(3)
        col1.metric("🔤 Token消耗", f"{usage.get('tokens', 0):,}")
        col2.metric("⏱️ 响应时间", f"{usage.get('latency_ms', 0):,}ms")
        col3.metric("🤖 模型", usage.get("model", "N/A"))


def model_selector(key: str):
    """统一的模型选择器，只显示千问模型。"""
    model_options = ["qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"]
    return st.selectbox("模型", model_options, index=0, key=key)


# ==================== Login Page ====================

def page_login():
    st.markdown("# 🤖 AI效率工具箱")
    st.markdown("### 企业内部AI多工具集合平台 · 千问驱动")
    st.markdown("---")
    tab_login, tab_register = st.tabs(["登录", "注册"])
    with tab_login:
        with st.form("login_form"):
            username = st.text_input("用户名")
            password = st.text_input("密码", type="password")
            if st.form_submit_button("登录", use_container_width=True) and username and password:
                login(username, password)
    with tab_register:
        with st.form("register_form"):
            new_user = st.text_input("用户名", key="reg_user")
            new_display = st.text_input("显示名称", key="reg_display")
            new_pass = st.text_input("密码", type="password", key="reg_pass")
            new_pass2 = st.text_input("确认密码", type="password", key="reg_pass2")
            if st.form_submit_button("注册", use_container_width=True):
                if not new_user or not new_pass:
                    st.error("请填写用户名和密码")
                elif new_pass != new_pass2:
                    st.error("两次密码不一致")
                else:
                    register(new_user, new_pass, new_display)


# ==================== 会议纪要 ====================

def page_meeting():
    st.header("📋 会议纪要整理")
    st.caption("粘贴语音转文字文本，AI自动提取待办事项、决策点、责任人")
    transcript = st.text_area("粘贴会议转录文本", height=300, placeholder="将会议录音转文字的内容粘贴在这里...")
    model = model_selector("meeting_model")
    if st.button("🚀 开始整理", type="primary", use_container_width=True):
        if not transcript.strip():
            st.warning("请先输入会议内容")
            return
        with st.spinner("千问正在分析会议内容..."):
            resp = api("POST", "/api/tools/meeting", json={"transcript": transcript, "model": model})
            if resp and resp.status_code == 200:
                data = resp.json()
                st.markdown("### 📊 整理结果")
                st.markdown(data["result"])
                st.divider()
                show_usage(data)
            elif resp:
                st.error(f"处理失败: {resp.json().get('detail', '未知错误')}")


# ==================== 邮件生成 ====================

def page_email():
    st.header("📧 邮件生成器")
    st.caption("输入关键词和场景，千问生成专业商务邮件")
    keywords = st.text_area("邮件场景/关键词", height=120, placeholder="例如：催供应商交货，语气严厉")
    col1, col2 = st.columns(2)
    with col1:
        recipient = st.text_input("收件人（可选）", placeholder="XX公司采购部")
        language = st.selectbox("语言", ["中文", "English", "日本語", "한국어"])
    with col2:
        tone = st.text_input("语气风格（可选）", placeholder="如：严厉、正式、亲切")
    model = model_selector("email_model")
    if st.button("✉️ 生成邮件", type="primary", use_container_width=True):
        if not keywords.strip():
            st.warning("请先输入邮件场景关键词")
            return
        with st.spinner("千问正在撰写邮件..."):
            resp = api("POST", "/api/tools/email", json={"keywords": keywords, "recipient": recipient, "language": language, "tone": tone, "model": model})
            if resp and resp.status_code == 200:
                data = resp.json()
                st.markdown("### ✉️ 生成结果")
                st.markdown(data["result"])
                st.divider()
                show_usage(data)
            elif resp:
                st.error(f"生成失败: {resp.json().get('detail', '未知错误')}")


# ==================== 数据清洗 ====================

def page_data_clean():
    st.header("🧹 数据清洗助手")
    st.caption("上传CSV文件，千问自动检测数据问题并生成清洗代码")
    uploaded = st.file_uploader("上传CSV文件", type=["csv"])
    model = model_selector("data_model")
    if uploaded and st.button("🔍 分析数据", type="primary", use_container_width=True):
        with st.spinner("千问正在分析数据质量..."):
            files = {"file": (uploaded.name, uploaded.getvalue(), "text/csv")}
            resp = api("POST", "/api/tools/data-clean", files=files, data={"model": model})
            if resp and resp.status_code == 200:
                data = resp.json()
                st.markdown(f"### 📊 数据概览: {data['row_count']} 行 × {data['col_count']} 列")
                if data.get("data_preview"):
                    with st.expander("📋 数据预览（前10行）"):
                        st.dataframe(pd.DataFrame(data["data_preview"]))
                st.markdown("### 🧹 AI分析与清洗方案")
                st.markdown(data["result"])
                st.divider()
                show_usage(data)
            elif resp:
                st.error(f"分析失败: {resp.json().get('detail', '未知错误')}")


# ==================== FAQ回复 ====================

def page_faq():
    st.header("💬 FAQ智能回复")
    st.caption("粘贴客户问题，千问基于知识库生成专业回复草稿")
    question = st.text_area("客户问题", height=150, placeholder="例如：我上周买的商品还没到，你们物流怎么回事？")
    with st.expander("📚 自定义知识库（可选，不填使用默认）"):
        kb_input = st.text_area("知识库内容（JSON格式）", height=200, placeholder='[\n  {"q": "退货政策", "a": "7天无理由退换..."}\n]')
    model = model_selector("faq_model")
    if st.button("💬 生成回复", type="primary", use_container_width=True):
        if not question.strip():
            st.warning("请先输入客户问题")
            return
        kb = None
        if kb_input.strip():
            try:
                kb = json.loads(kb_input)
            except json.JSONDecodeError:
                st.error("知识库JSON格式错误")
                return
        with st.spinner("千问正在生成回复..."):
            payload = {"question": question, "model": model}
            if kb:
                payload["knowledge_base"] = kb
            resp = api("POST", "/api/tools/faq", json=payload)
            if resp and resp.status_code == 200:
                data = resp.json()
                st.markdown("### 💬 回复草稿")
                st.markdown(data["result"])
                st.divider()
                show_usage(data)
            elif resp:
                st.error(f"生成失败: {resp.json().get('detail', '未知错误')}")


# ==================== 使用统计 ====================

def page_stats():
    st.header("📊 使用统计")
    if not st.session_state.is_admin:
        st.warning("需要管理员权限")
        return
    days = st.slider("统计周期（天）", 1, 90, 30)
    resp = api("GET", f"/api/admin/usage/summary?days={days}")
    if not resp or resp.status_code != 200:
        st.error("获取统计数据失败")
        return
    data = resp.json()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📞 总调用", f"{data['total_calls']:,}")
    col2.metric("🔤 总Token", f"{data['total_tokens']:,}")
    col3.metric("💰 费用(USD)", f"${data['total_cost_usd']:.4f}")
    col4.metric("⏱️ 平均延迟", f"{data['avg_latency_ms']:,}ms")
    if data.get("by_tool"):
        st.subheader("🔧 按工具统计")
        df_tool = pd.DataFrame(data["by_tool"])
        col1, col2 = st.columns(2)
        with col1:
            st.bar_chart(df_tool.set_index("tool")["calls"])
        with col2:
            st.dataframe(df_tool, use_container_width=True)
    if data.get("by_user"):
        st.subheader("👤 按用户统计")
        st.dataframe(pd.DataFrame(data["by_user"]), use_container_width=True)
    st.subheader("📜 最近调用")
    resp2 = api("GET", "/api/admin/usage/recent?limit=30")
    if resp2 and resp2.status_code == 200 and resp2.json():
        st.dataframe(pd.DataFrame(resp2.json()), use_container_width=True)


# ==================== 设置 ====================

def page_settings():
    st.header("⚙️ 设置")
    tab_keys, tab_profile = st.tabs(["API Key管理", "个人信息"])
    with tab_keys:
        st.subheader("🔑 API Key 管理")
        with st.form("add_key"):
            col1, col2 = st.columns(2)
            with col1:
                provider = st.selectbox("提供商", ["custom", "openai", "anthropic"])
                api_key = st.text_input("API Key", type="password")
            with col2:
                base_url = st.text_input("Base URL（可选）")
                model_name = st.text_input("默认模型（可选）", placeholder="qwen-max")
            is_default = st.checkbox("设为默认")
            if st.form_submit_button("➕ 添加", use_container_width=True):
                if api_key:
                    resp = api("POST", "/api/auth/api-keys", json={"provider": provider, "api_key": api_key, "base_url": base_url, "model_name": model_name, "is_default": is_default})
                    if resp and resp.status_code == 200:
                        st.success("✅ 添加成功")
                        st.rerun()
                    elif resp:
                        st.error(f"添加失败: {resp.text}")
                else:
                    st.warning("请输入API Key")
        resp = api("GET", "/api/auth/api-keys")
        if resp and resp.status_code == 200:
            for k in resp.json():
                col1, col2, col3 = st.columns([3, 2, 1])
                col1.write(f"**{k['provider']}** — `{k['api_key_masked']}`")
                col2.write(f"模型: {k['model_name'] or '默认'} {'⭐' if k['is_default'] else ''}")
                if col3.button("🗑️", key=f"del_{k['id']}"):
                    api("DELETE", f"/api/auth/api-keys/{k['id']}")
                    st.rerun()
    with tab_profile:
        resp = api("GET", "/api/auth/me")
        if resp and resp.status_code == 200:
            me = resp.json()
            st.write(f"**用户名**: {me['username']}")
            st.write(f"**显示名**: {me['display_name']}")
            st.write(f"**管理员**: {'是' if me['is_admin'] else '否'}")


# ==================== Main ====================

def main():
    if not st.session_state.token:
        page_login()
        return
    with st.sidebar:
        st.markdown(f"### 👤 {st.session_state.username}")
        st.markdown("---")
        page = st.radio("导航", ["📋 会议纪要", "📧 邮件生成", "🧹 数据清洗", "💬 FAQ回复", "📊 使用统计", "⚙️ 设置"], label_visibility="collapsed")
        st.markdown("---")
        if st.button("🚪 退出登录", use_container_width=True):
            logout()
    if page == "📋 会议纪要": page_meeting()
    elif page == "📧 邮件生成": page_email()
    elif page == "🧹 数据清洗": page_data_clean()
    elif page == "💬 FAQ回复": page_faq()
    elif page == "📊 使用统计": page_stats()
    elif page == "⚙️ 设置": page_settings()


if __name__ == "__main__":
    main()
