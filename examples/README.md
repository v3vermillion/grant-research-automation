# Sample output

These are the files a run delivers, built from the plugin's fictional example data. **Everything in them is made up**: the organization, the funders, the people and the dates. The links go to example addresses, apart from one to ProPublica's nonprofit search.

| File | What it is |
|---|---|
| [Example Community Pantry 2027 Grant Opportunities.xlsx](Example%20Community%20Pantry%202027%20Grant%20Opportunities.xlsx) | The workbook: Start Here, Top 5, every prospect, More Leads, a 12-month calendar and an Application Kit of ready-to-paste text |
| [Example Community Pantry 2027 Grants One-Page Summary.pdf](Example%20Community%20Pantry%202027%20Grants%20One-Page%20Summary.pdf) | The one-page summary: the top 5 and the next two months of deadlines |
| [Example Community Pantry 2027 Grants Print Packet.pdf](Example%20Community%20Pantry%202027%20Grants%20Print%20Packet.pdf) | The optional print packet, for hand delivery: every web address written out in full |

A real run also drafts a short handoff email, which it shows in the chat for you to review and send yourself.

## Where they come from

All three files are built from one data file, [`assets/example-data.json`](../plugins/grant-research-automation/skills/grant-research-automation/assets/example-data.json), by the same scripts a real run uses. The format is described in [`references/data-schema.md`](../plugins/grant-research-automation/skills/grant-research-automation/references/data-schema.md).

To rebuild them:

```
pip install -r requirements-dev.txt
python tools/build_examples.py
```

The tests rebuild them and compare the workbook cell by cell and the PDFs by page count.
