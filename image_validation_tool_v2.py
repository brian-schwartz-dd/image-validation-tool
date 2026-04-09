"""Image–item validation (Streamlit v2): live **Processed X / Y** during a batch run.

Run from your home directory (or any path):
  streamlit run image_validation_tool_v2.py
"""
import os
import re
import threading
import time
from datetime import datetime
from io import StringIO
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import streamlit as st
from openai import OpenAI

FEEDBACK_FILE = Path(__file__).parent / "human_feedback.csv"
# Server-side CSV writes (Streamlit cannot trigger the browser Downloads folder without a click).
# Default folder: ~/Desktop/Photo_Updates/7.Audits (override with IMAGE_VALIDATION_OUTPUT_DIR).
_DEFAULT = os.environ.get("IMAGE_VALIDATION_OUTPUT_DIR") or str(
    Path.home() / "Desktop/Photo_Updates/7.Audits"
)
DEFAULT_OUTPUT_DIR = Path(_DEFAULT).expanduser()


def read_csv_robust(path_or_buffer, **kwargs):
    """Read CSV with UTF-8 first, then common legacy encodings (avoids UnicodeDecodeError)."""
    encodings = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
    last_err = None
    for enc in encodings:
        try:
            if hasattr(path_or_buffer, "seek"):
                path_or_buffer.seek(0)
            return pd.read_csv(path_or_buffer, encoding=enc, **kwargs)
        except UnicodeDecodeError as e:
            last_err = e
            continue
    if last_err:
        raise last_err
    raise RuntimeError("read_csv_robust: failed without error")


def load_feedback_examples(n=6):
    """Load human-verified examples for few-shot prompting."""
    if not FEEDBACK_FILE.exists():
        return ""
    df = read_csv_robust(FEEDBACK_FILE)
    if len(df) == 0:
        return ""
    df = df.tail(n)
    lines = ["Human-verified examples (follow these):"]
    for _, row in df.iterrows():
        lines.append(
            f'- "{row["item_name"][:55]}..." → {row["human_override"]} (model had said {row["model_decision"]})'
        )
    return "\n".join(lines)


def detect_columns(df):
    item_name_col = None
    image_url_col = None
    for col in df.columns:
        col_lower = col.lower().replace("_", "").replace(" ", "")
        if not item_name_col and any(
            x in col_lower for x in ["itemname", "productname", "name", "item"]
        ):
            item_name_col = col
        if not image_url_col and any(
            x in col_lower for x in ["imageurl", "photourl", "url", "image", "photo"]
        ):
            image_url_col = col
    return item_name_col, image_url_col


def safe_stem(name: str) -> str:
    base = Path(name).stem
    base = re.sub(r"[^\w\-]+", "_", base, flags=re.UNICODE).strip("_")[:80]
    return base or "audit"


def parse_model_response(response_text: str):
    match_decision = "UNCERTAIN"
    confidence = "UNKNOWN"
    reasoning = response_text
    for line in response_text.split("\n"):
        if line.startswith("MATCH:"):
            match_value = line.replace("MATCH:", "").strip()
            if "Yes" in match_value:
                match_decision = "YES"
            elif "No" in match_value:
                match_decision = "NO"
            else:
                match_decision = "UNCERTAIN"
        elif line.startswith("CONFIDENCE:"):
            confidence = line.replace("CONFIDENCE:", "").strip()
        elif line.startswith("REASONING:"):
            reasoning = line.replace("REASONING:", "").strip()
    return match_decision, confidence, reasoning


def make_gateway_client(portkey_api_key: str) -> OpenAI:
    return OpenAI(
        api_key="dummy",
        base_url="https://cybertron-service-gateway.doordash.team/v1",
        default_headers={"x-portkey-api-key": portkey_api_key},
    )


def validate_dataframe(
    df: pd.DataFrame,
    item_name_col: str,
    image_url_col: str,
    client: OpenAI,
    few_shot_block: str,
    model: str,
    row_delay_sec: float = 0.5,
    progress=None,
    progress_lock: Optional[threading.Lock] = None,
    completed_counter: Optional[list] = None,
    total_rows: int = 0,
    status_placeholder=None,
    file_label: str = "",
    file_index: int = 1,
    files_total: int = 1,
):
    """Validate every row; optional progress (main-thread Streamlit widgets) for batch X/Y."""
    results = []

    def bump_progress():
        if progress is None or completed_counter is None or progress_lock is None:
            return
        with progress_lock:
            completed_counter[0] += 1
            done = completed_counter[0]
            denom = max(total_rows, 1)
            progress.progress(min(done / denom, 1.0))
            if status_placeholder is not None:
                safe = file_label.replace("`", "'")
                status_placeholder.markdown(
                    f"Processed **{done:,}** / **{denom:,}** SKUs · "
                    f"file **{file_index}** / **{files_total}** · `{safe}`"
                )

    for _, row in df.iterrows():
        item_name = row[item_name_col]
        image_url = row[image_url_col]

        try:
            response = requests.head(image_url, timeout=10, allow_redirects=True)
            if response.status_code != 200:
                results.append(
                    {
                        item_name_col: item_name,
                        image_url_col: image_url,
                        "match_decision": "ERROR",
                        "confidence": None,
                        "reasoning": f"Failed to access image: HTTP {response.status_code}",
                    }
                )
                bump_progress()
                continue

            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": f"""Does this image show the product: "{item_name}"?
{few_shot_block}

Respond in this exact format:
MATCH: [Yes/No/Uncertain]
CONFIDENCE: [High/Medium/Low]
REASONING: [Brief explanation of why the image does or doesn't match the item name]

Be strict - if the image shows a different product than what's described, say No. For example:
- "York Peppermint Patty" should NOT match an image of beef patties
- "Lettuce" should match an image of lettuce
- "Organic Banana" should match bananas, even if organic status isn't visually confirmable""",
                            },
                            {"type": "image_url", "image_url": {"url": image_url}},
                        ],
                    }
                ],
                max_tokens=500,
            )

            response_text = completion.choices[0].message.content
            match_decision, confidence, reasoning = parse_model_response(response_text)

            results.append(
                {
                    item_name_col: item_name,
                    image_url_col: image_url,
                    "match_decision": match_decision,
                    "confidence": confidence,
                    "reasoning": reasoning,
                }
            )
            time.sleep(row_delay_sec)

        except Exception as e:
            results.append(
                {
                    item_name_col: item_name,
                    image_url_col: image_url,
                    "match_decision": "ERROR",
                    "confidence": None,
                    "reasoning": f"Error: {str(e)}",
                }
            )

        bump_progress()

    return pd.DataFrame(results)


def run_file_audit(
    file_label: str,
    df: pd.DataFrame,
    item_name_col: str,
    image_url_col: str,
    portkey_api_key: str,
    output_dir: Path,
    date_part: str,
    time_part: str,
    few_shot_block: str,
    model: str,
    row_delay_sec: float,
):
    """Worker: one OpenAI client per file (thread-safe). Writes CSV to disk.

    Do not pass Streamlit widgets here — workers run off the main thread and
    calling st.* from threads breaks runs (empty results, missing saved-file UI).
    """
    client = make_gateway_client(portkey_api_key)
    results_df = validate_dataframe(
        df,
        item_name_col,
        image_url_col,
        client,
        few_shot_block,
        model,
        row_delay_sec=row_delay_sec,
        progress=None,
        progress_lock=None,
        completed_counter=None,
        total_rows=0,
    )
    stem = safe_stem(file_label)
    output_dir = Path(output_dir)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        out_name = f"image_validation_results_{date_part}_{time_part}_{stem}.csv"
        out_path = output_dir / out_name
        results_df.to_csv(out_path, index=False)
    except OSError as e:
        raise RuntimeError(f"Could not save {output_dir}: {e}") from e
    return {
        "file_label": file_label,
        "path": out_path,
        "results_df": results_df,
        "rows": len(results_df),
    }


def upload_fingerprint(uploaded_files) -> tuple:
    """Filenames only — file `size` from Streamlit can change between reruns and would break session matching."""
    if not uploaded_files:
        return ()
    return tuple(f.name for f in uploaded_files)


def _norm_confidence(val) -> str:
    x = str(val).strip().upper()
    if x in ("HIGH", "MEDIUM", "LOW"):
        return x
    return "UNKNOWN"


def audit_diagnostics(df: pd.DataFrame) -> dict:
    """Counts for full audit breakdown (match × confidence)."""
    if df is None or len(df) == 0 or "match_decision" not in df.columns:
        return {
            "total_rows": 0,
            "by_match": {},
            "by_confidence": {},
            "yes_high": 0,
            "yes_any": 0,
            "no_any": 0,
            "uncertain_any": 0,
            "error_any": 0,
            "crosstab_rows": [],
        }
    md = df["match_decision"].fillna("UNKNOWN").astype(str).str.strip()
    if "confidence" in df.columns:
        conf = df["confidence"].map(_norm_confidence)
    else:
        conf = pd.Series(["UNKNOWN"] * len(df), index=df.index)
    by_match = md.value_counts().to_dict()
    by_conf = conf.value_counts().to_dict()
    yes_mask = md == "YES"
    yes_high = int((yes_mask & (conf == "HIGH")).sum())
    crosstab = (
        df.assign(_match=md, _conf=conf)
        .groupby(["_match", "_conf"], dropna=False)
        .size()
        .reset_index(name="count")
        .sort_values(["_match", "_conf"])
    )
    crosstab_rows = crosstab.rename(
        columns={"_match": "match_decision", "_conf": "confidence"}
    ).to_dict("records")
    return {
        "total_rows": len(df),
        "by_match": by_match,
        "by_confidence": by_conf,
        "yes_high": yes_high,
        "yes_any": int((md == "YES").sum()),
        "no_any": int((md == "NO").sum()),
        "uncertain_any": int((md == "UNCERTAIN").sum()),
        "error_any": int((md == "ERROR").sum()),
        "crosstab_rows": crosstab_rows,
    }


def render_validation_results(val: dict) -> None:
    """Show last run results + download; session_state persists for the browser session."""
    raw_csv = val.get("combined_csv") or ""
    try:
        combined = (
            pd.read_csv(StringIO(raw_csv))
            if raw_csv.strip()
            else pd.DataFrame()
        )
    except Exception:
        combined = pd.DataFrame()

    diag = val.get("diagnostics") or audit_diagnostics(combined)

    st.markdown("---")
    st.header("✅ Last completed audit")
    st.caption(
        "Stays here for this browser tab until you complete a new run or close the tab."
    )

    st.subheader("📈 Audit diagnostics")
    if diag.get("total_rows", 0) == 0:
        st.warning("No rows in the saved result set.")
    else:
        m1, m2, m3, m4, m5 = st.columns(5)
        with m1:
            st.metric("Rows processed", f"{diag['total_rows']:,}")
        with m2:
            st.metric("YES (all conf.)", f"{diag['yes_any']:,}")
        with m3:
            st.metric("YES + High confidence", f"{diag['yes_high']:,}")
        with m4:
            st.metric("NO", f"{diag['no_any']:,}")
        with m5:
            st.metric("UNCERTAIN / ERROR", f"{diag['uncertain_any'] + diag['error_any']:,}")

        st.markdown("**By match decision**")
        bm = diag.get("by_match") or {}
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("YES", f"{int(bm.get('YES', 0)):,}")
        with c2:
            st.metric("NO", f"{int(bm.get('NO', 0)):,}")
        with c3:
            st.metric("UNCERTAIN", f"{int(bm.get('UNCERTAIN', 0)):,}")
        with c4:
            st.metric("ERROR", f"{int(bm.get('ERROR', 0)):,}")

        st.markdown("**By confidence (all decisions)**")
        bc = diag.get("by_confidence") or {}
        d1, d2, d3, d4 = st.columns(4)
        with d1:
            st.metric("High", f"{int(bc.get('HIGH', 0)):,}")
        with d2:
            st.metric("Medium", f"{int(bc.get('MEDIUM', 0)):,}")
        with d3:
            st.metric("Low", f"{int(bc.get('LOW', 0)):,}")
        with d4:
            st.metric("Unknown", f"{int(bc.get('UNKNOWN', 0)):,}")

        ct = diag.get("crosstab_rows") or []
        if ct:
            st.markdown("**Match × confidence (full breakdown)**")
            st.dataframe(pd.DataFrame(ct), use_container_width=True, hide_index=True)

    st.markdown("---")
    st.header("📊 Saved files (automatic)")
    for row in val["audit_paths"]:
        st.markdown(f"- `{row['path']}` — {row['rows']} rows")
    if val.get("combined_path"):
        st.markdown(f"- `{val['combined_path']}` — {len(combined)} rows (merged)")
    st.success(f"Output directory: `{val['output_dir']}`")

    st.caption(
        "CSVs are on disk above; use download if you want a copy through the browser."
    )
    n_files = len(val.get("audit_paths") or [])
    dl_label = (
        "📥 Download results CSV"
        if n_files <= 1
        else "📥 Download combined CSV (all files)"
    )
    st.download_button(
        label=dl_label,
        data=raw_csv if raw_csv else val.get("combined_csv", ""),
        file_name=val.get("download_filename") or "image_validation_results_combined.csv",
        mime="text/csv",
        key="v2_download_combined_csv",
    )

    if len(combined) == 0:
        st.warning("Combined results table is empty; per-file CSVs above may still have data.")
        return

    st.markdown("---")
    st.header("📋 Results preview")

    f1, f2 = st.columns(2)
    with f1:
        decision_filter = st.multiselect(
            "Filter by match",
            options=["YES", "NO", "UNCERTAIN", "ERROR"],
            default=["YES", "NO", "UNCERTAIN", "ERROR"],
            key="decision_f_persist",
        )
    with f2:
        confidence_filter = st.multiselect(
            "Filter by confidence",
            options=["High", "Medium", "Low", "UNKNOWN"],
            default=["High", "Medium", "Low", "UNKNOWN"],
            key="conf_f_persist",
        )

    if "confidence" in combined.columns:
        conf_series = combined["confidence"].fillna("UNKNOWN")
    else:
        conf_series = pd.Series(["UNKNOWN"] * len(combined), index=combined.index)
    filtered = combined[
        (combined["match_decision"].isin(decision_filter))
        & (conf_series.isin(confidence_filter))
    ]
    st.dataframe(filtered, use_container_width=True, height=400)

    st.markdown("---")
    st.markdown("### 📝 Human feedback")
    st.markdown(
        "Add **human_override** (YES/NO) and upload in the sidebar to improve future runs."
    )


st.set_page_config(page_title="Image-Item Name Validator (v2)", layout="wide")

st.title("🔍 Image-Item Name Validation Tool")
st.caption("v2 — live batch progress (X/Y SKUs) while a run is in progress.")

# Show status banner if results exist
if st.session_state.get("validation_v2") is not None:
    st.success(
        "✅ **Validation results available below!** Scroll down to see download button and diagnostics. 👇",
        icon="✅"
    )

st.markdown(
    "Upload one or more CSVs with item names and image URLs to validate that images match their descriptions."
)

MODEL = "@openai-foundations/gpt-4o"

with st.sidebar:
    st.header("Configuration")
    portkey_api_key = st.text_input(
        "GenAI Gateway API Key",
        type="password",
        help="Enter your Portkey API key from the GenAI Gateway",
    )

    output_dir_input = st.text_input(
        "Save results to folder (auto)",
        value=str(DEFAULT_OUTPUT_DIR),
        help="Every run writes CSVs here immediately—no download click. Override with env IMAGE_VALIDATION_OUTPUT_DIR. Default: ~/Desktop/Photo_Updates/7.Audits.",
    )

    parallel_jobs = st.number_input(
        "Parallel sheet jobs",
        min_value=1,
        max_value=8,
        value=1,
        disabled=True,
        help="v2 processes files one at a time on the main thread so the progress bar can update after each image.",
    )

    st.markdown("---")
    st.markdown("### How to use:")
    st.markdown(
        """
    1. Enter your GenAI Gateway (Portkey) API key above
    2. Set the **auto-save output folder** (results are always written there)
    3. Upload one or more CSVs with:
       - Item name column (any name with 'item', 'name', 'product')
       - Image URL column (any name with 'url', 'image', 'photo')
    4. Map columns per file in the tabs (if needed)
    5. Click **Validate images**
    6. Results appear in the folder above as `image_validation_results_<date>_<time>_<upload_name>.csv` (plus `_combined.csv` if multiple files). **v2** shows **Processed X / Y** (all rows) while the run is active.
    7. **Download** and **audit diagnostics** stay below until you complete a new run or close the tab (even if the uploader clears)
    """
    )

    st.markdown("---")
    st.markdown("### 📤 Submit Human Feedback")
    st.markdown(
        "Upload reviewed CSV with **human_override** column (YES/NO) to improve future runs."
    )
    feedback_upload = st.file_uploader("Feedback CSV", type=["csv"], key="feedback")
    if feedback_upload:
        try:
            fb = read_csv_robust(feedback_upload)
            oc = next((c for c in fb.columns if "override" in c.lower()), None)
            if oc:
                override_vals = fb[oc].fillna("").astype(str).str.upper().str.strip()
                m = override_vals.isin(["YES", "NO"])
                n = m.sum()
                st.caption(f"{n} overrides found")
                if st.button("Save feedback", key="save_fb") and n > 0:
                    ic = next(
                        (
                            c
                            for c in fb.columns
                            if "item" in c.lower() and "name" in c.lower()
                        ),
                        fb.columns[0],
                    )
                    uc = next((c for c in fb.columns if "url" in c.lower()), fb.columns[1])
                    mc = "match_decision" if "match_decision" in fb.columns else None
                    rows = []
                    for _, r in fb.loc[m].iterrows():
                        rows.append(
                            {
                                "item_name": str(r[ic]),
                                "image_url": str(r[uc]),
                                "model_decision": str(r.get(mc, "?")),
                                "human_override": str(r[oc]).strip().upper(),
                                "notes": "Human",
                            }
                        )
                    new_df = pd.DataFrame(rows)
                    existing = (
                        read_csv_robust(FEEDBACK_FILE)
                        if FEEDBACK_FILE.exists()
                        else pd.DataFrame(
                            columns=[
                                "item_name",
                                "image_url",
                                "model_decision",
                                "human_override",
                                "notes",
                            ]
                        )
                    )
                    pd.concat([existing, new_df], ignore_index=True).to_csv(
                        FEEDBACK_FILE, index=False
                    )
                    st.success(f"Saved {len(new_df)} entries!")
            else:
                st.caption("Add human_override column (YES/NO)")
        except Exception as e:
            st.caption(f"Error: {e}")

    st.markdown("---")
    st.markdown("### Getting your GenAI API key:")
    st.markdown(
        """
    - Complete the **GenAI @ DoorDash** codelab
    - Join your team's GenAI workspace
    - Copy your **Portkey API key** from ML Workbench / Portkey
    - Ask your team lead if you need access
    """
    )

uploaded_files = st.file_uploader(
    "Upload CSV(s) with item names and image URLs",
    type=["csv"],
    accept_multiple_files=True,
    help="Upload one or many CSVs. Each file is audited; use parallel jobs to run several at once.",
)

if uploaded_files:
    output_dir = Path(output_dir_input.strip()).expanduser()
    fp = upload_fingerprint(uploaded_files)

    dataframes = []
    for uf in uploaded_files:
        df = read_csv_robust(uf)
        dataframes.append({"name": uf.name, "df": df})

    total_rows_all = sum(len(x["df"]) for x in dataframes)
    st.success(
        f"✅ Loaded {len(dataframes)} file(s), **{total_rows_all}** total rows"
    )

    tabs = st.tabs([d["name"] for d in dataframes])
    selections = []
    for tab, entry in zip(tabs, dataframes):
        with tab:
            df = entry["df"]
            item_guess, url_guess = detect_columns(df)
            c1, c2 = st.columns(2)
            with c1:
                item_col = st.selectbox(
                    "Item name column",
                    options=list(df.columns),
                    index=(
                        df.columns.get_loc(item_guess) if item_guess is not None else 0
                    ),
                    key=f"item_{entry['name']}",
                )
            with c2:
                url_col = st.selectbox(
                    "Image URL column",
                    options=list(df.columns),
                    index=(
                        df.columns.get_loc(url_guess)
                        if url_guess is not None
                        else min(1, len(df.columns) - 1)
                    ),
                    key=f"url_{entry['name']}",
                )
            with st.expander("Preview", expanded=False):
                st.dataframe(df[[item_col, url_col]].head(10))
            selections.append(
                {"name": entry["name"], "df": df, "item_col": item_col, "url_col": url_col}
            )

    col_btn1, col_btn2 = st.columns([1, 3])
    with col_btn1:
        run_validation = st.button("🚀 Validate images", type="primary")
    with col_btn2:
        if len(selections) > 1:
            st.caption(f"Will process {len(selections)} files with {total_rows_all:,} total rows")

    if run_validation:
        if not portkey_api_key:
            st.error("⚠️ Please enter your GenAI Gateway API key in the sidebar")
        else:
            st.info(f"🔄 Starting validation of {len(selections)} file(s)...")
            few_shot = load_feedback_examples(n=6)
            few_shot_block = f"\n\n{few_shot}" if few_shot else ""

            now = datetime.now()
            date_part = now.strftime("%Y%m%d")
            time_part = now.strftime("%H%M%S")

            audit_results = []
            failed_files = []  # Track failed files with errors
            total_rows_all = sum(len(sel["df"]) for sel in selections)
            status = None

            if total_rows_all == 0:
                st.warning("No data rows in uploaded file(s).")
            else:
                progress_bar = st.progress(0)
                status = st.empty()
                status.markdown("Starting…")

                completed_counter = [0]
                lock = threading.Lock()
                client = make_gateway_client(portkey_api_key)
                n_files = len(selections)

                for fi, sel in enumerate(selections, start=1):
                    try:
                        results_df = validate_dataframe(
                            sel["df"],
                            sel["item_col"],
                            sel["url_col"],
                            client,
                            few_shot_block,
                            MODEL,
                            row_delay_sec=0.5,
                            progress=progress_bar,
                            progress_lock=lock,
                            completed_counter=completed_counter,
                            total_rows=total_rows_all,
                            status_placeholder=status,
                            file_label=sel["name"],
                            file_index=fi,
                            files_total=n_files,
                        )
                        stem = safe_stem(sel["name"])
                        output_dir.mkdir(parents=True, exist_ok=True)
                        out_name = (
                            f"image_validation_results_{date_part}_{time_part}_{stem}.csv"
                        )
                        out_path = output_dir / out_name
                        results_df.to_csv(out_path, index=False)
                        audit_results.append(
                            {
                                "file_label": sel["name"],
                                "path": out_path,
                                "results_df": results_df,
                                "rows": len(results_df),
                            }
                        )
                    except Exception as e:
                        err = f"{type(e).__name__}: {e}" if str(e) else repr(e)
                        failed_files.append({"name": sel['name'], "error": err})
                        st.error(f"❌ **Failed to process file: {sel['name']}**\n\nError: {err}")
                        # Log more details for debugging
                        if "API" in err or "auth" in err.lower():
                            st.error("💡 This looks like an API authentication issue. Check your GenAI Gateway API key.")
                        elif "column" in err.lower():
                            st.error(f"💡 Column mapping issue. Available columns: {', '.join(sel['df'].columns)}")

                progress_bar.progress(1.0)

                # Show immediate summary
                st.markdown("---")
                st.markdown("## ✅ Validation Complete!")
                st.markdown(
                    f"**Successfully processed:** {len(audit_results)} of {len(selections)} files\n\n"
                    f"**Status:** Scroll down to see full results, download button, and diagnostics"
                )

                if failed_files:
                    st.error(f"⚠️ **{len(failed_files)} file(s) failed processing:**")
                    for ff in failed_files:
                        with st.expander(f"❌ {ff['name']} - Click to see error"):
                            st.code(ff['error'])

            combined = (
                pd.concat([r["results_df"] for r in audit_results], ignore_index=True)
                if audit_results
                else pd.DataFrame()
            )

            combined_path = None
            try:
                output_dir.mkdir(parents=True, exist_ok=True)
                if len(audit_results) > 1 and len(combined) > 0:
                    combined_path = (
                        output_dir
                        / f"image_validation_results_{date_part}_{time_part}_combined.csv"
                    )
                    combined.to_csv(combined_path, index=False)
            except OSError as e:
                st.error(f"Could not save combined CSV to {output_dir}: {e}")

            if not audit_results:
                if total_rows_all > 0 and status is not None:
                    status.text("❌ No audit finished successfully — check the error(s) above.")
                    st.error(
                        "⚠️ **No files were processed successfully!** Check the error messages above. "
                        "Common issues: invalid API key, network errors, or missing columns in CSV files."
                    )
            else:
                if status is not None:
                    status.text(
                        "✅ Validation complete — scroll down to see results, download button, and diagnostics"
                    )
                # Show immediate success summary
                st.success(
                    f"✅ **Processed {len(audit_results)} of {len(selections)} files successfully!** "
                    f"Scroll down to see download button and diagnostics."
                )
                if len(audit_results) < len(selections):
                    failed_count = len(selections) - len(audit_results)
                    st.warning(
                        f"⚠️ {failed_count} file(s) failed validation. Check error messages above for details."
                    )

            if audit_results:
                dl_name = (
                    f"image_validation_results_{date_part}_{time_part}_{safe_stem(audit_results[0]['file_label'])}.csv"
                    if len(audit_results) == 1
                    else f"image_validation_results_combined_{date_part}_{time_part}.csv"
                )
                st.session_state["validation_v2"] = {
                    "fingerprint": fp,
                    "combined_csv": combined.to_csv(index=False),
                    "audit_paths": [
                        {"path": str(r["path"]), "rows": len(r["results_df"])}
                        for r in audit_results
                    ],
                    "combined_path": str(combined_path) if combined_path else None,
                    "output_dir": str(output_dir.resolve()),
                    "download_filename": dl_name,
                    "diagnostics": audit_diagnostics(combined),
                }

else:
    st.info("👆 Upload one or more CSV files to get started")

    st.markdown("---")
    st.markdown("### Example CSV format:")
    example_df = pd.DataFrame(
        {
            "item_name": [
                "York Peppermint Patty",
                "Organic Lettuce",
                "Ground Beef Patties",
            ],
            "image_url": [
                "https://example.com/peppermint.jpg",
                "https://example.com/lettuce.jpg",
                "https://example.com/beef.jpg",
            ],
        }
    )
    st.dataframe(example_df)

val_last = st.session_state.get("validation_v2")
if val_last is not None:
    st.markdown("---")
    st.markdown("# 🎯 VALIDATION RESULTS (DOWNLOAD & DIAGNOSTICS BELOW)")
    st.markdown("### Results from your last validation run - Download button is in this section ⬇️")
    render_validation_results(val_last)
else:
    if uploaded_files:
        st.info("👆 Click 'Validate images' button above to run validation. Results will appear here.")
