import io
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Deep Historical Pattern & Analytics Engine", layout="wide")

st.title("🔬 Deep Historical Pattern & Analytics Engine (Multi-Game Dashboard)")
st.write("CSV से हर गेम का आखिरी रिजल्ट अपने-आप लेकर साफ़ टेबल और Excel रिपोर्ट तैयार करता है।")

uploaded_file = st.file_uploader("अपनी CSV फ़ाइल यहाँ अपलोड करें", type=["csv"])

RASHI_MAP = {0: 5, 1: 6, 2: 7, 3: 8, 4: 9, 5: 0, 6: 1, 7: 2, 8: 3, 9: 4}


def get_rashi_digit(d):
    return RASHI_MAP.get(int(d), int(d))


def get_family(num):
    try:
        num = int(num)
        d1, d2 = num // 10, num % 10
        r1, r2 = get_rashi_digit(d1), get_rashi_digit(d2)
        fam = set()
        for a, b in [(d1, d2), (d1, r2), (r1, d2), (r1, r2)]:
            fam.add(a * 10 + b)
            fam.add(b * 10 + a)
        return sorted(fam)
    except Exception:
        return []


def get_haruf(num):
    try:
        num = int(num)
        return num // 10, num % 10
    except Exception:
        return None, None


def get_plat(num_val):
    try:
        return f"{int(num_val):02d}"[::-1]
    except Exception:
        return ""


def join_nums(items, two_digit=True):
    out = []
    for x in items:
        try:
            val = int(x)
            out.append(f"{val:02d}" if two_digit else str(val))
        except Exception:
            s = str(x).strip()
            if s:
                out.append(s)
    return ", ".join(out)


def build_excel_bytes(summary_rows, per_game_tables):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df = pd.DataFrame(summary_rows)
        summary_df.to_excel(writer, sheet_name="All_Games_Summary", index=False)

        for game, game_df in per_game_tables.items():
            sheet_name = game[:31]
            game_df.to_excel(writer, sheet_name=sheet_name, index=False)

    output.seek(0)
    return output.getvalue()


if uploaded_file is not None:
    df = pd.read_csv(uploaded_file)
    series_cols = ["DB", "SG", "FRBD", "GZBD", "GALI", "DSWR"]
    available_cols = [c for c in series_cols if c in df.columns]

    for c in available_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    st.success("✅ डेटाबेस लोड हो गया। हर गेम का आखिरी रिजल्ट अपने-आप पढ़ा जाएगा।")

    if st.button("🔥 Run Auto Scan & Prepare Excel", use_container_width=True):
        summary_rows = []
        per_game_tables = {}
        game_results = {}

        for col in available_cols:
            valid_series = df[col].dropna().astype(int)
            if valid_series.empty:
                continue

            last_result = int(valid_series.iloc[-1])
            t_idx = df[df[col] == last_result].index

            d1_idx = [i + 1 for i in t_idx if i + 1 < len(df)]
            d2_idx = [i + 2 for i in t_idx if i + 2 < len(df)]

            d1_vals = df.loc[d1_idx, col].dropna().astype(int)
            d2_vals = df.loc[d2_idx, col].dropna().astype(int)

            top_1d = d1_vals.value_counts().head(5)
            top_2d = d2_vals.value_counts().head(5)

            in_harufs = d1_vals.apply(lambda x: x // 10).value_counts().head(2).index.tolist() if not d1_vals.empty else []
            out_harufs = d1_vals.apply(lambda x: x % 10).value_counts().head(2).index.tolist() if not d1_vals.empty else []

            crossed_line1 = [f"{i}{o}" for i in in_harufs for o in out_harufs]
            crossed_line2 = [f"{o}{i}" for i in in_harufs for o in out_harufs]
            all_cross_digits = list(dict.fromkeys(in_harufs + out_harufs))
            total_16_cross = [f"{a}{b}" for a in all_cross_digits for b in all_cross_digits]

            seen_cross = set()
            l1_clean, l2_clean = [], []
            for n in crossed_line1:
                if n not in seen_cross:
                    l1_clean.append(n)
                    seen_cross.add(n)
            for n in crossed_line2:
                if n not in seen_cross:
                    l2_clean.append(n)
                    seen_cross.add(n)
            l3_clean = [n for n in total_16_cross if n not in seen_cross]
            pairs_list = [f"{h}{h}" for h in all_cross_digits]

            next_24h_numbers, haruf_in_24h, haruf_out_24h = [], [], []
            for match_i in t_idx:
                if match_i + 1 < len(df):
                    for c_24 in available_cols:
                        val_24 = df.loc[match_i + 1, c_24]
                        if pd.notna(val_24):
                            val_int = int(val_24)
                            next_24h_numbers.append(val_int)
                            hi, ho = get_haruf(val_int)
                            if hi is not None:
                                haruf_in_24h.append(hi)
                            if ho is not None:
                                haruf_out_24h.append(ho)

            top_24h_series = pd.Series(next_24h_numbers).value_counts().head(5) if next_24h_numbers else pd.Series(dtype=int)
            top_in_24h = pd.Series(haruf_in_24h).value_counts().head(3).index.tolist() if haruf_in_24h else []
            top_out_24h = pd.Series(haruf_out_24h).value_counts().head(3).index.tolist() if haruf_out_24h else []

            target_fam = get_family(last_result)
            fam_m1 = sum(1 for v in d1_vals.tolist() if v in target_fam)
            fam_m2 = sum(1 for v in d2_vals.tolist() if v in target_fam)
            total_opps = len(d1_vals) + len(d2_vals)
            fam_rate = round(((fam_m1 + fam_m2) / total_opps) * 100, 2) if total_opps > 0 else 0.0

            top_1d_list = top_1d.index.tolist()
            top_2d_list = top_2d.index.tolist()
            top_24h_list = top_24h_series.index.tolist()

            row_dict = {
                "Game": col,
                "Last Result": f"{last_result:02d}",
                "History Count": len(t_idx),
                "Family Rate %": fam_rate,
                "1-Day Follow-up": join_nums(top_1d_list),
                "1-Day Palat": join_nums([get_plat(x) for x in top_1d_list], two_digit=False),
                "2-Day Follow-up": join_nums(top_2d_list),
                "2-Day Palat": join_nums([get_plat(x) for x in top_2d_list], two_digit=False),
                "24-Hour Repeat": join_nums(top_24h_list),
                "24-Hour Palat": join_nums([get_plat(x) for x in top_24h_list], two_digit=False),
                "Top Ander Haruf": join_nums(top_in_24h, two_digit=False),
                "Top Bahar Haruf": join_nums(top_out_24h, two_digit=False),
                "Cross Line 1 (100)": join_nums(l1_clean, two_digit=False),
                "Cross Line 2 (50)": join_nums(l2_clean, two_digit=False),
                "Cross Line 3 (50)": join_nums(l3_clean, two_digit=False),
                "Pairs": join_nums(pairs_list, two_digit=False),
            }
            summary_rows.append(row_dict)

            game_df = pd.DataFrame(
                [
                    {"कैटेगरी": "Last Result", "लिस्ट": f"{last_result:02d}"},
                    {"कैटेगरी": "1-Day Follow-up", "लिस्ट": row_dict["1-Day Follow-up"]},
                    {"कैटेगरी": "1-Day Palat", "लिस्ट": row_dict["1-Day Palat"]},
                    {"कैटेगरी": "2-Day Follow-up", "लिस्ट": row_dict["2-Day Follow-up"]},
                    {"कैटेगरी": "2-Day Palat", "लिस्ट": row_dict["2-Day Palat"]},
                    {"कैटेगरी": "24-Hour Repeat", "लिस्ट": row_dict["24-Hour Repeat"]},
                    {"कैटेगरी": "24-Hour Palat", "लिस्ट": row_dict["24-Hour Palat"]},
                    {"कैटेगरी": "Top Ander Haruf", "लिस्ट": row_dict["Top Ander Haruf"]},
                    {"कैटेगरी": "Top Bahar Haruf", "लिस्ट": row_dict["Top Bahar Haruf"]},
                    {"कैटेगरी": "Cross Line 1 (100)", "लिस्ट": row_dict["Cross Line 1 (100)"]},
                    {"कैटेगरी": "Cross Line 2 (50)", "लिस्ट": row_dict["Cross Line 2 (50)"]},
                    {"कैटेगरी": "Cross Line 3 (50)", "लिस्ट": row_dict["Cross Line 3 (50)"]},
                    {"कैटेगरी": "Pairs", "लिस्ट": row_dict["Pairs"]},
                ]
            )
            per_game_tables[col] = game_df
            game_results[col] = (last_result, game_df)

        if summary_rows:
            st.subheader("📊 सभी गेम (Auto Last Result Summary)")
            st.dataframe(pd.DataFrame(summary_rows), use_container_width=True)

            excel_bytes = build_excel_bytes(summary_rows, per_game_tables)
            st.download_button(
                label="📥 Download Excel Report (.xlsx)",
                data=excel_bytes,
                file_name="games_auto_pattern_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

            tabs = st.tabs([f"🎯 {g}" for g in game_results.keys()])
            for tab, (g, (last_res, g_df)) in zip(tabs, game_results.items()):
                with tab:
                    st.markdown(f"**{g} — Auto Last Result: `{last_res:02d}`**")
                    st.dataframe(g_df, use_container_width=True, hide_index=True)
