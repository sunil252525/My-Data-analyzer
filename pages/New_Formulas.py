import re
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="All-in-One Analytics Dashboard", layout="wide")

st.title("📊 All-in-One Analytics Dashboard (Excel Copy-Ready)")

uploaded_file = st.file_uploader("अपनी CSV फ़ाइल यहाँ अपलोड करें", type=["csv"], key="dashboard_uploader")

# ================= HELPER FUNCTIONS =================
RASHI_MAP = {0: 5, 1: 6, 2: 7, 3: 8, 4: 9, 5: 0, 6: 1, 7: 2, 8: 3, 9: 4}

def get_rashi_digit(d):
    try:
        return RASHI_MAP.get(int(d), int(d))
    except:
        return 0

def get_family(num):
    try:
        if pd.isna(num): return []
        num = int(num)
        if not (0 <= num <= 99): return []
        d1, d2 = num // 10, num % 10
        r1, r2 = get_rashi_digit(d1), get_rashi_digit(d2)
        fam = set()
        for a, b in [(d1, d2), (d1, r2), (r1, d2), (r1, r2)]:
            fam.add(a * 10 + b)
            fam.add(b * 10 + a)
        return sorted(list(fam))
    except:
        return []

def get_haruf(num):
    try:
        if pd.isna(num): return None, None
        num = int(num)
        if not (0 <= num <= 99): return None, None
        return num // 10, num % 10
    except:
        return None, None

def get_haruf_and_rashi_set(num):
    try:
        if pd.isna(num): return set()
        num = int(num)
        if not (0 <= num <= 99): return set()
        d1, d2 = num // 10, num % 10
        r1, r2 = get_rashi_digit(d1), get_rashi_digit(d2)
        return {d1, d2, r1, r2}
    except:
        return set()

def get_digit_sum(num):
    try:
        if pd.isna(num): return 0
        num = int(num)
        return (num // 10 + num % 10)
    except:
        return 0

def get_digital_root(num):
    try:
        s = get_digit_sum(num)
        return s if s < 10 else (s // 10 + s % 10)
    except:
        return 0

def get_digit_gap(num):
    try:
        if pd.isna(num): return 0
        num = int(num)
        return abs((num // 10) - (num % 10))
    except:
        return 0

def get_signed_diff(val_from, val_to):
    try:
        diff = (int(val_to) - int(val_from)) % 100
        if diff > 50:
            diff -= 100
        return diff
    except:
        return 0

def check_single_match(mode_id, hist_val, rec_pattern):
    try:
        hist_val = int(hist_val)
        if mode_id == "1":
            return bool(rec_pattern & get_haruf_and_rashi_set(hist_val))
        elif mode_id == "2":
            h_i, h_o = get_haruf(hist_val)
            hist_set = {h_i, h_o} if h_i is not None else set()
            return bool(rec_pattern & hist_set)
        elif mode_id == "3":
            return hist_val == rec_pattern
        elif mode_id == "4":
            return hist_val in rec_pattern
        elif mode_id == "5":
            return bool(rec_pattern & set(get_family(hist_val)))
    except:
        return False
    return False

def excel_safe_text(val):
    """Copy Box के लिए: '0, 1, 2' या '3, 4, 6' को Excel/Sheets में तारीख बनने से रोकता है।"""
    if pd.isna(val):
        return ""
    s = str(val).replace("\t", " ").replace("\r\n", " ").replace("\n", " ")
    if re.fullmatch(r"\s*\d+(?:\s*,\s*\d+)+\s*", s):
        return " - ".join(p.strip() for p in s.split(","))
    return s

def df_to_tsv(df_in, safe_for_excel=True):
    """DataFrame को Excel-friendly TSV (Tab-Separated) टेक्स्ट में बदलता है।"""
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

def render_excel_copy_box(title, df_in, key_suffix, include_header_note=True, safe_for_excel=True):
    """हर फ़ॉर्मूले के लिए सीधा Copy बॉक्स दिखाता है जिसे Excel में Ctrl+V किया जा सके।"""
    tsv_text = df_to_tsv(df_in, safe_for_excel=safe_for_excel)
    if not tsv_text:
        return
    with st.expander(f"📋 {title} — Excel Copy Box (Click Copy ➔ Excel में Ctrl+V)", expanded=False):
        if include_header_note:
            st.caption("बॉक्स के ऊपर दाईं ओर Copy आइकन दबाएँ और Excel/Sheets के किसी भी सेल में सीधे Ctrl+V करें (ऑटो-डेट से सुरक्षित)।")
        st.code(tsv_text, language="text")

# ================= MAIN DASHBOARD =================
if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    date_col = 'Date' if 'Date' in df.columns else None

    series_cols = ['DB', 'SG', 'FRBD', 'GZBD', 'GALI', 'DSWR']
    available_cols = [c for c in series_cols if c in df.columns]

    for c in available_cols:
        df[c] = pd.to_numeric(df[c], errors='coerce')

    df = df.dropna(subset=available_cols, how='all').reset_index(drop=True)

    st.success("✅ डेटाबेस सफलतापूर्वक लोड हो गया!")

    master_copy_blocks = []

    # ---------------- GLOBAL INPUTS ----------------
    st.markdown("---")
    st.header("🎯 मास्टर इनपुट (ग्लोबल सेटिंग्स)")
    c1, c2 = st.columns(2)
    with c1:
        g_sel = st.selectbox("मुख्य गेम चुनें (करंट पैटर्न हेतु):", available_cols)
    with c2:
        target_num = st.number_input("टारगेट नंबर दर्ज करें:", 0, 99, 58)

    # ================= FORMULAS 1 & 2 =================
    st.markdown("---")
    st.subheader("1️⃣ & 2️⃣ 24-Hour All-Games Number, Family & Haruf Engine")
    matches = df[df[g_sel] == target_num].index
    total_matches = len(matches)

    if total_matches > 0:
        next_numbers, haruf_in, haruf_out = [], [], []
        family_hits = 0
        target_fam = get_family(target_num)

        for idx in matches:
            if idx + 1 < len(df):
                for c in available_cols:
                    val = df.loc[idx + 1, c]
                    if pd.notna(val):
                        val_int = int(val)
                        next_numbers.append(val_int)
                        h_i, h_o = get_haruf(val_int)
                        if h_i is not None: haruf_in.append(h_i)
                        if h_o is not None: haruf_out.append(h_o)
                        if val_int in target_fam:
                            family_hits += 1

        total_ops = len(next_numbers)
        top_nums = pd.Series(next_numbers).value_counts().head(5).to_dict() if next_numbers else {}
        top_in = pd.Series(haruf_in).value_counts().head(3).to_dict() if haruf_in else {}
        top_out = pd.Series(haruf_out).value_counts().head(3).to_dict() if haruf_out else {}
        fam_rate = round((family_hits / total_ops) * 100, 2) if total_ops > 0 else 0

        res_df = pd.DataFrame([{
            "Formula": "F1 & F2",
            "Game": g_sel,
            "Target": target_num,
            "कुल ऐतिहासिक मैच": total_matches,
            "24 घंटे मौक़े": total_ops,
            "टॉप 5 रिपीट नंबर": str(top_nums),
            "फैमिली पासिंग दर (%)": f"{fam_rate}%",
            "टॉप अंदर हर्फ़": str(top_in),
            "टॉप बाहर हर्फ़": str(top_out)
        }])
        st.table(res_df)
        render_excel_copy_box("Formula 1 & 2 Table", res_df, "f12")
        master_copy_blocks.append("=== FORMULA 1 & 2 ===\n" + df_to_tsv(res_df))
    else:
        st.warning("इस गेम में यह नंबर दर्ज नहीं मिला।")

    # ================= FORMULAS 3 & 4 =================
    st.markdown("---")
    st.subheader("3️⃣ & 4️⃣ All-in-One Sequence Pattern Engine (Non-Overlapping Controls)")

    modes = [
        {"id": "1", "name": "1️⃣ हर्फ़ + राशि (Haruf & Rashi)", "key_prefix": "slider_hr"},
        {"id": "2", "name": "2️⃣ केवल हर्फ़ (Direct Haruf - Without Rashi)", "key_prefix": "slider_h"},
        {"id": "3", "name": "3️⃣ सेम टू सेम (Exact Number Match)", "key_prefix": "slider_exact"},
        {"id": "4", "name": "4️⃣ अलट-पलट / पलटी (Direct & Flip/Reverse)", "key_prefix": "slider_flip"},
        {"id": "5", "name": "5️⃣ फैमिली (Full Family Match)", "key_prefix": "slider_fam"}
    ]

    for mode in modes:
        mode_id = mode["id"]
        mode_name = mode["name"]
        key_prefix = mode["key_prefix"]

        st.markdown("---")
        st.subheader(f"🎯 {mode_name}")

        mode_seq_days = st.slider(
            f"लड़ी के दिनों की संख्या (Sequence Days) - {mode_name}:",
            min_value=2,
            max_value=20,
            value=5,
            key=f"{key_prefix}_days"
        )

        clean_series = df[g_sel].dropna().astype(int).tolist()
        max_possible_days = len(clean_series)

        full_recent_nums = clean_series[-25:] if max_possible_days >= 25 else clean_series
        recent_nums = clean_series[-mode_seq_days:] if max_possible_days >= mode_seq_days else clean_series

        st.info(f"📌 **`{g_sel}` का हालिया {len(recent_nums)} दिनों का पैटर्न:** `{recent_nums}`")

        full_patterns = []
        for n in full_recent_nums:
            if mode_id == "1":
                full_patterns.append(get_haruf_and_rashi_set(n))
            elif mode_id == "2":
                h_i, h_o = get_haruf(n)
                full_patterns.append({h_i, h_o} if h_i is not None else set())
            elif mode_id == "3":
                full_patterns.append(int(n))
            elif mode_id == "4":
                rev_n = int(f"{int(n):02d}"[::-1])
                full_patterns.append({int(n), rev_n})
            elif mode_id == "5":
                full_patterns.append(set(get_family(n)))

        recent_patterns = full_patterns[-mode_seq_days:]

        matched_records = []
        for col in available_cols:
            col_vals = df[col].tolist()
            n_vals = len(col_vals)

            for i in range(n_vals - len(recent_nums) - 1):
                sub_seq = col_vals[i : i + len(recent_nums)]
                if any(pd.isna(v) for v in sub_seq):
                    continue

                sub_seq = [int(v) for v in sub_seq]

                is_match = True
                for day_idx in range(len(recent_nums)):
                    if not check_single_match(mode_id, sub_seq[day_idx], recent_patterns[day_idx]):
                        is_match = False
                        break

                if is_match:
                    has_prior_match = False
                    if i > 0 and len(full_patterns) > len(recent_nums):
                        prev_val = col_vals[i - 1]
                        if pd.notna(prev_val):
                            prior_pattern = full_patterns[-(len(recent_nums) + 1)]
                            if check_single_match(mode_id, int(prev_val), prior_pattern):
                                has_prior_match = True

                    if not has_prior_match:
                        next_val = col_vals[i + len(recent_nums)]
                        if pd.notna(next_val):
                            rec_date = df.loc[i + len(recent_nums), date_col] if date_col else f"Row #{i + len(recent_nums)}"
                            matched_records.append({
                                "तारीख / रो (Date/Row)": rec_date,
                                "गेम का नाम": col,
                                "सटीक लड़ी": str(sub_seq),
                                "Next Result": int(next_val),
                                "अगले नंबर की फैमिली": str(get_family(next_val))
                            })

        if matched_records:
            match_result_df = pd.DataFrame(matched_records)
            next_nums_list = match_result_df["Next Result"].tolist()
            top_5_next = pd.Series(next_nums_list).value_counts().head(5).to_dict()

            st.success(f"✅ **सटीक (Unique) मैच पाए गए: `{len(matched_records)}` बार (कोई डुप्लीकेट/ओवरलैप नहीं)**")
            st.markdown(f"🔥 **इसके बाद अगले दिन सबसे ज्यादा बार आए टॉप 5 नंबर:** `{top_5_next}`")
            st.dataframe(match_result_df, use_container_width=True)
            render_excel_copy_box(f"{mode_name} Matches", match_result_df, f"seq_{mode_id}")
        else:
            st.warning("⚠️ इस सटीक लड़ी के लिए इतिहास में कोई नया/यूनिक पैटर्न नहीं मिला।")

    # ================= FORMULA 5 =================
    st.markdown("---")
    st.subheader("5️⃣ Smart Multi-Day Cross-Game Sequence & Predictor Engine")

    if len(df) >= 3:
        num_days = st.slider("इतिहास के कितने दिनों का डिफ़्रेंस एनालिसिस देखना है?", 3, 5, 4, key="f5_slider")
        recent_df = df.tail(num_days).reset_index(drop=True)

        board_cols = (['Date'] if 'Date' in recent_df.columns else []) + available_cols
        st.write(f"📌 **पिछले {num_days} दिनों का 6-गेम डेटा बोर्ड:**")
        st.dataframe(recent_df[board_cols], use_container_width=True)
        render_excel_copy_box("Formula 5 Board", recent_df[board_cols], "f5_board")

        all_pair_diffs = []
        for src_g in available_cols:
            for tgt_g in available_cols:
                if src_g == tgt_g:
                    continue

                diffs = []
                for d in range(len(recent_df) - 1):
                    v1 = recent_df.loc[d, src_g]
                    v2 = recent_df.loc[d + 1, tgt_g]
                    if pd.notna(v1) and pd.notna(v2):
                        diffs.append(get_signed_diff(v1, v2))

                if len(diffs) >= 2:
                    diff_str = " ➔ ".join([f"{d:+}" for d in diffs])
                    steps = [diffs[i + 1] - diffs[i] for i in range(len(diffs) - 1)]

                    is_exact_step = len(set(steps)) == 1
                    is_same_diff = len(set(diffs)) == 1

                    if is_same_diff:
                        next_diff = diffs[-1]
                        pattern_type = "🎯 समान अंतर (Same Pattern)"
                    elif is_exact_step:
                        next_diff = diffs[-1] + steps[0]
                        pattern_type = f"📈 लड़ी क्रम (Step {steps[0]:+})"
                    else:
                        avg_step = int(np.round(np.mean(steps))) if steps else 0
                        next_diff = diffs[-1] + avg_step
                        pattern_type = f"📊 ट्रेंड अंतर (Avg Step {avg_step:+})"

                    last_src_val = recent_df.loc[len(recent_df) - 1, src_g]
                    pred_num_str = "N/A"
                    pred_fam = "N/A"

                    if pd.notna(last_src_val):
                        pred_num = (int(last_src_val) + next_diff) % 100
                        pred_num_str = f"{pred_num:02d}"
                        pred_fam = str(get_family(pred_num))

                    all_pair_diffs.append({
                        "गेम कनेक्शन (From ➔ To)": f"{src_g} ➔ {tgt_g}",
                        "पिछले दिनों के डिफ़्रेंस": diff_str,
                        "आज का संभावित डिफ़्रेंस": f"{next_diff:+}",
                        "पैटर्न का प्रकार": pattern_type,
                        "आज का संभावित नंबर": pred_num_str,
                        "फैमिली": pred_fam,
                        "Priority": 1 if (is_same_diff or is_exact_step) else 2
                    })

        diff_matrix_df = pd.DataFrame(all_pair_diffs)
        if not diff_matrix_df.empty:
            diff_matrix_df = diff_matrix_df.sort_values(by=["Priority", "गेम कनेक्शन (From ➔ To)"]).drop(columns=["Priority"])
            st.success("🔥 **सभी 6 गेमों के बीच पिछले दिनों के डिफ़्रेंस और आने वाले नंबरों का पूरा एनालिसिस:**")
            st.dataframe(diff_matrix_df, use_container_width=True)
            render_excel_copy_box("Formula 5 Matrix", diff_matrix_df, "f5_matrix")
            master_copy_blocks.append("=== FORMULA 5 MATRIX ===\n" + df_to_tsv(diff_matrix_df))
        else:
            st.warning("⚠️ डिफ़्रेंस निकालने के लिए पर्याप्त डेटा नहीं मिला।")
    else:
        st.error("डेटाबेस में कम से कम 3 दिनों का डेटा होना आवश्यक है।")

    # ================= FORMULAS 6, 7 & 8 =================
    st.markdown("---")
    st.subheader("6️⃣, 7️⃣ & 8️⃣ Digit Sum, Digital Root & Gap Progression Engine")
    last_row = df.iloc[-1]
    f678_rows = []
    for c in available_cols:
        val = last_row[c]
        if pd.notna(val):
            v_int = int(val)
            f678_rows.append({
                "गेम": c,
                "ताज़ा नंबर": f"{v_int:02d}",
                "डिजिट सम (F6)": get_digit_sum(v_int),
                "डिजिटल रूट (F7)": get_digital_root(v_int),
                "डिजिट गैप (F8)": get_digit_gap(v_int)
            })
    f678_df = pd.DataFrame(f678_rows)
    if not f678_df.empty:
        st.dataframe(f678_df, use_container_width=True)
        render_excel_copy_box("Formulas 6, 7 & 8", f678_df, "f678")
        master_copy_blocks.append("=== FORMULAS 6, 7 & 8 ===\n" + df_to_tsv(f678_df))

    # ================= FORMULA 9 =================
    st.markdown("---")
    st.subheader("9️⃣ Dynamic Cycle & Flexible Tolerance Repeater")
    due_items = []
    last_idx = len(df) - 1

    for num in range(100):
        indices = df[df[available_cols[0]] == num].index.tolist()
        if len(indices) >= 2:
            gaps = [indices[i] - indices[i - 1] for i in range(1, len(indices))]
            avg_gap = int(np.mean(gaps))
            days_since_last = last_idx - indices[-1]

            if abs(days_since_last - avg_gap) <= 2:
                due_items.append({"नंबर": f"{num:02d}", "औसत साइकिल गैप (दिन)": avg_gap, "पेंडिंग दिन": days_since_last})

    if due_items:
        f9_df = pd.DataFrame(due_items).head(10)
        st.write("🔥 **आज साइकिल चक्र पूरा करने वाले संभावित नंबर:**")
        st.dataframe(f9_df, use_container_width=True)
        render_excel_copy_box("Formula 9 Cycle", f9_df, "f9")
        master_copy_blocks.append("=== FORMULA 9 ===\n" + df_to_tsv(f9_df))
    else:
        st.info("आज के लिए कोई पेंडिंग साइकिल अलर्ट नहीं है।")

    # ================= FORMULA 10 =================
    st.markdown("---")
    st.subheader("🔟 Target & Rare Number 2-Day Cross-Game Family Scanner")

    c_target, c_days = st.columns(2)
    with c_target:
        scan_target = st.number_input("जिस रेयर/टारगेट नंबर का रिकॉर्ड चेक करना है:", 0, 99, 20, key="scan_target_num")
    with c_days:
        follow_days = st.radio("कितने दिनों के अंदर का ट्रैक रिकॉर्ड देखना है?", [1, 2], index=1, key="follow_days_radio")

    if st.button("🔍 13 साल का इतिहास स्कैन करें", key="run_scan_10"):
        hist_records = []
        direct_hits = []
        family_hits = []
        location_hits = []

        for col in available_cols:
            col_series = df[col].dropna()
            for idx in col_series.index:
                if int(col_series.loc[idx]) == scan_target and (idx + follow_days) < len(df):
                    next_found_nums = []
                    for day_offset in range(1, follow_days + 1):
                        target_row_idx = idx + day_offset
                        for g_col in available_cols:
                            val = df.loc[target_row_idx, g_col]
                            if pd.notna(val):
                                val_int = int(val)
                                next_found_nums.append(val_int)
                                location_hits.append(g_col)

                    for n in next_found_nums:
                        direct_hits.append(n)
                        fam_list = get_family(n)
                        if fam_list:
                            family_hits.append(f"फैमिली {fam_list[0]:02d}")

                    rec_date = df.loc[idx, 'Date'] if 'Date' in df.columns else f"Row #{idx}"
                    unique_next_nums = sorted(list(set(next_found_nums)))

                    hist_records.append({
                        "तारीख / रो": rec_date,
                        "जिस गेम में आया": col,
                        "टारगेट नंबर": f"{scan_target:02d}",
                        "अगले दिनों में आए नंबर": str(unique_next_nums[:8]) + ("..." if len(unique_next_nums) > 8 else "")
                    })

        if hist_records:
            f10_df = pd.DataFrame(hist_records)
            st.success(f"🎯 **डेटाबेस में नंबर `{scan_target:02d}` कुल `{len(hist_records)}` बार आया है!**")
            st.dataframe(f10_df, use_container_width=True)
            render_excel_copy_box("Formula 10 History", f10_df, "f10")

    # ================= FORMULA 13 =================
    st.markdown("---")
    st.subheader("1️⃣3️⃣ Premium Selected Numbers Engine (Formulas 3 & 4 Combined)")

    summary_data_13 = []
    for col in available_cols:
        vals = [x for x in df[col].dropna().astype(int).tolist() if 0 <= x <= 99]
        if len(vals) >= 5:
            freq_counts = pd.Series(vals).value_counts()
            last_num = vals[-1]
            follow_up_nums = []
            for i in range(len(vals) - 2):
                if vals[i] == last_num:
                    follow_up_nums.extend([vals[i + 1], vals[i + 2]])
            follow_counts = pd.Series(follow_up_nums).value_counts() if follow_up_nums else pd.Series(dtype=int)
            combined_scores = {n: 0 for n in range(100)}
            for n in range(100):
                if n in freq_counts: combined_scores[n] += freq_counts[n] * 1
                if n in follow_counts: combined_scores[n] += follow_counts[n] * 3
            ranked_nums = sorted(combined_scores.keys(), key=lambda x: combined_scores[x], reverse=True)
            summary_data_13.append({
                "लोकेशन / गेम": col,
                "👑 #1 सबसे ख़ास सिंगल नंबर": f"{ranked_nums[0]:02d}",
                "🔥 20 सबसे ख़ास मेन नंबर": ", ".join([f"{n:02d}" for n in ranked_nums[:20]]),
                "📋 बाकी ख़ास सपोर्ट नंबर (कुल 70)": ", ".join([f"{n:02d}" for n in ranked_nums[20:70]])
            })

    if summary_data_13:
        f13_df = pd.DataFrame(summary_data_13)
        st.dataframe(f13_df, use_container_width=True)
        render_excel_copy_box("Formula 13 Selected Numbers", f13_df, "f13")
        master_copy_blocks.append("=== FORMULA 13 ===\n" + df_to_tsv(f13_df))

    # ================= FORMULA 14 =================
    st.markdown("---")
    st.subheader("1️⃣4️⃣ Top 6 Haruf Crossing Engine (Formulas 3 & 4 Combined)")

    crossing_summary = []
    for col in available_cols:
        vals = [x for x in df[col].dropna().astype(int).tolist() if 0 <= x <= 99]
        if len(vals) >= 5:
            last_num = vals[-1]
            haruf_scores = {d: 0 for d in range(10)}
            for num in vals:
                haruf_scores[num // 10] += 1
                haruf_scores[num % 10] += 1
            follow_up_harufs = []
            for i in range(len(vals) - 2):
                if vals[i] == last_num:
                    f1, f2 = vals[i + 1], vals[i + 2]
                    follow_up_harufs.extend([f1 // 10, f1 % 10, f2 // 10, f2 % 10])
            for h in follow_up_harufs:
                if 0 <= h <= 9: haruf_scores[h] += 3
            top_6_harufs = sorted(sorted(haruf_scores.keys(), key=lambda x: haruf_scores[x], reverse=True)[:6])
            crossing_summary.append({
                "लोकेशन / गेम": col,
                "🎯 ताज़ा रिज़ल्ट": f"{last_num:02d}",
                "🔥 6 हरूफ़ की ख़ास क्रॉसिंग": ", ".join(map(str, top_6_harufs)),
                "👑 टॉप 3 मेन हरूफ़": ", ".join(map(str, top_6_harufs[:3]))
            })

    if crossing_summary:
        f14_df = pd.DataFrame(crossing_summary)
        st.dataframe(f14_df, use_container_width=True)
        render_excel_copy_box("Formula 14 Crossing", f14_df, "f14")
        master_copy_blocks.append("=== FORMULA 14 ===\n" + df_to_tsv(f14_df))

    # ================= FORMULA 15 =================
    st.markdown("---")
    st.subheader("1️⃣5️⃣ 3-Day Backtest & Crossing History Tracker (Formulas 3 & 4)")

    summary_3days_f15 = []
    date_list = df['Date'].tolist() if 'Date' in df.columns else [f"Row #{i}" for i in range(len(df))]

    for col in available_cols:
        vals = [int(x) for x in df[col].dropna().tolist() if pd.notna(x) and 0 <= int(x) <= 99]
        if len(vals) >= 8:
            row_data = {"लोकेशन / गेम": col}
            pass_count = 0
            for offset in [3, 2, 1]:
                target_idx = len(vals) - offset
                if target_idx >= 5:
                    day_date = date_list[target_idx] if target_idx < len(date_list) else f"T-{offset}"
                    actual_result = vals[target_idx]
                    past_vals = vals[:target_idx]
                    last_trigger_num = past_vals[-1]
                    haruf_scores = {d: 0 for d in range(10)}
                    for num in past_vals:
                        haruf_scores[num // 10] += 1
                        haruf_scores[num % 10] += 1
                    follow_up_harufs = []
                    for i in range(len(past_vals) - 2):
                        if past_vals[i] == last_trigger_num:
                            f1, f2 = past_vals[i + 1], past_vals[i + 2]
                            follow_up_harufs.extend([f1 // 10, f1 % 10, f2 // 10, f2 % 10])
                    for h in follow_up_harufs:
                        if 0 <= h <= 9: haruf_scores[h] += 3
                    top_6 = sorted(sorted(haruf_scores.keys(), key=lambda x: haruf_scores[x], reverse=True)[:6])
                    crossing_str = "".join(map(str, top_6))
                    d1, d2 = actual_result // 10, actual_result % 10
                    is_pass = (d1 in top_6) and (d2 in top_6)
                    status_tag = "✅ पास" if is_pass else "❌ फेल"
                    if is_pass: pass_count += 1
                    row_data[f"📅 {day_date}"] = f"🎯 {actual_result:02d} | 🎲 ({crossing_str}) | {status_tag}"
            row_data["📊 3 दिन का स्कोर"] = f"{pass_count}/3 पास"
            summary_3days_f15.append(row_data)

    if summary_3days_f15:
        f15_df = pd.DataFrame(summary_3days_f15)
        st.dataframe(f15_df, use_container_width=True)
        render_excel_copy_box("Formula 15 Backtest", f15_df, "f15")
        master_copy_blocks.append("=== FORMULA 15 ===\n" + df_to_tsv(f15_df))
    else:
        st.warning("⚠️ बैकटेस्टिंग के लिए पर्याप्त डेटा उपलब्ध नहीं है।")

    # ================= MASTER COPY & EXPORT =================
    if master_copy_blocks:
        st.markdown("---")
        st.header("📦 Master Copy Box (सभी फ़ॉर्मूलों का एक साथ टेक्स्ट)")
        st.code("\n\n".join(master_copy_blocks), language="text")
