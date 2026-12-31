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
                for off in range(1, follow_days + 1):
                    for gc in available_cols:
                        v = df_clean.loc[idx + off, gc]
                        if pd.notna(v):
                            nxt_nums.append(int(v))
                lbl = df_clean.loc[idx, date_col] if date_col else f"Row #{idx}"
                hist_10.append(
                    {
                        "Date/Row": lbl,
                        "Game": col,
                        "Target": f"{target_num:02d}",
                        "NextUnique": str(sorted(set(nxt_nums))[:8]),
                    }
                )
    if hist_10:
        f10_df = pd.DataFrame(hist_10)
        st.dataframe(f10_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("F10 History", f10_df, "f10")
        excel_sheets["F10_History"] = f10_df

    st.subheader("1️⃣3️⃣, 1️⃣4️⃣ & 1️⃣5️⃣ Selected, Crossing & 3-Day Backtest")
    f13_rows, f14_rows, f15_rows = [], [], []
    date_list = df_clean[date_col].tolist() if date_col else [f"Row #{i}" for i in range(len(df_clean))]
    for col in available_cols:
        vals = [int(x) for x in df_clean[col].dropna().tolist() if 0 <= int(x) <= 99]
        if len(vals) < 8:
            continue
        last_n = vals[-1]
        freq = pd.Series(vals).value_counts()
        follow = []
        for i in range(len(vals) - 2):
            if vals[i] == last_n:
                follow.extend([vals[i + 1], vals[i + 2]])
        f_cnt = pd.Series(follow).value_counts() if follow else pd.Series(dtype=int)
        scores = {n: (freq.get(n, 0) + f_cnt.get(n, 0) * 3) for n in range(100)}
        ranked = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        f13_rows.append(
            {
                "Game": col,
                "Single": f"{ranked[0]:02d}",
                "Top20": ", ".join(f"{n:02d}" for n in ranked[:20]),
                "Support50": ", ".join(f"{n:02d}" for n in ranked[20:70]),
            }
        )

        h_scores = {d: 0 for d in range(10)}
        for n in vals:
            h_scores[n // 10] += 1
            h_scores[n % 10] += 1
        for f_v in follow:
            h_scores[f_v // 10] += 3
            h_scores[f_v % 10] += 3
        top6 = sorted(sorted(h_scores.keys(), key=lambda x: h_scores[x], reverse=True)[:6])
        f14_rows.append(
            {
                "Game": col,
                "Last": f"{last_n:02d}",
                "Top6Crossing": ", ".join(map(str, top6)),
                "Top3Haruf": ", ".join(map(str, top6[:3])),
            }
        )

        r15 = {"Game": col}
        passed = 0
        for off in [3, 2, 1]:
            t_idx = len(vals) - off
            if t_idx >= 5:
                act = vals[t_idx]
                past = vals[:t_idx]
                trig = past[-1]
                hs = {d: 0 for d in range(10)}
                for n in past:
                    hs[n // 10] += 1
                    hs[n % 10] += 1
                for i in range(len(past) - 2):
                    if past[i] == trig:
                        for fv in (past[i + 1], past[i + 2]):
                            hs[fv // 10] += 3
                            hs[fv % 10] += 3
                t6 = sorted(sorted(hs.keys(), key=lambda x: hs[x], reverse=True)[:6])
                ok = (act // 10 in t6) and (act % 10 in t6)
                if ok:
                    passed += 1
                d_lbl = date_list[t_idx] if t_idx < len(date_list) else f"T-{off}"
                r15[f"{d_lbl}"] = f"{act:02d} ({''.join(map(str, t6))}) {'PASS' if ok else 'FAIL'}"
        r15["Score"] = f"{passed}/3"
        f15_rows.append(r15)

    if f13_rows:
        f13_df = pd.DataFrame(f13_rows)
        st.dataframe(f13_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("F13 Selected", f13_df, "f13")
        excel_sheets["F13_Selected"] = f13_df
    if f14_rows:
        f14_df = pd.DataFrame(f14_rows)
        st.dataframe(f14_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("F14 Crossing", f14_df, "f14")
        excel_sheets["F14_Crossing"] = f14_df
    if f15_rows:
        f15_df = pd.DataFrame(f15_rows)
        st.dataframe(f15_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("F15 Backtest", f15_df, "f15")
        excel_sheets["F15_Backtest"] = f15_df

# ------------------------------------------------------------------
# SECTION 2: BALANCED CROSSING & AUDITED SINGLE
# ------------------------------------------------------------------
with sec_balanced:
    st.subheader("Balanced Crossing & Haruf Engine")
    b_rows = []
    for col in available_cols:
        vals = [int(x) for x in df_clean[col].dropna().tolist() if 0 <= int(x) <= 99]
        if len(vals) < 10:
            continue
        last_n = vals[-1]
        scores = {d: 0.0 for d in range(10)}
        sl = vals[-recent_days:]
        for idx, n in enumerate(sl):
            boost = 1.0 + (idx / len(sl)) * 1.5
            scores[n // 10] += boost
            scores[n % 10] += boost
        matches_c = 0
        for i in range(len(vals) - 2):
            if vals[i] == last_n:
                matches_c += 1
                f1, f2 = vals[i + 1], vals[i + 2]
                scores[f1 // 10] += 2.5
                scores[f1 % 10] += 2.5
                scores[f2 // 10] += 1.5
                scores[f2 % 10] += 1.5
        rk = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)
        b_rows.append(
            {
                "Game": col,
                "Last": f"{last_n:02d}",
                "SingleHaruf": str(rk[0]),
                "Top4": ", ".join(map(str, sorted(rk[:4]))),
                "Top6": ", ".join(map(str, sorted(rk[:6]))),
                "Matches": matches_c,
            }
        )
    if b_rows:
        b_df = pd.DataFrame(b_rows)
        st.dataframe(b_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("Balanced Crossing", b_df, "bal_cross", expanded=True)
        excel_sheets["Balanced_Crossing"] = b_df

    st.subheader("Audited Single Direct Engine (No Palat)")
    s_rows = []
    for col in available_cols:
        vals = [int(x) for x in df_clean[col].dropna().tolist() if 0 <= int(x) <= 99]
        if len(vals) < 10:
            continue
        last_n = vals[-1]
        n_scores = {n: 1.0 for n in range(100)}
        sl = vals[-recent_days:]
        for idx, n in enumerate(sl):
            n_scores[n] += 0.1 + (idx / len(sl)) * 0.4
        dm = 0
        for i in range(len(vals) - 1):
            if vals[i] == last_n:
                dm += 1
                n_scores[vals[i + 1]] += 6.0
        for i in range(len(vals) - 2):
            if vals[i] == last_n:
                n_scores[vals[i + 2]] += 3.5
        if dm < 3:
            for fn in get_family(last_n):
                n_scores[fn] += 4.0
        best_n = max(n_scores, key=n_scores.get)
        s_rows.append(
            {
                "Game": col,
                "Last": f"{last_n:02d}",
                "SingleDirect": f"{best_n:02d}",
                "Matches": dm,
                "Score": round(n_scores[best_n], 1),
            }
        )
    if s_rows:
        s_df = pd.DataFrame(s_rows)
        st.dataframe(s_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("Audited Single", s_df, "aud_single")
        excel_sheets["Audited_Single"] = s_df

# ------------------------------------------------------------------
# SECTION 3: MULTI-GAME AUTO & SEQUENTIAL + DITTO/FLIP/FAMILY
# ------------------------------------------------------------------
with sec_multitab:
    st.subheader("हर गेम का ऑटो-स्कैन और ऑल-गेम क्रमिक (Sequential) स्कैन")
    auto_rows = []
    flat_seq = [int(v) for _, r in df_clean[available_cols].iterrows() for v in r if pd.notna(v)]
    latest_map = {
        c: int(df_clean[c].dropna().iloc[-1])
        for c in available_cols
        if not df_clean[c].dropna().empty
    }
    for col, lv in latest_map.items():
        same_next = [
            int(df_clean.loc[i + 1, col])
            for i in range(len(df_clean) - 1)
            if pd.notna(df_clean.loc[i, col]) and int(df_clean.loc[i, col]) == lv and pd.notna(df_clean.loc[i + 1, col])
        ]
        all_next = [flat_seq[i + 1] for i in range(len(flat_seq) - 1) if flat_seq[i] == lv]
        top_same = f"{int(pd.Series(same_next).value_counts().index[0]):02d}" if same_next else "N/A"
        top_all = f"{int(pd.Series(all_next).value_counts().index[0]):02d}" if all_next else "N/A"
        auto_rows.append({"Game": col, "Latest": f"{lv:02d}", "SameGameNext": top_same, "AllGameNext": top_all})
    if auto_rows:
        a_df = pd.DataFrame(auto_rows)
        st.dataframe(a_df, use_container_width=True, hide_index=True)
        render_excel_copy_box("Auto & Sequential", a_df, "auto_seq", expanded=True)
        excel_sheets["Auto_Sequential"] = a_df

    st.subheader("सेम-टू-सेम / अलट-पलट / फैमिली डिटेक्टर")
    seq_k = st.slider("लड़ी (1-10):", 1, 10, 1, key="ditto_k")
    records_json = df_clean[available_cols + ([date_col] if date_col else [])].to_dict("records")
    for m_type, m_lbl in [("exact", "Ditto"), ("flip", "Flip"), ("family", "Family")]:
        recs, _ = run_seq_search(str(len(records_json)), records_json, available_cols, date_col, seq_k, m_type, g_sel)
        if recs:
            rdf = pd.DataFrame(recs)
            found = sorted(set(rdf["Next Result"].tolist()))
            summary_df = pd.DataFrame(
                [
                    {
                        "Mode": m_lbl,
                        "Game": g_sel,
                        "Count": len(found),
                        "Found": ", ".join(f"{x:02d}" for x in found),
                    }
                ]
            )
            render_excel_copy_box(f"{m_lbl} Found", summary_df, f"dff_{m_type}")
            excel_sheets[f"Seq_{m_lbl}"] = rdf

# ------------------------------------------------------------------
# SECTION 4: 13-YEAR DATE & FAMILY ANALYZER
# ------------------------------------------------------------------
with sec_date13:
    st.subheader("13-Year Same-Date (+/- Margin) & Family Breakdown")
    if "_DATE_DT" in df.columns and df["_DATE_DT"].notna().any():
        valid_d = df.dropna(subset=["_DATE_DT"]).sort_values("_DATE_DT")
        latest_dt = valid_d["_DATE_DT"].iloc[-1]
        t_day = int(latest_dt.day)
        t_month = int(latest_dt.month)
        day_rng = [d for d in range(t_day - day_margin, t_day + day_margin + 1) if 1 <= d <= 31]
        sub_d = valid_d[(valid_d["_DATE_DT"].dt.day.isin(day_rng)) & (valid_d["_DATE_DT"].dt.month == t_month)].sort_values(
            "_DATE_DT", ascending=False
        )
        d_rows = []
        for _, r in sub_d.iterrows():
            row_obj = {"Date": r["_DATE_DT"].strftime("%d/%m/%Y")}
            for c in available_cols:
                cv = clean_num_str(r.get(c))
                row_obj[c] = f"{cv} ({get_family_group_name(cv)})"
            d_rows.append(row_obj)
        if d_rows:
            d_df = pd.DataFrame(d_rows)
            st.dataframe(d_df, use_container_width=True, hide_index=True)
            render_excel_copy_box("13-Year Date Table", d_df, "date13", expanded=True)
            excel_sheets["Date_13Y"] = d_df
    else:
        st.info("CSV में मान्य DATE कॉलम नहीं मिला।")

# ------------------------------------------------------------------
# SECTION 5: 00-99 COMPLETE & SAME-GAME
# ------------------------------------------------------------------
with sec_auto00:
    st.subheader("00–99 Complete 24H Table")
    if st.button("00-99 रिपोर्ट तैयार करें", key="btn_0099"):
        rows_list = df_clean[available_cols].values.tolist()
        out_00 = []
        for sn in range(100):
            nxt_nums, nxt_fams, h_scores = [], [], [0] * 10
            occ = 0
            for i in range(len(rows_list) - 1):
                cur = [int(x) for x in rows_list[i] if pd.notna(x) and 0 <= int(x) <= 99]
                if sn in cur:
                    occ += 1
                    for vn in rows_list[i + 1]:
                        if pd.notna(vn):
                            vi = int(vn)
                            if 0 <= vi <= 99:
                                nxt_nums.append(vi)
                                h_scores[vi // 10] += 1
                                h_scores[vi % 10] += 1
                                rep = get_family_rep(vi)
                                if rep is not None:
                                    nxt_fams.append(rep)
            top3 = pd.Series(nxt_nums).value_counts().head(3) if nxt_nums else pd.Series(dtype=int)
            topf = pd.Series(nxt_fams).value_counts().head(1) if nxt_fams else pd.Series(dtype=int)
            out_00.append(
                {
                    "Num": f"{sn:02d}",
                    "Occ": occ,
                    "1st": f"{int(top3.index[0]):02d}" if len(top3) > 0 else "N/A",
                    "2nd": f"{int(top3.index[1]):02d}" if len(top3) > 1 else "N/A",
                    "3rd": f"{int(top3.index[2]):02d}" if len(top3) > 2 else "N/A",
                    "TopFam": f"{int(topf.index[0]):02d}" if len(topf) > 0 else "N/A",
                    "Haruf": str(max(range(10), key=lambda x: h_scores[x])) if occ else "N/A",
                }
            )
        df_00 = pd.DataFrame(out_00)
        st.dataframe(df_00, height=420, use_container_width=True, hide_index=True)
        render_excel_copy_box("00-99 Complete", df_00, "all0099", expanded=True)
        excel_sheets["All_00_99"] = df_00

# ================= MASTER EXCEL EXPORT & COPY =================
st.markdown("---")
st.header("📥 Master Excel Export & Copy All")
xlsx_bytes = build_xlsx_bytes(excel_sheets)
if xlsx_bytes:
    st.download_button(
        label="📊 Download Complete Excel Workbook (.xlsx)",
        data=xlsx_bytes,
        file_name="Unified_Analytics_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
else:
    st.warning("`.xlsx` डाउनलोड के लिए `requirements.txt` में `openpyxl` जोड़ें; ऊपर दिए TSV Copy Boxes से सीधा Excel में Ctrl+V करें।")

if master_tsv_blocks:
    with st.expander("📦 Master TSV Copy Box", expanded=False):
        st.code("\n\n".join(master_tsv_blocks), language="text")
