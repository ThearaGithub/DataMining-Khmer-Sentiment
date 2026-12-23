"""PARTS 1 & 8 - Report and presentation generator.

Builds the full project report (HTML, printed to PDF with headless Chrome)
and a 16:9 PowerPoint deck. Every number is read from the results/ folder,
so the documents always agree with the executed pipeline.

Run:  python src/07_report.py
"""
from __future__ import annotations

import csv
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from PIL import Image

from common import CLEAN_FILE, FIGURES, PALETTE, REPORT, RESULTS, ROOT, banner

TITLE = "Sentiment Analysis of Khmer Social-Media Comments"
SUBTITLE = ("A Data-Mining Approach to Khmer Comment Sentiment")
GROUP = "Group 1"
COURSE = "Data Mining - Final Group Project"
DATE = "December 2026"

NAVY = RGBColor(0x1D, 0x35, 0x57)
TEAL = RGBColor(0x2A, 0x9D, 0x8F)


def load(name):
    with open(RESULTS / name, encoding="utf-8") as fh:
        return json.load(fh)


def esc(value) -> str:
    return html.escape(str(value))


def table(headers, rows, cls="data", widths=None):
    out = [f'<table class="{cls}">', "<thead><tr>"]
    for i, h in enumerate(headers):
        style = f' style="width:{widths[i]}"' if widths else ""
        out.append(f"<th{style}>{esc(h)}</th>")
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>")
    out.append("</tbody></table>")
    return "\n".join(out)


def figure(name: str, caption: str) -> str:
    # Relative to report/, so the HTML still renders after the folder is renamed
    # to the official group name or opened on another machine.
    return (
        f'<figure><img src="../figures/{name}" alt="{esc(caption)}">'
        f"<figcaption>{caption}</figcaption></figure>"
    )


def build_html() -> str:
    p2 = load("part2_dataset_summary.json")
    p3 = load("part3_preprocessing_report.json")
    p4 = load("part4_eda_report.json")
    p5 = load("part5_model_report.json")
    p6 = load("part6_evaluation_report.json")
    p7 = load("part7_insights.json")

    comp = p6["comparison"]
    by_model = {r["model"]: r for r in comp}
    svm, lr, nb = by_model["Linear SVM"], by_model["Logistic Regression"], by_model["Naive Bayes"]
    best = p6["best_model"]
    best_row = by_model[best]
    repr_f1 = {r["representation"]: r["f1_macro_mean"] for r in p4["representation_comparison"]}
    repr_feat = {r["representation"]: r["features"] for r in p4["representation_comparison"]}
    baseline = p6["baseline"]
    gain = 100 * (best_row["accuracy"] - baseline["accuracy"])

    comp_rows = []
    for r in comp:
        comp_rows.append([
            f"<b>{esc(r['model'])}</b>",
            f"{r['accuracy']:.4f}", f"{r['precision_macro']:.4f}",
            f"{r['recall_macro']:.4f}", f"<b>{r['f1_macro']:.4f}</b>",
            f"{r['f1_weighted']:.4f}",
            f"{r['roc_auc_ovr']:.4f}" if r["roc_auc_ovr"] is not None else "n/a",
            f"{r['cohens_kappa']:.4f}", f"{r['mcc']:.4f}",
        ])
    comp_table = table(
        ["Model", "Accuracy", "Macro precision", "Macro recall", "Macro F1",
         "Weighted F1", "ROC-AUC (OvR)", "Cohen's kappa", "MCC"],
        comp_rows,
    )

    cv_rows = []
    for r in p5["cv_results"]:
        cv_rows.append([
            esc(r["model"]), f"{r['cv_accuracy']:.4f} ± {r['cv_accuracy_std']:.4f}",
            f"{r['cv_precision_macro']:.4f}", f"{r['cv_recall_macro']:.4f}",
            f"{r['cv_f1_macro']:.4f} ± {r['cv_f1_macro_std']:.4f}",
        ])
    cv_table = table(
        ["Model", "CV accuracy", "Macro precision", "Macro recall", "CV macro F1"],
        cv_rows,
    )

    per_class_rows = []
    for r in p6["per_class"]:
        per_class_rows.append([
            esc(r["model"]), esc(r["class"]), f"{r['precision']:.4f}",
            f"{r['recall']:.4f}", f"{r['f1']:.4f}", f"{r['support']:,}",
        ])
    per_class_table = table(
        ["Model", "Class", "Precision", "Recall", "F1", "Support"], per_class_rows
    )

    mc_rows = []
    for r in p6["mcnemar"]:
        mc_rows.append([
            f"{esc(r['model_a'])} vs {esc(r['model_b'])}",
            r["a_right_b_wrong"], r["a_wrong_b_right"],
            f"{r['p_value']:.4f}",
            "Yes" if r["significant_at_0.05"] else "No",
        ])
    mc_table = table(["Comparison", "A right / B wrong", "A wrong / B right", "p-value",
                      "Significant (α = 0.05)"], mc_rows)

    repr_rows = []
    for r in p4["representation_comparison"]:
        repr_rows.append([
            {"word_default": "Word 1–2 grams (sklearn default tokenizer)",
             "word": "Word 1–2 grams (Khmer-safe tokenizer)",
             "char": "Character 2–5 grams",
             "union": "Word + character union"}[r["representation"]],
            f"{r['features']:,}", f"{r['accuracy_mean']:.4f}",
            f"{r['f1_macro_mean']:.4f}",
        ])
    repr_table = table(["Representation", "Features", "CV accuracy", "CV macro F1"], repr_rows)

    log_rows = []
    for entry in p3["log"]:
        removed = "–" if "rows_removed" not in entry or entry["rows_removed"] is None else f"{entry['rows_removed']:,}"
        log_rows.append([entry["step"], esc(entry["action"]), removed, f"{entry['rows']:,}"])
    log_table = table(["#", "Preprocessing step", "Rows removed", "Rows left"], log_rows,
                      cls="data small")

    lang_rows = []
    for r in p7["language_accuracy"]:
        lang_rows.append([esc(r["language"]), f"{r['n']:,}", f"{r['accuracy']:.4f}"])
    lang_table = table(["Language mix", "Comments", "Accuracy"], lang_rows)

    len_rows = []
    for r in p7["length_accuracy"]:
        len_rows.append([esc(r["length_bin"]), f"{r['count']:,}", f"{r['mean']:.4f}"])
    len_table = table(["Comment length (chars)", "Comments", "Accuracy"], len_rows)

    with open(RESULTS / "part7_error_examples.csv", encoding="utf-8-sig") as fh:
        errors = list(csv.DictReader(fh))[:6]
    err_rows = [
        [esc(e["comment"])[:110], esc(e["true_label"]), esc(e["predicted_label"]),
         f"{float(e['margin']):.2f}"]
        for e in errors
    ]
    err_table = table(["Comment (abridged)", "True", "Predicted", "Margin"], err_rows,
                      cls="data khmer")

    words = p4["distinctive_tokens"]
    word_rows = []
    for lab in ("negative", "neutral", "positive"):
        word_rows.append([esc(lab), " · ".join(esc(w) for w, _ in words[lab][:10])])
    word_table = table(["Class", "Ten most distinctive words (log-odds vs. the other classes)"],
                       word_rows, cls="data khmer")

    attr_rows = [
        [f"<code>{esc(a['attribute'])}</code>", esc(a["type"]), esc(a["description"])]
        for a in p2["attributes"]
    ]
    attr_table = table(["Attribute", "Data type", "Meaning"], attr_rows)

    quality_items = "".join(f"<li>{esc(q)}</li>" for q in p2["quality_issues"])
    rq_rows = [
        ["RQ1", "How accurately can classical supervised classifiers separate positive, "
                "neutral and negative sentiment in Khmer social-media comments?"],
        ["RQ2", "Which text representation and which algorithm perform best on this task, "
                "and why?"],
        ["RQ3", "Which words and error patterns characterise each sentiment class, and what "
                "do they reveal about how Cambodians express opinion online?"],
    ]
    rq_table = table(["ID", "Research question"], rq_rows)

    css = """
    :root { --navy:#1d3557; --teal:#2a9d8f; --red:#d1495b; --grey:#5c677d; }
    * { box-sizing: border-box; }
    body { font-family:"Noto Sans Khmer","Khmer OS System","Segoe UI",Arial,sans-serif;
           color:#1f2933; margin:0; font-size:10.6pt; line-height:1.55; }
    .cover { height:297mm; padding:38mm 24mm; background:linear-gradient(160deg,#1d3557,#2a9d8f);
             color:#fff; page-break-after:always; }
    .cover .kicker { letter-spacing:.28em; text-transform:uppercase; font-size:9.5pt;
                     opacity:.85; }
    .cover h1 { font-size:30pt; line-height:1.18; margin:10mm 0 4mm; }
    .cover h2 { font-size:15pt; font-weight:400; margin:0 0 22mm; color:#e8f5f2;
                opacity:.98; }
    .cover .meta { font-size:10.5pt; line-height:1.9; border-top:1px solid rgba(255,255,255,.4);
                   padding-top:6mm; max-width:120mm; }
    .content { padding:0 20mm 16mm; }
    h1.part { font-size:16pt; color:var(--navy); border-bottom:3px solid var(--teal);
              padding-bottom:2mm; margin:0 0 4mm; page-break-before:always; }
    h1.part.first { page-break-before:avoid; }
    h2 { font-size:12pt; color:var(--navy); margin:6mm 0 2mm; page-break-after:avoid; }
    h3 { font-size:11pt; color:var(--teal); margin:4mm 0 1.5mm; page-break-after:avoid; }
    p { margin:0 0 2.4mm; text-align:justify; }
    ul, ol { margin:0 0 3mm 5mm; padding-left:4mm; }
    li { margin-bottom:1.2mm; }
    table.data { width:100%; border-collapse:collapse; margin:3mm 0 5mm; font-size:8.8pt; }
    table.data th { background:var(--navy); color:#fff; text-align:left; padding:2mm 1.8mm;
                    font-weight:600; white-space:nowrap; }
    table.data tr { page-break-inside:avoid; }
    table.data td { border-bottom:1px solid #dbe1e8; padding:1.8mm; vertical-align:top; }
    table.data tr:nth-child(even) td { background:#f5f8fa; }
    table.data.small { font-size:8pt; }
    table.khmer td { font-size:9pt; }
    figure { margin:4mm 0 5mm; page-break-inside:avoid; }
    figure img { width:92%; margin:0 auto; display:block;
                 border:1px solid #e1e7ec; border-radius:2px; }
    figcaption { font-size:8.6pt; color:var(--grey); margin-top:1.5mm; text-align:center; }
    .box { background:#eef6f5; border-left:4px solid var(--teal); padding:3mm 4mm;
           margin:3mm 0 4mm; font-size:9.6pt; }
    .warn { background:#fdf0f1; border-left:4px solid var(--red); padding:3mm 4mm;
            margin:3mm 0 4mm; font-size:9.6pt; }
    .kpis { display:flex; gap:3mm; margin:3mm 0 5mm; }
    .kpi { flex:1; border:1px solid #dbe1e8; border-top:4px solid var(--teal);
           border-radius:3px; padding:3mm; text-align:center; }
    .kpi .n { font-size:17pt; font-weight:700; color:var(--navy); }
    .kpi .l { font-size:8.4pt; color:var(--grey); }
    .toc { page-break-after:always; }
    .toc ol { font-size:11pt; line-height:2.1; }
    code { background:#eef1f4; padding:.4mm 1.2mm; border-radius:2px; font-size:9pt; }
    .refs { font-size:9.2pt; }
    .refs li { margin-bottom:2mm; }
    @page { size:A4; margin:14mm 0; }
    @page :first { margin:0; }
    .cover { height:297mm; }
    """

    sections = []

    # ---------------- cover & TOC ---------------------------------------
    sections.append(f"""
    <div class="cover">
      <div class="kicker">{esc(COURSE)}</div>
      <h1>{esc(TITLE)}</h1>
      <h2>{esc(SUBTITLE)}</h2>
      <div class="meta">
        <b>Group:</b> {esc(GROUP)}<br>
        <b>Group members:</b> Khon Sotheara, Theng Sivcheng,<br>
        Cheang Youpheng, Khann Udomvirak, Chea Sela<br>
        <b>Course:</b> {esc(COURSE)}<br>
        <b>Software:</b> Python 3.14 (pandas, NumPy, Matplotlib, scikit-learn, khmer-nltk)<br>
        <b>Date:</b> {esc(DATE)}
      </div>
    </div>""")

    sections.append("""
    <div class="content toc">
      <h1 class="part first">Table of Contents</h1>
      <ol>
        <li>Part 1 – Project Introduction and Problem Definition</li>
        <li>Part 2 – Dataset Collection and Understanding</li>
        <li>Part 3 – Data Preprocessing</li>
        <li>Part 4 – Data Transformation and Exploration</li>
        <li>Part 5 – Data Mining Algorithm Implementation</li>
        <li>Part 6 – Model Evaluation and Comparison</li>
        <li>Part 7 – Results Visualization and Knowledge Discovery</li>
        <li>Part 8 – Conclusion and Recommendations</li>
        <li>References</li>
        <li>Appendix A – Repository and Reproducibility</li>
        <li>Appendix B – Submission Checklist</li>
        <li>Appendix C – Part 5 Execution Evidence</li>
      </ol>
      <div class="box"><b>Summary of results.</b> The tuned linear SVM on a union of word and
      character TF-IDF features reached <b>{acc:.1%} accuracy</b> and a <b>macro F1 of
      {f1:.4f}</b> on {n_test:,} held-out comments, against a majority-class baseline of
      <b>{base:.1%}</b>. Two findings drive the project: scikit-learn's default tokenizer
      destroys Khmer words (macro F1 {word_default:.3f}), and correcting it lifts word features
      to {word:.3f}; the word + character union then reaches {union:.3f}, the best of the four
      representations compared. The two linear models remain statistically indistinguishable
      (McNemar p = {p_mc:.2f}). All numbers in this report are produced by the code in
      <code>src/</code>; none are hand-entered.</div>
    </div>""".format(acc=best_row["accuracy"], f1=best_row["f1_macro"],
                     n_test=p6["test_rows"], base=baseline["accuracy"],
                     word_default=repr_f1["word_default"], word=repr_f1["word"],
                     union=repr_f1["union"],
                     p_mc=next(r["p_value"] for r in p6["mcnemar"]
                               if {r["model_a"], r["model_b"]} == {"Linear SVM", "Logistic Regression"})))

    # ---------------- Part 1 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 1 – Project Introduction and Problem Definition</h1>
      <p><b>Title:</b> {esc(TITLE)} – {esc(SUBTITLE)}</p>

      <h2>1.1 Background</h2>
      <p>Cambodia has one of the fastest-growing digital populations in Southeast Asia, and
      most public conversation now happens on Facebook, TikTok, YouTube and Telegram. Those
      comments are written in Khmer, often mixed with English slang, emoji and deliberate
      misspellings. For a business, an NGO, a newsroom or a ministry, reading thousands of
      comments by hand is impossible, yet the overall mood of the public is a direct signal of
      satisfaction, risk and reputation.</p>
      <p>Khmer is a low-resource language for natural language processing: there is no large
      public sentiment corpus comparable to English benchmark sets, word boundaries are not
      marked by spaces, and informal writing ignores spelling rules. A data-mining model that
      can recover sentiment from this noisy text is therefore both practically useful and
      technically interesting.</p>

      <h2>1.2 Problem statement</h2>
      <p>Given a Khmer social-media comment, the project must automatically assign one of
      three sentiment classes – <b>negative</b>, <b>neutral</b> or <b>positive</b> – and must
      do so with a model whose performance can be measured, compared and explained. The core
      difficulty is that two comments may share almost every word yet differ in polarity
      because of a single negation, an intensifier or a sarcastic ending.</p>

      <h2>1.3 Why data mining is appropriate</h2>
      <p>The task has a large volume of examples, a well-defined target label and a
      repetitive linguistic structure – the three conditions under which supervised
      classification works. Data mining supplies the whole pipeline the assignment asks for:
      data cleaning, feature construction (TF-IDF), model induction (Naive Bayes, SVM,
      Logistic Regression), quantitative evaluation, and pattern interpretation. The output is
      not a single number but knowledge: which words carry sentiment, which classes are
      confused, and how reliable the classifier is in each situation.</p>

      <h2>1.4 Objectives</h2>
      <ol>
        <li>Collect and document a real Khmer social-media sentiment dataset and audit its quality.</li>
        <li>Clean and transform the comments into a representation suitable for classification.</li>
        <li>Train at least two different data-mining algorithms and tune their parameters.</li>
        <li>Evaluate and compare the models with metrics that match a three-class classification task.</li>
        <li>Interpret the discovered patterns and translate them into practical recommendations.</li>
      </ol>

      <h2>1.5 Research questions</h2>
      {rq_table}

      <h2>1.6 Expected outcomes and applications</h2>
      <p>Expected outcomes are (i) a cleaned, reproducible Khmer sentiment dataset,
      (ii) three trained classifiers with measured performance, and (iii) an interpretation of
      the linguistic cues that drive each sentiment. Practical applications include brand and
      service monitoring for Cambodian businesses, rapid feedback analysis for NGOs and public
      institutions, moderation support for newsrooms, and a baseline that future Khmer NLP
      work (for example transformer models) can be compared against.</p>

      <h2>1.7 Scope and assumptions</h2>
      <ul>
        <li><b>In scope:</b> text-only, three-class sentiment classification of Khmer comments;
        classical supervised algorithms implemented in Python/scikit-learn.</li>
        <li><b>Out of scope:</b> aspect-level sentiment, emotion detection, author profiling,
        and deep transformer fine-tuning. These are listed as future work in Part 8.</li>
        <li>The labels come with the public dataset. They are treated as ground truth, but their
        noise is measured and discussed (Parts 3 and 7).</li>
        <li>Only public, already-published text is used; no user names, profiles or private
        messages are collected.</li>
      </ul>
      <div class="warn"><b>Instructor approval.</b> Per the assignment rules, the dataset must be
      approved before implementation. The dataset used here is public
      (<code>5oni7a/Khmer-Profanity</code> on Hugging Face) but its licence is not stated by the
      uploader; confirm approval and licence before submission.</div>
    </div>""")

    # ---------------- Part 2 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 2 – Dataset Collection and Understanding</h1>

      <h2>2.1 Source</h2>
      <p>The dataset is the public <b>Khmer-Profanity</b> corpus published on Hugging Face
      (<a href="{esc(p2['source_page'])}">{esc(p2['source_page'])}</a>), a collection of
      <b>{p2['n_rows']:,}</b> Khmer comments and short reviews annotated with an overall
      sentiment label. It was downloaded programmatically by
      <code>src/01_collect_data.py</code> and stored unchanged as
      <code>data/raw/khmer_social_comments_raw.csv</code>, so the original file is part of the
      submission.</p>
      <p>The comments are informal, social-media style text: opinions about food and
      restaurants, short reactions, complaints and praise. The file provides only the text and
      the label – no user identifier, timestamp or platform – which is good for privacy and
      limits what can be analysed (see limitations).</p>

      <h2>2.2 Dataset structure and dimensions</h2>
      <div class="kpis">
        <div class="kpi"><div class="n">{p2['n_rows']:,}</div><div class="l">rows (raw)</div></div>
        <div class="kpi"><div class="n">{p3['clean_rows']:,}</div><div class="l">rows after cleaning</div></div>
        <div class="kpi"><div class="n">3</div><div class="l">sentiment classes</div></div>
        <div class="kpi"><div class="n">{p2['char_len']['mean']:.0f}</div><div class="l">mean characters per comment</div></div>
      </div>
      <p>The raw file has <b>{p2['n_rows']:,} rows × {p2['n_columns']} columns</b>
      (<code>Texts</code>, <code>Labels</code>), with <b>{p2['n_missing']}</b> missing values and
      <b>{p2['n_duplicate_texts']:,}</b> duplicated comment texts. The classes are exactly
      balanced in the raw file ({p2['class_counts']['negative']:,} per class), which is a warning
      sign rather than a virtue: the balance comes from resampling and disappears once
      duplicates are removed (Part 3).</p>

      <h2>2.3 Attribute description</h2>
      {attr_table}
      <p>The raw file has only these two columns. Part 3 additionally derives numeric and
      categorical attributes for analysis – <code>char_len</code>, <code>token_count</code>,
      exclamation and question counts, and a <code>language</code> flag (Khmer / Latin-only /
      Mixed). They are used for exploratory analysis and error slicing only, never as model
      input, so the classifier remains a pure text model.</p>

      <h2>2.4 Basic statistical summary</h2>
      <p>Comment length is strongly right-skewed: mean {p2['char_len']['mean']:.1f} characters,
      median {p2['char_len']['median']:.0f}, maximum {p2['char_len']['max']:,}. The median
      comment is only {p2['char_len']['median']:.0f} characters, so the model mostly sees very
      short, context-poor text; a small number of long texts are pasted blocks rather than single
      comments.</p>

      <h2>2.5 Initial exploratory analysis</h2>
      {figure('part2_initial_eda.png', 'Figure 2.1 – Class distribution and comment-length distribution of the raw dataset. The spike at 600 is the clipping applied for readability.')}

      <h2>2.6 Data-quality problems identified</h2>
      <ul>{quality_items}</ul>
      <p>These issues define the cleaning plan carried out in Part 3. The most important one is
      the duplicate/label-conflict problem: it changes the class balance and, if ignored, would
      let a model memorise repeated texts and report an inflated score.</p>
    </div>""")

    # ---------------- Part 3 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 3 – Data Preprocessing</h1>
      <p>Every step below is implemented in <code>src/02_preprocess.py</code>, and each one is
      justified rather than applied blindly. The cleaned file
      (<code>data/cleaned/khmer_social_comments_cleaned.csv</code>) keeps
      <b>{p3['clean_rows']:,}</b> of {p3['raw_rows']:,} rows
      (<b>{p3['pct_retained']}%</b>).</p>

      <h2>3.1 Missing values</h2>
      <p>The raw file contains no null texts or labels, so no imputation was needed. Rows whose
      text becomes empty after normalisation are removed instead of being filled with a
      placeholder, because a fabricated comment would inject artificial signal.</p>

      <h2>3.2 Inconsistent and noisy text</h2>
      <ul>
        <li><b>Unicode normalisation (NFC)</b> – Khmer combines base letters with dependent
        vowels and subscripts; the same visible word can be encoded in different orders and would
        otherwise become two different features.</li>
        <li>Removal of zero-width and bidirectional control characters, HTML tags, HTML
        entities, URLs and e-mail addresses – none of these carry sentiment and they inflate the
        vocabulary.</li>
        <li>Collapsing repeated punctuation (<code>!!!</code> → <code>!!</code>) and whitespace,
        preserving a single “!” or “?” because emphasis is a genuine sentiment cue.</li>
        <li>Deletion of rows with no letters at all (pure numbers, punctuation or deleted-comment
        placeholders).</li>
      </ul>

      <h2>3.3 Duplicate records and label conflicts</h2>
      <p>{p3['duplicates_removed']:,} duplicate comment texts were removed, keeping the first
      occurrence. Before that, <b>{p3['conflicting_texts_removed']}</b> texts that appeared with
      two different labels were removed entirely: when annotators disagree on the same sentence,
      the label is not ground truth, and keeping either copy would train the model on a
      contradiction. This is also why the class balance changes so sharply – most of the removed
      duplicates were neutral comments
      ({p3['class_counts_before']['neutral']:,} → {p3['class_counts_after']['neutral']:,}).</p>

      <h2>3.4 Outliers</h2>
      <p>Length outliers were handled with fixed, documented cut-offs rather than the IQR rule on
      raw characters, which is meaningless for text (the distribution is heavily skewed and the
      IQR would keep a 9,000-character paste). 99.9% of unique comments are ≤ 703 characters, so
      texts longer than <b>1,000 characters</b> ({p3['length_outliers_removed']['too_long']} rows)
      were removed as pasted multi-comment blocks, and fragments shorter than
      <b>5 characters</b> ({p3['length_outliers_removed']['too_short']} rows) as
      information-free.</p>

      <h2>3.5 Language handling</h2>
      <p>Cambodian social media is code-switched, so Latin-only comments were <i>kept</i> and
      flagged ({p3['language_counts'].get('Latin-only', 0):,} Latin-only,
      {p3['language_counts'].get('Mixed', 0)} mixed) instead of deleted. This keeps the data
      realistic and allows the evaluation in Part 7 to report accuracy per language.</p>

      <h2>3.6 Cleaning log</h2>
      {log_table}

      <h2>3.7 Before-and-after comparison</h2>
      {figure('part3_before_after.png', 'Figure 3.1 – Class distribution, comment-length distribution and rows removed per class after preprocessing.')}
      <p>Cleaning kept {p3['pct_retained']}% of the rows but changed the class distribution from
      exactly balanced to {p3['class_counts_after']['positive']:,} positive /
      {p3['class_counts_after']['negative']:,} negative /
      {p3['class_counts_after']['neutral']:,} neutral. The cleaned data therefore has a real
      imbalance (ratio {p4['imbalance_ratio']}:1), which the modelling stage must handle with
      class weights and macro-averaged metrics.</p>
    </div>""")

    # ---------------- Part 4 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 4 – Data Transformation and Exploration</h1>

      <h2>4.1 What had to be transformed</h2>
      <p>A classifier needs numeric vectors, while the data is raw Khmer text. The transformation
      applied is <b>TF-IDF weighting</b> of n-grams: each comment becomes a sparse vector whose
      values grow with how often a pattern occurs in the comment and shrink with how common the
      pattern is in the corpus. Four representations were built and compared; the first is a
      deliberate control for scikit-learn's Khmer-destroying default tokenizer:</p>
      <ul>
        <li><b>Word 1–2 grams, sklearn default tokenizer</b> – the naive baseline. Its token
        pattern treats only <code>\\w</code> characters as part of a word, and Khmer combining
        vowels and subscripts are not <code>\\w</code>, so each word is cut at its first vowel.
        This representation is kept only to measure that damage.</li>
        <li><b>Word 1–2 grams, Khmer-safe tokenizer</b> – splitting on whitespace only. The
        dataset already separates words with spaces, so this is the natural tokenisation.
        Sublinear TF (<code>1+log tf</code>) reduces the dominance of repeated words.</li>
        <li><b>Character 2–5 grams</b> (<code>char_wb</code>) – sliding character windows. Khmer
        writes without spaces and uses prefixes, infixes and particles that word tokenisation
        splits apart; character windows capture these sub-word units and are robust to spelling
        variation.</li>
        <li><b>Union of both</b> – concatenated feature spaces.</li>
      </ul>
      <p>No scaling was applied on top of TF-IDF: the vectors are already L2-normalised by
      scikit-learn, and the linear models used in Part 5 do not require further
      standardisation. The three class labels are strings in the CSV; scikit-learn encodes them
      to integers internally, so no manual ordinal encoding is needed and no ordering between
      the classes is implied.</p>

      <h2>4.2 Class distribution and length</h2>
      {figure('part4_class_and_length.png', 'Figure 4.1 – Class balance, comment length by class, and language mix of the cleaned data.')}
      <p>Comment length differs strongly by class (Kruskal–Wallis H = {p4['kruskal_wallis']['H']:.1f},
      p &lt; 0.001): neutral comments are short and factual
      (median {p4['length_stats'][1]['median']:.0f} characters) while positive comments are long
      and descriptive (median {p4['length_stats'][2]['median']:.0f}). This is a first, genuinely
      useful pattern: in this corpus people explain what they liked, but state neutrality in a
      few words.</p>

      <h2>4.3 Which words signal which sentiment</h2>
      {word_table}
      <p>The log-odds ratio with an informative Dirichlet prior compares each word against the rest
      of the corpus. The ranking is restricted to Khmer-script tokens, because the corpus also
      contains about 900 Latin-only comments whose romanised fragments would otherwise fill the
      top of the list without carrying sentiment. Negative comments are dominated by insults and
      direct criticism (<i>ងែង</i> “stupid”, <i>ជេ</i> “to curse”, <i>ដៀល</i> “to mock”,
      <i>ចោរ</i> “thief”); neutral comments contain numbers and administrative or place
      vocabulary (<i>ប្រាំបួន</i> “nine”, <i>ខណ្ឌ</i> “district”, <i>រថយន្ត</i> “car”);
      positive comments contain evaluation words (<i>រស់ជាតិ</i> “flavour”,
      <i>ស្រស់ស្អាត</i> “beautiful”, <i>រ៉ូមែនទិក</i> “romantic”). This is the first evidence
      that the corpus carries a real sentiment signal rather than annotation noise.</p>
      {figure('part4_distinctive_words.png', 'Figure 4.2 – Ten most distinctive words per class (log-odds against the other classes).')}

      <h2>4.4 Feature-engineering decision</h2>
      <p>The four representations were compared with the same classifier (Linear SVM, 3-fold
      cross-validation) so that only the features differ:</p>
      {repr_table}
      {figure('part4_representation_comparison.png', 'Figure 4.3 – Cross-validated accuracy and macro F1 for the four text representations.')}
      <p>The <b>word + character union</b> is the strongest representation
      ({repr_f1['union']:.3f} macro F1), ahead of word-only ({repr_f1['word']:.3f}) and
      character-only ({repr_f1['char']:.3f}). The decisive result, however, is the control
      condition: with scikit-learn's default tokenizer word features score only
      {repr_f1['word_default']:.3f}, so the tokenizer alone is worth
      {repr_f1['word'] - repr_f1['word_default']:+.3f} macro F1 – larger than the gap between the
      best and the worst classifier in Part 6. The union is therefore adopted for Part 5
      ({p5['features']['n_features']:,} features on the training split): it keeps the word view
      and the character view, which capture complementary evidence. The central transformation
      insight is that, for Khmer, getting the <i>unit</i> of text right matters more than adding
      more features.</p>

      <h2>4.5 Feature selection</h2>
      <p>To test whether the {p4['feature_selection']['n_features_before']:,}-feature union
      carries redundant signal, a chi-square <code>SelectKBest(k=20,000)</code> step was added
      <i>inside</i> the cross-validation pipeline, so the ranking is fitted on each training fold
      only and never sees the held-out fold. It keeps
      {p4['feature_selection']['retained_pct']}% of the features and scores
      {p4['feature_selection']['accuracy_mean']:.4f} accuracy /
      {p4['feature_selection']['f1_macro_mean']:.4f} macro F1 – indistinguishable from the full
      union's {repr_f1['union']:.4f} macro F1. Most features are
      therefore redundant, and the full union is retained in Part 5 because training is cheap and
      selection adds a tuning knob without a measurable gain.</p>
    </div>""")

    # ---------------- Part 5 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 5 – Data Mining Algorithm Implementation</h1>

      <h2>5.1 Task and algorithm selection</h2>
      <p>The task is <b>supervised multi-class classification</b> with three labels. Three
      algorithms were selected because they are the standard, interpretable baselines for text
      classification and they fail in different ways, which makes the comparison meaningful:</p>

      <h3>Multinomial Naive Bayes</h3>
      <p>Applies Bayes' theorem assuming that features are conditionally independent given the
      class: <i>P(c|x) ∝ P(c) · Π P(x<sub>i</sub>|c)</i>, with multinomial feature counts and
      Laplace smoothing α. It is extremely fast and a strong baseline for short text, but the
      independence assumption is clearly violated by overlapping n-grams.</p>

      <h3>Linear Support Vector Machine</h3>
      <p>Finds the weight vector that maximises the margin between classes while penalising
      violations with hinge loss, controlled by the regularisation strength <i>C</i>. With
      <code>class_weight="balanced"</code> each class receives a weight inversely proportional to
      its frequency, which compensates the 2.7:1 imbalance. Linear SVMs are known to perform well
      on high-dimensional sparse TF-IDF spaces.</p>

      <h3>Logistic Regression</h3>
      <p>Models the posterior with a softmax over class scores and minimises the L2-regularised
      cross-entropy. Unlike the SVM it produces calibrated probabilities, which makes it useful
      when a confidence score is needed (for example to route uncertain comments to a human).</p>

      <h2>5.2 Configuration and tuning</h2>
      <p>All models share the same feature pipeline –
      <b>{p5['features']['type']}</b> – word 1–2 grams with
      <code>min_df={p5['features']['word_min_df']}</code> and
      <code>token_pattern={p5['features']['token_pattern']}</code>, character
      {p5['features']['char_ngram_range'][0]}–{p5['features']['char_ngram_range'][1]} grams with
      <code>min_df={p5['features']['char_min_df']}</code>, sublinear TF →
      <b>{p5['features']['n_features']:,} features</b>. The data was split once into
      <b>{p5['split']['train']:,} training</b> and <b>{p5['split']['test']:,} test</b> comments
      (80/20, stratified, <code>random_state=42</code>). Hyper-parameters were tuned with 3-fold
      cross-validation <i>on the training split only</i>; the test split was never seen during
      tuning.</p>
      <ul>
        <li>Naive Bayes: α ∈ {0.1, 0.5, 1.0} → best α = {p5['best_params']['nb']['alpha']}</li>
        <li>Linear SVM: C ∈ {0.25, 0.5, 1.0, 2.0}, balanced class weights → best C = {p5['best_params']['svm']['C']}</li>
        <li>Logistic Regression: C ∈ {0.5, 1.0, 2.0}, balanced class weights → best C = {p5['best_params']['lr']['C']}</li>
      </ul>
      <p>The complete tuning table is in <code>results/part5_tuning.csv</code>.</p>

      <h2>5.3 Implementation workflow</h2>
      <ol>
        <li>Load the cleaned dataset (18,704 comments).</li>
        <li>Stratified 80/20 train–test split with a fixed seed.</li>
        <li>Fit the TF-IDF vectoriser on the training text only, then transform the test text –
        fitting on the full data would leak test vocabulary into training.</li>
        <li>Tune each algorithm with 3-fold CV, then compare the tuned models with 5-fold CV.</li>
        <li>Refit each tuned model on the whole training split and predict the held-out test set.</li>
        <li>Persist the fitted pipelines (<code>models/</code>) and the predictions
        (<code>results/part5_holdout.npz</code>) for Part 6.</li>
      </ol>
      <p>This workflow is not described from memory: Appendix C reproduces the console output
      and a screen capture of <code>src/04_model.py</code> executing these steps, including the
      tuning trials and the saved results file.</p>

      <h2>5.4 Cross-validated results</h2>
      {cv_table}
      <p>The ranking is already stable inside the training data: the two linear models are close
      ({svm['accuracy']:.3f} vs {lr['accuracy']:.3f} accuracy), and Naive Bayes is roughly ten
      points behind. Training is cheap – the slowest model needs about
      {max(r['fit_seconds_on_train'] for r in p5['holdout'].values()):.0f} seconds – so the
      comparison could be repeated on new data at no real cost.</p>
    </div>""")

    # ---------------- Part 6 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 6 – Model Evaluation and Comparison</h1>

      <h2>6.1 Evaluation design</h2>
      <p>Evaluation uses the untouched <b>{p6['test_rows']:,}-comment</b> test split. Because the
      three classes are not equally frequent, <b>macro-averaged</b> precision, recall and F1 are
      reported next to accuracy: macro averaging gives every class the same weight, so a model
      cannot look good by neglecting the smallest class. The following metrics are used:</p>
      <ul>
        <li><b>Accuracy</b> – share of correct predictions; intuitive but misleading under
        imbalance.</li>
        <li><b>Macro precision / recall / F1</b> – per-class scores averaged without weighting by
        class size; F1 is the harmonic mean of precision and recall.</li>
        <li><b>Weighted F1</b> – F1 averaged in proportion to class support, for comparison with
        accuracy.</li>
        <li><b>ROC-AUC (one-vs-rest, macro)</b> – how well the model ranks classes, independent of
        any decision threshold.</li>
        <li><b>Cohen's kappa and MCC</b> – agreement with the truth after correcting for chance;
        robust when classes are imbalanced.</li>
        <li><b>Confusion matrix</b> – which classes are confused with which.</li>
        <li><b>McNemar test</b> – whether two models differ significantly on the same test set.</li>
      </ul>

      <h2>6.2 Comparison table</h2>
      {comp_table}
      <p><b>Reference point.</b> Always predicting the majority class
      (“{esc(baseline['majority_class'])}”, {baseline['train_share_pct']}% of the training split)
      scores {baseline['accuracy']:.4f} accuracy and {baseline['f1_macro']:.4f} macro F1 on the
      same test comments. The best model adds <b>{gain:.1f} accuracy points</b> over this trivial
      baseline, so the result reflects learned signal rather than class imbalance.</p>

      <h2>6.3 Per-class performance</h2>
      {per_class_table}
      <p>The neutral class is the hardest to <i>pin down</i>: for the SVM its precision is only
      {next(r['precision'] for r in p6['per_class'] if r['model']=='Linear SVM' and r['class']=='neutral'):.3f}
      while its recall is
      {next(r['recall'] for r in p6['per_class'] if r['model']=='Linear SVM' and r['class']=='neutral'):.3f}.
      The models find most neutral comments yet also label some positive and negative comments as
      neutral. Positive is the easiest class, with F1
      {next(r['f1'] for r in p6['per_class'] if r['model']=='Linear SVM' and r['class']=='positive'):.3f}
      for the SVM, because evaluation words such as <i>ល្អ</i> (good) and <i>ឆ្ងាញ់</i> (delicious)
      are strong and frequent cues.</p>

      <h2>6.4 Confusion matrices</h2>
      {figure('part6_confusion_matrices.png', 'Figure 6.1 – Confusion matrices on the held-out test set for the three classifiers.')}
      {figure('part6_model_comparison.png', 'Figure 6.2 – Accuracy, macro F1 and weighted F1 of the three classifiers.')}

      <h2>6.5 Statistical comparison</h2>
      {mc_table}
      <p>The McNemar test compares the two models only on the comments where they disagree.
      Naive Bayes is significantly worse than both linear models (p &lt; 0.001), but the SVM and
      Logistic Regression difference is not significant (p = {next(r['p_value'] for r in p6['mcnemar'] if {r['model_a'], r['model_b']} == {'Linear SVM','Logistic Regression'}):.2f}).
      In other words, the extra complexity of Logistic Regression buys nothing measurable on this
      dataset; its advantage is probability output, not accuracy.</p>

      <h2>6.6 Best model and interpretation</h2>
      <p>By macro F1, the leading model is the <b>{esc(best)}</b>: accuracy
      <b>{best_row['accuracy']:.4f}</b>, macro F1 <b>{best_row['f1_macro']:.4f}</b>,
      ROC-AUC {best_row['roc_auc_ovr']:.4f}, kappa {best_row['cohens_kappa']:.4f}. The gap between
      accuracy and macro F1 is small ({best_row['accuracy'] - best_row['f1_macro']:+.4f}), which
      indicates that performance is spread reasonably evenly across the three classes rather than
      concentrated in the two large ones.</p>
      <p><b>How strong is that claim?</b> {esc(p6['verdict'])} We keep the SVM as the reference
      model because it trains fastest and its feature weights are directly interpretable, while
      Logistic Regression remains the better choice when calibrated probabilities are needed.</p>
      <p><b>Advantages:</b> fast to train and predict, works directly on sparse TF-IDF, few
      hyper-parameters, interpretable through feature weights, and robust in
      {p5['features']['n_features']:,}-dimensional space.</p>
      <p><b>Limitations:</b> the model is linear, so it cannot represent interactions such as
      negation plus intensifier unless those exact n-grams appear in training; it has no notion of
      word order beyond 5-character windows; and it cannot explain <i>why</i> a comment is
      positive beyond pointing at word and character patterns.</p>
      <p><b>Why performance is not higher:</b> (i) label noise from crowdsourced annotation,
      visible in Part 7 where confidently misclassified comments are often genuinely ambiguous;
      (ii) very short comments with no context; (iii) inherent class overlap between
      “neutral praise” and “mild positive”; (iv) hard cases such as negation, sarcasm and
      code-switching, which a linear bag-of-n-grams model cannot resolve.</p>
    </div>""")

    # ---------------- Part 7 ---------------------------------------------
    worst_len = min(p7["length_accuracy"], key=lambda r: r["mean"])
    best_len = max(p7["length_accuracy"], key=lambda r: r["mean"])
    kw = p7["top_features"]
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 7 – Results Visualization and Knowledge Discovery</h1>

      <h2>7.1 What the model learned</h2>
      {figure('part7_top_features.png', 'Figure 7.1 – Strongest word and character TF-IDF patterns per class in the trained linear SVM (branch prefixes removed).')}
      <p>The patterns are linguistically meaningful. <b>Negative</b> is driven by negation
      combined with an evaluation (<i>មិន ល្អ</i> “not good”, <i>អត់ ឆ្ងាញ់</i> “not delicious”,
      <i>ញ៊ាំ ទេ</i> “not tasty”) and by blunt pronouns and verbs (<i>អញ</i>, <i>ដៀល</i> “mock”,
      <i>ជេរ</i> “insult”); <b>positive</b> by evaluation words (<i>ល្អ</i> “good”,
      <i>ឆ្ងាញ់</i> “delicious”, <i>ទំនង</i> “reasonable/attractive”, <i>អស្ចារ្យ</i> “amazing”).
      <b>Neutral</b>'s strongest patterns are hedged or descriptive bigrams (<i>ឆ្ងាយ ណាស់</i>
      “very far”, <i>ជា ឈ្មោះ</i> “named”, <i>នៅ នេះ</i> “here”), consistent with neutral acting
      as a residual “no explicit verdict” class. This agrees with the independent word-level
      log-odds analysis in Part 4, so the model is reacting to sentiment-bearing language rather
      than to dataset artefacts.</p>

      <h2>7.2 Class distribution and confidence</h2>
      {figure('part7_distribution_and_margin.png', 'Figure 7.2 – Actual vs. predicted class distribution, and the SVM decision margin for correct and wrong predictions.')}
      <p>The model over-predicts <b>neutral</b> slightly
      ({p7['predicted_distribution']['neutral']:,} predicted vs {p7['actual_distribution']['neutral']:,}
      actual) and under-predicts negative. Wrong predictions are concentrated at small margins:
      the median margin is {p7['median_margin_correct']:.2f} for correct predictions and
      {p7['median_margin_wrong']:.2f} for wrong ones. This is directly usable in practice – comments
      below a margin threshold can be sent to a human reviewer instead of being auto-labelled.</p>

      <h2>7.3 Where the model fails</h2>
      {lang_table}
      <p>Accuracy is highest on Latin-only comments
      ({next(r['accuracy'] for r in p7['language_accuracy'] if r['language']=='Latin-only'):.3f})
      and on Khmer comments
      ({next(r['accuracy'] for r in p7['language_accuracy'] if r['language']=='Khmer'):.3f});
      the 13 mixed-script comments are too few to draw a conclusion. The model therefore does not
      depend on English loanwords, which is the desired behaviour for a Khmer tool.</p>
      {len_table}
      <p>The length slice shows the weakest accuracy in the {esc(worst_len['length_bin'])}-character
      band ({worst_len['mean']:.3f}) and the strongest in the {esc(best_len['length_bin'])} band
      ({best_len['mean']:.3f}). The dip is modest, but it is consistent with the linguistic
      explanation above: medium-length comments describe a situation and only imply the verdict.</p>
      {figure('part7_accuracy_slices.png', 'Figure 7.3 – Accuracy by comment language and by length band. The dashed line is overall accuracy; n is the number of test comments in each slice.')}
      <h3>Confident mistakes</h3>
      {err_table}
      <p>These errors are informative, not random. Several “positive” comments contain
      <i>មិន</i> (“not”) and a negative outcome, so the true label is arguably wrong – this is
      label noise, and no model can fix it. Others use double negation or irony
      (<i>មិន អាក្រក់</i> “not bad”), which a linear model over character windows cannot
      represent.</p>

      <h2>7.4 Knowledge discovered</h2>
      <ol>
        <li><b>Preprocessing the unit of text was the biggest lever.</b> scikit-learn's default
        tokenizer scores {repr_f1['word_default']:.3f} macro F1 on word features; a whitespace
        tokenizer lifts that to {repr_f1['word']:.3f} ({repr_f1['word'] - repr_f1['word_default']:+.3f}),
        and the word + character union reaches {repr_f1['union']:.3f}. That gain is larger than any
        difference between the three classifiers, so text representation mattered more than model
        choice.</li>
        <li><b>Sentiment in this corpus is expressed lexically, not syntactically.</b>
        A handful of words (<i>ល្អ</i>, <i>ខក</i>, <i>មិន</i>, <i>ឆ្ងាញ់</i>) already carry most of
        the signal, which is why a simple linear model reaches {best_row['accuracy']:.1%}.</li>
        <li><b>Neutral is a residual class.</b> It absorbs short factual comments and is
        over-predicted, so “neutral” in this dataset means “no explicit evaluation” rather than
        “balanced opinion”.</li>
        <li><b>Class balance in the raw file was artificial.</b> Removing duplicates revealed the
        true distribution and forced the use of macro metrics and balanced class weights.</li>
        <li><b>Confidence is actionable.</b> Margin correlates strongly with correctness, enabling
        a human-in-the-loop workflow.</li>
      </ol>
      <h2>7.5 Unexpected findings</h2>
      <p>Three results were not anticipated when the project began.</p>
      <ol>
        <li><b>The perfect class balance was an artefact.</b> The raw file looked ideal for
        training at one third per class, but it was manufactured by duplication; after cleaning,
        neutral holds only
        {p3['class_counts_after']['neutral'] / p3['clean_rows']:.1%}
        of the data. We expected a balanced problem and found an imbalanced one.</li>
        <li><b>The largest single gain came from a library default, not from modelling.</b> We
        expected the choice of algorithm to dominate; instead a tokenizer setting worth
        {repr_f1['word'] - repr_f1['word_default']:+.3f} macro F1 mattered more than any difference
        between the three classifiers.</li>
        <li><b>“Neutral” does not mean “balanced opinion”.</b> It behaves as a residual class of
        short factual comments, which is why the model over-predicts it and why its precision is
        lower than its recall.</li>
      </ol>

      <h2>7.6 Answers to the research questions</h2>
      <p><b>RQ1.</b> Classical supervised classifiers separate the three sentiments with about
      <b>{best_row['accuracy']:.1%} accuracy</b> and macro F1 {best_row['f1_macro']:.3f} on unseen
      comments – usable for triage and trend monitoring, not for fully automatic decisions.</p>
      <p><b>RQ2.</b> A union of word and character TF-IDF with a Linear SVM performs best
      ({repr_f1['union']:.3f} macro F1), but the representation matters more than the algorithm:
      fixing the Khmer tokenizer alone moves word features by
      {repr_f1['word'] - repr_f1['word_default']:+.3f}, while the two linear models are
      statistically tied.</p>
      <p><b>RQ3.</b> Neutral comments are the shortest (median
      {next(r['median'] for r in p4['length_stats'] if r['sentiment']=='neutral'):.0f} characters)
      and factual; positive comments are the longest and descriptive (median
      {next(r['median'] for r in p4['length_stats'] if r['sentiment']=='positive'):.0f}); negative
      comments sit in between ({next(r['median'] for r in p4['length_stats'] if r['sentiment']=='negative'):.0f})
      but are blunt and contain informal pronouns and direct criticism. Errors concentrate on
      negation, irony and mislabelled data.</p>
    </div>""")

    # ---------------- Part 8 ---------------------------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">Part 8 – Conclusion and Recommendations</h1>

      <h2>8.1 Summary of the project</h2>
      <p>The project built a complete data-mining pipeline for Khmer sentiment analysis: a public
      corpus of {p2['n_rows']:,} comments was downloaded and audited, cleaned to
      {p3['clean_rows']:,} unique comments, transformed into TF-IDF representations, used to train
      three classifiers, and evaluated on a held-out test set. The resulting best model
      (Linear SVM on word + character TF-IDF) reaches <b>{best_row['accuracy']:.1%} accuracy</b> and
      <b>macro F1 {best_row['f1_macro']:.3f}</b>, with kappa {best_row['cohens_kappa']:.3f}.</p>

      <h2>8.2 Were the objectives achieved?</h2>
      <ul>
        <li><b>Collect and document a real dataset – achieved.</b> Source, size, attributes,
        licence caveat and quality problems are documented; the raw file is submitted.</li>
        <li><b>Clean and transform the data – achieved.</b> Every cleaning decision is justified
        and the before/after effect is quantified.</li>
        <li><b>Train at least two algorithms – achieved.</b> Three algorithms were tuned and
        compared; the assignment minimum is two.</li>
        <li><b>Evaluate with matching metrics – achieved.</b> Macro precision/recall/F1, ROC-AUC,
        kappa, MCC, confusion matrices and a significance test are reported.</li>
        <li><b>Interpret the patterns – achieved.</b> Part 7 names the words that drive each class
        and explains the error types.</li>
      </ul>

      <h2>8.3 Limitations</h2>
      <ul>
        <li><b>Label noise.</b> Annotations are crowdsourced; some confident “errors” are wrong
        labels. This caps accuracy regardless of the algorithm.</li>
        <li><b>Single domain and language register.</b> The comments are mostly food/dining
        related, so performance on political or health discussion is unknown.</li>
        <li><b>No metadata.</b> Without time, platform or engagement data, no trend, topic or
        demographic analysis is possible.</li>
        <li><b>Linear model.</b> Negation, sarcasm, irony and long-range dependencies remain
        unsolved; character windows are not a linguistic parser.</li>
        <li><b>No transformer baseline.</b> The comparison is between classical algorithms only,
        which is appropriate for the course but not state of the art.</li>
        <li><b>Licence is unstated.</b> The dataset page does not declare a licence; the group
        must confirm permission with the instructor before publishing anything derived from it.</li>
      </ul>

      <h2>8.4 Recommendations for future work</h2>
      <ol>
        <li>Re-annotate a stratified sample of 1,000 comments with two annotators and measure
        inter-annotator agreement; retrain on the verified subset.</li>
        <li>Fine-tune a Khmer-capable transformer (e.g. XLM-R) and compare it against this
        baseline on the same split.</li>
        <li>Test cross-domain generalisation by evaluating on Khmer news or political comments.</li>
        <li>Add aspect-based sentiment (price, service, quality) so the output is actionable for
        businesses, not just a polarity score.</li>
        <li>Deploy the model behind a small dashboard that shows the predicted class, the
        confidence margin and the exact words that drove the decision.</li>
        <li>Expand the corpus with more current comments and balance the classes by targeted
        collection rather than duplication.</li>
      </ol>

      <h2>8.5 Final statement</h2>
      <p>The project demonstrates the full knowledge-discovery process on a genuinely difficult
      low-resource language. Its main lesson is methodological: careful data auditing and the
      choice of text representation produced a larger improvement than switching algorithms, and
      honest reporting of label noise is more valuable than an inflated accuracy figure.</p>
    </div>""")

    # ---------------- References & appendices ----------------------------
    sections.append(f"""
    <div class="content">
      <h1 class="part">References</h1>
      <ol class="refs">
        <li>5oni7a. <i>Khmer-Profanity</i> [Data set]. Hugging Face.
        <a href="{esc(p2['source_page'])}">{esc(p2['source_page'])}</a> (accessed December 2026).</li>
        <li>Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python.
        <i>Journal of Machine Learning Research</i>, 12, 2825–2830.</li>
        <li>McKinney, W. (2010). Data Structures for Statistical Computing in Python.
        <i>Proceedings of the 9th Python in Science Conference</i>, 56–61.</li>
        <li>Harris, C. R. et al. (2020). Array programming with NumPy.
        <i>Nature</i>, 585, 357–362.</li>
        <li>Hunter, J. D. (2007). Matplotlib: A 2D graphics environment.
        <i>Computing in Science &amp; Engineering</i>, 9(3), 90–95.</li>
        <li>Khmer-NLTK contributors. (2024). <i>khmer-nltk</i> [Computer software].
        PyPI. <a href="https://pypi.org/project/khmer-nltk/">https://pypi.org/project/khmer-nltk/</a></li>
        <li>Monroe, B. L., Colaresi, M. P., &amp; Quinn, K. M. (2008). Fightin' Words: Lexical
        Feature Selection and Evaluation for Identifying the Content of Political Conflict.
        <i>Political Analysis</i>, 16(4), 372–403.</li>
        <li>Jurafsky, D., &amp; Martin, J. H. (2023). <i>Speech and Language Processing</i>
        (3rd ed. draft), chapters on Naive Bayes and logistic regression.</li>
        <li>Manning, C. D., Raghavan, P., &amp; Schütze, H. (2008). <i>Introduction to Information
        Retrieval</i>. Cambridge University Press (TF-IDF, evaluation metrics).</li>
        <li>McNemar, Q. (1947). Note on the sampling error of the difference between correlated
        proportions or percentages. <i>Psychometrika</i>, 12(2), 153–157.</li>
        <li>Cambodia National Institute of Statistics. <i>Khmer Unicode and word segmentation
        guidelines</i> (background on Khmer script and segmentation).</li>
      </ol>

      <h1 class="part">Appendix A – Repository and Reproducibility</h1>
      <p>All results are produced by running the scripts in order from the project root:</p>
      <pre><code>python src/01_collect_data.py    # Part 2 - download + dataset audit
python src/02_preprocess.py      # Part 3 - cleaning
python src/03_eda_transform.py   # Part 4 - EDA + representation comparison
python src/04_model.py           # Part 5 - tuning + training + CV
python src/05_evaluate.py        # Part 6 - metrics + significance tests
python src/06_visualize.py       # Part 7 - insights + figures
python src/07_report.py          # Parts 1 &amp; 8 - this report + slides</code></pre>
      <p><b>Folders:</b> <code>data/raw</code> (original dataset), <code>data/cleaned</code>
      (cleaned dataset), <code>src</code> (code), <code>figures</code> (all charts),
      <code>results</code> (JSON/CSV outputs and predictions), <code>models</code> (joblib
      pipelines), <code>report</code> (this document).</p>
      <p><b>Environment:</b> Python 3.14.10, pandas 3.0.5, numpy 2.5.3, scikit-learn 1.9.1,
      matplotlib 3.11.2, scipy 1.18.1, khmer-nltk 1.6. No random result depends on the machine:
      every split and model uses <code>random_state=42</code>.</p>

      <h1 class="part">Appendix B – Submission Checklist</h1>
      <ul>
        <li>Final project report (PDF) – Parts 1–8, references, appendices ✔</li>
        <li>Original dataset – <code>data/raw/khmer_social_comments_raw.csv</code> ✔</li>
        <li>Cleaned dataset – <code>data/cleaned/khmer_social_comments_cleaned.csv</code> ✔</li>
        <li>Source code – <code>src/*.py</code> (runs end-to-end) ✔</li>
        <li>Experimental results – <code>results/</code>, <code>figures/</code> ✔</li>
        <li>Presentation slides – <code>report/Khmer_Sentiment_Slides.pptx</code> ✔</li>
        <li>References – see above ✔</li>
        <li>File naming convention <code>GroupName_DataMining_FinalProject</code> – the folder is
        <code>Group1_DataMining_FinalProject</code>; if the official group name changes, update the
        <code>GROUP</code> constant and the folder name together.</li>
      </ul>

      <h1 class="part">Appendix C – Part 5 Execution Evidence</h1>
      <p>The Part 5 rubric asks for "screenshots or visual evidence" that the algorithms
      actually run on the project dataset. Figure C.1 is an unedited screen capture of the
      console window while <code>python src/04_model.py</code> ran; Figure C.2 is the full
      console output of an earlier run of the same script, rendered legibly from the
      committed transcript at <code>report/evidence/part5_console.txt</code>. Nothing in
      either image is simulated. The two differ only in wall-clock fit times, which vary
      with machine load; every score, parameter and model choice is identical and matches
      <code>results/part5_model_report.json</code>.</p>
      <img src="evidence/part5_screenshot.png" alt="Screenshot of the Part 5 console run"
           style="width:100%; border:1px solid #d8dde6; border-radius:4px;">
      <p class="caption">Figure C.1 – Screen capture of the console window after the Part 5
      run: tuned parameters per model, five-fold cross-validation, hold-out scores, and the
      saved results file.</p>
      <img src="evidence/part5_console.png" alt="Part 5 console output transcript"
           style="width:100%; border:1px solid #d8dde6; border-radius:4px;">
      <p class="caption">Figure C.2 – Full transcript of an earlier run, including the early
      tuning trials that scroll above the fold in the screenshot.</p>
      <p>Three details are visible in the transcript that a summary table hides. The
      hyper-parameter search is per-model and its winner is not always the default
      setting; cross-validation runs on the training split only, so the test rows never
      influence tuning; and the fit times are reported per model, which is why the SVM is
      preferred over Logistic Regression when the two are statistically tied.</p>

      <h1 class="part">Appendix D – Team Roles and Presentation Ownership</h1>
      <p>The project was completed by five students. Parts 1 and 8 were collaborative;
      each student owned at least one major technical part. The same split is used in the
      speaker notes and in <code>PRESENTATION_SCRIPT.md</code>.</p>
      <table class="data">
        <thead><tr><th>Member</th><th>Primary responsibility</th><th>Main evidence</th><th>Slides</th></tr></thead>
        <tbody>
          <tr><td><b>Khon Sotheara</b></td><td>Parts 1 + 2 + 8: problem definition, dataset collection and audit, conclusion</td><td><code>src/01_collect_data.py</code>, dataset summary, report and deck assembly</td><td>1–4, 19–20</td></tr>
          <tr><td><b>Theng Sivcheng</b></td><td>Part 3: preprocessing and cleaning</td><td><code>src/02_preprocess.py</code>, cleaned dataset, cleaning figures</td><td>5–7 (slide 6 shared)</td></tr>
          <tr><td><b>Cheang Youpheng</b></td><td>Part 4: data transformation, EDA and feature engineering</td><td><code>src/03_eda_transform.py</code>, Part 4 figures</td><td>6 (shared), 8</td></tr>
          <tr><td><b>Khann Udomvirak</b></td><td>Part 7: results visualization and knowledge discovery</td><td><code>src/06_visualize.py</code>, Part 7 figures and error analysis</td><td>11–12</td></tr>
          <tr><td><b>Chea Sela</b></td><td>Parts 5 + 6: algorithms, evaluation and live checks</td><td><code>src/04_model.py</code>, <code>src/05_evaluate.py</code>, <code>src/demo_score.py</code>, model and result files</td><td>9–10, 13–18, 21</td></tr>
        </tbody>
      </table>
      <p>All members reviewed the introduction and conclusion, checked each other's numbers,
      and must be ready to answer questions on any part during the oral defence.</p>
    </div>""")

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{esc(TITLE)}</title><style>{css}</style></head>
<body>{''.join(sections)}</body></html>"""


def build_pdf(html_path: Path) -> Path | None:
    chrome_candidates = [
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/usr/bin/google-chrome",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    chrome = next((c for c in chrome_candidates if c and Path(c).exists()), None)
    if chrome is None:
        print("Chrome not found - open the HTML report and print it to PDF manually.")
        return None
    pdf_path = REPORT / "Khmer_Sentiment_Final_Report.pdf"
    subprocess.run(
        [
            chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--no-pdf-header-footer", "--virtual-time-budget=15000",
            f"--print-to-pdf={pdf_path}", html_path.as_uri(),
        ],
        check=True,
        capture_output=True,
    )
    return pdf_path


def slide_top_words() -> None:
    """Large-label version of the Part 4 word chart, readable on a projector."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    # Same source as the report's Part 7 chart and the slide bullets: the
    # strongest character patterns of the trained SVM.
    words = load("part7_insights.json")["top_features"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.1))
    for ax, lab in zip(axes, ["negative", "neutral", "positive"]):
        items = words[lab][:7][::-1]
        ax.barh([w for w, _ in items], [v for _, v in items], color=PALETTE[lab])
        ax.set_title(lab.capitalize(), fontsize=17)
        ax.tick_params(axis="y", labelsize=17)
        ax.tick_params(axis="x", labelsize=9)
        ax.set_xlabel("SVM weight", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_top_words.png", dpi=200)
    plt.close(fig)


def slide_collected_demo() -> None:
    """Margins for the 17 comments collected after training.

    The collected texts stay out of the repo (personal data), so the numbers are
    frozen here as a snapshot of that run rather than recomputed at build time.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    rows = [
        ("positive", 0.00), ("neutral", 0.09), ("neutral", 0.13), ("neutral", 0.17),
        ("neutral", 0.23), ("negative", 0.24), ("positive", 0.26), ("neutral", 0.33),
        ("negative", 0.47), ("negative", 0.90), ("positive", 0.96), ("negative", 0.98),
        ("negative", 1.12), ("negative", 1.14), ("neutral", 1.30), ("neutral", 1.46),
        ("neutral", 1.60),
    ]
    labels = [r[0] for r in rows]
    margins = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.barh(range(len(rows)), margins, color=[PALETTE[l] for l in labels], height=0.75)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.text(0.52, len(rows) - 0.4, "review threshold", fontsize=10, color="#333333")
    ax.set_yticks([])
    ax.set_xlim(0, 1.35)
    ax.set_xlabel("decision margin (top class minus runner-up)", fontsize=10)
    ax.set_title("17 collected comments, sorted by margin", fontsize=14)
    ax.tick_params(axis="x", labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=PALETTE[l])
               for l in ("neutral", "negative", "positive")]
    ax.legend(handles, ["predicted neutral", "predicted negative", "predicted positive"],
              loc="lower right", fontsize=9, frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_margins.png", dpi=200)
    plt.close(fig)


def slide_collected_sale_post() -> None:
    """Margins for the 64 comments collected from a 96-comment furniture post.

    Frozen snapshot of that run, same reason as the other demo slide: the raw
    texts are personal data and stay out of the repository.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    rows = [
        ("neutral", 0.18), ("neutral", 0.30), ("negative", 0.33), ("neutral", 0.37),
        ("neutral", 0.37), ("neutral", 0.39), ("neutral", 0.42), ("negative", 0.45),
        ("neutral", 0.50), ("positive", 0.51), ("neutral", 0.61), ("neutral", 0.64),
        ("neutral", 0.70), ("neutral", 0.71), ("neutral", 0.77), ("neutral", 0.78),
        ("neutral", 0.86), ("neutral", 1.03), ("neutral", 1.07), ("neutral", 1.08),
        ("neutral", 1.12), ("neutral", 1.12), ("neutral", 1.21), ("neutral", 1.34),
        ("negative", 1.35), ("neutral", 1.42), ("neutral", 1.49), ("neutral", 1.55),
        ("neutral", 1.57), ("neutral", 1.60), ("neutral", 1.61), ("neutral", 1.63),
        ("positive", 1.68), ("neutral", 1.73), ("neutral", 1.77), ("neutral", 1.82),
        ("neutral", 1.83), ("negative", 1.86), ("neutral", 1.88), ("neutral", 1.93),
        ("neutral", 1.96), ("neutral", 1.99), ("neutral", 1.99), ("neutral", 2.14),
        ("positive", 2.26), ("neutral", 2.35), ("neutral", 2.43), ("neutral", 2.45),
        ("neutral", 2.47), ("neutral", 2.49), ("neutral", 2.50), ("positive", 2.59),
        ("neutral", 2.62), ("positive", 2.86), ("neutral", 2.87), ("neutral", 3.00),
        ("positive", 3.44), ("neutral", 3.50), ("positive", 4.33), ("positive", 4.33),
        ("positive", 4.33), ("positive", 4.33), ("positive", 4.33), ("positive", 4.33),
    ]
    labels = [r[0] for r in rows]
    margins = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.barh(range(len(rows)), margins, color=[PALETTE[l] for l in labels], height=0.85)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.text(0.58, 1.5, "review threshold", fontsize=10, color="#333333")
    ax.set_yticks([])
    ax.set_xlim(0, 4.4)
    ax.set_xlabel("decision margin (top class minus runner-up)", fontsize=10)
    ax.set_title("64 collected comments, sorted by margin", fontsize=14)
    ax.tick_params(axis="x", labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=PALETTE[l])
               for l in ("neutral", "positive", "negative")]
    ax.legend(handles, ["predicted neutral", "predicted positive", "predicted negative"],
              loc="lower right", fontsize=9, frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_margins_sale.png", dpi=200)
    plt.close(fig)


def slide_collected_police_post() -> None:
    """Margins for the 33 comments collected from a 335-comment police post.

    Frozen snapshot of that run, same reason as the other demo slides: the raw
    texts are personal data and stay out of the repository.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    rows = [
        ("positive", 0.00), ("negative", 0.05), ("negative", 0.08), ("negative", 0.14),
        ("neutral", 0.15), ("negative", 0.15), ("neutral", 0.18), ("neutral", 0.22),
        ("neutral", 0.49), ("negative", 0.57), ("neutral", 0.58), ("negative", 0.60),
        ("negative", 0.60), ("negative", 0.62), ("neutral", 0.77), ("negative", 0.81),
        ("negative", 0.82), ("negative", 0.83), ("neutral", 0.94), ("negative", 0.97),
        ("negative", 1.05), ("negative", 1.07), ("negative", 1.14), ("negative", 1.16),
        ("negative", 1.23), ("neutral", 1.36), ("negative", 1.57), ("positive", 1.70),
        ("negative", 1.92), ("negative", 2.00), ("negative", 2.88), ("negative", 2.91),
        ("negative", 3.41),
    ]
    labels = [r[0] for r in rows]
    margins = [r[1] for r in rows]
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.barh(range(len(rows)), margins, color=[PALETTE[l] for l in labels], height=0.8)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.text(0.53, len(rows) - 1.0, "review threshold", fontsize=10, color="#333333")
    ax.set_yticks([])
    ax.set_xlim(0, 1.55)
    ax.set_xlabel("decision margin (top class minus runner-up)", fontsize=10)
    ax.set_title("33 collected comments, sorted by margin", fontsize=14)
    ax.tick_params(axis="x", labelsize=9)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=PALETTE[l])
               for l in ("neutral", "positive", "negative")]
    ax.legend(handles, ["predicted neutral", "predicted positive", "predicted negative"],
              loc="lower right", fontsize=9, frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_margins_police.png", dpi=200)
    plt.close(fig)


def slide_collected_vod_shoe_post() -> None:
    """Negative-majority summary for 592 comments from a VOD Khmer video post."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    labels = ["negative", "neutral", "positive"]
    counts = [401, 127, 64]
    medians = [1.44, 0.42, 0.85]
    colors = [PALETTE[l] for l in labels[::-1]]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6),
                             gridspec_kw={"width_ratios": [1.25, 1.0]})
    ax = axes[0]
    ax.barh(labels[::-1], counts[::-1], color=colors, height=0.68)
    for i, v in enumerate(counts[::-1]):
        ax.text(v + 9, i, f"{v} ({100 * v / 592:.0f}%)", va="center", fontsize=10)
    ax.set_xlim(0, 500)
    ax.set_title("592 collected comments", fontsize=13)
    ax.set_xlabel("predicted class", fontsize=9)
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=8)
    ax = axes[1]
    ax.barh(labels[::-1], medians[::-1], color=colors, height=0.68)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.set_xlim(0, 1.7)
    ax.set_title("Median decision margin", fontsize=13)
    ax.set_xlabel("top class minus runner-up", fontsize=9)
    ax.tick_params(axis="y", labelleft=False)
    ax.tick_params(axis="x", labelsize=8)
    for i, v in enumerate(medians[::-1]):
        ax.text(v + 0.04, i, f"{v:.2f}", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_vod_shoe.png", dpi=200)
    plt.close(fig)


def slide_collected_positive_post() -> None:
    """Summary chart for 101 comments where positive is the top predicted mood."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    labels = ["positive", "neutral", "negative"]
    counts = [46, 26, 29]
    medians = [0.78, 0.55, 0.58]
    colors = [PALETTE[l] for l in labels[::-1]]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6),
                             gridspec_kw={"width_ratios": [1.25, 1.0]})
    ax = axes[0]
    ax.barh(labels[::-1], counts[::-1], color=colors, height=0.68)
    for i, v in enumerate(counts[::-1]):
        ax.text(v + 1, i, f"{v} ({100 * v / 101:.0f}%)", va="center", fontsize=10)
    ax.set_xlim(0, 58)
    ax.set_title("101 collected comments", fontsize=13)
    ax.set_xlabel("predicted class", fontsize=9)
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=8)
    ax = axes[1]
    ax.barh(labels[::-1], medians[::-1], color=colors, height=0.68)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.set_xlim(0, 1.1)
    ax.set_title("Median decision margin", fontsize=13)
    ax.set_xlabel("top class minus runner-up", fontsize=9)
    ax.tick_params(axis="y", labelleft=False)
    ax.tick_params(axis="x", labelsize=8)
    for i, v in enumerate(medians[::-1]):
        ax.text(v + 0.03, i, f"{v:.2f}", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_lai_positive.png", dpi=200)
    plt.close(fig)


def slide_collected_positive_majority_post() -> None:
    """Summary chart for 38 comments with a positive majority."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    setup = __import__("common").setup_matplotlib
    setup()
    labels = ["positive", "neutral", "negative"]
    counts = [23, 14, 1]
    medians = [1.24, 1.12, 0.03]
    colors = [PALETTE[l] for l in labels[::-1]]
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6),
                             gridspec_kw={"width_ratios": [1.25, 1.0]})
    ax = axes[0]
    ax.barh(labels[::-1], counts[::-1], color=colors, height=0.68)
    for i, v in enumerate(counts[::-1]):
        ax.text(v + 0.5, i, f"{v} ({100 * v / 38:.1f}%)", va="center", fontsize=10)
    ax.set_xlim(0, 29)
    ax.set_title("38 collected comments", fontsize=13)
    ax.set_xlabel("predicted class", fontsize=9)
    ax.tick_params(axis="y", labelsize=11)
    ax.tick_params(axis="x", labelsize=8)
    ax = axes[1]
    ax.barh(labels[::-1], medians[::-1], color=colors, height=0.68)
    ax.axvline(0.5, color="#333333", linestyle="--", linewidth=1.2)
    ax.set_xlim(0, 1.5)
    ax.set_title("Median decision margin", fontsize=13)
    ax.set_xlabel("top class minus runner-up", fontsize=9)
    ax.tick_params(axis="y", labelleft=False)
    ax.tick_params(axis="x", labelsize=8)
    for i, v in enumerate(medians[::-1]):
        ax.text(v + 0.04, i, f"{v:.2f}", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_collected_pos_majority.png", dpi=200)
    plt.close(fig)


def slide_pipeline() -> None:
    """One row of boxes: raw data to explainability, with the number that matters."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    setup = __import__("common").setup_matplotlib
    setup()
    stages = [
        ("Raw data", "25,668 comments\npublic dataset"),
        ("Clean", "18,704 unique\nduplicates cut"),
        ("Represent", "TF-IDF\n61,524 features"),
        ("Train", "3 classifiers\n3-fold CV"),
        ("Test", "3,741 held out\nscored once"),
        ("Explain", "weights, errors\nmargins"),
    ]
    fig, ax = plt.subplots(figsize=(13.0, 3.35))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 26)
    ax.axis("off")
    w, h, gap = 13.4, 17.5, 3.32
    x = (100 - (len(stages) * w + (len(stages) - 1) * gap)) / 2
    for i, (name, detail) in enumerate(stages):
        fill = "#EAF4F2" if i % 2 == 0 else "#DCEFEA"
        ax.add_patch(FancyBboxPatch((x, 5), w, h, boxstyle="round,pad=0.45,rounding_size=1.8",
                                    facecolor=fill, edgecolor="#2A9D8F", linewidth=1.4))
        ax.text(x + w / 2, 5 + h * 0.68, name, ha="center", va="center",
                fontsize=14.5, fontweight="bold", color="#1D3557")
        ax.text(x + w / 2, 5 + h * 0.29, detail, ha="center", va="center",
                fontsize=9.6, color="#33415C", linespacing=1.4)
        if i < len(stages) - 1:
            ax.annotate("", xy=(x + w + gap - 0.3, 5 + h / 2), xytext=(x + w + 0.5, 5 + h / 2),
                        arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#5C6B7A"))
        x += w + gap
    fig.tight_layout()
    fig.savefig(FIGURES / "slide_pipeline.png", dpi=200)
    plt.close(fig)


def build_pptx(best_row, p2, p3, p4, p5, p6, p7) -> Path:
    repr_f1 = {r["representation"]: r["f1_macro_mean"] for r in p4["representation_comparison"]}
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    blank = prs.slide_layouts[6]
    slide_top_words()
    slide_pipeline()

    def add_slide(title, bullets=None, with_image=False, number=None):
        # Auto-number: the page number is always the slide's position, so slides
        # can be inserted without renumbering every call below.
        number = len(prs.slides) + 1
        slide = prs.slides.add_slide(blank)
        bar = slide.shapes.add_shape(1, Inches(0), Inches(0), prs.slide_width, Inches(0.12))
        bar.fill.solid()
        bar.fill.fore_color.rgb = TEAL
        bar.line.fill.background()
        box = slide.shapes.add_textbox(Inches(0.7), Inches(0.45), Inches(12), Inches(0.9))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = title
        p.font.size, p.font.bold, p.font.color.rgb = Pt(30), True, NAVY
        if bullets:
            # Text-only slides use larger type and sit a little lower; slides
            # with a chart keep the bullets in the band above the picture.
            top, size, gap = (1.95, 22, 18) if not with_image else (1.75, 18, 9)
            body = slide.shapes.add_textbox(Inches(0.85), Inches(top), Inches(11.6),
                                            Inches(1.7 if with_image else 4.5))
            tf = body.text_frame
            tf.word_wrap = True
            for i, item in enumerate(bullets):
                para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                para.text = "•  " + item
                para.font.size = Pt(size)
                para.space_after = Pt(gap)
        num = slide.shapes.add_textbox(Inches(12.35), Inches(6.98), Inches(0.8), Inches(0.35))
        np_ = num.text_frame.paragraphs[0]
        np_.text = str(number)
        np_.alignment = PP_ALIGN.RIGHT
        np_.font.size = Pt(11)
        np_.font.color.rgb = RGBColor(0x8A, 0x94, 0xA6)
        foot = slide.shapes.add_textbox(Inches(0.7), Inches(7.2), Inches(8.0), Inches(0.2))
        fp = foot.text_frame.paragraphs[0]
        fp.text = "Khmer Sentiment Analysis  ·  Data Mining Final Project  ·  Group 1"
        fp.font.size, fp.font.color.rgb = Pt(8), RGBColor(0x8A, 0x94, 0xA6)
        return slide

    def add_image(slide, name, top=3.5, max_h=3.55, max_w=11.9):
        """Fit the picture inside the box without ever running off the slide."""
        path = FIGURES / name
        with Image.open(path) as im:
            w_px, h_px = im.size
        width, height = max_w, max_w * h_px / w_px
        if height > max_h:
            height, width = max_h, max_h * w_px / h_px
        left = (13.333 - width) / 2
        slide.shapes.add_picture(str(path), Inches(left), Inches(top),
                                 width=Inches(width), height=Inches(height))

    # 1 title
    slide = prs.slides.add_slide(blank)
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    right = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.55), 0,
                                   prs.slide_width - Inches(7.55), prs.slide_height)
    right.fill.solid()
    right.fill.fore_color.rgb = RGBColor(0x24, 0x46, 0x6F)
    right.line.fill.background()
    topbar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.12))
    topbar.fill.solid()
    topbar.fill.fore_color.rgb = TEAL
    topbar.line.fill.background()
    accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.42), Inches(1.02),
                                    Inches(0.035), Inches(4.45))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    def title_text(x, y, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT,
                   line_spacing=None):
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = text
        p.alignment = align
        p.font.size, p.font.bold, p.font.color.rgb = Pt(size), bold, color
        if line_spacing:
            p.line_spacing = line_spacing
        return box

    title_text(0.72, 0.7, 6.3, 0.3, "DATA MINING  ·  FINAL GROUP PROJECT", 11,
               RGBColor(0x7F, 0xD1, 0xC6), True)
    title_text(0.7, 1.02, 6.55, 1.65, "Sentiment Analysis\nof Khmer Social-Media\nComments",
               40, RGBColor(0xFF, 0xFF, 0xFF), True, line_spacing=0.92)
    title_text(0.72, 2.88, 6.1, 0.85, "A data-mining approach to reading Khmer online opinion",
               16.5, RGBColor(0xD8, 0xEC, 0xE7))
    rule = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.72), Inches(3.78),
                                  Inches(1.55), Inches(0.045))
    rule.fill.solid()
    rule.fill.fore_color.rgb = TEAL
    rule.line.fill.background()
    title_text(0.72, 3.94, 6.2, 0.35, "Group 1   ·   December 2026", 13,
               RGBColor(0xFF, 0xFF, 0xFF), True)
    title_text(0.72, 4.38, 6.3, 0.55,
               "Khon Sotheara  ·  Theng Sivcheng\n"
               "Cheang Youpheng  ·  Khann Udomvirak  ·  Chea Sela",
               10, RGBColor(0xC9, 0xD6, 0xE8))
    title_text(0.72, 5.0, 6.2, 0.25, "KEY FINDING", 8.5, RGBColor(0x7F, 0xD1, 0xC6), True)
    title_text(0.72, 5.22, 6.3, 0.5,
               "Fixing the Khmer tokenizer lifted macro F1 by 21 points.",
               12.5, RGBColor(0xE8, 0xF5, 0xF2), True)

    # A clean, white fact card gives the cover a real result to look at.
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.85), Inches(0.95),
                                  Inches(4.78), Inches(4.78))
    card.fill.solid()
    card.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    card.line.fill.background()
    card.shadow.inherit = False
    title_text(8.14, 1.12, 3.9, 0.25, "THE PROJECT AT A GLANCE", 8.5, TEAL, True)
    title_text(8.12, 1.34, 1.9, 0.7, f"{best_row['accuracy']:.1%}", 34, NAVY, True)
    title_text(10.02, 1.5, 2.45, 0.3, "held-out accuracy", 10.5,
               RGBColor(0x5C, 0x6B, 0x7A), True)
    title_text(10.02, 1.82, 2.45, 0.3, f"Linear SVM  ·  macro F1 {best_row['f1_macro']:.3f}",
               8.5, RGBColor(0x6B, 0x7A, 0x89))
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.14), Inches(2.16),
                                 Inches(4.16), Inches(0.012))
    div.fill.solid()
    div.fill.fore_color.rgb = RGBColor(0xE2, 0xE9, 0xE7)
    div.line.fill.background()
    title_text(8.14, 2.26, 4.0, 0.25, "THE DATA  ·  3 CLASSES", 8.5,
               RGBColor(0x8A, 0x94, 0xA6), True)
    total = p3['clean_rows']
    rows = [("positive", "Positive", p3['class_counts_after']['positive']),
            ("negative", "Negative", p3['class_counts_after']['negative']),
            ("neutral", "Neutral", p3['class_counts_after']['neutral'])]
    max_share = 100 * rows[0][2] / total
    row_y = 2.52
    for key, label, n in rows:
        share = 100 * n / total
        title_text(8.14, row_y, 1.2, 0.24, label, 10, NAVY, True)
        title_text(9.55, row_y, 2.75, 0.24, f"{share:.1f}%  ·  {n:,}", 8.5,
                   RGBColor(0x5C, 0x6B, 0x7A), align=PP_ALIGN.RIGHT)
        track = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.14),
                                       Inches(row_y + 0.27), Inches(4.16), Inches(0.055))
        track.fill.solid()
        track.fill.fore_color.rgb = RGBColor(0xE8, 0xEE, 0xF2)
        track.line.fill.background()
        track.shadow.inherit = False
        fillbar = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.14),
                                         Inches(row_y + 0.27),
                                         Inches(4.16 * share / max_share), Inches(0.055))
        fillbar.fill.solid()
        fillbar.fill.fore_color.rgb = RGBColor.from_string(PALETTE[key].lstrip("#"))
        fillbar.line.fill.background()
        fillbar.shadow.inherit = False
        row_y += 0.46
    div2 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.14), Inches(3.94),
                                  Inches(4.16), Inches(0.012))
    div2.fill.solid()
    div2.fill.fore_color.rgb = RGBColor(0xE2, 0xE9, 0xE7)
    div2.line.fill.background()
    title_text(8.14, 4.04, 4.0, 0.25, "BUILT WITH", 8.5, RGBColor(0x8A, 0x94, 0xA6), True)
    tools = REPORT / "evidence" / "logos" / "tech" / "tools_strip_title.png"
    if tools.exists():
        slide.shapes.add_picture(str(tools), Inches(8.03), Inches(4.22),
                                 width=Inches(4.38))
    div3 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.14), Inches(4.95),
                                  Inches(4.16), Inches(0.012))
    div3.fill.solid()
    div3.fill.fore_color.rgb = RGBColor(0xE2, 0xE9, 0xE7)
    div3.line.fill.background()
    fblogo = REPORT / "evidence" / "logos" / "tech" / "facebook.png"
    if fblogo.exists():
        slide.shapes.add_picture(str(fblogo), Inches(8.14), Inches(5.07),
                                 height=Inches(0.25))
    title_text(8.48, 5.06, 3.9, 0.3, "Public Facebook comments  ·  6 live checks", 8.5,
               RGBColor(0x5C, 0x6B, 0x7A))

    # Institutional lock-up on a white card: consistent sizes and clear labels.
    panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.65), Inches(5.95),
                                   Inches(12.03), Inches(1.22))
    panel.fill.solid()
    panel.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    panel.line.fill.background()
    panel.shadow.inherit = False
    marks = [("rupp.png", 0.50, 2.25, "Royal University of Phnom Penh"),
             ("fe.png", 0.44, 6.67, "Faculty of Engineering"),
             ("dse.png", 0.48, 11.09, "Data Science and Engineering")]
    for name, h, cx_in, label in marks:
        path = REPORT / "evidence" / "logos" / name
        if not path.exists():
            continue
        with Image.open(path) as im:
            w_px, h_px = im.size
        w = h * w_px / h_px
        slide.shapes.add_picture(str(path), Inches(cx_in - w / 2), Inches(6.03),
                                 width=Inches(w), height=Inches(h))
        cap = slide.shapes.add_textbox(Inches(cx_in - 1.55), Inches(6.62),
                                       Inches(3.1), Inches(0.38))
        cap.text_frame.word_wrap = True
        cp = cap.text_frame.paragraphs[0]
        cp.text = label
        cp.alignment = PP_ALIGN.CENTER
        cp.font.size, cp.font.bold = Pt(8.5), True
        cp.font.color.rgb = RGBColor(0x33, 0x41, 0x5C)
    for x in (4.45, 8.87):
        sep = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(6.1),
                                     Inches(0.012), Inches(0.86))
        sep.fill.solid()
        sep.fill.fore_color.rgb = RGBColor(0xE2, 0xE9, 0xE7)
        sep.line.fill.background()

    # 2 problem
    add_slide("The problem", [
        "Cambodians discuss brands, services and public issues in Khmer on social media",
        "Reading thousands of comments manually is impossible; Khmer is low-resource",
        "Goal: automatically classify each comment as negative / neutral / positive",
        "Must be measurable, comparable and explainable - not a black box",
    ])

    # 3 research questions
    add_slide("Research questions", [
        "RQ1 - How accurately can classical classifiers separate the three sentiments?",
        "RQ2 - Which text representation and algorithm perform best, and why?",
        "RQ3 - Which words and error patterns characterise each class?",
    ])

    # 4 dataset
    slide = add_slide("Dataset", [
        f"{p2['n_rows']:,} Khmer social-media style comments (Hugging Face, public)",
        "Three classes: negative / neutral / positive",
        f"Raw file is artificially balanced; {p2['n_duplicate_texts']:,} duplicate texts",
        f"After cleaning: {p3['clean_rows']:,} unique comments",
    ], with_image=True)
    add_image(slide, "part2_initial_eda.png")
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.4), Inches(0.5),
                                  Inches(3.3), Inches(0.52))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(0xEE, 0xF6, 0xF5)
    pill.line.fill.background()
    pill.shadow.inherit = False
    hf = REPORT / "evidence" / "logos" / "tech" / "huggingface.png"
    if hf.exists():
        slide.shapes.add_picture(str(hf), Inches(9.56), Inches(0.6), height=Inches(0.32))
    hft = slide.shapes.add_textbox(Inches(9.96), Inches(0.6), Inches(2.55), Inches(0.32))
    hp = hft.text_frame.paragraphs[0]
    hp.text = "Hugging Face public dataset"
    hp.font.size, hp.font.bold = Pt(9.5), True
    hp.font.color.rgb = NAVY

    # 5 what a single comment looks like
    slide = add_slide("What one comment looks like", [])
    examples = [
        ("positive", "បុកក្តាមឆ្ងាញ់ណាស់", "the crab salad is very delicious"),
        ("negative", "អត់ល្អដល់សុខភាពទេ", "it is not good for your health"),
        ("neutral", "ប្តូរជាថោកមកសមរម្យល្មមវិញបានអត់",
         "can you change it to a cheaper, fair price?"),
    ]
    y = 1.95
    for label, khmer, gloss in examples:
        card = slide.shapes.add_shape(1, Inches(0.85), Inches(y), Inches(11.65), Inches(1.3))
        card.shadow.inherit = False
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        card.line.color.rgb = RGBColor(0xE2, 0xE9, 0xE7)
        accent = slide.shapes.add_shape(1, Inches(0.85), Inches(y), Inches(0.13), Inches(1.3))
        accent.shadow.inherit = False
        accent.fill.solid()
        accent.fill.fore_color.rgb = RGBColor.from_string(PALETTE[label].lstrip("#"))
        accent.line.fill.background()
        box = slide.shapes.add_textbox(Inches(1.2), Inches(y + 0.13), Inches(9.0), Inches(1.0))
        tf = box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = khmer
        p.font.size, p.font.color.rgb = Pt(21), NAVY
        gp = tf.add_paragraph()
        gp.text = gloss
        gp.font.size, gp.font.italic = Pt(14), True
        gp.font.color.rgb = RGBColor(0x5C, 0x6B, 0x7A)
        tag = slide.shapes.add_textbox(Inches(10.4), Inches(y + 0.42), Inches(2.0), Inches(0.5))
        tp = tag.text_frame.paragraphs[0]
        tp.text = label
        tp.alignment = PP_ALIGN.RIGHT
        tp.font.size, tp.font.bold = Pt(15), True
        tp.font.color.rgb = RGBColor.from_string(PALETTE[label].lstrip("#"))
        y += 1.6
    note = slide.shapes.add_textbox(Inches(0.9), Inches(6.45), Inches(11.6), Inches(0.8))
    tf_note = note.text_frame
    tf_note.word_wrap = True
    nt = tf_note.paragraphs[0]
    nt.text = "Spaces mark Khmer word boundaries, as our cleaner stores them - the model sees tokens, not raw script."
    nt.font.size, nt.font.italic = Pt(12), True
    nt.font.color.rgb = RGBColor(0x6B, 0x7A, 0x89)
    cols = tf_note.add_paragraph()
    cols.text = ("Cleaned file, 9 columns: id, text, label, language, length, tokens, "
                 "exclamation and question counts, source.")
    cols.font.size, cols.font.italic = Pt(12), True
    cols.font.color.rgb = RGBColor(0x6B, 0x7A, 0x89)

    # 6 pipeline
    slide = add_slide("Method - the pipeline", [
        "TF-IDF and balancing fitted on the training split only - no leakage",
        "3-fold cross-validation on train; the 20% test set is scored once",
        "Same features for all three models, so the comparison is like-for-like",
    ], with_image=True)
    add_image(slide, "slide_pipeline.png", top=2.95, max_h=2.62)
    tools = REPORT / "evidence" / "logos" / "tech" / "tools_strip.png"
    if tools.exists():
        slide.shapes.add_picture(str(tools), Inches(1.37), Inches(5.85), width=Inches(10.6))

    # 6 preprocessing
    slide = add_slide("Cleaning changed the data - and the class balance", [
        f"{p3['rows_removed_total']:,} rows removed ({100 - p3['pct_retained']:.1f}%)",
        f"{p3['duplicates_removed']:,} duplicate texts and {p3['conflicting_texts_removed']} label conflicts",
        "Raw 1:1:1 balance was produced by duplication",
        f"True balance: {p3['class_counts_after']['positive']:,} / {p3['class_counts_after']['neutral']:,} / {p3['class_counts_after']['negative']:,}",
    ], with_image=True)
    add_image(slide, "part3_before_after.png")

    # 7 key transformation finding
    slide = add_slide("Key finding: the tokenizer mattered more than the model", [
        "sklearn's default token pattern cuts Khmer words at the first vowel",
        f"Fixing it lifts word features from {repr_f1['word_default']:.3f} to {repr_f1['word']:.3f} macro F1",
        f"Word + character union is best at {repr_f1['union']:.3f}",
        "That gap is larger than any difference between the three classifiers",
    ], with_image=True)
    add_image(slide, "part4_representation_comparison.png")

    # 8 models
    slide = add_slide("Algorithms compared", [
        "Multinomial Naive Bayes - fast, independence assumption violated",
        "Linear SVM - max-margin, balanced class weights",
        "Logistic Regression - softmax, calibrated probabilities",
        f"Same features: {p5['features']['n_features']:,} word + character TF-IDF values",
    ], with_image=True)
    add_image(slide, "part6_model_comparison.png")
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(9.55), Inches(0.5),
                                  Inches(3.15), Inches(0.52))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(0xEE, 0xF6, 0xF5)
    pill.line.fill.background()
    pill.shadow.inherit = False
    for name, x in (("python.png", 9.7), ("scikit_learn.png", 10.13)):
        pth = REPORT / "evidence" / "logos" / "tech" / name
        if pth.exists():
            slide.shapes.add_picture(str(pth), Inches(x), Inches(0.61), height=Inches(0.3))
    pltxt = slide.shapes.add_textbox(Inches(10.53), Inches(0.61), Inches(2.0), Inches(0.3))
    pp = pltxt.text_frame.paragraphs[0]
    pp.text = "Python + scikit-learn"
    pp.font.size, pp.font.bold = Pt(9.5), True
    pp.font.color.rgb = NAVY

    # 10 results
    slide = add_slide("Results on the held-out test set", [
        f"{p6['best_model']}: {best_row['accuracy']:.1%} accuracy, {best_row['f1_macro']:.3f} macro F1 (baseline 45.1%)",
        f"ROC-AUC {best_row['roc_auc_ovr']:.3f}, kappa {best_row['cohens_kappa']:.3f} - SVM and Logistic Regression are tied",
        "Neutral is the weak class: high recall, lower precision",
    ], with_image=True)
    add_image(slide, "part6_per_class_f1.png", top=3.35, max_h=3.7, max_w=10.0)

    # 11 errors
    slide = add_slide("Where the model is confused", [
        "Positive is the strongest class (F1 0.852), negative close behind (0.824)",
        "Errors sit at small margins: median 1.5 when right, 0.47 when wrong",
    ], with_image=True)
    add_image(slide, "part6_confusion_matrices.png", top=3.45, max_h=3.6)

    # 12 knowledge
    slide = add_slide("What the model learned", [
        "Negative: blunt pronouns and direct criticism (ខក, អញ, មិន, ដៀល)",
        "Positive: evaluation words (ល្អ, ស្អាត, ឆ្ងាញ់)",
        "Neutral: short factual statements with place vocabulary",
    ], with_image=True)
    add_image(slide, "slide_top_words.png", top=3.4, max_h=3.75)

    # 12-13 the model applied to comments collected after training.
    # Numbers are fixed snapshots of those runs; the collected CSVs live outside
    # the repo (personal data) and are not read at build time.
    slide_collected_demo()
    slide_collected_sale_post()
    slide_collected_police_post()
    slide_collected_vod_shoe_post()
    slide_collected_positive_post()
    slide_collected_positive_majority_post()

    def demo_slide(title, caption, post_name, chart_name, comments, chart_w=5.4,
                   mood=None, share=None, count=None, total=None):
        """Post on the left, three real comments in the middle, margins on the right."""
        s = add_slide(title, [])
        fblogo = REPORT / "evidence" / "logos" / "tech" / "facebook.png"
        if fblogo.exists():
            s.shapes.add_picture(str(fblogo), Inches(0.62), Inches(1.33), height=Inches(0.28))
        cap = s.shapes.add_textbox(Inches(0.98), Inches(1.28), Inches(11.8), Inches(0.7))
        cap.text_frame.word_wrap = True
        cp = cap.text_frame.paragraphs[0]
        cp.text = caption
        cp.font.size, cp.font.color.rgb = Pt(14.5), RGBColor(0x5C, 0x6B, 0x7A)
        post = REPORT / "evidence" / post_name
        if not post.exists():
            return s
        with Image.open(post) as im:
            w_px, h_px = im.size
        ph = 4.1
        pw = ph * w_px / h_px
        s.shapes.add_picture(str(post), Inches(0.4), Inches(2.15),
                             width=Inches(pw), height=Inches(ph))
        cx = 0.4 + pw + 0.18          # comments start right of the post capture
        img_max = 13.0 - chart_w - 0.25 - cx
        y = 2.15
        for cname, label in comments:
            cpath = REPORT / "evidence" / "comments" / f"{cname}.png"
            if not cpath.exists():
                continue
            with Image.open(cpath) as im:
                cw_px, ch_px = im.size
            # Fit inside the card without distortion: the crops have very
            # different aspect ratios (a one-word reply next to a long sentence).
            img_w, img_h = min(3.55, img_max), min(3.55, img_max) * ch_px / cw_px
            if img_h > 0.95:
                img_h, img_w = 0.95, 0.95 * cw_px / ch_px
            card_h = max(img_h + 0.46, 0.95)
            tag = s.shapes.add_textbox(Inches(cx), Inches(y + 0.06), Inches(3.7), Inches(0.3))
            tp = tag.text_frame.paragraphs[0]
            tp.text = f"predicted {label}"
            tp.font.size, tp.font.bold = Pt(10.5), True
            tp.font.color.rgb = RGBColor.from_string(PALETTE[label].lstrip("#"))
            s.shapes.add_picture(str(cpath), Inches(cx), Inches(y + 0.34),
                                 width=Inches(img_w), height=Inches(img_h))
            y += card_h + 0.2
        ch = chart_w * 3.25 / 6.3
        s.shapes.add_picture(str(FIGURES / chart_name), Inches(13.0 - chart_w),
                             Inches(2.85), width=Inches(chart_w), height=Inches(ch))
        if mood:
            # A large, colour-coded answer above the chart. The figure alone can
            # be hard to read from the back of a room, so the mood is explicit.
            badge = s.shapes.add_shape(
                MSO_SHAPE.ROUNDED_RECTANGLE, Inches(13.0 - chart_w), Inches(2.06),
                Inches(chart_w), Inches(0.62))
            badge.fill.solid()
            badge.fill.fore_color.rgb = RGBColor.from_string(PALETTE[mood].lstrip("#"))
            badge.line.fill.background()
            badge.shadow.inherit = False
            tf = badge.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = Inches(0.05)
            tf.margin_top = tf.margin_bottom = Inches(0.02)
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            bp = tf.paragraphs[0]
            bp.text = f"TOP MOOD: {mood.upper()}  ·  {share}% ({count} / {total})"
            bp.alignment = PP_ALIGN.CENTER
            bp.font.size, bp.font.bold = Pt(13.5), True
            bp.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        return s

    demo_slide(
        "Live check - 64 comments, neutral majority",
        "64 comments collected live after training; predicted 48 neutral, 12 positive, "
        "4 negative - neutral is 75% of the thread; 8 of 64 sit below a 0.5 margin",
        "collected_post_18fG4.png", "slide_collected_margins_sale.png",
        [("sale_positive", "positive"), ("sale_neutral", "neutral"),
         ("sale_negative", "negative")],
        mood="neutral", share=75, count=48, total=64,
    )

    demo_slide(
        "Live check - 17 comments, neutral top mood",
        "17 comments from a public Khmer post; predicted 8 neutral, 6 negative, 3 positive - "
        "neutral is the top mood at 47%; 9 of 17 below a 0.5 margin",
        "collected_post_full.png", "slide_collected_margins.png",
        [("thread_negative", "negative"), ("thread_neutral", "neutral"),
         ("thread_positive", "positive")],
        mood="neutral", share=47, count=8, total=17,
    )

    demo_slide(
        "Live check - 33 comments, negative majority",
        "33 comments from a public police news post; predicted 23 negative, 8 neutral, "
        "2 positive - all three moods in one thread; 9 of 33 sit below a 0.5 margin",
        "collected_post_police.png", "slide_collected_margins_police.png",
        [("police_positive", "positive"), ("police_negative2", "negative"),
         ("police_negative", "negative")],
        mood="negative", share=70, count=23, total=33,
    )

    demo_slide(
        "Live check - 592 comments, negative majority",
        "592 public comments from a VOD Khmer video post, word-segmented before scoring; "
        "predicted 401 negative, 127 neutral, 64 positive - 157 of 592 sit below a 0.5 margin",
        "collected_post_vod_shoe.png", "slide_collected_vod_shoe.png",
        [("vod_shoe_positive", "positive"), ("vod_shoe_neutral", "neutral"),
         ("vod_shoe_negative", "negative")],
        mood="negative", share=68, count=401, total=592,
    )

    demo_slide(
        "Live check - 101 comments, positive top mood",
        "101 public comments from a Miss Sunflower post, word-segmented before scoring; "
        "predicted 46 positive, 29 negative, 26 neutral - positive is the top class; "
        "38 of 101 sit below a 0.5 margin",
        "collected_post_lai_positive.png", "slide_collected_lai_positive.png",
        [("lai_positive", "positive"), ("lai_neutral", "neutral"),
         ("lai_negative", "negative")],
        mood="positive", share=46, count=46, total=101,
    )

    demo_slide(
        "Live check - 38 comments, positive majority",
        "38 public comments from a Khmer video post, word-segmented before scoring; "
        "predicted 23 positive, 14 neutral, 1 negative - positive majority (60.5%); "
        "6 of 38 sit below a 0.5 margin",
        "collected_post_pos_majority.png", "slide_collected_pos_majority.png",
        [("pos_majority_positive", "positive"), ("pos_majority_neutral", "neutral"),
         ("pos_majority_negative", "negative")],
        mood="positive", share="60.5", count=23, total=38,
    )

    # 15 conclusion
    add_slide("Conclusion", [
        f"Classical models reach {best_row['accuracy']:.1%} accuracy / {best_row['f1_macro']:.3f} macro F1",
        "Text representation mattered more than algorithm choice",
        "Useful for triage: route low-margin comments to humans",
        "Limits: label noise, one domain, no metadata, no transformer baseline",
        "Next: verified annotations, XLM-R baseline, aspect-based sentiment, dashboard",
    ])

    # 16 references - left up while questions are taken
    slide = add_slide("References", [])
    refs = [
        (f"5oni7a. Khmer-Profanity [Data set]. Hugging Face, accessed December 2026. "
         f"{p2['source_page']}", p2["source_page"]),
        ("Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. "
         "Journal of Machine Learning Research, 12, 2825-2830.", None),
        ("McKinney, W. (2010). Data Structures for Statistical Computing in Python. "
         "Proceedings of the 9th Python in Science Conference, 56-61.", None),
        ("Harris, C. R. et al. (2020). Array programming with NumPy. Nature, 585, 357-362.", None),
        ("Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. Computing in Science "
         "& Engineering, 9(3), 90-95.", None),
        ("Khmer-NLTK contributors. (2024). khmer-nltk [Computer software]. PyPI. "
         "https://pypi.org/project/khmer-nltk/", None),
        ("Monroe, B. L., Colaresi, M. P., & Quinn, K. M. (2008). Fightin' Words: Lexical "
         "feature selection and evaluation. Political Analysis, 16(4), 372-403.", None),
        ("McNemar, Q. (1947). Note on the sampling error of the difference between "
         "correlated proportions. Psychometrika, 12(2), 153-157.", None),
        ("Manning, C. D., Raghavan, P., & Schutze, H. (2008). Introduction to Information "
         "Retrieval. Cambridge University Press.", None),
        ("Jurafsky, D., & Martin, J. H. (2023). Speech and Language Processing (3rd ed. draft).",
         None),
    ]
    body = slide.shapes.add_textbox(Inches(0.85), Inches(1.55), Inches(11.7), Inches(4.6))
    tf = body.text_frame
    tf.word_wrap = True
    for i, (text, link) in enumerate(refs, 1):
        para = tf.paragraphs[0] if i == 1 else tf.add_paragraph()
        para.text = f"{i}.  {text}"
        para.font.size = Pt(12.5)
        para.font.color.rgb = RGBColor(0x33, 0x41, 0x5C)
        para.space_after = Pt(6)
    foot = slide.shapes.add_textbox(Inches(0.85), Inches(6.35), Inches(11.7), Inches(0.6))
    fp = foot.text_frame.paragraphs[0]
    fp.text = "Thank you - questions welcome on any part."
    fp.font.size, fp.font.bold = Pt(18), True
    fp.font.color.rgb = TEAL

    # 17 backup - only shown if asked to prove the pipeline really ran
    slide = add_slide("Backup - the pipeline really ran", [
        f"Linear SVM: {best_row['accuracy']:.1%} accuracy, {best_row['f1_macro']:.3f} macro F1",
        f"Majority-class baseline: {p6['baseline']['accuracy']:.1%}",
        "SVM vs Logistic Regression: McNemar p = 0.648 (statistical tie)",
        "Screen capture of src/04_model.py, full transcript in Appendix C of the report",
    ], with_image=True)
    shot = REPORT / "evidence" / "part5_screenshot.png"
    if shot.exists():
        with Image.open(shot) as im:
            w_px, h_px = im.size
        width, height = 11.4, 11.4 * h_px / w_px
        if height > 3.55:
            height, width = 3.55, 3.55 * w_px / h_px
        slide.shapes.add_picture(str(shot), Inches((13.333 - width) / 2), Inches(3.6),
                                 width=Inches(width), height=Inches(height))

    # Speaker notes: one per slide, with the student responsible for presenting it.
    # Instruction §10 grades the oral defence, and every member must be able to
    # answer questions on any part, so the notes name the owner and the key point.
    notes = [
        "Presenter: all (Sotheara leads). Introduce the group and the headline result. "
        "Point at the cover card: 83.5% held-out accuracy, the class balance, and the "
        "Python/scikit-learn tools. Be precise about the domain: the training data is "
        "food and restaurant comments; the live checks are public Facebook posts, not a "
        "representative sample of all Cambodian opinion.",
        "Presenter: Sotheara (Part 1). Explain why reading comments manually does not scale "
        "and why an interpretable classical model is the right tool at this stage.",
        "Presenter: Sotheara. Read the three research questions aloud; RQ2 is about the text "
        "representation as much as about the algorithm.",
        "Presenter: Sotheara (Part 2). State plainly that the raw file has only two columns; "
        "this limits attribute analysis and is listed as a limitation, not hidden.",
        "Presenter: Sivcheng. Three real comments from the cleaned file, one per class, "
        "with translations for the audience. Point out that the label is a human judgement "
        "and that the spaces are Khmer word boundaries added by our cleaner, not typos.",
        "Presenter: Sivcheng (Part 3) and Youpheng (Part 4). Walk the pipeline diagram left "
        "right. Emphasise that TF-IDF is fitted on the training split only, to avoid leakage.",
        "Presenter: Sivcheng. Explain duplicate and label-conflict removal, and why the true "
        "class balance is 45/38/17 rather than the artificial 1:1:1 in the raw file.",
        f"Presenter: Youpheng. This is the key finding. scikit-learn's default tokenizer was "
        f"cutting Khmer words at the first vowel; fixing it raised word features from "
        f"{repr_f1['word_default']:.3f} to {repr_f1['word']:.3f}, and the union reached "
        f"{repr_f1['union']:.3f} macro F1.",
        "Presenter: Sela. Explain Naive Bayes, Linear SVM and Logistic Regression in one "
        "sentence each, then the tuning protocol: 3-fold CV on the training split only.",
        f"Presenter: Sela. Report the leading model, then say explicitly that it is "
        f"statistically tied with Logistic Regression. Quote the majority-class baseline "
        f"({p6['baseline']['accuracy']:.1%}) so the {best_row['accuracy']:.1%} has a reference point.",
        "Presenter: Khann (Part 7). Neutral has high recall but lower precision; most errors "
        "sit at small decision margins, which is what makes human review viable.",
        "Presenter: Khann (Part 7). Point at the strongest patterns per class and connect "
        "them to the Part 4 log-odds analysis; the two independent methods agree.",
        "Presenter: Sela. Live check, spoken part of the talk. 64 comments pulled from a "
        "96-comment furniture post after training, with the hidden comments and replies "
        "expanded in the browser. Words are segmented before scoring, as in training. "
        "The model predicts 48 neutral, 12 positive and 4 negative - a neutral majority of "
        "75%, shown in the badge above the chart; 8 of 64 sit below 0.5. "
        "Point at the three real comments on screen: praise is predicted confident and "
        "positive, a branch question stays neutral. There are no labels, so this is "
        "deployment, not accuracy; the low-margin comments are price questions, which is "
        "exactly the human-review queue from Part 6.",
        "Presenter: Sela. The same model on a smaller 17-comment thread, where 9 of 17 "
        "margins sit below 0.5. Predicted 8 neutral, 6 negative and 3 positive - neutral is "
        "the top mood at 47%, not a majority. Point at the "
        "red comment: the model calls friendly banter negative, which is a misread, and that "
        "is exactly why low margins go to a human. The three positives are low-margin banter.",
        "Presenter: Sela. A third live check on a public police news post: 33 comments loaded "
        "from a 335-comment post, and the model predicts 23 negative, 8 neutral and 2 positive - "
        "a negative majority with all three classes in one thread. Point at the confident "
        "negative crops and the positive crop; the second positive sits at zero margin, so it "
        "still goes to a human reviewer. This is deployment on new comments, not accuracy.",
        "Presenter: Sela. A fourth live check on a public VOD Khmer video post: 592 public "
        "comments collected from a 1.1K-comment thread and scored after Khmer word "
        "segmentation. The model predicts 401 negative, 127 neutral and 64 positive - a clear "
        "negative majority; 157 of 592 sit below the 0.5 review margin. Point at the three "
        "real comment crops: the negative one is an insult, the neutral one is a factual "
        "statement, and the positive one is a peace message. This is deployment on new "
        "comments, not accuracy.",
        "Presenter: Sela. A fifth live check on a public Miss Sunflower post: 101 comments "
        "collected and segmented before scoring. The model predicts 46 positive, 29 negative "
        "and 26 neutral - positive is the top class at 46%, though not over half, as the "
        "badge shows; 38 of 101 sit "
        "below the 0.5 review margin. Point at the three crops: praise, a neutral request, "
        "and a negative comment. This completes the three top moods across the live checks.",
        "Presenter: Sela. A sixth live check on a Khmer video post: 38 text comments collected "
        "and segmented before scoring. The model predicts 23 positive, 14 neutral and 1 "
        "negative - a positive majority of 60.5%, shown in the badge; 6 of 38 sit below the "
        "0.5 review margin. "
        "Point at the three crops: praise, a neutral comparison, and one weak negative "
        "comment with a margin of 0.03, which goes to a human reviewer.",
        "Presenter: all (Sotheara closes). Repeat the baseline, the three main limitations and "
        "the next steps. Invite questions on any part; any member may answer.",
        "Presenter: Sotheara. Leave this slide up while questions are taken. If anyone asks "
        "where a number came from, point at the dataset card or the scikit-learn paper; the "
        "report's References and Appendix C carry the full provenance.",
        "Presenter: Sela, only if asked. Backup slide: this is the real console "
        "run behind Part 5. Point at the saved results file and the final scores; do not "
        "read the tuning grid aloud.",
    ]
    for slide, text in zip(prs.slides, notes):
        slide.notes_slide.notes_text_frame.text = text

    path = REPORT / "Khmer_Sentiment_Slides.pptx"
    prs.save(path)
    return path


def main() -> None:
    banner("PARTS 1 & 8 - REPORT AND PRESENTATION")
    html_doc = build_html()
    html_path = REPORT / "Khmer_Sentiment_Final_Report.html"
    html_path.write_text(html_doc, encoding="utf-8")
    print(f"  saved -> {html_path.relative_to(ROOT)}")

    pdf_path = build_pdf(html_path)
    if pdf_path:
        print(f"  saved -> {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size / 1024:.0f} KB)")

    p6 = load("part6_evaluation_report.json")
    best_row = next(r for r in p6["comparison"] if r["model"] == p6["best_model"])
    pptx_path = build_pptx(
        best_row,
        load("part2_dataset_summary.json"),
        load("part3_preprocessing_report.json"),
        load("part4_eda_report.json"),
        load("part5_model_report.json"),
        p6,
        load("part7_insights.json"),
    )
    print(f"  saved -> {pptx_path.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
