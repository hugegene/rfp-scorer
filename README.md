# RFP Scorer: blind scoring of system integrator proposals on Microsoft 365

Evaluators score proposals from system integrators (SIs) for a request for proposal on their own. **No evaluator can see anyone else's scores.** An admin collects every submitted score into one Excel table.

Everything runs inside Microsoft 365: SharePoint lists store the data, a Power Apps app is the screen, and an Excel query does the compiling. You don't need a server.

```
+-------------+  1. scores in browser or Teams   +-------------------------+
| Evaluator   | -------------------------------> | Power Apps app          |
+-------------+  4. sees only own scores         | (power-apps-v1/app)     |
                                                 +-----------+-------------+
                                                             | 2. saves as the signed-in person
                                                             v
                                       +--------------------------------------------+
                                       | SharePoint lists: Scores (item-level       |
                                       | permissions), Assignments,                 |
                                       | SystemIntegrators                          |
                                       +----------------------+---------------------+
                                                              | 3. admin (site Owner) reads all rows
                                                              v
                                       +--------------------------------------------+
                                       | Excel compile query (power-apps-v1/excel)  |
                                       +--------------------------------------------+
```

## What's here

| Path | What it is |
|---|---|
| `SI_Scoring_App_Prototype_v4.html` | A clickable HTML prototype of the scoring screens, with demo data only. Open it in a browser. |
| `feasibility.md` | Compares four ways to run the prototype on Microsoft 365: Microsoft Forms, Microsoft Lists with Power Apps, one Excel workbook per evaluator, and a SharePoint Framework web part. |
| `power-apps-v1/DEPLOY.md` | **Start here.** Step-by-step guide to create the SharePoint site and lists, paste the app into Power Apps Studio, test it, share it, and set up the Excel compile workbook. |
| `power-apps-v1/app/scrScore.pa.yaml` | The scoring screen as Power Apps YAML, to paste into Power Apps Studio |
| `power-apps-v1/app/App.Formulas.txt` | The questions, buckets, product layers and score legend, as Power Fx named formulas |
| `power-apps-v1/excel/CompileScores.pq` | Power Query (M) that compiles all submitted scores into one row per evaluator, system integrator and question |
| `power-apps-v1/tools/generate.py` | Builds the three files above from one question list, and checks them against Microsoft's Power Apps YAML schema |

## The survey

- **Five buckets:** Technical, Functional, AI Readiness, Delivery, and Customer References.
- **Product layers:** Technical, Functional and AI Readiness ask two "product fit" questions for each of 9 product layers.
- **SI understanding:** every bucket also has questions on how well the system integrator understands the work. Three of these scores are filled in automatically and locked.
- **Scoring:** each question is scored from 0 (Not addressed) to 5 (Excellent), with an optional comment.
- **Assignment:** each evaluator scores only the buckets assigned to them.

To change the questions, edit `BUCKETS` in `power-apps-v1/tools/generate.py` and run it:

```bash
cd power-apps-v1
python3 tools/generate.py                       # regenerate app/ and excel/ files
python3 tools/generate.py --schema pa.schema.yaml   # optional: also validate against the schema
```

You can download the schema from [microsoft/PowerApps-Tooling](https://raw.githubusercontent.com/microsoft/PowerApps-Tooling/refs/heads/master/schemas/pa-yaml/v3.0/pa.schema.yaml).

## Status

Version 1. The screen file passes Microsoft's published Power Apps YAML schema, and the generator checks that every formula's brackets and quotes are balanced. It has **not yet been pasted into a real Power Apps Studio**, so expect small fixes on first deployment. `power-apps-v1/DEPLOY.md` lists the known risks and their workarounds.
