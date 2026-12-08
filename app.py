import sqlite3
from datetime import date, datetime
from calendar import monthrange

import pandas as pd
import streamlit as st

# ============================================================
# MoneyMind - Personal Finance Manager
# MVP built with Streamlit + SQLite
# Run: streamlit run app.py
# ============================================================

st.set_page_config(
    page_title="MoneyMind | Tài chính cá nhân",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_NAME = "moneymind.db"

# ----------------------------- Styling -----------------------------
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&display=swap');
    html, body, [class*="css"] { font-family: 'Be Vietnam Pro', sans-serif; }
    .stApp { background: #f5f7fb; }
    [data-testid="stSidebar"] { background: #101d36; }
    [data-testid="stSidebar"] * { color: #f4f7ff !important; }
    .hero {
        background: linear-gradient(115deg, #142746, #176b63);
        padding: 26px 30px; border-radius: 18px; color: white;
        margin-bottom: 20px;
    }
    .hero h1 { color: white; margin: 0; font-size: 32px; }
    .hero p { color: #d9eee9; margin: 6px 0 0 0; }
    .metric-card {
        background: white; padding: 18px 20px; border-radius: 15px;
        border: 1px solid #e8edf4; box-shadow: 0 3px 12px rgba(20,39,70,.04);
        min-height: 115px;
    }
    .metric-label { color: #68758a; font-size: 13px; }
    .metric-value { color: #172b4d; font-size: 25px; font-weight: 800; margin-top: 7px; }
    .metric-note { color: #8490a3; font-size: 12px; margin-top: 3px; }
    .section-title { color: #172b4d; font-weight: 800; font-size: 20px; margin: 8px 0 12px; }
    .insight {
        background: #e9f6f2; border-left: 5px solid #18866f;
        border-radius: 10px; padding: 14px 16px; color: #174f46;
    }
    .warning {
        background: #fff4df; border-left: 5px solid #e6a23c;
        border-radius: 10px; padding: 14px 16px; color: #76501a;
    }
    div[data-testid="stMetric"] {
        background: white; border: 1px solid #e8edf4;
        padding: 14px; border-radius: 14px;
    }
    .small-muted { color: #78859a; font-size: 12px; }
</style>
""", unsafe_allow_html=True)


# ----------------------------- Database -----------------------------
def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trans_date TEXT NOT NULL,
                trans_type TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                amount REAL NOT NULL,
                account TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month TEXT NOT NULL,
                category TEXT NOT NULL,
                limit_amount REAL NOT NULL,
                UNIQUE(month, category)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                saved_amount REAL NOT NULL DEFAULT 0,
                target_date TEXT
            )
        """)
        conn.commit()


def query_df(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def money(value):
    return f"{value:,.0f} ₫".replace(",", ".")


init_db()

INCOME_CATEGORIES = ["Lương", "Thưởng", "Kinh doanh", "Đầu tư", "Quà tặng", "Thu nhập khác"]
EXPENSE_CATEGORIES = [
    "Ăn uống", "Di chuyển", "Mua sắm", "Nhà ở", "Hóa đơn", "Giải trí",
    "Sức khỏe", "Giáo dục", "Du lịch", "Gia đình", "Khác"
]
ACCOUNTS = ["Tiền mặt", "Ngân hàng", "Ví điện tử"]


# ----------------------------- Data helpers -----------------------------
def load_transactions(start=None, end=None):
    sql = "SELECT * FROM transactions"
    params = []
    conditions = []
    if start:
        conditions.append("trans_date >= ?")
        params.append(start)
    if end:
        conditions.append("trans_date <= ?")
        params.append(end)
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY trans_date DESC, id DESC"
    return query_df(sql, tuple(params))


def add_transaction(trans_date, trans_type, category, description, amount, account):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO transactions
            (trans_date, trans_type, category, description, amount, account)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (trans_date.isoformat(), trans_type, category, description, float(amount), account),
        )
        conn.commit()


def current_month_range():
    today = date.today()
    first = today.replace(day=1)
    last = today.replace(day=monthrange(today.year, today.month)[1])
    return first.isoformat(), last.isoformat()


def month_transactions(month_value):
    return query_df(
        "SELECT * FROM transactions WHERE substr(trans_date, 1, 7) = ?",
        (month_value,),
    )


def summarize(df):
    if df.empty:
        return 0.0, 0.0, 0.0
    income = float(df.loc[df.trans_type == "Thu nhập", "amount"].sum())
    expense = float(df.loc[df.trans_type == "Chi tiêu", "amount"].sum())
    return income, expense, income - expense


def get_budgets(month_value):
    return query_df("SELECT * FROM budgets WHERE month = ? ORDER BY category", (month_value,))


def get_goals():
    return query_df("SELECT * FROM goals ORDER BY id DESC")


# ----------------------------- Sidebar -----------------------------
st.sidebar.markdown("## 💸 MoneyMind")
st.sidebar.caption("Understand your money. Control your future.")
page = st.sidebar.radio(
    "ĐIỀU HƯỚNG",
    [
        "Tổng quan",
        "Giao dịch",
        "Ngân sách",
        "Mục tiêu tiết kiệm",
        "Trợ lý tài chính AI",
        "Báo cáo",
    ],
)
st.sidebar.markdown("---")
st.sidebar.caption("Phiên bản MVP • Dữ liệu lưu trên SQLite cục bộ")
st.sidebar.caption("Lưu ý: Hãy sao lưu tệp moneymind.db để tránh mất dữ liệu.")


# ----------------------------- Header -----------------------------
st.markdown("""
<div class="hero">
    <h1>MoneyMind</h1>
    <p>Quản lý chi tiêu • Lập kế hoạch tiết kiệm • Hiểu rõ sức khỏe tài chính</p>
</div>
""", unsafe_allow_html=True)

today = date.today()
current_month = today.strftime("%Y-%m")
all_transactions = load_transactions()


# ----------------------------- Dashboard -----------------------------
if page == "Tổng quan":
    st.markdown('<div class="section-title">Tổng quan tài chính</div>', unsafe_allow_html=True)
    selected_month = st.selectbox(
        "Chọn tháng",
        options=pd.period_range(end=today, periods=12, freq="M").astype(str).tolist()[::-1],
        index=0,
    )
    df = month_transactions(selected_month)
    income, expense, net = summarize(df)

    # Current balance is based on all transactions entered into the app.
    total_income, total_expense, total_balance = summarize(all_transactions)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Số dư ước tính</div><div class="metric-value">{money(total_balance)}</div><div class="metric-note">Tổng thu nhập trừ tổng chi tiêu đã nhập</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Thu nhập tháng</div><div class="metric-value">{money(income)}</div><div class="metric-note">Tháng {selected_month}</div></div>', unsafe_allow_html=True)
    with c3:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Chi tiêu tháng</div><div class="metric-value">{money(expense)}</div><div class="metric-note">Tháng {selected_month}</div></div>', unsafe_allow_html=True)
    with c4:
        st.markdown(f'<div class="metric-card"><div class="metric-label">Dòng tiền ròng</div><div class="metric-value">{money(net)}</div><div class="metric-note">Thu nhập - chi tiêu</div></div>', unsafe_allow_html=True)

    left, right = st.columns([1.35, 1])
    with left:
        st.markdown('<div class="section-title">Thu nhập và chi tiêu</div>', unsafe_allow_html=True)
        if not df.empty:
            chart_df = pd.DataFrame({
                "Loại": ["Thu nhập", "Chi tiêu"],
                "Số tiền": [income, expense],
            })
            st.bar_chart(chart_df.set_index("Loại"), use_container_width=True)
        else:
            st.info("Chưa có giao dịch trong tháng này. Hãy thêm giao dịch để xem biểu đồ.")

    with right:
        st.markdown('<div class="section-title">Cơ cấu chi tiêu</div>', unsafe_allow_html=True)
        expense_df = df[df.trans_type == "Chi tiêu"] if not df.empty else pd.DataFrame()
        if not expense_df.empty:
            category_df = expense_df.groupby("category", as_index=False)["amount"].sum()
            st.dataframe(category_df.sort_values("amount", ascending=False).rename(
                columns={"category": "Danh mục", "amount": "Số tiền (VND)"}
            ), use_container_width=True, hide_index=True)
        else:
            st.info("Chưa có dữ liệu chi tiêu.")

    st.markdown('<div class="section-title">Giao dịch gần đây</div>', unsafe_allow_html=True)
    if not all_transactions.empty:
        recent = all_transactions.head(8).copy()
        recent["amount"] = recent.apply(
            lambda r: ("+" if r["trans_type"] == "Thu nhập" else "-") + money(r["amount"]), axis=1
        )
        recent = recent.rename(columns={
            "trans_date": "Ngày", "trans_type": "Loại", "category": "Danh mục",
            "description": "Mô tả", "amount": "Số tiền", "account": "Tài khoản"
        })
        st.dataframe(recent[["Ngày", "Loại", "Danh mục", "Mô tả", "Số tiền", "Tài khoản"]],
                     use_container_width=True, hide_index=True)
    else:
        st.info("Bạn chưa có giao dịch nào.")

    if expense > 0 and income > 0:
        saving_rate = (net / income) * 100
        if saving_rate >= 20:
            st.markdown(f'<div class="insight">🌱 Tỷ lệ dòng tiền còn lại của bạn trong tháng là <b>{saving_rate:.1f}%</b>. Hãy tiếp tục duy trì thói quen quản lý tài chính tốt.</div>', unsafe_allow_html=True)
        elif saving_rate >= 0:
            st.markdown(f'<div class="warning">💡 Tỷ lệ dòng tiền còn lại hiện là <b>{saving_rate:.1f}%</b>. Bạn có thể xem lại các khoản chi linh hoạt để tăng tiết kiệm.</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="warning">⚠️ Chi tiêu đang cao hơn thu nhập trong tháng. Hãy kiểm tra các khoản chi lớn và điều chỉnh ngân sách.</div>', unsafe_allow_html=True)


# ----------------------------- Transactions -----------------------------
elif page == "Giao dịch":
    st.markdown('<div class="section-title">Quản lý giao dịch</div>', unsafe_allow_html=True)
    st.write("Ghi nhận các khoản thu và chi để theo dõi dòng tiền cá nhân.")

    with st.expander("➕ Thêm giao dịch mới", expanded=True):
        with st.form("add_transaction_form", clear_on_submit=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                trans_date = st.date_input("Ngày giao dịch", value=today)
                trans_type = st.selectbox("Loại giao dịch", ["Chi tiêu", "Thu nhập"])
            with col2:
                category_options = EXPENSE_CATEGORIES if trans_type == "Chi tiêu" else INCOME_CATEGORIES
                category = st.selectbox("Danh mục", category_options)
                account = st.selectbox("Nguồn tiền", ACCOUNTS)
            with col3:
                amount = st.number_input("Số tiền (VND)", min_value=0, step=10000, value=0)
                description = st.text_input("Mô tả", placeholder="Ví dụ: Ăn trưa, lương tháng...")
            submitted = st.form_submit_button("Lưu giao dịch", type="primary")
            if submitted:
                if amount <= 0:
                    st.error("Vui lòng nhập số tiền lớn hơn 0.")
                else:
                    add_transaction(trans_date, trans_type, category, description, amount, account)
                    st.success("Đã lưu giao dịch.")
                    st.rerun()

    st.markdown("#### Danh sách giao dịch")
    filter_col1, filter_col2 = st.columns(2)
    with filter_col1:
        filter_type = st.selectbox("Lọc theo loại", ["Tất cả", "Thu nhập", "Chi tiêu"])
    with filter_col2:
        search_text = st.text_input("Tìm theo mô tả hoặc danh mục")

    tx = load_transactions()
    if filter_type != "Tất cả" and not tx.empty:
        tx = tx[tx.trans_type == filter_type]
    if search_text and not tx.empty:
        mask = (
            tx["description"].fillna("").str.contains(search_text, case=False)
            | tx["category"].fillna("").str.contains(search_text, case=False)
        )
        tx = tx[mask]

    if not tx.empty:
        display = tx.rename(columns={
            "id": "ID", "trans_date": "Ngày", "trans_type": "Loại",
            "category": "Danh mục", "description": "Mô tả",
            "amount": "Số tiền (VND)", "account": "Nguồn tiền"
        })
        st.dataframe(display[["ID", "Ngày", "Loại", "Danh mục", "Mô tả", "Số tiền (VND)", "Nguồn tiền"]],
                     use_container_width=True, hide_index=True)
        st.caption("Để xóa giao dịch, nhập ID bên dưới. Thao tác này không thể hoàn tác.")
        delete_id = st.number_input("ID giao dịch cần xóa", min_value=0, step=1, value=0)
        if st.button("🗑️ Xóa giao dịch", disabled=(delete_id == 0)):
            with get_connection() as conn:
                conn.execute("DELETE FROM transactions WHERE id = ?", (int(delete_id),))
                conn.commit()
            st.success("Đã xóa giao dịch nếu ID tồn tại.")
            st.rerun()
    else:
        st.info("Không tìm thấy giao dịch phù hợp.")


# ----------------------------- Budget -----------------------------
elif page == "Ngân sách":
    st.markdown('<div class="section-title">Lập ngân sách chi tiêu</div>', unsafe_allow_html=True)
    selected_month = st.selectbox(
        "Tháng áp dụng",
        options=pd.period_range(end=today, periods=12, freq="M").astype(str).tolist()[::-1],
        index=0,
    )
    with st.expander("➕ Thiết lập ngân sách cho danh mục"):
        with st.form("budget_form"):
            b_category = st.selectbox("Danh mục chi tiêu", EXPENSE_CATEGORIES)
            b_amount = st.number_input("Hạn mức ngân sách (VND)", min_value=0, step=50000)
            save_budget = st.form_submit_button("Lưu ngân sách")
            if save_budget:
                if b_amount <= 0:
                    st.error("Hạn mức phải lớn hơn 0.")
                else:
                    with get_connection() as conn:
                        conn.execute("""
                            INSERT INTO budgets(month, category, limit_amount)
                            VALUES (?, ?, ?)
                            ON CONFLICT(month, category) DO UPDATE SET limit_amount = excluded.limit_amount
                        """, (selected_month, b_category, float(b_amount)))
                        conn.commit()
                    st.success("Đã lưu ngân sách.")
                    st.rerun()

    budgets = get_budgets(selected_month)
    month_df = month_transactions(selected_month)
    month_expenses = month_df[month_df.trans_type == "Chi tiêu"] if not month_df.empty else pd.DataFrame()

    if not budgets.empty:
        total_limit = float(budgets.limit_amount.sum())
        total_spent = float(month_expenses.amount.sum()) if not month_expenses.empty else 0
        m1, m2, m3 = st.columns(3)
        m1.metric("Tổng ngân sách", money(total_limit))
        m2.metric("Đã chi", money(total_spent))
        m3.metric("Còn lại", money(total_limit - total_spent))
        st.markdown("#### Tiến độ theo danh mục")
        for _, b in budgets.iterrows():
            spent = 0.0
            if not month_expenses.empty:
                spent = float(month_expenses.loc[month_expenses.category == b.category, "amount"].sum())
            ratio = spent / float(b.limit_amount) if b.limit_amount else 0
            st.write(f"**{b.category}** — {money(spent)} / {money(float(b.limit_amount))}")
            st.progress(min(ratio, 1.0))
            if ratio >= 1:
                st.error("Bạn đã vượt ngân sách ở danh mục này.")
            elif ratio >= 0.8:
                st.warning("Bạn đã sử dụng từ 80% ngân sách trở lên.")
            else:
                st.caption(f"Còn {money(float(b.limit_amount) - spent)}")
        if st.button("Xóa toàn bộ ngân sách của tháng này"):
            with get_connection() as conn:
                conn.execute("DELETE FROM budgets WHERE month = ?", (selected_month,))
                conn.commit()
            st.rerun()
    else:
        st.info("Chưa có ngân sách cho tháng này. Hãy thiết lập hạn mức cho từng danh mục.")


# ----------------------------- Savings goals -----------------------------
elif page == "Mục tiêu tiết kiệm":
    st.markdown('<div class="section-title">Mục tiêu tiết kiệm</div>', unsafe_allow_html=True)
    st.write("Tạo mục tiêu, theo dõi số tiền đã tích lũy và tính số tiền cần tiết kiệm mỗi tháng.")

    with st.expander("🎯 Tạo mục tiêu mới", expanded=True):
        with st.form("goal_form", clear_on_submit=True):
            g_name = st.text_input("Tên mục tiêu", placeholder="Ví dụ: Mua laptop, du lịch...")
            g_target = st.number_input("Số tiền mục tiêu (VND)", min_value=0, step=500000)
            g_saved = st.number_input("Số tiền đã có (VND)", min_value=0, step=100000)
            g_date = st.date_input("Ngày dự kiến hoàn thành", value=date(today.year + 1, today.month, min(today.day, 28)))
            goal_submit = st.form_submit_button("Tạo mục tiêu")
            if goal_submit:
                if not g_name.strip() or g_target <= 0:
                    st.error("Vui lòng nhập tên mục tiêu và số tiền hợp lệ.")
                elif g_saved > g_target:
                    st.error("Số tiền đã có không thể lớn hơn số tiền mục tiêu.")
                else:
                    with get_connection() as conn:
                        conn.execute(
                            "INSERT INTO goals(name, target_amount, saved_amount, target_date) VALUES (?, ?, ?, ?)",
                            (g_name.strip(), float(g_target), float(g_saved), g_date.isoformat()),
                        )
                        conn.commit()
                    st.success("Đã tạo mục tiêu.")
                    st.rerun()

    goals = get_goals()
    if not goals.empty:
        for _, goal in goals.iterrows():
            target = float(goal.target_amount)
            saved = float(goal.saved_amount)
            remaining = max(target - saved, 0)
            progress = min(saved / target, 1) if target else 0
            st.markdown(f"### 🎯 {goal['name']}")
            st.write(f"Đã tiết kiệm **{money(saved)}** / {money(target)}")
            st.progress(progress)
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Còn thiếu", money(remaining))
            col_b.metric("Tiến độ", f"{progress * 100:.1f}%")
            col_c.metric("Ngày mục tiêu", goal.target_date or "Chưa đặt")
            if remaining <= 0:
                st.success("Chúc mừng! Bạn đã hoàn thành mục tiêu.")
            else:
                target_date = date.fromisoformat(goal.target_date) if goal.target_date else today
                months_left = max((target_date.year - today.year) * 12 + target_date.month - today.month, 1)
                st.info(f"Cần tiết kiệm khoảng **{money(remaining / months_left)}/tháng** để đạt mục tiêu đúng hạn (ước tính).")
            with st.expander(f"Cập nhật mục tiêu: {goal['name']}"):
                new_saved = st.number_input(
                    "Tổng số tiền đã tiết kiệm", min_value=0.0, value=saved,
                    step=100000.0, key=f"saved_{int(goal.id)}"
                )
                col_update, col_delete = st.columns(2)
                with col_update:
                    if st.button("Cập nhật", key=f"update_{int(goal.id)}"):
                        with get_connection() as conn:
                            conn.execute("UPDATE goals SET saved_amount = ? WHERE id = ?", (new_saved, int(goal.id)))
                            conn.commit()
                        st.rerun()
                with col_delete:
                    if st.button("Xóa mục tiêu", key=f"delete_goal_{int(goal.id)}"):
                        with get_connection() as conn:
                            conn.execute("DELETE FROM goals WHERE id = ?", (int(goal.id),))
                            conn.commit()
                        st.rerun()
            st.divider()
    else:
        st.info("Bạn chưa tạo mục tiêu tiết kiệm nào.")


# ----------------------------- AI Assistant -----------------------------
elif page == "Trợ lý tài chính AI":
    st.markdown('<div class="section-title">Trợ lý tài chính thông minh</div>', unsafe_allow_html=True)
    st.caption("Bản MVP sử dụng phân tích dữ liệu và quy tắc có sẵn, chưa kết nối mô hình AI bên ngoài.")
    selected_month = st.selectbox(
        "Tháng phân tích",
        options=pd.period_range(end=today, periods=12, freq="M").astype(str).tolist()[::-1],
        index=0,
    )
    df = month_transactions(selected_month)
    income, expense, net = summarize(df)
    expense_df = df[df.trans_type == "Chi tiêu"] if not df.empty else pd.DataFrame()

    st.markdown("#### 🔍 Phân tích chi tiêu")
    if not expense_df.empty:
        by_category = expense_df.groupby("category")["amount"].sum().sort_values(ascending=False)
        top_category = by_category.index[0]
        top_amount = float(by_category.iloc[0])
        share = top_amount / expense * 100 if expense else 0
        st.markdown(
            f'<div class="insight">Danh mục chi tiêu lớn nhất là <b>{top_category}</b>, '
            f'với tổng số tiền <b>{money(top_amount)}</b>, chiếm khoảng <b>{share:.1f}%</b> tổng chi tiêu tháng.</div>',
            unsafe_allow_html=True,
        )
        if income > 0:
            ratio = expense / income * 100
            if ratio > 100:
                st.warning(f"Chi tiêu đang vượt thu nhập khoảng {money(expense - income)}.")
            elif ratio > 80:
                st.warning(f"Bạn đã sử dụng {ratio:.1f}% thu nhập cho chi tiêu. Hãy cân nhắc giảm các khoản chưa thiết yếu.")
            else:
                st.success(f"Chi tiêu đang chiếm {ratio:.1f}% thu nhập trong tháng.")
        st.dataframe(by_category.rename("Tổng chi (VND)").reset_index().rename(columns={"category": "Danh mục"}),
                     use_container_width=True, hide_index=True)
    else:
        st.info("Chưa có dữ liệu chi tiêu trong tháng được chọn.")

    st.markdown("#### 🔮 Dự báo số dư cuối tháng")
    if income > 0 or expense > 0:
        days_in_month = monthrange(int(selected_month[:4]), int(selected_month[5:7]))[1]
        days_elapsed = today.day if selected_month == current_month else days_in_month
        days_elapsed = max(days_elapsed, 1)
        projected_expense = expense / days_elapsed * days_in_month
        projected_net = income - projected_expense
        st.metric("Dòng tiền ròng dự kiến", money(projected_net))
        st.caption("Ước tính đơn giản dựa trên tốc độ chi tiêu trung bình trong tháng; không phải dự báo chắc chắn.")
    else:
        st.info("Cần có giao dịch để thực hiện dự báo.")

    st.markdown("#### 🧮 Mô phỏng kế hoạch")
    sim_col1, sim_col2 = st.columns(2)
    with sim_col1:
        reduce_pct = st.slider("Giảm chi tiêu mỗi tháng (%)", 0, 50, 10)
    with sim_col2:
        months = st.slider("Thời gian mô phỏng (tháng)", 1, 24, 6)
    if expense > 0:
        monthly_saving = expense * reduce_pct / 100
        total_saving = monthly_saving * months
        st.success(
            f"Nếu giảm chi tiêu {reduce_pct}% mỗi tháng, bạn có thể tiết kiệm khoảng "
            f"**{money(monthly_saving)} mỗi tháng** và **{money(total_saving)} trong {months} tháng** "
            "(giả định mức chi tiêu giữ nguyên)."
        )

    st.markdown("#### 💬 Hỏi MoneyMind")
    question = st.text_input("Bạn muốn biết điều gì?", placeholder="Ví dụ: Tháng này tôi chi nhiều nhất vào đâu?")
    if st.button("Phân tích câu hỏi"):
        q = question.lower()
        if not question.strip():
            st.warning("Hãy nhập câu hỏi.")
        elif "nhiều nhất" in q or "danh mục" in q:
            if not expense_df.empty:
                st.info(f"Danh mục chi tiêu nhiều nhất là **{top_category}** với số tiền **{money(top_amount)}**.")
            else:
                st.info("Bạn chưa có dữ liệu chi tiêu trong tháng này.")
        elif "tiết kiệm" in q:
            st.info(f"Trong tháng này, dòng tiền ròng của bạn là **{money(net)}**. Hãy đặt mục tiêu tiết kiệm cố định và theo dõi ngân sách.")
        elif "thu nhập" in q or "chi tiêu" in q:
            st.info(f"Tháng {selected_month}: thu nhập **{money(income)}**, chi tiêu **{money(expense)}**, dòng tiền ròng **{money(net)}**.")
        else:
            st.info("Hiện tại trợ lý MVP hỗ trợ phân tích thu nhập, chi tiêu, danh mục lớn nhất, tiết kiệm và mô phỏng giảm chi. Có thể nâng cấp bằng cách kết nối API AI ở giai đoạn tiếp theo.")


# ----------------------------- Reports -----------------------------
elif page == "Báo cáo":
    st.markdown('<div class="section-title">Báo cáo tài chính</div>', unsafe_allow_html=True)
    period = st.selectbox("Khoảng thời gian", ["6 tháng gần nhất", "12 tháng gần nhất"])
    n_months = 6 if period.startswith("6") else 12
    periods = pd.period_range(end=today, periods=n_months, freq="M")
    rows = []
    for p in periods:
        mdf = month_transactions(str(p))
        inc, exp, balance = summarize(mdf)
        rows.append({"Tháng": str(p), "Thu nhập": inc, "Chi tiêu": exp, "Dòng tiền ròng": balance})
    report = pd.DataFrame(rows)
    st.markdown("#### Thu nhập và chi tiêu theo tháng")
    st.line_chart(report.set_index("Tháng")[["Thu nhập", "Chi tiêu"]], use_container_width=True)
    st.markdown("#### Bảng tổng hợp")
    formatted = report.copy()
    for col in ["Thu nhập", "Chi tiêu", "Dòng tiền ròng"]:
        formatted[col] = formatted[col].apply(money)
    st.dataframe(formatted, use_container_width=True, hide_index=True)

    if not all_transactions.empty:
        csv = all_transactions.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇️ Tải toàn bộ giao dịch (CSV)",
            data=csv,
            file_name="moneymind_transactions.csv",
            mime="text/csv",
        )

st.markdown("---")
st.markdown(
    '<p class="small-muted">MoneyMind MVP • Công cụ hỗ trợ quản lý tài chính cá nhân, không phải dịch vụ tư vấn đầu tư hoặc ngân hàng.</p>',
    unsafe_allow_html=True,
)
