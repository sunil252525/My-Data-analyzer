import io
import re
import urllib.parse
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Unified All-in-One Analytics & Excel Export",
    layout="wide",
)

st.title("📊 Unified All-in-One Analytics Dashboard (Single Page + Excel Ready)")
st.caption(
    "सभी 5 फ़ॉर्मूला इंजन एक ही पेज में: सीधा Excel Copy-Paste (TSV) और एक साथ .xlsx डाउनलोड।"
)

# ================= CONSTANTS & HELPERS =================
SERIES_COLS = ["DB", "SG", "FRBD", "GZBD", "GALI", "DSWR"]
RASHI_MAP = {0: 5, 1: 6, 2: 7, 3: 8, 4: 9, 5: 0, 6: 1, 7: 2, 8: 3, 9: 4}

FAMILY_GROUPS = {
    "Fam_01": ["01", "10", "51", "15", "06", "60", "56", "65"],
    "Fam_02": ["02", "20", "52", "25", "07", "70", "57", "75"],
    "Fam_03": ["03", "30", "53", "35", "08", "80", "58", "85"],
    "Fam_04": ["04", "40", "54", "45", "09", "90", "59", "95"],
    "Fam_11": ["11", "61", "16", "66"],
    "Fam_12": ["12", "21", "62", "26", "17", "71", "67", "76"],
    "Fam_13": ["13", "31", "63", "36", "18", "81", "68", "86"],
    "Fam_14": ["14", "41", "64", "46", "19", "91", "69", "96"],
    "Fam_23": ["23", "32", "73", "37", "28", "82", "78", "87"],
    "Fam_24": ["24", "42", "74", "47", "29", "92", "79", "97"],
}


def get_rashi_digit(d):
    try:
        return RASHI_MAP.get(int(d), int(d))
    except Exception:
        return 0


def get_family(num):
    try:
        if pd.isna(num):
            return []
        num = int(num)
        if not (0 <= num <= 99):
            return []
        d1, d2 = num // 10, num % 10
        r1, r2 = get_rashi_digit(d1), get_rashi_digit(d2)
        fam = set()
        for a, b in [(d1, d2), (d1, r2), (r1, d2), (r1, r2)]:
            fam.add(a * 10 + b)
            fam.add(b * 10 + a)
        return sorted(fam)
    except Exception:
        return []


def get_family_rep(num):
    fam = get_family(num)
    return min(fam) if fam else None


def get_family_members_str(rep):
    if rep is None:
        return "N/A"
    return ", ".join(f"{x:02d}" for x in get_family(rep))


def get_family_group_name(num_str):
    if not num_str or num_str == "XX":
        return "N/A"
    for fam_name, members in FAMILY_GROUPS.items():
        if num_str in members:
            return fam_name
    return "Other"


def get_haruf(num):
    try:
        if pd.isna(num):
            return None, None
        num = int(num)
        if not (0 <= num <= 99):
            return None, None
        return num // 10, num % 10
    except Exception:
        return None, None


def get_haruf_and_rashi_set(num):
    h_i, h_o = get_haruf(num)
    if h_i is None:
        return set()
    return {h_i, h_o, get_rashi_digit(h_i), get_rashi_digit(h_o)}


def get_digit_sum(num):
    try:
        if pd.isna(num):
            return 0
        num = int(num)
        return (num // 10) + (num % 10)
    except Exception:
        return 0


def get_digital_root(num):
    s = get_digit_sum(num)
    return s if s < 10 else (s // 10) + (s % 10)


def get_digit_gap(num):
    try:
        if pd.isna(num):
            return 0
        num = int(num)
        return abs((num // 10) - (num % 10))
    except Exception:
        return 0


def get_signed_diff(val_from, val_to):
    try:
        diff = (int(val_to) - int(val_from)) % 100
        if diff > 50:
            diff -= 100
        return diff
    except Exception:
        return 0


def get_palat(num_val):
    try:
        return f"{int(num_val):02d}"[::-1]
    except Exception:
        return ""


def clean_num_str(val):
    if pd.isna(val) or str(val).strip().lower() in ["xx", "nan", ""]:
        return "XX"
    try:
        return str(int(float(val))).zfill(2)
    except Exception:
        return str(val).strip().zfill(2)


def fmt_rate_line(num_list, rate):
    nums = []
    for n in num_list:
        try:
            nums.append(f"{int(n):02d}")
        except Exception:
            nums.append(str(n))
    return f"{', '.join(nums)} ({rate})" if nums else ""


def check_single_match(mode_id, hist_val, rec_pattern):
    try:
        hist_val = int(hist_val)
        if mode_id == "1":
            return bool(rec_pattern & get_haruf_and_rashi_set(hist_val))
        if mode_id == "2":
            h_i, h_o = get_haruf(hist_val)
            hist_set = {h_i, h_o} if h_i is not None else set()
            return bool(rec_pattern & hist_set)
        if mode_id == "3":
            return hist_val == rec_pattern
        if mode_id == "4":
            return hist_val in rec_pattern
        if mode_id == "5":
            return bool(rec_pattern & set(get_family(hist_val)))
    except Exception:
        return False
    return False


def excel_safe_text(val):
    if pd.isna(val):
        return ""
    s = str(val).replace("\t", " ").replace("\r\n", " ").replace("\n", " ")
    if re.fullmatch(r"\s*\d+(?:\s*,\s*\d+)+\s*", s):
        return " - ".join(p.strip() for p in s.split(","))
    return s


def df_to_tsv(df_in, safe_for_excel=True):
    if df_in is None or df_in.empty:
        return ""
    clean_df = df_in.copy()
    for col in clean_df.columns:
        if safe_for_excel:
            clean_df[col] = clean_df[col].map(excel_safe_text)
        else:
            clean_df[col] = (
                clean_df[col]
                .astype(str)
                .str.replace("\t", " ", regex=False)
                .str.replace("\r\n", " ", regex=False)
                .str.replace("\n", " ", regex=False)
            )
    return clean_df.to_csv(sep="\t", index=False)


def render_excel_copy_box(title, df_in, key_prefix, expanded=False):
    tsv_text = df_to_tsv(df_in, safe_for_excel=True)
    if not tsv_text:
        return
    with st.expander(f"📋 {title} — Excel Copy Box (Copy ➔ Excel Ctrl+V)", expanded=expanded):
        st.caption("दाईं ओर Copy आइकन दबाएँ और Excel/Sheets के किसी सेल में सीधे Ctrl+V करें।")
        st.code(tsv_text, language="text")
        st.text_area(
            "मोबाइल/मैनुअल सिलेक्शन के लिए TSV:",
            value=tsv_text,
            height=110,
            key=f"tsv_{key_prefix}",
        )


def build_xlsx_bytes(sheets_dict):
    """सभी DataFrames को एक .xlsx वर्कबुक में पैक करता है।"""
    out = io.BytesIO()
    engine = None
    for cand in ("openpyxl", "xlsxwriter"):
        try:
            __import__(cand)
            engine = cand
            break
        except ImportError:
            continue
    if engine is None:
        return None
    with pd.ExcelWriter(out, engine=engine) as writer:
        used_names = set()
        for raw_name, frame in sheets_dict.items():
            if frame is None or frame.empty:
                continue
            safe = re.sub(r"[\[\]:*?/\\]", "_", str(raw_name))[:31] or "Sheet"
            base = safe
            i = 1
            while safe in used_names:
                safe = f"{base[:28]}_{i}"
                i += 1
            used_names.add(safe)
            frame.to_excel(writer, sheet_name=safe, index=False)
    out.seek(0)
    return out.getvalue()


def parse_dates_flexible(df_in):
    date_col = next(
        (c for c in df_in.columns if c.strip().lower() in ["date", "tarik", "din", "day"]),
        None,
    )
    if not date_col:
        return df_in, None
    parsed = pd.to_datetime(df_in[date_col], format="%d/%m/%Y", errors="coerce")
    if parsed.isna().mean() > 0.5:
        parsed = pd.to_datetime(df_in[date_col], errors="coerce")
    out = df_in.copy()
    out["_DATE_DT"] = parsed
    return out, date_col


# Cached search engines for Engine 4 (Ditto / Flip / Family)
@st.cache_data(show_spinner=False)
def run_seq_search(df_bytes_key, df_records, cols, date_col, mode_seq_days, mode_type, g_sel):
    df_local = pd.DataFrame(df_records)
    clean_series = df_local[g_sel].dropna().astype(int).tolist()
    if len(clean_series) < mode_seq_days:
        return [], []
    recent_nums = clean_series[-mode_seq_days:]
    if mode_type == "exact":
        patterns = [{int(n)} for n in recent_nums]
    elif mode_type == "flip":
        patterns = [{int(n), int(get_palat(n))} for n in recent_nums]
    else:
        patterns = [set(get_family(n)) for n in recent_nums]

    matched = []
    seen = set()
    for col in cols:
        col_vals = df_local[col].tolist()
        for i in range(len(col_vals) - len(recent_nums)):
            target_idx = i + len(recent_nums)
            if (col, target_idx) in seen:
                continue
            sub_seq = col_vals[i:target_idx]
            if any(pd.isna(v) for v in sub_seq):
                continue
            sub_int = [int(v) for v in sub_seq]
            if all(sub_int[d] in patterns[d] for d in range(len(recent_nums))):
                nxt = col_vals[target_idx]
                if pd.notna(nxt):
                    rec_date = (
                        df_local.loc[target_idx, date_col]
                        if date_col and date_col in df_local.columns
                        else f"Row #{target_idx}"
                    )
                    matched.append(
                        {
                            "तारीख / रो": rec_date,
                            "गेम": col,
                            "सटीक लड़ी": str(sub_int),
                            "Next Result": int(nxt),
                        }
                    )
                    seen.add((col, target_idx))
    return matched, recent_nums


# ================= FILE UPLOAD =================
uploaded_file = st.file_uploader(
    "📂 अपनी CSV फ़ाइल यहाँ अपलोड करें (सभी टैब्स एक साथ चलेंगे)",
    type=["csv"],
    key="unified_csv_uploader",
)

if uploaded_file is None:
    st.info("ऊपर CSV फ़ाइल अपलोड करें। उसके बाद सभी फ़ॉर्मूले एक ही पेज में दिखेंगे।")
    st.stop()

raw_df = pd.read_csv(uploaded_file)
raw_df.columns = raw_df.columns.str.strip()
df, date_col = parse_dates_flexible(raw_df)

available_cols = [c for c in SERIES_COLS if c in df.columns]
if not available_cols:
    st.error("CSV में DB, SG, FRBD, GZBD, GALI, DSWR में से कोई कॉलम नहीं मिला।")
    st.stop()

for c in available_cols:
    df[c] = pd.to_numeric(df[c], errors="coerce")
    df.loc[(df[c] < 0) | (df[c] > 99), c] = np.nan

df_clean = df.dropna(subset=available_cols, how="all").reset_index(drop=True)
st.success(f"✅ फ़ाइल लोड हुई ({len(df_clean)} rows, Games: {', '.join(available_cols)})")

# Global Excel export registry
excel_sheets = {}
master_tsv_blocks = []

# ================= GLOBAL CONTROLS =================
st.markdown("---")
g1, g2, g3, g4 = st.columns(4)
with g1:
    g_sel = st.selectbox("मुख्य गेम (Current Pattern):", available_cols, key="global_game_sel")
with g2:
    target_num = st.number_input("टारगेट नंबर (F1/F2/F10):", 0, 99, 58, key="global_target_num")
with g3:
    recent_days = st.slider("ट्रेंड विंडो (दिन):", 15, 180, 45, 5, key="global_trend_days")
with g4:
    day_margin = st.number_input("Date Margin (+/-):", 0, 5, 1, key="global_margin")

# Quick Last-5 Strip
st.markdown("### 📦 हाल ही के 5 रिजल्ट्स")
strip_cols = st.columns(len(available_cols))
for i, c in enumerate(available_cols):
    last5 = df_clean[c].dropna().tail(5).astype(int).tolist()
    strip_cols[i].metric(c, " - ".join(f"{x:02d}" for x in last5) if last5 else "N/A")

# ================= SINGLE-PAGE SECTIONS (NO SEPARATE PAGES) =================
sec_f1_f15, sec_balanced, sec_multitab, sec_date13, sec_auto00 = st.tabs(
    [
        "1️⃣ F1–F15 Analytics Engine",
        "2️⃣ Balanced Crossing & Single Audit",
        "3️⃣ Multi-Game Auto & Sequential",
        "4️⃣ 13-Year Date & Family Analyzer",
        "5️⃣ 00–99 Complete & Same-Game",
    ]
)

# ------------------------------------------------------------------
# SECTION 1: FORMULAS 1–15
# ------------------------------------------------------------------
with sec_f1_f15:
    st.subheader("1️⃣ & 2️⃣ 24-Hour Number, Family & Haruf Engine")
    matches_idx = df_clean[df_clean[g_sel] == target_num].index
    if len(matches_idx) > 0:
        next_numbers, haruf_in, haruf_out = [], [], []
        fam_hits = 0
        target_fam = get_family(target_num)
        for idx in matches_idx:
            if idx + 1 < len(df_clean):
                for c in available_cols:
                    val = df_clean.loc[idx + 1, c]
                    if pd.notna(val):
                        v = int(val)
                        next_numbers.append(v)
                        hi, ho = get_haruf(v)
                        if hi is not None:
                            haruf_in.append(hi)
                        if ho is not None:
                            haruf_out.append(ho)
                        if v in target_fam:
                            fam_hits += 1
        total_ops = len(next_numbers)
        res_f12 = pd.DataFrame(
            [
                {
                    "Formula": "F1 & F2",
                    "Game": g_sel,
                    "Target": target_num,
                    "कुल मैच": len(matches_idx),
                    "24h मौक़े": total_ops,
                    "टॉप 5 नंबर": str(pd.Series(next_numbers).value_counts().head(5).to_dict()) if next_numbers else "{}",
                    "फैमिली %": f"{round((fam_hits / total_ops) * 100, 2)}%" if total_ops else "0%",
                    "टॉप अंदर": str(pd.Series(haruf_in).value_counts().head(3).to_dict()) if haruf_in else "{}",
                    "टॉप बाहर": str(pd.Series(haruf_out).value_counts().head(3).to_dict()) if haruf_out else "{}",
                }
            ]
        )
        st.dataframe(res_f12, use_container_width=True, hide_index=True)
        render_excel_copy_box("F1 & F2", res_f12, "f12")
        excel_sheets["F1_F2"] = res_f12
        master_tsv_blocks.append("=== F1 & F2 ===\n" + df_to_tsv(res_f12))
    else:
        st.warning("इस गेम में टारगेट नंबर नहीं मिला।")

    st.subheader("3️⃣ & 4️⃣ Sequence Pattern Engine (5 Modes)")
    modes = [
        ("1", "हर्फ़ + राशि"),
        ("2", "केवल हर्फ़"),
        ("3", "सेम टू सेम"),
        ("4", "अलट-पलट"),
        ("5", "फैमिली"),
    ]
    seq_days = st.slider("लड़ी के दिन (F3/F4):", 2, 12, 5, key="f34_days")
    clean_series = df_clean[g_sel].dropna().astype(int).tolist()
    full_recent = clean_series[-25:]
    recent_nums = clean_series[-seq_days:]
    st.info(f"`{g_sel}` हालिया {len(recent_nums)} दिन: `{recent_nums}`")

    for mode_id, mode_name in modes:
        if mode_id == "1":
            full_pat = [get_haruf_and_rashi_set(n) for n in full_recent]
        elif mode_id == "2":
            full_pat = [{h for h in get_haruf(n) if h is not None} for n in full_recent]
        elif mode_id == "3":
            full_pat = [int(n) for n in full_recent]
        elif mode_id == "4":
            full_pat = [{int(n), int(get_palat(n))} for n in full_recent]
        else:
            full_pat = [set(get_family(n)) for n in full_recent]
        recent_pat = full_pat[-len(recent_nums) :]

        recs = []
        for col in available_cols:
            vals = df_clean[col].tolist()
            for i in range(len(vals) - len(recent_nums) - 1):
                sub = vals[i : i + len(recent_nums)]
                if any(pd.isna(v) for v in sub):
                    continue
                sub_i = [int(v) for v in sub]
                if all(check_single_match(mode_id, sub_i[d], recent_pat[d]) for d in range(len(recent_nums))):
                    nxt = vals[i + len(recent_nums)]
                    if pd.notna(nxt):
                        lbl = df_clean.loc[i + len(recent_nums), date_col] if date_col else f"Row #{i + len(recent_nums)}"
                        recs.append(
                            {
                                "Date/Row": lbl,
                                "Game": col,
                                "Sequence": str(sub_i),
                                "Next": int(nxt),
                                "Family": str(get_family(nxt)),
                            }
                        )
        if recs:
            m_df = pd.DataFrame(recs)
            with st.expander(f"Mode {mode_id}: {mode_name} ({len(recs)} matches)", expanded=False):
                st.dataframe(m_df, use_container_width=True, hide_index=True)
                render_excel_copy_box(f"Mode {mode_id} {mode_name}", m_df, f"m_{mode_id}")
                excel_sheets[f"F34_M{mode_id}"] = m_df

    st.subheader("5️⃣ Cross-Game Difference Matrix")
    if len(df_clean) >= 3:
        nd = st.slider("डिफ़्रेंस दिन:", 3, 5, 4, key="f5_days")
        rec_df = df_clean.tail(nd).reset_index(drop=True)
        pair_rows = []
        for s_g in available_cols:
            for t_g in available_cols:
                if s_g == t_g:
                    continue
                diffs = [
                    get_signed_diff(rec_df.loc[d, s_g], rec_df.loc[d + 1, t_g])
                    for d in range(len(rec_df) - 1)
                    if pd.notna(rec_df.loc[d, s_g]) and pd.notna(rec_df.loc[d + 1, t_g])
                ]
                if len(diffs) >= 2:
                    steps = [diffs[i + 1] - diffs[i] for i in range(len(diffs) - 1)]
                    if len(set(diffs)) == 1:
                        nxt_d = diffs[-1]
                        ptype = "समान अंतर"
                    elif len(set(steps)) == 1:
                        nxt_d = diffs[-1] + steps[0]
                        ptype = f"Step {steps[0]:+}"
                    else:
                        avg_s = int(np.round(np.mean(steps)))
                        nxt_d = diffs[-1] + avg_s
                        ptype = f"Avg {avg_s:+}"
                    last_v = rec_df.loc[len(rec_df) - 1, s_g]
                    pred = f"{(int(last_v) + nxt_d) % 100:02d}" if pd.notna(last_v) else "N/A"
                    pair_rows.append(
                        {
                            "From->To": f"{s_g}->{t_g}",
                            "Diffs": " -> ".join(f"{x:+}" for x in diffs),
                            "NextDiff": f"{nxt_d:+}",
                            "Type": ptype,
                            "Pred": pred,
                        }
                    )
        f5_df = pd.DataFrame(pair_rows)
        if not f5_df.empty:
            st.dataframe(f5_df, use_container_width=True, hide_index=True)
            render_excel_copy_box("Formula 5 Matrix", f5_df, "f5")
            excel_sheets["F5_Matrix"] = f5_df

    st.subheader("6️⃣, 7️⃣ & 8️⃣ Digit Sum, Root & Gap")
    last_r = df_clean.iloc[-1]
    f678_df = pd.DataFrame(
        [
            {
                "Game": c,
                "Latest": f"{int(last_r[c]):02d}",
                "Sum(F6)": get_digit_sum(last_r[c]),
                "Root(F7)": get_digital_root(last_r[c]),
                "Gap(F8)": get_digit_gap(last_r[c]),
            }
            for c in available_cols
            if pd.notna(last_r[c])
        ]
    )
    st.dataframe(f678_df, use_container_width=True, hide_index=True)
    render_excel_copy_box("F6-F8", f678_df, "f678")
    excel_sheets["F6_F8"] = f678_df

    st.subheader("9️⃣ Cycle Repeater")
    due = []
    last_i = len(df_clean) - 1
    for num in range(100):
        idxs = df_clean[df_clean[available_cols[0]] == num].index.tolist()
        if len(idxs) >= 2:
            gaps = [idxs[i] - idxs[i - 1] for i in range(1, len(idxs))]
            avg_g = int(np.mean(gaps))
            since = last_i - idxs[-1]
            if abs(since - avg_g) <= 2:
                due.append({"Num": f"{num:02d}", "AvgGap": avg_g, "Pending": since})
    if due:
        f9_df = pd.DataFrame(due[:10])
        st.dataframe(f9_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("F9 Cycle", f9_df, "f9")
        excel_sheets["F9_Cycle"] = f9_df

    st.subheader("🔟 Target Scanner (F10)")
    follow_days = st.radio("Follow Days:", [1, 2], index=1, horizontal=True, key="f10_days")
    hist_10 = []
    for col in available_cols:
        s = df_clean[col].dropna()
        for idx in s.index:
            if int(s.loc[idx]) == target_num and (idx + follow_days) < len(df_clean):
                nxt_nums = []
                for off in range(1, fol
