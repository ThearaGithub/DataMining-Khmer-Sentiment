# Khmer YouTube comment labelling guide

`labeling_youtube_sheet.csv` holds 900 real comments sampled from 3,209
collected Khmer YouTube comments (28 videos across comedy, music, movies,
beauty, phones, sport, food and cars). One row = one comment. Fill the
`label` column with exactly one of:

| label | use when the comment expresses… |
|---|---|
| `positive` | praise, enjoyment, love, thanks, approval, laughter at something funny |
| `negative` | criticism, anger, disappointment, dislike, complaint, insult |
| `neutral` | no clear sentiment: questions, facts, timestamps, "who is watching in 2024", pure naming |

Examples:

| text | label | why |
|---|---|---|
| `ខ្ញុំស្រឡាញ់ភាពយន្តនេះ` ("I love this movie") | positive | explicit love |
| `ឆ្ងាញ់ណាស់` ("very delicious") | positive | praise |
| `រឿងនេះអាក្រក់ណាស់` ("this movie is very bad") | negative | explicit criticism |
| `មើលហើយធុញ` ("watched it, boring") | negative | complaint |
| `2024 ហើយមានអ្នកមើលអត់` ("2024, still watching?") | neutral | question, no opinion |
| `ខ្ញុំ` ("me") | neutral | no sentiment |

Rules:

1. Label the **sentiment of the comment**, not whether you agree with it.
2. Jokes and insults between users count as `negative` only when they actually
   disparage the video, a person or a product; friendly teasing is `neutral`.
3. Emoji-only comments: judge the emoji (❤️ 😂 👍 = positive, 😡 👎 💔 = negative).
   If the emoji is ambiguous, use `neutral`.
4. Sarcasm: label the intended meaning, and note it in `notes`.
5. Leave `label` empty only if the comment is unreadable or not Khmer; write
   `skip` in `notes` and I will drop those rows.
6. Do not use outside tools to guess — the value of this set is that a human
   made the call.

The 900 rows are a stratified random sample: 420 comments carrying positive
emoji, 180 carrying negative emoji and 300 with no sentiment emoji. This
over-samples emoji comments on purpose so that all three classes are present;
the class mix you produce is reported as-is in the project.

When the column is filled, save the file as UTF-8 CSV and tell me. I will then
swap it in as the project dataset and rerun Parts 3–8.
