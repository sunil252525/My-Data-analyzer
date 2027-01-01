import io
import urllib.parse
import numpy as np
import pandas as pd
import streamlit as st

# --- Streamlit Page Config ---
st.set_page_config(page_title="Advanced All-in-One Analytics & Diagnostic Engine", layout="wide")

st.title("🎯 All-in-One Game Analytics & Deep Diagnostic Dashboard")
st.write("संतुलित पैटर्न, ऑडिटेड सिंगल, ऑल-गेम सीक्वेंस स्कैनर और सीधे Excel Copy-Paste / Download के साथ।")

# --- RASHI & FAMILY HELPER ---
RASHI_MAP = {0: 5, 1: 6, 2: 7, 3: 8, 4: 9, 5: 0, 6: 1, 7: 2, 8: 3, 9: 4}


def get_rashi_digit(d):
    return RASHI_MAP.get(int(d), int(d))


def get_family_numbers(num):
    try:
        num = int(num)
        d1, d2 = num // 10, num % 10
        r1, r2 = get_rashi_digit(d1), get_rashi_digit(d2)
        fam = set()
        for a, b in [(d1, d2), (d1, r2), (r1, d2), (r1, r2)]:
            fam.add(a * 10 + b)
            fam.add(b * 10 + a)
        return list(fam)
    except Exception:
        return []


def analyze_balanced_crossing(df, column_name, window_size):
    vals = df[column_name].dropna().tolist()
    valid_vals = [int(x) for x in vals if str(x).strip().lstrip("-").isdigit() and 0 <= int(x) <= 99]
    if len(valid_vals) < 10:
        return None

    last_num = valid_vals[-1]
    haruf_scores = {d: 0.0 for d in range(10)}

    recent_slice = valid_vals[-window_size:]
    for idx, num in enumerate(recent_slice):
        recency_boost = 1.0 + (idx / len(recent_slice)) * 1.5
        haruf_scores[num // 10] += recency_boost
        haruf_scores[num % 10] += recency_boost

    for i in range(len(valid_vals) - 2):
        if valid_vals[i] == last_num:
            f1, f2 = valid_vals[i + 1], valid_vals[i + 2]
            haruf_scores[f1 // 10] += 2.5
            haruf_scores[f1 % 10] += 2.5
            haruf_scores[f2 // 10] += 1.5
            haruf_scores[f2 % 10] += 1.5

    ranked_harufs = sorted(haruf_scores.keys(), key=lambda x: haruf_scores[x], reverse=True)
    return {
        "last_num": f"{last_num:02d}",
        "single_haruf": str(ranked_harufs[0]),
        "haruf_4_str": ", ".join(map(str, sorted(ranked_harufs[:4]))),
        "haruf_6_str": ", ".join(map(str, sorted(ranked_harufs[:6]))),
        "single_h_int": ranked_harufs[0],
    }


def get_audited_single_direct_number(sub_df, column_name, window_size):
    vals = sub_df[column_name].dropna().tolist()
    valid_vals = [int(x) for x in vals if str(x).strip().lstrip("-").isdigit() and 0 <= int(x) <= 99]
    if len(valid_vals) < 10:
        return None

    last_num = valid_vals[-1]
    num_scores = {n: 1.0 for n in range(100)}

    for idx, num in enumerate(valid_vals[-window_size:]):
        num_scores[num] += 0.1 + (idx / window_size) * 0.4

    direct_matches = 0
    for i in range(len(valid_vals) - 1):
        if valid_vals[i] == last_num:
            direct_matches += 1
            num_scores[valid_vals[i + 1]] += 6.0

    for i in range(len(valid_vals) - 2):
        if valid_vals[i] == last_num:
            num_scores[valid_vals[i + 2]] += 3.5

    if direct_matches < 3:
        for fn in get_family_numbers(last_num):
            if fn in num_scores:
                num_scores[fn] += 4.0

    in_c = {d: 0.0 for d in range(10)}
    out_c = {d: 0.0 for d in range(10)}
    for num in valid_vals[-window_size:]:
        in_c[num // 10] += 1.0
        out_c[num % 10] += 1.0

    crossing_num = max(in_c, key=in_c.get) * 10 + max(out_c, key=out_c.get)
    num_scores[crossing_num] += 5.0

    best_single_num = max(num_scores, key=num_scores.get)
    return {
        "last_num": f"{last_num:02d}",
        "single_direct": f"{best_single_num:02d}",
        "score": round(num_scores[best_single_num], 1),
    }


def compute_all_game_sequence(df, available_cols):
    flat_sequence = []
    for r_idx in range(len(df)):
        for c_name in available_cols:
            val = df.loc[r_idx, c_name]
            if pd.notna(val):
                flat_sequence.append(int(val))

    game_latest = {}
    for col in available_cols:
        v_series = df[col].dropna()
        if not v_series.empty:
            game_latest[col] = int(v_series.iloc[-1])

    breakdown = []
    master_nexts = []
    seq_singles = []

    for col, target_val in game_latest.items():
        market_nexts = []
        for i in range(len(flat_sequence) - 1):
            if flat_sequence[i] == target_val:
                nx_val = flat_sequence[i + 1]
                market_nexts.append(nx_val)
                master_nexts.append(nx_val)

        if market_nexts:
            counts = pd.Series(market_nexts).value_counts()
            top_m = f"{int(counts.index[0]):02d}"
            seq_singles.append(top_m)
            breakdown.append(
                {
                    "Game": col,
                    "Last": f"{target_val:02d}",
                    "Seq Single": top_m,
                    "Hits": int(counts.iloc[0]),
                }
            )
        else:
            breakdown.append({"Game": col, "Last": f"{target_val:02d}", "Seq Single": "--", "Hits": 0})

    m_series = pd.Series(master_nexts).value_counts() if master_nexts else pd.Series(dtype=int)
    maha_single = f"{int(m_series.index[0]):02d}" if not m_series.empty else "--"
    top_10_seq = [f"{int(k):02d}" for k in m_series.head(10).keys()] if not m_series.empty else []

    return {
        "breakdown": breakdown,
        "seq_singles_list": seq_singles,
        "seq_singles_str": ", ".join(seq_singles),
        "maha_single": maha_single,
        "maha_hits": int(m_series.iloc[0]) if not m_series.empty else 0,
        "top_10_seq_str": ", ".join(top_10_seq),
    }


def build_excel_bytes(combined_rows, single_rows, seq_rows, maha_summary_rows, past_10_rows):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame(combined_rows).to_excel(writer, sheet_name="Balanced_Single", index=False)
        pd.DataFrame(single_rows).to_excel(writer, sheet_name="Audited_Single", index=False)
        if seq_rows:
            pd.DataFrame(seq_rows).to_excel(writer, sheet_name="AllGame_Seq", index=False)
        if maha_summary_rows:
            pd.DataFrame(maha_summary_rows).to_excel(writer, sheet_name="Maha_Sanyojak", index=False)
        if past_10_rows:
            pd.DataFrame(past_10_rows).to_excel(writer, sheet_name="Past_10_Days", index=False)
    output.seek(0)
    return output.getvalue()


# --- FILE UPLOADER ---
uploaded_file = st.file_uploader("📂 कृपया अपनी CSV फ़ाइल यहाँ अपलोड करें", type=["csv"])

if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    df.columns = df.columns.str.strip()

    series_cols = ["DB", "SG", "FRBD", "GZBD", "GALI", "DSWR"]
    available_cols = [c for c in series_cols if c in df.columns]

    if available_cols:
        for c in available_cols:
            df[c] = pd.to_numeric(df[c], errors="coerce")
            df.loc[(df[c] < 0) | (df[c] > 99), c] = np.nan

        st.sidebar.header("⚙️ एल्गोरिथम कंट्रोल (Formula Tuning)")
        recent_days = st.sidebar.slider(
            "हाल के कितने दिनों (रिकॉर्ड्स) को मुख्य आधार बनाएं?",
            min_value=15,
            max_value=180,
            value=45,
            step=5,
        )

        balanced_results = {}
        single_results_map = {}
        for col in available_cols:
            b_res = analyze_balanced_crossing(df, col, recent_days)
            s_res = get_audited_single_direct_number(df, col, recent_days)
            if b_res:
                balanced_results[col] = b_res
            if s_res:
                single_results_map[col] = s_res

        seq_data = compute_all_game_sequence(df, available_cols)

        single_list_all_games = ", ".join(
            [single_results_map[c]["single_direct"] for c in available_cols if c in single_results_map]
        )

        combined_excel_rows = []
        single_excel_rows = []
        seq_map = {r["Game"]: r["Seq Single"] for r in seq_data["breakdown"]}

        for col in available_cols:
            b_res = balanced_results.get(col)
            s_res = single_results_map.get(col)
            if b_res and s_res:
                combined_excel_rows.append(
                    {
                        "Game": col,
                        "Last Result": b_res["last_num"],
                        "Single Haruf": b_res["single_haruf"],
                        "4 Haruf Crossing": b_res["haruf_4_str"],
                        "6 Haruf Crossing": b_res["haruf_6_str"],
                        "Audited Single": s_res["single_direct"],
                        "All-Game Seq Single": seq_map.get(col, "--"),
                        "All Games Single List": single_list_all_games,
                    }
                )
                single_excel_rows.append(
                    {
                        "Game": col,
                        "Last Result": s_res["last_num"],
                        "Single Direct": s_res["single_direct"],
                        "Seq Single": seq_map.get(col, "--"),
                        "Score": s_res["score"],
                    }
                )

        maha_summary_rows = [
            {
                "Maha Sanyojak Single": seq_data["maha_single"],
                "Hits": seq_data["maha_hits"],
                "6-Game Seq Singles": seq_data["seq_singles_str"],
                "Top 10 Seq Numbers": seq_data["top_10_seq_str"],
            }
        ]

        date_col = next(
            (c for c in df.columns if any(k in c.lower() for k in ["date", "tarik", "din", "day"])),
            None,
        )
        past_10_rows = []
        for col in available_cols:
            raw_full = df[col].dropna().tolist()
            if len(raw_full) >= 15:
                total_len = len(df)
                start_idx = max(10, total_len - 10)
                for idx in range(start_idx, total_len):
                    res_past = get_audited_single_direct_number(df.iloc[:idx], col, recent_days)
                    if res_past:
                        date_label = str(df.loc[idx, date_col]) if date_col else f"Row {idx + 1}"
                        actual_val = f"{int(df.loc[idx, col]):02d}" if pd.notna(df.loc[idx, col]) else "--"
                        past_10_rows.append(
                            {
                                "Game": col,
                                "Date/Row": date_label,
                                "Actual": actual_val,
                                "Single Predicted": res_past["single_direct"],
                            }
                        )

        if combined_excel_rows:
            st.download_button(
                label="📥 Download Excel (.xlsx)",
                data=build_excel_bytes(
                    combined_excel_rows, single_excel_rows, seq_data["breakdown"], maha_summary_rows, past_10_rows
                ),
                file_name="analytics_with_seq_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

        tab1, tab2, tab3 = st.tabs(
            [
                "🎯 1. Balanced + Audited + Seq Boxes",
                "🔥 2. Audited Single & All-Game Sequence",
                "🔍 3. पिछले महीने की गहराई से जांच (Data Audit)",
            ]
        )

        # ==========================================
        # TAB 1: BALANCED + SIDE-BY-SIDE BOXES
        # ==========================================
        with tab1:
            st.subheader(f"📊 संतुलित पैटर्न क्रॉसिंग (पिछले {recent_days} दिनों के ट्रेंड पर आधारित)")
            analysis_results = []
            full_box_messages = []
            all_unique_harufs = set()

            for col in available_cols:
                res = balanced_results.get(col)
                s_res = single_results_map.get(col)
                if res:
                    single_num = s_res["single_direct"] if s_res else "--"
                    analysis_results.append(
                        {
                            "लोकेशन / गेम": col,
                            "🎯 ताज़ा रिज़ल्ट": res["last_num"],
                            "👑 सिंगल हरूफ़ (1 Haruf)": f"🔥 {res['single_haruf']} (अंदर/बाहर)",
                            "⚡ 4 हरूफ़ क्रॉसिंग": res["haruf_4_str"],
                            "🔥 6 हरूफ़ क्रॉसिंग": res["haruf_6_str"],
                            "🎯 ऑडिट सिंगल": single_num,
                            "🔗 Seq सिंगल": seq_map.get(col, "--"),
                        }
                    )
                    all_unique_harufs.add(res["single_h_int"])
                    full_box_messages.append(
                        f"🎯 *{col}* (Last: {res['last_num']})\n"
                        f"👑 हरूफ़: *{res['single_haruf']}* | 🎯 Audit: *{single_num}* | 🔗 Seq: *{seq_map.get(col, '--')}*"
                    )

            if analysis_results:
                st.dataframe(pd.DataFrame(analysis_results), use_container_width=True, hide_index=True)

                # साइड-बाय-साइड बॉक्स (ऑडिट सिंगल vs ऑल-गेम सीक्वेंस 6 नंबर)
                box_left, box_right = st.columns(2)
                with box_left:
                    st.markdown("### 🎯 ऑडिट सिंगल नंबर बॉक्स (Audited)")
                    st.code(single_list_all_games, language="text")
                with box_right:
                    st.markdown("### 🔗 ऑल-गेम सीक्वेंस 6 नंबर बॉक्स (Tab 2)")
                    st.code(seq_data["seq_singles_str"] or "--", language="text")

                # महा-संयोजक बॉक्स
                st.markdown("### 🔥 महा-संयोजक बॉक्स (Overall All-Game Top Single)")
                m_col1, m_col2 = st.columns([1, 2])
                with m_col1:
                    st.code(seq_data["maha_single"], language="text")
                with m_col2:
                    st.code(seq_data["top_10_seq_str"] or "--", language="text")

                st.markdown("📋 **खाली Excel में सीधे Paste करें:**")
                tsv_combined = pd.DataFrame(combined_excel_rows).to_csv(sep="\t", index=False)
                st.text_area("Excel Copy-Paste", value=tsv_combined, height=160, key="excel_tab1")

                sorted_unique = sorted(all_unique_harufs)
                unique_crossing_str = ", ".join(map(str, sorted_unique))
                st.markdown("### 🔗 सभी गेम के सिंगल हरूफ़ की संयुक्त क्रॉसिंग")
                st.code(unique_crossing_str, language="text")

                full_whatsapp_text = (
                    "📊 *COMPLETE DAILY ANALYTICS REPORT* 📊\n\n"
                    + "\n\n---\n\n".join(full_box_messages)
                    + f"\n\n🎯 *Audit Singles:* [{single_list_all_games}]"
                    + f"\n🔗 *Seq 6 Singles:* [{seq_data['seq_singles_str']}]"
                    + f"\n🔥 *Maha Sanyojak:* *{seq_data['maha_single']}*"
                )
                wa_full_url = f"https://api.whatsapp.com/send?text={urllib.parse.quote(full_whatsapp_text)}"
                st.markdown(
                    f'<a href="{wa_full_url}" target="_blank">'
                    f'<button style="background-color:#25D366; color:white; border:none; padding:12px 20px; '
                    f'font-size:16px; border-radius:8px; cursor:pointer; font-weight:bold; width:100%;">'
                    f"📲 समरी बॉक्स WhatsApp पर भेजें"
                    f"</button></a>",
                    unsafe_allow_html=True,
                )

        # ==========================================
        # TAB 2: AUDITED SINGLE + ALL-GAME SEQUENCE
        # ==========================================
        with tab2:
            st.subheader("🎯 ऑडिटेड सिंगल + ऑल-गेम सटीक क्रमिक स्कैनर")
            single_results = []
            for col in available_cols:
                res = single_results_map.get(col)
                if res:
                    single_results.append(
                        {
                            "लोकेशन / गेम": col,
                            "🎯 ताज़ा रिज़ल्ट": res["last_num"],
                            "👑 ऑडिट सिंगल (No Palat)": res["single_direct"],
                            "🔗 ऑल-गेम Seq सिंगल": seq_map.get(col, "--"),
                            "⭐ स्कोर": f"{res['score']} pts",
                        }
                    )

            if single_results:
                res_df_2 = pd.DataFrame(single_results)
                st.dataframe(res_df_2, use_container_width=True, hide_index=True)

                b1, b2, b3 = st.columns(3)
                with b1:
                    st.markdown("**🎯 ऑडिट सिंगल बॉक्स:**")
                    st.code(single_list_all_games, language="text")
                with b2:
                    st.markdown("**🔗 6-गेम Seq सिंगल बॉक्स:**")
                    st.code(seq_data["seq_singles_str"] or "--", language="text")
                with b3:
                    st.markdown("**🔥 महा-संयोजक बॉक्स:**")
                    st.code(seq_data["maha_single"], language="text")

                st.markdown("**📋 ऑल-गेम के टॉप 10 नंबर:**")
                st.code(seq_data["top_10_seq_str"] or "--", language="text")

                st.markdown("---")
                st.markdown("### 📅 पिछले 10 दिनों के सिंगल नंबर (Date-Wise Rolling Box)")
                history_game = st.selectbox("डेट-वाइज इतिहास देखने के लिए गेम चुनें:", available_cols, key="hist_game_select")
                game_10_rows = [r for r in past_10_rows if r["Game"] == history_game]
                if game_10_rows:
                    past_10_text = "\n".join(
                        [
                            f"Date/Row: {r['Date/Row']} | Actual: {r['Actual']} ➔ Single Predicted: {r['Single Predicted']}"
                            for r in game_10_rows
                        ]
                    )
                    st.code(past_10_text, language="text")
                else:
                    st.warning("इस गेम में पिछले 10 दिनों की गणना के लिए पर्याप्त डेटा उपलब्ध नहीं है।")

        # ==========================================
        # TAB 3: DEEP DATA & LAST MONTH AUDIT
        # ==========================================
        with tab3:
            st.subheader("🔍 पिछले महीने के रिजल्ट्स और अंकों की गहराई से जांच (Audit)")
            audit_col1, audit_col2 = st.columns(2)
            with audit_col1:
                selected_game = st.selectbox(
                    "गेम / लोकेशन चुनें:",
                    available_cols,
                    index=available_cols.index("FRBD") if "FRBD" in available_cols else 0,
                )
            with audit_col2:
                audit_days = st.selectbox("कितने दिनों का रिकॉर्ड देखना है?", [30, 60, 90, 180], index=0)

            raw_series = df[selected_game].dropna().tolist()
            clean_series = [int(x) for x in raw_series if str(x).strip().lstrip("-").isdigit() and 0 <= int(x) <= 99]

            if clean_series:
                last_n_vals = clean_series[-audit_days:]
                digit_counts = {d: 0 for d in range(10)}
                for num in last_n_vals:
                    digit_counts[num // 10] += 1
                    digit_counts[num % 10] += 1

                audit_df = pd.DataFrame(
                    {
                        "अंक (Haruf)": [str(d) for d in range(10)],
                        "पिछले दिनों में कुल बार आया": [digit_counts[d] for d in range(10)],
                        "प्रतिशत (%)": [round((digit_counts[d] / (len(last_n_vals) * 2)) * 100, 1) for d in range(10)],
                    }
                ).sort_values(by="पिछले दिनों में कुल बार आया", ascending=False)

                c1, c2 = st.columns([1.2, 1])
                with c1:
                    st.dataframe(audit_df, use_container_width=True, hide_index=True)
                with c2:
                    chart_data = pd.DataFrame(
                        {"अंक": [str(d) for d in range(10)], "गिनती": [digit_counts[d] for d in range(10)]}
                    ).set_index("अंक")
                    st.bar_chart(chart_data)

                st.code(", ".join([f"{v:02d}" for v in last_n_vals]), language="text")
    else:
        st.error("CSV फ़ाइल में DB, SG, FRBD, GZBD, GALI, DSWR में से कोई भी कॉलम नहीं मिला!")
else:
    st.info("कृपया आगे बढ़ने के लिए ऊपर दी गई जगह पर अपनी CSV फ़ाइल अपलोड करें।")
