# Havenly

Compares health insurance plans by what a whole year is likely to cost, not just the
monthly price, and answers questions about them in plain language.

**[Live demo](https://havenly-9jzwuwesaf5w4nca7a4khs.streamlit.app/)**

**Built with:** Python, Streamlit, pandas, Plotly, Google Gemini

![Plans ranked by estimated yearly cost, with premiums and deductibles](docs/screenshot.png)

- **Find a plan:** enter who needs cover, how often you see a doctor and what must be
  covered. Plans are ranked, with the reasons shown.
- **Compare** up to three plans side by side.
- **Ask the assistant:** "a Gold plan in Florida under $700" or "what is a deductible?"
- **Market overview** of premiums and deductibles by metal level and state.

> **The included plans are sample data.** The insurers, plans and prices are invented, and
> every page says so. You can [load real Marketplace plans](#use-real-marketplace-data).

## Run it

```bash
git clone https://github.com/thehaniyaakhtar/Havenly-Your-AI-Powered-Health-Insurance-Advisor.git
cd Havenly-Your-AI-Powered-Health-Insurance-Advisor
python -m venv venv
venv\Scripts\activate          # Windows; on Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run Home.py
```

For fuller answers from the assistant, add a [Gemini key](https://aistudio.google.com) to
a `.env` file, or to **Secrets** on Streamlit Community Cloud:

```env
GOOGLE_API_KEY="your-key"
```

It defaults to `gemini-2.5-flash`. New Gemini projects need a newer model, set with
`GEMINI_MODEL`. Without a key the assistant still finds plans and explains terms.

## How it works

**Price.** Each plan's price at age 21 is adjusted for everyone in the household with the
federal default age curve. Only the three oldest children under 21 are charged.

**Yearly estimate.** Twelve premiums, plus your share of a typical year's medical bills:
the deductible first, then a percentage that depends on the metal level, and never more
than the plan's out-of-pocket maximum.

**Assistant.** The app searches the plans first and passes only the matches to Gemini, with
instructions not to mention others. The same plans appear in a table next to the answer,
so it can be checked. It remembers your state, budget and needs through the conversation.

```text
message ─> filters (state, budget, metal, needs) ─> plan search ─┬─> Gemini explains them
                                                                 └─> table from the data
```

## Use real Marketplace data

1. Download the **Plan Attributes**, **Rate** and **Benefits and Cost Sharing** files for one
   year from the [CMS Public Use Files page](https://www.cms.gov/marketplace/resources/data/public-use-files)
   and unzip them into one folder.
2. Run `python scripts/import_marketplace_data.py path/to/folder --year 2026`.

The sample notice disappears once real plans are loaded. The importer follows the files'
published layout and is tested on a small example, not yet on a full download.

## Test

```bash
python -m unittest discover -s tests -t .
```

## Limits

- Estimates leave out tax credits, family deductibles, networks and drug lists.
- A few states, such as New York and Vermont, don't use the federal age curve.
- This is a demo, not insurance advice. Real prices and enrolment are on
  [HealthCare.gov](https://www.healthcare.gov).
