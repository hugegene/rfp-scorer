#!/usr/bin/env python3
"""Generate the SI scoring app files from one copy of the question list.

Run from the power-apps-v1 folder:

    python3 tools/generate.py                      # writes the three files below
    python3 tools/generate.py --schema pa.schema.yaml   # also validates the screen against
                                                        # Microsoft's Power Apps YAML schema

Writes:
    app/App.Formulas.txt     paste into Power Apps Studio: App > Formulas
    app/scrScore.pa.yaml     paste into Power Apps Studio Tree view (creates screen scrScore)
    excel/CompileScores.pq   paste into Excel: Get Data > Blank Query > Advanced Editor

The question list below is copied from SI_Scoring_App_Prototype_v4.html (CONFIG section).
Question keys match the prototype, for example "func|L2|1" = Functional, product layer 3,
second layer question; "tech|S|3" = Technical, fourth SI-understanding question.
"""
from __future__ import annotations

import argparse
import re
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------------------------
# 1. Survey content (from the prototype)
# --------------------------------------------------------------------------------------------
LAYER_COUNT = 9
LEGEND = "0 Not addressed · 1 Poor · 2 Weak · 3 Adequate · 4 Strong · 5 Excellent"

# Each SI-understanding question is (text, auto_field). auto_field names the number column in
# the SystemIntegrators SharePoint list that holds the auto-populated score; None = evaluator input.
BUCKETS = [
    dict(id="tech", name="Technical", layers=True,
         lq=["Fit of the proposed product to non-functional requirements",
             "Fit with target architecture and integration approach"],
         si=[("SI understanding of technical requirements", None),
             ("Quality of the proposed solution design", None),
             ("Integration approach and key technical risks", None),
             ("Number of RFP technical requirements confirmed as met", "TechRequirementsMet")]),
    dict(id="func", name="Functional", layers=True,
         lq=["Fit of the proposed product to functional requirements",
             "Level of customisation needed"],
         si=[("SI understanding of functional requirements", None),
             ("How the SI will deliver the functional scope", None),
             ("% of functional requirements met out-of-the-box", "FunctionalOutOfBox")]),
    dict(id="ai", name="AI Readiness", layers=True,
         lq=["AI capabilities built into the product",
             "Maturity of the product AI roadmap"],
         si=[("How the SI uses AI in delivery", None),
             ("How AI use is reflected in effort and price", None)]),
    dict(id="del", name="Delivery", layers=False, lq=[],
         si=[("Delivery methodology and approach", None),
             ("Plan, team and governance", None),
             ("Risk management and transfer", None),
             ("Proposed timeline meets client launch dates", "TimelineMeetsDates")]),
    dict(id="ref", name="Customer References", layers=False, lq=[],
         si=[("Track record on comparable eCommerce programmes", None),
             ("Feedback from reference calls", None)]),
]
AUTO_FIELDS = ["TechRequirementsMet", "FunctionalOutOfBox", "TimelineMeetsDates"]


def build_questions() -> list[dict]:
    questions, order = [], 0
    for b in BUCKETS:
        if b["layers"]:
            for li in range(LAYER_COUNT):
                for qi, text in enumerate(b["lq"]):
                    order += 1
                    questions.append(dict(
                        key=f"{b['id']}|L{li}|{qi}", bucket=b["id"], bucket_name=b["name"],
                        segment="Product fit", layer_index=li, layer=f"Product layer {li + 1}",
                        text=text, auto=False, auto_field="", order=order))
        for qi, (text, auto_field) in enumerate(b["si"]):
            order += 1
            questions.append(dict(
                key=f"{b['id']}|S|{qi}", bucket=b["id"], bucket_name=b["name"],
                segment="SI understanding", layer_index=-1, layer="",
                text=text, auto=bool(auto_field), auto_field=auto_field or "", order=order))
    return questions


def fx_str(s: str) -> str:
    """Power Fx text literal."""
    return '"' + s.replace('"', '""') + '"'


m_str = fx_str  # Power Query M uses the same doubling rule for quotes


# --------------------------------------------------------------------------------------------
# 2. App.Formulas (named formulas: constants only)
# --------------------------------------------------------------------------------------------
def app_formulas(questions: list[dict]) -> str:
    buckets = ",\n".join(
        f"    {{Id: {fx_str(b['id'])}, Name: {fx_str(b['name'])}, No: {i + 1}, "
        f"HasLayers: {'true' if b['layers'] else 'false'}}}"
        for i, b in enumerate(BUCKETS))
    rows = ",\n".join(
        f"    {{Key: {fx_str(q['key'])}, Bucket: {fx_str(q['bucket'])}, Segment: {fx_str(q['segment'])}, "
        f"LayerIndex: {q['layer_index']}, Layer: {fx_str(q['layer'])}, QText: {fx_str(q['text'])}, "
        f"Auto: {'true' if q['auto'] else 'false'}, AutoField: {fx_str(q['auto_field'])}, Order: {q['order']}}}"
        for q in questions)
    return (
        "// SI scoring app - named formulas. Generated by tools/generate.py; edit the question list there.\n"
        "// Paste everything below into Power Apps Studio: Tree view > App > property list > Formulas.\n\n"
        "// Optional: paste the web address of the admin's Excel compile workbook between the quotes\n"
        "// to show an \"Open compile workbook\" button in the admin view.\n"
        'fxCompileWorkbookUrl = "";\n\n'
        f"fxLegend = {fx_str(LEGEND)};\n\n"
        f"fxBuckets = Table(\n{buckets}\n);\n\n"
        f'fxLayers = ForAll(Sequence({LAYER_COUNT}), {{Idx: Value - 1, Name: "Product layer " & Value}});\n\n'
        f"fxQuestions = Table(\n{rows}\n);\n"
    )


# --------------------------------------------------------------------------------------------
# 3. Screen (Power Apps YAML for paste)
# --------------------------------------------------------------------------------------------
BLACK = "RGBA(0, 0, 0, 1)"
WHITE = "RGBA(255, 255, 255, 1)"
INK = "RGBA(64, 64, 64, 1)"
GREY = "RGBA(110, 110, 110, 1)"
LINE = "RGBA(191, 191, 191, 1)"
SOFT = "RGBA(242, 242, 242, 1)"
PALE = "RGBA(250, 250, 250, 1)"
DIVIDER = "RGBA(230, 230, 230, 1)"
SCREEN_W, SCREEN_H = 1366, 768


def dd(s: str) -> str:
    return textwrap.dedent(s).strip("\n")


def in_list(value_expr: str, list_var: str) -> str:
    """Power Fx test: is bucket id `value_expr` in the ';'-separated text `list_var`."""
    return f'((";" & {value_expr} & ";") in (";" & {list_var} & ";"))'


ANSWERS_JSON = dd("""
    JSON(
            ForAll(
                Filter(colAnswers, !IsBlank(Score) || !IsBlank(Comment)),
                {Key: ThisRecord.Key, Score: ThisRecord.Score, Comment: ThisRecord.Comment}
            ),
            JSONFormat.Compact
        )
""")

SAVE_DRAFT = dd("""
    Set(varDraft, Patch(Scores, If(IsBlank(varDraft), Defaults(Scores), varDraft), {
        Title: varMe & " | " & varSI & " | Draft",
        EvaluatorEmail: varMe, SI: varSI, RowType: "Draft",
        EditState: If(varState = "Editing", "Editing", "InProgress"),
        Answers: @@ANSWERS@@
    }));
    Set(varDirty, false)
""").replace("@@ANSWERS@@", ANSWERS_JSON)

AUTO_SWITCH = "Switch(ThisItem.AutoField, " + ", ".join(
    f'"{f}", varSIRec.{f}' for f in AUTO_FIELDS) + ")"

# Loads the rows for the current subject (the signed-in evaluator, or the evaluator the admin
# picked) and system integrator, and rebuilds colAnswers. Repeated wherever data must reload.
LOAD = dd("""
    If(varMode = "admin", Refresh(Scores));
    Set(varSubject, If(varMode = "admin", Lower(Trim(varViewRec.Title)), varMe));
    Set(varSubjectBuckets, If(varMode = "admin", Coalesce(varViewRec.Buckets, ""), varMyBuckets));
    If(varMode = "admin" && !@@INSUBJECT@@,
        Set(varBucket, Coalesce(First(Split(varSubjectBuckets, ";")).Value, "tech"));
        Set(varLayer, 0)
    );
    Set(varSIRec, LookUp(colSI, Title = varSI));
    Set(varSub, LookUp(Scores, EvaluatorEmail = varSubject && SI = varSI && RowType = "Submitted"));
    Set(varDraft, LookUp(Scores, EvaluatorEmail = varSubject && SI = varSI && RowType = "Draft"));
    Set(varState,
        If(varMode = "admin",
            If(IsBlank(varSub), "None", If(varDraft.EditState = "Editing", "Editing", "Submitted")),
            Coalesce(varDraft.EditState, If(IsBlank(varSub), "InProgress", "Submitted"))
        )
    );
    With(
        {saved: ForAll(
            Table(ParseJSON(Coalesce(If(varMode = "admin", varSub.Answers, Coalesce(varDraft.Answers, varSub.Answers)), "[]"))),
            {Key: Text(ThisRecord.Value.Key), Score: Value(ThisRecord.Value.Score), Comment: Text(ThisRecord.Value.Comment)}
        )},
        ClearCollect(colAnswers,
            ForAll(Filter(fxQuestions, !Auto) As q,
                {Key: q.Key, Bucket: q.Bucket,
                 Score: LookUp(saved, Key = q.Key).Score,
                 Comment: Coalesce(LookUp(saved, Key = q.Key).Comment, "")}
            )
        )
    );
    Set(varDirty, false)
""").replace("@@INSUBJECT@@", in_list("varBucket", "varSubjectBuckets"))

ON_VISIBLE = dd("""
    Set(varMe, Lower(User().Email));
    ClearCollect(colSI, Sort(SystemIntegrators, DisplayOrder));
    ClearCollect(colAssign, Assignments);
    Set(varMeRec, LookUp(colAssign, Lower(Trim(Title)) = varMe));
    Set(varIsAdmin, varMeRec.Role = "Admin");
    Set(varMyBuckets, Coalesce(varMeRec.Buckets, ""));
    Set(varMode, If(varIsAdmin, "admin", "evaluator"));
    Set(varSI, First(colSI).Title);
    Set(varViewRec, First(Filter(colAssign, Role = "Evaluator")));
    Set(varBucket, Coalesce(First(Split(varMyBuckets, ";")).Value, "tech"));
    Set(varLayer, 0);
    @@LOAD@@
""").replace("@@LOAD@@", LOAD)

SI_ON_CHANGE = dd("""
    If(varMode = "evaluator" && varDirty && varState <> "Submitted",
        @@SAVE@@;
        Notify("Draft for " & varSI & " saved", NotificationType.Information)
    );
    Set(varSI, Self.Selected.Value);
    @@LOAD@@
""").replace("@@SAVE@@", SAVE_DRAFT).replace("@@LOAD@@", LOAD)

EVALUATOR_ON_CHANGE = dd("""
    Set(varViewRec, LookUp(colAssign, Role = "Evaluator" && (EvaluatorName & " (" & Team & ")") = Self.Selected.Value));
    @@LOAD@@
""").replace("@@LOAD@@", LOAD)

SWITCH_MODE = dd("""
    If(varMode = "evaluator" && varDirty && varState <> "Submitted", @@SAVE@@);
    Set(varMode, If(varMode = "admin", "evaluator", "admin"));
    Set(varBucket, Coalesce(First(Split(If(varMode = "admin", Coalesce(varViewRec.Buckets, ""), varMyBuckets), ";")).Value, "tech"));
    Set(varLayer, 0);
    @@LOAD@@
""").replace("@@SAVE@@", SAVE_DRAFT).replace("@@LOAD@@", LOAD)

SAVE_BUTTON = SAVE_DRAFT + ";\n" + 'Notify("Draft saved", NotificationType.Success)'

SUBMIT_BUTTON = dd("""
    If(varState = "Submitted",
        Set(varDraft, Patch(Scores, If(IsBlank(varDraft), Defaults(Scores), varDraft), {
            Title: varMe & " | " & varSI & " | Draft",
            EvaluatorEmail: varMe, SI: varSI, RowType: "Draft", EditState: "Editing",
            Answers: Coalesce(varDraft.Answers, varSub.Answers)
        }));
        Set(varState, "Editing"),

        Set(varJson, @@ANSWERS@@);
        Set(varWasSubmitted, !IsBlank(varSub));
        Set(varSub, Patch(Scores, If(IsBlank(varSub), Defaults(Scores), varSub), {
            Title: varMe & " | " & varSI & " | Submitted",
            EvaluatorEmail: varMe, SI: varSI, RowType: "Submitted", EditState: "Submitted",
            Answers: varJson, SubmittedAt: Now()
        }));
        Set(varDraft, Patch(Scores, If(IsBlank(varDraft), Defaults(Scores), varDraft), {
            Title: varMe & " | " & varSI & " | Draft",
            EvaluatorEmail: varMe, SI: varSI, RowType: "Draft", EditState: "Submitted",
            Answers: varJson
        }));
        Set(varState, "Submitted");
        Set(varDirty, false);
        Notify(If(varWasSubmitted, "Scores for " & varSI & " resubmitted", "Scores for " & varSI & " submitted"), NotificationType.Success)
    )
""").replace("@@ANSWERS@@", ANSWERS_JSON)

CANCEL_EDIT = dd("""
    Set(varDraft, Patch(Scores, varDraft, {EditState: "Submitted", Answers: varSub.Answers}));
    Notify("Changes discarded", NotificationType.Information);
    @@LOAD@@
""").replace("@@LOAD@@", LOAD)

STATUS_TEXT = dd("""
    If(varMode = "admin",
        If(varState = "None",
            varViewRec.EvaluatorName & " has not submitted scores for " & varSI & " yet.",
            "✓ " & varViewRec.EvaluatorName & " has submitted scores for " & varSI &
                " (last submitted " & Text(varSub.SubmittedAt, "dd mmm, hh:mm") & "). View only." &
                If(varState = "Editing", " Evaluator is currently editing – showing last submitted scores.", "")
        ),
        Switch(varState,
            "Submitted", "✓ Scores for " & varSI & " submitted on " & Text(varSub.SubmittedAt, "dd mmm, hh:mm") &
                ". Select Edit scores to change and resubmit.",
            "Editing", "✎ Editing scores for " & varSI & ". Your last submission stays with the Admin until you resubmit." &
                If(varDirty, "   ● Unsaved changes", ""),
            If(varDirty, "● Unsaved changes – select Save draft before you close the app.",
                If(IsBlank(varDraft), "Not started yet.", "Draft last saved " & Text(varDraft.Modified, "dd mmm, hh:mm") & "."))
        )
    )
""")

PROGRESS_TEXT = (
    '"Progress for " & varSI & ": " & '
    f'CountRows(Filter(colAnswers, !IsBlank(Score) && {in_list("Bucket", "varMyBuckets")})) & " / " & '
    f'CountRows(Filter(fxQuestions, !Auto && {in_list("Bucket", "varMyBuckets")})) & " questions scored"'
)

CAN_EDIT = (f'If(varMode = "evaluator" && varState <> "Submitted" && !IsBlank(varMeRec) && '
            f'{in_list("varBucket", "varMyBuckets")}, "1", "0")')

FROZEN_VISIBLE = f'varMode = "evaluator" && !IsBlank(varMeRec) && !{in_list("varBucket", "varMyBuckets")}'

HAS_LAYERS = "LookUp(fxBuckets, Id = varBucket).HasLayers"
NOT_EMPTY_ADMIN = '!(varMode = "admin" && varState = "None")'
FOOTER_VISIBLE = 'varMode = "evaluator" && !IsBlank(varMeRec)'


def ctrl(name, control, props, children=None, variant=None):
    return dict(name=name, control=control, variant=variant, props=props, children=children or [])


def label(name, x, y, w, h, text, **extra):
    props = dict(X=str(x), Y=str(y), Width=str(w), Height=str(h), Text=text,
                 Font="Font.Arial", Size="10", Color=BLACK)
    props.update(extra)
    return ctrl(name, "Label", props)


def rect(name, x, y, w, h, fill, **extra):
    props = dict(X=str(x), Y=str(y), Width=str(w), Height=str(h), Fill=fill)
    props.update(extra)
    return ctrl(name, "Rectangle", props)


def button(name, x, y, w, h, text, on_select, style="black", **extra):
    if style == "black":
        colors = dict(Fill=BLACK, Color=WHITE, BorderColor=BLACK, HoverFill=INK, HoverColor=WHITE,
                      PressedFill=INK, PressedColor=WHITE)
    else:  # ghost
        colors = dict(Fill=WHITE, Color=BLACK, BorderColor=BLACK, HoverFill=SOFT, HoverColor=BLACK,
                      PressedFill=SOFT, PressedColor=BLACK)
    props = dict(X=str(x), Y=str(y), Width=str(w), Height=str(h), Text=text, OnSelect=on_select,
                 Font="Font.Arial", Size="11", FontWeight="FontWeight.Bold", BorderThickness="1",
                 RadiusTopLeft="0", RadiusTopRight="0", RadiusBottomLeft="0", RadiusBottomRight="0")
    props.update(colors)
    props.update(extra)
    return ctrl(name, "Classic/Button", props)


def dropdown(name, x, y, w, items, default, on_change, **extra):
    props = dict(X=str(x), Y=str(y), Width=str(w), Height="36", Items=items, Default=default,
                 OnChange=on_change, Font="Font.Arial", Size="11", Color=BLACK, Fill=WHITE,
                 BorderColor=LINE, ChevronBackground=BLACK, ChevronFill=WHITE)
    props.update(extra)
    return ctrl(name, "Classic/DropDown", props)


def build_screen():
    c = []
    # Header
    c.append(rect("recHeader", 0, 0, SCREEN_W, 56, BLACK))
    c.append(label("lblTitle", 24, 0, 520, 56,
                   '"SI Proposal Scoring" & If(varMode = "admin", "   ·   ADMIN", "")',
                   Color=WHITE, Size="15", FontWeight="FontWeight.Bold"))
    c.append(label("lblUser", 560, 0, 620, 56, '"Signed in as " & User().FullName',
                   Color=LINE, Align="Align.Right"))
    c.append(button("btnSwitchMode", 1196, 12, 150, 32,
                    'If(varMode = "admin", "My scoring", "Admin view")', SWITCH_MODE,
                    BorderColor=WHITE, Visible='varIsAdmin && varMyBuckets <> ""'))
    # Selection bar
    c.append(rect("recBar", 0, 56, SCREEN_W, 72, WHITE))
    c.append(label("lblSIHeading", 24, 60, 240, 22, '"Select SI"', Size="9",
                   FontWeight="FontWeight.Bold", Color=INK))
    c.append(dropdown("ddSI", 24, 84, 240, "ForAll(colSI, Title)", "varSI", SI_ON_CHANGE))
    c.append(label("lblEvaluatorHeading", 284, 60, 300, 22, '"Select evaluator"', Size="9",
                   FontWeight="FontWeight.Bold", Color=INK, Visible='varMode = "admin"'))
    c.append(dropdown("ddEvaluator", 284, 84, 300,
                      'ForAll(Filter(colAssign, Role = "Evaluator"), EvaluatorName & " (" & Team & ")")',
                      'varViewRec.EvaluatorName & " (" & varViewRec.Team & ")"', EVALUATOR_ON_CHANGE,
                      Visible='varMode = "admin"'))
    c.append(button("btnRefresh", 604, 84, 110, 36, '"Refresh"', LOAD, style="ghost",
                    Visible='varMode = "admin"'))
    c.append(button("btnOpenWorkbook", 724, 84, 230, 36, '"Open compile workbook"',
                    "Launch(fxCompileWorkbookUrl)", style="ghost",
                    Visible='varMode = "admin" && fxCompileWorkbookUrl <> ""'))
    c.append(label("lblProgress", 700, 84, 642, 36, PROGRESS_TEXT, Align="Align.Right", Color=INK,
                   Visible=FOOTER_VISIBLE))
    # Bucket tabs
    c.append(rect("recTabs", 0, 128, SCREEN_W, 48, WHITE))
    c.append(rect("recTabsLine", 0, 175, SCREEN_W, 1, LINE))
    for i, b in enumerate(BUCKETS):
        bid, suffix = b["id"], b["id"].capitalize()
        assigned = in_list(f'"{bid}"', "varSubjectBuckets")
        c.append(button(
            f"btnTab{suffix}", 24 + i * 210, 128, 204, 46,
            f'"{i + 1}   {b["name"]}" & If({assigned}, "", "  🔒")',
            f'If(varMode = "evaluator" || {assigned}, Set(varBucket, "{bid}"); Set(varLayer, 0))',
            Fill=WHITE, HoverFill=SOFT, PressedFill=SOFT, BorderThickness="0", BorderColor=WHITE,
            Color=f'If(!{assigned}, {LINE}, If(varBucket = "{bid}", {BLACK}, {INK}))',
            HoverColor="Self.Color", PressedColor="Self.Color"))
        c.append(rect(f"recTab{suffix}", 24 + i * 210, 171, 204, 4, BLACK,
                      Visible=f'varBucket = "{bid}"'))
    # Status message
    c.append(label("lblStatus", 24, 184, 1318, 40, STATUS_TEXT, Fill=WHITE, BorderColor=LINE,
                   BorderThickness="1", PaddingLeft="14"))
    # Product-layer sidebar
    layer_done = dd("""
        With(
            {n: CountRows(Filter(colAnswers, Bucket = varBucket && StartsWith(Key, varBucket & "|L" & ThisItem.Idx & "|") && !IsBlank(Score))),
             t: CountRows(Filter(fxQuestions, Bucket = varBucket && LayerIndex = ThisItem.Idx))},
            If(n = t, "✓", n & "/" & t)
        )
    """)
    c.append(ctrl("galLayers", "Gallery", dict(
        X="24", Y="232", Width="220", Height=str(LAYER_COUNT * 44), Items="fxLayers",
        TemplateSize="44", TemplatePadding="0", Fill=PALE, BorderColor=LINE, BorderThickness="1",
        TemplateFill=f"If(ThisItem.Idx = varLayer, {WHITE}, {PALE})", ShowScrollbar="false",
        OnSelect="Set(varLayer, ThisItem.Idx)",
        Visible=f"{HAS_LAYERS} && {NOT_EMPTY_ADMIN}"), variant="Vertical", children=[
        rect("recLayerSelected", 0, 0, 4, 44, BLACK, Visible="ThisItem.Idx = varLayer",
             OnSelect="Select(Parent)"),
        label("lblLayerName", 14, 0, 140, 44, "ThisItem.Name", OnSelect="Select(Parent)",
              FontWeight="If(ThisItem.Idx = varLayer, FontWeight.Bold, FontWeight.Normal)",
              Color=f"If(ThisItem.Idx = varLayer, {BLACK}, {INK})"),
        label("lblLayerDone", 150, 0, 56, 44, layer_done, Align="Align.Right", Size="9",
              OnSelect="Select(Parent)", Color=f'If(Self.Text = "✓", {BLACK}, {GREY})',
              FontWeight='If(Self.Text = "✓", FontWeight.Bold, FontWeight.Normal)'),
        rect("recLayerDivider", 0, 43, 220, 1, DIVIDER, Width="Parent.TemplateWidth"),
    ]))
    c.append(button("btnPrevLayer", 24, 636, 106, 36, '"← Previous"',
                    "Set(varLayer, Max(0, varLayer - 1))", style="ghost", Size="10",
                    Visible="galLayers.Visible",
                    DisplayMode="If(varLayer <= 0, DisplayMode.Disabled, DisplayMode.Edit)"))
    c.append(button("btnNextLayer", 138, 636, 106, 36, '"Next →"',
                    f"Set(varLayer, Min({LAYER_COUNT - 1}, varLayer + 1))", style="ghost", Size="10",
                    Visible="galLayers.Visible",
                    DisplayMode=f"If(varLayer >= {LAYER_COUNT - 1}, DisplayMode.Disabled, DisplayMode.Edit)"))
    # Questions
    score_text = dd(f"""
        With(
            {{v: If(ThisItem.Auto, {AUTO_SWITCH}, LookUp(colAnswers, Key = ThisItem.Key).Score)}},
            If(IsBlank(v), "", Text(v))
        )
    """)
    q_children = [
        label("lblScore", 0, 0, 10, 10, score_text, Visible="false"),
        label("lblCaption", 16, 6, 600, 20,
              'If(ThisItem.LayerIndex >= 0, "A. Product fit – " & ThisItem.Layer, '
              'If(LookUp(fxBuckets, Id = ThisItem.Bucket).HasLayers, "B. ", "") & "SI understanding")',
              Size="9", Color=GREY, FontWeight="FontWeight.Bold"),
        label("lblTag", 0, 6, 220, 20,
              'If(ThisItem.Auto, "AUTO-POPULATED · LOCKED", "EVALUATOR INPUT")',
              X="Parent.TemplateWidth - 236", Align="Align.Center", Size="8",
              FontWeight="FontWeight.Bold", Fill=f"If(ThisItem.Auto, {INK}, {WHITE})",
              Color=f"If(ThisItem.Auto, {WHITE}, {GREY})", BorderColor=f"If(ThisItem.Auto, {INK}, {GREY})",
              BorderThickness="1"),
        label("lblQuestion", 16, 26, 600, 24, "ThisItem.QText", Size="12",
              Width="Parent.TemplateWidth - 32"),
        label("lblHint", 16, 50, 600, 20,
              'If(ThisItem.Auto, "Calculated from the SI response; same for all evaluators.", '
              '"Score based on the SI proposal and RFP response.")',
              Size="9", Color=GREY, Width="Parent.TemplateWidth - 32"),
    ]
    for n in range(6):
        sel = f'lblScore.Text = "{n}"'
        q_children.append(button(
            f"btnScore{n}", 16 + n * 50, 76, 44, 36, f'"{n}"',
            f'If(lblCanEdit.Text = "1" && !ThisItem.Auto, '
            f'Patch(colAnswers, LookUp(colAnswers, Key = ThisItem.Key), {{Score: {n}}}); Set(varDirty, true))',
            Size="12", BorderColor=LINE,
            Fill=f"If({sel}, If(ThisItem.Auto, {INK}, {BLACK}), If(ThisItem.Auto, {SOFT}, {WHITE}))",
            Color=f"If({sel}, {WHITE}, If(ThisItem.Auto, {LINE}, {BLACK}))",
            HoverFill="Self.Fill", HoverColor="Self.Color", PressedFill="Self.Fill",
            PressedColor="Self.Color"))
    q_children += [
        label("lblLegend", 16, 116, 330, 20, "fxLegend", Size="8", Color=GREY),
        ctrl("txtComment", "Classic/TextInput", dict(
            X="340", Y="76", Width="Parent.TemplateWidth - 356", Height="60",
            Mode="TextMode.MultiLine", Font="Font.Arial", Size="10", BorderColor=LINE,
            HintText='"Comment / rationale (optional)"',
            Default="LookUp(colAnswers, Key = ThisItem.Key).Comment",
            DisplayMode='If(lblCanEdit.Text = "1", DisplayMode.Edit, DisplayMode.View)',
            Visible='!ThisItem.Auto && (varMode = "evaluator" || !IsBlank(LookUp(colAnswers, Key = ThisItem.Key).Comment))',
            OnChange='If(lblCanEdit.Text = "1", Patch(colAnswers, LookUp(colAnswers, Key = ThisItem.Key), '
                     '{Comment: Self.Text}); Set(varDirty, true))')),
        rect("recQuestionDivider", 0, 149, 1000, 1, DIVIDER, Width="Parent.TemplateWidth"),
    ]
    c.append(ctrl("galQuestions", "Gallery", dict(
        X=f"If({HAS_LAYERS}, 260, 24)", Y="232", Width="1342 - Self.X", Height="466",
        Items="Filter(fxQuestions, Bucket = varBucket && (LayerIndex = -1 || LayerIndex = varLayer))",
        TemplateSize="150", TemplatePadding="0", TemplateFill=WHITE, Fill=WHITE,
        BorderColor=LINE, BorderThickness="1", Visible=NOT_EMPTY_ADMIN),
        variant="Vertical", children=q_children))
    # Overlays
    c.append(rect("recFrozen", 24, 232, 1318, 466, "RGBA(242, 242, 242, 0.75)", Visible=FROZEN_VISIBLE))
    c.append(label("lblFrozen", 483, 330, 400, 100,
                   '"🔒 Frozen" & Char(10) & "You are not assigned to score " & '
                   'LookUp(fxBuckets, Id = varBucket).Name & "."',
                   Fill=WHITE, BorderColor=LINE, BorderThickness="1", Align="Align.Center", Size="11",
                   Visible="recFrozen.Visible"))
    c.append(label("lblNotSetUp", 24, 232, 1318, 466,
                   '"Your account (" & varMe & ") is not in the Assignments list yet. '
                   'Ask the scoring admin to add it, then reopen the app."',
                   Fill=WHITE, BorderColor=LINE, BorderThickness="1", PaddingLeft="18", Size="11",
                   VerticalAlign="VerticalAlign.Top", PaddingTop="18", Visible="IsBlank(varMeRec)"))
    # Footer
    c.append(rect("recFooter", 0, 712, SCREEN_W, 56, WHITE, Visible=FOOTER_VISIBLE))
    c.append(rect("recFooterLine", 0, 712, SCREEN_W, 1, LINE, Visible="recFooter.Visible"))
    c.append(label("lblFooter", 24, 712, 700, 56,
                   '"Your buckets: " & Concat(Filter(fxBuckets, ' + in_list("Id", "varMyBuckets") + '), Name, ", ")',
                   Color=INK, Visible="recFooter.Visible"))
    c.append(button("btnCancelEdit", 816, 722, 160, 36, '"Cancel edit"', CANCEL_EDIT, style="ghost",
                    Visible='recFooter.Visible && varState = "Editing"'))
    c.append(button("btnSaveDraft", 986, 722, 160, 36, '"Save draft"', SAVE_BUTTON, style="ghost",
                    Visible='recFooter.Visible && varState <> "Submitted"'))
    c.append(button("btnSubmit", 1156, 722, 186, 36,
                    'Switch(varState, "Submitted", "Edit scores", "Editing", "Resubmit scores", "Submit scores")',
                    SUBMIT_BUTTON, Visible="recFooter.Visible"))
    # Hidden helper: "1" when the signed-in evaluator may change scores on the visible tab
    c.append(label("lblCanEdit", 0, 0, 10, 10, CAN_EDIT, Visible="false"))
    return dict(name="scrScore", props=dict(Fill=SOFT, OnVisible=ON_VISIBLE), children=c)


def yaml_formula(name: str, formula: str, indent: int) -> list[str]:
    pad = " " * indent
    value = "=" + formula.strip()
    if re.search(r"[:#\n\t]", value) or len(value) > 110:
        return [f"{pad}{name}: |-"] + [f"{pad}  {line}" if line else "" for line in value.split("\n")]
    return [f"{pad}{name}: {value}"]


def yaml_control(c: dict, indent: int) -> list[str]:
    pad = " " * indent
    out = [f"{pad}- {c['name']}:", f"{pad}    Control: {c['control']}"]
    if c["variant"]:
        out.append(f"{pad}    Variant: {c['variant']}")
    out.append(f"{pad}    Properties:")
    for k, v in c["props"].items():
        out += yaml_formula(k, v, indent + 6)
    if c["children"]:
        out.append(f"{pad}    Children:")
        for child in c["children"]:
            out += yaml_control(child, indent + 6)
    return out


def screen_yaml(screen: dict) -> str:
    lines = ["Screens:", f"  {screen['name']}:", "    Properties:"]
    for k, v in screen["props"].items():
        lines += yaml_formula(k, v, 6)
    lines.append("    Children:")
    for c in screen["children"]:
        lines += yaml_control(c, 6)
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# 4. Excel compile query (Power Query M)
# --------------------------------------------------------------------------------------------
def m_query(questions: list[dict]) -> str:
    rows = ",\n".join(
        f"            {{{m_str(q['key'])}, {m_str(q['bucket'])}, {m_str(q['bucket_name'])}, "
        f"{m_str(q['segment'])}, {m_str(q['layer'])}, {m_str(q['text'])}, "
        f"{m_str('Auto' if q['auto'] else 'Evaluator')}, {m_str(q['auto_field'])}, {q['order']}}}"
        for q in questions)
    template = dd("""
        // SI scoring - compile all SUBMITTED scores into one table (one row per evaluator, SI and question).
        // Generated by tools/generate.py. Paste into Excel: Data > Get Data > From Other Sources >
        // Blank Query > Advanced Editor. Change SiteUrl below, then sign in with "Organizational account".
        // Only the scoring admin (an Owner of the site) sees everyone's rows; anyone else sees only their own.
        let
            SiteUrl = "https://YOURCOMPANY.sharepoint.com/sites/SIScoring",

            GetItems = (listTitle as text, query as record) as list =>
                let
                    Response = Json.Document(
                        Web.Contents(
                            SiteUrl,
                            [
                                RelativePath = "_api/web/lists/getbytitle('" & listTitle & "')/items",
                                Query = Record.Combine({[#"$top" = "5000"], query}),
                                Headers = [Accept = "application/json;odata=nometadata"]
                            ]
                        )
                    )
                in
                    Response[value],

            Questions = #table(
                type table [Key = text, Bucket = text, BucketName = text, Segment = text, ProductLayer = text,
                            Question = text, Type = text, AutoField = text, QOrder = number],
                {
        @@ROWS@@
                }
            ),

            ScoresRaw = GetItems("Scores", [
                #"$select" = "Id,SI,EvaluatorEmail,Answers,SubmittedAt,Author/EMail,Author/Title",
                #"$expand" = "Author",
                #"$filter" = "RowType eq 'Submitted'"
            ]),
            Scores = Table.FromRecords(List.Transform(ScoresRaw, (r) => Record.SelectFields(r, {"Id", "SI", "EvaluatorEmail", "Answers", "SubmittedAt", "Author"}, MissingField.UseNull)),
                {"Id", "SI", "EvaluatorEmail", "Answers", "SubmittedAt", "Author"}),
            ScoresAuthor = Table.ExpandRecordColumn(Scores, "Author", {"EMail", "Title"}, {"CreatedByEmail", "CreatedByName"}),
            ScoresKeyed = Table.AddColumn(ScoresAuthor, "EmailKey", each Text.Lower(Text.Trim(if [EvaluatorEmail] = null then "" else [EvaluatorEmail])), type text),

            AssignRaw = GetItems("Assignments", [#"$select" = "Title,EvaluatorName,Team,Buckets,Role"]),
            Assign = Table.FromRecords(List.Transform(AssignRaw, (r) => Record.SelectFields(r, {"Title", "EvaluatorName", "Team", "Buckets", "Role"}, MissingField.UseNull)),
                {"Title", "EvaluatorName", "Team", "Buckets", "Role"}),
            AssignKeyed = Table.AddColumn(Assign, "EmailKey", each Text.Lower(Text.Trim(if [Title] = null then "" else [Title])), type text),

            SIRaw = GetItems("SystemIntegrators", [#"$select" = "Title,DisplayOrder,@@AUTOFIELDS@@"]),
            SIs = Table.FromRecords(List.Transform(SIRaw, (r) => Record.SelectFields(r, {"Title", "DisplayOrder", @@AUTOFIELDLIST@@}, MissingField.UseNull)),
                {"Title", "DisplayOrder", @@AUTOFIELDLIST@@}),

            Joined = Table.NestedJoin(ScoresKeyed, {"EmailKey"}, AssignKeyed, {"EmailKey"}, "Assignment", JoinKind.LeftOuter),
            WithAssign = Table.ExpandTableColumn(Joined, "Assignment", {"EvaluatorName", "Team", "Buckets"}, {"EvaluatorName", "Team", "Buckets"}),

            WithRows = Table.AddColumn(WithAssign, "Rows", each
                let
                    si = [SI],
                    bucketList = List.Select(Text.Split(if [Buckets] = null then "" else [Buckets], ";"), (b) => Text.Trim(b) <> ""),
                    answerList = try Json.Document([Answers]) otherwise {},
                    answers = Table.FromRecords(List.Transform(answerList, (a) => Record.SelectFields(a, {"Key", "Score", "Comment"}, MissingField.UseNull)), type table [Key = text, Score = nullable number, Comment = nullable text]),
                    siMatches = Table.SelectRows(SIs, (r) => r[Title] = si),
                    siRow = if Table.IsEmpty(siMatches) then null else Table.First(siMatches),
                    qs = Table.SelectRows(Questions, (q) => List.Contains(List.Transform(bucketList, Text.Trim), q[Bucket])),
                    joined = Table.NestedJoin(qs, {"Key"}, answers, {"Key"}, "Answer", JoinKind.LeftOuter),
                    expanded = Table.ExpandTableColumn(joined, "Answer", {"Score", "Comment"}, {"Score", "Comment"}),
                    withAuto = Table.AddColumn(expanded, "FinalScore", (q) =>
                        if q[Type] = "Auto"
                        then (if siRow = null then null else Record.FieldOrDefault(siRow, q[AutoField], null))
                        else q[Score])
                in
                    withAuto),

            Expanded = Table.ExpandTableColumn(WithRows, "Rows",
                {"QOrder", "BucketName", "Segment", "ProductLayer", "Question", "Type", "FinalScore", "Comment"},
                {"QOrder", "Bucket", "Segment", "Product layer", "Question", "Type", "Score", "Comment"}),
            WithSubmitted = Table.AddColumn(Expanded, "Submitted at", each
                try DateTimeZone.RemoveZone(DateTimeZone.ToLocal(DateTimeZone.FromText([SubmittedAt]))) otherwise null,
                type nullable datetime),
            WithEvaluator = Table.AddColumn(WithSubmitted, "Evaluator", each
                if [EvaluatorName] = null then [CreatedByName] else [EvaluatorName], type text),
            WithCheck = Table.AddColumn(WithEvaluator, "Identity check", each
                if Text.Lower(if [CreatedByEmail] = null then "" else [CreatedByEmail]) = [EmailKey]
                then "OK"
                else "Check: saved by " & (if [CreatedByName] = null then "unknown" else [CreatedByName]),
                type text),
            Sorted = Table.Sort(WithCheck, {{"SI", Order.Ascending}, {"Evaluator", Order.Ascending}, {"QOrder", Order.Ascending}}),
            Final = Table.SelectColumns(Sorted, {"SI", "Evaluator", "Team", "Bucket", "Segment", "Product layer",
                "Question", "Type", "Score", "Comment", "Submitted at", "EvaluatorEmail", "Identity check"}),
            Typed = Table.TransformColumnTypes(Final, {{"Score", type number}})
        in
            Typed
    """)
    return (template.replace("@@ROWS@@", rows)
            .replace("@@AUTOFIELDS@@", ",".join(AUTO_FIELDS))
            .replace("@@AUTOFIELDLIST@@", ", ".join(f'"{f}"' for f in AUTO_FIELDS)) + "\n")


# --------------------------------------------------------------------------------------------
# 5. Checks
# --------------------------------------------------------------------------------------------
def check_balanced(formula: str, where: str) -> list[str]:
    """Bracket and quote balance, ignoring text inside Power Fx strings."""
    errors, stack, i = [], [], 0
    pairs = {")": "(", "]": "[", "}": "{"}
    while i < len(formula):
        ch = formula[i]
        if ch == '"':
            j = i + 1
            while True:
                j = formula.find('"', j)
                if j == -1:
                    return [f"{where}: unterminated text literal"]
                if j + 1 < len(formula) and formula[j + 1] == '"':
                    j += 2
                    continue
                break
            i = j + 1
            continue
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack[-1] != pairs[ch]:
                errors.append(f"{where}: unexpected '{ch}' at {i}")
                return errors
            stack.pop()
        i += 1
    if stack:
        errors.append(f"{where}: unclosed {''.join(stack)}")
    return errors


def walk(controls, parent="scrScore"):
    for c in controls:
        yield c, parent
        yield from walk(c["children"], c["name"])


def run_checks(screen: dict, yaml_text: str, schema_path: str | None) -> list[str]:
    import yaml  # PyYAML

    errors = []
    names = [c["name"] for c, _ in walk(screen["children"])]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        errors.append(f"duplicate control names: {sorted(dupes)}")
    for k, v in screen["props"].items():
        errors += check_balanced(v, f"scrScore.{k}")
    for c, _ in walk(screen["children"]):
        for k, v in c["props"].items():
            errors += check_balanced(v, f"{c['name']}.{k}")
    # every referenced control name exists
    referenced = set(re.findall(r"\b((?:lbl|btn|rec|gal|dd|txt)[A-Z]\w*)\.", yaml_text))
    missing = referenced - set(names)
    if missing:
        errors.append(f"formulas reference unknown controls: {sorted(missing)}")
    # YAML parses and every property value is a formula starting with '='
    doc = yaml.safe_load(yaml_text)

    def props_ok(node, path):
        for k, v in (node.get("Properties") or {}).items():
            if not isinstance(v, str) or not v.startswith("="):
                errors.append(f"{path}.{k}: value is not a formula string")
        for child in node.get("Children") or []:
            (cname, cnode), = child.items()
            props_ok(cnode, cname)

    props_ok(doc["Screens"]["scrScore"], "scrScore")
    if schema_path:
        import jsonschema
        schema = yaml.safe_load(Path(schema_path).read_text())
        validator = jsonschema.Draft7Validator(schema)
        for e in validator.iter_errors(doc):
            errors.append(f"schema: {'/'.join(map(str, e.path))}: {e.message}")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", help="path to pa.schema.yaml to validate the screen against")
    args = ap.parse_args()

    questions = build_questions()
    screen = build_screen()
    yaml_text = screen_yaml(screen)

    (ROOT / "app").mkdir(exist_ok=True)
    (ROOT / "excel").mkdir(exist_ok=True)
    (ROOT / "app" / "App.Formulas.txt").write_text(app_formulas(questions), encoding="utf-8")
    (ROOT / "app" / "scrScore.pa.yaml").write_text(yaml_text, encoding="utf-8")
    (ROOT / "excel" / "CompileScores.pq").write_text(m_query(questions), encoding="utf-8")

    errors = run_checks(screen, yaml_text, args.schema)
    errors += check_balanced(app_formulas(questions), "App.Formulas")
    n_auto = sum(q["auto"] for q in questions)
    print(f"questions: {len(questions)} ({len(questions) - n_auto} evaluator input, {n_auto} auto)")
    print(f"controls on screen: {sum(1 for _ in walk(screen['children']))}")
    if errors:
        print("\n".join("ERROR " + e for e in errors))
        sys.exit(1)
    print("checks passed" + (" (including schema)" if args.schema else ""))


if __name__ == "__main__":
    main()
