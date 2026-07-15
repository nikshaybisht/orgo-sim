# MechPredict — A Learning Build (Solo Student Edition)

A staged, no-funding, no-fancy-hardware plan for building a reaction → mechanism tool **for
yourself**, one small working piece at a time. The goal here is not a startup, not investors, not
a finished research platform. The goal is: **finish something real, learn as you go, and rebuild
the confidence the abandoned version drained.**

> **The one rule:** every chunk produces something that *works on its own*. You can stop at any
> chunk boundary and still have a real, working thing you built and understand. Nothing here
> depends on funding, connections, or hardware you don't have.

---

## Read this first (mindset, not chemistry)

The previous attempt didn't fail because of you. It failed because of **scope** — it aimed an
unfunded solo student at a funded-team, HPC-scale project, and used the wrong tool for the easy
part. This version fixes both:

- **Right tool for the easy part.** Name->structure is solved with **OPSIN**, not OpenBabel/RDKit.
  (Already proven working — caffeine, ferrocene, morphine all converted correctly in testing.)
- **Hard parts are optional and parked.** The DFT/quantum verification, spectroscopy prediction,
  and trained mechanism model are *genuinely* multi-year, funded, cluster-scale work. They are
  written down at the end as "someday / maybe / not now" so the idea is preserved — but they are
  **not** prerequisites for anything you build, and not your problem today.

You are building Chunks 1–3 (and maybe 4–5 lightly). That's a real, useful, finishable tool. The
rest is a daydream you're allowed to keep, not a debt you owe.

---

## Tooling: build this with **Claude Code**

- **Claude Code** (terminal-based) is the right tool: it edits files, runs commands, and explains
  code in the same place you're building. Perfect for "write the file -> run it -> see the error ->
  understand the fix" learning. Needs a legitimate API key / subscription; uses tokens as it
  works, but at learning pace that's modest. Set a spending cap before starting.
- **Claude Cowork** is for non-developer file/task automation, not iterative coding — wrong fit
  here.

Use this doc as the running plan you hand to Claude Code: "we're on Chunk 1, here's the
acceptance test, explain each line as we go."

---

## What you're building (kept deliberately small)

Type in a reactant (name or SMILES) and a reaction type -> get a verified structure, a predicted
product, and (later) a proposed mechanism with arrows. Built on free, open tools that run on your
desktop. No GPU needed for the parts you'll actually build.

---

## Environment (one-time setup)

```bash
pip install rdkit py2opsin requests
java -version          # OPSIN needs a Java runtime (JRE 11+). Install if missing.
```

Runs fine on your RTX 4060 desktop (and the laptop) — Chunks 1–3 don't use the GPU at all. This
is CPU/everyday-laptop work.

---

## Build chunks (each one is a finish line)

Build in order. Don't start the next until the current one passes its test. Each is small enough
to understand fully — that's the point.

### Chunk 1 — The converter (name <-> SMILES <-> structure) <- *start here, it already works*
- **You'll learn:** how the input layer that broke v1 is actually solved.
- **Build:** `inputlayer.py` with `to_mol(text)` and `draw(mol, path)`.
- **Steps:**
  1. Looks like SMILES? Parse directly with RDKit.
  2. Otherwise it's a name -> try **OPSIN** first.
  3. OPSIN returns nothing -> fall back to a **PubChem** name lookup.
  4. Standardize through `rdMolStandardize` (consistent aromaticity/tautomers).
  5. `rdCoordGen.AddCoords` for clean drawing.
  6. Never round-trip through OpenBabel mid-pipeline.
- **Done when:** it converts and draws caffeine, 8-hydroxyquinoline, a stereo cyclopropane,
  ferrocene, and morphine correctly, and two names for one molecule give the same canonical SMILES.
- **Why first:** it's already proven, it's the part that beat you before, and finishing it is the
  confidence win. Everything else stands on it.

### Chunk 2 — Reaction balance check
- **You'll learn:** representing a reaction as objects; checking atom & charge balance.
- **Build:** `reaction.py` with a `Reaction` class and `is_balanced()`.
- **Done when:** a balanced reaction passes; an unbalanced one is flagged with the specific
  mismatch. (Free, deterministic, no API, no GPU.)

### Chunk 3 — Product prediction (rules first)
- **You'll learn:** RDKit reaction SMARTS; encoding reaction templates.
- **Build:** `predict.py` — a small registry of templates for reaction classes **you know well**
  (start with maybe 3–5, e.g. SN2, simple addition, esterification).
- **Done when:** correct products for ~8 textbook reactions in your chosen classes.
- **Why rules first:** deterministic, debuggable, free — and later it becomes the *checker* that
  catches a wrong LLM mechanism. Start narrow and correct, not broad and flaky.

> **This is a complete, useful tool.** If you stop here, you have a working name->structure->product
> predictor you built and understand. That alone is more than v1 ever reached.

### Chunk 4 — *(optional)* Mechanism proposer
- **Only if Chunks 1–3 feel solid and you want to go further.**
- **Build:** `mechanism.py` -> ask a frontier LLM (API) to return mechanism steps as **structured
  JSON** (electron-flow arrows), never free text, never drawing.
- **Done when:** the JSON parses, references real atom indices, and the implied product matches
  Chunk 3's rules-based answer for a simple case (SN2, acid-base).
- **Cost:** a few API calls per reaction — cents. Set a cap.

### Chunk 5 — *(optional)* Simple verifier
- **Build:** `verify.py` — the **free deterministic half only**: each step must conserve atoms,
  charge, electrons; valences legal; final intermediate equals predicted product.
- **Done when:** a correct mechanism passes; a hand-corrupted one is rejected with a reason.
- *(The "second AI model reviews it" layer is nice but optional — the deterministic checks alone
  catch most errors for free.)*

### Chunk 6 — Render arrows *(optional, fun)*
- **Build:** `render.py` — draw reactant->product with curly arrows from the JSON.
- **Done when:** an SN2 renders with the nucleophile->carbon arrow and the C–LG breaking arrow.

---

## Parked: the "someday / maybe" ideas (NOT your job now)

These are good ideas. They are also funded-team, multi-year, HPC-scale projects. They are written
down **only so the ideas aren't lost** — not as things you should attempt solo, unfunded, on
consumer hardware. If you ever do a PhD or join a group with resources, this is where it goes.

- **QM/DFT-grounded verification.** Using quantum-chemical computation (transition-state searches,
  potential energy surfaces) as a *physical* ground-truth check on proposed mechanisms. Genuinely
  novel and strong as a research idea — and genuinely needs a compute cluster. A cheaper local
  taste is possible with **xtb (semi-empirical)** for rough geometry/energy sanity checks, but
  full DFT verification is HPC territory.
- **Spectroscopy prediction.** Predicting NMR / IR / UV-Vis / MS for the product and comparing
  simulation to lab reality. Lighter than DFT (ML NMR predictors exist; IR rides on frequency
  calcs), but still a substantial project.
- **A trained mechanism model.** The original "feed it mechanisms, let it learn from mistakes"
  dream. Needs a labelled electron-flow dataset that doesn't exist publicly — but Chunks 4–5 would
  *generate* that data as a by-product if ever pursued.

**If you want these to exist, the realistic path is an email to a professor, not a solo build.**
You bring the idea; they bring the cluster and the collaborators. That's a normal thing a student
can do, and it needs no funding or connections to start — just an email.

---

## What "done" can mean (pick the one that feels good)

You don't have to finish everything. Honest, valid stopping points:

- **Finish Chunk 1** -> you've beaten the thing that beat you. Real win.
- **Finish Chunks 1–3** -> you have a working tool of your own that you understand. Excellent.
- **Add Chunks 4–6** -> you've got a mechanism demo. Genuinely impressive for a solo student.
- **Write up the parked ideas** as a one-page note and email a professor -> the idea lives, with no
  build required.

Any of these is a success. None of them needs money, hardware you lack, or connections.

---

## First move

Open Claude Code in a fresh `mechpredict/` folder, drop this file in, and say: *"Let's build
Chunk 1, explain each line as we go."* Build the converter, run it, watch it draw morphine from
its name. That's the whole first session. Small, finishable, yours.
