# SI Scoring app, version 1: deployment guide

This folder rebuilds `SI_Scoring_App_Prototype_v4.html` as a Power Apps app that stores its data in Microsoft Lists. You don't need a server. Your company's Microsoft 365 hosts everything.

Expect about 1 to 1.5 hours the first time.

## What's in this folder

| File | What it is | Where it goes |
|---|---|---|
| `app/App.Formulas.txt` | The fixed content: 69 questions, 5 buckets, 9 product layers, and the score legend | Power Apps Studio → App → Formulas |
| `app/scrScore.pa.yaml` | The whole scoring screen: 57 controls, for both evaluators and the admin | Pasted into Power Apps Studio's Tree view |
| `excel/CompileScores.pq` | An Excel query that collects every submitted score into one table | Excel → Get Data → Blank Query |
| `tools/generate.py` | Builds the three files above from one copy of the question list | Run it only if you change questions |

## How the pieces fit

```
+--------------------+  1. opens the browser link or Teams tab  +-------------------------------+
| Evaluator          | ---------------------------------------> | "SI Scoring" Power Apps app   |
| (any browser,      | <--------------------------------------- | (one screen: scrScore)        |
|  or Teams)         |  6. sees only their own scores           +---------------+---------------+
+--------------------+                                                          |
                                          2. reads Assignments and System-      |  3. saves the draft and
                                             Integrators (read-only)            |     submitted copies AS
                                                                                v     the signed-in person
+------------------------------------------------------------------------------------------------+
| SharePoint site "SI Scoring"  (you are an Owner; evaluators are Members with Contribute)        |
|                                                                                                |
|   Scores            : 2 rows per evaluator per system integrator (Draft, Submitted)            |
|                       item-level permissions: each person reads and edits ONLY rows they made |
|   Assignments       : who scores which buckets, and who is the admin (evaluators: read-only)  |
|   SystemIntegrators : SI names + the 3 auto-populated scores (evaluators: read-only)          |
+-----------------------------------------------+------------------------------------------------+
                                                | 4. the admin (site Owner) can read every row
                                                v
+--------------------+  5. Refresh All    +-------------------------------------------+
| Admin              | -----------------> | Excel compile workbook (admin's OneDrive)  |
| (app admin view)   |                    | one row per evaluator, SI and question    |
+--------------------+                    +-------------------------------------------+
```

**One evaluator's answers, step by step.** Evaluator 2 is assigned Functional, AI Readiness and Customer References. Here's what happens to their scores:

1. Evaluator 2 opens the app, picks **SI 1**, then the **Functional** tab and **Product layer 3**. They select **4** for "Level of customisation needed" and write "Heavy checkout customisation" as the comment. Nothing is saved yet. The status bar shows "● Unsaved changes".
2. They select **Save draft**. The app writes one row to the Scores list. Its Title is `evaluator2@… | SI 1 | Draft`, its RowType is `Draft`, and its Answers column holds `[{"Comment":"Heavy checkout customisation","Key":"func|L2|1","Score":4}, …]`. SharePoint records Evaluator 2 as the creator.
3. They select **Submit scores**. The app writes a second row with RowType `Submitted` and the time it was submitted. The scores are now locked.
4. You open the admin view, choose SI 1 and Evaluator 2, and see the submitted scores.
5. Evaluator 2 selects **Edit scores** and changes the 4 to a 3. Only the Draft row changes, so you still see 4, plus the note "Evaluator is currently editing". You see the 3 only after they select **Resubmit scores**.
6. Evaluator 1 opens the app at the same time. SharePoint never sends Evaluator 2's rows to Evaluator 1, even if Evaluator 1 opens the Scores list directly in a browser.

---

## Step 1: Create the SharePoint site (5 minutes)

1. Go to `https://<your-company>.sharepoint.com`, select **+ Create site**, then **Communication site** and the **Blank** template.
2. Name the site **SI Scoring** and set its address to `…/sites/SIScoring`.
   - Use a communication site, not a Teams team. Team owners automatically become site owners, and site owners can see everyone's scores.
   - If you're not allowed to create sites, ask IT for a communication site and make sure you are its Owner.

## Step 2: Create the three lists (15 minutes)

For each list, go to **+ New → List → Blank list**, type the exact name shown, then add columns with **+ Add column**.

- Type every column name exactly as shown: no spaces, same capital letters. The app and the Excel query refer to these names.
- Don't rename the built-in **Title** column.

**List `Scores`**

| Column name | Type | Notes |
|---|---|---|
| Title | (already there) | The app fills it in |
| SI | Single line of text | |
| RowType | Single line of text | Either "Draft" or "Submitted" |
| EvaluatorEmail | Single line of text | |
| EditState | Single line of text | |
| Answers | Multiple lines of text | Under **More options**, leave "Use enhanced rich text" and "Append changes to existing text" **off** |
| SubmittedAt | Date and time | Set **Include time** to Yes |

**List `Assignments`**

| Column name | Type |
|---|---|
| Title | (already there). Holds the person's sign-in email address. |
| EvaluatorName | Single line of text |
| Team | Single line of text |
| Buckets | Single line of text |
| Role | Single line of text |

**List `SystemIntegrators`**

| Column name | Type |
|---|---|
| Title | (already there). Holds the system integrator's name, for example "SI 1". |
| DisplayOrder | Number |
| TechRequirementsMet | Number (0 to 5) |
| FunctionalOutOfBox | Number (0 to 5) |
| TimelineMeetsDates | Number (0 to 5) |

## Step 3: Lock down the permissions (10 minutes)

These four settings are what make the scoring blind. Do every one.

1. **Each evaluator sees only their own scores.** Open the Scores list, go to ⚙ **List settings → Advanced settings → Item-level Permissions**, and set:
   - **Read access:** "Read items that were created by the user"
   - **Create and Edit access:** "Create items and edit items that were created by the user"

   Select **OK**.
2. **Members can't change list settings.** By default Members get "Edit", which would let them switch off the setting above. Go to ⚙ **Site permissions → Advanced permissions settings**, tick **SI Scoring Members**, select **Edit User Permissions**, tick **Contribute**, untick **Edit**, then select **OK**.
3. **Evaluators can only read Assignments and SystemIntegrators.** For each of these two lists, go to ⚙ **List settings → Permissions for this list → Stop Inheriting Permissions**. Tick **SI Scoring Members**, select **Edit User Permissions**, tick only **Read**, then select **OK**.
4. **Add people.** Go to ⚙ **Site permissions → Share site**.
   - Add the evaluators with **Edit**. That puts them in the Members group, which is now Contribute.
   - Add a backup admin with **Full control**.
   - Never give an evaluator Full control, because Owners see every row.

## Step 4: Fill in the two settings lists (5 minutes)

Open each list and use **Edit in grid view**.

**Assignments**. The Title must be the person's sign-in address in lower case. If you're unsure, the app shows the address it expects on its "not set up" message.

| Title | EvaluatorName | Team | Buckets | Role |
|---|---|---|---|---|
| you@yourcompany.com | Scoring Admin | Admin | | Admin |
| evaluator1@yourcompany.com | Evaluator 1 | Client · IT | tech;func;ai;del | Evaluator |
| evaluator2@yourcompany.com | Evaluator 2 | Client · Business | func;ai;ref | Evaluator |

- **Bucket codes:** `tech` = Technical, `func` = Functional, `ai` = AI Readiness, `del` = Delivery, `ref` = Customer References. Separate them with semicolons.
- **Admin rows:** give an admin row some Buckets if that admin also scores. They then get a "My scoring" button in the header.

**SystemIntegrators**. Use the real names, and finalise them **before** scoring starts. Saved scores are linked by name.

| Title | DisplayOrder | TechRequirementsMet | FunctionalOutOfBox | TimelineMeetsDates |
|---|---|---|---|---|
| SI 1 | 1 | 4 | 3 | 5 |
| SI 2 | 2 | 3 | 4 | 4 |
| … up to SI 6 | | | | |

The three number columns are the "AUTO-POPULATED · LOCKED" scores. Every evaluator sees the same value. You can update them at any time.

## Step 5: Build the app by pasting (20 minutes)

1. Go to **make.powerapps.com**. In the top right, check that the environment is your company's default environment, which is usually named after the company.
2. Select **+ Create → Blank app → Blank canvas app**. Name it **SI Scoring**, choose **Format: Tablet**, then select **Create**.
3. **Add the data.** In the left rail, select the **Data** icon (cylinder), then **Add data → SharePoint**. Sign in, pick the **SI Scoring** site, tick **Scores**, **Assignments** and **SystemIntegrators**, then select **Connect**.
4. **Paste the formulas.** In the **Tree view**, select **App**. In the property drop-down at the far left of the formula bar, choose **Formulas**. Delete anything already there, then paste the whole of `app/App.Formulas.txt`.
5. **Paste the screen.** Open `app/scrScore.pa.yaml` in a text editor, select everything, and copy it. In the Tree view, right-click **Screen1** and choose **Paste** (it may be labelled "Paste code"), or select Screen1 and press Ctrl+V.
   - If the browser asks for clipboard access, allow it.
   - A new screen called **scrScore** should appear.
   - If Studio says `Property 'Screen1' not found`, select **App** at the top of the Tree view and paste again.
6. Right-click **Screen1** and choose **Delete**, so that scrScore is the first screen.
7. **Check for errors.** Open the **App checker** (stethoscope icon).
   - Yellow delegation warnings are fine: the lists are small.
   - Red errors usually mean a list or column name differs from Step 2.
   - If you see an error you can't fix, copy its exact text and send it to me.
8. **Save** (Ctrl+S), then **Publish**.

## Step 6: Test it (15 minutes, with one colleague)

Select **Play** (F5). You'll start in the admin view.

| # | Who | Do this | You should see |
|---|---|---|---|
| 1 | You | Open the app | "Evaluator 1 has not submitted scores for SI 1 yet." |
| 2 | Colleague (Evaluator 1) | Open the app link, score a few Functional questions on two layers, then select **Save draft**. Close the app and reopen it. | The scores are still there. Tabs they're not assigned to show 🔒 and "Frozen". The layer list shows ✓ or "1/2". |
| 3 | You | Select **Refresh** | Still "has not submitted". Drafts are private. |
| 4 | Colleague | Select **Submit scores** | The scores lock, with the message "Scores for SI 1 submitted on …" |
| 5 | You | Select **Refresh** | Their scores, read-only. Empty comment boxes are hidden. |
| 6 | Colleague | Select **Edit scores**, change a score, then **Save draft** | You still see the old score, plus "Evaluator is currently editing". |
| 7 | Colleague | Select **Resubmit scores** | After you refresh, you see the new score. |
| 8 | Colleague | Open `https://<your-company>.sharepoint.com/sites/SIScoring/Lists/Scores` in a browser | Only their own rows. This is the blind-scoring check. |

## Step 7: Share it, get the browser link, add it to Teams (5 minutes)

1. **Share.** At make.powerapps.com, go to **Apps**, select "…" next to SI Scoring, then **Share**. Add the evaluators, or a group containing them, as **User**. Sharing the app does not give access to the data; Step 3 handled that.
2. **Browser link.** Select "…", then **Details**, then **Web link**. It looks like `https://apps.powerapps.com/play/e/<environment>/a/<app-id>?tenantId=<tenant>`. Send it to the evaluators.
3. **Teams (optional).** Play the app and select **Add to Teams** at the top right. Either add it to the scoring team's channel as a tab, or as a personal app. It's the same app and the same data.

## Step 8: Set up the admin's Excel compile workbook (10 minutes)

This replaces the prototype's "Download scores (Excel)" button.

1. Use the **Excel desktop app**: Excel for the web can't create this query. Go to **Data → Get Data → From Other Sources → Blank Query**.
2. In the Power Query window, go to **Home → Advanced Editor**, delete what's there, and paste all of `excel/CompileScores.pq`.
3. On the line `SiteUrl = "https://YOURCOMPANY.sharepoint.com/sites/SIScoring"`, put in your real site address, then select **Done**.
4. When asked for credentials, choose **Organizational account → Sign in → Connect**.
5. Select **Close & Load**. You get one row per evaluator, system integrator and question, with these columns:
   - SI, Evaluator, Team, Bucket, Segment, Product layer, Question, Type, Score, Comment, Submitted at
   - plus an "Identity check" column, which flags any row saved by someone other than the named evaluator
6. To update it later, use **Data → Refresh All**.
7. To compare evaluators, insert a PivotTable with Rows = SI, Bucket; Columns = Evaluator; Values = Average of Score.

**Keep this workbook private,** in your own OneDrive, until results are revealed. Once refreshed, it contains everyone's scores. If an evaluator ever refreshed a copy, SharePoint would give them only their own rows. But a copy you've already refreshed would show them everything.

You can also put the workbook's web address in `fxCompileWorkbookUrl` in App → Formulas. An **Open compile workbook** button then appears in the admin view.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Pasting fails with an unknown control type on `Classic/DropDown` | Delete the `ddSI` and `ddEvaluator` blocks from the YAML and paste again. Then insert two **Classic → Drop down** controls by hand, name them `ddSI` and `ddEvaluator`, and copy each one's X, Y, Width, Items, Default, OnChange and Visible formulas from the YAML file. |
| Pasting fails with an error mentioning `Variant` on `galLayers` or `galQuestions` | In the YAML, change `Variant: Vertical` to `Variant: VariableHeight` and paste again. |
| Formulas show `;` problems, or `,` is rejected | Your Power Apps language uses a comma as the decimal separator. Switch the Power Apps language to English, then reload Studio. |
| "Your account (…) is not in the Assignments list" | Copy the address shown in brackets into the Assignments list's Title column, in lower case. |
| The admin view always says "has not submitted" | You must be an **Owner** of the SI Scoring site, and the Assignments Title must match the evaluator's sign-in address. |
| An evaluator can see other people's rows | They're an Owner of the site, or Step 3.1 or 3.2 wasn't done. |
| Scores disappear after closing the app | They weren't saved. Changing system integrator or mode saves automatically, but closing the app doesn't. Look for "● Unsaved changes". |

## Changing the questions later

The 69 questions live in two places: the app (App → Formulas) and the Excel query. Both are generated from the question list at the top of `tools/generate.py`, which is copied from the prototype's CONFIG section.

1. Edit `BUCKETS`, or `LAYER_COUNT`, in `tools/generate.py`.
2. Run `python3 tools/generate.py`.
3. Paste the new `App.Formulas.txt` over the old one, and the new `CompileScores.pq` into the Excel query.
4. Paste `scrScore.pa.yaml` again only if you added or removed a bucket or changed the number of layers.

Don't change questions after scoring has started. Saved answers are linked to question keys such as `func|L2|1`, which means "Functional, product layer 3, second question".

## Differences from the prototype

- **Sign-in:** real Microsoft 365 sign-in replaces the three demo sign-in buttons. Who is an admin, and who scores which buckets, comes from the Assignments list.
- **Download:** "Download scores (Excel)" is replaced by the compile workbook from Step 8.
- **Saving:** drafts are saved when you select **Save draft**, and automatically when you switch system integrator or mode. The status bar warns about unsaved changes.
- **Layer navigation:** the "Previous" and "Next" layer buttons sit under the layer list instead of under the questions.
- **Not tested in a real company tenant yet.** The screen file passes Microsoft's published YAML schema, and the generator checks that every bracket and quote is balanced. However, nobody has pasted it into a real Power Apps Studio yet, so expect a round of small fixes. Send me the exact error text.
