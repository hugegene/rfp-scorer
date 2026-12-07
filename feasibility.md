# Feasibility: SI scoring prototype on Microsoft 365, without your own server

This checks `SI_Scoring_App_Prototype_v4.html` against four ways of running it on Microsoft 365. None of them needs a server that you host:

1. **Microsoft Forms**, with the responses in the admin's Excel workbook
2. **Microsoft Lists with item-level permissions**, plus a **Power Apps** app shown as a Teams tab
3. **One Excel workbook per evaluator**, combined by the admin with Power Query
4. **A SharePoint Framework web part** (custom code that runs inside SharePoint), shown as a Teams tab

---

## 1. What the prototype does today

**The most important finding:** the prototype stores nothing. Every score and comment lives in JavaScript variables (`scores`, `comms`, `snapS`, `snapC`) inside one browser tab:

- The "Sign in as Evaluator 1" buttons are not a real sign-in.
- Refreshing the page loses everything.
- Two evaluators on two laptops never see the same data.
- If you upload the `.html` file to Teams or SharePoint, SharePoint offers it as a download instead of showing it as a page.

So every option is really answering three questions. Where are the scores stored? Who can read them? How much of your screen design survives?

**What the survey contains**, taken from the `CONFIG` section of the file:

- **6 system integrators.** The dropdown shows them as SI 1 to SI 6.
- **5 buckets:** Technical, Functional, AI Readiness, Delivery and Customer References.
- **Product fit by product layer.** Technical, Functional and AI Readiness each ask 2 questions for each of 9 product layers, which is 18 questions per bucket.
- **SI understanding** questions in every bucket: 4 in Technical, 3 in Functional, 2 in AI Readiness, 4 in Delivery and 2 in Customer References. Three of these are filled in automatically and locked.
- **Totals:** 66 questions that evaluators score, plus 3 automatic ones.
  - Evaluator 1 (IT) scores 64 questions for each system integrator, so 384 across all six.
  - Evaluator 2 (Business) scores 42 for each, so 252 across all six.

**Features the prototype shows:**

| Feature | What it does in the prototype |
|---|---|
| Sign-in with roles | Evaluator 1, Evaluator 2 or Admin. These are fake buttons for now. |
| Choose system integrator | "Select SI" dropdown |
| Buckets assigned per evaluator | Evaluator 1 gets Technical, Functional, AI Readiness and Delivery. Evaluator 2 gets Functional, AI Readiness and Customer References. Other tabs show "Frozen". |
| Product-layer sidebar | 9 layers. Each shows ✓ or "1/2", with "Previous layer" and "Next layer" buttons. |
| Score from 0 to 5 with a legend | "0 Not addressed … 5 Excellent" |
| Comment per question | Optional text box under every question |
| Automatic, locked questions | "Number of RFP technical requirements confirmed as met", "% of functional requirements met out-of-the-box" and "Proposed timeline meets client launch dates". Every evaluator sees the same value. The prototype makes these values up with `autoVal()`. |
| Progress counter | "Progress for SI 1: 12 / 64 questions scored" |
| Save draft | Button in the footer |
| Submit, Edit, Resubmit, Cancel edit | After you submit, scores are locked. "Edit scores" unlocks them. "Cancel edit" restores the last submitted version. While an evaluator edits, the admin keeps seeing the last submitted version and its timestamp. |
| Admin view | Pick a system integrator and an evaluator, then see that evaluator's submitted scores read-only, or "has not submitted scores yet" |
| Admin download | One row per question, with columns SI, Evaluator, Team, Bucket, Segment, Product layer, Question, Type, Score and Comment |
| Blind scoring | Evaluators never see each other's scores |

**Not in the prototype yet, but worth deciding:**

- weighted totals per bucket
- averages across evaluators, and how far evaluators disagree
- a deadline that locks all scoring

Today the admin can only look at one evaluator at a time, or download everything.

---

## 2. Feasibility matrix

The four options in the columns are: Microsoft Forms, Microsoft Lists with Power Apps, an Excel workbook per evaluator, and a SharePoint Framework web part.

| Prototype feature | Microsoft Forms + admin's Excel | Microsoft Lists + Power Apps in Teams | Excel workbook per evaluator | SharePoint Framework web part in Teams |
|---|---|---|---|---|
| Real company sign-in, admin role | Yes | Yes | Yes (each file is shared with one person) | Yes |
| Choose system integrator | Partly: one form per system integrator | Yes | Yes: one sheet per system integrator | Yes |
| Buckets assigned per evaluator, others frozen | Partly: a separate form per evaluator team, not enforced per person | Yes (from an "Assignments" list) | Yes: each file contains only that person's buckets | Yes |
| Product-layer sidebar with per-layer progress | No: becomes a grid question | Yes (this is most of the build effort) | Partly: rows grouped by layer | Yes (existing code) |
| Score from 0 to 5 with legend | Yes (grid columns labelled 0 to 5) | Yes | Yes (dropdown in the cell) | Yes |
| Comment per question | Partly: one comment box per grid, not per row | Yes | Yes | Yes |
| Automatic, locked questions | Partly: shown as text only, not saved with the answers | Yes (a "System integrator facts" list) | Yes (locked cells) | Yes (a "System integrator facts" list) |
| Progress counter | Partly: section progress bar only | Yes | Yes (a formula) | Yes |
| Save draft | No | Yes | Yes (Excel saves automatically) | Yes |
| Submit, Edit, Resubmit, Cancel edit; admin keeps seeing the last submitted version during an edit | Partly: editing after submit works, but there is no draft and no cancel | Yes (keep a draft copy and a submitted copy) | No: the admin sees edits as they happen | Yes |
| Admin view by system integrator and evaluator | Yes | Yes | Yes (slicers in the master workbook) | Yes (existing code) |
| Admin download, one row per question | Partly: Forms exports one wide row per response, so you need an unpivot step | Yes (Excel with Power Query connected to the list) | Yes | Yes (test the download inside the Teams desktop app) |
| Blind scoring enforced by the storage itself | Yes (only the form owner sees responses) | Yes (SharePoint item-level permissions) | Yes (each file shared with one person) | Yes (SharePoint item-level permissions) |
| Lock everything at a deadline (not in the prototype) | Yes (stop accepting responses) | Yes (set Create and Edit access to "None") | Yes (make the files view-only) | Yes (set Create and Edit access to "None") |
| Reuses the prototype's code | No | No (rebuilt as Power Fx formulas) | No | Yes, mostly |
| Needs IT approval | No | Usually no | No | Yes (tenant app catalog) |
| Extra licence | No | No (the SharePoint connector is a standard connector) | No | No |
| Rough effort | 1–2 days | 1–2 weeks | 2–3 days | 1–2 weeks of development, plus IT approval time |
| **How close to the prototype** | **Low** | **High** | **Medium** | **Very high** |

---

## 3. Each option in detail

### Option 1: Microsoft Forms, with the responses in the admin's Excel workbook

**How the prototype maps onto Forms:**

- **12 forms:** one per system integrator for each evaluator team (6 × 2).
  - The IT form holds Technical, Functional, AI Readiness and Delivery.
  - The Business form holds Functional, AI Readiness and Customer References.
  - Build one form, then use "Duplicate".
  - Every new combination of buckets means another 6 forms.
- **Product fit:** each layer question becomes one grid question (Forms calls this a "Likert" question). For example, "Fit of the proposed product to non-functional requirements" has rows Product layer 1 to 9 and columns "0 Not addressed" to "5 Excellent".
- **Comments:** one long-answer box after each grid. A comment for every row would mean 18 extra text boxes per bucket.
- **Automatic values:** typed into the section subtitle of each system integrator's form, for example "Requirements confirmed as met: 212 of 240". They are not stored with the responses, so the admin adds them again in Excel.
- **Settings to turn on:**
  - "Only people in my organization can respond"
  - "Record name"
  - "One response per person"
  - "Allow respondents to save their responses"
  - "Allow respondents to edit their responses". Evaluators then reopen their response from "Filled forms".

**What breaks:**

- **No "Save draft".** An evaluator who submits half-way through to keep their work shows up to the admin as half-finished.
- **The trap that breaks blind scoring.** A form created from a **Teams channel tab** is a group form, and every team member can see its results. Create it from your personal Forms page instead.
- **The export is wide.** Each response is one row, and every grid row becomes its own column. Use Power Query in Excel to combine the 12 workbooks and unpivot them into the prototype's one-row-per-question layout.

**Verdict:** usable for a one-off evaluation. It loses the layer sidebar, the per-question comments, drafts and per-person bucket assignment.

### Option 2: Microsoft Lists with item-level permissions, plus a Power Apps app in a Teams tab

**Where each part of the prototype's data goes** (Option 4 uses the same design):

```
Prototype (browser memory)                SharePoint site owned by the admin
---------------------------------         -------------------------------------------------------
scores, comms (drafts)        ---1--->    "Scores" list, rows with Copy = Draft
snapS, snapC, subTime         ---2--->    "Scores" list, rows with Copy = Submitted, plus "Submitted at"
                                          (item-level permissions: each person reads and edits only rows they created)
USERS[].a (buckets per user)  ---3--->    "Assignments" list (everyone reads, only the admin edits)
autoVal() (made-up values)    ---4--->    "System integrator facts" list (everyone reads, only the admin edits)
SIS, LAYERS, BUCKETS          ---5--->    stay in the app (or a "Questions" list)
exportCsv()                   ---6--->    Admin's Excel workbook, using Power Query on the Submitted rows
```

**Keep the "Scores" list small.** Store one row per evaluator, system integrator and copy (Draft or Submitted), with all 66 answers in a single text column as JSON.

- That is 12 rows per evaluator instead of about 800.
- It stays well below SharePoint's 5,000-item list view threshold.
- The alternative is one row per question. Then index the "System integrator" and "Copy" columns, and expect to approach the threshold at around 6 evaluators.

**Worked example.** Evaluator 2 scores SI 1 → Functional → Product layer 3 → "Level of customisation needed" as 4, with the comment "Heavy checkout customisation". The prototype's key for that question is `func|L2|1`.

1. **Save draft.** The app writes the row (SI 1, Draft) containing `{"func|L2|1": {"score": 4, "comment": "Heavy checkout customisation"}, …}`. SharePoint fills in **Created By = Evaluator 2** automatically, so nobody can fake who scored.
2. **Submit.** The app writes the row (SI 1, Submitted) with the same answers and "Submitted at = 7 Dec 14:05".
3. **Edit scores.** Changes go only into the Draft row. The Submitted row does not change, so the admin still sees 4.
4. **Cancel edit.** The app copies the Submitted row back over the Draft row.
5. **Evaluator 1 opens SI 1.** SharePoint returns only Evaluator 1's own rows. Evaluator 2's row never reaches Evaluator 1's device.
6. **Admin refreshes the Excel workbook.** Power Query reads every Submitted row and expands the answers into the same columns as the prototype's download.

**Caveats:**

- **Owners see everything.** SharePoint site owners skip item-level permissions. The owners of a Teams team are also owners of its SharePoint site. So keep the lists on a site where evaluators are only Members.
- **Rebuild, not reuse.** A Power Apps canvas app is built from Power Fx formulas, so the HTML file becomes the specification rather than reused code. The layer sidebar and the draft/submit logic take most of the effort.
- **No direct download.** A Power Apps app cannot easily hand the user a file. The admin's Excel workbook with Power Query replaces the "Download scores" button.
- **Licence.** Power Apps with the SharePoint connector comes with most Microsoft 365 business and enterprise plans. Check that your tenant has not switched Power Apps off.
- **A variant that reuses the HTML: Power Apps "code apps".** These host your own HTML and JavaScript inside Power Apps. They are generally available, but every user needs a **Power Apps Premium** licence, and the environment needs Dataverse.

### Option 3: One Excel workbook per evaluator, combined by the admin with Power Query

**How it works:**

- **Template:** one sheet per system integrator, each with a table:
  - columns Bucket, Segment, Product layer, Question, Score and Comment
  - the Score column has a 0 to 5 dropdown
  - automatic values sit in locked cells
  - a progress formula counts the scored questions
- **One copy per evaluator,** containing only their assigned buckets. Keep the copies in the admin's OneDrive. Share each one with "Specific people", meaning just that evaluator. Don't use a Teams channel's Files tab, because it is open to every team member.
- **Submitting:** each sheet has a "Submitted" Yes/No cell and a date cell. The admin's master workbook only reads sheets marked Yes.
- **Admin's master workbook:** Power Query "From Folder" combines all the copies. The data is already one row per question.

**What breaks:**

- **No separate submitted copy.** Excel saves continuously. Once an evaluator reopens a submitted sheet, the admin's next refresh shows the half-edited scores. Fixing this needs a Power Automate flow with a "Submit" button that copies the file into a "Submitted" folder.
- **Structure changes.** Evaluators can add or move columns. Protect the sheet structure.
- **Sharing mistakes.** Blind scoring depends on sharing each file correctly. Evaluators can also re-share their own file.

**Verdict:** quick and familiar to users. It loses the clean separation between a draft and a submission.

### Option 4: A SharePoint Framework web part, shown as a Teams tab

This option reuses most of the prototype's screens and logic. It uses the same lists as Option 2.

**Changes needed to the prototype's code:**

1. **Sign-in.** Remove the fake sign-in screen. Take the signed-in user from SharePoint. A person is an admin if they belong to a SharePoint group such as "Scoring admins".
2. **Storage.** Replace the in-memory variables with reads and writes to the "Scores", "Assignments" and "System integrator facts" lists.
3. **Event handlers.** The prototype uses inline handlers such as `onclick="eTab('tech')"`, which call global functions. It also reads elements as global variables, such as `siSel.value` and `aEv.value`. Neither works inside a web part, so switch to event listeners and `this.domElement.querySelector(...)`.
4. **Styles.** Style rules on `body`, `header`, `footer` and `main` would restyle the surrounding SharePoint or Teams page. Scope them to the web part.
5. **Download.** The prototype downloads by clicking a generated link. That works in a browser, but test it in the Teams desktop app. If it fails there, save the file to a SharePoint document library instead.
6. **Deployment.** Build a package file (`.sppkg`). A SharePoint administrator uploads it to the tenant app catalog and makes it available in Teams. Then add it as a Teams tab.

**Blind scoring still comes from item-level permissions on the "Scores" list.** Anyone can read or change code that runs in their browser, so never rely on the screen to hide scores.

---

## 4. Recommendation

- **If your IT team will deploy a SharePoint Framework package**, use the SharePoint Framework web part. It keeps almost all of your design and logic, and needs no extra licence.
- **If they won't, or the timeline is short**, use Microsoft Lists with Power Apps. It is just as secure and needs no IT deployment, but it is a rebuild.
- **Microsoft Forms and one workbook per evaluator are fallbacks.** Both lose the draft, submit and resubmit flow, which is the most refined part of the prototype.

---

## Sources

- [Microsoft Forms blog: You can now save and edit your survey responses](https://techcommunity.microsoft.com/blog/microsoftformsblog/you-can-now-save-and-edit-your-survey-responses/3865033)
- [Adjust your form or quiz settings in Microsoft Forms](https://support.microsoft.com/en-US/Forms/adjust-your-form-or-quiz-settings-in-microsoft-Forms)
- [Power Apps code apps overview (licensing and Dataverse requirement)](https://learn.microsoft.com/power-apps/developer/code-apps/overview)
- [Generally available: host and run code apps in Power Apps](https://microsoft.com/en-us/power-platform/blog/power-apps/generally-available-host-and-run-code-apps-in-power-apps)
- [List View Threshold for large lists and libraries](https://support.microsoft.com/office/B8588DAE-9387-48C2-9248-C24122F07C59)
